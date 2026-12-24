# M4 OpenSR real-game-viewport verification (PIE).
# Run twice via Pipeline\run_pie_m4_opensr.ps1 -Mode tsr|opensr.
# Screenshots use HighResShot (game viewport), NOT SceneCapture2D.
import datetime
import json
import os
import time
import traceback

import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
PROJECT_DIR = os.path.join(WORK_ROOT, 'CBJQ')
MODE = os.environ.get('CBJQ_M4_MODE', 'opensr').strip().lower()
RES = os.environ.get('CBJQ_M4_RES', '1280x720').strip().lower()
try:
    SHOT_W, SHOT_H = [int(x) for x in RES.split('x', 1)]
except Exception:
    SHOT_W, SHOT_H = 1280, 720
    RES = '1280x720'
EVID_DIR = os.environ.get('CBJQ_M4_EVID_DIR', os.path.join(WORK_ROOT, 'Evidence', 'm4_opensr', MODE))
SHOT_DIR = os.path.join(EVID_DIR, 'shots')
SCREEN_DIR = os.path.join(PROJECT_DIR, 'Saved', 'Screenshots', 'WindowsEditor')
MAP = '/Game/Maps/L_Dev_Lookdev'
os.makedirs(EVID_DIR, exist_ok=True)
os.makedirs(SHOT_DIR, exist_ok=True)

RIGS = [
    {
        'girl': 'girl001',
        'body': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
        'face': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
        'skel': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton',
        'body_anim': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_ui_stand01',
        'face_anim': '/Game/Girl001/Upgrade/Face/Animations/FA_ui_stand01',
        'mat_dir': '/Game/Girl001/ColorLookdev/Materials',
        'body_prefix': 'MI_UpgradePBR_',
        'face_prefix': 'MI_UpgradeFace_',
    },
    {
        'girl': 'girl002',
        'body': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
        'face': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face',
        'skel': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body_Skeleton',
        'body_anim': '/Game/CBJQ/Operators/girl002/Animations/Body/girl002_ui_stand01',
        'face_anim': '/Game/CBJQ/Operators/girl002/Animations/Face/girl002_a_stand01',
        'mat_dir': '/Game/CBJQ/Operators/Materials',
        'body_prefix': 'MI_',
        'face_prefix': 'MI_',
    },
    {
        'girl': 'girl007',
        'body': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
        'face': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face',
        'skel': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body_Skeleton',
        'body_anim': '/Game/CBJQ/Operators/girl007/Animations/Body/girl007_ui_stand01',
        'face_anim': '/Game/CBJQ/Operators/girl007/Animations/Face/girl007_a_stand01',
        'mat_dir': '/Game/CBJQ/Operators/Materials',
        'body_prefix': 'MI_',
        'face_prefix': 'MI_',
    },
]
LINEUP_X = [-120.0, 0.0, 120.0]

report = {
    'ok': False,
    'mode': MODE,
    'resolution': RES,
    'started': datetime.datetime.now().isoformat(timespec='seconds'),
    'map': MAP,
    'errors': [],
    'warnings': [],
    'steps': [],
    'shots': [],
    'screenshotsBefore': [],
}
state = 'boot'
start_real = time.time()
pie_requested = False
world = None
pc = None
camera = None
camera_comp = None
rigs = []
steps = []
step_index = -1
step_t0 = 0.0
step_shot_requested = False
step_shot_before = set()
step_shot_request_at = 0.0
step_shot_sent_at = 0.0
done_wait_t0 = 0.0
finished = False


def v3(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def save_report():
    report['elapsedSec'] = round(time.time() - start_real, 2)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    try:
        with open(os.path.join(EVID_DIR, 'report.json'), 'w', encoding='utf-8') as f:
            f.write(text)
    except Exception:
        traceback.print_exc()
    rep_env = os.environ.get('CBJQ_PY_REPORT')
    if rep_env:
        try:
            parent = os.path.dirname(rep_env)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(rep_env, 'w', encoding='utf-8') as f:
                f.write(text)
        except Exception:
            traceback.print_exc()


def finish(ok):
    global finished
    if finished:
        return
    finished = True
    report['ok'] = bool(ok and not report['errors'])
    save_report()
    try:
        unreal.unregister_slate_post_tick_callback(on_tick)
    except Exception:
        pass
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        traceback.print_exc()


def fail(msg):
    report['errors'].append(str(msg))
    save_report()
    finish(False)


def request_pie():
    # CBJQ editor helper: sets LastExecutedPlayModeType=InEditorFloating + window pixels and
    # calls RequestPlaySession without a fixed DestinationSlateViewport (real 2560x1440 window).
    try:
        comp = float(os.environ.get('CBJQ_NEWWIN_COMP', '1.0'))
        req_w = int(round(SHOT_W * comp))
        req_h = int(round(SHOT_H * comp))
        report['newWindowRequest'] = [req_w, req_h, comp]
        if unreal.CBJQPythonBridge.editor_request_play_in_new_window(req_w, req_h):
            report['pieRequestApi'] = 'CBJQ.EditorRequestPlayInNewWindow'
            return
        report['warnings'].append('CBJQ EditorRequestPlayInNewWindow returned False')
    except Exception as e:
        report['warnings'].append('CBJQ EditorRequestPlayInNewWindow: %s' % e)
    # Prefer the settings-aware entry point so PlayMode/NewWindowWidth/Height are applied
    # (the plain EditorRequestBeginPlay starts PIE against the embedded viewport).
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les is not None:
            try:
                settings = les.get_play_settings()
                report['pieSettings'] = {}
                for prop in ('last_executed_play_mode_type', 'new_window_width', 'new_window_height'):
                    try:
                        report['pieSettings'][prop] = str(settings.get_editor_property(prop))
                    except Exception as e:
                        report['pieSettings'][prop] = 'read failed: %s' % e
                les.editor_request_begin_play_with_settings(settings)
                report['pieRequestApi'] = 'editor_request_begin_play_with_settings'
                return
            except Exception as e:
                report['warnings'].append('request begin play with settings: %s' % e)
    except Exception as e:
        report['warnings'].append('get LevelEditorSubsystem: %s' % e)
    try:
        unreal.EditorLevelLibrary.editor_request_begin_play()
    except Exception:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.editor_request_begin_play()


def get_gw():
    try:
        return unreal.EditorLevelLibrary.get_game_world()
    except Exception:
        return None


def get_comp(actor):
    try:
        comps = actor.get_components_by_class(unreal.SkeletalMeshComponent)
        if comps:
            return comps[0]
    except Exception:
        pass
    return None


def get_mesh(comp):
    try:
        return comp.get_skeletal_mesh_asset()
    except Exception:
        pass
    try:
        return comp.get_editor_property('skeletal_mesh_asset')
    except Exception:
        return None


def bind_mesh_materials(comp, mesh, mat_dir, prefix):
    slots = mesh.get_editor_property('materials')
    names = []
    for i, m in enumerate(slots):
        slot = str(m.material_slot_name)
        mi = unreal.load_asset(mat_dir + '/' + prefix + slot)
        if mi is None:
            raise RuntimeError('material instance missing: %s/%s%s' % (mat_dir, prefix, slot))
        comp.set_material(i, mi)
        names.append(mat_dir + '/' + prefix + slot)
    return names


def rest_q_conj(skel):
    q = skel.get_reference_pose().get_bone_pose('Bip001-Head', unreal.AnimPoseSpaces.WORLD).rotation
    return unreal.Quat(x=-q.x, y=-q.y, z=-q.z, w=q.w)


def prep_anim(comp, anim):
    comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    try:
        comp.set_editor_property('visibility_based_anim_tick_option', unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    except Exception as e:
        report['warnings'].append('anim tick option: %s' % e)
    comp.play_animation(anim, True)
    try:
        # Deterministic evidence: hold every body and face rig on the same fixed sample time.
        comp.set_play_rate(0.0)
        comp.set_position(0.2, False)
    except Exception as e:
        report['warnings'].append('freeze anim: %s' % e)


def set_camera(loc, target, fov):
    global camera, camera_comp
    if camera is None:
        return
    rot = unreal.MathLibrary.find_look_at_rotation(loc, target)
    camera.set_actor_location_and_rotation(loc, rot, False, True)
    if camera_comp is not None:
        try:
            camera_comp.set_field_of_view(float(fov))
        except Exception:
            try:
                camera_comp.set_editor_property('field_of_view', float(fov))
            except Exception as e:
                report['warnings'].append('camera fov: %s' % e)


def set_visible(indices):
    for i, rig in enumerate(rigs):
        vis = i in indices
        for key in ('body_actor', 'face_actor'):
            try:
                rig[key].set_actor_hidden_in_game(not vis)
            except Exception:
                pass


def setup_world():
    global world, pc, camera, camera_comp, rigs
    world = get_gw()
    pcs = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.PlayerController))
    if not pcs:
        fail('no PlayerController in PIE world')
        return False
    pc = pcs[0]
    # Console overrides (Real-time RHI CVars; LogCsv=1 writes CSV at module shutdown).
    base_cmds = [
        'r.DynamicRes.OperationMode 0',
        'r.TemporalAA.Upscaler 1',
        'showflag.ScreenPercentage 1',
        'r.ScreenPercentage 66.6667',
        'r.SetRes %dx%dw' % (SHOT_W, SHOT_H),
    ]
    if MODE == 'tsr':
        cmds = ['r.CBJQ.OpenSR.Enabled 0', 'r.CBJQ.OpenSR.LogCsv 0'] + base_cmds
    else:
        cmds = [
            'r.CBJQ.OpenSR.Enabled 1',
            'r.CBJQ.OpenSR.Preset 0',
            'r.CBJQ.OpenSR.ScreenPercentage 66.6667',
            'r.CBJQ.OpenSR.MvScaleX 1',
            'r.CBJQ.OpenSR.MvScaleY 1',
            'r.CBJQ.OpenSR.MvFlipX 0',
            'r.CBJQ.OpenSR.MvFlipY 0',
            'r.CBJQ.OpenSR.LogCsv 1',
        ] + base_cmds
    report['consoleCommands'] = cmds
    for cmd in cmds:
        unreal.SystemLibrary.execute_console_command(world, cmd)

    # Reuse the same lights as M2/M3; default PIE map is dark.
    for dl in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight):
        try:
            dl.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(v3(100, -450, 420), v3(0, 0, 120)), False)
            dl.light_component.set_intensity(9.0)
            dl.light_component.set_editor_property('cast_shadows', False)
        except Exception as e:
            report['warnings'].append('dl setup: %s' % e)
    for sl in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SkyLight):
        try:
            sl.light_component.set_intensity(3.5)
        except Exception as e:
            report['warnings'].append('sl setup: %s' % e)

    # Hide the default pawn (it is not our camera rig and may sit in frame).
    try:
        pawn = pc.get_controlled_pawn()
        if pawn:
            pawn.set_actor_hidden_in_game(True)
            report['hiddenPawn'] = str(pawn.get_path_name())
    except Exception as e:
        report['warnings'].append('hide pawn: %s' % e)

    # Spawn the three visual rigs (M2-proven assets/attach).
    for i, spec in enumerate(RIGS):
        body_asset = unreal.load_asset(spec['body'])
        face_asset = unreal.load_asset(spec['face'])
        skel = unreal.load_asset(spec['skel'])
        body_anim = unreal.load_asset(spec['body_anim'])
        face_anim = unreal.load_asset(spec['face_anim'])
        if not all([body_asset, face_asset, skel, body_anim, face_anim]):
            fail('%s asset load failed' % spec['girl'])
            return False
        loc = v3(LINEUP_X[i], 0, 0)
        rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=270.0)
        body = unreal.CBJQPythonBridge.spawn_mesh_actor(world, body_asset, loc)
        face = unreal.CBJQPythonBridge.spawn_mesh_actor(world, face_asset, loc)
        if body is None or face is None:
            fail('%s spawn failed' % spec['girl'])
            return False
        body.set_actor_location_and_rotation(loc, rot, False, True)
        face.set_actor_rotation(rot, False)
        bc = get_comp(body)
        fc = get_comp(face)
        if bc is None or fc is None:
            fail('%s missing skeletal comp' % spec['girl'])
            return False
        bm = get_mesh(bc)
        fm = get_mesh(fc)
        bind_mesh_materials(bc, bm, spec['mat_dir'], spec['body_prefix'])
        bind_mesh_materials(fc, fm, spec['mat_dir'], spec['face_prefix'])
        face.attach_to_actor(
            body, 'Bip001-Head',
            unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE,
            unreal.AttachmentRule.KEEP_RELATIVE, False)
        try:
            face.root_component.set_editor_property('relative_location', v3(0, 0, 0))
            face.root_component.set_editor_property('relative_rotation', unreal.Rotator(0, 0, 0))
            face.root_component.set_editor_property('relative_scale3d', v3(1, 1, 1))
            face.root_component.set_editor_property('relative_rotation', rest_q_conj(skel).rotator())
        except Exception as e:
            report['warnings'].append('%s attach rest: %s' % (spec['girl'], e))
        prep_anim(bc, body_anim)
        prep_anim(fc, face_anim)
        rigs.append({'spec': spec, 'body_actor': body, 'face_actor': face, 'body_comp': bc, 'face_comp': fc})
    report['rigs'] = [r['spec']['girl'] for r in rigs]

    # Spawn view camera and make it the PIE view target.
    cam_loc = v3(0, -560, 90)
    cam_rot = unreal.MathLibrary.find_look_at_rotation(cam_loc, v3(0, 0, 86))
    camera = unreal.CBJQPythonBridge.spawn_camera_actor(world, cam_loc, cam_rot)
    if camera is None:
        fail('spawn_camera_actor failed')
        return False
    camera_comp = camera.get_component_by_class(unreal.CameraComponent)
    if camera_comp is None:
        fail('camera component not found')
        return False
    set_camera(cam_loc, v3(0, 0, 86), 34.0)
    try:
        pc.set_view_target_with_blend(camera, 0.0)
    except Exception as e:
        fail('set_view_target_with_blend failed: %s' % e)
        return False
    try:
        report['viewTarget'] = str(pc.get_view_target().get_path_name()) if pc.get_view_target() else None
    except Exception:
        pass
    return True


def screenshot_files():
    try:
        return set(n for n in os.listdir(SCREEN_DIR) if n.lower().endswith('.png'))
    except Exception:
        return set()


def build_steps():
    # Fixed deterministic camera sequence: static lineup, close-up, pan (MV), single-character panels.
    s = []
    s.append({'name': 'lineup_static', 'kind': 'static', 'cam': (0, -560, 90), 'target': (0, 0, 86), 'fov': 34.0,
              'wait': 1.2, 'visible': [0, 1, 2]})
    s.append({'name': 'closeup_girl001', 'kind': 'static', 'cam': (-120, -270, 128), 'target': (-120, 0, 126), 'fov': 24.0,
              'wait': 0.35, 'visible': [0]})
    s.append({'name': 'pan_right', 'kind': 'pan', 'from': (-140, -560, 90), 'to': (140, -560, 90),
              'target': (0, 0, 86), 'fov': 34.0, 'duration': 1.0, 'shot_at': 0.45, 'visible': [0, 1, 2]})
    for i, name in enumerate(('switch_slot0', 'switch_slot1', 'switch_slot2')):
        x = LINEUP_X[i]
        s.append({'name': name, 'kind': 'static', 'cam': (x, -330, 98), 'target': (x, 0, 92), 'fov': 28.0,
                  'wait': 0.45, 'visible': [i]})
    return s


def start_flow():
    global steps, step_index, state
    setup_lighting_ok = True  # lighting is applied in setup_world
    if not setup_world():
        return
    steps = build_steps()
    report['plannedSteps'] = [s['name'] for s in steps]
    step_index = 0
    begin_step(0)
    state = 'run'


def begin_step(i):
    global step_index, step_t0, step_shot_requested, step_shot_before, step_shot_request_at, step_shot_sent_at
    step_index = i
    step_t0 = time.time()
    step_shot_requested = False
    step_shot_before = set()
    step_shot_request_at = 0.0
    step_shot_sent_at = 0.0
    st = steps[i]
    set_visible(st.get('visible', [0, 1, 2]))
    if st['kind'] == 'static':
        set_camera(v3(*st['cam']), v3(*st['target']), st['fov'])
    else:
        set_camera(v3(*st['from']), v3(*st['target']), st['fov'])
    report['steps'].append({'name': st['name'], 'kind': st['kind'], 'startedReal': round(time.time() - start_real, 3)})


def update_pan(st, elapsed):
    if st['kind'] != 'pan':
        return
    a = max(0.0, min(1.0, elapsed / max(0.001, st['duration'])))
    # smoothstep
    a = a * a * (3.0 - 2.0 * a)
    x = st['from'][0] + (st['to'][0] - st['from'][0]) * a
    set_camera(v3(x, st['from'][1], st['from'][2]), v3(*st['target']), st['fov'])


def find_new_shot(before, since_real):
    try:
        names = [n for n in os.listdir(SCREEN_DIR) if n.lower().endswith('.png') and n not in before]
    except Exception:
        return None
    candidates = []
    for n in names:
        p = os.path.join(SCREEN_DIR, n)
        try:
            mt = os.path.getmtime(p)
            sz = os.path.getsize(p)
        except Exception:
            continue
        if mt >= since_real - 2.0 and sz > 10000:
            candidates.append((mt, p, sz))
    candidates.sort()
    if not candidates:
        return None
    mt, p, sz = candidates[-1]
    # wait until file size is stable for two ticks
    try:
        if time.time() - mt < 0.25:
            return None
    except Exception:
        pass
    return p


def on_tick(dt):
    global state, pie_requested, world, step_index, step_shot_requested, step_shot_sent_at, step_shot_before, step_shot_request_at, done_wait_t0
    try:
        if state == 'boot':
            if not pie_requested and time.time() - start_real > 1.0:
                pie_requested = True
                request_pie()
            w = get_gw()
            if w is not None and list(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PlayerController)):
                world = w
                report['pieReadyReal'] = round(time.time() - start_real, 3)
                start_flow()
            elif time.time() - start_real > 55.0:
                fail('PIE did not become ready within 55s')
            return

        if state != 'run':
            if state == 'done_wait' and time.time() - done_wait_t0 > 1.5:
                finish(not report['errors'])
            return

        if step_index < 0 or step_index >= len(steps):
            state = 'done_wait'
            done_wait_t0 = time.time()
            return

        st = steps[step_index]
        now = time.time()
        elapsed = now - step_t0
        update_pan(st, elapsed)

        # request screenshot
        if not step_shot_requested:
            trigger = st['wait'] if st['kind'] == 'static' else st.get('shot_at', 0.4)
            if elapsed >= trigger:
                step_shot_before = screenshot_files()
                step_shot_sent_at = time.time()
                cmd = 'HighResShot %dx%d' % (SHOT_W, SHOT_H)
                unreal.SystemLibrary.execute_console_command(world, cmd)
                step_shot_requested = True
                report['steps'][step_index]['command'] = cmd
                report['steps'][step_index]['sentReal'] = round(time.time() - start_real, 3)
                # refresh material/anim in case the first pose was set before PIE tick
        else:
            p = find_new_shot(step_shot_before, step_shot_sent_at)
            if p:
                base = os.path.basename(p)
                dst = os.path.join(SHOT_DIR, 'm4_%s_%s.png' % (MODE, st['name']))
                try:
                    with open(p, 'rb') as rf:
                        data = rf.read()
                    with open(dst, 'wb') as wf:
                        wf.write(data)
                    shot_rec = {'step': st['name'], 'source': p, 'file': dst, 'bytes': len(data),
                                'sentReal': round(step_shot_sent_at - start_real, 3)}
                    report['shots'].append(shot_rec)
                    report['steps'][step_index]['shot'] = dst
                    report['steps'][step_index]['shotSource'] = p
                except Exception as e:
                    fail('copy screenshot failed: %s' % e)
                    return
                # pan continues until duration before advancing; static advances immediately
                if st['kind'] == 'pan' and elapsed < st.get('duration', 1.0):
                    # keep pan running but avoid requesting another shot (mark sentinel by keeping flag and before set)
                    # store path to avoid duplicate handling
                    step_shot_sent_at = -1e18
                    return
                next_i = step_index + 1
                if next_i >= len(steps):
                    state = 'done_wait'
                    done_wait_t0 = time.time()
                else:
                    begin_step(next_i)
            else:
                if elapsed > 8.0:
                    fail('screenshot timeout: %s (before=%d files)' % (st['name'], len(step_shot_before)))
    except Exception as e:
        fail('on_tick exception: %s\n%s' % (e, traceback.format_exc()))


def main():
    global state, start_real
    start_real = time.time()
    try:
        report['screenshotsBefore'] = sorted(screenshot_files())
        report['screenDir'] = SCREEN_DIR
        report['evidDir'] = EVID_DIR
        try:
            existing_csv = []
            csv_dir = os.path.join(PROJECT_DIR, 'Saved', 'Profiling')
            if os.path.isdir(csv_dir):
                existing_csv = sorted(n for n in os.listdir(csv_dir) if n.startswith('CBJQOpenSR_') and n.endswith('.csv'))
            report['csvBefore'] = existing_csv
        except Exception:
            pass
        unreal.EditorLoadingAndSavingUtils.load_map(MAP)
        save_report()
        unreal.register_slate_post_tick_callback(on_tick)
        state = 'boot'
    except Exception as e:
        fail('main exception: %s\n%s' % (e, traceback.format_exc()))


main()
