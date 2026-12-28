# -*- coding: utf-8 -*-
"""Import per-unit HUD textures:
  skill icons  : Evidence/m6/icon_src/<icon>.png  -> /Game/CBJQ/UI/T_Unit_<unitId>_E / _Q
  unit portraits: Evidence/m6/character_units/portraits/Unit_<unitId>.png -> /Game/CBJQ/UI/T_UnitPortrait_<unitId>
Icon file names come from CBJQ/Content/CBJQ/Config/unit_skills.json (SkillInfo Icon column).
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_unit_ui.py -TimeoutSec 900
Report: Evidence/m6/character_units/ui_import_report.json
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_units')
ICON_SRC = os.path.join(ROOT, 'Evidence', 'm6', 'icon_src')
PORTRAIT_SRC = os.path.join(EVID, 'portraits')
SKILLS = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json')
DEST = '/Game/CBJQ/UI'

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
TC = unreal.TextureCompressionSettings
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'icons': {}, 'portraits': {}}


def import_tex(src, dest_name):
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = DEST
    t.destination_name = dest_name
    t.automated = True
    t.replace_existing = True
    t.replace_existing_settings = True
    t.save = True
    at.import_asset_tasks([t])
    tex = unreal.load_asset(DEST + '/' + dest_name)
    if tex is None:
        return False
    try:
        tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
        unreal.EditorLoadingAndSavingUtils.save_packages([tex.get_outermost()], False)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (dest_name, exc))
    return True


def main():
    os.makedirs(EVID, exist_ok=True)
    cfg = json.load(open(SKILLS, encoding='utf-8'))
    for s in cfg['skills']:
        role = s.get('role')
        if role not in ('Normal', 'Burst'):
            continue
        unit = s['unitId']
        suffix = 'E' if role == 'Normal' else 'Q'
        icon = s.get('icon') or ''
        src = os.path.join(ICON_SRC, icon + '.png')
        dest_name = 'T_Unit_%s_%s' % (unit, suffix)
        rec = {'icon': icon, 'asset': DEST + '/' + dest_name}
        if not icon or not os.path.exists(src):
            REPORT['errors'].append('missing icon source %s for %s' % (src, unit))
            rec['ok'] = False
        else:
            ok = import_tex(src, dest_name)
            rec['ok'] = ok
            if not ok:
                REPORT['errors'].append('icon import failed ' + dest_name)
        REPORT['icons']['%s_%s' % (unit, suffix)] = rec
    for unit in cfg['units']:
        uid = unit['unitId']
        src = os.path.join(PORTRAIT_SRC, 'Unit_%s.png' % uid)
        dest_name = 'T_UnitPortrait_%s' % uid
        rec = {'source': src, 'asset': DEST + '/' + dest_name}
        if not os.path.exists(src):
            REPORT['portraits'][uid] = {'ok': False, 'missing_source': True}
            REPORT['warnings'].append('portrait source missing for ' + uid)
            continue
        ok = import_tex(src, dest_name)
        rec['ok'] = ok
        if not ok:
            REPORT['errors'].append('portrait import failed ' + dest_name)
        REPORT['portraits'][uid] = rec
    REPORT['ok'] = not REPORT['errors']
    print('icons ok', sum(1 for v in REPORT['icons'].values() if v.get('ok')), '/', len(REPORT['icons']),
          'portraits ok', sum(1 for v in REPORT['portraits'].values() if v.get('ok')))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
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
