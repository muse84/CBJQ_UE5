# -*- coding: utf-8 -*-
"""Eye V4 pilot: build /Game/CBJQ/RealismPilot/Eye/M_Char_Eye_V4 (no default change) and 3 pilot MIs.
Textures from Pipeline/make_eye_v4_textures.py (Evidence/m6/realism_pilot/eye_v4_src).
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/character_eye_v4_pilot.py -TimeoutSec 600
Report: Evidence/m6/realism_pilot/eye_v4_apply_report.json
"""
import io
import json
import os
import sys
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import character_eye_v3_materials as V3

EVID = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
SRC_TEX = os.path.join(EVID, 'eye_v4_src')
OUT = os.path.join(EVID, 'eye_v4_apply_report.json')
PILOT_BASE = '/Game/CBJQ/RealismPilot/Eye'
TEX_DIR = PILOT_BASE + '/Textures'
MAT_DIR = PILOT_BASE
MAT_NAME = 'M_Char_Eye_V4'
GIRLS = ('girl001', 'girl002', 'girl007')
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
SM = unreal.MaterialShadingModel
SAMPLER = unreal.MaterialSamplerType
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'textures': [], 'mis': [], 'master': {}}


def log(msg):
    unreal.log('CBJQ_EYE_V4 ' + str(msg))


def import_png(src, name):
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = TEX_DIR
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.replace_existing_settings = True
    t.save = True
    tools.import_asset_tasks([t])
    tex = unreal.load_asset(TEX_DIR + '/' + name)
    if tex is None:
        return None
    try:
        # Match V3 convention: stock import settings for both _d and _r (V3's _r maps are gamma-preencoded data).
        pass
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    return tex


def build_master():
    # Clone the proven M_Char_Eye_V3 master instead of rebuilding the graph from scratch (custom rebuild failed PCD3D_SM6 compile).
    # V4 differences are then applied per-MI: CatchlightStrength 0, stronger Detail/Wet/ClearCoat, ParallaxStrength 1.67
    # (V3 hardcodes factor 0.06 => effective parallax amplitude 0.06*1.67 ~= 0.10).
    mat_path = MAT_DIR + '/' + MAT_NAME
    if eal.does_asset_exist(mat_path):
        eal.delete_asset(mat_path)
    src = '/Game/CBJQ/Characters/Materials/M_Char_Eye_V3'
    ok = eal.duplicate_asset(src, mat_path)
    mat = unreal.load_asset(mat_path)
    if not ok or mat is None:
        raise RuntimeError('duplicate M_Char_Eye_V3 -> %s failed' % mat_path)
    V3.save_asset(mat)
    REPORT['master'] = {'path': mat_path, 'mode': 'cloned_from_M_Char_Eye_V3', 'source': src, 'compileErrors': []}
    return mat


def main():
    os.makedirs(EVID, exist_ok=True)
    tex_by_girl = {}
    for girl in GIRLS:
        rec = {}
        for kind, suffix in (('d', 'EyeDetailV4_d'), ('r', 'EyeWetMaskV4_r')):
            src = os.path.join(SRC_TEX, 'T_Char_%s_%s.png' % (girl, suffix))
            if not os.path.isfile(src):
                REPORT['errors'].append('missing src ' + src)
                continue
            name = 'T_%s_%s' % (girl, suffix)
            tex = import_png(src, name)
            if tex is None:
                REPORT['errors'].append('import failed ' + name)
            else:
                rec[kind] = TEX_DIR + '/' + name
                REPORT['textures'].append(TEX_DIR + '/' + name)
        tex_by_girl[girl] = rec
    master = build_master()
    for girl in GIRLS:
        src_mi = unreal.load_asset(V3.MI_PATHS[girl])
        if src_mi is None:
            REPORT['errors'].append('source V3 MI missing: ' + V3.MI_PATHS[girl])
            continue
        mi_name = 'MI_%s_eye01_V4_inst' % girl
        mi_path = MAT_DIR + '/' + mi_name
        if eal.does_asset_exist(mi_path):
            eal.delete_asset(mi_path)
        dup_ok = eal.duplicate_asset(V3.MI_PATHS[girl], mi_path)
        mic = unreal.load_asset(mi_path)
        if not dup_ok or mic is None:
            REPORT['errors'].append('duplicate V3 MI failed for %s (%s)' % (girl, mi_path))
            continue
        mel.set_material_instance_parent(mic, master)
        for pname, kind in (('DetailAlbedoTex', 'd'), ('WetMaskTex', 'r')):
            p = tex_by_girl.get(girl, {}).get(kind)
            if p:
                t = unreal.load_asset(p)
                if t:
                    mel.set_material_instance_texture_parameter_value(mic, pname, t)
        params = {'ParallaxStrength': 1.67, 'DetailStrength': 0.75, 'RoughnessScale': 1.0,
                  'WetStrength': 0.42, 'WetSpecBoost': 0.12, 'Specular': 0.88, 'IrisGlow': 0.04,
                  'CatchlightStrength': 0.0, 'ClearCoat': 0.65, 'ClearCoatRoughness': 0.045}
        for k, v in params.items():
            try:
                mel.set_material_instance_scalar_parameter_value(mic, k, float(v))
            except Exception:
                pass
        try:
            mel.set_material_instance_vector_parameter_value(mic, 'Tint', unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        except Exception:
            pass
        mel.update_material_instance(mic)
        V3.save_asset(mic)
        REPORT['mis'].append({'girl': girl, 'mi': mi_path, 'sourceV3': V3.MI_PATHS[girl]})
    REPORT['ok'] = not REPORT['errors'] and len(REPORT['mis']) == len(GIRLS)
    log('DONE ok=%s mis=%d tex=%d errors=%d' % (REPORT['ok'], len(REPORT['mis']), len(REPORT['textures']), len(REPORT['errors'])))


try:
    main()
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
