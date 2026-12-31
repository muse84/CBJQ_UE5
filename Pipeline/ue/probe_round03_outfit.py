# -*- coding: utf-8 -*-
"""Round 03 outfit/equipment baseline probe (AssetRegistry + MaterialEditingLibrary, no disk scan).

Writes Evidence/quality/2026-12-31-round03-outfit/outfit_probe.json with:
- girl001 base outfit body/face mesh material slots (slot name -> material)
- weapon static mesh material slots
- parent material + MI scalar/vector/texture values for:
  M_Char_Outfit_Cloth, M_Char_Outfit_Metal, M_Char_Outfit_V2 and the girl001 base outfit MIs + weapon MI
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round03-outfit')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'outfit_probe.json')
MEL = unreal.MaterialEditingLibrary
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'meshes': {},
          'materials': {}, 'mis': {}, 'asset_lists': {}}


def log(m):
    unreal.log('CBJQ_PROBE3 ' + str(m))


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def enum_name(v):
    try:
        return str(v)
    except Exception:
        return '?'


def mesh_slots(path):
    row = {'path': path, 'loaded': False, 'slots': []}
    try:
        m = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        return row
    if not m:
        row['error'] = 'not_found'
        return row
    row['loaded'] = True
    row['class'] = m.get_class().get_name()
    try:
        if isinstance(m, unreal.SkeletalMesh):
            for sm in m.get_editor_property('materials'):
                row['slots'].append({
                    'slot': str(sm.get_editor_property('material_slot_name')),
                    'material': pn(sm.get_editor_property('material_interface')),
                })
        elif isinstance(m, unreal.StaticMesh):
            for sm in m.get_editor_property('static_materials'):
                row['slots'].append({
                    'slot': str(sm.get_editor_property('material_slot_name')),
                    'material': pn(sm.get_editor_property('material_interface')),
                })
    except Exception as e:
        row['error'] = repr(e)
    return row


def dump_mat(path):
    row = {'path': path, 'loaded': False}
    try:
        a = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        REPORT['materials'][path] = row
        return row
    if not a:
        row['error'] = 'not_found'
        REPORT['materials'][path] = row
        return row
    row['loaded'] = True
    row['class'] = a.get_class().get_name()
    for prop in ('shading_model', 'blend_mode', 'two_sided'):
        try:
            row[prop] = enum_name(a.get_editor_property(prop))
        except Exception as e:
            row[prop] = 'ERR:%s' % e
    try:
        row['scalar_names'] = [str(x) for x in MEL.get_scalar_parameter_names(a)]
    except Exception as e:
        row['scalar_names'] = 'ERR:%s' % e
    try:
        row['vector_names'] = [str(x) for x in MEL.get_vector_parameter_names(a)]
    except Exception as e:
        row['vector_names'] = 'ERR:%s' % e
    try:
        row['texture_names'] = [str(x) for x in MEL.get_texture_parameter_names(a)]
    except Exception as e:
        row['texture_names'] = 'ERR:%s' % e
    scalars = {}
    for n in (row.get('scalar_names') or []):
        try:
            scalars[n] = round(float(MEL.get_scalar_parameter_value(a, n)), 5)
        except Exception as e:
            scalars[n] = 'ERR:%s' % e
    row['scalar_values'] = scalars
    try:
        row['used_textures'] = [t.get_path_name() for t in MEL.get_used_textures(a) if t]
    except Exception as e:
        row['used_textures'] = 'ERR:%s' % e
    REPORT['materials'][path] = row
    return row


def dump_mi(path):
    row = {'path': path, 'loaded': False}
    try:
        a = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        REPORT['mis'][path] = row
        return row
    if not a:
        row['error'] = 'not_found'
        REPORT['mis'][path] = row
        return row
    row['loaded'] = True
    row['class'] = a.get_class().get_name()
    row['parent'] = pn(a.get_editor_property('parent'))
    try:
        base = a.get_base_material()
        row['base_material'] = pn(base)
    except Exception as e:
        row['base_material'] = 'ERR:%s' % e
    try:
        row['overrides'] = {
            'scalars': [str(x.get_editor_property('parameter_info').get_editor_property('name')) for x in a.get_editor_property('scalar_parameter_values')],
            'vectors': [str(x.get_editor_property('parameter_info').get_editor_property('name')) for x in a.get_editor_property('vector_parameter_values')],
            'textures': [str(x.get_editor_property('parameter_info').get_editor_property('name')) for x in a.get_editor_property('texture_parameter_values')],
        }
    except Exception as e:
        row['overrides'] = 'ERR:%s' % e
    scalars = {}
    for n in MEL.get_scalar_parameter_names(a):
        try:
            scalars[str(n)] = round(float(MEL.get_material_instance_scalar_parameter_value(a, n)), 5)
        except Exception as e:
            scalars[str(n)] = 'ERR:%s' % e
    row['scalars'] = scalars
    vectors = {}
    for n in MEL.get_vector_parameter_names(a):
        try:
            v = MEL.get_material_instance_vector_parameter_value(a, n)
            vectors[str(n)] = [round(v.r, 4), round(v.g, 4), round(v.b, 4), round(v.a, 4)] if v else None
        except Exception as e:
            vectors[str(n)] = 'ERR:%s' % e
    row['vectors'] = vectors
    tex = {}
    for n in MEL.get_texture_parameter_names(a):
        try:
            tex[str(n)] = pn(MEL.get_material_instance_texture_parameter_value(a, n))
        except Exception as e:
            tex[str(n)] = 'ERR:%s' % e
    row['textures'] = tex
    REPORT['mis'][path] = row
    return row


def main():
    # 1. Meshes actually used by the girl001 base outfit + weapon in ACBJQOperativeCharacter::ApplyOperativeVisuals
    for key, p in (
        ('girl001_body', '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary'),
        ('girl001_face', '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade'),
        ('girl001_weapon', '/Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon'),
    ):
        REPORT['meshes'][key] = mesh_slots(p)
        log('MESH %s loaded=%s slots=%s' % (key, REPORT['meshes'][key].get('loaded'), REPORT['meshes'][key].get('slots')))
        REPORT['meshes'][key]['log_slots'] = [s.get('slot') + ' <- ' + str(s.get('material')) for s in REPORT['meshes'][key].get('slots', [])]

    # 2. Parent materials
    for p in (
        '/Game/CBJQ/Characters/Materials/M_Char_Outfit_Cloth',
        '/Game/CBJQ/Characters/Materials/M_Char_Outfit_Metal',
        '/Game/CBJQ/Characters/Materials/M_Char_Outfit_V2',
        '/Game/CBJQ/Generated/Materials/M_CBJQ_Character',
    ):
        r = dump_mat(p)
        log('MAT %s loaded=%s shade=%s scalars=%s' % (p, r.get('loaded'), r.get('shading_model'), r.get('scalar_values')))

    # 3. girl001 base outfit MIs (skin01101 -> variant none -> prefix MI_UpgradePBR_ in /Game/Girl001/ColorLookdev/Materials)
    mi_list = [
        '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_body00_inst',
        '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_body01_inst',
        '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_body02_inst',
        '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_part01_inst',
        '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_part01_inst_2',
        '/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst',
    ]
    for p in mi_list:
        r = dump_mi(p)
        log('MI %s loaded=%s parent=%s overrides=%s scalars=%s' % (p, r.get('loaded'), r.get('parent'), r.get('overrides'), r.get('scalars')))

    # 4. Asset registry listing of outfit-related folders (names only, no disk scan)
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    paths = ['/Game/CBJQ/RealismPilot', '/Game/CBJQ/Characters/Materials',
             '/Game/Girl001/ColorLookdev/Materials', '/Game/CBJQ/Operators/Materials']
    try:
        reg.scan_paths_synchronous(paths, force_rescan=False)
    except Exception as e:
        REPORT['errors'].append('scan: %r' % e)
    for p in paths:
        try:
            REPORT['asset_lists'][p] = sorted(['%s.%s' % (str(ad.package_name), str(ad.asset_name)) for ad in reg.get_assets_by_path(p, recursive=True)])
        except Exception as e:
            REPORT['asset_lists'][p] = 'ERR:%s' % e
    REPORT['ok'] = not REPORT['errors']


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    rep = os.environ.get('CBJQ_PY_REPORT')
    if rep:
        with open(rep, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'], 'out': OUT}, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
