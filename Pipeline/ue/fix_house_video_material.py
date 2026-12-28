# -*- coding: utf-8 -*-
"""Replace the 2 WorldOpaque fallback materials in /Game/Maps/L_House_Girl001:
  * house_girl001_wj002_video_inst (missing video texture) -> MIC with substitute texture house_girl001_wj002_t01_d
  * BasicShapeMaterial (Cube/Plane helper shapes) -> MIC with the same neutral house texture
Substitute source is READ-ONLY G:/cbjq_recon/work/dorm_unpack/raw_textures/house_girl001_wj002_t01_d.png.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/fix_house_video_material.py -TimeoutSec 600
Report: Evidence/m6/character_house/video_material_fix_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
RICH = r'G:\cbjq_recon\work\dorm_unpack\geo\house_girl001_rich.json'
TEX_SRC = r'G:\cbjq_recon\work\dorm_unpack\raw_textures\house_girl001_wj002_t01_d.png'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_house', 'video_material_fix_report.json')
MAP = '/Game/Maps/L_House_Girl001'
BASE = '/Game/CBJQ/House/Girl001'
FALLBACK = '/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque'
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
REPORT = {'ok': False, 'errors': [], 'replaced': []}


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        return False


try:
    rich = json.load(io.open(RICH, encoding='utf-8'))
    video_meshes = set()
    for i, m in enumerate(rich['meshes']):
        keys = list(m.get('slotKeys') or []) + list(m.get('mats') or [])
        if any('house_girl001_wj002_video_inst' in str(k) for k in keys):
            video_meshes.add('SM_House_%02d' % i)
    REPORT['videoMeshes'] = sorted(video_meshes)
    master = unreal.load_asset(BASE + '/Materials/M_House_Surface')
    # texture import
    task = unreal.AssetImportTask()
    task.filename = TEX_SRC
    task.destination_path = BASE + '/Textures'
    task.destination_name = 'T_house_girl001_wj002_video_d'
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    at.import_asset_tasks([task])
    tex = unreal.load_asset(BASE + '/Textures/T_house_girl001_wj002_video_d')
    if tex is None:
        raise RuntimeError('substitute texture import failed')
    try:
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['errors'].append('tex settings %r' % exc)
    # MICs
    def make_mic(name):
        path = BASE + '/Materials/' + name
        if eal.does_asset_exist(path):
            eal.delete_asset(path)
        mic = at.create_asset(name, BASE + '/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mic, master)
        mel.set_material_instance_texture_parameter_value(mic, 'BaseColor', tex)
        try:
            mel.update_material_instance(mic)
        except Exception:
            pass
        save(mic)
        return mic
    mic_video = make_mic('MI_House_house_girl001_wj002_video_inst')
    mic_basic = make_mic('MI_House_BasicShapeMaterial')
    ok = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    if not ok:
        raise RuntimeError('load_map failed')
    world = unreal.EditorLevelLibrary.get_editor_world()
    changed = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        if not comp or not comp.static_mesh:
            continue
        mesh_name = comp.static_mesh.get_name()
        n = comp.get_num_materials()
        for si in range(n):
            mat = comp.get_material(si)
            if mat and mat.get_path_name().split('.')[0] == FALLBACK:
                target = mic_video if mesh_name in video_meshes else mic_basic
                comp.set_material(si, target)
                REPORT['replaced'].append({'actor': a.get_actor_label(), 'mesh': mesh_name, 'slot': si, 'to': target.get_name()})
                changed += 1
        if changed:
            try:
                comp.save_loaded_asset() if hasattr(comp, 'save_loaded_asset') else None
            except Exception:
                pass
    saved = unreal.EditorLoadingAndSavingUtils.save_map(world, MAP)
    # verify residual fallback
    residual = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor):
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            if comp:
                for si in range(comp.get_num_materials()):
                    mat = comp.get_material(si)
                    if mat and mat.get_path_name().split('.')[0] == FALLBACK:
                        residual += 1
    REPORT['changedSlots'] = changed
    REPORT['residualFallbackSlots'] = residual
    REPORT['mapSaved'] = bool(saved)
    REPORT['substituteTexture'] = TEX_SRC
    REPORT['ok'] = residual == 0 and bool(saved) and not REPORT['errors']
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
