# -*- coding: utf-8 -*-
"""R1-B3: import whole-texture plan2 albedos and create 5 pilot MIs (default OFF), reusing body_v2 PBR maps.
Plan2: tile085_dn055, tile085_dn065 (noTile_dn055 imported for reference)
Plan3: pbr_weak (normal 1.0 / roughScale 1.15 / pore 1.0), pbr_strong (1.4 / 1.3 / 1.2), tile085_dn055+pbr_strong
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/apply_realism_body_v3.py -TimeoutSec 600
Report: Evidence/m6/realism_pilot/body_v3/apply_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
B3 = os.path.join(EV, 'body_v3')
TEX = os.path.join(B3, 'tex_src')
OUT = os.path.join(B3, 'apply_report.json')
DEST = '/Game/CBJQ/RealismPilot/Body'
TEX_DEST = DEST + '/Textures'
SRC_MI = '/Game/CBJQ/Characters/girl007/Skins/girl007a_04/Materials/girl007a_04_body00_inst'
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
TC = unreal.TextureCompressionSettings
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'textures': [], 'mis': []}


def save(a):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([a.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(a, False))
        except Exception:
            return False


def import_png(src, name):
    if not os.path.isfile(src):
        REPORT['errors'].append('missing ' + src)
        return None
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = TEX_DEST
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.replace_existing_settings = True
    t.save = True
    at.import_asset_tasks([t])
    tex = unreal.load_asset(TEX_DEST + '/' + name)
    if tex is None:
        REPORT['errors'].append('import failed ' + name)
        return None
    try:
        tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    REPORT['textures'].append(TEX_DEST + '/' + name)
    return tex


def make_mi(name, albedo=None, pbr=False, fine_strength=None, rough_scale=None, pore=None):
    path = DEST + '/' + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    if not eal.duplicate_asset(SRC_MI, path):
        REPORT['errors'].append('duplicate failed ' + path)
        return None
    mic = unreal.load_asset(path)
    if albedo is not None:
        mel.set_material_instance_texture_parameter_value(mic, 'DiffuseTex', albedo)
    if pbr:
        n = unreal.load_asset(TEX_DEST + '/T_Char_girl007a_04_BodySkinDetail_n')
        r = unreal.load_asset(TEX_DEST + '/T_Char_girl007a_04_BodySkinDetail_r')
        if n:
            mel.set_material_instance_texture_parameter_value(mic, 'FinePoreNormalTex', n)
        else:
            REPORT['errors'].append('missing PBR normal asset')
        if r:
            mel.set_material_instance_texture_parameter_value(mic, 'RoughnessTex', r)
        else:
            REPORT['errors'].append('missing PBR roughness asset')
    for k, v in (('FinePoreStrength', fine_strength), ('RoughnessScale', rough_scale), ('PoreStrength', pore)):
        if v is not None:
            try:
                mel.set_material_instance_scalar_parameter_value(mic, k, float(v))
            except Exception as exc:
                REPORT['warnings'].append('%s scalar %s: %r' % (name, k, exc))
    try:
        mel.update_material_instance(mic)
    except Exception:
        pass
    save(mic)
    REPORT['mis'].append({'mi': path, 'pbr': bool(pbr), 'FinePoreStrength': fine_strength, 'RoughnessScale': rough_scale, 'PoreStrength': pore,
                          'albedo': albedo.get_path_name() if albedo else 'inherited(original)'})
    return mic


def main():
    alb = {}
    for mode, texname in (('tile085_dn055', 'T_Char_girl007a_04_BodyRealV3_d_tile085_dn055'),
                          ('tile085_dn065', 'T_Char_girl007a_04_BodyRealV3_d_tile085_dn065'),
                          ('noTile_dn055', 'T_Char_girl007a_04_BodyRealV3_d_noTile_dn055')):
        alb[mode] = import_png(os.path.join(TEX, 'girl007a_04_body00_d_%s.png' % mode), texname)
    make_mi('MI_girl007a_04_body00_PilotBody_v3_tile085_dn055', alb.get('tile085_dn055'))
    make_mi('MI_girl007a_04_body00_PilotBody_v3_tile085_dn065', alb.get('tile085_dn065'))
    make_mi('MI_girl007a_04_body00_PilotBody_v3_noTile_dn055', alb.get('noTile_dn055'))
    make_mi('MI_girl007a_04_body00_PilotBody_v3_pbr_weak', None, pbr=True, fine_strength=1.0, rough_scale=1.15, pore=1.0)
    make_mi('MI_girl007a_04_body00_PilotBody_v3_pbr_strong', None, pbr=True, fine_strength=1.4, rough_scale=1.3, pore=1.2)
    make_mi('MI_girl007a_04_body00_PilotBody_v3_tile085_dn055_pbr', alb.get('tile085_dn055'), pbr=True, fine_strength=1.4, rough_scale=1.3, pore=1.2)
    REPORT['ok'] = not REPORT['errors'] and len(REPORT['mis']) == 6


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    os.makedirs(B3, exist_ok=True)
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
