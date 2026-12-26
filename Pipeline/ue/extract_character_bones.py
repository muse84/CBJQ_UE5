# -*- coding: utf-8 -*-
"""Extract bone-name tables from skeleton .uasset string tables (no UE launch needed).

UE Python exposes BoneNode as an opaque struct in 5.9; this script reads the ASCII FName
strings stored in each skeleton asset and filters likely bone names. It also records
morph-target names confirmed empty via probe_bones.json.
"""
import json
import os
import re

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
CONTENT = os.path.join(ROOT, 'CBJQ', 'Content')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_life')
os.makedirs(EVID, exist_ok=True)

SKELETONS = {
    'girl001_body': r'Girl001\Library\girl001_anim_library\SkeletalMeshes\Girl001AnimLibrary_Skeleton.uasset',
    'girl001_face': r'Girl001\Upgrade\Face\girl001_face01_skm\SkeletalMeshes\Girl001FaceUpgrade_Skeleton.uasset',
    'girl002_body': r'CBJQ\Operators\girl002\Meshes\girl002_Body_Skeleton.uasset',
    'girl002_face': r'CBJQ\Operators\girl002\Meshes\girl002_Face_Skeleton.uasset',
    'girl007_body': r'CBJQ\Operators\girl007\Meshes\girl007_Body_Skeleton.uasset',
    'girl007_face': r'CBJQ\Operators\girl007\Meshes\girl007_Face_Skeleton.uasset',
    'enemy_mon005': r'CBJQ\Enemies\mon005\mon005_skm\SkeletalMeshes\mon005_skm_Skeleton.uasset',
    'enemy_mon001': r'CBJQ\Enemies\mon001\mon001_body01_skm\SkeletalMeshes\mon001_body01_skm_Skeleton.uasset',
    'enemy_boss002': r'CBJQ\Enemies\boss002\boss002_body01_skm\SkeletalMeshes\boss002_body01_skm_Skeleton.uasset',
}

body_re = re.compile(r'^(Bip001|root|Root|Boss_|mon_|Weapon_|R_gun_|Spine_Aim|L_|R_|Bone_|Bone\d|BoneTree|EyeBrow|EyeJoint|IrisJoint|PupilJoint|JawJoint|LipJoint|lowerLid|upperLid|lowerLip|upperLip|Tongue|lowerTeeth|upperTeeth|Bone_face)', re.I)
noise = set(('BoneTree', 'BoneNode', 'EBoneTranslationRetargetingMode', 'EBoneTranslationRetargetingMode::Animation', 'TranslationRetargetingMode', 'ArrayProperty', 'ByteProperty', 'None'))

probe = json.load(open(os.path.join(EVID, 'probe_bones.json'), encoding='utf-8'))
out = {'ok': True, 'note': 'Bone names extracted from skeleton .uasset FName strings; counts from probe_bones.json bone_tree/tree length.', 'skeletons': {}}
for key, rel in SKELETONS.items():
    path = os.path.join(CONTENT, rel)
    b = open(path, 'rb').read()
    strings = sorted(set(x.decode('ascii', 'ignore') for x in re.findall(rb'[\x20-\x7e]{3,64}', b)))
    names = [s for s in strings if body_re.search(s) and s not in noise and not any(z in s for z in ('/Script', '/Game', 'Package', 'Default__'))]
    # keep names that look like identifiers (allow dash, dot, underscore)
    names = [s for s in names if re.match(r'^[A-Za-z_][A-Za-z0-9_\-\.]*$', s)]
    g = key.split('_')[0] if key.startswith('girl') else key
    mesh_key = key.replace('_body', '').replace('_face', '')
    kind = 'body' if key.endswith('_body') or key.startswith('enemy_') else 'face'
    group = key.replace('_body', '').replace('_face', '')
    if key.startswith('enemy_'):
        group = key
        kind = 'body'
    pb = (probe.get('meshes', {}).get(group, {}) or {}).get(kind, {})
    out['skeletons'][key] = {
        'asset': os.path.join('CBJQ', 'Content', rel).replace('\\', '/'),
        'bone_count_from_probe': pb.get('bone_tree_len', pb.get('bone_count')),
        'morph_targets': pb.get('morph_targets', []),
        'bones': names,
    }
    out['skeletons'][key]['key_bones'] = [n for n in names if re.search(r'Spine|Neck|Head|Pelvis|Root|Clavicle|UpperArm|Forearm|Hand|Thigh|Calf|Foot|Lid|Eye|Jaw|Lip|Brow|Boss_|root', n, re.I)]

with open(os.path.join(EVID, 'probe_bones_names.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print('wrote probe_bones_names.json')
for k, v in out['skeletons'].items():
    print(k, 'count', v['bone_count_from_probe'], 'names', len(v['bones']), 'morphs', len(v['morph_targets']), 'lids', len([n for n in v['bones'] if 'Lid' in n]))
