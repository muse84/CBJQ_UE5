# -*- coding: utf-8 -*-
"""Inventory skeletons, morph targets, animations and outfit material slots for character_life.

Run inside UnrealEditor-Cmd:
    UnrealEditor-Cmd.exe CBJQ.uproject -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/probe_character_life.py"
Writes Evidence/m6/character_life/probe_life.json.
"""
import datetime
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_life')
os.makedirs(EVID, exist_ok=True)

MESHES = {
    'girl001': {
        'body': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
        'face': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
    },
    'girl002': {
        'body': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
        'face': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face',
    },
    'girl007': {
        'body': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
        'face': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face',
    },
    'enemy_mon005': {'body': '/Game/CBJQ/Enemies/mon005/mon005_skm/SkeletalMeshes/mon005_skm'},
    'enemy_mon001': {'body': '/Game/CBJQ/Enemies/mon001/mon001_body01_skm/SkeletalMeshes/mon001_body01_skm'},
    'enemy_boss002': {'body': '/Game/CBJQ/Enemies/boss002/boss002_body01_skm/SkeletalMeshes/boss002_body01_skm'},
}

ANIM_DIRS = [
    '/Game/Girl001/Library/girl001_anim_library',
    '/Game/Girl001/Upgrade/Face/Animations',
    '/Game/CBJQ/Operators/girl001/Animations',
    '/Game/CBJQ/Operators/girl002/Animations',
    '/Game/CBJQ/Operators/girl007/Animations',
]

out = {'ok': False, 'errors': [], 'time': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
       'meshes': {}, 'animations': {}, 'api': {}}


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def pget(obj, name, default=None):
    for n in (name, name.lower()):
        try:
            return obj.get_editor_property(n)
        except Exception:
            pass
    return default


def names_of(obj):
    if obj is None:
        return []
    if isinstance(obj, (list, tuple)):
        res = []
        for x in obj:
            res.append(names_of(x))
        return res
    for attr in ('bone_name', 'name'):
        try:
            v = obj.get_editor_property(attr)
            if v:
                return str(v)
        except Exception:
            pass
    try:
        return str(obj.get_name())
    except Exception:
        return str(obj)


def dump_mesh(path):
    row = {'path': path, 'loaded': False}
    a = unreal.load_asset(path)
    if a is None:
        row['error'] = 'load failed'
        return row
    row['loaded'] = True
    row['class'] = a.get_class().get_name()
    # material slots
    mats = []
    try:
        for m in a.get_editor_property('materials'):
            slot = str(pget(m, 'material_slot_name', ''))
            iface = pget(m, 'material_interface')
            mats.append({'slot': slot, 'material': pn(iface)})
    except Exception as e:
        row['materials_error'] = str(e)
    row['materials'] = mats
    # morph targets: try multiple API spellings
    morph = None
    for prop in ('morph_targets', 'morph_target_set'):
        try:
            v = a.get_editor_property(prop)
            if v is not None:
                morph = names_of(v)
                row['morph_prop'] = prop
                break
        except Exception as e:
            row['morph_err_' + prop] = str(e)
    row['morph_targets'] = morph if morph is not None else []
    # skeleton
    sk = None
    for prop in ('skeleton', 'ref_skeleton', 'skeletal_mesh_skeleton'):
        try:
            v = a.get_editor_property(prop)
            if v is not None:
                sk = v
                row['skeleton_prop'] = prop
                break
        except Exception:
            pass
    row['skeleton'] = pn(sk)
    bones = []
    if sk is not None:
        for prop in ('bone_tree', 'bone_nodes', 'bones'):
            try:
                v = sk.get_editor_property(prop)
                if v:
                    bones = names_of(v)
                    row['bone_prop'] = prop
                    break
            except Exception as e:
                row['bone_err_' + prop] = str(e)
        if not bones:
            try:
                row['skeleton_dir_bone'] = [n for n in dir(sk) if 'bone' in n.lower() or 'name' in n.lower()]
            except Exception:
                pass
    row['bones'] = bones
    row['bone_count'] = len(bones)
    try:
        row['mesh_api'] = [n for n in dir(a) if any(k in n.lower() for k in ('morph', 'bone', 'skeleton', 'material'))]
    except Exception:
        pass
    return row


def anim_row(path, ad=None):
    row = {'path': path, 'loaded': False}
    if ad is not None:
        try:
            row['class'] = str(ad.asset_class_path.asset_name)
        except Exception:
            pass
    a = unreal.load_asset(path)
    if a is None:
        row['error'] = 'load failed'
        return row
    row['loaded'] = True
    row['class'] = a.get_class().get_name()
    for prop in ('sequence_length', 'loop', 'b_loop', 'rate_scale', 'num_frames', 'number_of_sampled_frames'):
        try:
            v = a.get_editor_property(prop)
            row[prop] = round(float(v), 4) if isinstance(v, (int, float)) else str(v)
        except Exception:
            pass
    try:
        row['skeleton'] = pn(a.get_editor_property('skeleton'))
    except Exception:
        pass
    try:
        row['api'] = [n for n in dir(a) if any(k in n.lower() for k in ('length', 'loop', 'frame', 'bone', 'track', 'skeleton'))]
    except Exception:
        pass
    return row


try:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for d in ANIM_DIRS:
        try:
            reg.scan_paths_synchronous([d], True)
        except Exception:
            pass

    for group, mm in MESHES.items():
        out['meshes'][group] = {}
        for kind, path in mm.items():
            out['meshes'][group][kind] = dump_mesh(path)

    seen = set()
    for d in ANIM_DIRS:
        try:
            assets = reg.get_assets_by_path(d, True)
        except Exception as e:
            out['errors'].append('registry %s: %s' % (d, e))
            continue
        for ad in assets:
            cls = ''
            try:
                cls = str(ad.asset_class_path.asset_name)
            except Exception:
                pass
            if cls not in ('AnimSequence', 'AnimMontage', 'AnimBlueprint', 'BlendSpace', 'BlendSpace1D'):
                continue
            path = str(ad.package_name)
            if path in seen:
                continue
            seen.add(path)
            out['animations'][path] = anim_row(path, ad)

    # API facts for later scripts
    for k in ('Skeleton', 'SkeletalMesh', 'MorphTarget', 'AnimSequence', 'SkeletalMeshComponent'):
        cls = getattr(unreal, k, None)
        out['api'][k] = [n for n in dir(cls) if not n.startswith('_')] if cls else None
    out['ok'] = len(out['errors']) == 0
except Exception:
    out['errors'].append(traceback.format_exc())

payload = json.dumps(out, ensure_ascii=False, indent=2)
with open(os.path.join(EVID, 'probe_life.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
unreal.log('CBJQ_LIFE_PROBE ok=%s meshes=%d anims=%d' % (out['ok'], len(out['meshes']), len(out['animations'])))
