# -*- coding: utf-8 -*-
"""Character life V2 material layer: skin detail/oil/fine pores, hair fine/backlight, outfit weave/grain.

Run inside UnrealEditor-Cmd after make_character_life_textures.py:
    py G:/CBJQ_UE5/Pipeline/ue/character_life_materials.py
New versioned masters are M_Char_Skin_V2 / M_Char_Hair_V2 / M_Char_Outfit_V2; the 29 target MIs
(9 skin, 9 hair, 11 outfit) are reparented in place. Current state is saved once to
Evidence/m6/character_life/before_mi_state.json; rollback via Pipeline/ue/rollback_character_life.py.
Original textures and the cc791e5 masters / M_Char_Eye are untouched. Non-UE python script:
Pipeline/ue/make_character_life_textures.py.
"""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_life')
DERIVED = os.path.join(EVID, 'derived_src')
BASE = '/Game/CBJQ/Characters'
MAT_DIR = BASE + '/Materials'
DEFAULTS_DIR = '/Game/CBJQ/Generated/Materials/Defaults'
STATE_PATH = os.path.join(EVID, 'before_mi_state.json')
GIRLS = ('girl001', 'girl002', 'girl007')

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
SM = unreal.MaterialShadingModel
SAMPLER = unreal.MaterialSamplerType

REPORT = {'ok': False, 'errors': [], 'warnings': [], 'masters': {}, 'imported': [], 'mis': {}, 'captured': 0}

MI_PATHS = {
    'girl001': {
        'dir': '/Game/Girl001/ColorLookdev/Materials',
        'face': ['MI_UpgradeFace_girl001_face01_inst', 'MI_UpgradeFace_girl001_face01_inst_2'],
        'body00': ['MI_UpgradePBR_girl001_body00_inst'],
        'hair': ['MI_UpgradePBR_girl001_hair01_inst', 'MI_UpgradePBR_girl001_hair01_inst_2', 'MI_UpgradePBR_girl001_hair01_shadow_inst'],
        'cloth': ['MI_UpgradePBR_girl001_body01_inst', 'MI_UpgradePBR_girl001_body02_inst', 'MI_UpgradePBR_girl001_part01_inst', 'MI_UpgradePBR_girl001_part01_inst_2'],
    },
    'girl002': {
        'dir': '/Game/CBJQ/Operators/Materials',
        'face': ['MI_girl002_face01_inst', 'MI_girl002_face01_inst_2'],
        'body00': ['MI_girl002_body00_inst'],
        'hair': ['MI_girl002_hair01_inst', 'MI_girl002_hair01_inst_2', 'MI_girl002_hair01_shadow_inst'],
        'cloth': ['MI_girl002_body01_inst', 'MI_girl002_body01_metal_inst', 'MI_girl002_body02_inst', 'MI_girl002_body03_inst'],
    },
    'girl007': {
        'dir': '/Game/CBJQ/Operators/Materials',
        'face': ['MI_girl007_face01_inst', 'MI_girl007_face01_inst_2'],
        'body00': ['MI_girl007_body00_inst'],
        'hair': ['MI_girl007_hair01_inst', 'MI_girl007_hair01_inst_2', 'MI_girl007_hair01_shadow_inst'],
        'cloth': ['MI_girl007_body01_inst', 'MI_girl007_body01_metal_inst', 'MI_girl007_body02_inst'],
    },
}
CLOTH_VARIANT = {
    'MI_UpgradePBR_girl001_body01_inst': 'weave',
    'MI_UpgradePBR_girl001_body02_inst': 'weave',
    'MI_UpgradePBR_girl001_part01_inst': 'grain',
    'MI_UpgradePBR_girl001_part01_inst_2': 'grain',
    'MI_girl002_body01_inst': 'weave',
    'MI_girl002_body01_metal_inst': 'grain',
    'MI_girl002_body02_inst': 'weave',
    'MI_girl002_body03_inst': 'weave',
    'MI_girl007_body01_inst': 'weave',
    'MI_girl007_body01_metal_inst': 'grain',
    'MI_girl007_body02_inst': 'weave',
}
SKIN_TUNE = {
    'girl001': {'detail': 0.42, 'oil': 0.14, 'fine': 0.45},
    'girl002': {'detail': 0.45, 'oil': 0.15, 'fine': 0.48},
    'girl007': {'detail': 0.45, 'oil': 0.15, 'fine': 0.48},
}


def log(msg):
    unreal.log('CBJQ_CHARLIFE_MAT ' + str(msg))


def write_report():
    REPORT['ok'] = not REPORT['errors']
    with open(os.path.join(EVID, 'apply_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)


def pn(a):
    try:
        return a.get_path_name() if a else None
    except Exception:
        return str(a)


def default_asset(name):
    return unreal.load_asset(DEFAULTS_DIR + '/' + name)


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

    def _out_pins(self, ao):
        return [ao, ''] if ao else ['']

    def prop(self, a, ao, prop):
        for p in self._out_pins(ao):
            try:
                if mel.connect_material_property(a, p, prop):
                    return
            except Exception:
                continue
        raise RuntimeError('connect_material_property failed: %s' % prop)

    def try_prop(self, a, ao, prop):
        for p in self._out_pins(ao):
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

    def lerp(self, a, ao, b, bo, alpha, ao2, x=-400, y=0):
        n = self.node(unreal.MaterialExpressionLinearInterpolate, x, y)
        self.conn(a, ao, n, 'A'); self.conn(b, bo, n, 'B'); self.conn(alpha, ao2, n, 'Alpha')
        return n

    def normalize(self, vin, vo, x=-300, y=0):
        n = self.node(unreal.MaterialExpressionNormalize, x, y)
        if not self.try_conn(vin, vo, n, 'VectorInput'):
            self.conn(vin, vo, n, '')
        return n

    def tiled_sample(self, tex_node, tiling_node, x=-900, y=0):
        tc = self.node(unreal.MaterialExpressionTextureCoordinate, x, y)
        uv = self.mul(tc, '', tiling_node, '', x + 180, y + 80)
        if not self.try_conn(uv, '', tex_node, 'UVs'):
            return False
        return True


def import_derived():
    tasks = []
    meta = []
    if not os.path.isdir(DERIVED):
        raise RuntimeError('missing derived dir: ' + DERIVED)
    for fn in sorted(os.listdir(DERIVED)):
        if not fn.lower().endswith('.png'):
            continue
        stem = os.path.splitext(fn)[0]
        if stem in ('T_Char_ClothWeave_n', 'T_Char_LeatherGrain_n', 'T_Char_ClothRough_r'):
            dest = BASE + '/Shared/Derived'
        else:
            parts = stem.split('_')
            girl = parts[2] if len(parts) > 2 else ''
            if girl not in GIRLS:
                REPORT['warnings'].append('skip unrecognized derived: ' + fn)
                continue
            dest = '%s/%s/Derived' % (BASE, girl)
        t = unreal.AssetImportTask()
        t.filename = os.path.join(DERIVED, fn)
        t.destination_path = dest
        t.destination_name = stem
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
        meta.append((fn, stem, dest))
    if tasks:
        tools.import_asset_tasks(tasks)
    ok = True
    for fn, stem, dest in meta:
        if not eal.does_asset_exist(dest + '/' + stem):
            ok = False
            REPORT['errors'].append('derived texture import failed: %s/%s' % (dest, stem))
        REPORT['imported'].append({'source': fn, 'asset': dest + '/' + stem})
    log('imported %d derived maps ok=%s' % (len(meta), ok))


def T(path):
    a = unreal.load_asset(path)
    if a is None:
        REPORT['errors'].append('texture missing: ' + path)
    return a


def build_skin_v2():
    white_c = default_asset('T_CBJQ_White_sRGB')
    black_l = default_asset('T_CBJQ_Black_Linear')
    white_l = default_asset('T_CBJQ_White_Linear')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    sp = eal.load_asset(MAT_DIR + '/SP_Char_Skin') if eal.does_asset_exist(MAT_DIR + '/SP_Char_Skin') else None
    mat, path = new_master('M_Char_Skin_V2', SM.MSM_SUBSURFACE_PROFILE, unreal.BlendMode.BLEND_OPAQUE, False)
    mode = 'subsurface_profile'
    if sp is not None:
        try:
            mat.set_editor_property('subsurface_profile', sp)
        except Exception as e:
            REPORT['warnings'].append('skin_v2 subsurface_profile: %s' % e)
            mode = 'preintegrated'
    if sp is None or mode != 'subsurface_profile':
        mat.set_editor_property('shading_model', SM.MSM_PREINTEGRATED_SKIN)
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -420)
    warm = g.vector('WarmTint', (0.93, 0.72, 0.66, 1.0), -1300, -200)
    blood_t = g.tex('BloodMaskTex', black_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 20)
    bs = g.scalar('BloodStrength', 0.16, -1300, 220)
    blood = g.mul(blood_t, 'R', bs, '', -900, 40)
    warm_col = g.mul(d, 'RGB', warm, 'RGB', -900, -220)
    base = g.lerp(d, 'RGB', warm_col, 'RGB', blood, '', -600, -280)
    tint = g.vector('Tint', (1.0, 0.965, 0.935, 1.0), -900, -500)
    base_t = g.mul(base, 'RGB', tint, 'RGB', -320, -340)

    # multiplicative detail overlay: neutral 0.5 → factor 1.0; keeps mean skin colour unchanged
    detail = g.tex('DetailAlbedoTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -760)
    two = g.const(2.0, -1300, -580)
    dstr = g.scalar('DetailStrength', 0.40, -1300, -1060)
    detail2 = g.mul(detail, 'RGB', two, '', -1050, -780)
    base_shaded = g.mul(base_t, 'RGB', detail2, 'RGB', -850, -620)
    base_final = g.lerp(base_t, 'RGB', base_shaded, 'RGB', dstr, '', -120, -520)
    g.prop(base_final, 'RGB', MP.MP_BASE_COLOR)

    rough_t = g.tex('RoughnessTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 460)
    rscale = g.scalar('RoughnessScale', 1.0, -1300, 680)
    rough0 = g.mul(rough_t, 'R', rscale, '', -980, 480)
    oil_t = g.tex('OilMaskTex', black_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 860)
    oil_s = g.scalar('OilStrength', 0.14, -1300, 1060)
    oil_delta = g.mul(oil_t, 'R', oil_s, '', -1000, 880)
    zero = g.const(0.0, -900, 980)
    rough = g.lerp(rough0, '', zero, '', oil_delta, '', -640, 560)
    g.prop(rough, '', MP.MP_ROUGHNESS)

    spec = g.scalar('Specular', 0.42, -900, 1100)
    oil_spec = g.scalar('OilSpecBoost', 0.10, -1300, 1220)
    oil_spec_mul = g.mul(oil_t, 'R', oil_spec, '', -1050, 1240)
    spec_final = g.add(spec, '', oil_spec_mul, '', -600, 1120)
    g.prop(spec_final, '', MP.MP_SPECULAR)

    nbase = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 1400)
    npore = g.tex('PoreNormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 1660)
    tiling = g.scalar('PoreTiling', 5.0, -2100, 1760)
    g.tiled_sample(npore, tiling, -2150, 1600)
    pstr = g.scalar('PoreStrength', 0.70, -1300, 1960)
    pscaled = g.mul(npore, 'RGB', pstr, '', -1100, 1700)
    nfine = g.tex('FinePoreNormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 2220)
    fstr = g.scalar('FinePoreStrength', 0.45, -1300, 2440)
    ftiling = g.scalar('FinePoreTiling', 9.0, -2100, 2360)
    g.tiled_sample(nfine, ftiling, -2150, 2160)
    fscaled = g.mul(nfine, 'RGB', fstr, '', -1100, 2270)
    nsum1 = g.add(nbase, 'RGB', pscaled, 'RGB', -860, 1580)
    nsum = g.add(nsum1, 'RGB', fscaled, 'RGB', -620, 1740)
    nrm = g.normalize(nsum, '', -420, 1700)
    g.prop(nrm, '', MP.MP_NORMAL)

    sstint = g.vector('SubsurfaceTint', (0.72, 0.36, 0.28, 1.0), -1300, 2700)
    ssstr = g.scalar('SubsurfaceStrength', 0.45, -1300, 2900)
    ss_col = g.mul(d, 'RGB', sstint, 'RGB', -1050, 2720)
    ss_col2 = g.mul(ss_col, 'RGB', ssstr, '', -820, 2740)
    ss_linked = g.try_prop(ss_col2, 'RGB', getattr(MP, 'MP_SUBSURFACE_COLOR'))

    fres = g.node(unreal.MaterialExpressionFresnel, -1100, 3100)
    rim_s = g.scalar('RimStrength', 0.02, -900, 3220)
    rim_c = g.vector('RimTint', (1.0, 0.58, 0.42, 1.0), -900, 3320)
    rim_a = g.mul(fres, '', rim_s, '', -640, 3160)
    rim_b = g.mul(rim_a, '', rim_c, 'RGB', -400, 3200)
    g.prop(rim_b, '', MP.MP_EMISSIVE_COLOR)

    errs = compile_errors(mat)
    if errs and mode == 'subsurface_profile':
        try:
            mat.set_editor_property('shading_model', SM.MSM_PREINTEGRATED_SKIN)
            errs = compile_errors(mat)
            mode = 'preintegrated_retry'
        except Exception:
            pass
    if errs:
        raise RuntimeError('M_Char_Skin_V2 compile errors: %s' % errs)
    save_asset(mat)
    REPORT['masters']['M_Char_Skin_V2'] = {'path': path, 'mode': mode, 'subsurface_linked': ss_linked, 'compileErrors': errs}
    log('M_Char_Skin_V2 ok mode=%s' % mode)


def _try_hair_v2(aniso=True, tangent=True):
    white_c = default_asset('T_CBJQ_White_sRGB')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    mat, path = new_master('M_Char_Hair_V2', SM.MSM_DEFAULT_LIT, unreal.BlendMode.BLEND_MASKED, True)
    try:
        mat.set_editor_property('opacity_mask_clip_value', 0.333)
    except Exception:
        pass
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -360)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -140)
    base = g.mul(d, 'RGB', tint, 'RGB', -860, -340)
    g.prop(base, 'RGB', MP.MP_BASE_COLOR)
    om = g.scalar('OpacityMask', 1.0, -1300, 120)
    mask = g.mul(d, 'A', om, '', -860, 120)
    g.prop(mask, '', MP.MP_OPACITY_MASK)
    rough = g.scalar('Roughness', 0.34, -860, 280)
    g.prop(rough, '', MP.MP_ROUGHNESS)
    spec = g.scalar('Specular', 0.6, -860, 400)
    g.prop(spec, '', MP.MP_SPECULAR)

    ntex = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1600, 620)
    nfine = g.tex('FineNormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1600, 900)
    ftiling = g.scalar('HairFineTiling', 1.0, -1900, 1040)
    g.tiled_sample(nfine, ftiling, -1950, 840)
    fstr = g.scalar('HairFineStrength', 0.45, -1300, 1240)
    fscaled = g.mul(nfine, 'RGB', fstr, '', -1050, 960)
    nsum = g.add(ntex, 'RGB', fscaled, 'RGB', -800, 760)
    nrm = g.normalize(nsum, '', -560, 760)
    g.prop(nrm, '', MP.MP_NORMAL)

    linked = {'aniso': False, 'tangent': False}
    if aniso:
        a = g.scalar('Anisotropy', 0.7, -860, 1420)
        linked['aniso'] = g.try_prop(a, '', getattr(MP, 'MP_ANISOTROPY'))
        if not linked['aniso']:
            return mat, path, ['MP_ANISOTROPY link failed'], linked
    if tangent:
        ha = g.node(unreal.MaterialExpressionHairAttributes, -860, 1560)
        for pin in ('Tangent', ''):
            if g.try_prop(ha, pin, getattr(MP, 'MP_TANGENT')):
                linked['tangent'] = True
                break

    # Subtle hue-preserving backlight/tip sheen: diffuse colour * Fresnel * strength into Emissive.
    fres = g.node(unreal.MaterialExpressionFresnel, -1300, 1800)
    bls = g.scalar('BacklightStrength', 0.06, -1300, 1960)
    e1 = g.mul(fres, '', bls, '', -1050, 1840)
    e2 = g.mul(base, 'RGB', e1, '', -820, 1840)
    g.prop(e2, 'RGB', MP.MP_EMISSIVE_COLOR)
    errs = compile_errors(mat)
    return mat, path, errs, linked


def build_hair_v2():
    last = None
    for aniso, tangent in ((True, True), (True, False), (False, False)):
        mat, path, errs, linked = _try_hair_v2(aniso, tangent)
        last = (aniso, tangent, errs, linked)
        if not errs:
            save_asset(mat)
            REPORT['masters']['M_Char_Hair_V2'] = {'path': path, 'aniso': aniso, 'tangent': tangent, 'links': linked, 'compileErrors': errs}
            log('M_Char_Hair_V2 ok aniso=%s tangent=%s' % (aniso, tangent))
            return
    raise RuntimeError('M_Char_Hair_V2 compile errors (all attempts): %s' % last)


def build_outfit_v2():
    white_c = default_asset('T_CBJQ_White_sRGB')
    white_l = default_asset('T_CBJQ_White_Linear')
    flat_n = default_asset('T_CBJQ_FlatNormal')
    mat, path = new_master('M_Char_Outfit_V2', SM.MSM_DEFAULT_LIT, unreal.BlendMode.BLEND_OPAQUE, False)
    g = Graph(mat)
    d = g.tex('DiffuseTex', white_c, SAMPLER.SAMPLERTYPE_COLOR, -1300, -320)
    tint = g.vector('Tint', (1.0, 1.0, 1.0, 1.0), -1300, -100)
    base = g.mul(d, 'RGB', tint, 'RGB', -860, -300)
    g.prop(base, 'RGB', MP.MP_BASE_COLOR)

    rgh = g.scalar('Roughness', 0.55, -1300, 160)
    dr_t = g.tex('DetailRoughTex', white_l, SAMPLER.SAMPLERTYPE_MASKS, -1300, 380)
    two = g.const(2.0, -1300, 520)
    drs = g.scalar('DetailRoughStrength', 0.32, -1300, 620)
    dr2 = g.mul(dr_t, 'R', two, '', -1050, 420)
    one = g.const(1.0, -1050, 560)
    factor = g.lerp(one, '', dr2, '', drs, '', -850, 480)
    rough_final = g.mul(rgh, '', factor, '', -620, 300)
    g.prop(rough_final, '', MP.MP_ROUGHNESS)
    spec = g.scalar('Specular', 0.5, -860, 640)
    g.prop(spec, '', MP.MP_SPECULAR)

    ntex = g.tex('NormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 860)
    dnormal = g.tex('DetailNormalTex', flat_n, SAMPLER.SAMPLERTYPE_NORMAL, -1700, 1140)
    dtiling = g.scalar('DetailTiling', 4.0, -2050, 1300)
    g.tiled_sample(dnormal, dtiling, -2100, 1080)
    dns = g.scalar('DetailNormalStrength', 0.38, -1300, 1440)
    dn_scaled = g.mul(dnormal, 'RGB', dns, '', -1100, 1180)
    nsum = g.add(ntex, 'RGB', dn_scaled, 'RGB', -820, 980)
    nrm = g.normalize(nsum, '', -560, 980)
    g.prop(nrm, '', MP.MP_NORMAL)
    errs = compile_errors(mat)
    if errs:
        raise RuntimeError('M_Char_Outfit_V2 compile errors: %s' % errs)
    save_asset(mat)
    REPORT['masters']['M_Char_Outfit_V2'] = {'path': path, 'compileErrors': errs}
    log('M_Char_Outfit_V2 ok')


def all_target_mis():
    rows = []
    for girl in GIRLS:
        spec = MI_PATHS[girl]
        for group in ('face', 'body00', 'hair', 'cloth'):
            for name in spec[group]:
                rows.append((girl, group, spec['dir'] + '/' + name, name))
    return rows


def capture_state(path):
    mi = unreal.load_asset(path)
    if mi is None:
        raise RuntimeError('MI missing: ' + path)
    try:
        parent = mel.get_material_instance_parent(mi)
    except Exception:
        parent = mi.get_editor_property('parent')
    row = {'parent': pn(parent), 'textures': {}, 'scalars': {}, 'vectors': {}}
    for n in list(mel.get_texture_parameter_names(mi)):
        try:
            v = mel.get_material_instance_texture_parameter_value(mi, n)
            row['textures'][str(n)] = pn(v) if v else None
        except Exception:
            pass
    # Texture parameter names on an instance only list overrides; also probe known parent params.
    for n in ('DiffuseTex', 'NormalTex', 'RoughnessTex', 'PoreNormalTex', 'BloodMaskTex'):
        if n not in row['textures']:
            try:
                v = mel.get_material_instance_texture_parameter_value(mi, n)
                if v:
                    row['textures'][n] = pn(v)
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
    return row


def capture_all_once():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, 'r', encoding='utf-8-sig') as f:
            state = json.load(f)
        return state
    state = {'gm': 'pre-character_life (HEAD eefd4f3 / cc791e5)', 'mis': {}}
    for girl, group, path, name in all_target_mis():
        row = capture_state(path)
        row['group'] = group
        row['girl'] = girl
        state['mis'][path] = row
    with open(STATE_PATH, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    REPORT['captured'] = len(state['mis'])
    log('captured %d MI states -> %s' % (len(state['mis']), STATE_PATH))
    return state


def set_texture(mi, name, path):
    if not path:
        return False
    tex = T(path)
    if tex is None:
        return False
    return bool(mel.set_material_instance_texture_parameter_value(mi, name, tex))


def apply_state_and_overrides(mi, state, new_parent, tx_over, scalar_over, vector_over):
    mel.set_material_instance_parent(mi, new_parent)
    ok = True
    for k, v in state.get('textures', {}).items():
        if not set_texture(mi, k, v):
            REPORT['warnings'].append('%s keep texture %s failed/skipped' % (mi.get_name(), k))
    for k, v in tx_over.items():
        if not set_texture(mi, k, v):
            ok = False
            REPORT['errors'].append('%s new texture %s failed' % (mi.get_name(), k))
    for k, v in state.get('scalars', {}).items():
        try:
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        except Exception as e:
            REPORT['warnings'].append('%s keep scalar %s: %s' % (mi.get_name(), k, e))
    for k, v in scalar_over.items():
        if not bool(mel.set_material_instance_scalar_parameter_value(mi, k, float(v))):
            ok = False
            REPORT['errors'].append('%s new scalar %s failed' % (mi.get_name(), k))
    for k, v in state.get('vectors', {}).items():
        try:
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
        except Exception as e:
            REPORT['warnings'].append('%s keep vector %s: %s' % (mi.get_name(), k, e))
    for k, v in vector_over.items():
        if not bool(mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))):
            ok = False
            REPORT['errors'].append('%s new vector %s failed' % (mi.get_name(), k))
    mel.update_material_instance(mi)
    save_asset(mi)
    return ok


def apply_mis():
    skin = unreal.load_asset(MAT_DIR + '/M_Char_Skin_V2')
    hair = unreal.load_asset(MAT_DIR + '/M_Char_Hair_V2')
    outfit = unreal.load_asset(MAT_DIR + '/M_Char_Outfit_V2')
    if not all([skin, hair, outfit]):
        raise RuntimeError('V2 masters missing')
    with open(STATE_PATH, 'r', encoding='utf-8-sig') as f:
        state = json.load(f)['mis']

    for girl, group, path, name in all_target_mis():
        mi = unreal.load_asset(path)
        if mi is None:
            REPORT['errors'].append('MI missing: ' + path)
            continue
        st = state.get(path)
        if not st:
            REPORT['errors'].append('no captured state: ' + path)
            continue
        tx_over, sc_over, vec_over = {}, {}, {}
        if group == 'face':
            parent = skin
            tune = SKIN_TUNE[girl]
            tx_over = {
                'DetailAlbedoTex': '%s/%s/Derived/T_Char_%s_FaceDetail_d' % (BASE, girl, girl),
                'OilMaskTex': '%s/%s/Derived/T_Char_%s_OilMask_r' % (BASE, girl, girl),
                'FinePoreNormalTex': '%s/%s/Derived/T_Char_%s_PoreFine_n' % (BASE, girl, girl),
            }
            sc_over = {'DetailStrength': tune['detail'], 'OilStrength': tune['oil'], 'OilSpecBoost': 0.10,
                       'FinePoreStrength': tune['fine'], 'FinePoreTiling': 9.0}
        elif group == 'body00':
            parent = skin
            tune = SKIN_TUNE[girl]
            tx_over = {
                'DetailAlbedoTex': '%s/%s/Derived/T_Char_%s_FaceDetail_d' % (BASE, girl, girl),
                'OilMaskTex': '%s/%s/Derived/T_Char_%s_OilMask_r' % (BASE, girl, girl),
                'FinePoreNormalTex': '%s/%s/Derived/T_Char_%s_BodyPoreFine_n' % (BASE, girl, girl),
            }
            # body uses same detail overlay at lower strength; fine pores tile separately
            sc_over = {'DetailStrength': tune['detail'] * 0.55, 'OilStrength': tune['oil'] * 0.55, 'OilSpecBoost': 0.05,
                       'FinePoreStrength': tune['fine'] * 0.9, 'FinePoreTiling': 11.0}
        elif group == 'hair':
            parent = hair
            tx_over = {'FineNormalTex': '%s/%s/Derived/T_Char_%s_HairFine_n' % (BASE, girl, girl)}
            sc_over = {'HairFineTiling': 1.0, 'HairFineStrength': 0.45, 'BacklightStrength': 0.06}
        else:
            parent = outfit
            variant = CLOTH_VARIANT.get(name, 'weave')
            tex_n = 'T_Char_ClothWeave_n' if variant == 'weave' else 'T_Char_LeatherGrain_n'
            tx_over = {
                'DetailNormalTex': BASE + '/Shared/Derived/' + tex_n,
                'DetailRoughTex': BASE + '/Shared/Derived/T_Char_ClothRough_r',
            }
            sc_over = {'DetailTiling': 4.2 if variant == 'weave' else 3.0,
                       'DetailNormalStrength': 0.38 if variant == 'weave' else 0.32,
                       'DetailRoughStrength': 0.32, 'Specular': 0.5}
            vec_over = {'Tint': (1.0, 1.0, 1.0, 1.0)}
        ok = apply_state_and_overrides(mi, st, parent, tx_over, sc_over, vec_over)
        REPORT['mis'][path] = {'girl': girl, 'group': group, 'ok': ok, 'new_parent': pn(parent),
                               'textures': tx_over, 'scalars': sc_over, 'vectors': vec_over}
        log('MI %s -> %s ok=%s' % (name, parent.get_name() if parent else '?', ok))


def run():
    try:
        os.makedirs(EVID, exist_ok=True)
        import_derived()
        capture_all_once()
        build_skin_v2()
        build_hair_v2()
        build_outfit_v2()
        apply_mis()
    except Exception:
        REPORT['errors'].append(traceback.format_exc())
    write_report()
    log('APPLY done ok=%s errors=%d mis=%d' % (not REPORT['errors'], len(REPORT['errors']), len(REPORT['mis'])))


if __name__ == '__main__':
    run()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
