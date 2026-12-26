# -*- coding: utf-8 -*-
"""Focused probe: bone names + morph target names for character_life inventory."""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_life')
os.makedirs(EVID, exist_ok=True)
MESHES = {
    'girl001': {'body': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
                'face': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade'},
    'girl002': {'body': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
                'face': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face'},
    'girl007': {'body': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
                'face': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face'},
    'enemy_mon005': {'body': '/Game/CBJQ/Enemies/mon005/mon005_skm/SkeletalMeshes/mon005_skm'},
    'enemy_mon001': {'body': '/Game/CBJQ/Enemies/mon001/mon001_body01_skm/SkeletalMeshes/mon001_body01_skm'},
    'enemy_boss002': {'body': '/Game/CBJQ/Enemies/boss002/boss002_body01_skm/SkeletalMeshes/boss002_body01_skm'},
}
out = {'ok': False, 'errors': [], 'meshes': {}}


def node_name(node):
    try:
        return str(node.get_editor_property('name'))
    except Exception:
        pass
    try:
        return str(node.get_editor_property('bone_name'))
    except Exception:
        pass
    try:
        v = getattr(node, 'name')
        return str(v() if callable(v) else v)
    except Exception:
        pass
    try:
        return str(node)
    except Exception:
        return ''


def dump(path):
    row = {'path': path}
    a = unreal.load_asset(path)
    if not a:
        row['error'] = 'load failed'
        return row
    try:
        row['morph_targets'] = [str(x) for x in a.get_all_morph_target_names()]
    except Exception as e:
        row['morph_error'] = str(e)
    sk = None
    for prop in ('skeleton', 'ref_skeleton'):
        try:
            sk = a.get_editor_property(prop)
            if sk:
                row['skeleton_prop'] = prop
                break
        except Exception:
            pass
    row['skeleton'] = sk.get_path_name() if sk else None
    if sk:
        try:
            bt = sk.get_editor_property('bone_tree')
            row['bone_tree_len'] = len(bt)
            if bt:
                first = bt[0]
                row['first_type'] = str(type(first))
                row['first_dir'] = [x for x in dir(first) if not x.startswith('_')][:120]
                row['first_str'] = str(first)[:300]
                for attr in ('name', 'bone_name', 'bone', 'export_name'):
                    try:
                        v = getattr(first, attr)
                        row['first_' + attr] = str(v() if callable(v) else v)
                    except Exception as e:
                        row['first_' + attr + '_err'] = str(e)
                    try:
                        v = first.get_editor_property(attr)
                        row['first_p_' + attr] = str(v)
                    except Exception as e:
                        pass
                try:
                    row['first_dict'] = {str(k): str(v) for k, v in first.to_dict().items()}
                except Exception as e:
                    row['first_dict_err'] = str(e)
                names = []
                for x in bt:
                    nm = ''
                    try:
                        dd = x.to_dict()
                        for kk in ('Name', 'name', 'BoneName', 'bone_name', 'Bone', 'bone'):
                            if kk in dd and dd[kk]:
                                nm = str(dd[kk]); break
                    except Exception:
                        pass
                    if not nm:
                        nm = node_name(x)
                    names.append(nm)
                row['bones'] = names
        except Exception as e:
            row['bone_tree_error'] = str(e)
            row['skeleton_dir'] = [x for x in dir(sk) if not x.startswith('_')][:150]
    return row


try:
    for g, mm in MESHES.items():
        out['meshes'][g] = {k: dump(p) for k, p in mm.items()}
    out['ok'] = True
except Exception:
    out['errors'].append(traceback.format_exc())
with open(os.path.join(EVID, 'probe_bones.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
unreal.log('CBJQ_BONES_PROBE ok=%s' % out['ok'])
try:
    unreal.SystemLibrary.quit_editor()
except Exception:
    pass
