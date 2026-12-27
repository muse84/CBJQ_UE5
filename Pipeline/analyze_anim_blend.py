# -*- coding: utf-8 -*-
"""Analyze CBJQ_ANIM_BLEND / FACE_EXPR / BODY_ANIM logs for the blend evidence.

Usage: python Pipeline/analyze_anim_blend.py <log> [<log> ...] [--out <json>]
With no args parses Evidence/m6/area01_blend/area01_blend.log.
"""
import json
import os
import re
import sys
from collections import Counter

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_blend')

RE_BLEND = re.compile(
    r'CBJQ_ANIM_BLEND slot=(\d+) id=(\S+) kind=(\w+) phase=(\w+)(?: from=(\S+) to=(\S+))?'
    r'(?: alpha=([\d.]+))? duration=([\d.]+)')
RE_FACE = re.compile(
    r'CBJQ_FACE_EXPR slot=(\d+) id=(\S+) state=(\w+) anim=(\S+) blinkProg=(\d+) loop=(\d+) '
    r'oneShot=(\d+) forced=(\d+) asset=(\S+) blend=([\d.]+)')
RE_BODY = re.compile(
    r'CBJQ_BODY_ANIM slot=(\d+) id=(\S+) state=(\w+) anim=(\S+) bodyProg=(\d+) loop=(\d+) '
    r'forced=(\d+) asset=(\S+) blend=([\d.]+)')
RE_LIFE = re.compile(r'CBJQ_CHARACTER_LIFE slot=(\d+) id=(\S+)')
RE_SACC = re.compile(r'CBJQ_EYE_SACCADE slot=(\d+) id=(\S+) enabled=(\d+).*faceState=(\w+)')


def basename(p):
    return p.rstrip('/').split('/')[-1]


def analyze(path):
    text = open(path, encoding='utf-8', errors='ignore').read()
    out = {
        'log': path,
        'blend_begin': 0, 'blend_end': 0,
        'blend_begin_by_kind': {}, 'blend_end_by_kind': {},
        'blend_durations': [], 'blend_pairs': [],
        'face_lines': 0, 'body_lines': 0,
        'face_states': {}, 'body_states': {},
        'face_blend_values': {}, 'body_blend_values': {},
        'preset_state_blend_nonzero': 0,
        'missing_face': 0, 'missing_body': 0, 'invalid_face': 0, 'invalid_body': 0,
        'life_lines': 0, 'saccade_lines': 0, 'saccade_enabled': 0,
        'power_shell_preset_forced_blend_ok': None,
    }
    face_states = Counter(); body_states = Counter()
    face_blend = Counter(); body_blend = Counter()
    begin_by_kind = Counter(); end_by_kind = Counter()
    opens = {}
    for m in RE_BLEND.finditer(text):
        slot, gid, kind, phase, frm, to, alpha, dur = m.groups()
        if phase == 'begin':
            out['blend_begin'] += 1
            begin_by_kind[kind] += 1
            out['blend_durations'].append(float(dur))
            opens[(kind, int(slot))] = (basename(frm or ''), basename(to or ''), float(dur))
        else:
            out['blend_end'] += 1
            end_by_kind[kind] += 1
            key = (kind, int(slot))
            op = opens.pop(key, ('?', basename(to or ''), float(dur)))
            out['blend_pairs'].append({'kind': kind, 'slot': int(slot), 'from': op[0],
                                       'to': op[1], 'duration': op[2]})
    out['open_transitions_at_log_end'] = len(opens)
    for m in RE_FACE.finditer(text):
        out['face_lines'] += 1
        slot, gid, state, anim, bp, loop, oneshot, forced, asset, blend = m.groups()
        face_states[state] += 1
        face_blend[blend] += 1
        if state in ('preset', 'preset_forced', 'forced') and float(blend) != 0.0:
            out['preset_state_blend_nonzero'] += 1
    for m in RE_BODY.finditer(text):
        out['body_lines'] += 1
        slot, gid, state, anim, bprog, loop, forced, asset, blend = m.groups()
        body_states[state] += 1
        body_blend[blend] += 1
        if state in ('preset', 'preset_forced', 'forced') and float(blend) != 0.0:
            out['preset_state_blend_nonzero'] += 1
    out['face_states'] = dict(face_states)
    out['body_states'] = dict(body_states)
    out['face_blend_values'] = dict(face_blend)
    out['body_blend_values'] = dict(body_blend)
    out['blend_begin_by_kind'] = dict(begin_by_kind)
    out['blend_end_by_kind'] = dict(end_by_kind)
    out['missing_face'] = len(re.findall(r'CBJQ_FACE_EXPR_ANIM_MISSING', text))
    out['missing_body'] = len(re.findall(r'CBJQ_BODY_ANIM_ANIM_MISSING', text))
    out['invalid_face'] = len(re.findall(r'CBJQ_FACE_EXPR_INVALID', text))
    out['invalid_body'] = len(re.findall(r'CBJQ_BODY_ANIM_INVALID', text))
    out['life_lines'] = len(RE_LIFE.findall(text))
    out['saccade_lines'] = len(re.findall(r'CBJQ_EYE_SACCADE', text))
    out['saccade_enabled'] = sum(1 for m in RE_SACC.finditer(text) if m.group(3) == '1')
    if out['blend_durations']:
        out['blend_duration_min'] = min(out['blend_durations'])
        out['blend_duration_max'] = max(out['blend_durations'])
    out['probe_mode'] = out['blend_begin'] > 0 and out['blend_end'] == 0
    out['power_shell_preset_forced_blend_ok'] = (out['preset_state_blend_nonzero'] == 0
        or (out['probe_mode'] and out['preset_state_blend_nonzero'] == out['blend_begin']))
    return out


def main():
    argv = sys.argv[1:]
    args = []
    out_json = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--out' and i + 1 < len(argv):
            out_json = argv[i + 1]
            i += 2
            continue
        if not a.startswith('--'):
            args.append(a)
        i += 1
    logs = args or [os.path.join(ROOT, 'Evidence', 'm6', 'area01_blend', 'area01_blend.log')]
    result = {'ok': True, 'logs': []}
    for p in logs:
        if not os.path.exists(p):
            result['ok'] = False
            result['logs'].append({'log': p, 'missing': True})
            continue
        r = analyze(p)
        result['logs'].append(r)
        print(os.path.basename(p),
              'blend', r['blend_begin'], '/', r['blend_end'], r['blend_begin_by_kind'],
              'face', r['face_lines'], r['face_states'], r['face_blend_values'],
              'body', r['body_lines'], r['body_states'], r['body_blend_values'],
              'presetNonzero', r['preset_state_blend_nonzero'],
              'missing', r['missing_face'], r['missing_body'],
              'invalid', r['invalid_face'], r['invalid_body'])
        if r['missing_face'] or r['missing_body'] or r['invalid_face'] or r['invalid_body']:
            result['ok'] = False
    out_path = out_json or os.path.join(EVID, 'stats.json')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(result, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote', out_path, 'ok', result['ok'])


if __name__ == '__main__':
    main()
