# -*- coding: utf-8 -*-
"""Summarize CBJQ_SKILL_ANIM / CBJQ_SKILL_VFX / CBJQ_SKILL_ANIM_SKELETON logs + auto run reports.

Usage: python Pipeline/skill_anim_log_stats.py <glob-or-files...>
Example: python Pipeline/skill_anim_log_stats.py "Evidence/m6/area01_skills_auto10/*"
Env: CBJQ_SKILL_STATS_OUT overrides the output json path (default Evidence/m6/skill_anim/auto10_stats.json).
Prints JSON: skill_anim count, missing, skeleton mismatch/same, vfx count/by mode, per unit x role hits,
interrupts, runs cleared/kills/skillCasts.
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
PAT_VFX = re.compile(r'CBJQ_SKILL_VFX slot=(\d+) unit=(\S+) role=(\S+) id=(\d+) mode=(\S+) t=([\d.]+) len=([\d.]+)')
PAT_SKEL_OK = re.compile(r'CBJQ_SKILL_ANIM_SKELETON slot=(\d+) unit=(\S+) variant=(\S+) role=(\S+) same=(\d) order=(\d) matched=(\d+)/(\d+)')
PAT_SKEL_MM = re.compile(r'CBJQ_SKILL_ANIM_SKELETON_MISMATCH slot=(\d+) unit=(\S+) variant=(\S+) role=(\S+) same=(\d) order=(\d) matched=(\d+)/(\d+)')


def main():
    files = []
    for a in sys.argv[1:]:
        p = a if os.path.isabs(a) else os.path.join(ROOT, a)
        files.extend(glob.glob(p))
    files = sorted(set(f for f in files if os.path.isfile(f)))
    anim = missing = interrupts = mismatch = skel_ok = vfx = 0
    per = {}
    vfx_per = {}
    vfx_modes = {}
    runs = []
    for f in files:
        if f.endswith('.log'):
            txt = open(f, encoding='utf-8', errors='ignore').read()
            anims = PAT_ANIM.findall(txt)
            anim += len(anims)
            for m in anims:
                k = '%s|%s' % (m[1], m[2])
                per[k] = per.get(k, 0) + 1
            for m in PAT_VFX.findall(txt):
                vfx += 1
                vfx_modes[m[4]] = vfx_modes.get(m[4], 0) + 1
                k = '%s|%s' % (m[1], m[2])
                vfx_per[k] = vfx_per.get(k, 0) + 1
            missing += len(PAT_MISS.findall(txt))
            interrupts += len(PAT_INT.findall(txt))
            mismatch += len(PAT_SKEL_MM.findall(txt))
            skel_ok += len(PAT_SKEL_OK.findall(txt))
        if f.endswith('.report.json'):
            try:
                r = json.load(open(f, encoding='utf-8-sig'))
            except Exception:
                continue
            runs.append({'file': os.path.basename(f), 'cleared': bool(r.get('cleared')), 'kills': int(r.get('kills', 0)),
                         'logicalSeconds': r.get('logicalSeconds'), 'waves': r.get('waves'), 'bossSpawned': r.get('bossSpawned'),
                         'bossDead': r.get('bossDead'), 'skillCasts': r.get('skillCasts'),
                         'materialFallbackCount': r.get('materialFallbackCount')})
    casts = sum(int(r.get('skillCasts') or 0) for r in runs) if runs else None
    summary = {
        'files': len(files), 'skill_anim': anim, 'missing': missing, 'interrupts': interrupts,
        'skeletonSame': skel_ok, 'skeletonMismatch': mismatch,
        'skill_vfx': vfx, 'skill_vfx_modes': vfx_modes, 'skillCasts': casts,
        'vfxEqualsCasts': (casts == vfx) if casts is not None else None,
        'perUnitRole': dict(sorted(per.items())), 'vfxPerUnitRole': dict(sorted(vfx_per.items())),
        'runs': runs, 'allCleared': bool(runs) and all(r['cleared'] for r in runs),
        'kills': [r['kills'] for r in runs],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    out = os.environ.get('CBJQ_SKILL_STATS_OUT') or os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim', 'auto10_stats.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(summary, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
