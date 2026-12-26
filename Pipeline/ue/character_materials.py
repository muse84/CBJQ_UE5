# -*- coding: utf-8 -*-
"""Character material de-plastic pass (girl001/girl002/girl007 skin, hair, eyes).

Run inside UnrealEditor-Cmd (see master plan / Evidence/m6/character_materials/gap.md):
    py G:/CBJQ_UE5/Pipeline/ue/make_character_derived_textures.py   (local python, first)
    UnrealEditor-Cmd CBJQ.uproject -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/character_materials.py, quit"

Steps:
  1. Import Evidence/m6/character_materials/derived_src/T_Char_<girl>_*.png into
     /Game/CBJQ/Characters/<girl>/Derived/ (stock PNG import; no post-import property mutation).
  2. Build masters /Game/CBJQ/Characters/Materials/{M_Char_Skin,M_Char_Hair,M_Char_Eye}
     (+ SP_Char_Skin when Subsurface Profile material property is available).
  3. Reparent the 21 runtime MIs that ApplyOperativeVisuals() actually binds to the new masters
     and set textures/scalars; originals stay recoverable from probe_before.json through
     Pipeline/ue/rollback_character_materials.py.
Outfit / eye-shadow / weapon MIs are untouched. JSON report in Evidence/m6/character_materials/.
"""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials')
DERIVED_SRC = os.path.join(EVID, 'derived_src')
BASE = '/Game/CBJQ/Characters'
MAT_DIR = BASE + '/Materials'
DEFAULTS_DIR = '/Game/CBJQ/Generated/Materials/Defaults'
GIRLS = ('girl001', 'girl002', 'girl007')

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
SM = unreal.MaterialShadingModel
SAMPLER = unreal.MaterialSamplerType

REPORT = {'ok': False, 'errors': [], 'warnings': [], 'masters': {}, 'imported': [], 'mis': [], 'profile': None}

MI_PATHS = {
    'girl001': {
        'dir': '/Game/Girl001/ColorLookdev/Materials',
        'face': ['MI_UpgradeFace_girl001_face01_inst', 'MI_UpgradeFace_girl001_face01_inst_2'],
        'body00': ['MI_UpgradePBR_girl001_body00_inst'],
        'hair': ['MI_UpgradePBR_girl001_hair01_inst', 'MI_UpgradePBR_girl001_hair01_inst_2', 'MI_UpgradePBR_girl001_hair01_shadow_inst'],
        'eye': ['MI_UpgradeFace_girl001_eye01_inst'],
    },
    'girl002': {
        'dir': '/Game/CBJQ/Operators/Materials',
        'face': ['MI_girl002_face01_inst', 'MI_girl002_face01_inst_2'],
        'body00': ['MI_girl002_body00_inst'],
        'hair': ['MI_girl002_hair01_inst', 'MI_girl002_hair01_inst_2', 'MI_girl002_hair01_shadow_inst'],
        'eye': ['MI_girl002_eye01_inst'],
    },
    'girl007': {
        'dir': '/Game/CBJQ/Operators/Materials',
        'face': ['MI_girl007_face01_inst', 'MI_girl007_face01_inst_2'],
        'body00': ['MI_girl007_body00_inst'],
        'hair': ['MI_girl007_hair01_inst', 'MI_girl007_hair01_inst_2', 'MI_girl007_hair01_shadow_inst'],
        'eye': ['MI_girl007_eye01_inst'],
    },
}

# per-girl scalar/vector tuning
SKIN_TUNE = {
    'girl001': {'tint': (1.015, 0.975, 0.945), 'specular': 0.40, 'pore': 0.70, 'body_specular': 0.38},
    'girl002': {'tint': (1.015, 0.975, 0.945), 'specular': 0.42, 'pore': 0.80, 'body_specular': 0.40},
    'girl007': {'tint': (1.015, 0.97, 0.94), 'specular': 0.42, 'pore': 0.80, 'body_specular': 0.40},
}
HAIR_ROUGH = {'girl001': 0.36, 'girl002': 0.32, 'girl007': 0.33}


def log(msg):
    unreal.log('CBJQ_CHARMAT ' + str(msg))


def write_report():
    path = os.environ.get('CBJQ_PY_REPORT', '').strip() or os.path.join(EVID, 'apply_report.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    REPORT['ok'] = not REPORT['errors']
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)


def save_asset(asset):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([asset.get_outermost()], False)
    except Exception:
        eal.save_loaded_asset(asset, False)


def compile_errors(mat):
    res = mel.recompile_material(mat)
    if isinstance(res, (list, tuple, set)):
        return [str(x) for x in res]
    if res is False:
        return ['recompile_material returned False']
    return []


def default_asset(name):
    return unreal.load_asset(DEFAULTS_DIR + '/' + name)


def sampler_of(tex, kind_hint=''):
    """Pick a sampler type that matches the imported texture settings (never mutate them)."""
    try:
        cs = str(tex.get_editor_property('compression_settings'))
    except Exception:
        cs = ''
    try:
        srgb = bool(tex.get_editor_property('srgb'))
    except Exception:
        srgb = False
    if kind_hint == 'n' or 'NORMALMAP' in cs:
        return SAMPLER.SAMPLERTYPE_NORMAL
    if srgb:
        return SAMPLER.SAMPLERTYPE_COLOR
    return SAMPLER.SAMPLERTYPE_MASKS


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

    def _pins(self, ao):
        pins = [ao]
        if ao == 'RGB':
            pins.append('')
        elif ao == '':
            pins.append('RGB')
        return pins

    def prop(self, a, ao, prop):
        for p in self._pins(ao):
            try:
                if mel.connect_material_property(a, p, prop):
                    return
            except Exception:
                continue
        raise RuntimeError('connect_material_property failed: %s' % prop)

    def try_prop(self, a, ao, prop):
        for p in self._pins(ao):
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
        return self.node(unreal.MaterialExpressionConstant, x, y)

    def mul(self, a, ao, b, bo, x=-700, y=0):
        n = self.node(unreal.MaterialExpressionMultiply, x, y)
        self.conn(a, ao, n, 'A')
        self.conn(b, bo, n, 'B')
        return n

    def add(self, a, ao, b, bo, x=-700, y=0):
        n = self.node(unreal.MaterialExpressionAdd, x, y)
        self.conn(a, ao, n, 'A')
        self.conn(b, bo, n, 'B')
        return n

    def lerp(self, a, ao, b, bo, alpha, alpha_o, x=-400, y=0):
        n = self.node(unreal.MaterialExpressionLinearInterpolate, x, y)
        self.conn(a, ao, n, 'A')
        self.conn(b, bo, n, 'B')
        self.conn(alpha, alpha_o, n, 'Alpha')
        return n


def new_master(name, shading, blend, two_sided):
    path = MAT_DIR + '/' + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if mat is None:
        mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('create master failed: ' + path)
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model', shading)
    mat.set_editor_property('blend_mode', blend)
    mat.set_editor_property('two_sided', bool(two_sided))
    for prop in ('used_with_skeletal_mesh', 'bUsedWithSkeletalMesh', 'b_used_with_skeletal_mesh'):
        try:
            mat.set_editor_property(prop, True)
            if mat.get_editor_property(prop):
                break
        except Exception:
            continue
    return mat, path


def ensure_profile():
    path = MAT_DIR + '/SP_Char_Skin'
    if eal.does_asset_exist(path):
        sp = eal.load_asset(path)
        REPORT['profile'] = {'path': path, 'reused': True}
        return sp
    try:
        sp = tools.create_asset('SP_Char_Skin', MAT_DIR, unreal.SubsurfaceProfile, unreal.SubsurfaceProfileFactory())
    except Exception as e:
        REPORT['warnings'].append('create SP_Char_Skin failed: %s' % e)
        return None
    if sp is None:
        return None
    info = {'path': path, 'reused': False, 'fields': {}}
    try:
        st = sp.get_editor_property('settings')
        for key, val, kind in (
                ('mean_free_path_color', unreal.LinearColor(1.0, 0.30, 0.20, 1.0), 'lc'),
                ('mean_free_path_distance', 1.2, 'f'),
                ('scattering_distribution', 0.75, 'f'),
                ('boundary_color_bleed', 0.65, 'f'),
                ('boundary_opacity_bleed', 0.35, 'f')):
            try:
                st.set_editor_property(key, val)
                info['fields'][key] = str(val)
            except Exception as e:
                info['fields'][key] = 'ERR ' + str(e)
                REPORT['warnings'].append('profile field %s: %s' % (key, e))
        sp.set_editor_property('settings', st)
        save_asset(sp)
    except Exception as e:
        REPORT['warnings'].append('profile settings: %s' % e)
    REPORT['profile'] = info
    return sp


def build_skin():
    white_c = default_asset('T_CBJQ_White_sRGB')
    black_l = default_asset('T_CBJQ_Black_Linear')
    white_l = default_asset('T_CBJQ_White_Linear')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    sp = ensure_profile()
    mat, path = new_master('M_Char_Skin', SM.MSM_SUBSURFACE_PROFILE, unreal.BlendMode.BLEND_OPAQUE, False)
    mode = 'subsurface_profile'
    if sp is not None:
        try:
            mat.set_editor_property('subsurface_profile', sp)
        except Exception as e:
            REPORT['warnings'].append('subsurface_profile property: %s' % e)
            mode = 'preintegrated'
            mat.set_editor_property('shading_model', SM.MSM_PREINTEGRATED_SKIN)
    else:
        mode = 'preintegrated'
        mat.set_editor_property('shading_model', SM.MSM_PREINTEGRATED_SKIN)

    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -380)
    warm = g.vector('WarmTint', (0.93, 0.72, 0.66, 1.0), -1300, -160)
    blood_t = g.tex('BloodMaskTex', black_l, sampler_of(black_l), -1300, 40)
    bs = g.scalar('BloodStrength', 0.35, -1300, 240)
    blood = g.mul(blood_t, 'R', bs, '', -900, 60)
    warm_col = g.mul(d, 'RGB', warm, 'RGB', -900, -200)
    base = g.lerp(d, 'RGB', warm_col, 'RGB', blood, '', -600, -260)
    tint = g.vector('Tint', (1.0, 0.965, 0.935, 1.0), -900, -480)
    base_t = g.mul(base, 'RGB', tint, 'RGB', -320, -300)
    g.prop(base_t, 'RGB', MP.MP_BASE_COLOR)

    rough_t = g.tex('RoughnessTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 420)
    rscale = g.scalar('RoughnessScale', 1.0, -1300, 640)
    rough = g.mul(rough_t, 'R', rscale, '', -700, 460)
    g.prop(rough, '', MP.MP_ROUGHNESS)

    spec = g.scalar('Specular', 0.42, -700, 640)
    g.prop(spec, '', MP.MP_SPECULAR)

    # normal = normalize(baseNormal RGB + poreNormal RGB * PoreStrength), pore UV tiled
    nbase = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1600, 820)
    npore = g.tex('PoreNormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1600, 1080)
    tc = g.node(unreal.MaterialExpressionTextureCoordinate, -2000, 1120)
    tiling = g.scalar('PoreTiling', 6.0, -2000, 1240)
    uv = g.mul(tc, '', tiling, '', -1800, 1140)
    if not g.try_conn(uv, '', npore, 'UVs'):
        g.try_conn(uv, '', npore, '')
    pstr = g.scalar('PoreStrength', 0.8, -1300, 1340)
    pscaled = g.mul(npore, 'RGB', pstr, '', -1100, 1120)
    nsum = g.add(nbase, 'RGB', pscaled, 'RGB', -820, 900)
    nrm = g.node(unreal.MaterialExpressionNormalize, -600, 900)
    if not g.try_conn(nsum, '', nrm, 'VectorInput'):
        g.conn(nsum, '', nrm, '')
    g.prop(nrm, '', MP.MP_NORMAL)

    # subsurface colour (used by Preintegrated Skin / Subsurface; ignored by Profile)
    sstint = g.vector('SubsurfaceTint', (0.72, 0.36, 0.28, 1.0), -1300, 1500)
    ssstr = g.scalar('SubsurfaceStrength', 0.45, -1300, 1720)
    ss_col = g.mul(d, 'RGB', sstint, 'RGB', -1020, 1520)
    ss_col2 = g.mul(ss_col, 'RGB', ssstr, '', -780, 1560)
    ss_linked = g.try_prop(ss_col2, 'RGB', MP.MP_SUBSURFACE_COLOR)

    # weak rim (same idea as old M_GirlLookdevSkin, default low)
    fres = g.node(unreal.MaterialExpressionFresnel, -1100, 1900)
    rim_s = g.scalar('RimStrength', 0.02, -900, 2000)
    rim_c = g.vector('RimTint', (1.0, 0.58, 0.42, 1.0), -900, 2100)
    rim_a = g.mul(fres, '', rim_s, '', -640, 1960)
    rim_b = g.mul(rim_a, '', rim_c, 'RGB', -400, 2000)
    g.prop(rim_b, '', MP.MP_EMISSIVE_COLOR)

    errs = compile_errors(mat)
    if errs and mode != 'preintegrated':
        # retry with preintegrated skin + SubsurfaceColor
        try:
            mat.set_editor_property('shading_model', SM.MSM_PREINTEGRATED_SKIN)
            errs = compile_errors(mat)
            mode = 'preintegrated_retry'
        except Exception:
            pass
    save_asset(mat)
    REPORT['masters']['M_Char_Skin'] = {'path': path, 'mode': mode, 'subsurface_linked': ss_linked,
                                        'compileErrors': errs}
    if errs:
        raise RuntimeError('M_Char_Skin compile errors: %s' % errs)
    log('M_Char_Skin ok mode=%s' % mode)


def _hair_attempt(aniso, tangent):
    white_c = default_asset('T_CBJQ_White_sRGB')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    # DefaultLit (not MSM_HAIR): MSM_HAIR turned the card hair nearly black on these meshes
    # (no groom attributes). Anisotropy/Tangent pins exist on DefaultLit in UE 5.9.
    mat, path = new_master('M_Char_Hair', SM.MSM_DEFAULT_LIT,
                           unreal.BlendMode.BLEND_MASKED, True)
    try:
        mat.set_editor_property('opacity_mask_clip_value', 0.333)
    except Exception:
        pass
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -300)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -80)
    base = g.mul(d, 'RGB', tint, 'RGB', -860, -280)
    g.prop(base, 'RGB', MP.MP_BASE_COLOR)

    om = g.scalar('OpacityMask', 1.0, -1300, 160)
    mask = g.mul(d, 'A', om, '', -860, 160)
    g.prop(mask, '', MP.MP_OPACITY_MASK)

    rough = g.scalar('Roughness', 0.34, -860, 320)
    g.prop(rough, '', MP.MP_ROUGHNESS)
    spec = g.scalar('Specular', 0.6, -860, 440)
    g.prop(spec, '', MP.MP_SPECULAR)

    ntex = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1300, 560)
    g.prop(ntex, 'RGB', MP.MP_NORMAL)

    linked = {'aniso': False, 'tangent': False}
    if aniso:
        a = g.scalar('Anisotropy', 0.7, -860, 760)
        linked['aniso'] = g.try_prop(a, '', getattr(MP, 'MP_ANISOTROPY'))
        if not linked['aniso']:
            return mat, path, ['MP_ANISOTROPY link failed'], linked
    if tangent:
        ha = g.node(unreal.MaterialExpressionHairAttributes, -860, 900)
        for pin in ('Tangent', ''):
            if g.try_prop(ha, pin, getattr(MP, 'MP_TANGENT')):
                linked['tangent'] = True
                break
    errs = compile_errors(mat)
    return mat, path, errs, linked


def build_hair():
    last = None
    for aniso, tangent in ((True, True), (True, False), (False, False)):
        mat, path, errs, linked = _hair_attempt(aniso, tangent)
        last = (aniso, tangent, errs, linked, path)
        if not errs:
            save_asset(mat)
            REPORT['masters']['M_Char_Hair'] = {'path': path, 'aniso': aniso, 'tangent': tangent,
                                                'links': linked, 'compileErrors': errs}
            log('M_Char_Hair ok aniso=%s tangent=%s' % (aniso, tangent))
            return
    raise RuntimeError('M_Char_Hair compile errors (all attempts): %s' % last)


def build_eye():
    white_c = default_asset('T_CBJQ_White_sRGB')
    white_l = default_asset('T_CBJQ_White_Linear')
    mat, path = new_master('M_Char_Eye', SM.MSM_CLEAR_COAT, unreal.BlendMode.BLEND_OPAQUE, False)
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -320)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -100)
    base = g.mul(d, 'RGB', tint, 'RGB', -860, -300)
    g.prop(base, 'RGB', MP.MP_BASE_COLOR)

    rt = g.tex('RoughnessTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 180)
    rscale = g.scalar('RoughnessScale', 1.0, -1300, 400)
    rough = g.mul(rt, 'R', rscale, '', -820, 200)
    g.prop(rough, '', MP.MP_ROUGHNESS)
    spec = g.scalar('Specular', 0.85, -820, 380)
    g.prop(spec, '', MP.MP_SPECULAR)

    glow = g.scalar('IrisGlow', 0.06, -1300, 560)
    e1 = g.mul(d, 'RGB', glow, '', -860, 520)
    fres = g.node(unreal.MaterialExpressionFresnel, -1300, 760)
    cs = g.scalar('CatchlightStrength', 0.10, -1300, 900)
    cc = g.vector('CatchlightColor', (1.0, 0.97, 0.90, 1.0), -1300, 1000)
    e2a = g.mul(fres, '', cs, '', -900, 800)
    e2b = g.mul(e2a, '', cc, 'RGB', -640, 860)
    e = g.add(e1, 'RGB', e2b, 'RGB', -360, 600)
    g.prop(e, 'RGB', MP.MP_EMISSIVE_COLOR)

    cc_ok = False
    clearcoat = g.scalar('ClearCoat', 0.6, -1300, 1300)
    ccrough = g.scalar('ClearCoatRoughness', 0.06, -1300, 1420)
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
            raise RuntimeError('M_Char_Eye compile errors: %s' % errs)
    save_asset(mat)
    REPORT['masters']['M_Char_Eye'] = {'path': path, 'mode': mode, 'clearcoat_links': bool(cc_ok), 'compileErrors': errs}
    if errs:
        raise RuntimeError('M_Char_Eye compile errors: %s' % errs)
    log('M_Char_Eye ok mode=%s' % mode)


def import_derived():
    tasks = []
    meta = []
    for girl in GIRLS:
        dest = '%s/%s/Derived' % (BASE, girl)
        prefix = 'T_Char_%s_' % girl
        for fn in sorted(os.listdir(DERIVED_SRC)):
            if not fn.startswith(prefix) or not fn.lower().endswith('.png'):
                continue
            stem = os.path.splitext(fn)[0]
            t = unreal.AssetImportTask()
            t.filename = os.path.join(DERIVED_SRC, fn)
            t.destination_path = dest
            t.destination_name = stem
            t.automated = True
            t.replace_existing = True
            t.save = True
            tasks.append(t)
            meta.append((girl, stem, fn, dest + '/' + stem))
    if tasks:
        tools.import_asset_tasks(tasks)
    tex = {}
    for girl, stem, fn, path in meta:
        a = unreal.load_asset(path) if eal.does_asset_exist(path) else None
        item = {'girl': girl, 'asset': path, 'source': fn, 'imported': a is not None}
        if a is None:
            REPORT['errors'].append('derived texture import failed: ' + path)
        else:
            try:
                item['compression'] = str(a.get_editor_property('compression_settings'))
                item['srgb'] = bool(a.get_editor_property('srgb'))
            except Exception as e:
                item['error'] = str(e)
            tex[stem] = a
        REPORT['imported'].append(item)
    return tex


def load_flat_normal():
    cand = [DEFAULTS_DIR + '/T_CBJQ_FlatNormal', '/Engine/EngineMaterials/DefaultNormal']
    for p in cand:
        a = unreal.load_asset(p) if eal.does_asset_exist(p) else None
        if a is not None:
            return a
    for p in cand:
        try:
            a = unreal.load_asset(p)
            if a is not None:
                return a
        except Exception:
            pass
    raise RuntimeError('flat normal texture not found')


def set_mi(mi, parent, textures, scalars, vectors):
    mel.set_material_instance_parent(mi, parent)
    ok = {'textures': {}, 'scalars': {}, 'vectors': {}}
    for k, v in textures.items():
        if v is None:
            ok['textures'][k] = False
            REPORT['errors'].append('%s texture param %s is None' % (mi.get_name(), k))
            continue
        r = bool(mel.set_material_instance_texture_parameter_value(mi, k, v))
        ok['textures'][k] = r
        if not r:
            REPORT['errors'].append('%s set texture %s failed' % (mi.get_name(), k))
    for k, v in scalars.items():
        r = bool(mel.set_material_instance_scalar_parameter_value(mi, k, float(v)))
        ok['scalars'][k] = round(float(v), 4) if r else 'FAIL'
        if not r:
            REPORT['errors'].append('%s set scalar %s failed' % (mi.get_name(), k))
    for k, v in vectors.items():
        lc = unreal.LinearColor(float(v[0]), float(v[1]), float(v[2]), float(v[3]) if len(v) > 3 else 1.0)
        r = bool(mel.set_material_instance_vector_parameter_value(mi, k, lc))
        ok['vectors'][k] = [round(float(x), 4) for x in v] if r else 'FAIL'
        if not r:
            REPORT['errors'].append('%s set vector %s failed' % (mi.get_name(), k))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    return ok


def apply_mis(tex, flat_n):
    skin = unreal.load_asset(MAT_DIR + '/M_Char_Skin')
    hair = unreal.load_asset(MAT_DIR + '/M_Char_Hair')
    eye = unreal.load_asset(MAT_DIR + '/M_Char_Eye')
    if not all([skin, hair, eye]):
        raise RuntimeError('new masters missing')

    def D(girl, stem):
        return tex.get('T_Char_%s_%s' % (girl, stem))

    for girl in GIRLS:
        tune = SKIN_TUNE[girl]
        spec = MI_PATHS[girl]
        base_dir = spec['dir']

        # --- skin: face (2 MIs) ---
        for name in spec['face']:
            mi = unreal.load_asset(base_dir + '/' + name)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + base_dir + '/' + name)
                continue
            diffuse = mel.get_material_instance_texture_parameter_value(mi, 'DiffuseTex')
            orig_normal = None
            try:
                orig_normal = mel.get_material_instance_texture_parameter_value(mi, 'NormalTex')
            except Exception:
                pass
            before_normal = str(orig_normal.get_path_name()) if orig_normal else None
            base_normal = orig_normal if (girl == 'girl001' and orig_normal is not None) else flat_n
            res = set_mi(mi, skin,
                         {'DiffuseTex': diffuse, 'NormalTex': base_normal,
                          'RoughnessTex': D(girl, 'FaceRough_r'), 'PoreNormalTex': D(girl, 'Pore_n'),
                          'BloodMaskTex': D(girl, 'FaceBlood_r')},
                         {'RoughnessScale': 1.0, 'Specular': tune['specular'], 'PoreStrength': tune['pore'],
                          'PoreTiling': 5.0, 'BloodStrength': 0.16, 'SubsurfaceStrength': 0.45,
                          'RimStrength': 0.02},
                         {'Tint': (tune['tint'][0], tune['tint'][1], tune['tint'][2], 1.0),
                          'WarmTint': (0.99, 0.90, 0.86, 1.0), 'SubsurfaceTint': (0.72, 0.36, 0.28, 1.0),
                          'RimTint': (1.0, 0.58, 0.42, 1.0)})
            REPORT['mis'].append({'girl': girl, 'group': 'skin_face', 'mi': base_dir + '/' + name,
                                  'before_normal': before_normal, **res})

        # --- skin: body00 (1 MI) ---
        for name in spec['body00']:
            mi = unreal.load_asset(base_dir + '/' + name)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + base_dir + '/' + name)
                continue
            diffuse = mel.get_material_instance_texture_parameter_value(mi, 'DiffuseTex')
            orig_normal = mel.get_material_instance_texture_parameter_value(mi, 'NormalTex')
            res = set_mi(mi, skin,
                         {'DiffuseTex': diffuse, 'NormalTex': orig_normal,
                          'RoughnessTex': D(girl, 'BodyRough_r'), 'PoreNormalTex': D(girl, 'BodyPore_n'),
                          'BloodMaskTex': D(girl, 'BodyBlood_r')},
                         {'RoughnessScale': 1.0, 'Specular': tune['body_specular'], 'PoreStrength': 0.65,
                          'PoreTiling': 8.0, 'BloodStrength': 0.14, 'SubsurfaceStrength': 0.38,
                          'RimStrength': 0.015},
                         {'Tint': (tune['tint'][0], tune['tint'][1], tune['tint'][2], 1.0),
                          'WarmTint': (0.99, 0.90, 0.86, 1.0), 'SubsurfaceTint': (0.72, 0.38, 0.30, 1.0),
                          'RimTint': (1.0, 0.58, 0.42, 1.0)})
            REPORT['mis'].append({'girl': girl, 'group': 'skin_body', 'mi': base_dir + '/' + name, **res})

        # --- hair (3 MIs incl. shadow overlay) ---
        for name in spec['hair']:
            mi = unreal.load_asset(base_dir + '/' + name)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + base_dir + '/' + name)
                continue
            diffuse = mel.get_material_instance_texture_parameter_value(mi, 'DiffuseTex')
            res = set_mi(mi, hair,
                         {'DiffuseTex': diffuse, 'NormalTex': D(girl, 'HairNormal_n')},
                         {'Roughness': HAIR_ROUGH[girl], 'Specular': 0.6, 'Anisotropy': 0.7, 'OpacityMask': 1.0},
                         {'Tint': (1.0, 1.0, 1.0, 1.0)})
            REPORT['mis'].append({'girl': girl, 'group': 'hair', 'mi': base_dir + '/' + name, **res})

        # --- eye (1 MI) ---
        for name in spec['eye']:
            mi = unreal.load_asset(base_dir + '/' + name)
            if mi is None:
                REPORT['errors'].append('MI missing: ' + base_dir + '/' + name)
                continue
            diffuse = mel.get_material_instance_texture_parameter_value(mi, 'DiffuseTex')
            res = set_mi(mi, eye,
                         {'DiffuseTex': diffuse, 'RoughnessTex': D(girl, 'EyeRough_r')},
                         {'RoughnessScale': 1.0, 'Specular': 0.85, 'IrisGlow': 0.06,
                          'CatchlightStrength': 0.10, 'ClearCoat': 0.6, 'ClearCoatRoughness': 0.06},
                         {'Tint': (1.0, 1.0, 1.0, 1.0), 'CatchlightColor': (1.0, 0.97, 0.90, 1.0)})
            REPORT['mis'].append({'girl': girl, 'group': 'eye', 'mi': base_dir + '/' + name, **res})


def run():
    try:
        tex = import_derived()
        flat_n = load_flat_normal()
        build_skin()
        build_hair()
        build_eye()
        apply_mis(tex, flat_n)
    except Exception:
        REPORT['errors'].append(traceback.format_exc())
    write_report()
    log('APPLY done ok=%s errors=%d mis=%d' % (not REPORT['errors'], len(REPORT['errors']), len(REPORT['mis'])))
    if REPORT['errors']:
        for e in REPORT['errors'][:12]:
            log('ERR ' + str(e)[:500])


if __name__ == '__main__':
    run()
