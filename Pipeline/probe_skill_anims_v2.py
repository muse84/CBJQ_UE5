# -*- coding: utf-8 -*-
"""B.1 probe: candidate PSAs for the 2 previously missing Normal skills (girl002b 1202101, girl020a 1120101)
plus the existing inventory, written to Evidence/m6/skill_anim_b/probe_skill_anims_v2.json + gap_v2.md.
Reuses Pipeline/ue/probe_skill_anims.py helpers (parse_psa / probe_clip / find_file)."""
import importlib.util
import json
import os
import time

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('probe_v1', os.path.join(HERE, 'ue', 'probe_skill_anims.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

OUTDIR = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_b')
os.makedirs(OUTDIR, exist_ok=True)


def C(base):
    v = base.rsplit('_wp', 1)
    variant = v[0]
    wp = 'wp' + v[1].split('_', 1)[0]
    return {'variant': variant, 'dir': 'Anim/' + wp, 'base': base}


PLAN = json.loads(json.dumps(P.PLAN))
PLAN['girl002b']['Normal'] = {
    'clips': [C('girl002b_wp07a_skill01_f'), C('girl002b_wp07a_skill01_b'), C('girl002b_wp07a_skill01_l'),
              C('girl002b_wp07a_skill01_r'), C('girl002b_wp07a_skill01_r_all')],
    'note': 'B.1 gap closure: no skill01 main PSA; candidates skill01_{f,b,l,r,r_all}; chosen main = _f (forward) by task rule; _f_shadow* are shadow passes (not imported)',
}
PLAN['girl020a']['Normal'] = {
    'clips': [C('girl020a_wp07a_skill01a'), C('girl020a_wp07a_skill01b')],
    'note': 'B.1 gap closure: main = girl020a_wp07a_skill01a; skill01a_shoot_{B,F,L,R}(+pose/out/shadow) are directional/shadow sub-clips (not imported)',
}

us = json.load(open(os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json'), encoding='utf-8'))
out = {'ok': True, 'generated': time.strftime('%Y-%m-%d %H:%M:%S'), 'skeleton': {}, 'units': {}, 'kind': 'v2'}
for unit_def in us['units']:
    unit = unit_def['unitId']
    raw = None
    chosen = None
    for rel in P.SKEL_PATH[unit]:
        fp = os.path.join(P.ROOT, rel.replace('/', os.sep))
        if os.path.exists(fp):
            raw = open(fp, 'rb').read()
            chosen = rel
            break
    if raw is None:
        out['ok'] = False
        out['units'][unit] = {'error': 'skeleton not found %s' % P.SKEL_PATH[unit]}
        continue
    out['skeleton'][unit] = {'rel': chosen, 'bytes': len(raw)}
    ures = {'skeleton': chosen, 'roles': {}}
    plan = PLAN[unit]
    for role in ['Normal', 'Burst', 'Support']:
        entry = {'clips': [], 'missing': [], 'main': None, 'planNote': plan[role].get('note', '')}
        for c in plan[role]['clips']:
            fp = P.find_file(plan['roots'], c['dir'], c['base'])
            if fp is None:
                entry['missing'].append(c['base'])
                continue
            try:
                rec = P.probe_clip(fp, raw)
                rec['variant'] = c['variant']
                rec['base'] = c['base']
                entry['clips'].append(rec)
            except Exception as exc:
                entry['missing'].append(c['base'] + ' [parse: %s]' % exc)
        if entry['clips']:
            entry['main'] = entry['clips'][0]['base']
        ures['roles'][role] = entry
    out['units'][unit] = ures

jp = os.path.join(OUTDIR, 'probe_skill_anims_v2.json')
json.dump(out, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

L = ['# Skill animation probe v2 (B.1 gap closure candidates)', '', 'generated: %s' % out['generated']]
for unit in ('girl002b', 'girl020a'):
    u = out['units'][unit]
    L.append('## %s' % unit)
    for role in ('Normal', 'Burst', 'Support'):
        e = u['roles'][role]
        L.append('- **%s** main=%s note=%s' % (role, e['main'], e['planNote']))
        for c in e['clips']:
            L.append('  - %s dur=%.3fs frames=%d tracks=%d inSkel=%d hairSkipped=%d importable=%d rootD=%.3f' % (
                c['base'], c['durationSec'], c['frames'], c['sourceBones'], c['tracksInSkeleton'], c['hairSkipped'], c['importableTracks'], c['rootBoneFirstLastDelta']))
        if e['missing']:
            L.append('  - missing: %s' % ', '.join(e['missing']))
open(os.path.join(OUTDIR, 'gap_v2.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('wrote', jp)
