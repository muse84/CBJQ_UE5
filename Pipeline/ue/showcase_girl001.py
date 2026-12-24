"""M1 clean Anka (Girl001) showcase, captured in PIE.

Reuses the DSH-proven assembly:
  body SkeletalMeshActor Girl001AnimLibrary + 8 MI_UpgradePBR_* slots,
  face SkeletalMeshActor Girl001FaceUpgrade + 4 MI_UpgradeFace_* slots,
  face attach_to_actor(body, Bip001-Head, KEEP_RELATIVE) with REST_Q_CONJ on root.
Captures full-body and face close-up via SceneCapture2D from the PIE world.
No map is saved. Outputs Evidence/girl001_reuse/shots/*.png and showcase_report.json.
"""
import datetime
import json
import os
import time
import traceback

import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID_DIR = os.path.join(WORK_ROOT, 'Evidence', 'girl001_reuse')
SHOT_DIR = os.path.join(EVID_DIR, 'shots')
os.makedirs(SHOT_DIR, exist_ok=True)

P = '/Game/Girl001'
MAP = '/Game/Maps/L_Dev_Lookdev'
BODY = P + '/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary'
BODY_ANIM_PATH = P + '/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_ui_sayhello01'
FACE = P + '/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade'
FACE_ANIM_PATH = P + '/Upgrade/Face/Animations/FA_show_idle01'
MATDIR = P + '/ColorLookdev/Materials'
BODY_SLOTS = [
    'girl001_body02_inst', 'girl001_part01_inst_2', 'girl001_body01_inst',
    'girl001_body00_inst', 'girl001_part01_inst', 'girl001_hair01_inst',
    'girl001_hair01_inst_2', 'girl001_hair01_shadow_inst',
]
FACE_SLOTS = [
    'girl001_face01_inst_2', 'girl001_eye01_inst',
    'girl001_eye01_shadow_inst', 'girl001_face01_inst',
]
REST_Q_CONJ = unreal.Quat(
    x=0.530714775365583, y=-0.46710620082509924,
    z=0.4662691934821965, w=-0.5317392815740274,
)

RL = None
for _n in dir(unreal):
    _o = getattr(unreal, _n)
    if hasattr(_o, 'create_render_target2d') and hasattr(_o, 'export_render_target'):
        RL = _o
        break

report = {
    'ok': False,
    'mode': 'pie',
    'started': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'map': MAP,
    'errors': [],
    'warnings': [],
    'shots': [],
    'animations': {},
    'samples': [],
}
world = None
body = None
face = None
bc = None
fc = None
body_anim = None
face_anim = None
cap = None
cap_comp = None
rt = None
state = 'boot'
state_t = time.monotonic()
pie_requested = False
pie_request_wall = 0.0
replayed = False
warm_start = 0.0
last_sample = 0.0
shot_tag = None
shot_ticks = 0
finished = False
cb_handle = None


def now_wall():
    return time.monotonic()


def set_state(s):
    global state, state_t
    state = s
    report['state'] = s
    state_t = now_wall()


def v3(v):
    return [round(float(v.x), 3), round(float(v.y), 3), round(float(v.z), 3)]


def save_report():
    report['finished'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    for path in [os.path.join(EVID_DIR, 'showcase_report.json'), os.environ.get('CBJQ_PY_REPORT')]:
        if path:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(payload)


def finish(ok):
    global finished
    if finished:
        return
    finished = True
    report['ok'] = bool(ok and not report['errors'])
    report.pop('_samples', None)
    save_report()
    try:
        unreal.unregister_slate_post_tick_callback(cb_handle)
    except Exception:
        pass
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass


def fail(msg):
    report['errors'].append(str(msg))
    finish(False)


def request_pie():
    try:
        unreal.EditorLevelLibrary.editor_request_begin_play()
    except Exception:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()


def get_gw():
    try:
        return unreal.EditorLevelLibrary.get_game_world()
    except Exception:
        return None


def get_comp(actor):
    comps = actor.get_components_by_class(unreal.SkeletalMeshComponent)
    return comps[0] if comps else None


def prep_anim(comp, anim):
    comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    comp.play_animation(anim, True)
    comp.set_play_rate(1.0)
    for prop, val in (('pause_anims', False), ('enable_update_rate_optimizations', False)):
        try:
            comp.set_editor_property(prop, val)
        except Exception:
            pass
    comp.set_component_tick_enabled(True)
    try:
        comp.set_editor_property('visibility_based_anim_tick_option',
                                 unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    except Exception:
        pass


def setup_front_lighting():
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight):
        try:
            a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(
                unreal.Vector(100.0, -450.0, 420.0), unreal.Vector(0.0, 0.0, 120.0)), False)
            for dc in a.get_components_by_class(unreal.DirectionalLightComponent):
                for prop, val in (('intensity', 9.0), ('cast_shadows', False),
                                  ('dynamic_shadow_distance_movable_light', 100.0)):
                    try:
                        dc.set_editor_property(prop, val)
                    except Exception:
                        pass
        except Exception:
            pass
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SkyLight):
        for sc in a.get_components_by_class(unreal.SkyLightComponent):
            try:
                sc.set_editor_property('intensity', 3.5)
            except Exception:
                pass
    # Enlarge the lookdev floor if present so the horizon is covered for close-ups.
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
        try:
            if '/Engine/BasicShapes/Plane' in str(a.get_editor_property('static_mesh_component').static_mesh.get_path_name()):
                a.set_actor_scale3d(unreal.Vector(80.0, 80.0, 1.0))
        except Exception:
            pass


def hide_previews():
    """Remove the PlayerController camera proxy mesh (MatineeCam_SM grey sphere) from captures."""
    destroyed = 0
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    except Exception:
        return destroyed
    for a in actors:
        try:
            for cc in list(a.get_components_by_class(unreal.SceneComponent)):
                cn = cc.get_class().get_name()
                cleared = False
                if 'CameraProxyMesh' in cn or 'DrawFrustum' in cn or 'CameraProxyMesh' in str(cc.get_name()):
                    try:
                        cc.set_visibility(False, True)
                        cc.set_hidden_in_game(True, True)
                        cleared = True
                    except Exception:
                        pass
                try:
                    sm = cc.get_editor_property('static_mesh')
                    if sm and 'MatineeCam' in str(sm.get_path_name()):
                        cc.set_editor_property('static_mesh', None)
                        try:
                            cc.set_static_mesh(None)
                        except Exception:
                            pass
                        cc.set_visibility(False, True)
                        cleared = True
                except Exception:
                    pass
                if cleared:
                    destroyed += 1
        except Exception:
            pass
    return destroyed


def spawn_showcase():
    global world, body, face, bc, fc, body_anim, face_anim, rt, cap, cap_comp
    body_asset = unreal.load_asset(BODY)
    face_asset = unreal.load_asset(FACE)
    body_anim = unreal.load_asset(BODY_ANIM_PATH)
    face_anim = unreal.load_asset(FACE_ANIM_PATH)
    if not all([body_asset, face_asset, body_anim, face_anim]):
        raise RuntimeError('character assets failed to load')
    body_mis = [unreal.load_asset(MATDIR + '/MI_UpgradePBR_' + s) for s in BODY_SLOTS]
    face_mis = [unreal.load_asset(MATDIR + '/MI_UpgradeFace_' + s) for s in FACE_SLOTS]
    if any(m is None for m in body_mis + face_mis):
        raise RuntimeError('material instance failed to load')

    loc = unreal.Vector(0.0, 0.0, 0.0)
    # Girl001 rest pose faces +X. Yaw 270 maps +X to -Y, toward the camera at y<0.
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=270.0)
    body = unreal.CBJQPythonBridge.spawn_mesh_actor(world, body_asset, loc)
    if body is None:
        raise RuntimeError('spawn_mesh_actor body failed')
    body.set_actor_rotation(rot, False)
    bc = get_comp(body)
    if bc is None:
        raise RuntimeError('body SkeletalMeshComponent missing')
    for i, mi in enumerate(body_mis):
        if os.environ.get('CBJQ_SHOWCASE_DEFAULT_MATS') != '1':
            bc.set_material(i, mi)
    prep_anim(bc, body_anim)

    face = unreal.CBJQPythonBridge.spawn_mesh_actor(world, face_asset, loc)
    if face is None:
        raise RuntimeError('spawn_mesh_actor face failed')
    face.set_actor_rotation(rot, False)
    fc = get_comp(face)
    if fc is None:
        raise RuntimeError('face SkeletalMeshComponent missing')
    for i, mi in enumerate(face_mis):
        if os.environ.get('CBJQ_SHOWCASE_DEFAULT_MATS') != '1':
            fc.set_material(i, mi)
    prep_anim(fc, face_anim)

    attach_ok = face.attach_to_actor(
        body, 'Bip001-Head',
        unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE,
        unreal.AttachmentRule.KEEP_RELATIVE, False)
    face.set_actor_relative_location(unreal.Vector(0, 0, 0), False, False)
    face.set_actor_relative_rotation(unreal.Rotator(0, 0, 0), False, False)
    try:
        face.root_component.set_editor_property('relative_rotation', REST_Q_CONJ.rotator())
    except Exception as exc:
        report['warnings'].append('root_relative_rotation:' + str(exc))
    report['attach'] = {
        'ok': str(attach_ok),
        'parent': str(face.get_attach_parent_actor()),
        'socket': str(face.get_attach_parent_socket_name()),
    }
    report['bodyAnim'] = {'asset': BODY_ANIM_PATH, 'length': float(body_anim.get_play_length())}
    report['faceAnim'] = {'asset': FACE_ANIM_PATH, 'length': float(face_anim.get_play_length())}
    report['bodyMaterials'] = [bc.get_material(i).get_path_name() if bc.get_material(i) else None for i in range(len(BODY_SLOTS))]
    report['faceMaterials'] = [fc.get_material(i).get_path_name() if fc.get_material(i) else None for i in range(len(FACE_SLOTS))]

    setup_front_lighting()
    report['previewsHiddenAtSpawn'] = hide_previews()


def ensure_capture():
    global rt, cap, cap_comp
    if cap is not None:
        return
    rt = RL.create_render_target2d(
        world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
        unreal.LinearColor(0.015, 0.018, 0.028, 1.0), False, False)
    cap = unreal.CBJQPythonBridge.spawn_scene_capture(
        world, rt, unreal.Vector(0.0, -360.0, 95.0), unreal.Rotator(0.0, 0.0, 0.0))
    if cap is None:
        raise RuntimeError('spawn_scene_capture returned None')
    cap_comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    cap_comp.set_editor_property('capture_every_frame', False)
    cap_comp.set_editor_property('capture_on_movement', False)
    try:
        ps = cap_comp.get_editor_property('post_process_settings')
        for prop, val in (
            ('override_auto_exposure_bias', True), ('auto_exposure_bias', 1.0),
            ('override_auto_exposure_min_brightness', True), ('auto_exposure_min_brightness', 1.0),
            ('override_auto_exposure_max_brightness', True), ('auto_exposure_max_brightness', 16.0),
        ):
            try:
                ps.set_editor_property(prop, val)
            except Exception:
                pass
        cap_comp.set_editor_property('post_process_settings', ps)
    except Exception as exc:
        report['warnings'].append('cap_exposure:' + str(exc))
    try:
        unreal.SystemLibrary.execute_console_command(world, 'r.DefaultFeature.AutoExposure 0')
    except Exception:
        pass


def begin_shot(tag):
    global shot_tag, shot_ticks
    ensure_capture()
    shot_tag = tag
    shot_ticks = 0
    shot = {'tag': tag}
    if tag == 'girl001_body_front':
        cam_loc, target, fov = (0.0, -560.0, 86.0), (0.0, 0.0, 82.0), 34.0
    else:
        fl = face.get_actor_location()
        face_center_z = float(fl.z) + 8.0
        cam_loc = (float(fl.x), float(fl.y) - 95.0, face_center_z + 1.5)
        target = (float(fl.x), float(fl.y), face_center_z)
        fov = 26.0
    shot.update({'cam_loc': list(cam_loc), 'target': list(target), 'fov': fov})
    report['shots'].append(shot)
    cap.set_actor_location_and_rotation(
        unreal.Vector(*cam_loc),
        unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*cam_loc), unreal.Vector(*target)),
        False, True)
    cap_comp.set_editor_property('fov_angle', float(fov))
    report['previewsHidden'] = hide_previews()
    report['last_step'] = 'begin_shot:' + tag
    save_report()


def tick_shot():
    global shot_ticks
    report['previewsHidden'] = hide_previews()
    shot = report['shots'][-1]
    shot_ticks += 1
    if shot_ticks == 2:
        report['last_step'] = 'before_capture:' + shot['tag']
        save_report()
        cap_comp.capture_scene()
        report['last_step'] = 'after_capture:' + shot['tag']
        save_report()
    if shot_ticks >= 5:
        out_name = shot['tag'] + '.png'
        report['last_step'] = 'before_export:' + shot['tag']
        save_report()
        try:
            RL.export_render_target(world, rt, SHOT_DIR, out_name)
        except Exception:
            report['errors'].append('export_exception:' + shot['tag'])
            report['shots'][-1]['exception'] = traceback.format_exc()
        report['last_step'] = 'after_export:' + shot['tag']
        save_report()
        time.sleep(0.15)
        path = os.path.join(SHOT_DIR, out_name)
        shot['file'] = path
        shot['exists'] = os.path.exists(path)
        shot['bytes'] = os.path.getsize(path) if shot['exists'] else 0
        if not shot['exists'] or shot['bytes'] < 10000:
            report['errors'].append('shot_missing_or_tiny:' + shot['tag'])
        if shot['tag'] == 'girl001_body_front':
            shot_ticks = 0
            set_state('shot_face')
        else:
            set_state('done')
        return


def save_samples():
    global world
    rows = report.pop('_samples', [])
    report['samples'] = rows
    if len(rows) < 5:
        report['warnings'].append('too_few_animation_samples')
        return False
    bones = {}
    ok_move = False
    for b in ('Bip001-Head', 'Bip001-L-Forearm', 'Bip001-R-Thigh'):
        ps = [r['bones'][b] for r in rows if b in r.get('bones', {})]
        maxd = 0.0
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                d = sum((ps[i][k] - ps[j][k]) ** 2 for k in range(3)) ** 0.5
                maxd = max(maxd, d)
        bones[b] = {'maxMoveCm': round(maxd * 100.0, 2)}
        if maxd * 100.0 > 1.0:
            ok_move = True
    max_face_dist = max(r.get('faceHeadDistCm', 999.0) for r in rows)
    report['animations']['evaluation'] = {
        'boneMotion': bones,
        'faceHeadDistMaxCm': round(max_face_dist, 3),
        'bodyPlaying': [r.get('bodyPlaying') for r in rows[-3:]],
        'facePlaying': [r.get('facePlaying') for r in rows[-3:]],
    }
    if not ok_move:
        report['errors'].append('animation_not_moving')
        return False
    if max_face_dist > 5.0:
        report['errors'].append('face_head_distance_too_large')
        return False
    if not all(r.get('bodyPlaying') and r.get('facePlaying') for r in rows[-3:]):
        report['errors'].append('animation_not_playing')
        return False
    return True


def on_tick(dt):
    global world, pie_requested, pie_request_wall, replayed, warm_start, last_sample
    now = now_wall()
    try:
        if finished:
            return
        if state == 'boot':
            if not pie_requested:
                request_pie()
                pie_requested = True
                pie_request_wall = now
                return
            gw = get_gw()
            if gw:
                pcs = unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.PlayerController)
                if pcs:
                    world = gw
                    spawn_showcase()
                    set_state('warm')
                    return
            if now - pie_request_wall > 45.0:
                fail('PIE world timeout')
            return

        if state == 'warm':
            if now - state_t >= 0.4 and not replayed:
                prep_anim(bc, body_anim)
                prep_anim(fc, face_anim)
                replayed = True
                warm_start = now
                last_sample = 0.0
                report['_samples'] = []
            if replayed:
                if last_sample == 0.0 or now - last_sample >= 0.1:
                    last_sample = now
                    head = bc.get_bone_transform('Bip001-Head', unreal.RelativeTransformSpace.RTS_WORLD).translation
                    fl = face.get_actor_location()
                    row = {
                        't': round(now - warm_start, 3),
                        'bones': {
                            b: v3(bc.get_bone_transform(b, unreal.RelativeTransformSpace.RTS_WORLD).translation)
                            for b in ('Bip001-Head', 'Bip001-L-Forearm', 'Bip001-R-Thigh')
                        },
                        'faceHeadDistCm': round(((fl.x - head.x) ** 2 + (fl.y - head.y) ** 2 + (fl.z - head.z) ** 2) ** 0.5 * 100.0, 3),
                        'bodyPlaying': bool(bc.is_playing()),
                        'facePlaying': bool(fc.is_playing()),
                    }
                    report['_samples'].append(row)
                if now - warm_start >= 2.2:
                    if not save_samples():
                        fail('animation validation failed')
                        return
                    set_state('shot_body')
                    begin_shot('girl001_body_front')
            return

        if state == 'shot_body':
            tick_shot()
            return

        if state == 'shot_face':
            if shot_ticks == 0:
                begin_shot('girl001_face_closeup')
            tick_shot()
            return

        if state == 'done':
            finish(True)
            return
    except Exception:
        report['errors'].append('exception in state %s: %s' % (state, traceback.format_exc()))
        finish(False)


def start():
    global cb_handle
    try:
        if RL is None:
            raise RuntimeError('RenderingLibrary not found')
        if not unreal.EditorLoadingAndSavingUtils.load_map(MAP):
            raise RuntimeError('load_map failed: ' + MAP)
        report['state'] = 'boot'
        save_report()
        cb_handle = unreal.register_slate_post_tick_callback(on_tick)
    except Exception:
        report['errors'].append('init error: ' + traceback.format_exc())
        finish(False)


start()
