# -*- coding: utf-8 -*-
"""Import per-variant derived textures (Pipeline/make_skin_variant_derived.py output) and re-point the
variant MIs in /Game/CBJQ/Characters/<girl>/Skins/<variant>/Materials to their own Derived folder.

Per-variant Derived target: /Game/CBJQ/Characters/<girl>/Skins/<variant>/Derived/T_Char_<variant>_*
  Skin_V2 MIs : DetailAlbedoTex = FaceDetail_d, OilMaskTex = OilMask_r,
                FinePoreNormalTex = BodyPoreFine_n (body00) or PoreFine_n (other skin slots)
  Hair_V2 MIs : FineNormalTex = HairFine_n
  Eye_V3  MIs : DetailAlbedoTex = EyeDetail_d, WetMaskTex = EyeWetMask_r
Maps listed in manifest fallback_base (non-isomorphic face UV / missing eye diffuse) keep the base girl map.
Outfit_Cloth / Outfit_V2 DetailNormalTex stays the shared ClothWeave / LeatherGrain.
Shadow MIs (parent = base shadow MI) are left untouched (they inherit).
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/apply_skin_variant_derived.py -TimeoutSec 1200
Report: Evidence/m6/character_skins/derived_apply_report.json (+ derived_before_state.json for rollback).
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
TC = unreal.TextureCompressionSettings
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'variants': {}}
BEFORE = {}


def log(msg):
    unreal.log('CBJQ_VARIANT_DERIVED ' + str(msg))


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
        if low.endswith('_n'):
            tex.set_editor_property('compression_settings', TC.TC_NORMALMAP)
            tex.set_editor_property('srgb', False)
        elif low.endswith('_r'):
            tex.set_editor_property('compression_settings', TC.TC_MASKS)
            tex.set_editor_property('srgb', False)
        else:
            tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
            tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    return True


def tex_path(pkg):
    return unreal.load_asset(pkg) if eal.does_asset_exist(pkg) else None


def set_tex(mi, param, pkg, before_rec):
    old = None
    try:
        old_t = mel.get_material_instance_texture_parameter_value(mi, param)
        old = old_t.get_path_name() if old_t else None
    except Exception:
        pass
    before_rec[param] = old.split('.')[0] if old else None
    t = tex_path(pkg)
    if t is None:
        return False
    mel.set_material_instance_texture_parameter_value(mi, param, t)
    return True


def main():
    os.makedirs(EVID, exist_ok=True)
    manifest = json.load(open(MANIFEST, encoding='utf-8'))
    for variant, info in manifest['variants'].items():
        girl = info['girl']
        rec = {'imported': [], 'mis': {}, 'fallback_base': info.get('fallback_base', [])}
        dest_derived = '/Game/CBJQ/Characters/%s/Skins/%s/Derived' % (girl, variant)
        base_derived = '/Game/CBJQ/Characters/%s/Derived' % girl
        files = info.get('files', {})
        workdir = os.path.join(WORK, variant)
        for fn in sorted(files):
            name = os.path.splitext(fn)[0]
            if import_png(os.path.join(workdir, fn), dest_derived, name):
                rec['imported'].append(name)
            else:
                REPORT['errors'].append('import failed %s/%s' % (variant, name))
        have = set(rec['imported'])

        def pick(suffix):
            nm = 'T_Char_%s_%s' % (variant, suffix)
            if nm in have:
                return dest_derived + '/' + nm
            return base_derived + '/T_Char_%s_%s' % (girl, suffix)

        mat_dir = '/Game/CBJQ/Characters/%s/Skins/%s/Materials' % (girl, variant)
        if not eal.does_directory_exist(mat_dir):
            REPORT['warnings'].append('no Materials folder for ' + variant)
            continue
        assets = [str(ap) for ap in eal.list_assets(mat_dir, recursive=True, include_folder=False)]
        if not assets:
            REPORT['warnings'].append('no assets listed in ' + mat_dir)
        for ap in assets:
            # only MIs directly in Materials/ (no sub-folder)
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
            mi_name = mi.get_name()
            key = '%s/%s' % (variant, mi_name)
            before_rec = {}
            touched = False
            try:
                if 'M_Char_Skin_V2' in pname:
                    set_tex(mi, 'DetailAlbedoTex', pick('FaceDetail_d'), before_rec)
                    set_tex(mi, 'OilMaskTex', pick('OilMask_r'), before_rec)
                    if 'body00' in mi_name.lower():
                        set_tex(mi, 'FinePoreNormalTex', pick('BodyPoreFine_n'), before_rec)
                    else:
                        set_tex(mi, 'FinePoreNormalTex', pick('PoreFine_n'), before_rec)
                    touched = True
                elif 'M_Char_Hair_V2' in pname:
                    set_tex(mi, 'FineNormalTex', pick('HairFine_n'), before_rec)
                    touched = True
                elif 'M_Char_Eye_V3' in pname:
                    set_tex(mi, 'DetailAlbedoTex', pick('EyeDetail_d'), before_rec)
                    set_tex(mi, 'WetMaskTex', pick('EyeWetMask_r'), before_rec)
                    touched = True
                # Cloth / V2 keep shared DetailNormalTex; shadow MIs keep base parent -> untouched
            except Exception as exc:
                REPORT['errors'].append('%s: %r' % (key, exc))
            if touched:
                try:
                    mel.update_material_instance(mi)
                except Exception:
                    pass
                save(mi)
                BEFORE[key] = before_rec
                rec['mis'][mi_name] = before_rec
        REPORT['variants'][variant] = rec
        log('%s imported=%d mis=%d fallback=%s' % (variant, len(rec['imported']), len(rec['mis']), rec['fallback_base']))
    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s variants=%d errors=%d warnings=%d' % (REPORT['ok'], len(REPORT['variants']), len(REPORT['errors']), len(REPORT['warnings'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(os.path.join(EVID, 'derived_apply_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    with open(os.path.join(EVID, 'derived_before_state.json'), 'w', encoding='utf-8') as f:
        json.dump(BEFORE, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
