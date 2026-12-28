# -*- coding: utf-8 -*-
"""Roll back the per-variant derived textures:
  - restore every MI parameter recorded in Evidence/m6/character_skins/derived_before_state.json (base Derived paths)
  - delete /Game/CBJQ/Characters/<girl>/Skins/<variant>/Derived for every variant in derived_work_manifest.json
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/rollback_skin_variant_derived.py
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
MANIFEST = os.path.join(EVID, 'derived_work_manifest.json')
BEFORE = os.path.join(EVID, 'derived_before_state.json')
MAT_ROOT = '/Game/CBJQ/Characters'
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
REPORT = {'ok': False, 'restored': 0, 'deleted': [], 'errors': []}


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def main():
    before = json.load(open(BEFORE, encoding='utf-8')) if os.path.exists(BEFORE) else {}
    for key, params in before.items():
        variant, mi_name = key.split('/', 1)
        girl = None
        # locate the MI under Skins/<variant>/Materials
        cands = []
        for g in ('girl001', 'girl002', 'girl007', 'girl020'):
            p = '%s/%s/Skins/%s/Materials/%s' % (MAT_ROOT, g, variant, mi_name)
            if eal.does_asset_exist(p):
                cands.append(p)
                girl = g
        if not cands:
            REPORT['errors'].append('MI not found for ' + key)
            continue
        mi = unreal.load_asset(cands[0])
        if mi is None:
            REPORT['errors'].append('MI load failed ' + key)
            continue
        changed = False
        for param, old in params.items():
            if not old:
                continue
            t = unreal.load_asset(old)
            if t is None:
                REPORT['errors'].append('restore texture missing %s for %s.%s' % (old, key, param))
                continue
            try:
                mel.set_material_instance_texture_parameter_value(mi, param, t)
                changed = True
            except Exception as exc:
                REPORT['errors'].append('%s.%s: %r' % (key, param, exc))
        if changed:
            try:
                mel.update_material_instance(mi)
            except Exception:
                pass
            save(mi)
            REPORT['restored'] += 1
    if os.path.exists(MANIFEST):
        man = json.load(open(MANIFEST, encoding='utf-8'))
        for variant, info in man.get('variants', {}).items():
            d = '%s/%s/Skins/%s/Derived' % (MAT_ROOT, info['girl'], variant)
            if eal.does_directory_exist(d):
                try:
                    eal.delete_directory(d)
                    REPORT['deleted'].append(d)
                except Exception as exc:
                    REPORT['errors'].append('%s: %r' % (d, exc))
    REPORT['ok'] = not REPORT['errors']


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(os.path.join(EVID, 'derived_rollback_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
