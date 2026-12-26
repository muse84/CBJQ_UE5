# -*- coding: utf-8 -*-
"""Inventory the operative body/face material slots for girl001/girl002/girl007.

Run in UnrealEditor-Cmd via `py Pipeline/ue/probe_character_materials.py`.
Writes Evidence/m6/character_materials/probe_before.json (and CBJQ_PY_REPORT if set).
"""
import datetime
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials')
os.makedirs(EVID, exist_ok=True)
MEL = unreal.MaterialEditingLibrary

MESHES = {
    'girl001': {
        'body': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
        'face': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
    },
    'girl002': {
        'body': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
        'face': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face',
    },
    'girl007': {
        'body': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
        'face': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face',
    },
}
MAT_DIRS = ['/Game/CBJQ/Operators/Materials', '/Game/Girl001/ColorLookdev/Materials',
            '/Game/CBJQ/Generated/Materials', '/Game/CBJQ/Characters/Materials']
PARENT_PATHS = [
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevUpgradePBR',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevSkin',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevEyeShadow',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevLitDiffuse',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Character',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Hair',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Skin',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Eye',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_FaceDecal',
]

out = {'ok': False, 'errors': [], 'time': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
       'meshes': {}, 'materials': {}, 'mis': {}, 'parents': {}, 'textures': {}}


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def mi_row(path):
    a = unreal.load_asset(path)
    if a is None:
        return {'loaded': False}
    row = {'loaded': True, 'class': a.get_class().get_name(), 'path': path}
    if isinstance(a, unreal.MaterialInstanceConstant):
        try:
            row['parent'] = pn(MEL.get_material_instance_parent(a))
        except Exception:
            row['parent'] = pn(a.get_editor_property('parent'))
        row['textures'] = {}
        for n in list(MEL.get_texture_parameter_names(a)):
            try:
                row['textures'][str(n)] = pn(MEL.get_material_instance_texture_parameter_value(a, n))
            except Exception as e:
                row['textures'][str(n)] = 'ERR:' + str(e)
        row['scalars'] = {}
        for n in list(MEL.get_scalar_parameter_names(a)):
            try:
                row['scalars'][str(n)] = round(float(MEL.get_material_instance_scalar_parameter_value(a, n)), 4)
            except Exception as e:
                row['scalars'][str(n)] = 'ERR:' + str(e)
        row['vectors'] = {}
        for n in list(MEL.get_vector_parameter_names(a)):
            try:
                c = MEL.get_material_instance_vector_parameter_value(a, n)
                row['vectors'][str(n)] = [round(float(c.r), 4), round(float(c.g), 4), round(float(c.b), 4), round(float(c.a), 4)]
            except Exception as e:
                row['vectors'][str(n)] = 'ERR:' + str(e)
    elif isinstance(a, unreal.Material):
        pass
    return row


def mat_row(path):
    a = unreal.load_asset(path)
    if a is None:
        return {'loaded': False}
    row = {'loaded': True, 'path': path}
    if isinstance(a, unreal.Material):
        for prop in ('shading_model', 'blend_mode', 'two_sided', 'opacity_mask_clip_value',
                     'used_with_skeletal_mesh', 'used_with_morph_targets'):
            try:
                row[prop] = str(a.get_editor_property(prop))
            except Exception as e:
                row[prop] = 'ERR:' + str(e)
        row['textures'] = [str(x) for x in MEL.get_texture_parameter_names(a)]
        row['scalars'] = [str(x) for x in MEL.get_scalar_parameter_names(a)]
        row['vectors'] = [str(x) for x in MEL.get_vector_parameter_names(a)]
        row['expressions'] = int(MEL.get_num_material_expressions(a))
    return row


def tex_row(path):
    a = unreal.load_asset(path)
    if a is None:
        return {'loaded': False}
    r = {'loaded': True, 'class': a.get_class().get_name()}
    if isinstance(a, unreal.Texture2D):
        for prop in ('blueprint_get_size_x', 'blueprint_get_size_y'):
            try:
                r[prop] = int(getattr(a, prop)())
            except Exception:
                pass
        try:
            r['compression_settings'] = str(a.get_editor_property('compression_settings'))
            r['srgb'] = bool(a.get_editor_property('srgb'))
        except Exception:
            pass
    return r


try:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for d in MAT_DIRS:
        try:
            reg.scan_paths_synchronous([d], True)
        except Exception:
            pass

    # 1) Mesh material slots
    for cid, mm in MESHES.items():
        out['meshes'][cid] = {}
        for kind, path in mm.items():
            a = unreal.load_asset(path)
            row = {'path': path, 'loaded': a is not None}
            if a is not None:
                try:
                    row['class'] = a.get_class().get_name()
                except Exception:
                    pass
                mats = []
                try:
                    for m in a.get_editor_property('materials'):
                        slot = str(m.get_editor_property('material_slot_name'))
                        iface = m.get_editor_property('material_interface')
                        mats.append({'slot': slot, 'material': pn(iface)})
                except Exception as e:
                    row['materials_error'] = str(e)
                row['materials'] = mats
            out['meshes'][cid][kind] = row

    # 2) All material instances in the relevant asset dirs
    all_mi_paths = set()
    for d in MAT_DIRS:
        for ad in reg.get_assets_by_path(d, True):
            if str(ad.asset_class_path.asset_name) == 'MaterialInstanceConstant':
                all_mi_paths.add(str(ad.package_name))
    for p in sorted(all_mi_paths):
        if any(k in p for k in ('MI_', 'MI_Upgrade', 'MI_girl')):
            out['mis'][p] = mi_row(p)

    # 3) Parent masters
    for p in PARENT_PATHS:
        out['parents'][p] = mat_row(p)

    # 4) Textures referenced by the slot MIs / parents
    seen = set()
    for row in out['mis'].values():
        for t in (row.get('textures') or {}).values():
            if t and isinstance(t, str) and t.startswith('/Game/'):
                seen.add(t.split('.')[0])
    for p in sorted(seen):
        out['textures'][p] = tex_row(p)

    # 5) Python API facts useful for material authoring
    facts = {}
    for k in ('MaterialProperty', 'MaterialShadingModel', 'SubsurfaceProfile', 'SubsurfaceProfileFactory',
              'MaterialExpressionClearCoatNormalCustomOutput', 'MaterialExpressionSubsurfaceProfile',
              'MaterialExpressionTangentOutput', 'MaterialExpressionHairAttributes'):
        facts[k] = hasattr(unreal, k)
    try:
        facts['MaterialProperty_names'] = [n for n in dir(unreal.MaterialProperty) if n.startswith('MP_')]
    except Exception as e:
        facts['MaterialProperty_names'] = 'ERR:' + str(e)
    try:
        facts['MaterialShadingModel_names'] = [n for n in dir(unreal.MaterialShadingModel) if n.startswith('MSM_')]
    except Exception as e:
        facts['MaterialShadingModel_names'] = 'ERR:' + str(e)
    out['api_facts'] = facts
    out['ok'] = len(out['errors']) == 0
except Exception:
    out['errors'].append(traceback.format_exc())

payload = json.dumps(out, ensure_ascii=False, indent=2)
with open(os.path.join(EVID, 'probe_before.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
unreal.log('CBJQ_CHARMAT_PROBE ok=%s errors=%d mis=%d' % (out['ok'], len(out['errors']), len(out['mis'])))
