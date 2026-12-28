# -*- coding: utf-8 -*-
"""Rollback import_house_girl001.py: delete /Game/CBJQ/House/Girl001, L_House_Girl001, and house anims.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/rollback_house_girl001.py -TimeoutSec 600
Report: Evidence/m6/character_house/house_rollback_report.json
"""
import io
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_house')
eal = unreal.EditorAssetLibrary

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'deleted_assets': 0, 'errors': [], 'warnings': []}


def log(msg):
    unreal.log('CBJQ_HOUSE_ROLLBACK ' + str(msg))


def main():
    paths = []
    if eal.does_directory_exist('/Game/CBJQ/House/Girl001'):
        for a in eal.list_assets('/Game/CBJQ/House/Girl001', recursive=True, include_folder=False):
            paths.append(str(a).split('.')[0])
    if eal.does_asset_exist('/Game/Maps/L_House_Girl001'):
        paths.append('/Game/Maps/L_House_Girl001')
    anim_dirs = [
        '/Game/CBJQ/Characters/girl001/Anims/Face', '/Game/CBJQ/Characters/girl001/Anims/Body',
        '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Anims/Face', '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Anims/Body',
    ]
    for d in anim_dirs:
        if eal.does_directory_exist(d):
            for a in eal.list_assets(d, recursive=False, include_folder=False):
                nm = str(a).split('.')[0]
                if '_house_' in nm.split('/')[-1]:
                    paths.append(nm)
    for p in sorted(set(paths)):
        try:
            if eal.delete_asset(p):
                REPORT['deleted_assets'] += 1
            else:
                REPORT['warnings'].append('delete failed ' + p)
        except Exception as exc:
            REPORT['errors'].append('%s: %r' % (p, exc))
    try:
        if eal.does_directory_exist('/Game/CBJQ/House/Girl001'):
            eal.delete_directory('/Game/CBJQ/House/Girl001')
    except Exception as exc:
        REPORT['warnings'].append('delete_directory: %r' % exc)
    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s deleted=%d' % (REPORT['ok'], REPORT['deleted_assets']))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(os.path.join(EVID, 'house_rollback_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
