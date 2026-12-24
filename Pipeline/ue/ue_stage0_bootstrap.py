# -*- coding: utf-8 -*-
"""UE 5.9 stage0 bootstrap: create /Game/Maps/L_Dev_Lookdev and set default maps.

Execute via UnrealEditor -ExecutePythonScript=... (run_ue.ps1 sets CBJQ_PY_REPORT).
Optionally set CBJQ_PROJECT_DIR=<uproject directory>; otherwise uses
unreal.Paths.project_config_dir(). Does not clear any Content namespace.
"""
import json
import os
import sys
import traceback

import unreal

_HERE = os.path.dirname(os.path.abspath(globals().get('__file__', __file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from pipeline_logic import update_default_engine_ini, write_json_atomic  # noqa: E402

MAP_PATH = '/Game/Maps/L_Dev_Lookdev'
report = {'map': MAP_PATH, 'actors': [], 'exposure': {'min': -10.0, 'max': 20.0},
          'configFile': None, 'errors': []}


def arg_value(flag):
    argv = list(sys.argv or [])
    if flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            return argv[i + 1]
    return None


def report_path():
    return (os.environ.get('CBJQ_PY_REPORT', '').strip() or arg_value('--report') or
            os.path.join(unreal.Paths.project_saved_dir(), 'ue_stage0_bootstrap_report.json'))


def spawn(sea, cls, loc, rot=(0.0, 0.0, 0.0), label=None):
    actor = sea.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if not actor:
        raise RuntimeError('spawn failed for %s' % cls)
    if label:
        actor.set_actor_label(label)
    report['actors'].append(label or str(cls))
    return actor


def run():
    sea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eal = unreal.EditorAssetLibrary
    try:
        if eal.does_asset_exist(MAP_PATH):
            les.load_level(MAP_PATH)
            for a in list(sea.get_all_level_actors()):
                sea.destroy_actor(a)
        else:
            w = les.new_level(MAP_PATH)
            if not w:
                raise RuntimeError('LevelEditorSubsystem.new_level returned None')

        sun = spawn(sea, unreal.DirectionalLight, (0, 0, 600), (-35.0, -50.0, 0.0), 'Key_Sun')
        sc = sun.get_components_by_class(unreal.DirectionalLightComponent)[0]
        sc.set_mobility(unreal.ComponentMobility.MOVABLE)
        sc.set_editor_property('intensity', 3.0)
        try:
            sc.set_editor_property('atmosphere_sun_light', False)
        except Exception:
            pass

        sky = spawn(sea, unreal.SkyLight, (0, 0, 500), label='SkyLight_Neutral')
        skc = sky.get_components_by_class(unreal.SkyLightComponent)[0]
        skc.set_mobility(unreal.ComponentMobility.MOVABLE)
        skc.set_editor_property('real_time_capture', True)
        skc.set_editor_property('intensity', 1.0)
        try:
            skc.set_editor_property('lower_hemisphere_is_black', False)
        except Exception:
            pass

        fog = spawn(sea, unreal.ExponentialHeightFog, (0, 0, 50), label='HeightFog_Subtle')
        fc = fog.get_components_by_class(unreal.ExponentialHeightFogComponent)[0]
        fc.set_editor_property('fog_density', 0.002)

        pp = spawn(sea, unreal.PostProcessVolume, (0, 0, 0), label='PP_Exposure_Lookdev')
        pp.set_editor_property('unbound', True)
        ps = pp.get_editor_property('settings')
        ps.set_editor_property('override_auto_exposure_min_brightness', True)
        ps.set_editor_property('override_auto_exposure_max_brightness', True)
        ps.set_editor_property('auto_exposure_min_brightness', -10.0)
        ps.set_editor_property('auto_exposure_max_brightness', 20.0)
        ps.set_editor_property('override_auto_exposure_bias', True)
        ps.set_editor_property('auto_exposure_bias', 0.0)
        pp.set_editor_property('settings', ps)

        plane = eal.load_asset('/Engine/BasicShapes/Plane')
        floor = spawn(sea, unreal.StaticMeshActor, (0, 0, 0), label='Lookdev_Floor')
        fmc = floor.get_components_by_class(unreal.StaticMeshComponent)[0]
        if plane:
            fmc.set_static_mesh(plane)
        floor.set_actor_scale3d(unreal.Vector(20.0, 20.0, 1.0))
        fmc.set_collision_profile_name('BlockAll')

        cube = eal.load_asset('/Engine/BasicShapes/Cube')
        for label, loc, scale in (
                ('AxisRef_Origin', (0, 0, 50), (0.4, 0.4, 1.0)),
                ('AxisRef_X', (150, 0, 25), (3.0, 0.15, 0.5)),
                ('AxisRef_Y', (0, 150, 25), (0.15, 3.0, 0.5))):
            ref = spawn(sea, unreal.StaticMeshActor, loc, label=label)
            rmc = ref.get_components_by_class(unreal.StaticMeshComponent)[0]
            if cube:
                rmc.set_static_mesh(cube)
            ref.set_actor_scale3d(unreal.Vector(*scale))

        for label, loc in (('PlayerSpawn_Origin', (0, 0, 120)),
                           ('PlayerSpawn_Slot1', (220, 0, 120)),
                           ('PlayerSpawn_Slot2', (-220, 0, 120))):
            try:
                spawn(sea, unreal.PlayerStart, loc, (0.0, 90.0, 0.0), label)
            except Exception:
                # Editor marker fallback if PlayerStart spawn is unavailable in commandlet context.
                spawn(sea, unreal.Actor, loc, label=label)

        if not les.save_current_level():
            # Fallback package save (still write report if save succeeded there).
            world = unreal.EditorLevelLibrary.get_editor_world()
            unreal.EditorLoadingAndSavingUtils.save_packages([world.get_outermost()], True)
        eal.save_asset(MAP_PATH, False)

        cfg_dir_env = os.environ.get('CBJQ_PROJECT_DIR', '').strip()
        cfg_dir = os.path.join(cfg_dir_env, 'Config') if cfg_dir_env else unreal.Paths.project_config_dir()
        ini_path = os.path.join(cfg_dir, 'DefaultEngine.ini')
        old = ''
        if os.path.exists(ini_path):
            with open(ini_path, 'r', encoding='utf-8-sig') as f:
                old = f.read()
        new_text = update_default_engine_ini(old, MAP_PATH)
        tmp = ini_path + '.tmp.cbqj'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(new_text)
        os.replace(tmp, ini_path)
        report['configFile'] = ini_path
        with open(ini_path, 'r', encoding='utf-8') as f:
            verify = f.read()
        if 'GameDefaultMap=%s' % MAP_PATH not in verify or 'EditorStartupMap=%s' % MAP_PATH not in verify:
            report['errors'].append('DefaultEngine.ini verification failed')
    except Exception:
        report['errors'].append(traceback.format_exc())

    report['ok'] = not report['errors']
    write_json_atomic(report_path(), report)
    unreal.log('CBJQ_STAGE0_BOOTSTRAP ok=%s report=%s' % (report['ok'], report_path()))
    return report


if __name__ == '__main__':
    run()
