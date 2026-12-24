# -*- coding: utf-8 -*-
"""Build CBJQ master materials in UE 5.9.

Run inside UnrealEditor (see README). Masters live under
`/Game/CBJQ/Generated/Materials`. All graphs are approximations of the original
custom shaders (no custom node / ShadingModel chain reconstruction).
"""
import json
import os
import struct
import sys
import traceback
import zlib

import unreal

_HERE = os.path.dirname(os.path.abspath(globals().get('__file__', __file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from pipeline_logic import MASTER_DIR, MASTER_PARAMS, summarize_report, write_json_atomic  # noqa: E402

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DEFAULTS_DIR = MASTER_DIR + '/Defaults'

report = {'masters': {}, 'approximation': (
    'UE built-in shading models + standard nodes only; skin uses PreintegratedSkin with a weak '
    'Ramp_skin R linear-interp tint (RampStrength default 0.25), NOT the original custom skin/ramp shader; '
    'hair attempts Hair shading + Anisotropy then falls back to DefaultLit if compile/connect fails.'
), 'fallbacks': [], 'errors': []}


def _png_rgb(path, rgb):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    row = b'\x00' + bytes(bytearray(rgb)) * 4
    raw = row * 4
    ihdr = struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def ensure_default_textures():
    """Small local solid textures so parameter sampler types match defaults."""
    tmp_dir = os.path.join(unreal.Paths.project_saved_dir(), 'CBJQ_MatBuilder')
    os.makedirs(tmp_dir, exist_ok=True)
    specs = {
        'T_CBJQ_White_sRGB': ((255, 255, 255), 'color'),
        'T_CBJQ_White_Linear': ((255, 255, 255), 'mask'),
        'T_CBJQ_Black_Linear': ((0, 0, 0), 'mask'),
        'T_CBJQ_FlatNormal': ((128, 128, 255), 'normal'),
    }
    out = {}
    for name, (rgb, kind) in specs.items():
        path = DEFAULTS_DIR + '/' + name
        tex = eal.load_asset(path) if eal.does_asset_exist(path) else None
        if tex is None:
            png = os.path.join(tmp_dir, name + '.png')
            _png_rgb(png, rgb)
            task = unreal.AssetImportTask()
            task.filename = png
            task.destination_path = DEFAULTS_DIR
            task.destination_name = name
            task.automated = True
            task.replace_existing = True
            task.replace_existing_settings = True
            task.save = True
            at.import_asset_tasks([task])
            tex = eal.load_asset(path)
        if tex is None:
            raise RuntimeError('default texture import failed: ' + name)
        if kind == 'normal':
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property('srgb', False)
        elif kind == 'mask':
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            tex.set_editor_property('srgb', False)
        else:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property('srgb', True)
        eal.save_loaded_asset(tex, False)
        out[kind if name != 'T_CBJQ_Black_Linear' else 'black'] = tex
    return out


DEFAULTS = {}


def save_package(asset):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([asset.get_outermost()], False)
    except Exception:
        eal.save_loaded_asset(asset, False)


def compile_errors_of(mat):
    res = mel.recompile_material(mat)
    if isinstance(res, (list, tuple, set)):
        return [str(x) for x in res]
    if res is False:
        return ['recompile_material returned False']
    return []


class Graph(object):
    def __init__(self, mat):
        self.mat = mat
        self.ex = mel.create_material_expression

    def node(self, cls, x, y):
        return self.ex(self.mat, cls, x, y)

    def conn(self, a, ao, b, bi):
        if not mel.connect_material_expressions(a, ao, b, bi):
            raise RuntimeError('connect failed %s.%s -> %s.%s' % (type(a), ao, type(b), bi))

    def prop(self, a, ao, prop):
        if not mel.connect_material_property(a, ao, prop):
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

    def normal(self, strength_name='NormalStrength'):
        tex = self.tex('NormalMap', DEFAULTS['normal'], unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -1100, 420)
        strength = self.scalar(strength_name, 1.0, -1100, 660)
        mask = self.node(unreal.MaterialExpressionComponentMask, -880, 430)
        for k, v in (('r', True), ('g', True), ('b', False), ('a', False)):
            mask.set_editor_property(k, v)
        self.conn(tex, 'RGB', mask, '')
        xy = self.mul(mask, '', strength, '', -660, 460)
        app = self.node(unreal.MaterialExpressionAppendVector, -460, 460)
        self.conn(xy, '', app, 'A')
        self.conn(tex, 'B', app, 'B')
        norm = self.node(unreal.MaterialExpressionNormalize, -260, 460)
        if not mel.connect_material_expressions(app, '', norm, 'VectorInput'):
            if not mel.connect_material_expressions(app, '', norm, ''):
                raise RuntimeError('Normalize input connection failed')
        self.prop(norm, '', unreal.MaterialProperty.MP_NORMAL)

    def base_rough_spec(self, tex_param='DiffuseColor', rough_default=0.55, spec_default=0.5, tint=True):
        base = self.tex(tex_param, DEFAULTS['color'], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -1150, -360)
        out = base
        if tint:
            tv = self.vector('BaseColorTint', (1, 1, 1, 1), -1150, -130)
            out = self.mul(base, 'RGB', tv, 'RGB', -860, -280)
        self.prop(out, '', unreal.MaterialProperty.MP_BASE_COLOR)
        rough = self.scalar('Roughness', rough_default, -1100, 40)
        self.prop(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
        spec = self.scalar('Specular', spec_default, -1100, 160)
        self.prop(spec, '', unreal.MaterialProperty.MP_SPECULAR)
        return out, base


def new_master(name):
    path = MASTER_DIR + '/' + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if mat is None:
        mat = at.create_asset(name, MASTER_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property('two_sided', False)
    usage_ok = False
    used_prop = None
    for prop in ('used_with_skeletal_mesh', 'bUsedWithSkeletalMesh', 'b_used_with_skeletal_mesh'):
        try:
            mat.set_editor_property(prop, True)
            usage_ok = bool(mat.get_editor_property(prop))
            used_prop = prop
            if usage_ok:
                break
        except Exception:
            continue
    for mp in ('used_with_morph_targets', 'bUsedWithMorphTargets'):
        try:
            mat.set_editor_property(mp, True)
        except Exception:
            pass
    report.setdefault('usageFlags', {})[name] = {'ok': usage_ok, 'property': used_prop}
    if not usage_ok:
        raise RuntimeError('could not verify used_with_skeletal_mesh on ' + name)
    return mat, path


def build_skin(mat):
    mat.set_editor_property('shading_model', getattr(unreal.MaterialShadingModel, 'MSM_PREINTEGRATED_SKIN',
                                                     unreal.MaterialShadingModel.MSM_SUBSURFACE))
    g = Graph(mat)
    base, raw_base = g.base_rough_spec('DiffuseColor', 0.55, 0.35, False)
    tint = g.vector('BaseColorTint', (1, 1, 1, 1), -1150, -160)
    tinted = g.mul(base, 'RGB', tint, 'RGB', -820, -280)
    shadow_tint = g.vector('ShadowTint', (0.82, 0.70, 0.72, 1), -1150, -30)
    shadow_col = g.mul(tinted, '', shadow_tint, 'RGB', -620, -200)
    ramp = g.tex('Ramp_skin', DEFAULTS['black'], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -1350, 140)
    ramp_scale = g.scalar('RampStrength', 0.25, -1150, 250)
    ramp_alpha = g.mul(ramp, 'R', ramp_scale, '', -880, 170)
    lerp = g.node(unreal.MaterialExpressionLinearInterpolate, -380, -160)
    g.conn(tinted, '', lerp, 'A')
    g.conn(shadow_col, '', lerp, 'B')
    g.conn(ramp_alpha, '', lerp, 'Alpha')
    # MP_BASE_COLOR pin link is replaced by this final connection (lerp result).
    g.prop(lerp, '', unreal.MaterialProperty.MP_BASE_COLOR)
    ss_tint = g.vector('SubsurfaceColor', (0.80, 0.35, 0.28, 1), -1100, 260)
    ss_str = g.scalar('SubsurfaceStrength', 0.25, -1100, 330)
    ss_col = g.mul(ss_tint, 'RGB', ss_str, '', -620, 290)
    g.prop(ss_col, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    g.normal('NormalStrength')
    fres = g.node(unreal.MaterialExpressionFresnel, -1100, 920)
    rng = g.scalar('RimLightRange', 4.0, -1300, 960)
    for pin in ('Exponent', ''):
        if mel.connect_material_expressions(rng, '', fres, pin):
            break
    rim_str = g.scalar('RimLightIntensity', 0.03, -1100, 1080)
    rim_a = g.mul(fres, '', rim_str, '', -800, 960)
    rim_tint = g.vector('RimTint', (1.0, 0.65, 0.55, 1), -1100, 1200)
    rim_b = g.mul(rim_a, '', rim_tint, 'RGB', -560, 1000)
    g.prop(rim_b, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)


def build_character(mat):
    g = Graph(mat)
    g.base_rough_spec('DiffuseColor', 0.55, 0.5, True)
    # Re-link MP_ROUGHNESS to RoughnessMap.R * Roughness (default map white R=1 -> pure Roughness scalar).
    rough_tex = g.tex('RoughnessMap', DEFAULTS['mask'], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -1100, 140)
    rough_param = g.scalar('Roughness', 0.55, -1100, 260)
    rmul = g.mul(rough_tex, 'R', rough_param, '', -600, 150)
    g.prop(rmul, '', unreal.MaterialProperty.MP_ROUGHNESS)
    metal_tex = g.tex('MetallicMap', DEFAULTS['black'], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -1100, 820)
    metal_s = g.scalar('Metallic', 0.0, -1100, 940)
    madd = g.add(metal_tex, 'R', metal_s, '', -580, 880)
    # Default black map -> R=0 -> pure scalar Metallic (default 0).
    g.prop(madd, '', unreal.MaterialProperty.MP_METALLIC)
    ao_tex = g.tex('AOMap', DEFAULTS['mask'], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -1100, 1120)
    g.prop(ao_tex, 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    g.normal()


def build_hair(mat, use_hair_model):
    if use_hair_model and hasattr(unreal.MaterialShadingModel, 'MSM_HAIR'):
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_HAIR)
    g = Graph(mat)
    base, _ = g.base_rough_spec('BaseColor', 0.42, 0.5, True)
    aniso = g.scalar('Anisotropy', 0.5, -700, 180)
    linked = False
    if use_hair_model:
        prop = getattr(unreal.MaterialProperty, 'MP_ANISOTROPY', None)
        if prop is not None:
            try:
                linked = bool(mel.connect_material_property(aniso, '', prop))
            except Exception:
                linked = False
    if use_hair_model and not linked:
        raise RuntimeError('Anisotropy property not supported; trigger DefaultLit fallback')
    g.normal()


def build_eye(mat):
    Graph(mat).base_rough_spec('DiffuseColor', 0.2, 0.6, True)
    Graph(mat).normal()


def build_face_decal(mat):
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('two_sided', True)
    g = Graph(mat)
    base, _ = g.base_rough_spec('DiffuseColor', 0.5, 0.3, True)
    op = g.scalar('Opacity', 0.5, -700, 200)
    g.prop(op, '', unreal.MaterialProperty.MP_OPACITY)


def build_world(mat, masked):
    g = Graph(mat)
    base, raw = g.base_rough_spec('DiffuseColor', 0.8, 0.5, True)
    # RoughnessMap.R * Roughness (default linear white R=1 -> scalar Roughness).
    rtex = g.tex('RoughnessMap', DEFAULTS['mask'], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -1100, 140)
    rough_param = g.scalar('Roughness', 0.8, -1100, 260)
    g.prop(g.mul(rtex, 'R', rough_param, '', -620, 160), '', unreal.MaterialProperty.MP_ROUGHNESS)
    metallic = g.scalar('Metallic', 0.0, -700, 820)
    g.prop(metallic, '', unreal.MaterialProperty.MP_METALLIC)
    g.normal()
    if masked:
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property('two_sided', True)
        mat.set_editor_property('opacity_mask_clip_value', 0.333)
        om = g.scalar('OpacityMask', 1.0, -700, 1150)
        mul_a = g.mul(raw, 'A', om, '', -420, 1150)
        g.prop(mul_a, '', unreal.MaterialProperty.MP_OPACITY_MASK)


def _verify_declared_params(name):
    # Character graph uses Roughness parameter node; world uses Roughness scalar from base_rough_spec.
    expected = MASTER_PARAMS[name]
    return expected


BUILDERS = {
    'M_CBJQ_Skin': build_skin,
    'M_CBJQ_Character': build_character,
    'M_CBJQ_Hair': build_hair,
    'M_CBJQ_Eye': build_eye,
    'M_CBJQ_FaceDecal': build_face_decal,
    'M_CBJQ_WorldOpaque': lambda m: build_world(m, False),
    'M_CBJQ_WorldMasked': lambda m: build_world(m, True),
}


def build_one(name, defaults):
    global DEFAULTS
    DEFAULTS = defaults
    mat, path = new_master(name)
    entry = {'path': path, 'fallback': None}
    if name == 'M_CBJQ_Hair':
        try:
            build_hair(mat, True)
            errs = compile_errors_of(mat)
            if errs:
                raise RuntimeError('Hair/Anisotropy compile errors: %s' % errs)
        except Exception as ex:
            fallback_reason = str(ex)
            mel.delete_all_material_expressions(mat)
            mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
            build_hair(mat, False)
            entry['fallback'] = 'DefaultLit without Anisotropy: ' + fallback_reason
            report['fallbacks'].append({'material': name, 'fallback': entry['fallback']})
            errs = compile_errors_of(mat)
    else:
        BUILDERS[name](mat)
        errs = compile_errors_of(mat)
    entry['compileErrors'] = errs
    save_package(mat)
    report['masters'][name] = entry
    if errs:
        raise RuntimeError('master %s failed compile: %s' % (name, errs))
    unreal.log('CBJQ_MASTER_OK ' + name)


def run():
    report_path = os.environ.get('CBJQ_PY_REPORT', '').strip() or os.path.join(
        unreal.Paths.project_saved_dir(), 'material_builder_report.json')
    try:
        defaults = ensure_default_textures()
        for name in MASTER_PARAMS:
            try:
                build_one(name, defaults)
            except Exception:
                report['errors'].append({'material': name, 'trace': traceback.format_exc()})
    except Exception:
        report['errors'].append({'stage': 'defaults', 'trace': traceback.format_exc()})
    updated_mis = 0
    for p in eal.list_assets('/Game/CBJQ/Operators/Materials', recursive=True, include_folder=False):
        try:
            obj = eal.load_asset(p)
            if isinstance(obj, unreal.MaterialInstanceConstant):
                mel.update_material_instance(obj)
                eal.save_loaded_asset(obj, False)
                updated_mis += 1
        except Exception as exm:
            report['errors'].append({'mi_refresh_error': p, 'trace': str(exm)})
    report['updatedMIsAfterUsageFlags'] = updated_mis
    summarize_report(report)
    write_json_atomic(report_path, report)
    unreal.log('CBJQ_MATERIAL_BUILD_DONE ok=%s errors=%d' % (report['ok'], len(report['errors'])))
    return report


if __name__ == '__main__':
    run()
