# -*- coding: utf-8 -*-
"""Import original main-lobby UI art (exported read-only via umodel, cropped by cut_mainui_atlas.py) into UE:
  /Game/CBJQ/MainUI/T_Main_BG_001|002        <- UI/Picture/Main/icon_main_bg001|002_1080 (original lobby backgrounds, 2400x1080)
  /Game/CBJQ/MainUI/T_Main_BG_G001..G014     <- UI/Picture/MainGirl/icon_maingirl_bg001..014_1080 (original 2D main-girl CGs)
  /Game/CBJQ/MainUI/Icons/T_Main_*           <- Mainnew2 atlas sprites (buttons / banners / icons / frames)
  /Game/CBJQ/MainUI/M_MainBG                 <- unlit material (TextureSampleParameter2D 'BG' -> Emissive) for the 3D background plane
Also writes Evidence/m6/mainmenu/mainui_assets_import.json. Repeatable; local uassets only."""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EXP = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'orig', 'exported', 'Game')
FINAL = os.path.join(EXP, 'UI', 'UI', 'Mainnew2', 'Sprites', 'final')
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'backgrounds': {}, 'icons': {}, 'material': None, 'imported': 0}
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
DST = '/Game/CBJQ/MainUI'
FONT_SRC = r'G:\cbjq_recon\export\fonts\UI\Font'
# Original UI fonts (read-only recon export) -> /Game/CBJQ/MainUI/Fonts/F_Main* (UFontFace assets used by Slate)
FONTS = [('HarmonyOS_Sans_SC_Medium.ttf', 'F_MainBody'), ('HYZHENGYUAN-55W.ttf', 'F_MainTitle')]


def import_tex(src, dest_dir, dest_name):
    if not src or not os.path.exists(src):
        return {'ok': False, 'error': 'missing', 'src': src}
    if eal.does_asset_exist(dest_dir + '/' + dest_name):
        eal.delete_asset(dest_dir + '/' + dest_name)
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_path = dest_dir
    task.destination_name = dest_name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    at.import_asset_tasks([task])
    tex = unreal.load_asset(dest_dir + '/' + dest_name)
    if tex is None:
        return {'ok': False, 'error': 'import_failed'}
    try:
        tex.set_editor_property('srgb', True)
    except Exception:
        pass
    return {'ok': True, 'asset': dest_dir + '/' + dest_name, 'src': os.path.relpath(src, ROOT).replace('\\', '/')}


def make_bg_material(default_tex):
    path = DST + '/M_MainBG'
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = at.create_asset('M_MainBG', DST, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('M_MainBG create failed')
    mel = unreal.MaterialEditingLibrary
    ts = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
    ts.set_editor_property('parameter_name', 'BG')
    if default_tex is not None:
        ts.set_editor_property('texture', default_tex)
    mel.connect_material_property(ts, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    try:
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        try:
            mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT if hasattr(unreal.MaterialShadingModel, 'MSM_UNLIT') else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        except Exception as e:
            REPORT['warnings'].append('shading_model: %r' % e)
    try:
        mat.set_editor_property('two_sided', True)
    except Exception as e:
        REPORT['warnings'].append('two_sided: %r' % e)
    mel.recompile_material(mat)
    eal.save_asset(path)
    return path


def main():
    # 1) original backgrounds
    for key in ('001', '002'):
        rel = 'UI/Picture/Main/icon_main_bg%s_1080.png' % key
        r = import_tex(os.path.join(EXP, rel.replace('/', os.sep)), DST, 'T_Main_BG_' + key)
        REPORT['backgrounds'][key] = r
        if r.get('ok'):
            REPORT['imported'] += 1
        else:
            REPORT['errors'].append('bg %s: %s' % (key, r))
    for i in range(1, 15):
        rel = 'UI/Picture/MainGirl/icon_maingirl_bg%03d_1080.png' % i
        r = import_tex(os.path.join(EXP, rel.replace('/', os.sep)), DST, 'T_Main_BG_G%03d' % i)
        REPORT['backgrounds']['G%03d' % i] = r
        if r.get('ok'):
            REPORT['imported'] += 1
    # 2) named atlas sprites
    if os.path.isdir(FINAL):
        for f in sorted(os.listdir(FINAL)):
            if not f.lower().endswith('.png'):
                continue
            name = os.path.splitext(f)[0]
            r = import_tex(os.path.join(FINAL, f), DST + '/Icons', name)
            REPORT['icons'][name] = r
            if r.get('ok'):
                REPORT['imported'] += 1
            else:
                REPORT['errors'].append('icon %s: %s' % (name, r))
    else:
        REPORT['errors'].append('sprites final dir missing: ' + FINAL)
    # 2a) v5: original Frames/gui_* PaperSprite crops (uv/dim from CUE4Parse dump -> v5/frames/*.png),
    # imported under their original gui_* names so UMG dumps map 1:1 to /Game/CBJQ/MainUI/Icons/<gui_name>.
    REPORT['v5Frames'] = {}
    for fdir in ('v5', 'v6', 'v7'):
        V5_FRAMES = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', fdir, 'frames')
        if not os.path.isdir(V5_FRAMES):
            continue
        for f in sorted(os.listdir(V5_FRAMES)):
            if not f.lower().endswith('.png'):
                continue
            name = os.path.splitext(f)[0]
            if name in REPORT['v5Frames']:
                continue
            r = import_tex(os.path.join(V5_FRAMES, f), DST + '/Icons', name)
            REPORT['v5Frames'][name] = r
            if r.get('ok'):
                REPORT['imported'] += 1
            else:
                REPORT['errors'].append('v5frame %s: %s' % (name, r))
    # 2b) original UI fonts
    REPORT['fonts'] = {}
    for fn, dest in FONTS:
        src = os.path.join(FONT_SRC, fn)
        if not os.path.exists(src):
            REPORT['warnings'].append('font missing: ' + src)
            continue
        if eal.does_asset_exist(DST + '/Fonts/' + dest):
            eal.delete_asset(DST + '/Fonts/' + dest)
        task = unreal.AssetImportTask()
        task.filename = src
        task.destination_path = DST + '/Fonts'
        task.destination_name = dest
        task.automated = True
        task.replace_existing = True
        task.replace_existing_settings = True
        task.save = True
        at.import_asset_tasks([task])
        obj = unreal.load_asset(DST + '/Fonts/' + dest)
        REPORT['fonts'][dest] = {'ok': obj is not None, 'class': obj.get_class().get_name() if obj else None, 'src': fn}
    # 3) background material
    default_tex = unreal.load_asset(DST + '/T_Main_BG_001')
    REPORT['material'] = {'ok': bool(make_bg_material(default_tex)), 'asset': DST + '/M_MainBG'}
    REPORT['ok'] = bool(REPORT['backgrounds'].get('001', {}).get('ok') and REPORT['icons'] and REPORT['material']['ok'] and not REPORT['errors'])


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    p = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'mainui_assets_import.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
