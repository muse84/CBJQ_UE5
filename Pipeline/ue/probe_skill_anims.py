# -*- coding: utf-8 -*-
"""Probe original skill PSAs for the 10 character units against their imported Body skeletons.

Read-only on G:\\cbjq_recon, writes Evidence/m6/skill_anim/probe_skill_anims.json and gap.md.
Run: python Pipeline/ue/probe_skill_anims.py
"""
import json
import math
import os
import struct
import time

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUTDIR = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim')
os.makedirs(OUTDIR, exist_ok=True)
SKILLS_JSON = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json')
CONTENT = os.path.join(ROOT, 'CBJQ', 'Content')
RECON = r'G:\cbjq_recon'
UNPACK = os.path.join(RECON, 'work', 'characters_unpack', 'anims')
ANKA = os.path.join(RECON, 'anka_pack', 'animations')
GIRL001_RAW = os.path.join(RECON, 'work', 'asset_pilot_recon', 'girl001_anim_raw', 'Game', 'Characters', 'Girl', 'girl001')

SKEL_PATH = {
    'girl001': ['CBJQ/Content/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton.uasset',
                'CBJQ/Content/CBJQ/Operators/girl001/Meshes/girl001_Body_Skeleton.uasset'],
    'girl001a': ['CBJQ/Content/CBJQ/Characters/girl001/Skins/girl001a/Meshes/girl001a_Body_Skeleton.uasset'],
    'girl001b': ['CBJQ/Content/CBJQ/Characters/girl001/Skins/girl001b/Meshes/girl001b_Body_Skeleton.uasset'],
    'girl002': ['CBJQ/Content/CBJQ/Operators/girl002/Meshes/girl002_Body_Skeleton.uasset'],
    'girl002a': ['CBJQ/Content/CBJQ/Characters/girl002/Skins/girl002a/Meshes/girl002a_Body_Skeleton.uasset'],
    'girl002b': ['CBJQ/Content/CBJQ/Characters/girl002/Skins/girl002b/Meshes/girl002b_Body_Skeleton.uasset'],
    'girl007': ['CBJQ/Content/CBJQ/Operators/girl007/Meshes/girl007_Body_Skeleton.uasset'],
    'girl007a': ['CBJQ/Content/CBJQ/Characters/girl007/Skins/girl007a/Meshes/girl007a_Body_Skeleton.uasset'],
    'girl020': ['CBJQ/Content/CBJQ/Operators/girl020/Meshes/girl020_Body_Skeleton.uasset'],
    'girl020a': ['CBJQ/Content/CBJQ/Characters/girl020/Skins/girl020a/Meshes/girl020a_Body_Skeleton.uasset'],
}

# unit -> role -> {roots:[...], clips:[(variant, wp-or-topdir, basename)], notes}
def C(v, w, n):
    return {'variant': v, 'dir': w, 'base': n}

PLAN = {
    'girl001': {
        'roots': [GIRL001_RAW],
        'Normal': {'clips': [C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill01_a'),
                             C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill01_b'),
                             C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill01')],
                   'note': 'montage AM_girl001_skill01; no main girl001_wp04a_skill01.psa exists (searched); only _a/_b'},
        'Burst': {'clips': [C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill03_01'),
                            C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill03_02'),
                            C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill03')],
                  'note': 'AnimPart00 face/part skill03 exists separately (girl001_wp04a_skill03.psa)'},
        'Support': {'clips': [C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill04'),
                              C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill04_01'),
                              C('girl001_wp04a', 'Anim/wp04a', 'girl001_wp04a_skill04_prop')],
                    'note': 'skill04 + _01 + _prop'},
    },
    'girl001a': {
        'roots': [os.path.join(UNPACK, 'girl001a'), os.path.join(ANKA, 'girl001a')],
        'Normal': {'clips': [C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01_a'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01_b'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01a'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01b'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01c'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01d'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01e'),
                             C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill01f')], 'note': 'variants skill01/_a/_b/01a..f'},
        'Burst': {'clips': [C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill03_01'),
                            C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill03_02'),
                            C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill03_simple')], 'note': 'skill03_01/_02 (+_simple)'},
        'Support': {'clips': [C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill04'),
                              C('girl001a', 'Anim/wp04a', 'girl001a_wp04a_skill04_prop')], 'note': 'skill04 + _prop'},
    },
    'girl001b': {
        'roots': [os.path.join(UNPACK, 'girl001b'), os.path.join(UNPACK, 'girl001b_lv2'), os.path.join(ANKA, 'girl001b')],
        'Normal': {'clips': [C('girl001b', 'Anim/wp10a', 'girl001b_wp10a_skill01_01'),
                             C('girl001b', 'Anim/wp10a', 'girl001b_wp10a_skill01_02'),
                             C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill01_01'),
                             C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill01_02'),
                             C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill01_03')], 'note': 'AM_Girl001b_skill01_01; skill01_01/_02'},
        'Burst': {'clips': [C('girl001b', 'Anim/wp10a', 'girl001b_wp10a_skill03'),
                            C('girl001b', 'Anim/wp10a', 'girl001b_wp10a_skill03_02'),
                            C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill03'),
                            C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill03_02'),
                            C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill03_simple')],
                  'note': 'montage Girl001b_lv2/AM_Girl001b_lv2_skill03; lv2 PSAs match only 116/188 girl001b skeleton bones (lv2 skeleton not imported), so main=girl001b wp10a skill03 (188/188, same 5.234s/159f timing)'},
        'Support': {'clips': [C('girl001b', 'Anim/wp10a', 'girl001b_wp10a_skill04'),
                              C('girl001b_lv2', 'Anim/wp10a', 'girl001b_lv2_wp10a_skill04')], 'note': 'skill04'},
    },
    'girl002': {
        'roots': [os.path.join(UNPACK, 'girl002'), os.path.join(UNPACK, 'girl002_01')],
        'Normal': {'clips': [C('girl002', 'Anim/wp01a', 'girl002_wp01a_skill02'),
                             C('girl002', 'Anim/wp01b', 'girl002_wp01b_skill02'),
                             C('girl002', 'Anim/wp01c', 'girl002_wp01c_skill02'),
                             C('girl002', 'Anim/wp01d', 'girl002_wp01d_skill02')], 'note': 'AM_girl002_skill02'},
        'Burst': {'clips': [C('girl002', 'Anim/wp01a', 'girl002_wp01a_skill03_01'),
                            C('girl002', 'Anim/wp01a', 'girl002_wp01a_skill03_02')], 'note': 'skill03_01/_02'},
        'Support': {'clips': [C('girl002', 'Anim/wp01a', 'girl002_wp01a_skill04'),
                              C('girl002', 'Anim/wp01b', 'girl002_wp01b_skill04'),
                              C('girl002', 'Anim/wp01c', 'girl002_wp01c_skill04'),
                              C('girl002', 'Anim/wp01d', 'girl002_wp01d_skill04')], 'note': 'skill04'},
    },
    'girl002a': {
        'roots': [os.path.join(UNPACK, 'girl002a')],
        'Normal': {'clips': [C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_01'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_02'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_03'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_04'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_05'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_Bunker'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_HalfBunker_l'),
                             C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill01_HalfBunker_r')], 'note': 'AM_girl002a_wp01a_skill01_01'},
        'Burst': {'clips': [C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill03'),
                            C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill03_02'),
                            C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill03_02_simple')], 'note': 'skill03 + 03_02'},
        'Support': {'clips': [C('girl002a', 'Anim/wp01a', 'girl002a_wp01a_skill04'),
                              C('girl002a', 'Anim/wp01b', 'girl002a_wp01b_skill04')], 'note': 'skill04'},
    },
    'girl002b': {
        'roots': [os.path.join(UNPACK, 'girl002b')],
        'Normal': {'clips': [], 'note': 'GAP: unit_skills montage is empty string (montage="" len=0); SkillInfo SkillMontage=None bCheckUseSkillMontage=True'},
        'Burst': {'clips': [C('girl002b', 'Anim/wp07a', 'girl002b_wp07a_skill03'),
                            C('girl002b', 'Anim/wp07a', 'girl002b_wp07a_skill03_release'),
                            C('girl002b', 'Anim/wp07a', 'girl002b_wp07a_skill03_release_loop'),
                            C('girl002b', 'Anim/wp07a', 'girl002b_wp07a_skill03_release_end')], 'note': 'AM_girl002b_skill03 + release parts'},
        'Support': {'clips': [C('girl002b', 'Anim/wp07a', 'girl002b_wp07a_skill04')], 'note': 'AM_girl002b_skill04'},
    },
    'girl007': {
        'roots': [os.path.join(UNPACK, 'girl007'), os.path.join(UNPACK, 'girl007_01')],
        'Normal': {'clips': [C('girl007', 'Anim/wp01a', 'girl007_wp01a_skill02'),
                             C('girl007', 'Anim/wp01b', 'girl007_wp01b_skill02'),
                             C('girl007', 'Anim/wp01d', 'girl007_wp01d_skill02')], 'note': 'AM_girl007_skill02'},
        'Burst': {'clips': [C('girl007', 'Anim/wp01a', 'girl007_wp01a_skill03')], 'note': 'AM_girl007_skill03r'},
        'Support': {'clips': [C('girl007', 'Anim/wp01a', 'girl007_wp01a_skill04'),
                              C('girl007', 'Anim/wp01a', 'girl007_wp01a_skill04_start'),
                              C('girl007', 'Anim/wp01a', 'girl007_wp01a_skill04_loop'),
                              C('girl007', 'Anim/wp01a', 'girl007_wp01a_skill04_end')],
                    'note': 'deviation: montage path is AM_girl007_base_dodge_f (no base_dodge/dodge PSA found for girl007 in characters_unpack/anims or anka_pack); use skill04 as Support main'},
    },
    'girl007a': {
        'roots': [os.path.join(UNPACK, 'girl007a')],
        'Normal': {'clips': [C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill01a'),
                             C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill01b'),
                             C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill01b_01')], 'note': 'AM_girl007a_skill01a'},
        'Burst': {'clips': [C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill03'),
                            C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill03_a'),
                            C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill03_simple')], 'note': 'AM_girl007a_skill03'},
        'Support': {'clips': [C('girl007a', 'Anim/wp01a', 'girl007a_wp01a_skill04')], 'note': 'AM_girl007a_skill04'},
    },
    'girl020': {
        'roots': [os.path.join(UNPACK, 'girl020'), os.path.join(UNPACK, 'girl020_01')],
        'Normal': {'clips': [C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_shoot_01'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_shoot_02'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_shoot_03'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_stand_start'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_stand_loop'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_stand_end'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_run_start'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_run_loop'),
                             C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill01_run_end')],
                   'note': 'compound montage AM_girl020_skill01a; no single skill01a PSA; main chosen=skill01_shoot_01 (others stand/run/shoot parts listed)'},
        'Burst': {'clips': [C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill03'),
                            C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill03_simple')], 'note': 'AM_girl020_skill03'},
        'Support': {'clips': [C('girl020', 'Anim/wp04a', 'girl020_wp04a_skill04')], 'note': 'AM_girl020_skill04'},
    },
    'girl020a': {
        'roots': [os.path.join(UNPACK, 'girl020a')],
        'Normal': {'clips': [], 'note': 'GAP: unit_skills montage is empty string (montage="" len=0); SkillInfo SkillMontage=None bCheckUseSkillMontage=True'},
        'Burst': {'clips': [C('girl020a', 'Anim/wp07a', 'girl020a_wp07a_skill03a'),
                            C('girl020a', 'Anim/wp07a', 'girl020a_wp07a_skill03a_simple'),
                            C('girl020a', 'Anim/wp07a', 'girl020a_wp07a_skill03b'),
                            C('girl020a', 'Anim/wp07a', 'girl020a_wp07a_skill03b_simple')], 'note': 'AM_girl020a_wp07a_skill03a; skill03a + 03b'},
        'Support': {'clips': [C('girl020a', 'Anim/wp07a', 'girl020a_wp07a_skill04')], 'note': 'AM_girl020a_wp07a_skill04'},
    },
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
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch tb=%s kq=%s nf=%s nb=%s rate=%s' % (tb, kq, nf, nb, rate))
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    return names, nf, rate, arr


def is_hair_track_name(name):
    n = name.lower()
    if 'lod0_hair' in n or 'bone_hair' in n or n == 'hair_bone':
        return True
    return ('_hair' in n) and not n.startswith('bip001')


def is_collapsed_hair_track(arr, names, bi, nf):
    nb = len(names)
    for f in range(nf):
        k = arr[f * nb * 8 + bi * 8:f * nb * 8 + bi * 8 + 7]
        if math.sqrt(k[0] * k[0] + k[1] * k[1] + k[2] * k[2]) > 0.01:
            return False
        if abs(k[6]) < 0.999 or abs(k[3]) > 0.01 or abs(k[4]) > 0.01 or abs(k[5]) > 0.01:
            return False
    return True


def find_file(roots, d, base):
    rel = d.replace('/', os.sep) + os.sep + base + '.psa'
    for r in roots:
        p = os.path.join(r, rel)
        if os.path.exists(p):
            return p
    # fallback: recursive by exact filename
    fn = base + '.psa'
    for r in roots:
        for dirpath, dirnames, filenames in os.walk(r):
            if fn in filenames:
                return os.path.join(dirpath, fn)
    return None


def probe_clip(path, skel_raw):
    names, nf, rate, arr = parse_psa(path)
    nb = len(names)
    dur = round((nf - 1) / float(rate), 4)
    in_skel = []
    unknown = []
    hair_skipped = []
    empty_tracks = []
    for bi, bn in enumerate(names):
        mark = bn.encode('ascii', 'ignore') + b'\0'
        if mark in skel_raw:
            in_skel.append(bn)
        else:
            unknown.append(bn)
        if is_hair_track_name(bn) and is_collapsed_hair_track(arr, names, bi, nf):
            hair_skipped.append(bn)
        # static track: all frames same as first
    # first-last delta over all tracks
    maxp = 0.0
    maxang = 0.0
    max_abs_pos = 0.0
    for bi in range(nb):
        k0 = arr[bi * 8:bi * 8 + 8]
        k1 = arr[(nf - 1) * nb * 8 + bi * 8:(nf - 1) * nb * 8 + bi * 8 + 8]
        dp = math.sqrt((k1[0] - k0[0]) ** 2 + (k1[1] - k0[1]) ** 2 + (k1[2] - k0[2]) ** 2)
        maxp = max(maxp, dp)
        dot = abs(k0[3] * k1[3] + k0[4] * k1[4] + k0[5] * k1[5] + k0[6] * k1[6])
        dot = max(-1.0, min(1.0, dot))
        ang = 2.0 * math.acos(dot) * 180.0 / math.pi
        maxang = max(maxang, ang)
        for f in range(nf):
            k = arr[f * nb * 8 + bi * 8:f * nb * 8 + bi * 8 + 3]
            max_abs_pos = max(max_abs_pos, abs(k[0]), abs(k[1]), abs(k[2]))
    # root bone horizontal displacement (track 0)
    root_d = 0.0
    if nb > 0:
        k0 = arr[0:8]
        k1 = arr[(nf - 1) * nb * 8:(nf - 1) * nb * 8 + 8]
        root_d = round(math.sqrt((k1[0] - k0[0]) ** 2 + (k1[1] - k0[1]) ** 2 + (k1[2] - k0[2]) ** 2), 4)
    loop = (maxp < 0.02 and maxang < 2.0)
    return {
        'path': path, 'sourceBones': nb, 'frames': nf, 'rate': rate, 'durationSec': dur,
        'tracksInSkeleton': len(in_skel), 'tracksUnknown': len(unknown),
        'unknownSample': unknown[:8], 'hairSkipped': len(hair_skipped),
        'hairSkippedSample': hair_skipped[:4],
        'importableTracks': len(in_skel) - len([h for h in hair_skipped if h in in_skel]),
        'firstLastMaxPosDelta': round(maxp, 4), 'firstLastMaxRotDeg': round(maxang, 3),
        'rootBoneFirstLastDelta': root_d, 'loopByFirstLast': loop,
    }


def main():
    us = json.load(open(SKILLS_JSON, encoding='utf-8'))
    skills = {(s['unitId'], s['role']): s for s in us['skills']}
    out = {'ok': True, 'generated': time.strftime('%Y-%m-%d %H:%M:%S'), 'skeleton': {}, 'units': {}}
    skel_raw_cache = {}
    for unit in [u['unitId'] for u in us['units']]:
        sk = SKEL_PATH[unit]
        chosen = None
        raw = None
        for rel in sk:
            p = os.path.join(ROOT, rel.replace('/', os.sep))
            if os.path.exists(p):
                raw = open(p, 'rb').read()
                chosen = rel
                break
        if raw is None:
            out['ok'] = False
            out['units'][unit] = {'error': 'skeleton not found %s' % sk}
            continue
        out['skeleton'][unit] = {'rel': chosen, 'bytes': len(raw)}
        ures = {'skeleton': chosen, 'roles': {}}
        plan = PLAN[unit]
        for role in ['Normal', 'Burst', 'Support']:
            skl = skills.get((unit, role), {})
            entry = {'skillId': skl.get('id'), 'name': skl.get('name'), 'montage': skl.get('montage', ''),
                     'montageLength': skl.get('montageLength', 0.0), 'bCanMove': skl.get('bCanMove'),
                     'turnType': skl.get('turnType'), 'planNote': plan[role].get('note', ''),
                     'clips': [], 'missing': [], 'main': None}
            for c in plan[role]['clips']:
                fp = find_file(plan['roots'], c['dir'], c['base'])
                if fp is None:
                    entry['missing'].append(c['base'])
                    continue
                try:
                    rec = probe_clip(fp, raw)
                    rec['variant'] = c['variant']
                    rec['base'] = c['base']
                    entry['clips'].append(rec)
                except Exception as exc:
                    entry['missing'].append(c['base'] + ' [parse: %s]' % exc)
            # choose main: first existing clip
            if entry['clips']:
                entry['main'] = entry['clips'][0]['base']
            ures['roles'][role] = entry
        out['units'][unit] = ures
    jp = os.path.join(OUTDIR, 'probe_skill_anims.json')
    json.dump(out, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # gap.md
    L = []
    L.append('# Skill animation inventory (Step 1)')
    L.append('')
    L.append('Generated by `Pipeline/ue/probe_skill_anims.py`; raw data in `probe_skill_anims.json`.')
    L.append('Sources read-only: `G:\\cbjq_recon\\work\\characters_unpack\\anims\\<variant>\\Anim\\wpXX\\*.psa` (+ `AnimPart00`),')
    L.append('base girl001 from `G:\\cbjq_recon\\work\\asset_pilot_recon\\girl001_anim_raw\\Game\\Characters\\Girl\\girl001`.')
    L.append('Bone match = bone name FName present in the unit Body skeleton `.uasset` (same rule as `import_character_body_anims.py`);')
    L.append('hair-collapse rule = hair track with all keys zero-pos/identity-rot is skipped (keeps ref pose).')
    L.append('`loopByFirstLast` = first/last frame delta: pos < 0.02 and rot < 2 deg (heuristic only).')
    L.append('')
    L.append('## Per-unit x role')
    for unit in [u['unitId'] for u in us['units']]:
        ures = out['units'].get(unit, {})
        if 'roles' not in ures:
            L.append('### %s — ERROR %s' % (unit, ures.get('error')))
            continue
        L.append('### %s  (skeleton `%s`)' % (unit, ures['skeleton']))
        for role in ['Normal', 'Burst', 'Support']:
            e = ures['roles'][role]
            L.append('- **%s** id=%s `%s` | montage `%s` | len=%s | bCanMove=%s | turn=%s' % (
                role, e['skillId'], e['name'], e['montage'] or '(empty)', e['montageLength'], e['bCanMove'], e['turnType']))
            if e['planNote']:
                L.append('  - note: %s' % e['planNote'])
            if not e['clips']:
                L.append('  - **GAP: no usable PSA** (%s)' % (e['planNote'] or 'no candidate found'))
            for c in e['clips']:
                L.append('  - `%s` (%s): dur=%.3fs frames=%d rate=%s | tracks=%d inSkel=%d unknown=%d hairSkipped=%d importable=%d | loop=%s dPos=%.3f dRot=%.2f rootD=%.3f%s' % (
                    c['base'], os.path.relpath(c['path'], RECON), c['durationSec'], c['frames'], c['rate'],
                    c['sourceBones'], c['tracksInSkeleton'], c['tracksUnknown'], c['hairSkipped'], c['importableTracks'],
                    c['loopByFirstLast'], c['firstLastMaxPosDelta'], c['firstLastMaxRotDeg'], c['rootBoneFirstLastDelta'],
                    (' | main' if c['base'] == e['main'] else '')))
                if c['unknownSample']:
                    L.append('    - unknownSample: %s' % ', '.join(c['unknownSample']))
            if e['missing']:
                L.append('  - missing candidates: %s' % ', '.join(e['missing']))
        L.append('')
    L.append('## Cross-skill gaps / decisions')
    L.append('1. Empty montage path in unit_skills.json + SkillInfo `SkillMontage=None` (bCheckUseSkillMontage=True): girl001a Normal 1101101, girl001b Support 1201401, girl002b Normal 1202101, girl020a Normal 1120101 -> no montage asset is referenced; animation sequence import can still proceed from skill PSAs if matched by role (to decide in Step 2/3), montage asset naming uses AM_<unit>_<role>.')
    L.append('2. SkillInfo has 7 `CurtailMontage` skip paths (`bUseCurtailMontage=True`): 1101301 AM_girl001a_skill03_skip, 1201301 AM_Girl001b_lv2_skill03_skip, 1102301 AM_girl002a_wp01a_skill03_skip, 1202301 AM_girl002b_skill03_skip, 1107301 AM_girl007a_skill03_skip, 1020301 AM_girl020_skill03_skip, 1120301 AM_girl020a_wp07a_skill03a_Skip. Skip montages are not in the montage path list; only the main montage is used for AM_<unit>_<role> (interrupt/skip behavior is C++ montage stop).')
    L.append('3. girl001 base: montage AM_girl001_skill01 refers to skill01 but only `girl001_wp04a_skill01_a.psa` / `_b.psa` exist in reconstruct (no main skill01.psa); main chosen = skill01_a, segment _b optional; AM_girl001_skill03 has skill03_01 + skill03_02; AM_girl001_skill04 has skill04 + skill04_01 + skill04_prop.')
    L.append('4. girl001b: Normal montage AM_Girl001b_skill01_01 -> girl001b wp10a skill01_01 (+_02); Burst montage Girl001b_lv2/AM_Girl001b_lv2_skill03 -> lv2 PSAs match only 116/188 girl001b Body skeleton bones (lv2 skeleton asset not imported in this project), so Burst main uses girl001b wp10a skill03 (188/188 matched, same 5.234s/159f timing) + skill03_02; lv2 PSAs recorded as skeleton mismatch gap.')
    L.append('5. girl020 Normal: montage AM_girl020_skill01a is a compound (no single skill01a PSA); PSAs are skill01_stand_{start,loop,load,double,end}, skill01_run_{...}, skill01_shoot_{01,02,03}(+_end), skill01_specialreload_01/02. Main chosen = `girl020_wp04a_skill01_shoot_01`; document choice rather than merging all.')
    L.append('6. girl007 Support: unit_skills montage = `.../AM_girl007_base_dodge_f`; no `*dodge*.psa` / `*base_dodge*` exists for girl007 (or any of these 10 girls) in characters_unpack/anims or anka_pack; deviation: use `girl007_wp01a_skill04` (+start/loop/end) as Support animation, montage asset named AM_girl007_Support (original montage path stays in unit_skills.json; C++ resolution uses AM_<unit>_<role>).')
    L.append('7. girl007 Burst: montage AM_girl007_skill03r; PSAs skill03 (main) + skill04 (unchosen alternative) — verify in Step 2.')
    L.append('8. No field in SkillInfo gives real montage play length (no MontageLength/PlayLength field in 6787 rows); only unit_skills.json has real montageLength for girl001 base 3 skills (0.9667/4.2333/0.7808 s). All others 0.0 -> Step 3 montage length uses sequence duration unless verified otherwise.')
    L.append('9. Face/AnimPart00 skill PSAs exist (`AnimPart00\\<variant>_skill03.psa` etc.) but are face-part animations; face expression state machine unchanged per task; not imported in this pass (optional later).')
    L.append('')
    gp = os.path.join(OUTDIR, 'gap.md')
    open(gp, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('wrote', jp, gp)


if __name__ == '__main__':
    main()
