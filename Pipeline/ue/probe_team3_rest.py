"""Probe reference-pose Head transforms for the three team bodies.

Used to derive each character's REST_Q_CONJ (head rest quaternion conjugate)
instead of reusing girl001's constant. Run with Pipeline/run_ue.ps1.
"""
import json
import os
import traceback

import unreal

OUT = os.path.join(os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5'),
                   'Evidence', 'team3_faces', 'rest_probe.json')

BODIES = {
    'girl001': {
        'mesh': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
        'skel': '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton',
    },
    'girl002': {
        'mesh': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body',
        'skel': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Body_Skeleton',
    },
    'girl007': {
        'mesh': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body',
        'skel': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Body_Skeleton',
    },
}

report = {'ok': False, 'errors': [], 'characters': {}, 'docs': {}}
report['docs']['relative_transform_space'] = [
    x for x in dir(unreal.RelativeTransformSpace) if x.startswith('RTS')
]
try:
    report['docs']['anim_pose_spaces'] = [
        x for x in dir(unreal.AnimPoseSpaces) if not x.startswith('_')
    ]
except Exception as exc:
    report['docs']['anim_pose_spaces'] = repr(exc)


def qdict(q):
    return [round(float(q.x), 9), round(float(q.y), 9),
            round(float(q.z), 9), round(float(q.w), 9)]


def tdict(t):
    q = qdict(t.rotation)
    loc = t.translation
    return {
        'quat_xyzw': q,
        'conj_xyzw': [-q[0], -q[1], -q[2], q[3]],
        'translation': [round(float(loc.x), 4), round(float(loc.y), 4), round(float(loc.z), 4)],
        'scale': [round(float(t.scale3d.x), 6), round(float(t.scale3d.y), 6), round(float(t.scale3d.z), 6)],
    }


def main():
    spaces = []
    for n in [x for x in dir(unreal.AnimPoseSpaces) if not x.startswith('_')]:
        try:
            spaces.append((n, getattr(unreal.AnimPoseSpaces, n)))
        except Exception:
            pass
    for name, paths in BODIES.items():
        rec = {'mesh': paths['mesh'], 'skel': paths['skel']}
        skm = unreal.load_asset(paths['mesh'])
        skel = unreal.load_asset(paths['skel'])
        rec['meshLoaded'] = skm is not None
        rec['skelLoaded'] = skel is not None
        if skel is None:
            report['errors'].append(name + ': skeleton not loadable')
            report['characters'][name] = rec
            continue
        rp = skel.get_reference_pose()
        rec['hasBone'] = {}
        for b in ('Bip001-Head', 'Bip001', 'Bip001-Pelvis', 'pelvis', 'root'):
            try:
                rec['hasBone'][b] = bool(rp.get_bone_pose(b))
            except Exception as exc:
                rec['hasBone'][b] = repr(exc)[:160]
        cand = {}
        for label, space in spaces:
            try:
                t = rp.get_bone_pose('Bip001-Head', space)
                cand[label] = tdict(t)
            except Exception as exc:
                cand[label] = 'ERR ' + repr(exc)
        try:
            cand['default'] = tdict(rp.get_bone_pose('Bip001-Head'))
        except Exception as exc:
            cand['default'] = 'ERR ' + repr(exc)
        rec['headRefPose'] = cand
        # Manually accumulate local reference rotations from root to Head.
        try:
            chain = []
            cur = 'Bip001-Head'
            for _ in range(64):
                if not cur:
                    break
                chain.append(cur)
                parent = skm.get_bone_parent(cur)
                if not parent or parent == cur:
                    break
                cur = str(parent)
            chain.reverse()
            q = unreal.Quat(0.0, 0.0, 0.0, 1.0)
            loc = unreal.Vector(0.0, 0.0, 0.0)
            steps = []
            for bn in chain:
                t = rp.get_bone_pose(bn)
                q = q * t.rotation
                q = q.normalized()
                loc = loc + q.rotate_vector(t.translation)
                steps.append({'bone': bn, 'localQ': qdict(t.rotation), 'localT': [round(float(t.translation.x), 4), round(float(t.translation.y), 4), round(float(t.translation.z), 4)]})
            rec['manualChain'] = {
                'chain': chain,
                'steps': steps,
                'worldQ': qdict(q),
                'worldQConj': [-float(q.x), -float(q.y), -float(q.z), float(q.w)],
                'translation': [round(float(loc.x), 4), round(float(loc.y), 4), round(float(loc.z), 4)],
            }
        except Exception as exc:
            rec['manualChainError'] = traceback.format_exc()
        try:
            rec['boneNamesHead'] = [b for b in rp.get_bone_names() if 'Head' in b or 'head' in b][:20]
        except Exception as exc:
            rec['boneNamesHeadErr'] = repr(exc)
        report['characters'][name] = rec
    report['ok'] = not report['errors']


try:
    main()
except Exception:
    report['errors'].append(traceback.format_exc())
finally:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    env_report = os.environ.get('CBJQ_PY_REPORT')
    if env_report:
        os.makedirs(os.path.dirname(env_report), exist_ok=True)
        with open(env_report, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    unreal.log('TEAM3_REST_PROBE ok=%s' % report['ok'])
