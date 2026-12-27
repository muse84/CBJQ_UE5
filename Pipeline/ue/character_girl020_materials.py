# -*- coding: utf-8 -*-
"""Create girl020 (卜卜) material instances on the existing character masters and bind them to the
girl020 Body / Face SkeletalMeshes. Same parameter conventions as the three base chars
(character_life_materials.py / character_eye_v3_materials.py / character_outfit_v3_materials.py).

MI location: /Game/CBJQ/Operators/Materials/MI_girl020_<slot>
  body00_inst            -> M_Char_Skin_V2
  body01..04_inst        -> M_Char_Outfit_Cloth
  hair01_inst / _2       -> M_Char_Hair_V2 ; hair01_shadow_inst -> parent MI_girl020_hair01_inst
  face01_inst / _2       -> M_Char_Skin_V2
  eye01_inst             -> M_Char_Eye_V3  ; eye01_shadow_inst -> parent MI_girl020_eye01_inst
Textures come from /Game/CBJQ/Operators/girl020/Textures (import_girl020.py) and the derived maps
from /Game/CBJQ/Characters/girl020/Derived (Pipeline/make_girl020_derived.py).
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/character_girl020_materials.py
Report: Evidence/m6/character_girl020/materials_report.json (+ before_state.json for rollback).
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_girl020')
GIRL = 'girl020'
MATROOT = '/Game/CBJQ/Characters/Materials'
MI_DIR = '/Game/CBJQ/Operators/Materials'
TEX = '/Game/CBJQ/Operators/girl020/Textures'
DER = '/Game/CBJQ/Characters/girl020/Derived'
SHARED = '/Game/CBJQ/Characters/Shared/Derived'
MESH_DIR = '/Game/CBJQ/Operators/girl020/Meshes'
WHITE = (1.0, 1.0, 1.0, 1.0)

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'mis': {}}

EYE_SCALARS = [('CatchlightStrength', 0.02), ('DetailStrength', 0.65), ('WetStrength', 0.35), ('WetSpecBoost', 0.10),
               ('ParallaxStrength', 0.5), ('Specular', 0.85), ('IrisGlow', 0.06), ('ClearCoat', 0.6), ('ClearCoatRoughness', 0.06)]
HAIR_SCALARS = [('HairFineTiling', 1.0), ('HairFineStrength', 0.45), ('BacklightStrength', 0.06), ('Roughness', 0.34), ('Specular', 0.6)]
CLOTH_SCALARS = [('DetailTiling', 4.2), ('DetailNormalStrength', 0.38), ('DetailRoughStrength', 0.32), ('Specular', 0.45),
                 ('FuzzBoost', 1.15), ('ClothWeight', 0.45), ('Roughness', 0.55)]


def log(msg):
    unreal.log('CBJQ_GIRL020_MAT ' + str(msg))


def save(asset):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([asset.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(asset, False))
        except Exception:
            return False


def mi_path(slot):
    return MI_DIR + '/MI_' + slot


# slot -> builder description
# kind: skin / cloth / hair / eye / child(<parent slot>)
MIS = [
    ('girl020_body00_inst', 'skin_body'),
    ('girl020_body01_inst', 'cloth'),
    ('girl020_body02_inst', 'cloth'),
    ('girl020_body03_inst', 'cloth2'),
    ('girl020_body04_inst', 'cloth2'),
    ('girl020_hair01_inst', 'hair'),
    ('girl020_hair01_inst_2', 'hair'),
    ('girl020_hair01_shadow_inst', 'child_hair'),
    ('girl020_face01_inst', 'skin_face'),
    ('girl020_face01_inst_2', 'skin_face'),
    ('girl020_eye01_inst', 'eye'),
    ('girl020_eye01_shadow_inst', 'child_eye'),
]


def tex_param(mi, pname, asset_path):
    t = unreal.load_asset(asset_path)
    if t is None:
        REPORT['warnings'].append('missing tex %s for %s' % (asset_path, mi.get_name()))
        return False
    try:
        mel.set_material_instance_texture_parameter_value(mi, pname, t)
        return True
    except Exception as exc:
        REPORT['warnings'].append('tex %s on %s: %r' % (pname, mi.get_name(), exc))
        return False


def scalar_params(mi, pairs):
    for n, v in pairs:
        try:
            mel.set_material_instance_scalar_parameter_value(mi, n, float(v))
        except Exception as exc:
            REPORT['warnings'].append('scalar %s on %s: %r' % (n, mi.get_name(), exc))


def vector_param(mi, n, rgba):
    try:
        mel.set_material_instance_vector_parameter_value(mi, n, unreal.LinearColor(*rgba))
    except Exception as exc:
        REPORT['warnings'].append('vector %s on %s: %r' % (n, mi.get_name(), exc))


def make_mi(slot, kind):
    path = mi_path(slot)
    name = 'MI_' + slot
    parent_path = None
    if kind in ('skin_body', 'skin_face'):
        parent_path = MATROOT + '/M_Char_Skin_V2'
    elif kind in ('cloth', 'cloth2'):
        parent_path = MATROOT + '/M_Char_Outfit_Cloth'
    elif kind == 'hair':
        parent_path = MATROOT + '/M_Char_Hair_V2'
    elif kind == 'eye':
        parent_path = MATROOT + '/M_Char_Eye_V3'
    elif kind == 'child_hair':
        parent_path = mi_path('girl020_hair01_inst')
    elif kind == 'child_eye':
        parent_path = mi_path('girl020_eye01_inst')
    parent = unreal.load_asset(parent_path) if eal.does_asset_exist(parent_path) else None
    if parent is None:
        raise RuntimeError('parent missing: %s' % parent_path)
    existed = eal.does_asset_exist(path)
    if existed:
        eal.delete_asset(path)
    mi = at.create_asset(name, MI_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mi is None:
        raise RuntimeError('create MI failed: ' + path)
    mel.set_material_instance_parent(mi, parent)

    if kind == 'skin_body':
        tex_param(mi, 'DiffuseTex', TEX + '/girl020_body00_d')
        tex_param(mi, 'NormalTex', TEX + '/girl020_body00_n')
        tex_param(mi, 'DetailAlbedoTex', DER + '/T_Char_girl020_FaceDetail_d')
        tex_param(mi, 'OilMaskTex', DER + '/T_Char_girl020_OilMask_r')
        tex_param(mi, 'FinePoreNormalTex', DER + '/T_Char_girl020_BodyPoreFine_n')
        scalar_params(mi, [('DetailStrength', 0.55), ('OilStrength', 0.15), ('OilSpecBoost', 0.05), ('FinePoreStrength', 0.432), ('FinePoreTiling', 11.0)])
        vector_param(mi, 'Tint', WHITE)
    elif kind == 'skin_face':
        tex_param(mi, 'DiffuseTex', TEX + '/girl020_face01_d')
        tex_param(mi, 'DetailAlbedoTex', DER + '/T_Char_girl020_FaceDetail_d')
        tex_param(mi, 'OilMaskTex', DER + '/T_Char_girl020_OilMask_r')
        tex_param(mi, 'FinePoreNormalTex', DER + '/T_Char_girl020_PoreFine_n')
        scalar_params(mi, [('DetailStrength', 0.45), ('OilStrength', 0.15), ('OilSpecBoost', 0.10), ('FinePoreStrength', 0.48), ('FinePoreTiling', 9.0)])
        vector_param(mi, 'Tint', WHITE)
    elif kind in ('cloth', 'cloth2'):
        suffix = '' if kind == 'cloth' else '2'
        tex_param(mi, 'DiffuseTex', TEX + '/girl020_body01_d' + suffix)
        tex_param(mi, 'NormalTex', TEX + '/girl020_body01_n' + suffix)
        tex_param(mi, 'DetailRoughTex', TEX + '/girl020_body01_r' + suffix)
        tex_param(mi, 'DetailNormalTex', SHARED + '/T_Char_ClothWeave_n')
        scalar_params(mi, CLOTH_SCALARS)
        vector_param(mi, 'Tint', WHITE)
    elif kind == 'hair':
        tex_param(mi, 'DiffuseTex', TEX + '/girl020_hair01_d')
        tex_param(mi, 'NormalTex', TEX + '/girl020_hair01_n')
        tex_param(mi, 'FineNormalTex', DER + '/T_Char_girl020_HairFine_n')
        scalar_params(mi, HAIR_SCALARS)
        vector_param(mi, 'Tint', WHITE)
    elif kind == 'eye':
        tex_param(mi, 'DiffuseTex', TEX + '/girl020_eye01_d')
        tex_param(mi, 'DetailAlbedoTex', DER + '/T_Char_girl020_EyeDetail_d')
        tex_param(mi, 'WetMaskTex', DER + '/T_Char_girl020_EyeWetMask_r')
        scalar_params(mi, EYE_SCALARS)
        vector_param(mi, 'Tint', WHITE)
    # child_* inherit everything from the parent MI
    mel.update_material_instance(mi)
    save(mi)
    return {'mi': path, 'parent': parent_path, 'kind': kind, 'existed': existed}


def bind_mesh(skm_path, bound):
    skm = unreal.load_asset(skm_path)
    if skm is None:
        raise RuntimeError('skm missing: ' + skm_path)
    mats = list(skm.get_editor_property('materials'))
    for m in mats:
        sn = str(m.get_editor_property('material_slot_name'))
        mi = unreal.load_asset(mi_path(sn)) if eal.does_asset_exist(mi_path(sn)) else None
        if mi is None:
            REPORT['warnings'].append('no MI for slot %s on %s' % (sn, skm_path))
            continue
        m.set_editor_property('material_interface', mi)
        bound.append(sn)
    skm.set_editor_property('materials', mats)
    save(skm)
    return bound


def main():
    os.makedirs(EVID, exist_ok=True)
    before = {slot: eal.does_asset_exist(mi_path(slot)) for slot, _ in MIS}
    for slot, kind in MIS:
        try:
            REPORT['mis'][slot] = make_mi(slot, kind)
        except Exception:
            REPORT['errors'].append('MI %s: %s' % (slot, traceback.format_exc().splitlines()[-1]))
    REPORT['boundBody'] = bind_mesh(MESH_DIR + '/girl020_Body', [])
    REPORT['boundFace'] = bind_mesh(MESH_DIR + '/girl020_Face', [])
    # verification: every MI loads, parent set
    verify = {}
    for slot, _ in MIS:
        mi = unreal.load_asset(mi_path(slot))
        verify[slot] = {'loads': mi is not None}
        if mi is not None:
            try:
                verify[slot]['parent'] = mi.get_editor_property('parent').get_path_name()
            except Exception:
                pass
    REPORT['verify'] = verify
    if not all(v['loads'] for v in verify.values()):
        REPORT['errors'].append('some MIs failed to reload')
    with open(os.path.join(EVID, 'before_state.json'), 'w', encoding='utf-8') as f:
        json.dump({'exists_before': before}, f, ensure_ascii=False, indent=2)
    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s mis=%d errors=%d warnings=%d' % (REPORT['ok'], len(REPORT['mis']), len(REPORT['errors']), len(REPORT['warnings'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    if not os.path.isdir(EVID):
        os.makedirs(EVID)
    with open(os.path.join(EVID, 'materials_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
