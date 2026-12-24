"""Enable skeletal-mesh usage on DSH Girl001 parent materials after import.

Run once through Pipeline/run_ue.ps1. Sets used_with_skeletal_mesh=True on the
base Material assets under /Game/Girl001/ColorLookdev/Materials, saves them, and
reports before/after. This is required because MIs on a parent without the usage
flag fall back to the engine default material in game/capture.
"""
import datetime
import json
import os
import traceback

import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID_DIR = os.path.join(WORK_ROOT, 'Evidence', 'girl001_reuse')
os.makedirs(EVID_DIR, exist_ok=True)
MAT_PATH = '/Game/Girl001/ColorLookdev/Materials'

report = {
    'ok': False,
    'started': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'errors': [],
    'materials': {},
}
try:
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    try:
        registry.scan_paths_synchronous([MAT_PATH], True)
    except Exception:
        pass
    assets = registry.get_assets_by_path(MAT_PATH, True)
    if not assets:
        raise RuntimeError('no assets found under ' + MAT_PATH)
    for ad in assets:
        pkg = str(ad.package_name)
        obj = unreal.load_asset(pkg)
        if obj is None:
            report['errors'].append('load_failed:' + pkg)
            continue
        cls = obj.get_class().get_name()
        if not isinstance(obj, unreal.Material):
            report['materials'][pkg] = {'class': cls, 'skipped': True}
            continue
        try:
            before = bool(obj.get_editor_property('used_with_skeletal_mesh'))
            if not before:
                obj.set_editor_property('used_with_skeletal_mesh', True)
            after = bool(obj.get_editor_property('used_with_skeletal_mesh'))
            saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(obj, False))
            report['materials'][pkg] = {
                'class': cls, 'before': before, 'after': after, 'saved': saved,
            }
            if not after:
                report['errors'].append('flag_not_set:' + pkg)
            if not saved:
                report['errors'].append('save_failed:' + pkg)
        except Exception:
            report['errors'].append('exception:' + pkg)
            report['materials'][pkg] = {'class': cls, 'exception': traceback.format_exc()}
    report['base_material_count'] = sum(1 for v in report['materials'].values() if not v.get('skipped'))
except Exception:
    report['errors'].append('fatal')
    report['fatal'] = traceback.format_exc()

report['ok'] = len(report['errors']) == 0
report['finished'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
payload = json.dumps(report, ensure_ascii=False, indent=2)
with open(os.path.join(EVID_DIR, 'material_usage_fix_report.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
