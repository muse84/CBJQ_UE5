# -*- coding: utf-8 -*-
"""Import R1 skin img2img outputs and create pilot material instances (default OFF).
Inputs (gitignored): Evidence/m6/realism_pilot/tex_src/girl001_face01_d_dn0{30,45}.png,
                     girl007a_04_body00_d_dn0{30,45}.png
Creates: /Game/CBJQ/RealismPilot/Skin/MI_*_PilotSkin_dn0{30,45} (duplicated from default MI, DiffuseTex replaced).
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/apply_realism_skin_pilot.py -TimeoutSec 600
Report: Evidence/m6/realism_pilot/skin_pilot_apply_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
TEX_SRC = os.path.join(EV, 'tex_src')
OUT = os.path.join(EV, 'skin_pilot_apply_report.json')
DEST = '/Game/CBJQ/RealismPilot/Skin'
TEX_DEST = DEST + '/Textures'
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
TC = unreal.TextureCompressionSettings
REPORT = {'ok': False, 'errors': [], 'textures': [], 'mis': []}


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
        REPORT['errors'].append('missing output ' + src)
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
        REPORT['warnings'].append('%s settings %r' % (name, exc))
    REPORT['textures'].append(TEX_DEST + '/' + name)
    return tex


def main():
    jobs = [
        {'key': 'face', 'name': 'girl001_face01_d', 'tex_base': 'T_Char_girl001_FaceReal_d',
         'src_mi': '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_face01_inst',
         'mi_base': 'MI_UpgradeFace_girl001_face01_PilotSkin'},
        {'key': 'body', 'name': 'girl007a_04_body00_d', 'tex_base': 'T_Char_girl007a_04_BodyReal_d',
         'src_mi': '/Game/CBJQ/Characters/girl007/Skins/girl007a_04/Materials/girl007a_04_body00_inst',
         'mi_base': 'MI_girl007a_04_body00_PilotSkin'},
    ]
    for j in jobs:
        for tag in ('dn030', 'dn045'):
            src = os.path.join(TEX_SRC, '%s_%s.png' % (j['name'], tag))
            tex_name = '%s_%s' % (j['tex_base'], tag)
            tex = import_png(src, tex_name)
            if tex is None:
                continue
            mi_name = '%s_%s' % (j['mi_base'], tag)
            mi_path = DEST + '/' + mi_name
            src_mi = unreal.load_asset(j['src_mi'])
            if src_mi is None:
                REPORT['errors'].append('source MI missing ' + j['src_mi'])
                continue
            if eal.does_asset_exist(mi_path):
                eal.delete_asset(mi_path)
            ok = eal.duplicate_asset(j['src_mi'], mi_path)
            mic = unreal.load_asset(mi_path)
            if not ok or mic is None:
                REPORT['errors'].append('duplicate MI failed ' + mi_path)
                continue
            mel.set_material_instance_texture_parameter_value(mic, 'DiffuseTex', tex)
            try:
                mel.update_material_instance(mic)
            except Exception:
                pass
            save(mic)
            REPORT['mis'].append({'mi': mi_path, 'sourceMI': j['src_mi'], 'diffuseTex': TEX_DEST + '/' + tex_name, 'part': j['key'], 'tag': tag})
    REPORT['ok'] = not REPORT['errors'] and len(REPORT['mis']) > 0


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
