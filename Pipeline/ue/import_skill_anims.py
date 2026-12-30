# -*- coding: utf-8 -*-
"""Import skill AnimSequences (PSA -> AnimSequence) for the 10 character units.

Run inside UnrealEditor-Cmd:
  Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_skill_anims.py -ReportName m6/skill_anim/run_ue_import.json
Rollback (delete generated skill AnimSequences + montages):
  $env:CBJQ_SKILL_ROLLBACK='1'; run_ue.ps1 ... (same script)

Reads Evidence/m6/skill_anim/probe_skill_anims.json; writes AnimSequences to
/Game/CBJQ/Characters/<girl>/Anims/Skill/<unit>_<role>_<src>. Writes Evidence/m6/skill_anim/import_report.json.
Never touches meshes/skeletons/materials.
"""
import json
import math
import os
import re
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', os.environ.get('CBJQ_SKILL_EVID_SUBDIR', 'skill_anim'))
PROBE = os.environ.get('CBJQ_SKILL_PROBE_FILE') or os.path.join(EVID, 'probe_skill_anims.json')
REPORT_PATH = os.environ.get('CBJQ_SKILL_IMPORT_REPORT') or os.path.join(EVID, 'import_report.json')
ROLLBACK = os.environ.get('CBJQ_SKILL_ROLLBACK', '0') == '1'

# unit -> role -> ordered clip base names (main first, then sub-segments)
SELECT = {
    'girl001': {'Normal': ['girl001_wp04a_skill01_a', 'girl001_wp04a_skill01_b'],
                'Burst': ['girl001_wp04a_skill03_01', 'girl001_wp04a_skill03_02'],
                # C: skill04_prop is a prop-specific clip (64f like base throw, not a chronological 2nd body segment);
                # real montageLength 0.7808s on a 2x2.07s concat forced rate 5.38x -> single throw clip.
                'Support': ['girl001_wp04a_skill04']},
    'girl001a': {'Normal': ['girl001a_wp04a_skill01'],
                 'Burst': ['girl001a_wp04a_skill03_01', 'girl001a_wp04a_skill03_02'],
                 'Support': ['girl001a_wp04a_skill04']},
    'girl001b': {'Normal': ['girl001b_wp10a_skill01_01', 'girl001b_wp10a_skill01_02'],
                 'Burst': ['girl001b_wp10a_skill03', 'girl001b_wp10a_skill03_02'],
                 'Support': ['girl001b_wp10a_skill04']},
    'girl002': {'Normal': ['girl002_wp01a_skill02'],
                'Burst': ['girl002_wp01a_skill03_01', 'girl002_wp01a_skill03_02'],
                'Support': ['girl002_wp01a_skill04']},
    # C: 文案「持续发射冰牙 / 可手动停止发射」→ numbered firing stream skill01_01..05 (01_03->01_04 seam 0.03 deg).
    'girl002a': {'Normal': ['girl002a_wp01a_skill01_01', 'girl002a_wp01a_skill01_02', 'girl002a_wp01a_skill01_03', 'girl002a_wp01a_skill01_04', 'girl002a_wp01a_skill01_05'],
                 'Burst': ['girl002a_wp01a_skill03', 'girl002a_wp01a_skill03_02'],
                 'Support': ['girl002a_wp01a_skill04']},
    'girl002b': {'Normal': ['girl002b_wp07a_skill01_f'],
                 'Burst': ['girl002b_wp07a_skill03', 'girl002b_wp07a_skill03_release', 'girl002b_wp07a_skill03_release_loop', 'girl002b_wp07a_skill03_release_end'],
                 'Support': ['girl002b_wp07a_skill04']},
    'girl007': {'Normal': ['girl007_wp01a_skill02'],
                'Burst': ['girl007_wp01a_skill03'],
                'Support': ['girl007_wp01a_skill04']},
    'girl007a': {'Normal': ['girl007a_wp01a_skill01a'],
                 'Burst': ['girl007a_wp01a_skill03'],
                 'Support': ['girl007a_wp01a_skill04']},
    # C: 文案「长按进入蓄法 / 满时自动结束」→ stand_start -> stand_loop -> stand_end (loop->end seam 0.67 deg);
    # shoot_01/02/03 are firing poses paired with shoot_0X_end (seam 0.36-0.59 deg), not part of the channel animation.
    'girl020': {'Normal': ['girl020_wp04a_skill01_stand_start', 'girl020_wp04a_skill01_stand_loop', 'girl020_wp04a_skill01_stand_end'],
                'Burst': ['girl020_wp04a_skill03'],
                'Support': ['girl020_wp04a_skill04']},
    'girl020a': {'Normal': ['girl020a_wp07a_skill01a'],
                 'Burst': ['girl020a_wp07a_skill03a', 'girl020a_wp07a_skill03b'],
                 'Support': ['girl020a_wp07a_skill04']},
}

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [],
          'rollback': ROLLBACK, 'units': {}, 'imported': 0, 'assets': []}
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log('CBJQ_SKILL_ANIM_IMPORT ' + str(msg))


def girl_of(unit):
    return re.match(r'^(girl\d{3})', unit).group(1)


def skel_mesh_for(unit):
    g = girl_of(unit)
    if unit == g:
        if g == 'girl001':
            skel = '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton'
            mesh = '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary'
        else:
            skel = '/Game/CBJQ/Operators/%s/Meshes/%s_Body_Skeleton' % (g, g)
            mesh = '/Game/CBJQ/Operators/%s/Meshes/%s_Body' % (g, g)
    else:
        base = '/Game/CBJQ/Characters/%s/Skins/%s/Meshes/%s_Body' % (g, unit, unit)
        skel = base + '_Skeleton'
        mesh = base
    return skel, mesh


def short_src(unit_variant, base):
    s = base
    if s.startswith(unit_variant + '_'):
        s = s[len(unit_variant) + 1:]
    parts = s.split('_')
    if parts and parts[0].startswith('wp'):
        parts = parts[1:]
    return '_'.join(parts)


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


def import_clip(unit, role, src, base, source, asset_path, skel, mesh, present):
    asset = asset_path.rsplit('/', 1)[1]
    anim_dir = asset_path.rsplit('/', 1)[0]
    arec = {'unit': unit, 'role': role, 'src': src, 'base': base, 'asset': asset, 'assetPath': asset_path,
            'source': source, 'ok': False}
    try:
        names, nf, rate, arr = parse_psa(source)
        arec['sourceBones'] = len(names)
        arec['frames'] = nf
        arec['rate'] = rate
        arec['durationSec'] = round((nf - 1) / rate, 4)
        in_skel = [n for n in names if present(n)]
        unknown = [n for n in names if not present(n)]
        arec['tracksInSkeleton'] = len(in_skel)
        arec['tracksUnknown'] = len(unknown)
        arec['unknownSample'] = unknown[:8]
        if eal.does_asset_exist(asset_path):
            eal.delete_asset(asset_path)
        fac = unreal.AnimSequenceFactory()
        fac.set_editor_property('target_skeleton', skel)
        seq = at.create_asset(asset, anim_dir, unreal.AnimSequence, fac)
        if seq is None:
            raise RuntimeError('create_asset returned None')
        ctrl = seq.controller
        frame_rate = unreal.FrameRate(numerator=30, denominator=1)
        ue_frames = max(1, int(round(nf * 30.0 / rate)))
        ctrl.open_bracket('CBJQ skill anim PSA ' + asset, False)
        ctrl.set_frame_rate(frame_rate, False)
        ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
        added = 0
        skipped_hair = []
        for bi, bn in enumerate(names):
            if is_hair_track_name(bn) and is_collapsed_hair_track(arr, names, bi, nf):
                skipped_hair.append(bn)
                continue
            try:
                if ctrl.add_bone_curve(bn, False):
                    added += 1
            except Exception as exc:
                arec.setdefault('add_errors', []).append([bn, repr(exc)])
        tracked = 0
        for bi, bn in enumerate(names):
            if bn in skipped_hair:
                continue
            pos, rot = [], []
            for f in range(nf):
                k = arr[f * len(names) * 8 + bi * 8:f * len(names) * 8 + bi * 8 + 8]
                pos.append(unreal.Vector(x=float(k[0]), y=-float(k[1]), z=float(k[2])))
                rot.append(unreal.Quat(x=float(k[3]), y=-float(k[4]), z=float(k[5]), w=float(k[6])))
            scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
            try:
                if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                    tracked += 1
            except Exception as exc:
                arec.setdefault('track_errors', []).append([bn, repr(exc)])
        arec['skippedCollapsedHair'] = len(skipped_hair)
        ctrl.close_bracket(False)
        try:
            seq.set_preview_skeletal_mesh(mesh)
        except Exception:
            pass
        arec['added'] = added
        arec['tracked'] = tracked
        arec['ueFrames30'] = ue_frames
        try:
            unreal.EditorLoadingAndSavingUtils.save_packages([seq.get_outermost()], False)
            saved = True
        except Exception:
            saved = bool(eal.save_loaded_asset(seq, False))
        arec['saved'] = saved
        reloaded = unreal.load_asset(asset_path)
        arec['loads'] = reloaded is not None
        if reloaded is not None:
            arec['playLength'] = round(float(reloaded.get_play_length()), 4)
        arec['ok'] = bool(added >= 1 and tracked >= 1 and saved and arec.get('loads') and arec.get('playLength', 0.0) > 0.0)
        if not arec['ok']:
            REPORT['errors'].append('%s: incomplete added=%s tracked=%s saved=%s' % (asset, added, tracked, saved))
    except Exception:
        arec['error'] = traceback.format_exc()
        REPORT['errors'].append('%s: %s' % (asset, arec['error'].splitlines()[-1]))
    log('%s ok=%s inSkel=%s added=%s tracked=%s skippedHair=%s frames=%s dur=%s playLen=%s asset=%s' % (
        base, arec['ok'], arec.get('tracksInSkeleton'), arec.get('added'), arec.get('tracked'),
        arec.get('skippedCollapsedHair'), arec.get('frames'), arec.get('durationSec'), arec.get('playLength'), asset_path))
    return arec


def do_rollback():
    removed = []
    for unit in SELECT:
        g = girl_of(unit)
        for role in ['Normal', 'Burst', 'Support']:
            for base in SELECT[unit][role]:
                src = short_src(unit, base)
                p = '/Game/CBJQ/Characters/%s/Anims/Skill/%s_%s_%s' % (g, unit, role, src)
                if eal.does_asset_exist(p):
                    try:
                        eal.delete_asset(p)
                        removed.append(p)
                    except Exception as exc:
                        REPORT['errors'].append('rollback %s: %s' % (p, exc))
            mp = '/Game/CBJQ/Characters/%s/Montages/AM_%s_%s' % (g, unit, role)
            if eal.does_asset_exist(mp):
                try:
                    eal.delete_asset(mp)
                    removed.append(mp)
                except Exception as exc:
                    REPORT['errors'].append('rollback %s: %s' % (mp, exc))
    REPORT['removed'] = removed
    REPORT['ok'] = not REPORT['errors']
    log('ROLLBACK removed=%d errors=%d' % (len(removed), len(REPORT['errors'])))


def main():
    if ROLLBACK:
        do_rollback()
        return
    probe = json.load(open(PROBE, encoding='utf-8'))
    clip_index = {}
    for unit, urec in probe['units'].items():
        for role, rrec in urec.get('roles', {}).items():
            for c in rrec.get('clips', []):
                clip_index[(unit, role, c['base'])] = c
    for unit in SELECT:
        g = girl_of(unit)
        skel_path, mesh_path = skel_mesh_for(unit)
        grec = {'skeleton': skel_path, 'mesh': mesh_path, 'roles': {}}
        REPORT['units'][unit] = grec
        skel = unreal.load_asset(skel_path)
        mesh = unreal.load_asset(mesh_path)
        grec['skelLoaded'] = skel is not None
        grec['meshLoaded'] = mesh is not None
        if skel is None or not isinstance(skel, unreal.Skeleton):
            REPORT['errors'].append('%s skeleton load failed: %s' % (unit, skel_path))
            continue
        # raw skeleton FName table presence (same approach as import_character_body_anims.py)
        if unit == g and g == 'girl001':
            raw_path = os.path.join(ROOT, 'CBJQ', 'Content', 'Girl001', 'Library', 'girl001_anim_library', 'SkeletalMeshes', 'Girl001AnimLibrary_Skeleton.uasset')
        elif unit == g:
            raw_path = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Operators', g, 'Meshes', '%s_Body_Skeleton.uasset' % g)
        else:
            raw_path = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Characters', g, 'Skins', unit, 'Meshes', '%s_Body_Skeleton.uasset' % unit)
        raw = open(raw_path, 'rb').read() if os.path.exists(raw_path) else b''

        def present(name, _raw=raw):
            return (name.encode('ascii', 'ignore') + b'\x00') in _raw

        for role in ['Normal', 'Burst', 'Support']:
            rrec = {'clips': []}
            grec['roles'][role] = rrec
            for base in SELECT[unit][role]:
                c = clip_index.get((unit, role, base))
                if c is None:
                    REPORT['errors'].append('%s %s: probe clip missing %s' % (unit, role, base))
                    continue
                src = short_src(c['variant'], base)
                asset_name = '%s_%s_%s' % (unit, role, src)
                asset_path = '/Game/CBJQ/Characters/%s/Anims/Skill/%s' % (g, asset_name)
                arec = import_clip(unit, role, src, base, c['path'], asset_path, skel, mesh, present)
                rrec['clips'].append(arec)
                REPORT['assets'].append(asset_path)
                if arec['ok']:
                    REPORT['imported'] += 1
    expected = sum(len(SELECT[u][r]) for u in SELECT for r in SELECT[u])
    REPORT['expected'] = expected
    REPORT['ok'] = bool(not REPORT['errors'] and REPORT['imported'] == expected)
    log('DONE ok=%s imported=%d/%d errors=%d' % (REPORT['ok'], REPORT['imported'], expected, len(REPORT['errors'])))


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
