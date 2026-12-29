# -*- coding: utf-8 -*-
"""Build skill AnimMontages for the 10 character units from imported skill AnimSequences.

Run inside UnrealEditor-Cmd:
  Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/build_skill_montages.py -ReportName m6/skill_anim/run_ue_montages.json

Reads Evidence/m6/skill_anim/import_report.json; creates
/Game/CBJQ/Characters/<girl>/Montages/AM_<unit>_<role> referencing the main skill sequence
(first clip of each role; multi-segment handling: pick main, sub sequences remain imported for
future composite sections). Slot = DefaultGroup.DefaultSlot (factory default, verified in report).
Writes Evidence/m6/skill_anim/montage_report.json. Repeatable (existing montage is deleted first).
"""
import json
import os
import re
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim')
IMPORT_REPORT = os.path.join(EVID, 'import_report.json')
SKILLS_JSON = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json')
REPORT_PATH = os.path.join(EVID, 'montage_report.json')
ROLLBACK = os.environ.get('CBJQ_SKILL_ROLLBACK', '0') == '1'

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [],
          'units': {}, 'montages': 0, 'rollback': ROLLBACK}
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log('CBJQ_SKILL_MONTAGE ' + str(msg))


def girl_of(unit):
    return re.match(r'^(girl\d{3})', unit).group(1)


def main():
    us = json.load(open(SKILLS_JSON, encoding='utf-8'))
    skill_len = {}
    for s in us['skills']:
        skill_len[(s['unitId'], s['role'])] = float(s.get('montageLength') or 0.0)
    if ROLLBACK:
        removed = []
        for unit, g in [(u, girl_of(u)) for u in ['girl001', 'girl001a', 'girl001b', 'girl002', 'girl002a', 'girl002b', 'girl007', 'girl007a', 'girl020', 'girl020a']]:
            for role in ['Normal', 'Burst', 'Support']:
                p = '/Game/CBJQ/Characters/%s/Montages/AM_%s_%s' % (g, unit, role)
                if eal.does_asset_exist(p):
                    eal.delete_asset(p)
                    removed.append(p)
        REPORT['removed'] = removed
        REPORT['ok'] = True
        return
    imp = json.load(open(IMPORT_REPORT, encoding='utf-8'))
    for unit, urec in imp['units'].items():
        g = girl_of(unit)
        skel = None
        try:
            skel = unreal.load_asset(urec['skeleton'])
        except Exception:
            skel = None
        uout = {'skeleton': urec['skeleton'], 'skelLoaded': skel is not None, 'roles': {}}
        REPORT['units'][unit] = uout
        for role in ['Normal', 'Burst', 'Support']:
            rrec = {'unit': unit, 'role': role, 'ok': False}
            uout['roles'][role] = rrec
            clips = urec.get('roles', {}).get(role, {}).get('clips', [])
            okclips = [c for c in clips if c.get('ok')]
            rrec['segments'] = [{'src': c['src'], 'base': c['base'], 'assetPath': c['assetPath'], 'playLength': c.get('playLength')} for c in okclips]
            if not okclips:
                rrec['gap'] = 'no imported sequence'
                continue
            main_clip = okclips[0]
            seq_path = main_clip['assetPath']
            seq = unreal.load_asset(seq_path)
            if seq is None or not isinstance(seq, unreal.AnimSequence):
                REPORT['errors'].append('%s %s: main sequence load failed %s' % (unit, role, seq_path))
                continue
            asset_name = 'AM_%s_%s' % (unit, role)
            montage_dir = '/Game/CBJQ/Characters/%s/Montages' % g
            montage_path = '%s/%s' % (montage_dir, asset_name)
            rrec['montagePath'] = montage_path
            rrec['mainSequence'] = seq_path
            try:
                seq_len = round(float(seq.get_play_length()), 4)
                rrec['sequenceLength'] = seq_len
                real_len = skill_len.get((unit, role), 0.0)
                rrec['skillMontageLength'] = real_len
                rrec['targetLength'] = real_len if real_len > 0.0 else seq_len
                if eal.does_asset_exist(montage_path):
                    eal.delete_asset(montage_path)
                fac = unreal.AnimMontageFactory()
                fac.set_editor_property('target_skeleton', skel)
                fac.set_editor_property('source_animation', seq)
                mt = at.create_asset(asset_name, montage_dir, unreal.AnimMontage, fac)
                if mt is None:
                    raise RuntimeError('create_asset returned None')
                # If unit_skills has a verified real montageLength, scale rate so effective length matches.
                rate_scale = 1.0
                if real_len > 0.0 and seq_len > 0.0:
                    cand = seq_len / real_len
                    try:
                        mt.set_editor_property('rate_scale', cand)
                        rate_scale = cand
                    except Exception as exc:
                        REPORT['warnings'].append('%s %s: rate_scale not set: %r' % (unit, role, exc))
                rrec['rateScale'] = round(rate_scale, 5)
                try:
                    mt.set_preview_skeletal_mesh(unreal.load_asset(urec['mesh']))
                except Exception:
                    pass
                try:
                    unreal.EditorLoadingAndSavingUtils.save_packages([mt.get_outermost()], False)
                    saved = True
                except Exception:
                    saved = bool(eal.save_loaded_asset(mt, False))
                rrec['saved'] = saved
                reloaded = unreal.load_asset(montage_path)
                rrec['loads'] = reloaded is not None
                if reloaded is not None:
                    pl = round(float(reloaded.get_play_length()), 4)
                    rrec['playLength'] = pl
                    rrec['lengthError'] = round(pl - rrec['targetLength'], 4)
                    try:
                        ns = int(reloaded.get_num_sections())
                        rrec['numSections'] = ns
                        rrec['sectionNames'] = [str(reloaded.get_section_name(i)) for i in range(ns)]
                    except Exception as exc:
                        rrec['sectionError'] = repr(exc)
                    slot_names = []
                    try:
                        tracks = reloaded.get_editor_property('slot_anim_tracks')
                        for t in tracks:
                            try:
                                slot_names.append(str(t.get_editor_property('slot_name')))
                            except Exception:
                                slot_names.append('?')
                    except Exception as exc:
                        rrec['slotError'] = repr(exc)
                    rrec['slotNames'] = slot_names
                    rrec['ok'] = bool(saved and rrec['loads'] and pl > 0.0 and 'DefaultSlot' in ''.join(slot_names))
                    if not rrec['ok']:
                        REPORT['errors'].append('%s %s: montage incomplete saved=%s pl=%s slots=%s' % (unit, role, saved, pl, slot_names))
                    if rrec['ok']:
                        REPORT['montages'] += 1
            except Exception:
                rrec['error'] = traceback.format_exc()
                REPORT['errors'].append('%s %s: %s' % (unit, role, rrec['error'].splitlines()[-1]))
            log('%s %s ok=%s main=%s seqLen=%s target=%s rate=%s playLen=%s err=%s slots=%s sections=%s' % (
                unit, role, rrec['ok'], seq_path.rsplit('/', 1)[-1], rrec.get('sequenceLength'), rrec.get('targetLength'),
                rrec.get('rateScale'), rrec.get('playLength'), rrec.get('lengthError'), rrec.get('slotNames'), rrec.get('numSections')))
    expected = sum(1 for u in imp['units'].values() for r in u.get('roles', {}).values() if any(c.get('ok') for c in r.get('clips', [])))
    REPORT['expected'] = expected
    REPORT['ok'] = bool(not REPORT['errors'] and REPORT['montages'] == expected)
    log('DONE ok=%s montages=%d/%d errors=%d' % (REPORT['ok'], REPORT['montages'], expected, len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
