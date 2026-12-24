# M3 PIE verification: greybox training ground, real weapon stats, skill timeline, cover, 3-slot rotation/ownership.
# Run through Pipeline/run_pie_training_ground.ps1. All assertions write to Evidence/training_ground/report.json.
import datetime
import json
import math
import os
import time
import traceback
import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID_DIR = os.path.join(WORK_ROOT, 'Evidence', 'training_ground')
SHOT_DIR = os.path.join(EVID_DIR, 'shots')
os.makedirs(SHOT_DIR, exist_ok=True)
MAP = '/Game/Maps/L_Dev_Lookdev'
SHOT_W, SHOT_H = 1280, 720
BODY_MESH = {
    0: '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
    1: '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
    2: '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
}
CHAR_ID = {0: 'girl001', 1: 'girl002', 2: 'girl007'}
WEAPON = {0: {'mag': 6, 'interval': 0.8, 'reload': 1.5}, 1: {'mag': 40, 'interval': 0.0632, 'reload': 1.8}, 2: {'mag': 40, 'interval': 0.0632, 'reload': 1.8}}
SOAK_SECONDS = float(os.environ.get('CBJQ_TRAIN_SOAK_SECONDS', '900'))
SOAK_SLOMO = float(os.environ.get('CBJQ_TRAIN_SLOMO', '10'))

report = {
    'ok': False, 'mode': 'pie_training_ground', 'started': datetime.datetime.now().isoformat(timespec='seconds'),
    'map': MAP, 'soakSecondsRequested': SOAK_SECONDS, 'soakSlomo': SOAK_SLOMO,
    'errors': [], 'warnings': [], 'checks': {}, 'shots': [],
}
world = None
pc = None
sub = None
actors = []
face_meshes = {}
covers = []
targets = []
flow = None
flow_wait = 0.0
flow_val = None
last_now = 0.0
aim_target = None
aim_actor = None
rt = None
cap = None
cap_comp = None
START_REAL = time.time()
pie_requested = False


def save_report():
    report['elapsedSec'] = round(time.time() - START_REAL, 2)
    for p in (os.path.join(EVID_DIR, 'report.json'), os.environ.get('CBJQ_PY_REPORT')):
        if p:
            try:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f:
                    json.dump(report, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print('CBJQ save_report failed', p, e)


def fail(msg):
    report['errors'].append(str(msg))
    print('CBJQ FAIL:', msg)


def check(name, cond, detail=''):
    report['checks'][name] = {'pass': bool(cond), 'detail': str(detail)}
    if not cond:
        fail('%s: %s' % (name, detail))
    return bool(cond)


def now_sec():
    global world
    try:
        if world:
            return float(unreal.GameplayStatics.get_time_seconds(world))
    except Exception:
        pass
    return last_now


def parse_kv(s):
    d = {}
    for part in str(s).split(';'):
        if '=' not in part:
            continue
        k, v = part.split('=', 1)
        try:
            d[k] = float(v)
        except Exception:
            d[k] = v
    return d


def rot_to(src, dst):
    dx = dst.x - src.x
    dy = dst.y - src.y
    dz = dst.z - src.z
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)


def request_pie():
    try:
        unreal.EditorLevelLibrary.editor_request_begin_play()
        return True
    except Exception:
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            return True
        except Exception as e:
            fail('request_pie failed: %s' % e)
            return False


def get_gw():
    try:
        return unreal.EditorLevelLibrary.get_game_world()
    except Exception:
        return None


def v3(x, y, z):
    return unreal.Vector(x, y, z)


def camera_loc(ch):
    try:
        cam = ch.get_editor_property('camera_component')
        return cam.get_world_location()
    except Exception:
        p = ch.get_actor_location()
        return v3(p.x, p.y, p.z + 60.0)


def current_ch():
    global actors, sub
    try:
        slot = int(sub.get_active_slot())
        return actors[slot] if 0 <= slot < len(actors) else None
    except Exception:
        return None


def spawn_cover(loc, scale, cube_mesh):
    a = unreal.CBJQPythonBridge.spawn_prop_actor(world, cube_mesh, v3(*loc))
    if not a:
        fail('spawn_cover failed at %s' % (loc,))
        return None
    a.set_actor_scale3d(v3(*scale))
    try:
        a.set_editor_property('tags', ['CBJQCover'])
    except Exception:
        try:
            a.tags = ['CBJQCover']
        except Exception as e:
            fail('cover tag failed: %s' % e)
    try:
        comp = a.static_mesh_component
        comp.set_collision_profile_name('BlockAll')
        comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    except Exception as e:
        fail('cover collision setup failed: %s' % e)
    covers.append(a)
    return a


def spawn_target(loc):
    t = unreal.CBJQPythonBridge.spawn_training_target(world, v3(*loc))
    if not t:
        fail('spawn_target failed at %s' % (loc,))
    else:
        targets.append(t)
    return t


def setup_world():
    global world, pc, sub, actors, flow, rt, cap, cap_comp
    world = get_gw()
    pcs = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.PlayerController))
    if not pcs:
        return False
    pc = pcs[0]
    sub = unreal.CBJQPythonBridge.get_team_subsystem(world)
    sub.initialize_default_team()
    sub.spawn_and_bind_slot_actors(unreal.load_class(None, '/Script/CBJQ.CBJQOperativeCharacter'))
    actors = list(sub.get_editor_property('slot_actors'))
    if len(actors) != 3:
        fail('expected 3 slot actors, got %d' % len(actors))
        return True
    for i, ch in enumerate(actors):
        try:
            ch.set_operative_mesh_from_soft_path(BODY_MESH[i])
            mc = ch.get_component_by_class(unreal.SkeletalMeshComponent)
            mesh = mc.get_skeletal_mesh_asset() if mc else None
            if mc and mesh:
                mat_dir = '/Game/Girl001/ColorLookdev/Materials' if i == 0 else '/Game/CBJQ/Operators/Materials'
                mat_prefix = 'MI_UpgradePBR_' if i == 0 else 'MI_'
                names = []
                for idx, sm in enumerate(mesh.get_editor_property('materials')):
                    slot = str(sm.material_slot_name)
                    mi = unreal.load_asset(mat_dir + '/' + mat_prefix + slot)
                    if mi is None:
                        raise RuntimeError('material instance missing: %s/%s%s' % (mat_dir, mat_prefix, slot))
                    mc.set_material(idx, mi)
                    names.append(mat_dir + '/' + mat_prefix + slot)
                report.setdefault('characterMaterials', {})[str(i)] = names
        except Exception as e:
            report['warnings'].append('body mesh/mat %d: %s' % (i, e))
    sub.switch_to_slot_by_index(0)
    # Greybox: 4 covers + 4 targets at different ranges. Cover C0 is exactly in front of the cover-test point.
    cube_mesh = unreal.load_asset('/Engine/BasicShapes/Cube.Cube')
    spawn_cover((-300, -450, 80), (1.8, 0.4, 1.6), cube_mesh)   # cover test point at (-300,-650)
    spawn_cover((-560, 100, 80), (1.2, 0.6, 1.6), cube_mesh)
    spawn_cover((560, 100, 80), (1.2, 0.6, 1.6), cube_mesh)
    spawn_cover((0, 330, 80), (2.0, 0.5, 1.6), cube_mesh)
    spawn_target((300, 100, 110))   # T0 fire-test target
    spawn_target((0, 100, 110))     # T1
    spawn_target((600, 100, 110))   # T2
    spawn_target((300, 420, 110))   # T3
    # Reuse the existing map lights (PIE world has no spawn_actor_from_class); same exposure as M2.
    dls = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight))
    sls = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SkyLight))
    report['lights'] = {'directional': len(dls), 'sky': len(sls)}
    for dl in dls:
        try:
            dl.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(v3(100, -450, 420), v3(0, 0, 120)), False)
        except Exception as e:
            report['warnings'].append('light lookat: %s' % e)
        try:
            dl.light_component.set_intensity(9.0)
            dl.light_component.set_editor_property('cast_shadows', False)
        except Exception as e:
            report['warnings'].append('direction light setup: %s' % e)
    for sl in sls:
        try:
            sl.light_component.set_intensity(3.5)
        except Exception as e:
            report['warnings'].append('sky light setup: %s' % e)
    if not dls:
        report['warnings'].append('light setup: no DirectionalLight in map')
    try:
        p = actors[0].get_actor_location()
        actors[0].set_actor_location(v3(300, -600, p.z), False, True)
    except Exception as e:
        report['warnings'].append('teleport init: %s' % e)
    global aim_actor, aim_target
    aim_actor = actors[0]
    aim_target = v3(300, 100, 110)
    return True


def shoot_and_verify(tag, target_idx=0, expect_hit=True):
    global sub, actors, world
    ch = current_ch()
    slot = int(sub.get_active_slot())
    t = targets[target_idx]
    w = WEAPON[slot]
    ammo_before = int(ch.get_editor_property('ammo_in_magazine'))
    hits_before = int(t.get_editor_property('hit_count'))
    owns_before = str(sub.debug_get_last_ownership())
    ch.fire_once_for_test()
    ammo_after = int(ch.get_editor_property('ammo_in_magazine'))
    fired = ammo_after < ammo_before
    hit = bool(ch.get_editor_property('last_fire_hit'))
    hits_after = int(t.get_editor_property('hit_count'))
    fire_slot = int(ch.get_editor_property('last_fire_hit_slot'))
    fire_char = str(ch.get_editor_property('last_fire_hit_character_id'))
    own = parse_kv(sub.debug_get_last_ownership())
    detail = 'slot=%d ammo=%d->%d fired=%s hit=%s targetHits=%d->%d fireSlot=%d fireChar=%s own=%s' % (
        slot, ammo_before, ammo_after, fired, hit, hits_before, hits_after, fire_slot, fire_char, owns_before)
    report['checks']['%s.shot' % tag] = {'pass': bool(fired), 'detail': detail}
    if fired:
        if expect_hit:
            check('%s.hit' % tag, hit and hits_after == hits_before + 1, detail)
            check('%s.target_slot' % tag, int(t.get_editor_property('last_hit_slot')) == slot and str(t.get_editor_property('last_hit_character_id')) == CHAR_ID[slot], detail)
            check('%s.fire_slot' % tag, fire_slot == slot and fire_char == CHAR_ID[slot], detail)
        check('%s.ownership' % tag, int(own.get('Slot', -999)) == slot and abs(float(own.get('Damage', -1)) - 22.0) < 0.01 and own.get('Character') == CHAR_ID[slot], detail)
        check('%s.ammo_bounds' % tag, 0 <= ammo_after <= w['mag'], detail)
    return fired


def make_ownership_snapshot():
    try:
        ts = sub.get_editor_property('team_state')
        arr = list(ts.get_editor_property('spawned_ownerships'))
        return [(int(x.get_editor_property('operator_slot_index')), str(x.get_editor_property('character_id')), float(x.get_editor_property('damage_snapshot'))) for x in arr]
    except Exception as e:
        report['warnings'].append('ownership snapshot unavailable: %s' % e)
        return []


def take_shot(name, cam_loc, look_at, fov=55.0):
    global rt, cap, cap_comp, world
    try:
        if rt is None:
            rt = unreal.RenderingLibrary.create_render_target2d(world, SHOT_W, SHOT_H, unreal.TextureRenderTargetFormat.RTF_RGBA8)
            rot = rot_to(cam_loc, look_at)
            cap = unreal.CBJQPythonBridge.spawn_scene_capture(world, rt, cam_loc, rot)
            cap_comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
            cap_comp.set_editor_property('capture_every_frame', False)
            cap_comp.set_editor_property('capture_on_movement', False)
            cap_comp.set_editor_property('fov_angle', fov)
            try:
                cap_comp.set_editor_property('show_only_actors', [x for x in (list(actors) + covers + targets + list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight)) + list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SkyLight)) + list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor))) if x])
                modes = [getattr(unreal.SceneCapturePrimitiveRenderMode, n) for n in dir(unreal.SceneCapturePrimitiveRenderMode) if 'SHOW_ONLY' in n]
                if modes:
                    cap_comp.set_editor_property('primitive_render_mode', modes[0])
            except Exception as e:
                report['warnings'].append('show_only setup: %s' % e)
        rot = rot_to(cam_loc, look_at)
        cap.set_actor_location_and_rotation(cam_loc, rot, False, True)
        cap_comp.set_editor_property('fov_angle', fov)
        time.sleep(0.15)
        cap_comp.capture_scene()
        time.sleep(0.2)
        path = unreal.RenderingLibrary.export_render_target(world, rt, SHOT_DIR, name)
        report['shots'].append({'name': name, 'path': str(path), 'fov': fov})
        return path
    except Exception as e:
        report['warnings'].append('shot %s failed: %s' % (name, e))
        return None


def run_flow():
    global aim_target, aim_actor, world, pc, sub, actors, flow, covers, targets
    try:
        # Let possession/spring arm settle.
        yield 0.8
        ch0 = actors[0]
        check('start.slot0_active', int(sub.get_active_slot()) == 0)
        check('start.pawn0', pc.get_controlled_pawn() == ch0)

        # --- Weapon: fire interval, hit, ammo, ownership ---
        aim_actor = ch0
        aim_target = v3(300, 100, 110)
        yield 0.8
        sub.debug_grant_resources(100.0, 100.0)
        seq = []
        t0 = now_sec()
        fired1 = shoot_and_verify('g1_fire1', 0, True)
        check('g1_fire1.fired_with_mag6', fired1)
        # Immediate second trigger inside 0.8s world interval must be rejected (ammo unchanged).
        ch0.fire_once_for_test()
        ammo_mid = int(ch0.get_editor_property('ammo_in_magazine'))
        check('g1_fire1.interval_blocks', ammo_mid == 5, 'ammo=%d msg=%s' % (ammo_mid, ch0.get_editor_property('last_action_message')))
        yield 0.9
        fired2 = shoot_and_verify('g1_fire2', 0, True)
        check('g1_fire2.fired_after_interval', fired2)
        yield 0.05
        # Real reload duration 1.5s (inferred from reloadstand animation).
        ch0.debug_start_reload()
        yield 0.5
        mid_ammo = int(ch0.get_editor_property('ammo_in_magazine'))
        ch0.debug_start_reload()  # duplicate while reloading must be ignored
        yield 1.15
        full_ammo = int(ch0.get_editor_property('ammo_in_magazine'))
        check('g1_reload.mid_not_full', mid_ammo < 6, 'mid ammo=%d' % mid_ammo)
        check('g1_reload.done_full', full_ammo == 6, 'full ammo=%d' % full_ammo)

        # --- Skill timeline: E (CastSuccess, 0.9667s; CD starts only on finish) ---
        n0 = float(sub.debug_get_resource(0, 'NormalEnergy'))
        ch0.debug_cast_skill_by_name('Normal')
        yield 0.1
        check('g1_normal.timeline_started', bool(ch0.get_editor_property('skill_timeline_active')))
        dur = float(ch0.get_editor_property('active_skill_timeline_duration'))
        mont = str(ch0.get_editor_property('active_skill_montage_path'))
        n1 = float(sub.debug_get_resource(0, 'NormalEnergy'))
        check('g1_normal.cost4', abs((n0 - n1) - 4.0) < 0.01, '%s -> %s' % (n0, n1))
        check('g1_normal.montage', 'AM_girl001_skill01' in mont, mont)
        check('g1_normal.duration', abs(dur - 0.9667) < 0.02, dur)
        yield 1.05
        st_n = parse_kv(sub.debug_get_skill_state(0, 'Normal'))
        check('g1_normal.timeline_finished', not bool(ch0.get_editor_property('skill_timeline_active')) and abs(float(st_n.get('Awaiting', 1))) < 0.01, st_n)
        check('g1_normal.charge_used', abs(float(st_n.get('Charges', -1)) - 2.0) < 0.01, st_n)
        check('g1_normal.cd_started_on_finish', 0.0 < float(st_n.get('ReadyRemain', -1)) <= 4.2, st_n)

        # --- Burst (MarkedRunning 4.2333s; recast blocked mid-run; finish clears) ---
        b0 = float(sub.debug_get_resource(0, 'CharacterEnergy'))
        ch0.debug_cast_skill_by_name('Burst')
        yield 0.1
        b1 = float(sub.debug_get_resource(0, 'CharacterEnergy'))
        check('g1_burst.energy_cost100', abs((b0 - b1) - 100.0) < 0.01, '%s -> %s' % (b0, b1))
        check('g1_burst.timeline_started', bool(ch0.get_editor_property('skill_timeline_active')))
        bdur = float(ch0.get_editor_property('active_skill_timeline_duration'))
        bmont = str(ch0.get_editor_property('active_skill_montage_path'))
        bhandle = int(ch0.get_editor_property('active_skill_cast_handle'))
        check('g1_burst.montage', 'AM_girl001_skill03' in bmont, bmont)
        check('g1_burst.duration', abs(bdur - 4.2333) < 0.02, bdur)
        yield 0.4
        st_b = parse_kv(sub.debug_get_skill_state(0, 'Burst'))
        check('g1_burst.marked_running', abs(float(st_b.get('Marked', 0)) - 1.0) < 0.01, st_b)
        sub.debug_grant_resources(0.0, 100.0)
        energy_during = float(sub.debug_get_resource(0, 'CharacterEnergy'))
        ch0.debug_cast_skill_by_name('Burst')
        yield 0.1
        st_b2 = parse_kv(sub.debug_get_skill_state(0, 'Burst'))
        check('g1_burst.recast_blocked_midrun', abs(float(sub.debug_get_resource(0, 'CharacterEnergy')) - energy_during) < 0.01 and int(ch0.get_editor_property('active_skill_cast_handle')) == bhandle, 'energy=%s st=%s' % (energy_during, st_b2))
        yield 4.3
        st_b3 = parse_kv(sub.debug_get_skill_state(0, 'Burst'))
        check('g1_burst.timeline_finished', not bool(ch0.get_editor_property('skill_timeline_active')), ch0.debug_get_skill_timeline_state())
        check('g1_burst.marked_cleared', abs(float(st_b3.get('Marked', 1))) < 0.01, st_b3)
        check('g1_burst.energy_kept_from_rejected_recast', abs(float(sub.debug_get_resource(0, 'CharacterEnergy')) - energy_during) < 0.01)

        # --- Cover T: attach, peek on aim, release ---
        p0 = actors[0].get_actor_location()
        ch = actors[0]
        ch.set_actor_location(v3(-300, -650, 100), False, True)
        ch.set_actor_rotation(unreal.Rotator(pitch=0, yaw=90, roll=0), False)
        aim_actor = None
        aim_target = None
        try:
            pc.set_control_rotation(unreal.Rotator(pitch=0, yaw=90, roll=0))
        except Exception:
            pass
        yield 0.3
        ch.debug_toggle_cover()
        yield 0.3
        cover = bool(ch.get_editor_property('cover'))
        cov_actor = ch.get_editor_property('attached_cover_actor')
        cover_anchor = ch.get_editor_property('cover_anchor_location')
        check('cover.enter', cover and cov_actor is not None and cov_actor in covers, 'cover=%s actor=%s msg=%s' % (cover, cov_actor, ch.get_editor_property('last_action_message')))
        lint = float(unreal.Vector.distance(ch.get_actor_location(), cover_anchor)) if cover else 999.0
        check('cover.attached_to_anchor', lint < 5.0, 'dist=%s anchor=%s' % (lint, cover_anchor))
        ch.debug_set_aiming(True)
        yield 0.5
        dist_peek = float(unreal.Vector.distance(ch.get_actor_location(), cover_anchor)) if cover else 0.0
        check('cover.peek_on_aim', dist_peek > 10.0, 'dist=%s' % dist_peek)
        ch.debug_set_aiming(False)
        yield 0.5
        dist_back = float(unreal.Vector.distance(ch.get_actor_location(), cover_anchor)) if cover else 999.0
        check('cover.return_when_not_aiming', dist_back < 8.0, 'dist=%s' % dist_back)
        ch.debug_toggle_cover()
        yield 0.15
        check('cover.exit', not bool(ch.get_editor_property('cover')))

        # --- 3-slot rotation, weapon stats per character, ownership immutability ---
        # Slot 0 shot at the fire point (currently low ammo after reload full 6, with already 2 ownership records).
        actors[0].set_actor_location(v3(300, -600, 100), False, True)
        aim_actor = actors[0]
        aim_target = v3(300, 100, 110)
        yield 0.8
        shoot_and_verify('g1_before_switch', 0, True)
        own_before = make_ownership_snapshot()
        yield 0.05
        # Switch to slot 1 and 2 (SwitchToSlot places the incoming pawn at the outgoing slot location).
        sub.switch_to_slot_by_index(1)
        yield 0.1
        check('switch.slot1_pawn', int(sub.get_active_slot()) == 1 and pc.get_controlled_pawn() == actors[1])
        aim_actor = actors[1]
        aim_target = v3(300, 100, 110)
        yield 0.8
        ch1 = actors[1]
        check('g2.weapon_stats_loaded', int(ch1.get_editor_property('ammo_in_magazine')) == 40, int(ch1.get_editor_property('ammo_in_magazine')))
        f = shoot_and_verify('g2_fire1', 0, True)
        check('g2_fire1.fired', f)
        sub.switch_to_slot_by_index(2)
        yield 0.1
        check('switch.slot2_pawn', int(sub.get_active_slot()) == 2 and pc.get_controlled_pawn() == actors[2])
        aim_actor = actors[2]
        aim_target = v3(300, 100, 110)
        yield 0.8
        ch2 = actors[2]
        check('g7.weapon_stats_loaded', int(ch2.get_editor_property('ammo_in_magazine')) == 40, int(ch2.get_editor_property('ammo_in_magazine')))
        f2 = shoot_and_verify('g7_fire1', 0, True)
        check('g7_fire1.fired', f2)
        sub.switch_to_slot_by_index(0)
        yield 0.1
        check('switch.back_slot0', int(sub.get_active_slot()) == 0 and pc.get_controlled_pawn() == actors[0])
        # NormalEnergy of slot0 must not change on switch (100 - 4 = 96).
        check('switch.g1_energy_kept', abs(float(sub.debug_get_resource(0, 'NormalEnergy')) - 96.0) < 0.01, sub.debug_get_resource(0, 'NormalEnergy'))
        own_after = make_ownership_snapshot()
        report['ownershipSnapshots'] = {'before': own_before[-3:], 'after': own_after[-6:]}
        if own_before and own_after:
            # Earlier ownership entries must be unchanged by switching (same prefix and immutability of old entries' damage/owner).
            prefix_ok = own_after[:len(own_before)] == own_before
            check('ownership.prefix_immutable_after_switch', prefix_ok, 'beforeLen=%d afterLen=%d' % (len(own_before), len(own_after)))
        else:
            report['warnings'].append('full ownership array not readable from Python; relied on DebugGetLastOwnership')

        # --- Soak loop: requested 900 world seconds (10x slomo by default). ---
        if SOAK_SECONDS > 0:
            unreal.SystemLibrary.execute_console_command(world, 'slomo %s' % SOAK_SLOMO)
            yield 0.3
            soak_start = now_sec()
            soak_end = soak_start + SOAK_SECONDS
            next_switch = now_sec() + 2.0
            next_skill = now_sec() + 0.4
            next_reload = now_sec() + 1.0
            next_grant = now_sec() + 5.0
            aim_actor = current_ch()
            aim_target = v3(300, 100, 110)
            stats = {'shots': 0, 'hits': 0, 'misses': 0, 'normalEnergyDrops': 0, 'burstEnergyDrops': 0, 'switches': 0,
                     'timelineStarts': 0, 'timelineFinishes': 0, 'markedSeen': 0, 'markedCleared': 0,
                     'maxNormalEnergy': 0, 'maxCharacterEnergy': 0, 'negEnergy': 0, 'badAmmo': 0,
                     'ownershipChecks': 0, 'badOwnership': 0, 'samples': 0}
            prev_energy = {i: float(sub.debug_get_resource(i, 'CharacterEnergy')) for i in range(3)}
            prev_norm = {i: float(sub.debug_get_resource(i, 'NormalEnergy')) for i in range(3)}
            prev_active = {i: False for i in range(3)}
            prev_marked = {i: 0.0 for i in range(3)}
            while now_sec() < soak_end:
                t = now_sec()
                slot = int(sub.get_active_slot())
                ch = actors[slot]
                stats['samples'] += 1
                # rotate every 2 world seconds
                if t >= next_switch:
                    nxt = (slot + 1) % 3
                    if sub.switch_to_slot_by_index(nxt):
                        slot = nxt
                        stats['switches'] += 1
                        aim_actor = actors[nxt]
                        aim_target = v3(300, 100, 110)
                        next_switch = t + 2.0
                # shoot at current active pawn (may be on interval / reload)
                ch = current_ch()
                if ch:
                    a_before = int(ch.get_editor_property('ammo_in_magazine'))
                    ch.fire_once_for_test()
                    a_after = int(ch.get_editor_property('ammo_in_magazine'))
                    if a_after < a_before:
                        stats['shots'] += 1
                        if bool(ch.get_editor_property('last_fire_hit')):
                            stats['hits'] += 1
                        else:
                            stats['misses'] += 1
                        if int(ch.get_editor_property('last_fire_hit_slot')) != slot or str(ch.get_editor_property('last_fire_hit_character_id')) != CHAR_ID[slot]:
                            stats['badOwnership'] += 1
                        own = parse_kv(sub.debug_get_last_ownership())
                        stats['ownershipChecks'] += 1
                        if int(own.get('Slot', -99)) != slot or abs(float(own.get('Damage', -1)) - 22.0) > 0.01:
                            stats['badOwnership'] += 1
                    if a_after < 0 or a_after > WEAPON[slot]['mag']:
                        stats['badAmmo'] += 1
                # grants keep the sandbox loop supplied (test-only energy injection)
                if t >= next_grant:
                    sub.debug_grant_resources(40.0, 100.0)
                    next_grant = t + 5.0
                # skill requests when no timeline is running on this pawn
                if t >= next_skill:
                    next_skill = t + 0.35
                    if ch and not bool(ch.get_editor_property('skill_timeline_active')):
                        bn = float(sub.debug_get_resource(slot, 'NormalEnergy'))
                        bc = float(sub.debug_get_resource(slot, 'CharacterEnergy'))
                        st_b = parse_kv(sub.debug_get_skill_state(slot, 'Burst'))
                        if bc >= 100.0 and float(st_b.get('Marked', 0)) < 0.01:
                            ch.debug_cast_skill_by_name('Burst')
                        elif bn >= 4.0:
                            ch.debug_cast_skill_by_name('Normal')
                # periodic reload attempt for the active pawn if not full
                if t >= next_reload and ch:
                    if int(ch.get_editor_property('ammo_in_magazine')) < WEAPON[slot]['mag']:
                        ch.debug_start_reload()
                    next_reload = t + 0.9
                # invariants over all 3 pawns
                for i, c in enumerate(actors):
                    ne = float(sub.debug_get_resource(i, 'NormalEnergy'))
                    ce = float(sub.debug_get_resource(i, 'CharacterEnergy'))
                    am = int(c.get_editor_property('ammo_in_magazine'))
                    stats['maxNormalEnergy'] = max(stats['maxNormalEnergy'], ne)
                    stats['maxCharacterEnergy'] = max(stats['maxCharacterEnergy'], ce)
                    if ne < -0.001 or ce < -0.001:
                        stats['negEnergy'] += 1
                    if am < 0 or am > WEAPON[i]['mag']:
                        stats['badAmmo'] += 1
                    active_tl = bool(c.get_editor_property('skill_timeline_active'))
                    if active_tl and not prev_active[i]:
                        stats['timelineStarts'] += 1
                    if not active_tl and prev_active[i]:
                        stats['timelineFinishes'] += 1
                    prev_active[i] = active_tl
                    mk = float(parse_kv(sub.debug_get_skill_state(i, 'Burst')).get('Marked', 0))
                    if mk > 0.5:
                        stats['markedSeen'] += 1
                    if prev_marked[i] > 0.5 and mk < 0.5:
                        stats['markedCleared'] += 1
                    prev_marked[i] = mk
                yield 0.12
            # Drain any active timelines after soak end (max 6 world sec).
            drain_to = now_sec() + 6.5
            while now_sec() < drain_to and any(bool(c.get_editor_property('skill_timeline_active')) for c in actors):
                yield 0.15
            unreal.SystemLibrary.execute_console_command(world, 'slomo 1')
            yield 0.2
            report['soak'] = dict(stats)
            report['soak']['worldSeconds'] = round(now_sec() - soak_start, 2)
            check('soak.no_negative_energy', stats['negEnergy'] == 0, stats['negEnergy'])
            check('soak.ammo_bounds', stats['badAmmo'] == 0, stats['badAmmo'])
            check('soak.ownership_consistent', stats['badOwnership'] == 0, stats['badOwnership'])
            check('soak.shots_fired', stats['shots'] > 20, stats['shots'])
            check('soak.hits', stats['hits'] >= max(1, int(stats['shots'] * 0.5)), 'hits=%d shots=%d misses=%d' % (stats['hits'], stats['shots'], stats['misses']))
            check('soak.switches_cycled', stats['switches'] >= 3, stats['switches'])
            check('soak.skill_timeline_cycles', stats['timelineStarts'] >= 6 and stats['timelineFinishes'] >= 6, 'starts=%d finishes=%d' % (stats['timelineStarts'], stats['timelineFinishes']))
            check('soak.marked_running_cleared', stats['markedSeen'] > 0 and stats['markedCleared'] > 0, 'seen=%d cleared=%d' % (stats['markedSeen'], stats['markedCleared']))
            check('soak.no_active_timeline_at_end', not any(bool(c.get_editor_property('skill_timeline_active')) for c in actors))
            final_marked = [float(parse_kv(sub.debug_get_skill_state(i, 'Burst')).get('Marked', 0)) for i in range(3)]
            check('soak.no_marked_remaining', all(x < 0.5 for x in final_marked), final_marked)
            final_res = [(float(sub.debug_get_resource(i, 'NormalEnergy')), float(sub.debug_get_resource(i, 'CharacterEnergy'))) for i in range(3)]
            check('soak.final_resources_nonnegative', all(n >= 0 and c >= 0 for n, c in final_res), final_res)
            report['soakFinal'] = {'marked': final_marked, 'resources': final_res}

        # --- Evidence screenshot (greybox + three bodies) ---
        aim_actor = actors[0]
        sub.switch_to_slot_by_index(0)
        yield 0.2
        take_shot('training_ground_wide.png', v3(1000, -1150, 560), v3(150, 80, 80), 52.0)

        report['ok'] = not report['errors']
        return
    except Exception as e:
        fail('flow exception: %s\n%s' % (e, traceback.format_exc()))


def start_flow():
    global flow, flow_val, flow_wait
    flow = run_flow()
    flow_val = next(flow)
    flow_wait = 0.0


def on_tick(dt):
    global world, pc, last_now, flow, flow_wait, flow_val, aim_target, aim_actor, pie_requested
    try:
        if world is None:
            if not pie_requested and time.time() - START_REAL > 1.0:
                pie_requested = True
                request_pie()
            world = get_gw()
            if world is not None:
                pcs = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.PlayerController)
                if pcs:
                    setup_world()
                    start_flow()
                    last_now = now_sec()
            return
        if flow is None:
            return
        t = now_sec()
        dt_world = max(0.0, t - last_now)
        last_now = t
        # Continuous aim convergence (camera spring arm length/position updates)
        if aim_target is not None and aim_actor is not None and pc is not None:
            try:
                pc.set_control_rotation(rot_to(camera_loc(aim_actor), aim_target))
            except Exception:
                pass
        if isinstance(flow_val, (int, float)):
            flow_wait += dt_world
            if flow_wait < flow_val:
                return
        flow_wait = 0.0
        try:
            flow_val = next(flow)
        except StopIteration:
            save_report()
            try:
                unreal.unregister_slate_post_tick_callback(on_tick)
            except Exception:
                pass
            unreal.SystemLibrary.quit_editor()
            return
        # report progress at milestones
        if len(report['checks']) and len(report['checks']) % 10 == 0:
            save_report()
    except Exception as e:
        fail('on_tick exception: %s\n%s' % (e, traceback.format_exc()))
        save_report()
        try:
            unreal.unregister_slate_post_tick_callback(on_tick)
        except Exception:
            pass
        unreal.SystemLibrary.quit_editor()


def main():
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    unreal.register_slate_post_tick_callback(on_tick)
    save_report()


main()
