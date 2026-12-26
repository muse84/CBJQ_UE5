# -*- coding: utf-8 -*-
"""Rollback character materials to the pre-pass state (HEAD 065f0ad parents + params).

Reads Evidence/m6/character_materials/before_mi_state.json (captured from probe_before.json,
21 runtime MIs) and restores each MI's parent material and its texture/scalar/vector parameters.
Run inside UnrealEditor-Cmd:
    -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/rollback_character_materials.py, quit"
Generated assets under /Game/CBJQ/Characters are left in place (unused after rollback).
"""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
STATE = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'before_mi_state.json')
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
REPORT = {'ok': False, 'errors': [], 'restored': []}


def clean(p):
    return str(p).split('.')[0] if p else p


def run():
    try:
        state = json.load(open(STATE, encoding='utf-8-sig'))
        for path, st in state.items():
            mi = unreal.load_asset(path)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + path)
                continue
            parent = unreal.load_asset(clean(st['parent']))
            if parent is None:
                REPORT['errors'].append('parent missing for %s: %s' % (path, st['parent']))
                continue
            mel.set_material_instance_parent(mi, parent)
            for k, v in (st.get('textures') or {}).items():
                tex = unreal.load_asset(clean(v))
                if tex is None:
                    REPORT['errors'].append('%s texture missing %s' % (path, v))
                    continue
                mel.set_material_instance_texture_parameter_value(mi, k, tex)
            for k, v in (st.get('scalars') or {}).items():
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
            for k, v in (st.get('vectors') or {}).items():
                vals = list(v) + [1.0] * (4 - len(v))
                mel.set_material_instance_vector_parameter_value(
                    mi, k, unreal.LinearColor(float(vals[0]), float(vals[1]), float(vals[2]), float(vals[3])))
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi, False)
            REPORT['restored'].append({'mi': path, 'parent': clean(st['parent'])})
    except Exception:
        REPORT['errors'].append(traceback.format_exc())
    REPORT['ok'] = not REPORT['errors']
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(os.path.join(os.path.dirname(STATE), 'rollback_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    unreal.log('CBJQ_CHARMAT_ROLLBACK ok=%s restored=%d errors=%d' % (REPORT['ok'], len(REPORT['restored']), len(REPORT['errors'])))


if __name__ == '__main__':
    run()
