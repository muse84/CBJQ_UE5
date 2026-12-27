# -*- coding: utf-8 -*-
"""Rollback outfit material V3 using before_state.json (restore parent + params)."""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_outfit_v3')
STATE = os.path.join(EVID, 'before_state.json')
REPORT_PATH = os.path.join(EVID, 'rollback_report.json')
REPORT = {'ok': False, 'errors': [], 'restored': 0, 'mis': {}}
mel = unreal.MaterialEditingLibrary


def run():
    try:
        with open(STATE, 'r', encoding='utf-8-sig') as f:
            state = json.load(f)['mis']
        for path, row in state.items():
            mi = unreal.load_asset(path)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + path)
                continue
            parent = unreal.load_asset(row['parent']) if row.get('parent') else None
            if parent is None:
                REPORT['errors'].append('parent missing for %s: %s' % (path, row.get('parent')))
                continue
            try:
                if hasattr(mel, 'clear_material_instance_parameter_values'):
                    mel.clear_material_instance_parameter_values(mi)
            except Exception:
                pass
            mel.set_material_instance_parent(mi, parent)
            for k, v in (row.get('textures') or {}).items():
                if v:
                    t = unreal.load_asset(v)
                    if t:
                        mel.set_material_instance_texture_parameter_value(mi, k, t)
            for k, v in (row.get('scalars') or {}).items():
                try:
                    mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
                except Exception:
                    pass
            for k, v in (row.get('vectors') or {}).items():
                try:
                    mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
                except Exception:
                    pass
            mel.update_material_instance(mi)
            try:
                unreal.EditorLoadingAndSavingUtils.save_packages([mi.get_outermost()], False)
            except Exception:
                unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
            REPORT['restored'] += 1
            REPORT['mis'][path] = parent.get_path_name()
    except Exception:
        REPORT['errors'].append(traceback.format_exc())
    REPORT['ok'] = not REPORT['errors']
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    unreal.log('CBJQ_OUTFIT_V3_ROLLBACK ok=%s restored=%d errors=%d' % (REPORT['ok'], REPORT['restored'], len(REPORT['errors'])))


if __name__ == '__main__':
    run()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
