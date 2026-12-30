# -*- coding: utf-8 -*-
"""Rebuild the offline main lobby map /Game/Maps/L_Main (local umap, not in Git).

Run: Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/build_main_level.py -ReportName m6/mainmenu/run_ue_main_level.json
Creates a new level with WorldSettings GameMode = /Script/CBJQ.CBJQMainMenuGameMode, same colored
key/rim/fill lighting as L_Login, post process volume and PlayerStart. The 3D board character and
camera are spawned at runtime by ACBJQMainMenuGameMode (no existing map/asset is modified).
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu')
os.makedirs(EVID, exist_ok=True)
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'map': '/Game/Maps/L_Main', 'actors': []}
MAP = '/Game/Maps/L_Main'


def log(m):
    unreal.log('CBJQ_MAIN_LEVEL ' + str(m))


def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0)):
    return unreal.EditorLevelLibrary.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))


def add_light(loc, rot, intensity, color, tag, priority=0):
    a = spawn(unreal.DirectionalLight, loc, rot)
    if a is None:
        return None
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    if c:
        try:
            c.set_editor_property('intensity', float(intensity))
            c.set_editor_property('light_color', unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255))
            c.set_editor_property('forward_shading_priority', int(priority))
        except Exception as e:
            REPORT['warnings'].append('%s light props: %r' % (tag, e))
    REPORT['actors'].append({'type': 'DirectionalLight', 'tag': tag, 'loc': loc, 'rot': rot})
    return a


def main():
    try:
        if unreal.EditorAssetLibrary.does_asset_exist(MAP):
            unreal.EditorAssetLibrary.delete_asset(MAP)
    except Exception as e:
        REPORT['warnings'].append('delete old map: %r' % e)
    ok = False
    rebuilt = False
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        try:
            ok = bool(unreal.EditorLevelLibrary.load_level(MAP))
            rebuilt = True
            if ok:
                for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
                    try:
                        unreal.EditorLevelLibrary.destroy_actor(a)
                    except Exception:
                        pass
        except Exception as e:
            REPORT['errors'].append('load_level: %r' % e)
    else:
        try:
            ok = bool(unreal.EditorLevelLibrary.new_level(MAP))
        except Exception as e:
            REPORT['errors'].append('new_level: %r' % e)
        if not ok:
            try:
                les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
                ok = bool(les.new_level(MAP))
            except Exception as e:
                REPORT['errors'].append('new_level fallback: %r' % e)
    if not ok:
        raise RuntimeError('failed to create/load level ' + MAP)
    REPORT['rebuiltExisting'] = rebuilt
    world = unreal.EditorLevelLibrary.get_editor_world()
    ws = world.get_world_settings()
    gm = unreal.load_class(None, '/Script/CBJQ.CBJQMainMenuGameMode')
    if gm is None:
        raise RuntimeError('CBJQMainMenuGameMode class not found (build C++ first)')
    ws.set_editor_property('default_game_mode', gm)
    REPORT['gameMode'] = '/Script/CBJQ.CBJQMainMenuGameMode'
    REPORT['note'] = 'no static stage geometry; dark void background + same key/rim/fill lights as L_Login'

    # Same tuning as L_Login so the board character is lit identically under the fixed lobby camera.
    add_light((350.0, 90.0, 260.0), (-28.0, 210.0, 0.0), 1.6, (0.86, 0.92, 1.0), 'MainKeyCyan', 2)
    add_light((-320.0, 60.0, 220.0), (-18.0, 20.0, 0.0), 2.2, (0.28, 0.50, 1.0), 'MainRimBlue', 1)
    add_light((160.0, -420.0, 190.0), (-22.0, 285.0, 0.0), 0.6, (1.0, 0.35, 0.75), 'MainFillMagenta', 0)

    try:
        ppv = spawn(unreal.PostProcessVolume, (0, 0, 100), (0, 0, 0))
        if ppv:
            ppv.set_editor_property('unbound', True)
            try:
                s = ppv.get_editor_property('settings')
                s.set_editor_property('bloom_intensity', 0.9)
                s.set_editor_property('vignette_intensity', 0.45)
                ppv.set_editor_property('settings', s)
            except Exception as e:
                REPORT['warnings'].append('ppv settings: %r' % e)
            REPORT['actors'].append({'type': 'PostProcessVolume', 'loc': [0, 0, 100]})
    except Exception as e:
        REPORT['warnings'].append('ppv: %r' % e)

    try:
        ps = spawn(unreal.PlayerStart, (0.0, 0.0, 0.0), (0, 0, 0))
        if ps:
            REPORT['actors'].append({'type': 'PlayerStart', 'loc': [0, 0, 0]})
    except Exception as e:
        REPORT['warnings'].append('playerstart: %r' % e)

    saved = False
    try:
        saved = bool(unreal.EditorLevelLibrary.save_current_level())
    except Exception as e:
        REPORT['errors'].append('save_current_level: %r' % e)
    REPORT['saved'] = saved
    REPORT['existsAfterSave'] = bool(unreal.EditorAssetLibrary.does_asset_exist(MAP))
    REPORT['ok'] = bool(saved and REPORT['existsAfterSave'] and not REPORT['errors'])
    log('DONE ok=%s saved=%s actors=%d errors=%d' % (REPORT['ok'], saved, len(REPORT['actors']), len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    try:
        with open(os.path.join(EVID, 'level_build.json'), 'w', encoding='utf-8') as f:
            json.dump(REPORT, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
