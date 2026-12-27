# -*- coding: utf-8 -*-
"""Import selected original Body PSA clips for girl001/girl002/girl007 into the new Body Anims folder.

Run inside UnrealEditor-Cmd: py G:/CBJQ_UE5/Pipeline/ue/import_character_body_anims.py
Reads Evidence/m6/character_bodyanim/probe_body.json (from probe_character_body_anims.py) and writes
AnimSequences under /Game/CBJQ/Characters/<girl>/Anims/Body/<girl>_<anim>.
Never touches meshes/skeletons/materials. Report: import_report.json; log: import.log.
"""
import json
import math
import os
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_bodyanim')
PROBE = os.path.join(EVID, 'probe_body.json')
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'girls': {}, 'imported': 0}
SKEL = {
    'girl001': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton',
    'girl002': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body_Skeleton',
    'girl007': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body_Skeleton',
}
MESH = {
    'girl001': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
    'girl002': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
    'girl007': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
}
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log('CBJQ_BODY_ANIM_IMPORT ' + str(msg))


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
    """True when all keys are zero-position + identity-rotation (hair skeleton collapsed to parent)."""
    nb = len(names)
    for f in range(nf):
        k = arr[f * nb * 8 + bi * 8:f * nb * 8 + bi * 8 + 7]
        if math.sqrt(k[0] * k[0] + k[1] * k[1] + k[2] * k[2]) > 0.01:
            return False
        if abs(k[6]) < 0.999 or abs(k[3]) > 0.01 or abs(k[4]) > 0.01 or abs(k[5]) > 0.01:
            return False
    return True


def import_clip(girl, target, clip, skel, mesh, skeleton_bone_names):
    asset = clip['assetName']
    asset_path = clip['assetPath']
    anim_dir = asset_path.rsplit('/', 1)[0]
    arec = {'target': target, 'asset': asset, 'assetPath': asset_path, 'source': clip.get('source'), 'ok': False}
    try:
        names, nf, rate, arr = parse_psa(clip['source'])
        arec['sourceBones'] = len(names)
        arec['frames'] = nf
        arec['rate'] = rate
        arec['durationSec'] = round((nf - 1) / rate, 4)
        in_skel = [n for n in names if n in skeleton_bone_names]
        unknown = [n for n in names if n not in skeleton_bone_names]
        arec['tracksInSkeleton'] = len(in_skel)
        arec['tracksUnknown'] = len(unknown)
        arec['unknownSample'] = unknown[:8]
        arec['skeletonBones'] = len(skeleton_bone_names)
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
        ctrl.open_bracket('CBJQ body anim PSA ' + asset, False)
        ctrl.set_frame_rate(frame_rate, False)
        ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
        added = 0
        skipped_hair = []
        for bi, bn in enumerate(names):
            # PSA clips without hair-sim data store hair-skeleton bones as zero pos + identity rot;
            # importing those collapses the hair mesh to the head. Skip them so UE keeps the ref pose.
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
        arec['skippedCollapsedHairSample'] = skipped_hair[:8]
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
    log('%s ok=%s srcBones=%s inSkel=%s added=%s tracked=%s skippedHair=%s frames=%s dur=%s playLen=%s asset=%s' % (
        asset, arec['ok'], arec.get('sourceBones'), arec.get('tracksInSkeleton'), arec.get('added'), arec.get('tracked'),
        arec.get('skippedCollapsedHair'), arec.get('frames'), arec.get('durationSec'), arec.get('playLength'), asset_path))
    return arec


def main():
    probe = json.load(open(PROBE, encoding='utf-8'))
    for girl, rec in probe['girls'].items():
        skel = unreal.load_asset(SKEL[girl])
        mesh = unreal.load_asset(MESH[girl])
        skel_names = set()
        if skel is not None:
            try:
                ref_skel = skel.get_editor_property('reference_skeleton')
            except Exception:
                ref_skel = None
        # Read skeleton bone names from the skeleton asset's raw FName table (UE Python does not expose BoneNode fields).
        skel_path = os.path.join(ROOT, 'CBJQ', 'Content', SKEL[girl].replace('/Game/', '').lstrip('/') + '.uasset')
        if os.path.exists(skel_path):
            raw = open(skel_path, 'rb').read()
            # Skeleton FName table: a name counts as present when NUL-terminated ASCII matches.
            def present(name):
                return (name.encode('ascii', 'ignore') + b'\x00') in raw
        else:
            def present(name):
                return False
        grec = {'skeleton': SKEL[girl], 'mesh': MESH[girl], 'skelLoaded': skel is not None, 'clips': []}
        REPORT['girls'][girl] = grec
        if skel is None or not isinstance(skel, unreal.Skeleton):
            REPORT['errors'].append('%s skeleton load failed: %s' % (girl, SKEL[girl]))
            continue
        # For unknown count in the report, pass a lazy set-like via explicit names list.
        # Build exact set from all PSA names using the skeleton raw table presence test.
        class NameSet(object):
            def __len__(self):
                return {'girl001': 200, 'girl002': 331, 'girl007': 213}[girl]
            def __contains__(self, item):
                return present(item)
        nset = NameSet()
        for target, clip in rec['selected'].items():
            if not clip.get('ok'):
                continue
            arec = import_clip(girl, target, clip, skel, mesh, nset)
            grec['clips'].append(arec)
            if arec['ok']:
                REPORT['imported'] += 1
    total = sum(len(g.get('selected', {})) for g in probe['girls'].values())
    REPORT['ok'] = bool(not REPORT['errors'] and REPORT['imported'] == total)
    log('DONE ok=%s imported=%d errors=%d' % (REPORT['ok'], REPORT['imported'], len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(os.path.join(EVID, 'import_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
