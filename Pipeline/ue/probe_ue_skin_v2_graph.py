# -*- coding: utf-8 -*-
"""UE skin v2 investigation probe: dump M_Char_Skin_CWeak graph wiring + SubsurfaceProfile fields.

Writes Evidence/quality/2026-12-31-ue-skin-v2/skin_graph_probe.json
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-ue-skin-v2')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'skin_graph_probe.json')
MEL = unreal.MaterialEditingLibrary
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': []}


def log(m):
    unreal.log('CBJQ_PROBE_SKINV2 ' + str(m))


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def val(v):
    if isinstance(v, unreal.Object):
        return pn(v)
    if hasattr(v, 'r') and hasattr(v, 'g') and hasattr(v, 'b'):
        try:
            return [round(float(v.r), 4), round(float(v.g), 4), round(float(v.b), 4)]
        except Exception:
            pass
    if isinstance(v, (list, tuple)):
        return [val(x) for x in v]
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    return str(v)


def describe_expr(e):
    row = {'class': e.get_class().get_name(), 'name': e.get_name()}
    for prop in ('parameter_name', 'default_value', 'sampler_type', 'texture', 'const_a', 'const_b',
                 'const_r', 'const_g', 'const_b', 'coordinate_index', 'parameter_association',
                 'preview', 'desc', 'text', 'group', 'sort_priority', 'input_name', 'source_output_name'):
        try:
            v = e.get_editor_property(prop)
            row[prop] = val(v)
        except Exception:
            pass
    try:
        row['position'] = str(e.get_editor_property('material_expression_editor_x')) + ',' + str(e.get_editor_property('material_expression_editor_y'))
    except Exception:
        pass
    return row


def main():
    mat = unreal.load_asset('/Game/CBJQ/RealismPilot/SkinC/M_Char_Skin_CWeak')
    REPORT['material_loaded'] = bool(mat)
    if not mat:
        REPORT['errors'].append('material not found')
        return
    REPORT['material_class'] = mat.get_class().get_name()
    props = {}
    for p in ('shading_model', 'blend_mode', 'two_sided', 'subsurface_profile', 'material_domain',
              'use_material_attributes', 'translucency_lighting_mode', 'fully_rough', 'is_thin_surface',
              'opacity_mask_clip_value', 'dithered_lod_transition', 'allow_negative_emissive_color',
              'refraction_method', 'used_with_skeletal_mesh'):
        try:
            v = mat.get_editor_property(p)
            props[p] = pn(v) if 'subsurface_profile' in p else str(v)
        except Exception as e:
            props[p] = 'ERR:%s' % e
    REPORT['material_props'] = props
    try:
        st = MEL.get_statistics(mat)
        st_row = {}
        for k in ('num_vertex_shader_instructions', 'num_pixel_shader_instructions', 'num_samplers', 'num_texture_samples', 'num_vertex_texture_samples', 'num_virtual_texture_samples'):
            try:
                st_row[k] = val(st.get_editor_property(k))
            except Exception:
                pass
        REPORT['statistics'] = st_row
    except Exception as e:
        REPORT['statistics_err'] = repr(e)
    try:
        REPORT['error_expressions'] = [describe_expr(x) for x in MEL.get_material_error_expressions(mat)]
    except Exception as e:
        REPORT['error_expressions_err'] = repr(e)
    try:
        REPORT['material_used_textures'] = [pn(t) for t in MEL.get_material_used_textures(mat)]
    except Exception as e:
        REPORT['material_used_textures_err'] = repr(e)

    # all expressions
    all_e = list(MEL.get_material_expressions(mat))
    exprs = {}
    exp_list = []
    for i, e in enumerate(all_e):
        row = describe_expr(e)
        row['id'] = i
        exprs[e.get_name()] = row
        exp_list.append(row)
    REPORT['num_expressions'] = len(all_e)
    REPORT['expressions'] = exp_list

    # property root nodes + output names
    prop_map = {
        'BASE_COLOR': unreal.MaterialProperty.MP_BASE_COLOR,
        'ROUGHNESS': unreal.MaterialProperty.MP_ROUGHNESS,
        'NORMAL': unreal.MaterialProperty.MP_NORMAL,
        'SUBSURFACE_COLOR': unreal.MaterialProperty.MP_SUBSURFACE_COLOR,
        'SPECULAR': unreal.MaterialProperty.MP_SPECULAR,
        'METALLIC': unreal.MaterialProperty.MP_METALLIC,
        'EMISSIVE_COLOR': unreal.MaterialProperty.MP_EMISSIVE_COLOR,
        'OPACITY': unreal.MaterialProperty.MP_OPACITY,
        'OPACITY_MASK': unreal.MaterialProperty.MP_OPACITY_MASK,
        'AMBIENT_OCCLUSION': unreal.MaterialProperty.MP_AMBIENT_OCCLUSION,
    }
    roots = {}
    for pname, pv in prop_map.items():
        try:
            node = MEL.get_material_property_input_node(mat, pv)
            if not node:
                roots[pname] = None
                continue
            out_name = None
            try:
                out_name = str(MEL.get_material_property_input_node_output_name(mat, pv))
            except Exception:
                pass
            roots[pname] = {'name': node.get_name(), 'class': node.get_class().get_name(),
                            'output_name': out_name, 'desc': describe_expr(node)}
        except Exception as e:
            roots[pname] = 'ERR:%r' % e
    REPORT['property_roots'] = roots

    # Build full graph: use MEL.get_input_node_output_names_for_material_expression / get_inputs_for_material_expression
    nodes = {}
    for e in all_e:
        nm = e.get_name()
        node = {'class': e.get_class().get_name(), 'desc': describe_expr(e), 'inputs': {}}
        for arity in ((e,), (mat, e)):
            try:
                in_names = [str(x) for x in MEL.get_material_expression_input_names(*arity)]
                if in_names or arity == (e,):
                    break
            except Exception as ex:
                node['input_names_err'] = repr(ex)
                in_names = []
        node['input_names'] = in_names
        for inp in in_names:
            src = None
            errs = []
            for call in ((mat, e, inp), (e, inp), (mat, e), (e,)):
                try:
                    src = list(MEL.get_inputs_for_material_expression(*call))
                    break
                except Exception as ex:
                    errs.append(repr(ex))
            if src is None:
                node['inputs'][inp] = 'ERR:' + ' / '.join(errs[:2])
            else:
                node['inputs'][inp] = [
                    {'name': s.get_name(), 'class': s.get_class().get_name()} for s in src if s
                ]
        nodes[nm] = node
    REPORT['nodes'] = nodes
    # parameter nodes summary
    params = []
    for e in all_e:
        cn = e.get_class().get_name()
        if 'Parameter' in cn:
            d = describe_expr(e)
            d['id'] = e.get_name()
            params.append(d)
    REPORT['parameter_nodes'] = params
    # parameters not referenced by any node input
    used = set()
    for nm, node in nodes.items():
        for inp, srcs in node['inputs'].items():
            if isinstance(srcs, list):
                for s in srcs:
                    used.add(s['name'])
    unreferenced = [p['name'] for p in params
                    if isinstance(p.get('parameter_name'), str) and p['parameter_name'] not in used]
    # note: parameter connections use expression name, check either
    unreferenced_by_expr = [p['name'] for p in params if p['name'] not in used]
    REPORT['params_not_used_as_input'] = unreferenced_by_expr
    REPORT['params_detail'] = [{'expr': p['name'], 'class': p['class'], 'param': p.get('parameter_name'),
                                'default': p.get('default_value'), 'texture': p.get('texture'),
                                'associated': p.get('parameter_association')} for p in params]
    # reachable set from property roots
    reach = set()

    def walk(nm):
        if nm in reach or nm not in nodes:
            return
        reach.add(nm)
        for inp, srcs in nodes[nm]['inputs'].items():
            if isinstance(srcs, list):
                for s in srcs:
                    walk(s['name'])
    for pname, r in roots.items():
        if isinstance(r, dict):
            walk(r['name'])
    REPORT['reachable_from_outputs'] = sorted(reach)
    REPORT['unreachable_nodes'] = sorted(set(nodes.keys()) - reach)

    # SubsurfaceProfile assets
    sps = {}
    for path in ('/Game/CBJQ/RealismPilot/SkinC/SP_Char_Skin_CWeak',
                 '/Game/CBJQ/RealismPilot/SkinC/SP_Char_Skin_CStrong',
                 '/Game/CBJQ/Characters/Materials/SP_Char_Skin'):
        row = {'path': path, 'loaded': False}
        try:
            a = unreal.load_asset(path)
        except Exception as e:
            row['error'] = repr(e)
            sps[path] = row
            continue
        if not a:
            row['error'] = 'not_found'
            sps[path] = row
            continue
        row['loaded'] = True
        row['class'] = a.get_class().get_name()
        for p in ('settings', 'profile_id', 'legacy_profile'):
            try:
                v = a.get_editor_property(p)
                row[p] = val(v) if p != 'settings' else str(v)
            except Exception as e:
                row[p] = 'ERR:%s' % e
        try:
            s = a.get_editor_property('settings')
            struct_row = {}
            for f in ('mean_free_path_distance', 'mean_free_path_color', 'world_unit_scale',
                      'enable_burley_scattering', 'scattering_distribution', 'boundary_color_bleed',
                      'temporal_aa_samples', 'screen_space_samples', 'transmission_tint', 'dual_kawase_blur',
                      'dual_kawase_blur_levels', 'boundary_color_bleed_levels'):
                try:
                    struct_row[f] = val(s.get_editor_property(f))
                except Exception:
                    pass
            # brute force all struct fields via dir
            extra = {}
            for f in dir(s):
                if f.startswith('_'):
                    continue
                if f in struct_row:
                    continue
                try:
                    v = s.get_editor_property(f)
                    if isinstance(v, (int, float, bool, str)):
                        extra[f] = v
                    elif hasattr(v, 'r'):
                        extra[f] = val(v)
                except Exception:
                    pass
            row['settings_fields'] = struct_row
            row['settings_scalars'] = extra
        except Exception as e:
            row['settings_fields_err'] = repr(e)
        sps[path] = row
        log('SP %s %s' % (path, row))
    REPORT['subsurface_profiles'] = sps

    # MI effective values for the 3 slots
    mis = {}
    for name in ('MI_UpgradeFace_girl001_face01_inst',
                 'MI_UpgradeFace_girl001_face01_inst_2',
                 'MI_UpgradePBR_girl001_body00_inst'):
        path = '/Game/CBJQ/RealismPilot/SkinC/weak/' + name
        row = {'path': path}
        try:
            a = unreal.load_asset(path)
            row['loaded'] = bool(a)
            if a:
                row['parent'] = pn(a.get_editor_property('parent'))
                row['scalars'] = {str(n): round(float(MEL.get_material_instance_scalar_parameter_value(a, n)), 4)
                                  for n in MEL.get_scalar_parameter_names(a)}
                row['textures'] = {str(n): pn(MEL.get_material_instance_texture_parameter_value(a, n))
                                   for n in MEL.get_texture_parameter_names(a)}
                row['scalar_overrides'] = [str(x.get_editor_property('parameter_info').get_editor_property('name'))
                                           for x in a.get_editor_property('scalar_parameter_values')]
                parent = unreal.load_asset(row['parent'].split('.')[0]) if row['parent'] else None
                if parent:
                    row['parent_scalars'] = {str(n): round(float(MEL.get_material_default_scalar_parameter_value(parent, n)), 4)
                                             for n in MEL.get_scalar_parameter_names(a)}
        except Exception as e:
            row['error'] = repr(e)
        mis[name] = row
    REPORT['mis'] = mis
    REPORT['ok'] = len(REPORT['errors']) == 0


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    rep = os.environ.get('CBJQ_PY_REPORT')
    if rep:
        with open(rep, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'], 'out': OUT}, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
