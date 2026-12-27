# -*- coding: utf-8 -*-
"""Import original 44-bone face expression PSA clips for the three operatives.

Run inside UnrealEditor-Cmd:
    py G:/CBJQ_UE5/Pipeline/ue/import_character_expressions.py
Reads Evidence/m6/character_expression/probe_psa.json (from local probe_character_expressions.py)
and writes AnimSequences under /Game/CBJQ/Characters/<girl>/Anims/Face/<asset>.
Never touches meshes/skeletons/textures/materials. Report: import_report.json; log: import.log.
"""
import json
import os
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_expression')
PROBE = os.path.join(EVID, 'probe_psa.json')
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'girls': {}, 'imported': 0}
MESH = {
    'girl001': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
    'girl002': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face',
    'girl007': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face',
}
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log('CBJQ_FACE_EXPR_IMPORT ' + str(msg))


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds != 120 or nb != 44:
        raise RuntimeError('unexpected PSA layout ds=%s nb=%s' % (ds, nb))
    names = [d[64 + i * ds:64 + i * ds + 64].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch tb=%s kq=%s nf=%s nb=%s rate=%s' % (tb, kq, nf, nb, rate))
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    frames = [[arr[f * nb * 8 + b * 8:f * nb * 8 + b * 8 + 8] for b in range(nb)] for f in range(nf)]
    return names, nf, rate, frames


def import_clip(girl, clip, skel, mesh):
    asset = clip['asset']
    asset_path = clip['assetPath']
    anim_dir = asset_path.rsplit('/', 1)[0]
    arec = {'asset': asset, 'assetPath': asset_path, 'source': clip.get('source'), 'ok': False}
    try:
        names, nf, rate, frames = parse_psa(clip['source'])
        arec['boneCount'] = len(names)
        arec['frames'] = nf
        arec['rate'] = rate
        arec['durationSec'] = round((nf - 1) / rate, 4)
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
        ctrl.open_bracket('CBJQ face expression PSA ' + asset, False)
        ctrl.set_frame_rate(frame_rate, False)
        ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
        added = 0
        for bn in names:
            try:
                if ctrl.add_bone_curve(bn, False):
                    added += 1
            except Exception as exc:
                arec.setdefault('add_errors', []).append([bn, repr(exc)])
        tracked = 0
        for bi, bn in enumerate(names):
            pos, rot = [], []
            for f in range(nf):
                k = frames[f][bi]
                pos.append(unreal.Vector(x=float(k[0]), y=-float(k[1]), z=float(k[2])))
                rot.append(unreal.Quat(x=float(k[3]), y=-float(k[4]), z=float(k[5]), w=float(k[6])))
            scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
            try:
                if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                    tracked += 1
            except Exception as exc:
                arec.setdefault('track_errors', []).append([bn, repr(exc)])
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
            try:
                arec['loopProp'] = str(reloaded.get_editor_property('loop'))
            except Exception:
                pass
        arec['ok'] = bool(added == len(names) and tracked == len(names) and saved and arec.get('loads') and arec.get('playLength', 0.0) > 0.0)
        if not arec['ok']:
            REPORT['errors'].append('%s: incomplete added=%s tracked=%s saved=%s' % (asset, added, tracked, saved))
    except Exception:
        arec['error'] = traceback.format_exc()
        REPORT['errors'].append('%s: %s' % (asset, arec['error'].splitlines()[-1]))
    log('%s ok=%s bones=%s frames=%s dur=%s playLen=%s added=%s tracked=%s asset=%s' % (
        asset, arec['ok'], arec.get('boneCount'), arec.get('frames'), arec.get('durationSec'), arec.get('playLength'),
        arec.get('added'), arec.get('tracked'), asset_path))
    return arec


def main():
    probe = json.load(open(PROBE, encoding='utf-8'))
    for girl, rec in probe['girls'].items():
        skel = unreal.load_asset(rec['skeleton'])
        mesh = unreal.load_asset(MESH[girl])
        grec = {'skeleton': rec['skeleton'], 'mesh': MESH[girl], 'skelLoaded': skel is not None, 'clips': []}
        REPORT['girls'][girl] = grec
        if skel is None or not isinstance(skel, unreal.Skeleton):
            REPORT['errors'].append('%s skeleton load failed: %s' % (girl, rec['skeleton']))
            continue
        for clip in rec['clips']:
            arec = import_clip(girl, clip, skel, mesh)
            grec['clips'].append(arec)
            if arec['ok']:
                REPORT['imported'] += 1
    REPORT['ok'] = bool(not REPORT['errors'] and REPORT['imported'] == sum(len(g['clips']) for g in probe['girls'].values()))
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
