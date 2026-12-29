# -*- coding: utf-8 -*-
"""R1-C skin material pilot: import RoughC breakup maps, create SP_Char_Skin_CWeak/CStrong,
clone M_Char_Skin_V2 -> M_Char_Skin_CWeak/CStrong, create 18 pilot MIs under /Game/CBJQ/RealismPilot/SkinC/{weak,strong}/.
Default assets untouched. Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/apply_realism_skin_c.py -TimeoutSec 900
Report: Evidence/m6/realism_pilot/skin_c/apply_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot', 'skin_c')
ROUGH_SRC = os.path.join(EV, 'rough_src')
OUT = os.path.join(EV, 'apply_report.json')
DEST = '/Game/CBJQ/RealismPilot/SkinC'
SP_SRC = '/Game/CBJQ/Characters/Materials/SP_Char_Skin'
MAT_SRC = '/Game/CBJQ/Characters/Materials/M_Char_Skin_V2'
GIRLS = ('girl001', 'girl002', 'girl007')
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
TC = unreal.TextureCompressionSettings
SP_PARAMS = {
    'weak': {'mean_free_path_distance': 1.6, 'mean_free_path_color': (1.0, 0.28, 0.18, 1.0), 'scattering_distribution': 0.80},
    'strong': {'mean_free_path_distance': 2.0, 'mean_free_path_color': (1.0, 0.25, 0.16, 1.0), 'scattering_distribution': 0.85},
}
TIER_SCALARS = {
    'weak': {'PoreStrength_face': 1.20, 'PoreStrength_body': 1.20, 'FinePoreStrength_face': 0.80, 'FinePoreStrength_body': 0.75,
             'PoreTiling_face': 12.0, 'PoreTiling_body': 14.0, 'FinePoreTiling_face': 14.0, 'FinePoreTiling_body': 16.0,
             'Specular': 0.46, 'SubsurfaceStrength': 0.70, 'OilStrength_face': 0.20, 'OilStrength_body': 0.12,
             'OilSpecBoost_face': 0.14, 'OilSpecBoost_body': 0.08},
    'strong': {'PoreStrength_face': 1.55, 'PoreStrength_body': 1.50, 'FinePoreStrength_face': 1.00, 'FinePoreStrength_body': 0.95,
               'PoreTiling_face': 16.0, 'PoreTiling_body': 20.0, 'FinePoreTiling_face': 18.0, 'FinePoreTiling_body': 22.0,
               'Specular': 0.50, 'SubsurfaceStrength': 0.90, 'OilStrength_face': 0.26, 'OilStrength_body': 0.16,
               'OilSpecBoost_face': 0.18, 'OilSpecBoost_body': 0.10},
}
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'textures': [], 'sp': {}, 'masters': {}, 'mis': []}


def save(a):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([a.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(a, False))
        except Exception:
            return False


def import_png(src, dest_dir, name):
    if not os.path.isfile(src):
        REPORT['errors'].append('missing ' + src)
        return None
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
        REPORT['errors'].append('import failed ' + name)
        return None
    try:
        tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    REPORT['textures'].append(dest_dir + '/' + name)
    return tex


def duplicate(src_path, dst_path):
    if eal.does_asset_exist(dst_path):
        eal.delete_asset(dst_path)
    ok = eal.duplicate_asset(src_path, dst_path)
    return unreal.load_asset(dst_path) if ok else None


def main():
    # 1) RoughC textures -> /Game/CBJQ/Characters/<girl>/Derived/RealismC/
    for g in GIRLS:
        dest = '/Game/CBJQ/Characters/%s/Derived/RealismC' % g
        for part in ('Face', 'Body'):
            for tier in ('weak', 'strong'):
                src = os.path.join(ROUGH_SRC, 'T_Char_%s_%sRoughC_%s_r.png' % (g, part, tier))
                import_png(src, dest, 'T_Char_%s_%sRoughC_%s_r' % (g, part, tier))
    # 2) SP assets
    sp_assets = {}
    for tier in ('weak', 'strong'):
        sp = duplicate(SP_SRC, DEST + '/SP_Char_Skin_C%s' % ('Weak' if tier == 'weak' else 'Strong'))
        if sp is None:
            REPORT['errors'].append('duplicate SP failed ' + tier)
            continue
        try:
            st = sp.get_editor_property('settings')
            p = SP_PARAMS[tier]
            st.set_editor_property('mean_free_path_distance', p['mean_free_path_distance'])
            c = p['mean_free_path_color']
            st.set_editor_property('mean_free_path_color', unreal.LinearColor(c[0], c[1], c[2], c[3]))
            st.set_editor_property('scattering_distribution', p['scattering_distribution'])
            sp.set_editor_property('settings', st)
            save(sp)
            st2 = unreal.load_asset(sp.get_path_name().split('.')[0]).get_editor_property('settings')
            REPORT['sp'][tier] = {'asset': sp.get_path_name(), 'distance': float(st2.get_editor_property('mean_free_path_distance')),
                                  'scattering': float(st2.get_editor_property('scattering_distribution'))}
            sp_assets[tier] = sp
        except Exception as exc:
            REPORT['errors'].append('SP %s settings: %r' % (tier, exc))
    # 3) masters
    masters = {}
    for tier in ('weak', 'strong'):
        name = 'M_Char_Skin_C%s' % ('Weak' if tier == 'weak' else 'Strong')
        mat = duplicate(MAT_SRC, DEST + '/' + name)
        if mat is None:
            REPORT['errors'].append('duplicate master failed ' + tier)
            continue
        try:
            mat.set_editor_property('subsurface_profile', sp_assets[tier])
            save(mat)
            got = mat.get_editor_property('subsurface_profile')
            REPORT['masters'][tier] = {'asset': mat.get_path_name(), 'subsurface_profile': got.get_path_name() if got else None}
            masters[tier] = mat
        except Exception as exc:
            REPORT['errors'].append('master %s sp set: %r' % (tier, exc))
    # 4) pilot MIs: original MI -> duplicate under tier folder with same asset name
    mi_map = {
        'girl001': {'face': ['/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_face01_inst',
                             '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_face01_inst_2'],
                    'body': ['/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_body00_inst']},
        'girl002': {'face': ['/Game/CBJQ/Operators/Materials/MI_girl002_face01_inst', '/Game/CBJQ/Operators/Materials/MI_girl002_face01_inst_2'],
                    'body': ['/Game/CBJQ/Operators/Materials/MI_girl002_body00_inst']},
        'girl007': {'face': ['/Game/CBJQ/Operators/Materials/MI_girl007_face01_inst', '/Game/CBJQ/Operators/Materials/MI_girl007_face01_inst_2'],
                    'body': ['/Game/CBJQ/Operators/Materials/MI_girl007_body00_inst']},
    }
    for tier in ('weak', 'strong'):
        if tier not in masters:
            continue
        for g in GIRLS:
            for part, srcs in mi_map[g].items():
                tex_path = '/Game/CBJQ/Characters/%s/Derived/RealismC/T_Char_%s_%sRoughC_%s_r' % (g, g, 'Face' if part == 'face' else 'Body', tier)
                rough_tex = unreal.load_asset(tex_path)
                if rough_tex is None:
                    REPORT['errors'].append('missing rough tex ' + tex_path)
                for src_path in srcs:
                    asset_name = src_path.rsplit('/', 1)[-1]
                    dst_path = '%s/%s/%s' % (DEST, tier, asset_name)
                    mic = duplicate(src_path, dst_path)
                    if mic is None:
                        REPORT['errors'].append('duplicate MI failed ' + dst_path)
                        continue
                    try:
                        mel.set_material_instance_parent(mic, masters[tier])
                    except Exception as exc:
                        REPORT['errors'].append('parent %s: %r' % (dst_path, exc))
                    if rough_tex:
                        mel.set_material_instance_texture_parameter_value(mic, 'RoughnessTex', rough_tex)
                    sc = TIER_SCALARS[tier]
                    params = {
                        'PoreStrength': sc['PoreStrength_%s' % part], 'FinePoreStrength': sc['FinePoreStrength_%s' % part],
                        'PoreTiling': sc['PoreTiling_%s' % part], 'FinePoreTiling': sc['FinePoreTiling_%s' % part],
                        'Specular': sc['Specular'], 'SubsurfaceStrength': sc['SubsurfaceStrength'],
                        'OilStrength': sc['OilStrength_%s' % part], 'OilSpecBoost': sc['OilSpecBoost_%s' % part],
                    }
                    for k, v in params.items():
                        try:
                            mel.set_material_instance_scalar_parameter_value(mic, k, float(v))
                        except Exception as exc:
                            REPORT['warnings'].append('%s %s: %r' % (dst_path, k, exc))
                    try:
                        mel.update_material_instance(mic)
                    except Exception:
                        pass
                    save(mic)
                    REPORT['mis'].append({'tier': tier, 'girl': g, 'part': part, 'mi': dst_path, 'source': src_path, 'roughness': tex_path, 'scalars': params})
    REPORT['ok'] = not REPORT['errors'] and len(REPORT['mis']) == 18


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    os.makedirs(EV, exist_ok=True)
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
