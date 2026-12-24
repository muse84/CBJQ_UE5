"""M2 three-operator visual rig verification, captured in PIE.

Exercises the C++ UCBJQTeamSubsystem rig binding:
  - 3x SkeletalMeshActor bodies (girl001 DSH asset, girl002/girl007 imported)
  - 3x face SkeletalMeshActors attached to each body's Bip001-Head
  - BindSlotVisualRig + SwitchToSlotByIndex drive body/face visibility
  - body and face amination share one explicit clock (set_position)
  - normal/burst energy deltas and slot resource persistence across switches
  - lineup + per-active face close-ups through SceneCapture2D with ShowOnly.
Outputs Evidence/team3_rig/report.json and shots/*.png. No map is saved.
"""
import datetime
import json
import os
import time
import traceback

import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID_DIR = os.path.join(WORK_ROOT, 'Evidence', 'team3_rig')
SHOT_DIR = os.path.join(EVID_DIR, 'shots')
os.makedirs(SHOT_DIR, exist_ok=True)

MAP = '/Game/Maps/L_Dev_Lookdev'
LINEUP_LOCS = [(-120.0, 0.0, 0.0), (0.0, 0.0, 0.0), (120.0, 0.0, 0.0)]
REST_NAMES = {
    '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton': 'girl001',
    '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body_Skeleton': 'girl002',
    '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body_Skeleton': 'girl007',
}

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
    'rigs': [],
    'switches': [],
    'stateTest': {},
    'samples': [],
}
world = None
sub = None
slot_actors = []
rigs = []
loop_lens = []
cap = None
cap_comp = None
rt = None
state = 'boot'
state_t = time.monotonic()
pie_requested = False
pie_request_wall = 0.0
replayed = False
anim_t0 = 0.0
last_sample = 0.0
shot_ticks = 0
shot_index = -1
shot_plan = []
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
    for path in [os.path.join(EVID_DIR, 'report.json'), os.environ.get('CBJQ_PY_REPORT')]:
        if path:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(payload)


def fail(msg):
    report['errors'].append(str(msg))
    finish(False)


def finish(ok):
    global finished
    if finished:
        return
    finished = True
    report['ok'] = bool(ok and not report['errors'])
    save_report()
    try:
        unreal.unregister_slate_post_tick_callback(cb_handle)
    except Exception:
        pass
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass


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
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
        try:
            sm = a.get_editor_property('static_mesh_component').static_mesh
            if sm and '/Engine/BasicShapes/Plane' in str(sm.get_path_name()):
                a.set_actor_scale3d(unreal.Vector(80.0, 80.0, 1.0))
        except Exception:
            pass


def hide_previews():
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


def spawn_rigs():
    global world, sub, slot_actors, rigs, loop_lens
    sub = unreal.CBJQPythonBridge.get_team_subsystem(world)
    if sub is None:
        raise RuntimeError('get_team_subsystem returned None')
    sub.initialize_default_team()
    ok = sub.spawn_and_bind_slot_actors(unreal.load_class(None, '/Script/CBJQ.CBJQOperativeCharacter'))
    if not ok:
        raise RuntimeError('spawn_and_bind_slot_actors failed')
    slot_actors = list(sub.get_editor_property('slot_actors'))
    report['slotActors'] = [str(a.get_path_name()) if a else None for a in slot_actors]

    for i, spec in enumerate(RIGS):
        body_asset = unreal.load_asset(spec['body'])
        face_asset = unreal.load_asset(spec['face'])
        skel = unreal.load_asset(spec['skel'])
        body_anim = unreal.load_asset(spec['body_anim'])
        face_anim = unreal.load_asset(spec['face_anim'])
        if not all([body_asset, face_asset, skel, body_anim, face_anim]):
            raise RuntimeError('%s asset failed to load' % spec['girl'])
        loc = unreal.Vector(*LINEUP_LOCS[i])
        rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=270.0)
        body = unreal.CBJQPythonBridge.spawn_mesh_actor(world, body_asset, loc)
        face = unreal.CBJQPythonBridge.spawn_mesh_actor(world, face_asset, loc)
        if body is None or face is None:
            raise RuntimeError('%s spawn_mesh_actor failed' % spec['girl'])
        body.set_actor_location_and_rotation(loc, rot, False, True)
        face.set_actor_rotation(rot, False)
        bc = get_comp(body)
        fc = get_comp(face)
        if bc is None or fc is None:
            raise RuntimeError('%s skeletal component missing' % spec['girl'])
        body_mats = bind_mesh_materials(bc, body_asset, spec['mat_dir'], spec['body_prefix'])
        face_mats = bind_mesh_materials(fc, face_asset, spec['mat_dir'], spec['face_prefix'])
        prep_anim(bc, body_anim)
        prep_anim(fc, face_anim)

        face.attach_to_actor(body, 'Bip001-Head',
                             unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE,
                             unreal.AttachmentRule.KEEP_RELATIVE, False)
        face.set_actor_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, False)
        face.set_actor_relative_rotation(unreal.Rotator(0.0, 0.0, 0.0), False, False)
        qc = rest_q_conj(skel)
        try:
            face.root_component.set_editor_property('relative_rotation', qc.rotator())
        except Exception as exc:
            raise RuntimeError('%s relative_rotation failed: %s' % (spec['girl'], exc))
        attached = face.get_attach_parent_actor() == body
        if not attached:
            raise RuntimeError('%s face not attached to body' % spec['girl'])
        if not sub.bind_slot_visual_rig(i, body, face):
            raise RuntimeError('%s bind_slot_visual_rig failed' % spec['girl'])

        blen = float(body_anim.get_play_length())
        flen = float(face_anim.get_play_length())
        loop = min(blen, flen)
        if loop <= 0.1:
            raise RuntimeError('%s bad anim lengths body=%.3f face=%.3f' % (spec['girl'], blen, flen))
        loop_lens.append(loop)
        rigs.append({
            'spec': spec, 'body': body, 'face': face, 'bc': bc, 'fc': fc,
            'b_anim': body_anim, 'f_anim': face_anim, 'qconj': qc,
        })
        report['rigs'].append({
            'slot': i, 'girl': spec['girl'], 'body': body.get_path_name(), 'face': face.get_path_name(),
            'attached': bool(attached), 'restConj': [qc.x, qc.y, qc.z, qc.w],
            'bodyLen': round(blen, 4), 'faceLen': round(flen, 4), 'loopLen': round(loop, 4),
            'bodyMats': body_mats, 'faceMats': face_mats,
        })


def force_visible(rig, visible):
    try:
        rig['body'].set_actor_hidden_in_game(not visible)
        rig['face'].set_actor_hidden_in_game(not visible)
        rig['bc'].set_visibility(bool(visible), True)
        rig['fc'].set_visibility(bool(visible), True)
    except Exception as exc:
        report['warnings'].append('force_visible:' + str(exc))


def rig_vis_snapshot():
    rows = []
    for i, r in enumerate(rigs):
        try:
            rows.append({
                'slot': i,
                'bodyVisible': bool(r['bc'].is_visible()),
                'faceVisible': bool(r['fc'].is_visible()),
                'bodyHidden': bool(r['body'].get_editor_property('hidden')),
                'faceHidden': bool(r['face'].get_editor_property('hidden')),
            })
        except Exception as exc:
            rows.append({'slot': i, 'error': str(exc)})
    return rows


def check_visibility(expected, where):
    snap = rig_vis_snapshot()
    report.setdefault('visibilityChecks', []).append({'where': where, 'expected': expected, 'rows': snap})
    bad = []
    for row in snap:
        i = row['slot']
        want = (i == expected)
        if 'error' in row:
            bad.append(row)
            continue
        for key in ('bodyVisible', 'faceVisible'):
            if bool(row.get(key)) != want:
                bad.append(row)
                break
    if bad:
        report['errors'].append('visibility mismatch at %s expected=%s rows=%s' % (where, expected, snap))
        return False
    return True


def sync_anims(now):
    """Drive all body+face comps from the SAME per-rig clock to keep pose in sync."""
    for i, r in enumerate(rigs):
        t = (now - anim_t0) % max(0.05, loop_lens[i] - 0.01)
        for key in ('bc', 'fc'):
            try:
                r[key].set_position(float(t), False)
            except Exception as exc:
                if not any(str(exc) in w for w in report['warnings']):
                    report['warnings'].append('set_position(%s): %s' % (r['spec']['girl'], exc))


def animation_sample():
    rows = []
    for i, r in enumerate(rigs):
        head = r['bc'].get_bone_transform('Bip001-Head', unreal.RelativeTransformSpace.RTS_WORLD).translation
        fl = r['face'].get_actor_location()
        dist = ((fl.x - head.x) ** 2 + (fl.y - head.y) ** 2 + (fl.z - head.z) ** 2) ** 0.5 * 100.0
        rows.append({
            'slot': i, 'headFaceDistCm': round(dist, 4),
            'bodyPlaying': bool(r['bc'].is_playing()), 'facePlaying': bool(r['fc'].is_playing()),
        })
    return rows


def ensure_capture():
    global rt, cap, cap_comp
    if cap is not None:
        return
    rt = RL.create_render_target2d(
        world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
        unreal.LinearColor(0.015, 0.018, 0.028, 1.0), False, False)
    cap = unreal.CBJQPythonBridge.spawn_scene_capture(
        world, rt, unreal.Vector(0.0, -560.0, 90.0), unreal.Rotator(0.0, 0.0, 0.0))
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
    setup_show_only()


def setup_show_only():
    """Restrict the capture to rigs + scene lights/floor so preview proxies cannot appear."""
    try:
        keep = []
        for r in rigs:
            keep.extend([r['body'], r['face']])
        for cls in (unreal.DirectionalLight, unreal.SkyLight, unreal.StaticMeshActor,
                    unreal.PostProcessVolume, unreal.ExponentialHeightFog, unreal.SkyAtmosphere):
            for a in unreal.GameplayStatics.get_all_actors_of_class(world, cls):
                if a and 'MatineeCam' not in str(a.get_name()):
                    keep.append(a)
        # de-dup by path
        seen = set()
        uniq = []
        for a in keep:
            p = str(a.get_path_name()) if a else ''
            if p and p not in seen:
                seen.add(p)
                uniq.append(a)
        cap_comp.set_editor_property('show_only_actors', uniq)
        et = type(cap_comp.get_editor_property('primitive_render_mode'))
        opts = [getattr(et, k) for k in dir(et) if 'SHOW_ONLY' in k.upper() or 'SHOWONLY' in k.upper()]
        if opts:
            cap_comp.set_editor_property('primitive_render_mode', opts[0])
            report['showOnly'] = {'mode': str(opts[0]), 'count': len(uniq)}
        else:
            report['warnings'].append('SHOW_ONLY enum not found; relying on actor visibility')
    except Exception as exc:
        report['warnings'].append('show_only setup failed: ' + str(exc))


def resource_test():
    st = report['stateTest']
    sub.debug_grant_resources(100.0, 100.0)
    pre_n = float(sub.debug_get_resource(0, 'NormalEnergy'))
    pre_c = float(sub.debug_get_resource(0, 'CharacterEnergy'))
    r_normal = str(sub.debug_cast_skill(0, 'Normal', 1))
    mid_n = float(sub.debug_get_resource(0, 'NormalEnergy'))
    mid_c = float(sub.debug_get_resource(0, 'CharacterEnergy'))
    r_burst = str(sub.debug_cast_skill(0, 'Burst', 1))
    post_n = float(sub.debug_get_resource(0, 'NormalEnergy'))
    post_c = float(sub.debug_get_resource(0, 'CharacterEnergy'))
    st.update({
        'preNormal': pre_n, 'preCharacter': pre_c,
        'normalCast': r_normal, 'midNormal': mid_n, 'midCharacter': mid_c,
        'burstCast': r_burst, 'postNormal': post_n, 'postCharacter': post_c,
    })
    if abs((mid_n - pre_n) - (-4.0)) > 0.01:
        report['errors'].append('normal skill expected -4 NormalEnergy, got %.3f -> %.3f' % (pre_n, mid_n))
    if abs(post_c - (mid_c - 100.0)) > 0.01 and abs(post_c - mid_c) > 0.01:
        report['errors'].append('burst skill expected -100 CharacterEnergy or 0, got %.3f -> %.3f' % (mid_c, post_c))
    try:
        magic = sub.switch_to_slot_by_index(1)
        report['switches'].append({'to': 1, 'ok': bool(magic), 'active': int(sub.get_active_slot())})
    except Exception as exc:
        report['warnings'].append('switch1:' + str(exc))


def begin_shot(tag, activate):
    global shot_ticks, shot_tag, shot_act
    ensure_capture()
    shot_tag = tag
    shot_act = activate
    shot_ticks = 0
    if activate is not None:
        ok = bool(sub.switch_to_slot_by_index(activate))
        active = int(sub.get_active_slot())
        report['switches'].append({'to': activate, 'ok': ok, 'active': active})
        if not ok or active != activate:
            raise RuntimeError('switch_to_slot_by_index(%s) failed (active=%s)' % (activate, active))
        check_visibility(activate, 'after_switch_%d_%s' % (activate, tag))
    if tag == 'team3_lineup':
        for r in rigs:
            force_visible(r, True)
        cam_loc, target, fov = (0.0, -560.0, 90.0), (0.0, 0.0, 86.0), 34.0
    else:
        i = activate if activate is not None else int(sub.get_active_slot())
        fl = rigs[i]['face'].get_actor_location()
        center_z = float(fl.z) + 8.0
        cam_loc = (float(fl.x), float(fl.y) - 95.0, center_z + 1.5)
        target = (float(fl.x), float(fl.y), center_z)
        fov = 26.0
    shot = {'tag': tag, 'activate': activate, 'camLoc': list(cam_loc), 'target': list(target), 'fov': fov}
    report['shots'].append(shot)
    cap.set_actor_location_and_rotation(
        unreal.Vector(*cam_loc),
        unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*cam_loc), unreal.Vector(*target)),
        False, True)
    cap_comp.set_editor_property('fov_angle', float(fov))
    report['previewsHidden'] = hide_previews()
    report['last_step'] = 'begin_shot:' + tag
    save_report()


def tick_shot(now):
    global shot_ticks
    sync_anims(now)
    shot = report['shots'][-1]
    shot_ticks += 1
    if shot_ticks == 2:
        report['last_step'] = 'before_capture:' + shot['tag']
        save_report()
        cap_comp.capture_scene()
    if shot_ticks == 5:
        out_name = shot['tag'] + '.png'
        report['last_step'] = 'before_export:' + shot['tag']
        save_report()
        try:
            RL.export_render_target(world, rt, SHOT_DIR, out_name)
        except Exception:
            report['errors'].append('export_exception:' + shot['tag'])
            shot['exception'] = traceback.format_exc()
        time.sleep(0.15)
        path = os.path.join(SHOT_DIR, out_name)
        shot['file'] = path
        shot['exists'] = os.path.exists(path)
        shot['bytes'] = os.path.getsize(path) if shot['exists'] else 0
        if not shot['exists'] or shot['bytes'] < 10000:
            report['errors'].append('shot_missing_or_tiny:' + shot['tag'])
        report['last_step'] = 'after_export:' + shot['tag']
        save_report()
        advance_shot()


def advance_shot():
    global shot_index
    shot_index += 1
    plan = [
        ('team3_lineup', None),
        ('girl002_closeup', 1),
        ('girl007_closeup', 2),
        ('girl001_closeup', 0),
    ]
    try:
        if shot_tag == 'team3_lineup':
            # lineup force-visible must be reset by C++ switch when moving to slot 1
            begin_shot('girl002_closeup', 1)
        elif shot_tag == 'girl002_closeup':
            begin_shot('girl007_closeup', 2)
        elif shot_tag == 'girl007_closeup':
            begin_shot('girl001_closeup', 0)
        else:
            # final: verify slot0 state survived the 0 -> 1 -> 2 -> 0 cycle
            st = report['stateTest']
            fin_n = float(sub.debug_get_resource(0, 'NormalEnergy'))
            fin_c = float(sub.debug_get_resource(0, 'CharacterEnergy'))
            st['finalNormalAfterCycle'] = fin_n
            st['finalCharacterAfterCycle'] = fin_c
            if abs(fin_n - st.get('postNormal', fin_n)) > 0.01:
                report['errors'].append('NormalEnergy not preserved across switch cycle: %.3f vs %.3f' % (fin_n, st.get('postNormal', -1)))
            if abs(fin_c - st.get('postCharacter', fin_c)) > 0.01:
                report['errors'].append('CharacterEnergy not preserved across switch cycle: %.3f vs %.3f' % (fin_c, st.get('postCharacter', -1)))
            check_visibility(0, 'after_cycle_return')
            report['activeAtEnd'] = int(sub.get_active_slot())
            set_state('done')
    except Exception:
        report['errors'].append('advance_shot exception: ' + traceback.format_exc())
        finish(False)


def on_tick(dt):
    global world, pie_requested, pie_request_wall, replayed, anim_t0, last_sample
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
                    spawn_rigs()
                    setup_front_lighting()
                    report['previewsHiddenAtSpawn'] = hide_previews()
                    set_state('warm')
                    return
            if now - pie_request_wall > 45.0:
                fail('PIE world timeout')
            return

        if state == 'warm':
            if now - state_t < 0.5:
                return
            if not replayed:
                for r in rigs:
                    prep_anim(r['bc'], r['b_anim'])
                    prep_anim(r['fc'], r['f_anim'])
                replayed = True
                anim_t0 = now
                last_sample = 0.0
                report['warmReplayAt'] = round(now - state_t, 3)
                save_report()
            sync_anims(now)
            if last_sample == 0.0 or now - last_sample >= 0.12:
                last_sample = now
                rows = animation_sample()
                for row in rows:
                    row['t'] = round(now - anim_t0, 3)
                    report['samples'].append(row)
            if now - anim_t0 >= 1.8:
                # validate animation + visibility
                max_dist = max([s['headFaceDistCm'] for s in report['samples']] or [999.0])
                report['animation'] = {
                    'samples': len(report['samples']),
                    'maxHeadFaceDistCm': max_dist,
                    'allBodyPlaying': all(s['bodyPlaying'] for s in report['samples']),
                    'allFacePlaying': all(s['facePlaying'] for s in report['samples']),
                }
                if max_dist > 5.0:
                    report['errors'].append('head-face distance too large: %.3f cm' % max_dist)
                if not (report['animation']['allBodyPlaying'] and report['animation']['allFacePlaying']):
                    report['errors'].append('animation not playing for some rig')
                check_visibility(0, 'initial_active')
                resource_test()
                if state != 'shot':
                    # resource_test's internal switch to 1: switch back to 0 for the lineup baseline
                    sub.switch_to_slot_by_index(0)
                    report['switches'].append({'to': 0, 'active': int(sub.get_active_slot()), 'note': 'reset before lineup'})
                    check_visibility(0, 'before_lineup')
                    begin_shot('team3_lineup', None)
                    set_state('shot')
            return

        if state == 'shot':
            tick_shot(now)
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
