# -*- coding: utf-8 -*-
"""Targeted UE apply for the 8 non-isomorphic face-UV variants (Task 1).

Imports ONLY FaceDetail_d / OilMask_r produced by Pipeline/ue/make_variant_face_masks.py
(via Pipeline/make_skin_variant_derived.py) into
  /Game/CBJQ/Characters/<girl>/Skins/<variant>/Derived/
and re-points Skin_V2 material instances (direct children of .../<variant>/Materials):
  DetailAlbedoTex -> T_Char_<variant>_FaceDetail_d
  OilMaskTex      -> T_Char_<variant>_OilMask_r
Other params, other MIs, other variants untouched. No full re-import of the 26 variants.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/apply_skin_variant_face_masks.py -TimeoutSec 1200
Report: Evidence/m6/character_skins/face_masks_apply_report.json
        Evidence/m6/character_skins/face_masks_before_state.json (for rollback)
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
WORK = os.path.join(EVID, 'derived_work')
MANIFEST = os.path.join(EVID, 'derived_work_manifest.json')
TARGET_VARIANTS = ['girl001b', 'girl001b_02', 'girl002b', 'girl002b_02',
                   'girl007a', 'girl007a_02', 'girl007a_04', 'girl007a_05']
TC = unreal.TextureCompressionSettings
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'variants': {}}
BEFORE = {}


def log(msg):
    unreal.log('CBJQ_VARIANT_FACE_MASKS ' + str(msg))


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def import_png(src, dest_dir, name):
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = dest_dir
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.replace_existing_settings = True
    t.save = True
    at.import_asset_tasks([t])
    tex = unreal.load_asset(dest_dir + '/' + name)
    if tex is None:
        return False
    low = name.lower()
    try:
        if low.endswith('_r'):
            tex.set_editor_property('compression_settings', TC.TC_MASKS)
            tex.set_editor_property('srgb', False)
        else:
            tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
            tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    return True


def set_tex(mi, param, pkg, before_rec):
    old = None
    try:
        old_t = mel.get_material_instance_texture_parameter_value(mi, param)
        old = old_t.get_path_name() if old_t else None
    except Exception:
        pass
    before_rec[param] = old.split('.')[0] if old else None
    t = unreal.load_asset(pkg) if eal.does_asset_exist(pkg) else None
    if t is None:
        return False
    mel.set_material_instance_texture_parameter_value(mi, param, t)
    return True


def main():
    os.makedirs(EVID, exist_ok=True)
    manifest = json.load(open(MANIFEST, encoding='utf-8'))
    for variant in TARGET_VARIANTS:
        info = manifest['variants'][variant]
        girl = info['girl']
        if 'face_masks_3d' not in info:
            REPORT['errors'].append('%s: manifest has no face_masks_3d (rerun make_skin_variant_derived.py)' % variant)
            continue
        rec = {'imported': [], 'mis': {}}
        dest_derived = '/Game/CBJQ/Characters/%s/Skins/%s/Derived' % (girl, variant)
        base_derived = '/Game/CBJQ/Characters/%s/Derived' % girl
        workdir = os.path.join(WORK, variant)
        for suf, ext in (('FaceDetail_d', 'png'), ('OilMask_r', 'png')):
            fn = 'T_Char_%s_%s.%s' % (variant, suf, ext)
            name = os.path.splitext(fn)[0]
            if import_png(os.path.join(workdir, fn), dest_derived, name):
                rec['imported'].append(name)
            else:
                REPORT['errors'].append('import failed %s/%s' % (variant, name))
        if len(rec['imported']) != 2:
            continue
        mat_dir = '/Game/CBJQ/Characters/%s/Skins/%s/Materials' % (girl, variant)
        if not eal.does_directory_exist(mat_dir):
            REPORT['errors'].append('no Materials folder for ' + variant)
            continue
        assets = [str(ap) for ap in eal.list_assets(mat_dir, recursive=True, include_folder=False)]
        for ap in assets:
            if '/' in ap.split('.')[0][len(mat_dir) + 1:]:
                continue
            mi = unreal.load_asset(ap)
            if not isinstance(mi, unreal.MaterialInstanceConstant):
                continue
            try:
                parent = mi.get_editor_property('parent')
                pname = parent.get_path_name() if parent else ''
            except Exception:
                pname = ''
            if 'M_Char_Skin_V2' not in pname:
                continue
            mi_name = mi.get_name()
            key = '%s/%s' % (variant, mi_name)
            before_rec = {}
            try:
                ok1 = set_tex(mi, 'DetailAlbedoTex', dest_derived + '/T_Char_%s_FaceDetail_d' % variant, before_rec)
                ok2 = set_tex(mi, 'OilMaskTex', dest_derived + '/T_Char_%s_OilMask_r' % variant, before_rec)
                if not (ok1 and ok2):
                    REPORT['errors'].append('%s: texture asset missing' % key)
                    continue
            except Exception as exc:
                REPORT['errors'].append('%s: %r' % (key, exc))
                continue
            try:
                mel.update_material_instance(mi)
            except Exception:
                pass
            save(mi)
            # expected before: base girl derived masks
            for p, bp in (('DetailAlbedoTex', base_derived + '/T_Char_%s_FaceDetail_d' % girl),
                          ('OilMaskTex', base_derived + '/T_Char_%s_OilMask_r' % girl)):
                if before_rec.get(p) != bp:
                    REPORT['warnings'].append('%s %s before=%s expected=%s' % (key, p, before_rec.get(p), bp))
            BEFORE[key] = {'mi': ap, 'params': before_rec}
            rec['mis'][mi_name] = before_rec
        REPORT['variants'][variant] = rec
        log('%s imported=%d mis=%d' % (variant, len(rec['imported']), len(rec['mis'])))
    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s variants=%d mis=%d errors=%d warnings=%d' % (
        REPORT['ok'], len(REPORT['variants']), len(BEFORE), len(REPORT['errors']), len(REPORT['warnings'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(os.path.join(EVID, 'face_masks_apply_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    with open(os.path.join(EVID, 'face_masks_before_state.json'), 'w', encoding='utf-8') as f:
        json.dump(BEFORE, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
