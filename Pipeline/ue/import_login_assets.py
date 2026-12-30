# -*- coding: utf-8 -*-
"""Import the original login background picture (extracted read-only via umodel from APP_Game_Startup_0.pak:
Startup/UI/Picture/pic_login_bg001) as /Game/CBJQ/Login/T_Login_BG. Local uasset, repeatable, no re-import of
meshes/skeletons; source PNG lives in Evidence/m6/login/orig/pic_login_bg001.png (gitignored)."""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'orig', 'pic_login_bg001.png')
DST_DIR = '/Game/CBJQ/Login'
DST_NAME = 'T_Login_BG'
REPORT = {'ok': False, 'source': SRC, 'asset': DST_DIR + '/' + DST_NAME, 'errors': [], 'warnings': []}


def main():
    if not os.path.exists(SRC):
        raise RuntimeError('source png missing: ' + SRC)
    task = unreal.AssetImportTask()
    task.filename = SRC
    task.destination_path = DST_DIR
    task.destination_name = DST_NAME
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    at = unreal.AssetToolsHelpers.get_asset_tools()
    at.import_asset_tasks([task])
    tex = unreal.load_asset(DST_DIR + '/' + DST_NAME)
    if tex is None:
        raise RuntimeError('texture import failed')
    try:
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
    except Exception as e:
        REPORT['warnings'].append('texture props: %r' % e)
    saved = False
    try:
        saved = bool(unreal.EditorLoadingAndSavingUtils.save_packages([tex.get_outermost()], False))
    except Exception as e:
        REPORT['warnings'].append('save_packages: %r' % e)
    if not saved:
        try:
            saved = bool(unreal.EditorLoadingAndSavingUtils.save_loaded_asset(tex, False))
        except Exception as e:
            REPORT['warnings'].append('save_loaded_asset: %r' % e)
    reloaded = unreal.load_asset(DST_DIR + '/' + DST_NAME)
    REPORT.update({'ok': bool(saved and reloaded is not None), 'saved': saved, 'loads': reloaded is not None,
                   'sizeX': reloaded.blueprint_get_size_x() if reloaded else 0,
                   'sizeY': reloaded.blueprint_get_size_y() if reloaded else 0})


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    p = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'login_assets_import.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
