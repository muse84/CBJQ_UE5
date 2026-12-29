# -*- coding: utf-8 -*-
"""Build skill AnimMontages for the 10 character units from imported skill AnimSequences.

Run inside UnrealEditor-Cmd:
  Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/build_skill_montages.py -ReportName m6/skill_anim/run_ue_montages.json

B (multi-segment): every role's imported clips are placed back-to-back on ONE track (DefaultSlot) as
FAnimSegments (segment start = cumulative sum of previous segment lengths; total = sum of lengths).
The Default section covers the whole track (single-node playback walks the whole track).
Length rule: with a verified real montageLength (unit_skills.json, currently girl001 base 3 skills)
montage RateScale = total / realLength so effective length == real length; otherwise RateScale = 1.
Reads Evidence/m6/<EVID_SUBDIR>/import_report.json; writes EVID/montage_report.json.
Env: CBJQ_SKILL_EVID_SUBDIR (default skill_anim), CBJQ_SKILL_IMPORT_REPORT, CBJQ_SKILL_MONTAGE_REPORT.
Repeatable (existing montage is deleted first); CBJQ_SKILL_ROLLBACK=1 removes generated montages.
"""
import json
import os
import re
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', os.environ.get('CBJQ_SKILL_EVID_SUBDIR', 'skill_anim'))
IMPORT_REPORT = os.environ.get('CBJQ_SKILL_IMPORT_REPORT') or os.path.join(EVID, 'import_report.json')
SKILLS_JSON = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json')
REPORT_PATH = os.environ.get('CBJQ_SKILL_MONTAGE_REPORT') or os.path.join(EVID, 'montage_report.json')
ROLLBACK = os.environ.get('CBJQ_SKILL_ROLLBACK', '0') == '1'

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [],
          'units': {}, 'montages': 0, 'multiSegment': 0, 'rollback': ROLLBACK, 'version': 'multi-segment'}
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
            seq_paths = [c['assetPath'] for c in okclips]
            seqs = []
            for sp in seq_paths:
                s = unreal.load_asset(sp)
                if s is None or not isinstance(s, unreal.AnimSequence):
                    REPORT['errors'].append('%s %s: sequence load failed %s' % (unit, role, sp))
                    s = None
                seqs.append(s)
            if any(s is None for s in seqs):
                continue
            asset_name = 'AM_%s_%s' % (unit, role)
            montage_dir = '/Game/CBJQ/Characters/%s/Montages' % g
            montage_path = '%s/%s' % (montage_dir, asset_name)
            rrec['montagePath'] = montage_path
            rrec['mainSequence'] = seq_paths[0]
            rrec['numSegments'] = len(seqs)
            try:
                seg_lens = [round(float(s.get_play_length()), 4) for s in seqs]
                total = round(sum(seg_lens), 4)
                rrec['sequenceLengths'] = seg_lens
                rrec['sumSegmentLength'] = total
                real_len = skill_len.get((unit, role), 0.0)
                rrec['skillMontageLength'] = real_len
                target_len = real_len if real_len > 0.0 else total
                rrec['targetLength'] = target_len
                # Reuse an existing montage in place when present: delete + create in the same editor
                # session returns None (package pending deletion), so new assets are only created when absent.
                mt = unreal.load_asset(montage_path) if eal.does_asset_exist(montage_path) else None
                rrec['reusedExisting'] = mt is not None
                if mt is None:
                    fac = unreal.AnimMontageFactory()
                    fac.set_editor_property('target_skeleton', skel)
                    fac.set_editor_property('source_animation', seqs[0])
                    mt = at.create_asset(asset_name, montage_dir, unreal.AnimMontage, fac)
                if mt is None:
                    raise RuntimeError('create_asset returned None')
                rate_scale = 1.0
                if real_len > 0.0 and total > 0.0:
                    rate_scale = total / real_len
                linked = unreal.CBJQSkillAnimRepairLibrary.set_montage_segments(mt, seqs, rate_scale)
                rrec['segmentsLinked'] = bool(linked)
                if not linked:
                    raise RuntimeError('set_montage_segments returned False')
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
                    rrec['lengthError'] = round(pl - total, 4)
                    rrec['playLengthMatchesSum'] = abs(pl - total) <= 0.02
                    rate = float(reloaded.get_editor_property('rate_scale'))
                    rrec['rateScale'] = round(rate, 5)
                    eff = round(pl / rate, 4) if rate > 0 else 0.0
                    rrec['effectiveLength'] = eff
                    rrec['effectiveError'] = round(eff - target_len, 4)
                    try:
                        ns = int(reloaded.get_num_sections())
                        rrec['numSections'] = ns
                        rrec['sectionNames'] = [str(reloaded.get_section_name(i)) for i in range(ns)]
                    except Exception as exc:
                        rrec['sectionError'] = repr(exc)
                    slot_names = []
                    track_segs = []
                    try:
                        tracks = reloaded.get_editor_property('slot_anim_tracks')
                        for t in tracks:
                            try:
                                slot_names.append(str(t.get_editor_property('slot_name')))
                            except Exception:
                                slot_names.append('?')
                        at0 = tracks[0].get_editor_property('anim_track')
                        for sg in at0.get_editor_property('anim_segments'):
                            ref = sg.get_editor_property('anim_reference')
                            track_segs.append({
                                'ref': ref.get_name() if ref else None,
                                'startPos': round(float(sg.get_editor_property('start_pos')), 4),
                                'animStartTime': round(float(sg.get_editor_property('anim_start_time')), 4),
                                'animEndTime': round(float(sg.get_editor_property('anim_end_time')), 4),
                                'animPlayRate': round(float(sg.get_editor_property('anim_play_rate')), 4),
                                'loopingCount': int(sg.get_editor_property('looping_count')),
                            })
                    except Exception as exc:
                        rrec['slotError'] = repr(exc)
                    rrec['slotNames'] = slot_names
                    rrec['trackSegments'] = track_segs
                    contiguous = all(
                        abs(track_segs[i]['startPos'] - (track_segs[i - 1]['startPos'] + (track_segs[i - 1]['animEndTime'] - track_segs[i - 1]['animStartTime']))) <= 0.02
                        for i in range(1, len(track_segs))) if track_segs else False
                    rrec['segmentsContiguous'] = contiguous
                    rrec['ok'] = bool(saved and rrec['loads'] and pl > 0.0 and 'DefaultSlot' in ''.join(slot_names)
                                       and len(track_segs) == len(seqs) and (len(seqs) == 1 or contiguous)
                                       and rrec['playLengthMatchesSum'] and abs(rrec['effectiveError']) <= 0.05)
                    if not rrec['ok']:
                        REPORT['errors'].append('%s %s: montage incomplete saved=%s pl=%s sum=%s segs=%d%s slots=%s effErr=%s' % (
                            unit, role, saved, pl, total, len(track_segs), '/' + str(len(seqs)), slot_names, rrec['effectiveError']))
                    if rrec['ok']:
                        REPORT['montages'] += 1
                        if len(seqs) > 1:
                            REPORT['multiSegment'] += 1
            except Exception:
                rrec['error'] = traceback.format_exc()
                REPORT['errors'].append('%s %s: %s' % (unit, role, rrec['error'].splitlines()[-1]))
            log('%s %s ok=%s segs=%d sum=%s target=%s rate=%s playLen=%s eff=%s effErr=%s slots=%s sections=%s' % (
                unit, role, rrec['ok'], rrec.get('numSegments'), rrec.get('sumSegmentLength'), rrec.get('targetLength'),
                rrec.get('rateScale'), rrec.get('playLength'), rrec.get('effectiveLength'), rrec.get('effectiveError'),
                rrec.get('slotNames'), rrec.get('numSections')))
    expected = sum(1 for u in imp['units'].values() for r in u.get('roles', {}).values() if any(c.get('ok') for c in r.get('clips', [])))
    REPORT['expected'] = expected
    REPORT['ok'] = bool(not REPORT['errors'] and REPORT['montages'] == expected)
    log('DONE ok=%s montages=%d/%d multi=%d errors=%d' % (REPORT['ok'], REPORT['montages'], expected, REPORT['multiSegment'], len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
