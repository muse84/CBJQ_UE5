# -*- coding: utf-8 -*-
"""Import girl020 HUD portrait (Pipeline/ue/hud_src/Portrait_Girl020.png -> /Game/CBJQ/UI/T_Portrait_Girl020).
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_girl020_ui.py
Rollback: Pipeline/ue/rollback_girl020.py also deletes T_Portrait_Girl020 / T_Skill_girl020_E/Q.
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_girl020')
SRC = os.path.join(ROOT, 'Pipeline', 'ue', 'hud_src', 'Portrait_Girl020.png')
DEST_DIR = '/Game/CBJQ/UI'
DEST_NAME = 'T_Portrait_Girl020'
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': []}

try:
    if not os.path.exists(SRC):
        raise RuntimeError('missing portrait source: ' + SRC)
    t = unreal.AssetImportTask()
    t.filename = SRC
    t.destination_path = DEST_DIR
    t.destination_name = DEST_NAME
    t.automated = True
    t.replace_existing = True
    t.replace_existing_settings = True
    t.save = True
    at.import_asset_tasks([t])
    tex = unreal.load_asset(DEST_DIR + '/' + DEST_NAME)
    if tex is None:
        raise RuntimeError('portrait import failed')
    try:
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
        unreal.EditorLoadingAndSavingUtils.save_packages([tex.get_outermost()], False)
    except Exception as exc:
        REPORT['errors'].append('tex settings: %r' % exc)
    REPORT['asset'] = DEST_DIR + '/' + DEST_NAME
    REPORT['ok'] = not REPORT['errors']
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    os.makedirs(EVID, exist_ok=True)
    with open(os.path.join(EVID, 'ui_import_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
