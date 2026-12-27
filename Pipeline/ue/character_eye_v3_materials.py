# -*- coding: utf-8 -*-
"""Eye V3: import eye detail/wet masks, build M_Char_Eye_V3 and reparent 3 eye MIs.

Run inside UnrealEditor-Cmd: py G:/CBJQ_UE5/Pipeline/ue/character_eye_v3_materials.py
Before textures must exist in Evidence/m6/character_eye_v3/derived_src (make_character_eye_v3_textures.py).
Current state saved once to before_mi_state.json; rollback via rollback_character_eye_v3.py.
"""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_eye_v3')
DERIVED = os.path.join(EVID, 'derived_src')
STATE = os.path.join(EVID, 'before_mi_state.json')
BASE = '/Game/CBJQ/Characters'
MAT_DIR = BASE + '/Materials'
DEFAULTS_DIR = '/Game/CBJQ/Generated/Materials/Defaults'
GIRLS = ('girl001', 'girl002', 'girl007')
MI_PATHS = {
    'girl001': '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_eye01_inst',
    'girl002': '/Game/CBJQ/Operators/Materials/MI_girl002_eye01_inst',
    'girl007': '/Game/CBJQ/Operators/Materials/MI_girl007_eye01_inst',
}
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'masters': {}, 'imported': [], 'mis': [], 'captured': 0}

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
SM = unreal.MaterialShadingModel
SAMPLER = unreal.MaterialSamplerType


def log(msg):
    unreal.log('CBJQ_EYE_V3 ' + str(msg))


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
    with open(os.path.join(EVID, 'apply_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)


class Graph(object):
    def __init__(self, mat):
        self.mat = mat

    def node(self, cls, x=0, y=0):
        return mel.create_material_expression(self.mat, cls, x, y)

    def conn(self, a, ao, b, bi):
        pins = [ao]
        if ao == 'RGB':
            pins.append('')
        elif ao == '':
            pins.append('RGB')
        for p in pins:
            try:
                if mel.connect_material_expressions(a, p, b, bi):
                    return
            except Exception:
                continue
        raise RuntimeError('connect failed %s.%s -> %s.%s' % (type(a).__name__, ao, type(b).__name__, bi))

    def try_conn(self, a, ao, b, bi):
        try:
            return bool(mel.connect_material_expressions(a, ao, b, bi))
        except Exception:
            return False

    def _out(self, ao):
        return [ao, ''] if ao else ['']

    def prop(self, a, ao, prop):
        for p in self._out(ao):
            try:
                if mel.connect_material_property(a, p, prop):
                    return
            except Exception:
                continue
        raise RuntimeError('connect_material_property failed: %s' % prop)

    def try_prop(self, a, ao, prop):
        for p in self._out(ao):
            try:
                if mel.connect_material_property(a, p, prop):
                    return True
            except Exception:
                continue
        return False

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

    def const3(self, rgb, x=0, y=0):
        n = self.node(unreal.MaterialExpressionConstant3Vector, x, y)
        n.set_editor_property('constant', unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        return n

    def mul(self, a, ao, b, bo, x=-700, y=0):
        n = self.node(unreal.MaterialExpressionMultiply, x, y)
        self.conn(a, ao, n, 'A'); self.conn(b, bo, n, 'B')
        return n

    def add(self, a, ao, b, bo, x=-700, y=0):
        n = self.node(unreal.MaterialExpressionAdd, x, y)
        self.conn(a, ao, n, 'A'); self.conn(b, bo, n, 'B')
        return n

    def sub(self, a, ao, b, bo, x=-700, y=0):
        n = self.node(unreal.MaterialExpressionSubtract, x, y)
        self.conn(a, ao, n, 'A'); self.conn(b, bo, n, 'B')
        return n

    def lerp(self, a, ao, b, bo, alpha, alpha_o, x=-400, y=0):
        n = self.node(unreal.MaterialExpressionLinearInterpolate, x, y)
        self.conn(a, ao, n, 'A'); self.conn(b, bo, n, 'B'); self.conn(alpha, alpha_o, n, 'Alpha')
        return n

    def uv_to(self, tex_node, uv_node):
        if uv_node is None:
            return
        for p in ('UVs', ''):
            try:
                if mel.connect_material_expressions(uv_node, '', tex_node, p):
                    return
            except Exception:
                continue


def import_derived():
    tasks = []
    meta = []
    for girl in GIRLS:
        dest = '%s/%s/Derived' % (BASE, girl)
        prefix = 'T_Char_%s_Eye' % girl
        for fn in sorted(os.listdir(DERIVED)):
            if not fn.startswith(prefix) or not fn.lower().endswith('.png'):
                continue
            stem = os.path.splitext(fn)[0]
            t = unreal.AssetImportTask()
            t.filename = os.path.join(DERIVED, fn)
            t.destination_path = dest
            t.destination_name = stem
            t.automated = True
            t.replace_existing = True
            t.save = True
            tasks.append(t)
            meta.append((girl, stem, dest + '/' + stem))
    if tasks:
        tools.import_asset_tasks(tasks)
    for girl, stem, path in meta:
        ok = eal.does_asset_exist(path)
        REPORT['imported'].append({'asset': path, 'ok': ok})
        if not ok:
            REPORT['errors'].append('derived import failed: ' + path)
    log('imported %d eye V3 derived maps' % len(meta))


def capture_and_apply():
    # Capture current state once (before reparenting).
    state = {'mis': {}}
    if os.path.exists(STATE):
        with open(STATE, 'r', encoding='utf-8-sig') as f:
            state = json.load(f)
    else:
        for girl, path in MI_PATHS.items():
            mi = unreal.load_asset(path)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + path)
                continue
            try:
                parent = mel.get_material_instance_parent(mi)
            except Exception:
                parent = mi.get_editor_property('parent')
            row = {'parent': pn(parent), 'textures': {}, 'scalars': {}, 'vectors': {}}
            for n in ('DiffuseTex', 'RoughnessTex', 'NormalTex'):
                try:
                    v = mel.get_material_instance_texture_parameter_value(mi, n)
                    row['textures'][n] = pn(v) if v else None
                except Exception:
                    pass
            for n in list(mel.get_scalar_parameter_names(mi)):
                try:
                    row['scalars'][str(n)] = round(float(mel.get_material_instance_scalar_parameter_value(mi, n)), 5)
                except Exception:
                    pass
            for n in list(mel.get_vector_parameter_names(mi)):
                try:
                    c = mel.get_material_instance_vector_parameter_value(mi, n)
                    row['vectors'][str(n)] = [round(float(c.r), 5), round(float(c.g), 5), round(float(c.b), 5), round(float(c.a), 5)]
                except Exception:
                    pass
            state['mis'][path] = row
        with open(STATE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        REPORT['captured'] = len(state['mis'])
        log('captured %d eye MI states' % REPORT['captured'])

    white_c = default_asset('T_CBJQ_White_sRGB')
    white_l = default_asset('T_CBJQ_White_Linear')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    mat_path = MAT_DIR + '/M_Char_Eye_V3'
    mat = eal.load_asset(mat_path) if eal.does_asset_exist(mat_path) else None
    if mat is None:
        mat = tools.create_asset('M_Char_Eye_V3', MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('create M_Char_Eye_V3 failed')
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model', SM.MSM_CLEAR_COAT)
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('two_sided', False)
    for prop in ('used_with_skeletal_mesh', 'bUsedWithSkeletalMesh', 'b_used_with_skeletal_mesh'):
        try:
            mat.set_editor_property(prop, True)
            if mat.get_editor_property(prop):
                break
        except Exception:
            continue

    g = Graph(mat)
    # View-angle-dependent iris UV parallax: UV' = UV + (UV - 0.5) * Fresnel * ParallaxStrength * 0.06
    uv0 = g.node(unreal.MaterialExpressionTextureCoordinate, -2500, -900)
    fres = g.node(unreal.MaterialExpressionFresnel, -2500, -700)
    parstr = g.scalar('ParallaxStrength', 0.5, -2500, -560)
    park = g.const(0.06, -2500, -400)
    par_a = g.mul(fres, '', parstr, '', -2200, -640)
    par_f = g.mul(par_a, '', park, '', -2000, -520)
    # float2 constant (0.5,0.5) built via AppendVector: subtracting a float3 from a float2 UV
    # fails shader compilation (Subtract float2 vs float3).
    half_lo = g.const(0.5, -2350, -880)
    half_hi = g.const(0.5, -2350, -800)
    half2 = g.node(unreal.MaterialExpressionAppendVector, -2260, -840)
    g.conn(half_lo, '', half2, 'A')
    g.conn(half_hi, '', half2, 'B')
    uvc = g.sub(uv0, '', half2, '', -2100, -820)
    delta = g.mul(uvc, '', par_f, '', -1900, -760)
    uv_final = g.add(uv0, '', delta, '', -1700, -760)

    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -320)
    g.uv_to(d, uv_final)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -100)
    base = g.mul(d, 'RGB', tint, 'RGB', -860, -300)
    # Limbus / sclera detail: centered multiplicative overlay (neutral 0.5 → ×1).
    detail = g.tex('DetailAlbedoTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1500, -620)
    g.uv_to(detail, uv_final)
    two = g.const(2.0, -1300, -460)
    dstr = g.scalar('DetailStrength', 0.65, -1300, -360)
    detail2 = g.mul(detail, 'RGB', two, '', -1050, -600)
    base_shaded = g.mul(base, 'RGB', detail2, 'RGB', -820, -520)
    base_final = g.lerp(base, 'RGB', base_shaded, 'RGB', dstr, '', -520, -420)
    g.prop(base_final, 'RGB', MP.MP_BASE_COLOR)

    # Roughness: EyeRough partition, then wet tear line pulls roughness toward 0.
    rt = g.tex('RoughnessTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1500, 180)
    g.uv_to(rt, uv_final)
    rscale = g.scalar('RoughnessScale', 1.0, -1500, 400)
    rough0 = g.mul(rt, 'R', rscale, '', -1100, 200)
    wet = g.tex('WetMaskTex', default_asset('T_CBJQ_Black_Linear'), SAMPLER.SAMPLERTYPE_MASKS, -1500, 520)
    g.uv_to(wet, uv_final)
    wstr = g.scalar('WetStrength', 0.35, -1500, 740)
    walpha = g.mul(wet, 'R', wstr, '', -1100, 540)
    zero = g.const(0.0, -900, 660)
    rough = g.lerp(rough0, '', zero, '', walpha, '', -720, 360)
    g.prop(rough, '', MP.MP_ROUGHNESS)

    spec0 = g.scalar('Specular', 0.85, -1100, 900)
    wboost = g.scalar('WetSpecBoost', 0.10, -1500, 1020)
    wadd = g.mul(wet, 'R', wboost, '', -1100, 1040)
    spec = g.add(spec0, '', wadd, '', -700, 940)
    g.prop(spec, '', MP.MP_SPECULAR)

    # Emissive: low IrisGlow + minimal Fresnel catchlight (0.02, no longer dominant).
    glow = g.scalar('IrisGlow', 0.06, -1300, 1300)
    e1 = g.mul(d, 'RGB', glow, '', -860, 1260)
    cs = g.scalar('CatchlightStrength', 0.02, -1300, 1500)
    cc = g.vector('CatchlightColor', (1.0, 0.97, 0.90, 1.0), -1300, 1620)
    e2a = g.mul(fres, '', cs, '', -1040, 1460)
    e2b = g.mul(e2a, '', cc, 'RGB', -820, 1480)
    e = g.add(e1, 'RGB', e2b, 'RGB', -520, 1360)
    g.prop(e, 'RGB', MP.MP_EMISSIVE_COLOR)

    cc_ok = False
    clearcoat = g.scalar('ClearCoat', 0.6, -1300, 1800)
    ccrough = g.scalar('ClearCoatRoughness', 0.06, -1300, 1920)
    try:
        cc_ok = (mel.connect_material_property(clearcoat, '', getattr(MP, 'MP_CUSTOM_DATA0'))
                 and mel.connect_material_property(ccrough, '', getattr(MP, 'MP_CUSTOM_DATA1')))
    except Exception:
        cc_ok = False
    errs = compile_errors(mat)
    mode = 'clear_coat' if cc_ok else 'default_lit'
    if errs or not cc_ok:
        mat.set_editor_property('shading_model', SM.MSM_DEFAULT_LIT)
        errs = compile_errors(mat)
        mode = 'default_lit'
    if errs:
        raise RuntimeError('M_Char_Eye_V3 compile errors: %s' % errs)
    save_asset(mat)
    REPORT['masters']['M_Char_Eye_V3'] = {'path': mat_path, 'mode': mode, 'clearcoat_links': bool(cc_ok), 'compileErrors': errs}

    # Reparent 3 eye MIs and override V3 parameters.
    for girl, path in MI_PATHS.items():
        mi = unreal.load_asset(path)
        if mi is None:
            REPORT['errors'].append('MI missing: ' + path)
            continue
        st = state['mis'].get(path)
        if not st:
            REPORT['errors'].append('no captured state: ' + path)
            continue
        mel.set_material_instance_parent(mi, mat)
        for k, v in st.get('textures', {}).items():
            if v:
                t = unreal.load_asset(v)
                if t:
                    mel.set_material_instance_texture_parameter_value(mi, k, t)
        new_tex = {
            'DetailAlbedoTex': '%s/%s/Derived/T_Char_%s_EyeDetail_d' % (BASE, girl, girl),
            'WetMaskTex': '%s/%s/Derived/T_Char_%s_EyeWetMask_r' % (BASE, girl, girl),
        }
        for k, v in new_tex.items():
            t = unreal.load_asset(v)
            if t is None:
                REPORT['errors'].append('missing V3 texture: ' + v)
            else:
                mel.set_material_instance_texture_parameter_value(mi, k, t)
        for k, v in st.get('scalars', {}).items():
            try:
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
            except Exception:
                pass
        for k, v in st.get('vectors', {}).items():
            try:
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
            except Exception:
                pass
        for k, v in {'CatchlightStrength': 0.02, 'DetailStrength': 0.65, 'WetStrength': 0.35,
                     'WetSpecBoost': 0.10, 'ParallaxStrength': 0.5, 'Specular': 0.85,
                     'IrisGlow': 0.06, 'ClearCoat': 0.6, 'ClearCoatRoughness': 0.06}.items():
            if not mel.set_material_instance_scalar_parameter_value(mi, k, float(v)):
                REPORT['errors'].append('%s set scalar %s failed' % (girl, k))
        mel.update_material_instance(mi)
        save_asset(mi)
        REPORT['mis'].append({'girl': girl, 'mi': path, 'parent': mat_path, 'textures': new_tex})
        log('MI %s -> M_Char_Eye_V3 ok' % path)


def run():
    try:
        os.makedirs(EVID, exist_ok=True)
        import_derived()
        capture_and_apply()
    except Exception:
        REPORT['errors'].append(traceback.format_exc())
    write_report()
    log('APPLY done ok=%s errors=%d mis=%d' % (REPORT['ok'], len(REPORT['errors']), len(REPORT['mis'])))


if __name__ == '__main__':
    run()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
