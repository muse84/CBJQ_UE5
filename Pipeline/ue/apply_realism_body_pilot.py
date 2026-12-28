# -*- coding: utf-8 -*-
"""R1-B2: import body_v2 redrawn albedos + derived PBR maps and create pilot MIs (default OFF).
Sources: Evidence/m6/realism_pilot/body_v2/tex_src/girl007a_04_body00_d_{dn055,dn065,noTile,dn065_ao06}.png
         Evidence/m6/realism_pilot/body_v2/pbr_src/T_Char_girl007a_04_BodySkinDetail_{n,r,ao}.png
Creates: /Game/CBJQ/RealismPilot/Body/{Textures,Materials} MI_girl007a_04_body00_PilotBody_{dn055,dn065,noTile,best}
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/apply_realism_body_pilot.py -TimeoutSec 600
Report: Evidence/m6/realism_pilot/body_v2/body_pilot_apply_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
B2 = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot', 'body_v2')
TEX = os.path.join(B2, 'tex_src')
PBR = os.path.join(B2, 'pbr_src')
OUT = os.path.join(B2, 'body_pilot_apply_report.json')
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


def import_png(src, name, kind):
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
        if kind == 'n':
            tex.set_editor_property('compression_settings', TC.TC_NORMALMAP)
            tex.set_editor_property('srgb', False)
        elif kind == 'mask':
            tex.set_editor_property('compression_settings', TC.TC_MASKS)
            tex.set_editor_property('srgb', False)
        else:
            tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
            tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    REPORT['textures'].append(TEX_DEST + '/' + name)
    return tex


def make_mi(mi_name, albedo_tex, pbr=None, pore=0.9, rscale=1.15):
    src = unreal.load_asset(SRC_MI)
    if src is None:
        REPORT['errors'].append('source MI missing ' + SRC_MI)
        return None
    path = DEST + '/' + mi_name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    if not eal.duplicate_asset(SRC_MI, path):
        REPORT['errors'].append('duplicate failed ' + path)
        return None
    mic = unreal.load_asset(path)
    mel.set_material_instance_texture_parameter_value(mic, 'DiffuseTex', albedo_tex)
    try:
        mel.set_material_instance_scalar_parameter_value(mic, 'PoreStrength', float(pore))
        mel.set_material_instance_scalar_parameter_value(mic, 'RoughnessScale', float(rscale))
    except Exception as exc:
        REPORT['warnings'].append('%s scalars: %r' % (mi_name, exc))
    if pbr:
        if pbr.get('normal'):
            mel.set_material_instance_texture_parameter_value(mic, 'FinePoreNormalTex', pbr['normal'])
            try:
                mel.set_material_instance_scalar_parameter_value(mic, 'FinePoreStrength', 1.2)
            except Exception:
                pass
        if pbr.get('rough'):
            mel.set_material_instance_texture_parameter_value(mic, 'RoughnessTex', pbr['rough'])
    try:
        mel.update_material_instance(mic)
    except Exception:
        pass
    save(mic)
    REPORT['mis'].append({'mi': path, 'sourceMI': SRC_MI, 'poreStrength': pore, 'roughnessScale': rscale, 'pbr': bool(pbr)})
    return mic


def main():
    alb = {}
    for mode in ('dn055', 'dn065', 'noTile', 'dn065_ao06'):
        alb[mode] = import_png(os.path.join(TEX, 'girl007a_04_body00_d_%s.png' % mode), 'T_Char_girl007a_04_BodyReal_d_%s' % mode, 'color')
    pbr = {
        'normal': import_png(os.path.join(PBR, 'T_Char_girl007a_04_BodySkinDetail_n.png'), 'T_Char_girl007a_04_BodySkinDetail_n', 'n'),
        'rough': import_png(os.path.join(PBR, 'T_Char_girl007a_04_BodySkinDetail_r.png'), 'T_Char_girl007a_04_BodySkinDetail_r', 'mask'),
        'ao': import_png(os.path.join(PBR, 'T_Char_girl007a_04_BodySkinDetail_ao.png'), 'T_Char_girl007a_04_BodySkinDetail_ao', 'mask'),
    }
    if alb.get('dn055'):
        make_mi('MI_girl007a_04_body00_PilotBody_dn055', alb['dn055'], None, 0.9, 1.15)
    if alb.get('dn065'):
        make_mi('MI_girl007a_04_body00_PilotBody_dn065', alb['dn065'], None, 0.9, 1.15)
    if alb.get('noTile'):
        make_mi('MI_girl007a_04_body00_PilotBody_noTile', alb['noTile'], None, 0.9, 1.15)
    if alb.get('dn065_ao06') and pbr.get('normal'):
        make_mi('MI_girl007a_04_body00_PilotBody_best', alb['dn065_ao06'], pbr, 1.1, 1.25)
    REPORT['ok'] = not REPORT['errors'] and len(REPORT['mis']) == 4


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    os.makedirs(B2, exist_ok=True)
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
