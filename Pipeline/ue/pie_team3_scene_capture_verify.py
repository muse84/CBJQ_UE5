import json
import math
import os
import time
import traceback
import unreal

REPORT_PATH = os.environ.get('CBJQ_PY_REPORT', r'G:\CBJQ_UE5\Evidence\pie_team3_visual.json')
IMPORT_REPORT = r'G:\CBJQ_UE5\Evidence\team3_import\report.json'
SHOT_DIR = r'G:\CBJQ_UE5\Evidence\pie_shots'
os.makedirs(SHOT_DIR, exist_ok=True)

RL = None
for _n in dir(unreal):
    _o = getattr(unreal, _n)
    if hasattr(_o, 'create_render_target2d') and hasattr(_o, 'export_render_target'):
        RL = _o
        break
assert RL is not None, 'RenderingLibrary not found'

report = {'ok': False, 'state': 'boot', 'startedAt': time.time(), 'errors': [], 'screenshots': [],
          'animationSamples': {}, 'switching': {}, 'skills': {}}
world = None
pc = None
sub = None
groups = {}
slot_actors = []
face_actors = []
weapon_actors = []
body_anims = {}
face_anims = {}
head_rest_q = {}
face_rest_q = {}
probe_face_offset = None
bone_name_cache = {}
cb_handle = None
finished = False
pie_requested = False
rt = None
cap_actor = None
cap_comp = None
shot_job = None
show_all = True
state = 'boot'
state_t = time.monotonic()
replayed = False
warm_start = 0.0
turn_steps = 0
turn_attempts = 0
last_turn_wall = 0.0


def save_report():
    tmp = REPORT_PATH + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(tmp, REPORT_PATH)


def v3(v):
    return [float(v.x), float(v.y), float(v.z)]


def q4(q):
    return [float(q.x), float(q.y), float(q.z), float(q.w)]


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def q_angle(a, b):
    d = abs(a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + a[3]*b[3])
    return math.degrees(2.0 * math.acos(max(-1.0, min(1.0, d))))


def norm2(x, y):
    l = math.hypot(x, y)
    return (x / l, y / l) if l > 1e-6 else (0.0, -1.0)


def setup_front_lighting():
    report['lightSetup'] = []
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight):
        a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(100.0, -450.0, 420.0), unreal.Vector(0.0, 0.0, 120.0)), False)
        for dc in a.get_components_by_class(unreal.DirectionalLightComponent):
            for prop, val in (('intensity', 9.0), ('cast_shadows', False), ('dynamic_shadow_distance_movable_light', 100.0)):
                try:
                    dc.set_editor_property(prop, val)
                except Exception as e:
                    report.setdefault('lightErrors', []).append(prop + ': ' + str(e))
            report['lightSetup'].append(('sun', float(dc.get_editor_property('intensity'))))
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SkyLight):
        for sc in a.get_components_by_class(unreal.SkyLightComponent):
            try:
                sc.set_editor_property('intensity', 3.5)
            except Exception as e:
                report.setdefault('lightErrors', []).append('sky: ' + str(e))


def set_state(name):
    global state, state_t
    state = name
    report['state'] = name
    state_t = time.monotonic()


def get_mesh_comp(actor):
    comps = actor.get_components_by_class(unreal.SkeletalMeshComponent)
    assert comps, 'no SkeletalMeshComponent'
    return comps[0]


def bw(bcx, name):
    return bcx.get_bone_transform(name, unreal.RelativeTransformSpace.RTS_WORLD).translation


def bone_names(bcx):
    if bcx not in bone_name_cache:
        out = []
        try:
            for i in range(int(bcx.get_num_bones())):
                out.append(str(bcx.get_bone_name(i)))
        except Exception:
            pass
        bone_name_cache[bcx] = out
    return bone_name_cache[bcx]


def toe_forward(bcx):
    names = bone_names(bcx)
    feet = [n for n in names if 'foot' in n.lower()]
    toes = [n for n in names if 'toe' in n.lower()]
    vecs, zs = [], []
    for fn in feet:
        try:
            fp = bw(bcx, fn)
            zs.append(float(fp.z))
        except Exception:
            continue
        fl = fn.lower()
        side = 'l' if ('bip001-l' in fl or 'l-foot' in fl) else ('r' if ('bip001-r' in fl or 'r-foot' in fl) else None)
        best, bd = None, 1e9
        for tn in toes:
            tl = tn.lower()
            if side and not (f'bip001-{side}' in tl or f'{side}-' in tl):
                continue
            try:
                tp = bw(bcx, tn)
            except Exception:
                continue
            d = math.hypot(float(tp.x - fp.x), float(tp.y - fp.y))
            if d > 1.0 and d < bd:
                bd, best = d, tp
        if best is not None and bd < 35.0:
            dx, dy = float(best.x - fp.x), float(best.y - fp.y)
            l = math.hypot(dx, dy)
            if l > 1e-3:
                vecs.append((dx / l, dy / l))
    fx, fy = (0.0, 0.0)
    for vx, vy in vecs:
        fx += vx
        fy += vy
    fx, fy = norm2(fx, fy)
    return fx, fy, (float(min(zs)) if zs else None), {'feet': len(feet), 'toes': len(toes), 'paired': len(vecs)}


def hide_previews():
    destroyed = 0
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    except Exception:
        return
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
                    if sm and ('MatineeCam' in str(sm.get_name()) or 'MatineeCam' in str(sm.get_path_name())):
                        cc.set_editor_property('static_mesh', None)
                        try: cc.set_static_mesh(None)
                        except Exception: pass
                        cc.set_visibility(False, True)
                        cleared = True
                except Exception:
                    pass
                if cleared:
                    destroyed += 1
        except Exception:
            pass
    report['proxyComponentsDestroyed'] = destroyed


def disable_movement():
    for ba in slot_actors:
        try:
            for mc in ba.get_components_by_class(unreal.CharacterMovementComponent):
                try:
                    mc.set_movement_mode(unreal.MovementMode.MOVE_NONE)
                except Exception:
                    pass
                mc.set_component_tick_enabled(False)
        except Exception:
            pass


def get_gw():
    try:
        return unreal.EditorLevelLibrary.get_game_world()
    except Exception:
        return None


def request_pie():
    try:
        unreal.EditorLevelLibrary.editor_request_begin_play()
    except Exception:
        s = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        s.editor_request_begin_play()


def collect_paths(o, out):
    if isinstance(o, dict):
        if isinstance(o.get('path'), str):
            out.append(o['path'])
        for v in o.values():
            collect_paths(v, out)
    elif isinstance(o, list):
        for v in o:
            collect_paths(v, out)


def group_paths(gi, kind):
    out = []
    collect_paths(gi.get('animations', {}), out)
    token = '/Animations/%s/' % kind
    return sorted(set(p.split('.')[0] for p in out if isinstance(p, str) and token in p))


def pick(paths, needle):
    for p in paths:
        if needle.lower() in os.path.basename(p).lower():
            return p
    return paths[0] if paths else None


def obj_ref(path):
    p = str(path).split('.')[0]
    return p + '.' + p.rsplit('/', 1)[-1]


def sync_pose():
    try:
        active = int(sub.get_active_slot())
    except Exception:
        active = 0
    for i, ba in enumerate(slot_actors):
        bcx = get_mesh_comp(ba)
        bh = bcx.get_bone_transform('Bip001-Head', unreal.RelativeTransformSpace.RTS_WORLD)
        qa = q4(bh.rotation)
        fa = face_actors[i]
        if i not in head_rest_q:
            head_rest_q[i] = qa
            fr = fa.get_actor_rotation().quaternion()
            face_rest_q[i] = (float(fr.x), float(fr.y), float(fr.z), float(fr.w))
        qd = qmul(qa, qconj(head_rest_q[i]))
        fq = qmul(qd, face_rest_q[i])
        if probe_face_offset is not None and i == 0:
            oq = unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(probe_face_offset)).quaternion()
            fq = qmul((float(oq.x), float(oq.y), float(oq.z), float(oq.w)), fq)
            try:
                fa.set_actor_hidden_in_game(False)
            except Exception:
                pass
        fa.set_actor_location_and_rotation(bh.translation, unreal.Quat(fq[0], fq[1], fq[2], fq[3]).rotator(), False, True)
        try:
            ba.set_actor_hidden_in_game(False if show_all else (i != active))
            bcx.set_visibility(True if show_all else (i == active), True)
            fa.set_actor_hidden_in_game(not (show_all or i == active))
        except Exception:
            pass

        # Weapon follows right hand, aligned with measured toe forward (barrel forward = hand-to-target).
        wt = bcx.get_bone_transform('Bip001-R-Hand', unreal.RelativeTransformSpace.RTS_WORLD)
        fx, fy, _, _ = toe_forward(bcx)
        tgt = unreal.Vector(wt.translation.x + fx * 100.0, wt.translation.y + fy * 100.0, wt.translation.z + 5.0)
        brot = unreal.MathLibrary.find_look_at_rotation(wt.translation, tgt)
        wa = weapon_actors[i]
        sm = wa.get_editor_property('static_mesh_component').get_editor_property('static_mesh')
        ex = sm.get_bounds().box_extent
        dims = [abs(float(ex.x)), abs(float(ex.y)), abs(float(ex.z))]
        axis = max(range(3), key=lambda k: dims[k])
        # Map model's local barrel axis to brot's local X (+forward).
        if axis == 2:
            qoff = unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0).quaternion()
        elif axis == 1:
            qoff = unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0).quaternion()
        else:
            qoff = unreal.Quat(0.0, 0.0, 0.0, 1.0)
        qb = brot.quaternion()
        qb = (float(qb.x), float(qb.y), float(qb.z), float(qb.w))
        qo = (float(qoff.x), float(qoff.y), float(qoff.z), float(qoff.w))
        gq = qmul(qb, qo)
        # Compute world vector corresponding to model's barrel axis for pivot pull.
        local_axis = (1.0, 0.0, 0.0) if axis == 0 else ((0.0, 1.0, 0.0) if axis == 1 else (0.0, 0.0, 1.0))
        bdir = qrot_vec(gq, local_axis)
        pull = min(12.0, max(3.0, dims[axis] * 0.2))
        wp = unreal.Vector(wt.translation.x - bdir[0] * pull, wt.translation.y - bdir[1] * pull, wt.translation.z - bdir[2] * pull)
        wa.set_actor_location_and_rotation(wp, unreal.Quat(gq[0], gq[1], gq[2], gq[3]).rotator(), False, True)
        wa.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))


def qrot_vec(q, v):
    u = (q[0], q[1], q[2])
    s = q[3]
    uv = u[0]*v[0] + u[1]*v[1] + u[2]*v[2]
    uu = u[0]*u[0] + u[1]*u[1] + u[2]*u[2]
    ux = u[1]*v[2] - u[2]*v[1]
    uy = u[2]*v[0] - u[0]*v[2]
    uz = u[0]*v[1] - u[1]*v[0]
    k = 2.0 * uv
    m = s * s - uu
    return (k*u[0] + m*v[0] + 2.0*s*ux, k*u[1] + m*v[1] + 2.0*s*uy, k*u[2] + m*v[2] + 2.0*s*uz)


def ensure_cap():
    global rt, cap_actor, cap_comp
    if rt is None:
        rt = RL.create_render_target2d(world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                       unreal.LinearColor(0.015, 0.018, 0.028, 1.0), False, False)
    if cap_actor is None:
        cap_actor = unreal.CBJQPythonBridge.spawn_scene_capture(world, rt, unreal.Vector(0.0, -600.0, 150.0), unreal.Rotator(0.0, 0.0, 0.0))
        assert cap_actor is not None, 'SpawnSceneCapture returned None'
        cap_comp = cap_actor.get_component_by_class(unreal.SceneCaptureComponent2D)
        assert cap_comp is not None
        cap_comp.set_editor_property('capture_every_frame', False)
        cap_comp.set_editor_property('capture_on_movement', False)
    try:
        ps = cap_comp.get_editor_property('post_process_settings')
        for prop, val in (('override_auto_exposure_bias', True), ('auto_exposure_bias', 1.0),
                          ('override_auto_exposure_min_brightness', True), ('auto_exposure_min_brightness', 1.0),
                          ('override_auto_exposure_max_brightness', True), ('auto_exposure_max_brightness', 16.0)):
            try:
                ps.set_editor_property(prop, val)
            except Exception as ex2:
                report.setdefault('exposurePropErrors', []).append('struct.' + prop + ': ' + str(ex2))
        cap_comp.set_editor_property('post_process_settings', ps)
        report['capExposureDebug'] = {'mode': 'post_process_settings', 'bias': float(ps.get_editor_property('auto_exposure_bias'))}
    except Exception as e0:
        report['capExposureDebug'] = {'mode': 'failed', 'err': str(e0)}
        try:
            cnames = [m for m in dir(cap_comp) if 'post' in m.lower() or 'expos' in m.lower()]
            report['capExposureDebug']['dirCandidates'] = cnames[:60]
        except Exception:
            pass
    try:
        unreal.SystemLibrary.execute_console_command(world, 'r.DefaultFeature.AutoExposure 0')
    except Exception as e1:
        report.setdefault('exposurePropErrors', []).append('cvar: ' + str(e1))


def shot_env():
    env = []
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
        try:
            if '/Engine/BasicShapes/Plane' in str(a.get_editor_property('static_mesh_component').static_mesh.get_path_name()):
                env.append(a)
        except Exception:
            pass
    for cls in (unreal.DirectionalLight, unreal.SkyLight, unreal.PostProcessVolume, unreal.SkyAtmosphere, unreal.ExponentialHeightFog):
        try:
            env.extend(list(unreal.GameplayStatics.get_all_actors_of_class(world, cls)))
        except Exception:
            pass
    return env


def queue_shot(tag, loc, tgt, fov, next_state, show_actors=None):
    global shot_job
    ensure_cap()
    cap_comp.set_editor_property('fov_angle', float(fov))
    cap_actor.set_actor_location_and_rotation(unreal.Vector(*loc), unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*loc), unreal.Vector(*tgt)), False, True)
    before = set(os.listdir(SHOT_DIR))
    shot_job = {'tag': tag, 'ticks': 0, 'next': next_state, 'before': before,
                'loc': list(loc), 'rot': unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*loc), unreal.Vector(*tgt)), 'show': list(show_actors) if show_actors else []}


def tick_shot_job():
    global shot_job
    j = shot_job
    j['ticks'] += 1
    sync_pose()
    hide_previews()
    cap_actor.set_actor_location_and_rotation(unreal.Vector(*j['loc']), j['rot'], False, True)
    if j.get('show'):
        try:
            cap_comp.set_editor_property('show_only_actors', list(j['show']))
        except Exception as e:
            report.setdefault('showOnlyErrors', []).append('actors: ' + str(e))
    try:
        et = type(cap_comp.get_editor_property('primitive_render_mode'))
        opts = [getattr(et, k) for k in dir(et) if 'SHOW_ONLY' in k.upper() or 'SHOWONLY' in k.upper()]
        if opts:
            cap_comp.set_editor_property('primitive_render_mode', opts[0])
    except Exception as e:
        report.setdefault('showOnlyErrors', []).append('mode: ' + str(e))
    if j['ticks'] == 2:
        cap_comp.capture_scene()
    if j['ticks'] < 5:
        return
    try:
        RL.export_render_target(world, rt, SHOT_DIR, j['tag'] + '.png')
    except Exception as e:
        report['errors'].append('export failed: %s' % e)
    after = set(os.listdir(SHOT_DIR))
    created = sorted([f for f in (after - j['before']) if f.lower().endswith('.png')])
    if not created:
        # Fallback most recently modified PNG.
        allp = [os.path.join(SHOT_DIR, f) for f in after if f.lower().endswith('.png')]
        latest = max(allp, key=os.path.getmtime) if allp else None
        files = [latest] if latest else []
    else:
        files = [os.path.join(SHOT_DIR, f) for f in created]
    report['screenshots'].append({'tag': j['tag'], 'files': [{'path': f, 'bytes': os.path.getsize(f) if os.path.isfile(f) else 0} for f in files]})
    nxt = j['next']
    shot_job = None
    set_state(nxt)


def calibrate_once():
    infos = []
    for i, ba in enumerate(slot_actors):
        bcx = get_mesh_comp(ba)
        fx, fy, minz, meta = toe_forward(bcx)
        yaw_now = math.degrees(math.atan2(fy, fx))
        diff = (-90.0 - yaw_now + 180.0) % 360.0 - 180.0
        oy = float(ba.get_actor_rotation().yaw)
        p = ba.get_actor_location()
        dz = (8.0 - minz) if minz is not None else 0.0
        fx_pos = (0.0, -170.0, 170.0)[i]
        ba.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=oy + diff), False)
        ba.set_actor_location(unreal.Vector(fx_pos, 0.0, float(p.z) + dz), False, True)
        infos.append({'slot': i, 'yawBefore': round(yaw_now, 1), 'deltaYaw': round(diff, 1), 'minFootBefore': minz, 'dz': round(dz, 2), 'meta': meta})
    disable_movement()
    report['lastCalibration'] = infos


def front_camera_pose(bcx, dist, target_drop, side_off=0.0):
    hp = bw(bcx, 'Bip001-Head')
    fx, fy, _, _ = toe_forward(bcx)
    rx, ry = -fy, fx
    loc = (float(hp.x) + fx*dist + rx*side_off, float(hp.y) + fy*dist + ry*side_off, float(hp.z) + 3.0)
    tgt = (float(hp.x), float(hp.y), float(hp.z) + target_drop)
    return loc, tgt, (fx, fy)


def finish(ok):
    global finished
    if finished:
        return
    finished = True
    good_shots = sum(1 for s in report['screenshots'] for f in s['files'] if f['bytes'] > 10000)
    report['ok'] = bool(ok and not report['errors'] and good_shots >= 3)
    report['validShotFileCount'] = good_shots
    report['finishedAt'] = time.time()
    save_report()
    try:
        unreal.unregister_slate_post_tick_callback(cb_handle)
    except Exception:
        pass
    unreal.SystemLibrary.quit_editor()


def fail(msg):
    report['errors'].append(str(msg))
    finish(False)


def on_tick(dt):
    global pie_requested, world, pc, sub, replayed, warm_start, turn_steps, turn_attempts, last_turn_wall
    now = time.monotonic()
    try:
        if shot_job is not None:
            tick_shot_job()
            return

        if state == 'boot':
            if not pie_requested:
                request_pie()
                pie_requested = True
            gw = get_gw()
            if not gw:
                if now - report['startedAt'] > 30.0:
                    fail('PIE world timeout')
                return
            pcs = unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.PlayerController)
            if not pcs:
                return
            world, pc = gw, pcs[0]
            imp = json.load(open(IMPORT_REPORT, encoding='utf-8-sig'))
            gr = imp['groups']
            keys = sorted(k for k in gr if k.startswith('girl'))
            groups.update({k: gr[k] for k in keys})

            sub = unreal.CBJQPythonBridge.get_team_subsystem(world)
            assert sub is not None
            sub.initialize_default_team()
            assert sub.spawn_and_bind_slot_actors(unreal.load_class(None, '/Script/CBJQ.CBJQOperativeCharacter'))
            slot_actors.extend(list(sub.get_editor_property('slot_actors')))
            assert len(slot_actors) == 3

            # Enlarge floor.
            for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
                try:
                    if '/Engine/BasicShapes/Plane' in str(a.get_editor_property('static_mesh_component').static_mesh.get_path_name()):
                        a.set_actor_scale3d(unreal.Vector(80.0, 80.0, 1.0))
                except Exception:
                    pass

            locs = [(0.0, 0.0, 90.0), (-170.0, 0.0, 90.0), (170.0, 0.0, 90.0)]
            for i, gn in enumerate(keys):
                gi = groups[gn]
                ba = slot_actors[i]
                ba.set_actor_location(unreal.Vector(*locs[i]), False, True)
                assert ba.set_operative_mesh_from_soft_path(obj_ref(gi['bodyMesh']))
                bp = pick(group_paths(gi, 'Body'), 'base_run_loop')
                fp = pick(group_paths(gi, 'Face'), 'idle01')
                body_anims[gn] = unreal.load_asset(bp)
                face_anims[gn] = unreal.load_asset(fp)
                assert body_anims[gn] and face_anims[gn]

                fa = unreal.CBJQPythonBridge.spawn_mesh_actor(world, unreal.load_asset(obj_ref(gi['faceMesh'])), unreal.Vector(*locs[i]))
                assert fa is not None
                face_actors.append(fa)
                wa = unreal.CBJQPythonBridge.spawn_prop_actor(world, unreal.load_asset(obj_ref(gi['weaponStaticMesh'])), unreal.Vector(*locs[i]))
                assert wa is not None
                weapon_actors.append(wa)
                wa.get_editor_property('static_mesh_component').set_editor_property('static_mesh', unreal.load_asset(obj_ref(gi['weaponStaticMesh'])))

                bcx, fcx = get_mesh_comp(ba), get_mesh_comp(fa)
                for comp, anim in ((bcx, body_anims[gn]), (fcx, face_anims[gn])):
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
                        comp.set_editor_property('visibility_based_anim_tick_option', unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
                    except Exception:
                        pass

            disable_movement()
            setup_front_lighting()
            hide_previews()
            sync_pose()
            report['groupOrder'] = keys
            set_state('baseline')
            return

        if state == 'baseline':
            disable_movement()
            keys = report['groupOrder']
            if now - state_t >= 0.4 and not replayed:
                for i, gn in enumerate(keys):
                    bcx = get_mesh_comp(slot_actors[i])
                    bcx.play_animation(body_anims[gn], True)
                    bcx.set_play_rate(1.0)
                    fcx = get_mesh_comp(face_actors[i])
                    fcx.play_animation(face_anims[gn], True)
                    fcx.set_play_rate(1.0)
                replayed = True
                warm_start = now
            sync_pose()
            hide_previews()
            if not replayed or now - warm_start < 2.2:
                if replayed and (not report.get('lastSampleWall') or now - report['lastSampleWall'] >= 0.1):
                    report['lastSampleWall'] = now
                    for i, gn in enumerate(keys):
                        bcx = get_mesh_comp(slot_actors[i])
                        row = {'playing': bool(bcx.is_playing()), 'worldT': float(unreal.GameplayStatics.get_time_seconds(world)), 'bones': {}}
                        for b in ('Bip001-L-Forearm', 'Bip001-R-Thigh', 'Bip001-Head'):
                            tr = bcx.get_bone_transform(b, unreal.RelativeTransformSpace.RTS_WORLD)
                            row['bones'][b] = {'p': v3(tr.translation), 'q': q4(tr.rotation)}
                        fpos = v3(face_actors[i].get_actor_location())
                        row['faceDistCm'] = math.sqrt(sum((a - c)**2 for a, c in zip(fpos, row['bones']['Bip001-Head']['p']))) * 100.0
                        report.setdefault('_samples', {}).setdefault(gn, []).append(row)
                return

            ok_all = True
            for gn in keys:
                ss = report.get('_samples', {}).get(gn, [])
                bones = {}
                for b in ('Bip001-L-Forearm', 'Bip001-R-Thigh', 'Bip001-Head'):
                    ps = [x['bones'][b]['p'] for x in ss]
                    qs = [x['bones'][b]['q'] for x in ss]
                    maxd = max((math.sqrt(sum((u - v)**2 for u, v in zip(p1, p2))) for p1 in ps for p2 in ps), default=0.0) * 100.0
                    maxang = max((q_angle(q1, q2) for q1 in qs for q2 in qs), default=0.0)
                    bones[b] = {'maxMoveCm': round(maxd, 2), 'maxAngleDeg': round(maxang, 2)}
                fd = max((x['faceDistCm'] for x in ss), default=999.0)
                good = len(ss) >= 8 and any(v['maxMoveCm'] > 2.0 or v['maxAngleDeg'] > 3.0 for v in bones.values()) and fd < 5.0
                ok_all = ok_all and good
                report['animationSamples'][gn] = {'sampleCount': len(ss), 'bones': bones, 'maxFaceHeadDistCm': round(fd, 4), 'ok': good}
            report.pop('_samples', None)
            if not ok_all:
                fail('baseline failed')
                return

            for i, gn in enumerate(keys):
                ip = pick(group_paths(groups[gn], 'Body'), 'base_idle01')
                bcx = get_mesh_comp(slot_actors[i])
                bcx.play_animation(unreal.load_asset(ip), True)
                bcx.set_play_rate(1.0)
            turn_steps = 0
            turn_attempts += 1
            last_turn_wall = 0.0
            set_state('turn')
            return

        if state == 'turn':
            if now - last_turn_wall >= 0.35:
                last_turn_wall = now
                calibrate_once()
                turn_steps += 1
                if turn_steps >= 6:
                    set_state('verify_front')
            return

        if state == 'verify_front':
            disable_movement()
            sync_pose()
            if now - state_t < 0.5:
                return
            dots = []
            for ba in slot_actors:
                fx, fy, minz, _ = toe_forward(get_mesh_comp(ba))
                dots.append(round(-fy, 4))  # dot with (0,-1)
            report['frontDots'] = dots
            if min(dots) < 0.85 and turn_attempts < 4:
                turn_steps = 0
                last_turn_wall = 0.0
                set_state('turn')
                return
            if os.environ.get('CBJQ_FACE_PROBE', '') == '1':
                report['probeIndex'] = 0
                set_state('face_probe')
                return
            loc, tgt = (0.0, -640.0, 155.0), (0.0, 0.0, 112.0)
            for fa in face_actors:
                fa.set_actor_hidden_in_game(False)
            queue_shot('01_team3_front_lineup', loc, tgt, 36.0, 'closeup', slot_actors + face_actors + weapon_actors + shot_env())
            return

        if state == 'face_probe':
            global probe_face_offset
            offs = [0.0, 90.0, 180.0, 270.0]
            idx = int(report.get('probeIndex', 0))
            if idx >= len(offs):
                probe_face_offset = 0.0
                finish(True)
                return
            probe_face_offset = offs[idx]
            report['probeNext'] = idx + 1
            report['probeOffsetsUsed'] = offs[:idx + 1]
            # Also rotate probe to a calibrated offset relative to face actor; run queue.
            loc, tgt, _ = front_camera_pose(get_mesh_comp(slot_actors[0]), 155.0, -16.0, 0.0)
            nx = 'face_probe_step' if idx < len(offs) - 1 else 'face_probe_end'
            queue_shot('face_probe_yaw_%d' % int(offs[idx]), loc, tgt, 38.0, nx, [slot_actors[0], face_actors[0]] + shot_env())
            return

        if state == 'face_probe_step':
            report['probeIndex'] = int(report.get('probeNext', 1))
            # probeIndex was set to current idx before queue, advance here
            set_state('face_probe')
            return

        if state == 'face_probe_end':
            finish(True)
            return

        if state == 'closeup':
            loc, tgt, f0 = front_camera_pose(get_mesh_comp(slot_actors[0]), 245.0, -26.0, 14.0)
            report['closeupForward'] = list(f0)
            queue_shot('02_girl001_front_closeup', loc, tgt, 38.0, 'tests', [slot_actors[0], face_actors[0], weapon_actors[0]] + shot_env())
            return

        if state == 'tests':
            seq, poss = [], []
            for target in (1, 2, 0):
                ok = sub.switch_to_slot_by_index(target)
                seq.append({'target': target, 'ok': bool(ok), 'active': int(sub.get_active_slot())})
                pawn = (pc.get_controlled_pawn() if hasattr(pc, 'get_controlled_pawn') else pc.pawn)
                poss.append(str(pawn.get_path_name()) if pawn else None)
            report['switching'] = {'sequence': seq, 'possessedPawns': poss}
            if not all(x['ok'] and x['active'] == x['target'] for x in seq) or 'CBJQOperativeCharacter' not in str(poss[-1]):
                fail('switch failed: ' + json.dumps(report['switching']))
                return

            sub.debug_grant_resources(50.0, 100.0)
            nb, bb = float(sub.debug_get_resource(0, 'NormalEnergy')), float(sub.debug_get_resource(0, 'CharacterEnergy'))
            n1 = str(sub.debug_cast_skill(0, 'Normal', 1))
            na = float(sub.debug_get_resource(0, 'NormalEnergy'))
            b1 = str(sub.debug_cast_skill(0, 'Burst', 1))
            baft = float(sub.debug_get_resource(0, 'CharacterEnergy'))
            sub.debug_grant_resources(0.0, 100.0)
            brein = float(sub.debug_get_resource(0, 'CharacterEnergy'))
            b2 = str(sub.debug_cast_skill(0, 'Burst', 1))
            sub.switch_to_slot_by_index(1)
            away = float(sub.debug_get_resource(0, 'NormalEnergy'))
            sub.switch_to_slot_by_index(0)
            back = float(sub.debug_get_resource(0, 'NormalEnergy'))
            report['skills'] = {'normalBefore': nb, 'normalAfterFirst': na, 'normalResult': n1, 'burstBefore': bb,
                                'burstAfterFirst': baft, 'burstResult1': b1, 'burstAfterReinject': brein,
                                'burstResult2': b2, 'slot0EnergyAfterSwitchCycle': [away, back]}
            skill_ok = (3.9 <= nb - na <= 4.1 and 'Success=1' in n1 and bb - baft >= 99.0 and baft == 0.0
                        and 'Success=1' in b1 and 'Success=0' in b2 and 'Marked=1' in b2 and abs(away - back) < 1e-3)
            if not skill_ok:
                fail('skill check failed: ' + json.dumps(report['skills'], ensure_ascii=False))
                return

            # Final active girl002 portrait.
            global show_all
            show_all = False
            sub.switch_to_slot_by_index(1)
            disable_movement()
            # Position active slot 1 near origin on floor while keeping other slots offscreen.
            for i, ba in enumerate(slot_actors):
                bx = 0.0 if i == 1 else (-500.0 + i * 100.0)
                p = ba.get_actor_location()
                ba.set_actor_location(unreal.Vector(bx, 0.0, float(p.z)), False, True)
            bc1 = get_mesh_comp(slot_actors[1])
            fx1, fy1, minz1, _ = toe_forward(bc1)
            if minz1 is not None:
                p1 = slot_actors[1].get_actor_location()
                slot_actors[1].set_actor_location(unreal.Vector(0.0, 0.0, float(p1.z) + (8.0 - minz1)), False, True)
            loc, tgt, f1 = front_camera_pose(bc1, 250.0, -28.0, -14.0)
            report['shot3Forward'] = list(f1)
            queue_shot('03_girl002_active_front', loc, tgt, 40.0, 'done', [slot_actors[1], face_actors[1], weapon_actors[1]] + shot_env())
            return

        if state == 'done':
            finish(True)
            return
    except Exception:
        report['errors'].append('exception in state %s: %s' % (state, traceback.format_exc()))
        finish(False)


try:
    save_report()
    cb_handle = unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    report['errors'].append('init error: ' + traceback.format_exc())
    finish(False)
