# -*- coding: utf-8 -*-
"""Import girl020 (卜卜) as the 4th slot: body/face SkeletalMesh + Skeleton, source textures,
derived maps, body anims and face expression PSAs.

Sources (read-only): G:/cbjq_recon/work/characters_unpack/{meshes,anims}/girl020*
  Body  -> /Game/CBJQ/Operators/girl020/Meshes/girl020_Body  (+ _Skeleton, _PhysicsAsset)
  Face  -> /Game/CBJQ/Operators/girl020/Meshes/girl020_Face  (... 44-bone face skeleton)
  Tex   -> /Game/CBJQ/Operators/girl020/Textures/<girl020_*>
  Derived -> /Game/CBJQ/Characters/girl020/Derived/T_Char_girl020_*  (from Pipeline/make_girl020_derived.py)
  Body anims -> /Game/CBJQ/Characters/girl020/Anims/Body/girl020_<suffix> (+ legacy aim_stand)
  Face anims -> /Game/CBJQ/Characters/girl020/Anims/Face/girl020_<suffix> (+ legacy a_stand01)
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_girl020.py -TimeoutSec 1800
Idempotent: each destination asset is replaced. Report: Evidence/m6/character_girl020/import_report.json
"""
import json
import os
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
MESHR = os.path.join(SRC, 'work', 'characters_unpack', 'meshes', 'girl020')
ANIMR = os.path.join(SRC, 'work', 'characters_unpack', 'anims')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_girl020')
DERIVED = os.path.join(EVID, 'derived_src')

GIRL = 'girl020'
MESH_DIR = '/Game/CBJQ/Operators/girl020/Meshes'
TEX_DIR = '/Game/CBJQ/Operators/girl020/Textures'
DER_DIR = '/Game/CBJQ/Characters/girl020/Derived'
BODY_ANIM_DIR = '/Game/CBJQ/Characters/girl020/Anims/Body'
FACE_ANIM_DIR = '/Game/CBJQ/Characters/girl020/Anims/Face'
LEGACY_BODY_DIR = '/Game/CBJQ/Operators/girl020/Animations/Body'
LEGACY_FACE_DIR = '/Game/CBJQ/Operators/girl020/Animations/Face'

SOURCES = {
    # texture asset name -> absolute png
    'girl020_body00_d': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body00_d.png',
    'girl020_body00_n': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body00_n.png',
    'girl020_body01_a': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_a.png',
    'girl020_body01_a2': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_a2.png',
    'girl020_body01_d': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_d.png',
    'girl020_body01_d2': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_d2.png',
    'girl020_body01_n': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_n.png',
    'girl020_body01_n2': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_n2.png',
    'girl020_body01_r': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_r.png',
    'girl020_body01_r2': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_r2.png',
    'girl020_hair01_d': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_hair01_d.png',
    'girl020_hair01_highlight': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_hair01_highlight.png',
    'girl020_hair01_n': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_hair01_n.png',
    'girl020_eye01_d': r'girl020_face01_skm\Game\Characters\Girl\girl020\Materials\girl020_eye01_d.png',
    'girl020_eye01_shadow': r'girl020_face01_skm\Game\Characters\Girl\girl020\Materials\girl020_eye01_shadow.png',
    'girl020_face01_d': r'girl020_face01_skm\Game\Characters\Girl\girl020\Materials\girl020_face01_d.png',
}

# asset suffix -> psa relative to anims root (body)
BODY_ANIMS = [
    ('aim_stand', 'girl020/Anim/wp04a/girl020_wp04a_aim_stand.psa'),
    ('base_idle01', 'girl020/Anim/wp04a/girl020_wp04a_base_idle01.psa'),
    ('base_idle02', 'girl020/Anim/wp04a/girl020_wp04a_base_idle02.psa'),
    ('shoot_stand', 'girl020/Anim/wp04a/girl020_wp04a_shoot_stand.psa'),
    ('reloadstand', 'girl020/Anim/wp04a/girl020_wp04a_001_base_reloadstand.psa'),
    ('show_victory_stand', 'girl020/Anim/wp04a/girl020_wp04a_show_victory.psa'),
]
# asset suffix -> psa relative to anims root (face, 44 bones, Bone_face020 family)
HOUSE = 'girl020_01/AnimPart00/girl020_01_house_dialogue_%s.psa'
PART = 'girl020/AnimPart00/%s.psa'
FACE_ANIMS = [
    ('a_stand01', PART % 'girl020_a_stand01'),
    ('gacha_show01', PART % 'girl020_gacha_show01_face'),
    ('dlg_rest_idle01', HOUSE % 'rest_idle01'),
    ('dlg_smile01', HOUSE % 'smile01'),
    ('dlg_happy01', HOUSE % 'happy01'),
    ('dlg_doubt01', HOUSE % 'doubt01'),
    ('dlg_stand01', PART % 'girl020_ui_stand01'),
    ('dlg_serious01', HOUSE % 'serious01'),
    ('dlg_angry01', HOUSE % 'angry01'),
    ('dlg_complain01', HOUSE % 'complain01'),
    ('dlg_talk01', HOUSE % 'talk01'),
    ('dlg_amaze', HOUSE % 'amaze'),
    ('dlg_satisfy', HOUSE % 'satisfy'),
    ('dlg_b_stand01', PART % 'girl020_b_stand01'),
    ('dlg_c_stand01', PART % 'girl020_c_stand01'),
]

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
TC = unreal.TextureCompressionSettings

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': []}


def log(msg):
    unreal.log('CBJQ_GIRL020_IMPORT ' + str(msg))


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def import_file(src_file, dest_dir, dest_name):
    task = unreal.AssetImportTask()
    task.filename = src_file
    task.destination_path = dest_dir
    task.destination_name = dest_name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    at.import_asset_tasks([task])
    try:
        return [str(p) for p in task.get_editor_property('imported_object_paths')]
    except Exception:
        return []


def list_assets(directory):
    try:
        return [str(p) for p in eal.list_assets(directory, recursive=True, include_folder=False)]
    except Exception:
        return []


def gltf_path(part):
    for dp, dn, fn in os.walk(MESHR):
        for f in fn:
            if f.lower() == ('%s_%s_skm.gltf' % (GIRL, part)).lower():
                return os.path.join(dp, f)
    return None


def import_mesh(part, asset_name):
    """Import one gltf, flatten the importer's nested folder to Meshes/<asset_name>."""
    src = gltf_path(part)
    if not src:
        raise RuntimeError('gltf missing: %s_%s_skm.gltf' % (GIRL, part))
    ip = import_file(src, MESH_DIR, asset_name)
    found = {}
    for ap in ip:
        pkg = ap.split('.')[0]
        nm = pkg.rsplit('/', 1)[-1]
        a = unreal.load_asset(ap)
        if a is None:
            continue
        if isinstance(a, unreal.SkeletalMesh) and nm == asset_name:
            found['skm'] = pkg
        elif isinstance(a, unreal.Skeleton) and nm == asset_name + '_Skeleton':
            found['skel'] = pkg
        elif isinstance(a, unreal.PhysicsAsset) and nm == asset_name + '_PhysicsAsset':
            found['phys'] = pkg
    if 'skm' not in found:
        raise RuntimeError('mesh import failed: %s (%s)' % (asset_name, ip[:6]))
    res = {'gltf': src, 'imported': ip, 'skm': '', 'skeleton': '', 'physics': ''}
    for sub, tail in (('skm', ''), ('skel', '_Skeleton'), ('phys', '_PhysicsAsset')):
        if sub in found:
            dst = '%s/%s%s' % (MESH_DIR, asset_name, tail)
            if found[sub] != dst:
                if eal.does_asset_exist(dst):
                    eal.delete_asset(dst)
                eal.rename_asset(found[sub], dst)
            res[sub] = dst
    # delete leftover nested importer folders (material stubs etc.)
    for sub in sorted(set(ap.split('.')[0][len(MESH_DIR) + 1:].split('/')[0] for ap in list_assets(MESH_DIR)
                          if '/' in ap.split('.')[0][len(MESH_DIR) + 1:])):
        sd = MESH_DIR + '/' + sub
        if eal.does_directory_exist(sd):
            eal.delete_directory(sd)
    skm = unreal.load_asset(res['skm'])
    if skm is None:
        raise RuntimeError('relocated mesh load failed: ' + res['skm'])
    try:
        res['skeleton'] = skm.get_editor_property('skeleton').get_path_name()
    except Exception:
        pass
    return res, skm


def setup_texture(name, asset_path):
    t = unreal.load_asset(asset_path)
    if t is None:
        return None
    low = name.lower()
    try:
        if low.endswith('_n') or low.endswith('_n2'):
            t.set_editor_property('compression_settings', TC.TC_NORMALMAP)
            t.set_editor_property('srgb', False)
        elif low.endswith('_r') or low.endswith('_r2') or low.endswith('_a') or low.endswith('_a2'):
            t.set_editor_property('compression_settings', TC.TC_MASKS)
            t.set_editor_property('srgb', False)
        else:
            t.set_editor_property('compression_settings', TC.TC_DEFAULT)
            t.set_editor_property('srgb', True)
        save(t)
    except Exception as exc:
        REPORT['warnings'].append('tex settings %s: %r' % (name, exc))
    return t


# ---------------------------------------------------------------- PSA (same format as body anim import)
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
    if 'lod0_hair' in n or 'bone_hair' in n or n == 'hair_bone' or 'bip001_' in n:
        return False
    if 'bone_a_hair' in n or 'bone_b_hair' in n or 'bone_c_hair' in n or 'bone_d_hair' in n:
        return True
    if 'lod0_hair' in n or 'bone_hair' in n or n == 'hair_bone':
        return True
    return ('_hair' in n) and not n.startswith('bip001')


def is_collapsed_hair_track(arr, names, bi, nf):
    nb = len(names)
    for f in range(nf):
        k = arr[f * nb * 8 + bi * 8:f * nb * 8 + bi * 8 + 7]
        if (k[0] * k[0] + k[1] * k[1] + k[2] * k[2]) ** 0.5 > 0.01:
            return False
        if abs(k[6]) < 0.999 or abs(k[3]) > 0.01 or abs(k[4]) > 0.01 or abs(k[5]) > 0.01:
            return False
    return True


def import_psa(asset_path, src, skel, mesh):
    arec = {'asset': asset_path, 'source': src, 'ok': False}
    try:
        names, nf, rate, arr = parse_psa(src)
        arec['sourceBones'] = len(names)
        arec['frames'] = nf
        arec['rate'] = rate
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
        ctrl.open_bracket('CBJQ girl020 PSA ' + asset_name, False)
        ctrl.set_frame_rate(unreal.FrameRate(numerator=30, denominator=1), False)
        ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
        kept = []
        skipped_hair = 0
        for bi, bn in enumerate(names):
            if is_hair_track_name(bn) and is_collapsed_hair_track(arr, names, bi, nf):
                skipped_hair += 1
                continue
            try:
                if ctrl.add_bone_curve(bn, False):
                    kept.append(bi)
            except Exception:
                pass
        tracked = 0
        for bi in kept:
            bn = names[bi]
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
        arec.update({'added': len(kept), 'tracked': tracked, 'skippedCollapsedHair': skipped_hair, 'saved': saved, 'playLength': plen})
        arec['ok'] = bool(tracked >= 1 and saved and re is not None and plen > 0.0)
    except Exception:
        arec['error'] = traceback.format_exc().splitlines()[-1]
    return arec


def main():
    os.makedirs(EVID, exist_ok=True)
    # 1) meshes (rebuild the whole Meshes folder so a previous broken import cannot linger)
    if eal.does_directory_exist(MESH_DIR):
        eal.delete_directory(MESH_DIR)
    REPORT['meshes'] = {}
    body, body_skm = import_mesh('body01', 'girl020_Body')
    face, face_skm = import_mesh('face01', 'girl020_Face')
    REPORT['meshes']['body'] = body
    REPORT['meshes']['face'] = face
    body_skel = body_skm.get_editor_property('skeleton')
    face_skel = face_skm.get_editor_property('skeleton')
    log('meshes ok body=%s face=%s' % (body['skm'], face['skm']))

    # 2) source textures
    REPORT['textures'] = {}
    for name, rel in sorted(SOURCES.items()):
        src = os.path.join(MESHR, rel)
        ap = TEX_DIR + '/' + name
        imp = import_file(src, TEX_DIR, name)
        t = setup_texture(name, ap)
        REPORT['textures'][name] = {'ok': t is not None, 'asset': ap, 'imported': imp[:2]}
        if t is None:
            REPORT['errors'].append('texture import failed: ' + name)
    log('textures %d' % len(REPORT['textures']))

    # 3) derived maps
    REPORT['derived'] = {}
    for fn in sorted(os.listdir(DERIVED)):
        if not fn.lower().endswith('.png'):
            continue
        name = os.path.splitext(fn)[0]
        ap = DER_DIR + '/' + name
        imp = import_file(os.path.join(DERIVED, fn), DER_DIR, name)
        t = setup_texture(name, ap)
        REPORT['derived'][name] = {'ok': t is not None, 'asset': ap}
        if t is None:
            REPORT['errors'].append('derived import failed: ' + name)
    log('derived %d' % len(REPORT['derived']))

    # 4) body anims (non-legacy + legacy aim_stand)
    REPORT['bodyAnims'] = {}
    for suffix, rel in BODY_ANIMS:
        src = os.path.join(ANIMR, rel)
        r = import_psa(BODY_ANIM_DIR + '/%s_%s' % (GIRL, suffix), src, body_skel, body_skm)
        REPORT['bodyAnims'][suffix] = r
        if suffix == 'aim_stand':
            r2 = import_psa(LEGACY_BODY_DIR + '/%s_wp01a_aim_stand' % GIRL, src, body_skel, body_skm)
            REPORT['bodyAnims']['legacy_aim_stand'] = r2
    log('bodyAnims ok=%d' % sum(1 for k, v in REPORT['bodyAnims'].items() if v.get('ok')))

    # 5) face anims (44-bone validation: every source track must attach to the face skeleton)
    REPORT['faceAnims'] = {}
    REPORT['faceSkeleton'] = face['skeleton']
    for suffix, rel in FACE_ANIMS:
        src = os.path.join(ANIMR, rel)
        r = import_psa(FACE_ANIM_DIR + '/%s_%s' % (GIRL, suffix), src, face_skel, face_skm)
        r['boneMatch44'] = bool(r.get('sourceBones') == 44 and r.get('added') == 44 and r.get('tracked') == 44)
        REPORT['faceAnims'][suffix] = r
        if suffix == 'a_stand01':
            r2 = import_psa(LEGACY_FACE_DIR + '/%s_a_stand01' % GIRL, src, face_skel, face_skm)
            REPORT['faceAnims']['legacy_a_stand01'] = r2
    log('faceAnims ok=%d all44=%d' % (sum(1 for k, v in REPORT['faceAnims'].items() if v.get('ok')),
                                      sum(1 for k, v in REPORT['faceAnims'].items() if v.get('boneMatch44'))))

    for k, v in list(REPORT['bodyAnims'].items()) + list(REPORT['faceAnims'].items()):
        if not v.get('ok'):
            REPORT['errors'].append('anim %s failed: %s' % (k, v.get('error', 'not ok')))
    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s errors=%d' % (REPORT['ok'], len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    if not os.path.isdir(EVID):
        os.makedirs(EVID)
    with open(os.path.join(EVID, 'import_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
