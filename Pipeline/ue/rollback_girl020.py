# -*- coding: utf-8 -*-
"""Roll back everything imported for girl020 (卜卜): meshes/textures/anims under
/Game/CBJQ/Operators/girl020 and /Game/CBJQ/Characters/girl020, the MI_girl020_* material
instances in /Game/CBJQ/Operators/Materials, and the generated UI portrait/icons
(T_Portrait_Girl020, T_Skill_girl020_E/Q). Run inside UnrealEditor-Cmd:
  Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/rollback_girl020.py
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_girl020')
MI_DIR = '/Game/CBJQ/Operators/Materials'
UI_DIR = '/Game/CBJQ/UI'
MIS = ['MI_girl020_body00_inst', 'MI_girl020_body01_inst', 'MI_girl020_body02_inst', 'MI_girl020_body03_inst',
       'MI_girl020_body04_inst', 'MI_girl020_hair01_inst', 'MI_girl020_hair01_inst_2', 'MI_girl020_hair01_shadow_inst',
       'MI_girl020_face01_inst', 'MI_girl020_face01_inst_2', 'MI_girl020_eye01_inst', 'MI_girl020_eye01_shadow_inst']
UI_ASSETS = ['T_Portrait_Girl020', 'T_Skill_girl020_E', 'T_Skill_girl020_Q']
eal = unreal.EditorAssetLibrary
REPORT = {'ok': False, 'deleted': [], 'errors': [], 'warnings': []}


def main():
    for d in ('/Game/CBJQ/Operators/girl020', '/Game/CBJQ/Characters/girl020'):
        try:
            if eal.does_directory_exist(d):
                eal.delete_directory(d)
                REPORT['deleted'].append(d)
        except Exception as exc:
            REPORT['errors'].append('%s: %r' % (d, exc))
    for name in MIS:
        p = MI_DIR + '/' + name
        try:
            if eal.does_asset_exist(p):
                eal.delete_asset(p)
                REPORT['deleted'].append(p)
        except Exception as exc:
            REPORT['errors'].append('%s: %r' % (p, exc))
    for name in UI_ASSETS:
        p = UI_DIR + '/' + name
        try:
            if eal.does_asset_exist(p):
                eal.delete_asset(p)
                REPORT['deleted'].append(p)
        except Exception as exc:
            REPORT['errors'].append('%s: %r' % (p, exc))
    REPORT['ok'] = not REPORT['errors']


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    if not os.path.isdir(EVID):
        os.makedirs(EVID)
    with open(os.path.join(EVID, 'rollback_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
