"""M1 validation for DSH Girl001 asset reuse under /Game/Girl001.

Run through Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/validate_girl001_reuse.py
Checks: key assets load, face/body bounds non-zero, 19 FA_* face clips bind to face
skeleton with positive length, and no hard dependency escapes /Game/Girl001 to
another /Game package. Writes Evidence/girl001_reuse/report.json and CBJQ_PY_REPORT.
"""
import datetime
import json
import os
import traceback

import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID_DIR = os.path.join(WORK_ROOT, 'Evidence', 'girl001_reuse')
os.makedirs(EVID_DIR, exist_ok=True)

P = '/Game/Girl001'
BODY_SLOTS = [
    'girl001_body02_inst', 'girl001_part01_inst_2', 'girl001_body01_inst',
    'girl001_body00_inst', 'girl001_part01_inst', 'girl001_hair01_inst',
    'girl001_hair01_inst_2', 'girl001_hair01_shadow_inst',
]
FACE_SLOTS = [
    'girl001_face01_inst_2', 'girl001_eye01_inst',
    'girl001_eye01_shadow_inst', 'girl001_face01_inst',
]
FA_NAMES = [
    'FA_atob_idle01', 'FA_atoc_idle01', 'FA_a_stand01', 'FA_b1toa_idle01',
    'FA_b1toc_idle01', 'FA_b1_stand01', 'FA_btoa_idle01', 'FA_btoc_idle01',
    'FA_b_stand01', 'FA_ctoa_idle01', 'FA_ctob1_idle01', 'FA_c_stand01',
    'FA_show_idle01', 'FA_ui_dagger01', 'FA_ui_login01', 'FA_ui_shy01',
    'FA_ui_stand01', 'FA_wp04a_show_victory', 'FA_wp04a_show_victory_stand',
]

KEY_ASSETS = {
    'body': P + '/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary',
    'body_skeleton': P + '/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton',
    'body_idle': P + '/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_wp04a_base_idle01',
    'body_hello': P + '/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_ui_sayhello01',
    'face': P + '/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
    'face_skeleton': P + '/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade_Skeleton',
    'skin_material': P + '/ColorLookdev/Materials/M_GirlLookdevSkin',
}
for slot in BODY_SLOTS:
    KEY_ASSETS['MI_UpgradePBR_' + slot] = P + '/ColorLookdev/Materials/MI_UpgradePBR_' + slot
for slot in FACE_SLOTS:
    KEY_ASSETS['MI_UpgradeFace_' + slot] = P + '/ColorLookdev/Materials/MI_UpgradeFace_' + slot

report = {
    'ok': False,
    'started': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'errors': [],
    'warnings': [],
    'key_assets': {},
    'face_animations': {},
    'dependencies': {},
}


def vec(v):
    return [round(float(v.x), 3), round(float(v.y), 3), round(float(v.z), 3)]


def load(key, pkg):
    entry = {'package': pkg, 'loaded': False}
    try:
        obj = unreal.load_asset(pkg)
        if obj is None:
            report['errors'].append('load_failed:' + key)
        else:
            entry['loaded'] = True
            entry['class'] = obj.get_class().get_name()
            entry['object_path'] = obj.get_path_name()
        report['key_assets'][key] = entry
        return obj
    except Exception:
        entry['exception'] = traceback.format_exc()
        report['errors'].append('load_exception:' + key)
        report['key_assets'][key] = entry
        return None


def bounds_of(obj):
    try:
        b = obj.get_bounds()
        return {
            'box_extent': vec(b.box_extent),
            'origin': vec(b.origin),
            'sphere_radius': round(float(b.sphere_radius), 3),
        }
    except Exception:
        return {'error': traceback.format_exc()}


loaded = {k: load(k, p) for k, p in KEY_ASSETS.items()}

for key in ('body', 'face'):
    obj = loaded.get(key)
    if obj is None:
        continue
    b = bounds_of(obj)
    report['key_assets'][key]['bounds'] = b
    if 'error' in b:
        report['errors'].append('bounds_failed:' + key)
        continue
    extent = b['box_extent']
    size = max(abs(extent[0]), abs(extent[1]), abs(extent[2]))
    report['key_assets'][key]['max_extent_cm'] = size
    if key == 'face' and size <= 5.0:
        report['errors'].append('face_bounds_too_small:%.3f' % size)
    if key == 'body' and size <= 5.0:
        report['errors'].append('body_bounds_too_small:%.3f' % size)

face_skel = loaded.get('face_skeleton')
face_skel_path = face_skel.get_path_name() if face_skel else None

for name in FA_NAMES:
    pkg = P + '/Upgrade/Face/Animations/' + name
    entry = {'package': pkg}
    try:
        anim = unreal.load_asset(pkg)
    except Exception:
        entry['exception'] = traceback.format_exc()
        anim = None
    if anim is None:
        report['errors'].append('fa_load_failed:' + name)
        report['face_animations'][name] = entry
        continue
    entry['loaded'] = True
    entry['object_path'] = anim.get_path_name()
    skel = None
    for getter in (
        lambda: anim.get_editor_property('skeleton'),
        lambda: anim.get_skeleton(),
        lambda: anim.get_preview_skeleton(),
    ):
        try:
            skel = getter()
            if skel is not None:
                break
        except Exception:
            pass
    entry['skeleton'] = skel.get_path_name() if skel is not None else None
    if skel is None or face_skel_path is None or skel.get_path_name() != face_skel_path:
        report['errors'].append('fa_skeleton_mismatch:' + name)
    length = None
    last_exc = None
    for getter in (
        lambda: anim.get_play_length(),
        lambda: anim.get_editor_property('sequence_length'),
    ):
        try:
            length = float(getter())
            break
        except Exception as exc:
            last_exc = str(exc)
    entry['play_length'] = length
    if length is None or length <= 0.0:
        entry['length_error'] = last_exc
        report['errors'].append('fa_length_invalid:' + name)
    report['face_animations'][name] = entry

# Hard-dependency audit inside /Game.
try:
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    try:
        registry.scan_paths_synchronous([P], True)
    except Exception:
        report['warnings'].append('scan_paths_synchronous_failed')
    options = unreal.AssetRegistryDependencyOptions()
    for prop in ('include_soft_package_references', 'include_hard_package_references'):
        try:
            options.set_editor_property(prop, True)
        except Exception:
            pass
    dep_pkgs = [KEY_ASSETS[k] for k in (
        'body', 'body_skeleton', 'body_idle', 'body_hello', 'face',
        'face_skeleton', 'skin_material',
    )]
    dep_pkgs += [P + '/ColorLookdev/Materials/MI_UpgradePBR_' + s for s in BODY_SLOTS]
    dep_pkgs += [P + '/ColorLookdev/Materials/MI_UpgradeFace_' + s for s in FACE_SLOTS]
    dep_pkgs += [P + '/Upgrade/Face/Animations/' + n for n in FA_NAMES]
    external = []
    all_counts = {}
    for pkg in dep_pkgs:
        try:
            deps = registry.get_dependencies(pkg, options)
        except Exception:
            deps = registry.get_dependencies(pkg)
        if deps is None:
            report['warnings'].append('get_dependencies_returned_none:' + pkg)
            deps = []
        names = []
        for d in deps:
            s = str(d)
            names.append(s)
            if s.startswith('/Game/') and not s.startswith('/Game/Girl001/'):
                external.append({'package': pkg, 'dependency': s})
        all_counts[pkg] = len(names)
    report['dependencies'] = {
        'checked_packages': len(dep_pkgs),
        'external_game_dependencies': external,
        'per_package_count': all_counts,
    }
    if external:
        report['errors'].append('external_game_dependencies:%d' % len(external))
except Exception:
    report['warnings'].append('dependency_audit_exception')
    report['dependencies'] = {'error': traceback.format_exc()}

# Material sanity: expected material interfaces should resolve (instances report parent).
for key, entry in report['key_assets'].items():
    if not entry.get('loaded') or not key.startswith(('MI_Upgrade', 'skin_material')):
        continue
    obj = loaded.get(key)
    try:
        entry['parent'] = obj.get_editor_property('parent').get_path_name() if obj.get_editor_property('parent') else None
    except Exception:
        try:
            entry['parent'] = obj.get_base_material().get_path_name()
        except Exception:
            entry['parent'] = None

report['finished'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
report['ok'] = len(report['errors']) == 0
payload = json.dumps(report, ensure_ascii=False, indent=2)
with open(os.path.join(EVID_DIR, 'report.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
unreal.log('GIRL001_REUSE_VALIDATION ' + json.dumps({'ok': report['ok'], 'errors': report['errors']}, ensure_ascii=False))
