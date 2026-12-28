# -*- coding: utf-8 -*-
"""Rollback for apply_skin_variant_face_masks.py: restore recorded old DetailAlbedoTex / OilMaskTex
paths on the 8 variants' Skin_V2 MIs from Evidence/m6/character_skins/face_masks_before_state.json.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/rollback_skin_variant_face_masks.py -TimeoutSec 1200
Report: Evidence/m6/character_skins/face_masks_rollback_report.json
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
BEFORE = os.path.join(EVID, 'face_masks_before_state.json')
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'restored': {}}


def log(msg):
    unreal.log('CBJQ_VARIANT_FACE_MASKS_ROLLBACK ' + str(msg))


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
    state = json.load(open(BEFORE, encoding='utf-8'))
    for key, rec in state.items():
        mi_path = rec['mi'].split('.')[0]
        mi = unreal.load_asset(mi_path)
        if mi is None:
            REPORT['errors'].append('%s: MI not found %s' % (key, mi_path))
            continue
        done = {}
        for param, old in rec.get('params', {}).items():
            if not old:
                continue
            t = unreal.load_asset(old) if eal.does_asset_exist(old) else None
            if t is None:
                REPORT['errors'].append('%s %s: old texture missing %s' % (key, param, old))
                continue
            mel.set_material_instance_texture_parameter_value(mi, param, t)
            done[param] = old
        try:
            mel.update_material_instance(mi)
        except Exception:
            pass
        save(mi)
        REPORT['restored'][key] = done
        log('%s restored=%s' % (key, done))
    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s mi=%d errors=%d' % (REPORT['ok'], len(REPORT['restored']), len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(os.path.join(EVID, 'face_masks_rollback_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
