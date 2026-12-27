# -*- coding: utf-8 -*-
"""Roll back imported skin variants: delete /Game/CBJQ/Characters/<girl>/Skins/<variant>
for every variant listed in Evidence/m6/character_skins/import_report.json (or all 21 known variants).
Run inside UnrealEditor-Cmd: Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/rollback_character_skins.py
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
GIRLS = {
    'girl001': ['girl001_02', 'girl001_03', 'girl001a', 'girl001a_02', 'girl001a_03', 'girl001b', 'girl001b_02'],
    'girl002': ['girl002_02', 'girl002_03', 'girl002_04', 'girl002a', 'girl002a_02', 'girl002a_03', 'girl002a_04', 'girl002b', 'girl002b_02', 'girl002b_03'],
    'girl007': ['girl007a', 'girl007a_02', 'girl007a_04', 'girl007a_05'],
}
eal = unreal.EditorAssetLibrary
REPORT = {'ok': False, 'deleted': [], 'errors': [], 'warnings': []}


def main():
    targets = []
    rep_path = os.path.join(EVID, 'import_report.json')
    if os.path.exists(rep_path):
        rep = json.load(open(rep_path, encoding='utf-8'))
        for variant, rec in rep.get('skins', {}).items():
            targets.append((rec.get('girl', ''), variant))
    if not targets:
        for g, vs in GIRLS.items():
            for v in vs:
                targets.append((g, v))
    for girl, variant in targets:
        dest = '/Game/CBJQ/Characters/%s/Skins/%s' % (girl, variant)
        if eal.does_directory_exist(dest):
            try:
                eal.delete_directory(dest)
                REPORT['deleted'].append(dest)
            except Exception as exc:
                REPORT['errors'].append('%s: %r' % (dest, exc))
        skroot = '/Game/CBJQ/Characters/%s/Skins' % girl
        if eal.does_directory_exist(skroot):
            try:
                eal.delete_directory(skroot)
            except Exception:
                pass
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
