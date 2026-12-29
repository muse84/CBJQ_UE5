# -*- coding: utf-8 -*-
"""Summarize CBJQ_SKILL_ANIM logs + auto run reports.

Usage: python Pipeline/skill_anim_log_stats.py <glob-or-files...>
Example: python Pipeline/skill_anim_log_stats.py "Evidence/m6/area01_skills_auto10/*.log"
Prints JSON: skill_anim count, missing count, per unit x role hits, interrupts, runs cleared/kills.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT_ANIM = re.compile(r'CBJQ_SKILL_ANIM slot=(\d+) unit=(\S+) role=(\S+) id=(\d+) montage=(\S+) len=([\d.]+) actual=([\d.]+) src=(\S+)')
PAT_MISS = re.compile(r'CBJQ_SKILL_ANIM_MISSING slot=(\d+) unit=(\S+) role=(\S+) id=(\d+) montage=(\S+)')
PAT_INT = re.compile(r'CBJQ_SKILL_ANIM_INTERRUPT slot=(\d+) unit=(\S+) role=(\S+)')


def main():
    files = []
    for a in sys.argv[1:]:
        p = a if os.path.isabs(a) else os.path.join(ROOT, a)
        files.extend(glob.glob(p))
    files = sorted(set(f for f in files if os.path.isfile(f)))
    anim = 0
    missing = 0
    interrupts = 0
    per = {}
    runs = []
    for f in files:
        if f.endswith('.log'):
            txt = open(f, encoding='utf-8', errors='ignore').read()
            anims = PAT_ANIM.findall(txt)
            anim += len(anims)
            for m in anims:
                k = '%s|%s' % (m[1], m[2])
                per[k] = per.get(k, 0) + 1
            missing += len(PAT_MISS.findall(txt))
            interrupts += len(PAT_INT.findall(txt))
        if f.endswith('.report.json'):
            try:
                r = json.load(open(f, encoding='utf-8-sig'))
            except Exception:
                continue
            runs.append({'file': os.path.basename(f), 'cleared': bool(r.get('cleared')), 'kills': int(r.get('kills', 0)),
                         'logicalSeconds': r.get('logicalSeconds'), 'waves': r.get('waves'), 'bossSpawned': r.get('bossSpawned'),
                         'bossDead': r.get('bossDead')})
    summary = {
        'files': len(files), 'skill_anim': anim, 'missing': missing, 'interrupts': interrupts,
        'perUnitRole': dict(sorted(per.items())),
        'runs': runs, 'allCleared': bool(runs) and all(r['cleared'] for r in runs),
        'kills': [r['kills'] for r in runs],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    out = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim', 'auto10_stats.json')
    json.dump(summary, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
