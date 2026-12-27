# -*- coding: utf-8 -*-
"""Hair-fix probe: compare hair bone tracks between aim_stand and other Body PSAs for girl002 (and 001/007).

Writes Evidence/m6/character_hairfix/probe_hair.json and prints a digest.
"""
import glob
import json
import math
import os
import struct

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_hairfix')
BODY_PROBE = json.load(open(os.path.join(ROOT, 'Evidence', 'm6', 'character_bodyanim', 'probe_body.json'), encoding='utf-8'))
SKEL_FILE = {
    'girl001': os.path.join(ROOT, 'CBJQ', 'Content', 'Girl001', 'Library', 'girl001_anim_library', 'SkeletalMeshes', 'Girl001AnimLibrary_Skeleton.uasset'),
    'girl002': os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Operators', 'girl002', 'Meshes', 'girl002_Body_Skeleton.uasset'),
    'girl007': os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Operators', 'girl007', 'Meshes', 'girl007_Body_Skeleton.uasset'),
}


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds <= 0 or nb <= 0 or nb > 4096:
        raise RuntimeError('bad PSA header ds=%s nb=%s' % (ds, nb))
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    return names, nf, rate, arr


def qang(a, b):
    dot = abs(sum(x * y for x, y in zip(a, b)))
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def bone_stats(names, nf, arr, bi):
    pos_norms = []
    for f in range(nf):
        k = arr[f * len(names) * 8 + bi * 8:f * len(names) * 8 + bi * 8 + 5]
        pos_norms.append(math.sqrt(k[0] * k[0] + k[1] * k[1] + k[2] * k[2]))
    q0 = arr[bi * 8 + 3:bi * 8 + 7]
    maxrot = 0.0
    for f in range(1, nf):
        q = arr[f * len(names) * 8 + bi * 8 + 3:f * len(names) * 8 + bi * 8 + 7]
        maxrot = max(maxrot, qang(q0, q))
    return {'posMin': round(min(pos_norms), 4), 'posMax': round(max(pos_norms), 4),
            'posMean': round(sum(pos_norms) / len(pos_norms), 4), 'maxRotDeg': round(maxrot, 3),
            'q0': [round(x, 4) for x in q0], 'p0': [round(arr[bi * 8 + i], 4) for i in range(3)]}


def hair_like(name):
    n = name.lower()
    return ('head_' in n) or ('hair' in n) or ('cloth' in n) or ('bone_pd' in n)


def main():
    os.makedirs(EVID, exist_ok=True)
    out = {'ok': True, 'girls': {}, 'errors': []}
    for girl in ('girl002', 'girl001', 'girl007'):
        rec = BODY_PROBE['girls'][girl]
        skel_path = SKEL_FILE[girl]
        raw = open(skel_path, 'rb').read() if os.path.exists(skel_path) else b''

        def present(name):
            return (name.encode('ascii', 'ignore') + b'\x00') in raw

        sel = rec['selected']
        grec = {'root': rec['root'], 'expectedBones': rec['expectedBones'], 'rootDir': rec['root'], 'clips': {}}
        # Base aim_stand
        aim = None
        aim_names = None
        for target in sorted(sel.keys()):
            src = sel[target]['source']
            if not os.path.exists(src):
                out['errors'].append('missing source %s' % src)
                continue
            names, nf, rate, arr = parse_psa(src)
            if target == 'aim_stand':
                aim = (names, nf, rate, arr)
                aim_names = names
        if aim is None:
            out['errors'].append('%s has no aim_stand in selected' % girl)
            continue
        aim_names, aim_nf, aim_rate, aim_arr = aim
        hair_names = [n for n in aim_names if hair_like(n)]
        accepted_hair = [n for n in hair_names if present(n)]
        rejected_hair = [n for n in hair_names if not present(n)]
        grec['hairBoneCount'] = len(hair_names)
        grec['hairBonesAccepted'] = len(accepted_hair)
        grec['hairBonesRejected'] = len(rejected_hair)
        grec['hairBoneSample'] = hair_names[:40]
        grec['rejectedHairSample'] = rejected_hair[:40]
        aim_idx = {n: i for i, n in enumerate(aim_names)}
        for target in sorted(sel.keys()):
            src = sel[target]['source']
            if not os.path.exists(src):
                continue
            names, nf, rate, arr = parse_psa(src)
            idx = {n: i for i, n in enumerate(names)}
            # per-hairstyle bone position/rotation summary & deltas vs aim
            hair = {}
            for n in hair_names:
                if n not in idx or n not in aim_idx:
                    continue
                st = bone_stats(names, nf, arr, idx[n])
                ast = bone_stats(aim_names, aim_nf, aim_arr, aim_idx[n])
                st['aimPosMean'] = ast['posMean']
                st['aimPosMin'] = ast['posMin']
                st['aimMaxRotDeg'] = ast['maxRotDeg']
                q = arr[idx[n] * 8 + 3:idx[n] * 8 + 7]
                qa = aim_arr[aim_idx[n] * 8 + 3:aim_idx[n] * 8 + 7]
                st['q0_vs_aim_deg'] = round(qang(q, qa), 3)
                hair[n] = st
            pos_means = [v['posMean'] for v in hair.values()]
            aim_means = [v['aimPosMean'] for v in hair.values()]
            coll = [n for n, v in hair.items() if v['aimPosMean'] > 1.0 and v['posMean'] < 0.35 * v['aimPosMean']]
            grec['clips'][target] = {
                'source': src, 'sourceBones': len(names), 'frames': nf, 'rate': rate,
                'durationSec': round((nf - 1) / rate, 4),
                'sameNamesAsAim': set(names) == set(aim_names),
                'hairBones': len(hair),
                'hairPosMeanAll': round(sum(pos_means) / max(1, len(pos_means)), 4) if pos_means else None,
                'hairPosMaxAll': round(max(pos_means), 4) if pos_means else None,
                'aimHairPosMeanAll': round(sum(aim_means) / max(1, len(aim_means)), 4) if aim_means else None,
                'collapsedHairBones': len(coll), 'collapsedSample': coll[:12],
                'hair': hair,
            }
        out['girls'][girl] = grec

    # Alternative girl002 source variants (read-only recon) containing base_idle01
    variants = []
    for pat in [r'G:\cbjq_recon\**\girl002*base_idle01*.psa', r'G:\cbjq_recon\**\girl002*shoot_stand*.psa']:
        for p in glob.glob(pat, recursive=True):
            try:
                names, nf, rate, arr = parse_psa(p)
                variants.append({'path': p, 'bones': len(names), 'frames': nf,
                                 'boneSetSameAsAim': set(names) == set(aim_names) if girl == 'girl002' else None,
                                 'sample': names[:4]})
            except Exception as e:
                variants.append({'path': p, 'error': repr(e)})
    out['variants'] = variants
    with open(os.path.join(EVID, 'probe_hair.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('variants', len(variants))
    for v in variants[:14]:
        print(' ', v.get('path'), v.get('bones'), v.get('boneSetSameAsAim'), v.get('error'))
    for girl, grec in out['girls'].items():
        print('==', girl, 'hairBones', grec['hairBoneCount'], 'accepted', grec['hairBonesAccepted'], 'rejected', grec['hairBonesRejected'])
        print('   sample', grec['hairBoneSample'][:12])
        print('   rejected', grec['rejectedHairSample'][:12])
        for t, c in grec['clips'].items():
            print('  ', t, 'frames', c['frames'], 'sameNames', c['sameNamesAsAim'], 'hair', c['hairBones'],
                  'posMean', c['hairPosMeanAll'], 'aimPosMean', c['aimHairPosMeanAll'], 'collapsed', c['collapsedHairBones'], c['collapsedSample'][:3])


if __name__ == '__main__':
    main()
