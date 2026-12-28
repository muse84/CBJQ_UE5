# -*- coding: utf-8 -*-
"""Import 3 extra girl001 house body clips (house_thank01 / house_controller_stand01 / house_pub_idle01)
from anka_pack/animations/girl001_01/Anim/house into base girl001 + variant girl001b_02 Body folders.
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_house_extra_anims.py -TimeoutSec 600
Report: Evidence/m6/character_house/house_extra_anims_report.json
"""
import io
import json
import os
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC_DIR = r'G:\cbjq_recon\anka_pack\animations\girl001_01\Anim\house'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_house', 'house_extra_anims_report.json')
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
CLIPS = ['house_thank01', 'house_controller_stand01', 'house_pub_idle01']
TARGETS = [
    ('girl001', '/Game/CBJQ/Characters/girl001/Anims/Body',
     '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary'),
    ('girl001b_02', '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Anims/Body',
     '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Meshes/girl001b_02_Body'),
]
REPORT = {'ok': False, 'errors': [], 'anims': []}


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds <= 0 or nb <= 0 or nb > 4096:
        raise RuntimeError('bad PSA header')
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch')
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    return names, nf, rate, arr


def import_psa(asset_path, src, skel, mesh):
    rec = {'asset': asset_path, 'source': src, 'ok': False}
    try:
        names, nf, rate, arr = parse_psa(src)
        if eal.does_asset_exist(asset_path):
            eal.delete_asset(asset_path)
        asset_name = asset_path.rsplit('/', 1)[-1]
        anim_dir = asset_path.rsplit('/', 1)[0]
        fac = unreal.AnimSequenceFactory()
        fac.set_editor_property('target_skeleton', skel)
        seq = at.create_asset(asset_name, anim_dir, unreal.AnimSequence, fac)
        if seq is None:
            raise RuntimeError('create_asset returned None')
        ctrl = seq.controller
        ue_frames = max(1, int(round(nf * 30.0 / rate)))
        ctrl.open_bracket('CBJQ house extra PSA ' + asset_name, False)
        ctrl.set_frame_rate(unreal.FrameRate(numerator=30, denominator=1), False)
        ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
        kept = 0
        for bi, bn in enumerate(names):
            try:
                if ctrl.add_bone_curve(bn, False):
                    kept += 1
            except Exception:
                pass
        tracked = 0
        for bi, bn in enumerate(names):
            pos, rot = [], []
            for f in range(nf):
                k = arr[f * len(names) * 8 + bi * 8:f * len(names) * 8 + bi * 8 + 8]
                pos.append(unreal.Vector(x=float(k[0]), y=-float(k[1]), z=float(k[2])))
                rot.append(unreal.Quat(x=float(k[3]), y=-float(k[4]), z=float(k[5]), w=float(k[6])))
            scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
            try:
                if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                    tracked += 1
            except Exception:
                pass
        ctrl.close_bracket(False)
        try:
            seq.set_preview_skeletal_mesh(mesh)
        except Exception:
            pass
        saved = save(seq)
        re = unreal.load_asset(asset_path)
        plen = round(float(re.get_play_length()), 4) if re is not None else 0.0
        rec.update({'tracks': tracked, 'frames': nf, 'rate': rate, 'saved': bool(saved), 'playLength': plen})
        rec['ok'] = bool(tracked >= 1 and saved and re is not None and plen > 0.0)
    except Exception:
        rec['error'] = traceback.format_exc().splitlines()[-1]
    return rec


try:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for tag, dest_dir, mesh_path in TARGETS:
        mesh = unreal.load_asset(mesh_path)
        skel = mesh.get_editor_property('skeleton') if isinstance(mesh, unreal.SkeletalMesh) else None
        if not skel:
            REPORT['errors'].append('skeleton missing for %s (%s)' % (tag, mesh_path))
            continue
        for clip in CLIPS:
            src = os.path.join(SRC_DIR, 'girl001_01_%s.psa' % clip)
            if not os.path.isfile(src):
                REPORT['errors'].append('missing psa ' + src)
                continue
            rec = import_psa(dest_dir + '/%s_%s' % (tag, clip), src, skel, mesh)
            rec['target'] = tag
            rec['clip'] = clip
            REPORT['anims'].append(rec)
            if not rec.get('ok'):
                REPORT['errors'].append('failed %s/%s %s' % (tag, clip, rec.get('error', '')))
    REPORT['ok'] = not REPORT['errors'] and all(a.get('ok') for a in REPORT['anims'])
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
