# -*- coding: utf-8 -*-
"""Import the 10 Support skill icons (unit_skills.json Support rows, icon_src PNGs) to /Game/CBJQ/UI/T_Unit_<unit>_Sup.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_unit_support_icons.py -TimeoutSec 600
Report: Evidence/m6/asset_id_map/support_icons_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
ICON_SRC = os.path.join(ROOT, 'Evidence', 'm6', 'icon_src')
SKILLS = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'asset_id_map', 'support_icons_report.json')
DEST = '/Game/CBJQ/UI'
at = unreal.AssetToolsHelpers.get_asset_tools()
TC = unreal.TextureCompressionSettings
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'icons': []}


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        return False


try:
    doc = json.load(io.open(SKILLS, encoding='utf-8'))
    for s in doc.get('skills', []):
        if s.get('role') != 'Support':
            continue
        uid = s.get('unitId', '')
        icon = s.get('icon', '')
        src = os.path.join(ICON_SRC, icon + '.png')
        name = 'T_Unit_%s_Sup' % uid
        rec = {'unitId': uid, 'skillId': s.get('id'), 'iconSrc': icon, 'asset': DEST + '/' + name, 'ok': False}
        if not os.path.isfile(src):
            REPORT['errors'].append('missing source %s' % src)
            REPORT['icons'].append(rec)
            continue
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = DEST
        t.destination_name = name
        t.automated = True
        t.replace_existing = True
        t.replace_existing_settings = True
        t.save = True
        at.import_asset_tasks([t])
        tex = unreal.load_asset(DEST + '/' + name)
        if tex is None:
            REPORT['errors'].append('import failed ' + name)
        else:
            try:
                tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
                tex.set_editor_property('srgb', True)
                save(tex)
            except Exception as exc:
                REPORT['errors'].append('%s settings %r' % (name, exc))
            rec['ok'] = True
            rec['path'] = tex.get_path_name()
        REPORT['icons'].append(rec)
    REPORT['ok'] = not REPORT['errors'] and all(r['ok'] for r in REPORT['icons'])
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
