# -*- coding: utf-8 -*-
"""Outfit material V3: Cloth shading model for fabric MIs, true metal for metal MIs, leather untouched.

Run inside UnrealEditor-Cmd:
  UnrealEditor-Cmd.exe CBJQ.uproject -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/character_outfit_v3_materials.py" ...
Before running: python Pipeline/ue/make_outfit_v3_textures.py
Capture before_state.json once; rollback via Pipeline/ue/rollback_character_outfit_v3.py.
"""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_outfit_v3')
DERIVED = os.path.join(EVID, 'derived_src')
STATE = os.path.join(EVID, 'before_state.json')
REPORT_PATH = os.path.join(EVID, 'apply_report.json')
BASE = '/Game/CBJQ/Characters'
MAT_DIR = BASE + '/Materials'
DEFAULTS_DIR = '/Game/CBJQ/Generated/Materials/Defaults'
SHARED_DERIVED = BASE + '/Shared/Derived'
GIRLS = ('girl001', 'girl002', 'girl007')
DIRS = {
    'girl001': '/Game/Girl001/ColorLookdev/Materials',
    'girl002': '/Game/CBJQ/Operators/Materials',
    'girl007': '/Game/CBJQ/Operators/Materials',
}
CLOTH_MIS = {
    'girl001': ['MI_UpgradePBR_girl001_body01_inst', 'MI_UpgradePBR_girl001_body02_inst'],
    'girl002': ['MI_girl002_body01_inst', 'MI_girl002_body02_inst', 'MI_girl002_body03_inst'],
    'girl007': ['MI_girl007_body01_inst', 'MI_girl007_body02_inst'],
}
METAL_MIS = {
    'girl002': ['MI_girl002_body01_metal_inst'],
    'girl007': ['MI_girl007_body01_metal_inst'],
}
LEATHER_MIS = {
    'girl001': ['MI_UpgradePBR_girl001_part01_inst', 'MI_UpgradePBR_girl001_part01_inst_2'],
}
CLOTH_PARENT = MAT_DIR + '/M_Char_Outfit_Cloth'
METAL_PARENT = MAT_DIR + '/M_Char_Outfit_Metal'
LEATHER_PARENT = MAT_DIR + '/M_Char_Outfit_V2'
PROBE_TEXTURES = ['DiffuseTex', 'NormalTex', 'DetailNormalTex', 'DetailRoughTex', 'MetalRoughTex']
PROBE_SCALARS = ['Roughness', 'DetailTiling', 'DetailNormalStrength', 'DetailRoughStrength', 'Specular',
                 'Tint', 'FuzzBoost', 'ClothWeight', 'MetalAmount', 'DesatAmount', 'Brightness',
                 'RoughSpan', 'RoughMin']
PROBE_VECTORS = ['Tint']

REPORT = {'ok': False, 'errors': [], 'warnings': [], 'masters': {}, 'mis': {}, 'imported': [], 'captured': 0}
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
SM = unreal.MaterialShadingModel
SAMPLER = unreal.MaterialSamplerType


def log(msg):
    unreal.log('CBJQ_OUTFIT_V3 ' + str(msg))


def pn(a):
    try:
        return a.get_path_name() if a else None
    except Exception:
        return str(a)


def save_asset(a):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([a.get_outermost()], False)
    except Exception:
        eal.save_loaded_asset(a, False)


def default_asset(name):
    return unreal.load_asset(DEFAULTS_DIR + '/' + name)


def compile_errors(mat):
    res = mel.recompile_material(mat)
    if isinstance(res, (list, tuple, set)):
        return [str(x) for x in res]
    if res is False:
        return ['recompile_material returned False']
    return []


def write_report():
    REPORT['ok'] = not REPORT['errors']
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)


class Graph(object):
    def __init__(self, mat):
        self.mat = mat

    def node(self, cls, x=0, y=0):
        return mel.create_material_expression(self.mat, cls, x, y)

    def conn_any(self, a, a_pins, b, b_pins):
        for ap in a_pins:
            for bp in b_pins:
                try:
                    if mel.connect_material_expressions(a, ap, b, bp):
                        return True
                except Exception:
                    continue
        return False

    def conn(self, a, ao, b, bi):
        pins = [ao, ''] if ao else ['']
        if mel.connect_material_expressions(a, pins[0], b, bi):
            return
        for p in pins[1:]:
            try:
                if mel.connect_material_expressions(a, p, b, bi):
                    return
            except Exception:
                continue
        raise RuntimeError('connect failed %s.%s -> %s.%s' % (type(a).__name__, ao, type(b).__name__, bi))

    def try_prop(self, a, ao, prop):
        for p in ([ao, ''] if ao else ['', 'RGB']):
            try:
                if mel.connect_material_property(a, p, prop):
                    return True
            except Exception:
                continue
        return False

    def prop(self, a, ao, prop):
        if not self.try_prop(a, ao, prop):
            raise RuntimeError('connect_material_property failed: %s' % prop)

    def tex(self, name, default_tex, sampler, x=-1100, y=0):
        n = self.node(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        n.set_editor_property('parameter_name', name)
        n.set_editor_property('texture', default_tex)
        n.set_editor_property('sampler_type', sampler)
        return n

    def scalar(self, name, value, x=-1100, y=0):
        n = self.node(unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property('parameter_name', name)
        n.set_editor_property('default_value', float(value))
        return n

    def vector(self, name, rgba, x=-1100, y=0):
        n = self.node(unreal.MaterialExpressionVectorParameter, x, y)
        n.set_editor_property('parameter_name', name)
        n.set_editor_property('default_value', unreal.LinearColor(*rgba))
        return n

    def const(self, v, x=0, y=0):
        n = self.node(unreal.MaterialExpressionConstant, x, y)
        try:
            n.set_editor_property('r', float(v))
        except Exception:
            pass
        return n

    def binop(self, cls, a, ao, b, bo, x=-700, y=0, pins=('A', 'B')):
        n = self.node(cls, x, y)
        self.conn_any(a, [ao, ''], n, [pins[0], ''])
        self.conn_any(b, [bo, ''], n, [pins[1], ''])
        return n

    def mul(self, a, ao, b, bo, x=-700, y=0):
        return self.binop(unreal.MaterialExpressionMultiply, a, ao, b, bo, x, y)

    def add(self, a, ao, b, bo, x=-700, y=0):
        return self.binop(unreal.MaterialExpressionAdd, a, ao, b, bo, x, y)

    def lerp(self, a, ao, b, bo, alpha, alpha_o, x=-400, y=0):
        n = self.node(unreal.MaterialExpressionLinearInterpolate, x, y)
        self.conn_any(a, [ao, ''], n, ['A', ''])
        self.conn_any(b, [bo, ''], n, ['B', ''])
        self.conn_any(alpha, [alpha_o, ''], n, ['Alpha', ''])
        return n

    def normalize(self, vin, vo, x=-560, y=0):
        n = self.node(unreal.MaterialExpressionNormalize, x, y)
        if not self.conn_any(vin, [vo, 'RGB', ''], n, ['VectorInput', '']):
            raise RuntimeError('normalize connect failed')
        return n

    def tiled_sample(self, tex_node, tiling_node, x=-2100, y=0):
        tc = self.node(unreal.MaterialExpressionTextureCoordinate, x - 280, y)
        uv = self.mul(tc, '', tiling_node, '', x, y)
        if not (self.conn_any(uv, ['', 'RGB'], tex_node, ['UVs', 'Coordinates', ''])):
            raise RuntimeError('tiled_sample uv connect failed')
        return tex_node


def ensure_master(name, shading_model):
    path = MAT_DIR + '/' + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if mat is None:
        mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('create %s failed' % name)
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model', shading_model)
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('two_sided', False)
    for prop in ('used_with_skeletal_mesh', 'bUsedWithSkeletalMesh', 'b_used_with_skeletal_mesh'):
        try:
            mat.set_editor_property(prop, True)
            if mat.get_editor_property(prop):
                break
        except Exception:
            continue
    return mat, path


def import_derived():
    tasks = []
    meta = []
    for girl in GIRLS:
        fn = 'T_Char_%s_MetalRough_r.png' % girl
        src = os.path.join(DERIVED, fn)
        if not os.path.exists(src):
            REPORT['errors'].append('derived source missing: ' + src)
            continue
        stem = os.path.splitext(fn)[0]
        dest = '%s/%s/Derived/OutfitV3' % (BASE, girl)
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = dest
        t.destination_name = stem
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
        meta.append(dest + '/' + stem)
    if tasks:
        tools.import_asset_tasks(tasks)
    for path in meta:
        ok = eal.does_asset_exist(path)
        REPORT['imported'].append({'asset': path, 'ok': ok})
        if not ok:
            REPORT['errors'].append('derived import failed: ' + path)
    log('imported %d outfit V3 derived maps' % len(meta))


def all_outfit_mis():
    rows = []
    for girl, names in CLOTH_MIS.items():
        for n in names:
            rows.append((girl, 'cloth', DIRS[girl] + '/' + n))
    for girl, names in METAL_MIS.items():
        for n in names:
            rows.append((girl, 'metal', DIRS[girl] + '/' + n))
    for girl, names in LEATHER_MIS.items():
        for n in names:
            rows.append((girl, 'leather', DIRS[girl] + '/' + n))
    return rows


def capture_state(path):
    mi = unreal.load_asset(path)
    if mi is None:
        return None
    try:
        parent = mel.get_material_instance_parent(mi)
    except Exception:
        parent = mi.get_editor_property('parent')
    row = {'parent': pn(parent), 'textures': {}, 'scalars': {}, 'vectors': {}}
    tex_names = list(PROBE_TEXTURES)
    try:
        for n in mel.get_texture_parameter_names(mi):
            if str(n) not in tex_names:
                tex_names.append(str(n))
    except Exception:
        pass
    for n in tex_names:
        try:
            v = mel.get_material_instance_texture_parameter_value(mi, n)
            row['textures'][n] = pn(v) if v else None
        except Exception:
            row['textures'][n] = None
    scalar_names = list(PROBE_SCALARS)
    try:
        for n in mel.get_scalar_parameter_names(mi):
            if str(n) not in scalar_names:
                scalar_names.append(str(n))
    except Exception:
        pass
    for n in scalar_names:
        try:
            row['scalars'][n] = round(float(mel.get_material_instance_scalar_parameter_value(mi, n)), 5)
        except Exception:
            pass
    vec_names = list(PROBE_VECTORS)
    try:
        for n in mel.get_vector_parameter_names(mi):
            if str(n) not in vec_names:
                vec_names.append(str(n))
    except Exception:
        pass
    for n in vec_names:
        try:
            c = mel.get_material_instance_vector_parameter_value(mi, n)
            row['vectors'][n] = [round(float(c.r), 5), round(float(c.g), 5), round(float(c.b), 5), round(float(c.a), 5)]
        except Exception:
            pass
    return row


def capture_all_once():
    if os.path.exists(STATE):
        log('state already captured: ' + STATE)
        return
    state = {'mis': {}, 'class': {}}
    for girl, group, path in all_outfit_mis():
        row = capture_state(path)
        if row is None:
            REPORT['errors'].append('MI missing for capture: ' + path)
            continue
        state['mis'][path] = row
        state['class'][path] = {'girl': girl, 'group': group}
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    REPORT['captured'] = len(state['mis'])
    log('captured %d outfit MI states' % REPORT['captured'])


def build_cloth():
    white_c = default_asset('T_CBJQ_White_sRGB')
    white_l = default_asset('T_CBJQ_White_Linear')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    mat, path = ensure_master('M_Char_Outfit_Cloth', SM.MSM_CLOTH)
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -420)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -200)
    base = g.mul(d, 'RGB', tint, 'RGB', -860, -400)
    g.prop(base, 'RGB', MP.MP_BASE_COLOR)
    fuzz_boost = g.scalar('FuzzBoost', 1.15, -1300, -640)
    fuzz = g.mul(base, 'RGB', fuzz_boost, '', -640, -560)
    fuzz_ok = g.try_prop(fuzz, 'RGB', MP.MP_SUBSURFACE_COLOR)
    if not fuzz_ok:
        REPORT['errors'].append('M_Char_Outfit_Cloth: FuzzColor -> MP_SubsurfaceColor failed')
    cloth_node = g.scalar('ClothWeight', 0.45, -1300, -860)
    cloth_ok = False
    try:
        cloth_ok = bool(mel.connect_material_property(cloth_node, '', MP.MP_CUSTOM_DATA0))
    except Exception:
        cloth_ok = False
    if not cloth_ok:
        REPORT['errors'].append('M_Char_Outfit_Cloth: ClothWeight -> MP_CustomData0 failed')
    g.prop(cloth_node, '', MP.MP_CUSTOM_DATA0) if not cloth_ok else None

    rgh = g.scalar('Roughness', 0.55, -1300, 160)
    dr_t = g.tex('DetailRoughTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 380)
    two = g.const(2.0, -1300, 520)
    drs = g.scalar('DetailRoughStrength', 0.32, -1300, 620)
    dr2 = g.mul(dr_t, 'R', two, '', -1050, 420)
    one = g.const(1.0, -1050, 560)
    factor = g.lerp(one, '', dr2, '', drs, '', -850, 480)
    rough_final = g.mul(rgh, '', factor, '', -620, 300)
    g.prop(rough_final, '', MP.MP_ROUGHNESS)
    spec = g.scalar('Specular', 0.45, -860, 640)
    g.prop(spec, '', MP.MP_SPECULAR)

    ntex = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 860)
    dnormal = g.tex('DetailNormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 1140)
    dtiling = g.scalar('DetailTiling', 4.2, -2050, 1300)
    g.tiled_sample(dnormal, dtiling, -2100, 1080)
    dns = g.scalar('DetailNormalStrength', 0.38, -1300, 1440)
    dn_scaled = g.mul(dnormal, 'RGB', dns, '', -1100, 1180)
    nsum = g.add(ntex, 'RGB', dn_scaled, 'RGB', -820, 980)
    nrm = g.normalize(nsum, '', -560, 980)
    g.prop(nrm, '', MP.MP_NORMAL)
    errs = compile_errors(mat)
    if errs:
        REPORT['errors'].append('M_Char_Outfit_Cloth compile errors: %s' % errs)
    save_asset(mat)
    REPORT['masters']['M_Char_Outfit_Cloth'] = {
        'path': path, 'shading_model': str(mat.get_editor_property('shading_model')),
        'fuzz_link': bool(fuzz_ok), 'cloth_link': bool(cloth_ok), 'compileErrors': errs,
        'params': {'FuzzBoost': 1.15, 'ClothWeight': 0.45, 'Specular': 0.45, 'RoughnessDefault': 0.55,
                   'DetailRoughStrength': 0.32, 'DetailTiling': 4.2, 'DetailNormalStrength': 0.38}}


def build_metal():
    white_c = default_asset('T_CBJQ_White_sRGB')
    white_l = default_asset('T_CBJQ_White_Linear')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    mat, path = ensure_master('M_Char_Outfit_Metal', SM.MSM_DEFAULT_LIT)
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -420)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -200)
    base = g.mul(d, 'RGB', tint, 'RGB', -1040, -400)
    desat = g.node(unreal.MaterialExpressionDesaturation, -700, -480)
    if not g.conn_any(base, ['RGB', ''], desat, ['Color', '', 'A', 'Input']):
        REPORT['errors'].append('M_Char_Outfit_Metal: BaseColor -> Desaturation failed')
    desat_amt = g.scalar('DesatAmount', 0.62, -1040, -640)
    if not g.conn_any(desat_amt, ['', 'RGB'], desat, ['Fraction', '', 'Alpha', 'B']):
        REPORT['errors'].append('M_Char_Outfit_Metal: DesatAmount -> Desaturation failed')
    bright = g.scalar('Brightness', 1.12, -860, -240)
    base_final = g.mul(desat, '', bright, '', -460, -360)
    g.prop(base_final, 'RGB', MP.MP_BASE_COLOR)
    metal_amt = g.scalar('MetalAmount', 0.95, -860, 0)
    g.prop(metal_amt, '', MP.MP_METALLIC)
    rtex = g.tex('MetalRoughTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 260)
    rspan = g.scalar('RoughSpan', 0.20, -1300, 480)
    rmin = g.scalar('RoughMin', 0.25, -1300, 580)
    rmul = g.mul(rtex, 'R', rspan, '', -1040, 360)
    radd = g.add(rmul, '', rmin, '', -800, 420)
    g.prop(radd, '', MP.MP_ROUGHNESS)
    spec = g.scalar('Specular', 0.50, -860, 660)
    g.prop(spec, '', MP.MP_SPECULAR)
    ntex = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1300, 820)
    g.prop(ntex, 'RGB', MP.MP_NORMAL)
    errs = compile_errors(mat)
    if errs:
        REPORT['errors'].append('M_Char_Outfit_Metal compile errors: %s' % errs)
    save_asset(mat)
    REPORT['masters']['M_Char_Outfit_Metal'] = {
        'path': path, 'shading_model': str(mat.get_editor_property('shading_model')), 'compileErrors': errs,
        'params': {'MetalAmount': 0.95, 'DesatAmount': 0.62, 'Brightness': 1.12, 'RoughSpan': 0.20, 'RoughMin': 0.25,
                   'Specular': 0.50}}


def apply_mi(path, cls, row, new_parent_path, tx_over, scalar_over, vector_over):
    mi = unreal.load_asset(path)
    if mi is None:
        REPORT['errors'].append('MI missing: ' + path)
        return None
    parent = unreal.load_asset(new_parent_path)
    if parent is None:
        REPORT['errors'].append('parent master missing: ' + new_parent_path)
        return None
    mel.set_material_instance_parent(mi, parent)
    ok = True
    for k, v in (row.get('textures') or {}).items():
        if not v:
            continue
        t = unreal.load_asset(v)
        if t:
            try:
                mel.set_material_instance_texture_parameter_value(mi, k, t)
            except Exception:
                REPORT['warnings'].append('%s keep texture %s failed' % (path, k))
    for k, v in (scalar_over or {}).items():
        if not mel.set_material_instance_scalar_parameter_value(mi, k, float(v)):
            REPORT['errors'].append('%s set scalar %s failed' % (path, k))
            ok = False
    for k, v in (row.get('scalars') or {}).items():
        if k in (scalar_over or {}):
            continue
        try:
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        except Exception:
            pass
    for k, v in (row.get('vectors') or {}).items():
        try:
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
        except Exception:
            pass
    for k, v in (vector_over or {}).items():
        try:
            if not mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v)):
                REPORT['warnings'].append('%s set vector %s returned False' % (path, k))
        except Exception as e:
            REPORT['errors'].append('%s set vector %s failed: %s' % (path, k, e))
            ok = False
    for k, v in (tx_over or {}).items():
        t = unreal.load_asset(v)
        if t is None:
            REPORT['errors'].append('%s override texture missing: %s' % (path, v))
            ok = False
            continue
        try:
            if not mel.set_material_instance_texture_parameter_value(mi, k, t):
                REPORT['warnings'].append('%s set texture %s returned False' % (path, k))
        except Exception as e:
            REPORT['errors'].append('%s set texture %s failed: %s' % (path, k, e))
            ok = False
    mel.update_material_instance(mi)
    save_asset(mi)
    return {'class': cls, 'girl': None, 'old_parent': row.get('parent'), 'new_parent': new_parent_path, 'ok': ok,
            'textures': tx_over, 'scalars': scalar_over, 'vectors': vector_over}


def apply_all():
    with open(STATE, 'r', encoding='utf-8') as f:
        state = json.load(f)
    rows = state.get('mis', {})
    updated = 0
    for path, row in rows.items():
        girl = state.get('class', {}).get(path, {}).get('girl')
        group = state.get('class', {}).get(path, {}).get('group')
        if group == 'cloth':
            res = apply_mi(path, 'cloth', row, CLOTH_PARENT,
                           {'DetailNormalTex': SHARED_DERIVED + '/T_Char_ClothWeave_n',
                            'DetailRoughTex': SHARED_DERIVED + '/T_Char_ClothRough_r'},
                           {'DetailTiling': 4.2, 'DetailNormalStrength': 0.38, 'DetailRoughStrength': 0.32,
                            'Specular': 0.45, 'FuzzBoost': 1.15, 'ClothWeight': 0.45},
                           {'Tint': (1.0, 1.0, 1.0, 1.0)})
        elif group == 'metal':
            res = apply_mi(path, 'metal', row, METAL_PARENT,
                           {'MetalRoughTex': '%s/%s/Derived/OutfitV3/T_Char_%s_MetalRough_r' % (BASE, girl, girl)},
                           {'MetalAmount': 0.95, 'DesatAmount': 0.62, 'Brightness': 1.12, 'RoughSpan': 0.20,
                            'RoughMin': 0.25, 'Specular': 0.50},
                           {'Tint': (1.0, 1.0, 1.0, 1.0)})
        else:
            # Leather: leave untouched on M_Char_Outfit_V2 (record only).
            res = {'class': 'leather', 'girl': girl, 'old_parent': row.get('parent'), 'new_parent': row.get('parent'),
                   'ok': True, 'textures': {}, 'scalars': {}, 'vectors': {}, 'untouched': True}
        if res:
            res['girl'] = girl
            REPORT['mis'][path] = res
            if group in ('cloth', 'metal'):
                updated += 1
            log('MI %s [%s] -> %s ok=%s' % (path, group, res.get('new_parent'), res.get('ok')))
    REPORT['updated'] = updated
    REPORT['untouched_leather'] = len(rows) - updated


def run():
    try:
        os.makedirs(EVID, exist_ok=True)
        import_derived()
        capture_all_once()
        build_cloth()
        build_metal()
        apply_all()
    except Exception:
        REPORT['errors'].append(traceback.format_exc())
    write_report()
    log('APPLY done ok=%s errors=%d mis=%d updated=%d' % (REPORT['ok'], len(REPORT['errors']), len(REPORT['mis']),
                                                          REPORT.get('updated', 0)))


if __name__ == '__main__':
    run()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
