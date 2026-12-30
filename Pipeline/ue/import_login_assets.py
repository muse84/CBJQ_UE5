# -*- coding: utf-8 -*-
"""Import original login art (exported read-only via umodel from APP_Game_Startup_0 / Plot paks) into UE:
  /Game/CBJQ/Login/T_Login_Logo        <- Startup/UI/Localization/gui_login_icon01_00_Mul (resource id 1008000 = Login.nLogoImage)
  /Game/CBJQ/Login/T_Login_LogoWide    <- Startup/UI/Picture/gui_login_icon01_02_Mul (wide wordmark)
  /Game/CBJQ/Login/BG/T_BG_<key>       <- one key art per login_bg version id + DLC picture variants
Also writes Evidence/m6/login/login_assets_import.json (keys per version). Repeatable; local uassets only."""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EXP = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'orig', 'exported', 'Game')
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'logo': {}, 'versions': {}, 'imported': 0, 'finished': ''}
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
DST = '/Game/CBJQ/Login'


def find_png(rel):
    p = os.path.join(EXP, rel.replace('/', os.sep))
    return p if os.path.exists(p) else None


def import_tex(src, dest_dir, dest_name):
    if not src:
        return {'ok': False, 'error': 'missing'}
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
    return {'ok': True, 'asset': dest_dir + '/' + dest_name, 'src': os.path.relpath(src, ROOT)}


# version key -> exported png relative path under orig/exported/Game
VERSIONS = [
    ('video_login', 'Startup/UI/Picture/pic_login_bg001.png'),
    ('001', 'Startup/UI/Picture/pic_login_bg001.png'),
    ('002', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg002_01.png'),
    ('004', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg004_01.png'),
    ('005', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg005_01.png'),
    ('006', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg006_01.png'),
    ('007', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg007_01.png'),
    ('008', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg008_01.png'),
    ('009', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg009_01.png'),
    ('010', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg010_01.png'),
    ('011', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg011_01.png'),
    ('012', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg012_01.png'),
    ('013', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg013_01.png'),
    ('014', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg014_01.png'),
    ('015', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_Login_bg015_01.png'),
    ('016', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg016.png'),
    ('017', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg017.png'),
    ('018', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg018.png'),
    ('019', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_login_bg019.png'),
    ('020', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/pic_login_bg020.png'),
    ('021', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/pic_login_bg021.png'),
    ('022', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/pic_login_bg022.png'),
    ('023', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/pic_login_bg023.png'),
    ('024', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/pic_login_bg024_01.png'),
    ('025', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/pic_login_bg025_01.png'),
    ('dlc01', 'Startup/UI/Picture/pic_login_dlc01_01.png'),
    ('dlc02', 'Startup/UI/Picture/pic_login_dlc02_01.png'),
    ('dlc03', 'Startup/UI/Picture/pic_login_dlc03_01.png'),
    ('dlc04', 'Startup/UI/Picture/pic_login_dlc04_01.png'),
    ('dlc05', 'Startup/UI/Picture/pic_login_dlc05_01.png'),
    ('dlc06', 'Startup/UI/Picture/pic_login_dlc06_01.png'),
    ('dlc07', 'Startup/UI/Picture/pic_login_dlc07_01.png'),
    ('dlc08', 'Startup/UI/Picture/pic_login_dlc08_01.png'),
    ('dlc09', 'Startup/UI/Picture/pic_login_dlc09_01.png'),
    ('dlc10', 'Startup/UI/Picture/pic_login_dlc10_01.png'),
    ('dlc11', 'Startup/UI/Picture/pic_login_dlc11_01.png'),
    ('dlc13', 'Startup/UI/Picture/pic_login_dlc13_01.png'),
    ('dlc15', 'Startup/UI/Picture/pic_login_dlc15_01.png'),
    ('dlc21', 'Startup/UI/Picture/pic_login_dlc21_01.png'),
    ('dlc22', 'Startup/UI/Picture/pic_login_dlc22_01.png'),
    ('dlc23', 'Startup/UI/Picture/pic_login_dlc23_01.png'),
    ('dlc24', 'Startup/UI/Picture/pic_login_dlc24_01.png'),
    ('plotlogin_1', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_PlotLogin_001.png'),
    ('plotlogin_2', 'Plot/CgPlot/Login_Plots/PoltAsset/Bg/bg_PlotLogin_002.png'),
]


def main():
    REPORT['logo']['main'] = import_tex(find_png('Startup/UI/Picture/gui_login_icon01_00_Mul.png'), DST, 'T_Login_Logo')
    REPORT['logo']['wide'] = import_tex(find_png('Startup/UI/Picture/gui_login_icon01_02_Mul.png'), DST, 'T_Login_LogoWide')
    for key, rel in VERSIONS:
        if key == 'video_login':
            continue  # 001 already covers the same picture; video_login is the mp4 (no extra texture)
        r = import_tex(find_png(rel), DST + '/BG', 'T_BG_' + key)
        REPORT['versions'][key] = r
        if r.get('ok'):
            REPORT['imported'] += 1
        else:
            REPORT['errors'].append('%s: %s' % (key, r))
    # keep the legacy single background asset too
    REPORT['legacy_bg'] = import_tex(find_png('Startup/UI/Picture/pic_login_bg001.png'), DST, 'T_Login_BG')
    REPORT['ok'] = bool(REPORT['logo']['main'].get('ok') and not REPORT['errors'])
    REPORT['order'] = [k for k, _ in VERSIONS if k != 'video_login']


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    p = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'login_assets_import.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
