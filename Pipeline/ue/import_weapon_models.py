# -*- coding: utf-8 -*-
"""Import wp07a / wp10a weapon static meshes + textures + material instances exported by
Pipeline/export_weapon_models.py into /Game/CBJQ/Weapons/{WP07A,WP10A}/.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_weapon_models.py -TimeoutSec 900
Report: Evidence/m6/weapon_models/import_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'weapon_models')
EVID = SRC
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
TC = unreal.TextureCompressionSettings

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'weapons': {}}

WEAPONS = [
    {'id': 'wp07a', 'folder': 'WP07A', 'src_dir': os.path.join(SRC, 'wp07a', 'Game', 'Characters', 'Weapon', 'wp07a_001a'),
     'mesh_gltf': 'wp07a_a001a_sm.gltf', 'mesh_name': 'SM_WP07A_Weapon', 'tex_stem': 'wp07a_a001a', 'mi_name': 'MI_wp07a_a001a_inst'},
    {'id': 'wp10a', 'folder': 'WP10A', 'src_dir': os.path.join(SRC, 'wp10a', 'Game', 'Characters', 'Weapon', 'wp10a_001a'),
     'mesh_gltf': 'wp10a_a001a_s_sm.gltf', 'mesh_name': 'SM_WP10A_Weapon', 'tex_stem': 'wp10a_a001a_s', 'mi_name': 'MI_wp10a_a001a_s_inst'},
]


def log(msg):
    unreal.log('CBJQ_WEAPON_IMPORT ' + str(msg))


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def import_png(src, dest_dir, name, kind):
    if not os.path.isfile(src):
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
        return None
    try:
        if kind == 'n':
            tex.set_editor_property('compression_settings', TC.TC_NORMALMAP)
            tex.set_editor_property('srgb', False)
        elif kind == 'r':
            tex.set_editor_property('compression_settings', TC.TC_MASKS)
            tex.set_editor_property('srgb', False)
        else:
            tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
            tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['errors'].append('tex settings %s: %r' % (name, exc))
    return tex


def build_master():
    pkg = '/Game/CBJQ/Weapons/Common'
    path = pkg + '/M_WP_Surface'
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = at.create_asset('M_WP_Surface', pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('create M_WP_Surface failed')
    default_tex = unreal.load_asset('/Engine/EngineResources/DefaultTexture')
    for name, x, y in (('BaseColor', -650, -250), ('Normal', -650, 0), ('Roughness', -650, 250)):
        n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        n.set_editor_property('parameter_name', name)
        if default_tex:
            n.set_editor_property('texture', default_tex)
        prop = {'BaseColor': unreal.MaterialProperty.MP_BASE_COLOR, 'Normal': unreal.MaterialProperty.MP_NORMAL,
                'Roughness': unreal.MaterialProperty.MP_ROUGHNESS}[name]
        mel.connect_material_property(n, '', prop)
    try:
        mel.recompile_material(mat)
    except Exception:
        pass
    save(mat)
    return mat


def import_weapon(w, master):
    rec = {'ok': False, 'assets': [], 'bounds': None}
    folder = w['folder']
    tex_dir = '/Game/CBJQ/Weapons/%s/Textures' % folder
    mat_dir = '/Game/CBJQ/Weapons/%s/Materials' % folder
    mesh_dir = '/Game/CBJQ/Weapons/%s' % folder
    texs = {}
    for kind in ('d', 'n', 'r'):
        src = os.path.join(w['src_dir'], '%s_%s.png' % (w['tex_stem'], kind))
        t = import_png(src, tex_dir, 'T_%s_%s' % (w['tex_stem'], kind), kind)
        if t:
            texs[kind] = t
            rec['assets'].append(t.get_path_name())
        else:
            REPORT['errors'].append('%s texture missing %s' % (w['id'], src))
    # material instance
    mi_path = mat_dir + '/' + w['mi_name']
    if eal.does_asset_exist(mi_path):
        eal.delete_asset(mi_path)
    mic = at.create_asset(w['mi_name'], mat_dir, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mic:
        mel.set_material_instance_parent(mic, master)
        for pname, kind in (('BaseColor', 'd'), ('Normal', 'n'), ('Roughness', 'r')):
            if kind in texs:
                mel.set_material_instance_texture_parameter_value(mic, pname, texs[kind])
        try:
            mel.update_material_instance(mic)
        except Exception:
            pass
        save(mic)
        rec['assets'].append(mic.get_path_name())
    # static mesh via gltf
    gltf = os.path.join(w['src_dir'], w['mesh_gltf'])
    if not os.path.isfile(gltf):
        REPORT['errors'].append('%s gltf missing %s' % (w['id'], gltf))
        return rec
    if eal.does_asset_exist(mesh_dir + '/' + w['mesh_name']):
        eal.delete_asset(mesh_dir + '/' + w['mesh_name'])
    # remove nested import leftovers from previous runs
    nested = mesh_dir + '/' + w['mesh_name']
    if eal.does_directory_exist(nested):
        try:
            eal.delete_directory(nested)
        except Exception:
            pass
    task = unreal.AssetImportTask()
    task.filename = gltf
    task.destination_path = mesh_dir
    task.destination_name = w['mesh_name']
    task.automated = True
    task.replace_existing = True
    task.save = True
    at.import_asset_tasks([task])
    sm = None
    for o in (task.get_objects() or []):
        if isinstance(o, unreal.StaticMesh):
            sm = o
            break
    if sm is None:
        sm = unreal.load_asset(mesh_dir + '/' + w['mesh_name'])
    if not isinstance(sm, unreal.StaticMesh):
        REPORT['errors'].append('%s mesh import returned %r' % (w['id'], sm))
        return rec
    cur = sm.get_path_name().split('.')[0]
    target = mesh_dir + '/' + w['mesh_name']
    if cur != target:
        try:
            if eal.does_asset_exist(target):
                eal.delete_asset(target)
            if eal.rename_asset(cur, target):
                sm = unreal.load_asset(target) or sm
        except Exception as exc:
            REPORT['errors'].append('%s rename %s -> %s: %r' % (w['id'], cur, target, exc))
    if mic:
        try:
            slots = sm.get_editor_property('static_materials')
            for si in range(len(slots)):
                sm.set_material(si, mic)
        except Exception as exc:
            REPORT['errors'].append('%s set_material: %r' % (w['id'], exc))
    try:
        bb = sm.get_bounds()
        rec['bounds'] = {'origin': [round(bb.origin.x, 2), round(bb.origin.y, 2), round(bb.origin.z, 2)],
                         'extent': [round(bb.box_extent.x, 2), round(bb.box_extent.y, 2), round(bb.box_extent.z, 2)]}
    except Exception:
        pass
    save(sm)
    rec['mesh'] = sm.get_path_name()
    rec['material'] = mic.get_path_name() if mic else ''
    rec['assets'].append(sm.get_path_name())
    rec['ok'] = True
    return rec


def main():
    master = build_master()
    for w in WEAPONS:
        try:
            REPORT['weapons'][w['id']] = import_weapon(w, master)
        except Exception:
            REPORT['errors'].append('%s: %s' % (w['id'], traceback.format_exc()))
        log('%s ok=%s bounds=%s' % (w['id'], REPORT['weapons'].get(w['id'], {}).get('ok'), REPORT['weapons'].get(w['id'], {}).get('bounds')))
    REPORT['ok'] = not REPORT['errors'] and all(v.get('ok') for v in REPORT['weapons'].values())


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(os.path.join(EVID, 'import_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
