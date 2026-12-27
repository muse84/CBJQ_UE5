# -*- coding: utf-8 -*-
"""Parse CBJQ_EYE_SACCADE lines from a standalone/gate log and summarize Eye V3 saccade behaviour."""
import json
import os
import re
import sys
from collections import Counter, OrderedDict

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_eye_v3')
PAT = re.compile(r'CBJQ_EYE_SACCADE slot=(\d+) id=(\S+) enabled=(\d) yaw=(-?[\d\.]+) pitch=(-?[\d\.]+) '
                 r'faceState=(\w+) suffix=(\S+) index=(\d+) interval=([\d\.]+)')


def main():
    log = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'Evidence', 'm6', 'area01_eye', 'area01_eye.log')
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(EVID, 'saccade_stats.json')
    text = open(log, encoding='utf-8', errors='ignore').read()
    rows = []
    for m in PAT.finditer(text):
        rows.append({'slot': int(m.group(1)), 'id': m.group(2), 'enabled': int(m.group(3)),
                     'yaw': float(m.group(4)), 'pitch': float(m.group(5)), 'faceState': m.group(6),
                     'suffix': m.group(7), 'index': int(m.group(8)), 'interval': float(m.group(9))})
    en = [r for r in rows if r['enabled'] == 1]
    dis = [r for r in rows if r['enabled'] == 0]
    by_slot = OrderedDict()
    for slot in sorted(set(r['slot'] for r in rows)):
        s_rows = [r for r in rows if r['slot'] == slot]
        s_en = [r for r in s_rows if r['enabled'] == 1]
        targets = sorted(set((round(r['yaw'], 3), round(r['pitch'], 3)) for r in s_en))
        by_slot[str(slot)] = {
            'id': s_rows[0]['id'], 'lines': len(s_rows), 'enabled1': len(s_en), 'enabled0': len(s_rows) - len(s_en),
            'enabled1States': dict(Counter(r['faceState'] for r in s_en)),
            'enabled1Suffixes': dict(Counter(r['suffix'] for r in s_en)),
            'enabled0States': dict(Counter(r['faceState'] for r in s_rows if r['enabled'] == 0)),
            'distinctTargets': len(targets), 'targets': [list(t) for t in targets[:40]],
            'nonzeroYaw': sum(abs(r['yaw']) > 1e-6 for r in s_en), 'nonzeroPitch': sum(abs(r['pitch']) > 1e-6 for r in s_en),
        }
    bad = [r for r in en if r['faceState'] not in ('idle', 'idle_light')]
    yaw_max = max((abs(r['yaw']) for r in en), default=0.0)
    pitch_max = max((abs(r['pitch']) for r in en), default=0.0)
    out = {
        'log': log, 'ok': not bad and not (en and (yaw_max > 1.6001 or pitch_max > 1.2001)),
        'lines': len(rows), 'enabled1': len(en), 'enabled0': len(dis),
        'enabled0States': dict(Counter(r['faceState'] for r in dis)),
        'enabled1States': dict(Counter(r['faceState'] for r in en)),
        'enabled1Suffixes': dict(Counter(r['suffix'] for r in en)),
        'yawAbsMax': yaw_max, 'pitchAbsMax': pitch_max,
        'enabled1NonzeroYaw': sum(abs(r['yaw']) > 1e-6 for r in en),
        'enabled1NonzeroPitch': sum(abs(r['pitch']) > 1e-6 for r in en),
        'distinctTargets': len(set((round(r['yaw'], 3), round(r['pitch'], 3)) for r in en)),
        'intervalMin': min((r['interval'] for r in en), default=None),
        'intervalMax': max((r['interval'] for r in en), default=None),
        'invalidEnabled1': bad[:5], 'by_slot': by_slot,
    }
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('ok', out['ok'], 'lines', out['lines'], 'enabled1', out['enabled1'], 'enabled0', out['enabled0'],
          'en1States', out['enabled1States'], 'en0States', out['enabled0States'])
    print('yawMax', yaw_max, 'pitchMax', pitch_max, 'nonzeroYaw', out['enabled1NonzeroYaw'],
          'nonzeroPitch', out['enabled1NonzeroPitch'], 'targets', out['distinctTargets'],
          'interval', out['intervalMin'], out['intervalMax'])
    for s, d in by_slot.items():
        print(' slot', s, d['id'], 'en1', d['enabled1'], 'en0', d['enabled0'], 'targets', d['distinctTargets'],
              'en1States', d['enabled1States'])


if __name__ == '__main__':
    main()
