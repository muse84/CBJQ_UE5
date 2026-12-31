# -*- coding: utf-8 -*-
"""Round 02 follow-up probe: inspect specific world/VFX/engine candidate materials in detail."""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round02-contact')
OUT = os.path.join(OUT_DIR, 'asset_probe2.json')
TARGETS = [
    '/Game/CBJQ/VFX/M_CBJQ_VFX',
    '/Game/CBJQ/VFX/M_CBJQ_VFX_Ring',
    '/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_FaceDecal',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_WorldMasked',
    '/Game/CBJQ/MainUI/M_MainBG',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Character',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Skin',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Hair',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Eye',
    '/Engine/EngineMaterials/DefaultDeferredDecalMaterial',
    '/Engine/EngineMaterials/DefaultDecalMaterial',
    '/Engine/EngineMaterials/DefaultMaterial',
    '/Engine/EngineMaterials/WorldGridMaterial',
    '/Engine/EngineMaterials/DefaultParticle',
    '/Engine/EngineMaterials/EmissiveMeshMaterial',
    '/Engine/EngineMaterials/Widget3DPassThrough_Translucent',
    '/Engine/EngineMaterials/DefaultTextMaterialTranslucent',
    '/Engine/EngineMaterials/M_Grid',
    '/Engine/BasicShapes/Plane',
]
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'materials': [], 'vfx_assets': [], 'mainui_assets': [], 'textures_extra': []}


def log(m):
    unreal.log('CBJQ_PROBE2 ' + str(m))


def s(v):
    try:
        return str(v)
    except Exception:
        return '?'


def describe(path):
    info = {'path': path}
    try:
        obj = unreal.load_asset(path)
    except Exception as e:
        info['error'] = repr(e)
        return info
    if obj is None:
        info['error'] = 'not_found'
        return info
    info['class'] = obj.get_class().get_name()
    base = obj
    if isinstance(obj, unreal.MaterialInstance):
        try:
            info['parent'] = obj.get_base_material().get_path_name() if obj.get_base_material() else None
        except Exception as e:
            info['parent'] = 'ERR:%s' % e
        try:
            base = obj.get_base_material() or obj
        except Exception:
            pass
        try:
            info['scalar_values'] = {str(n): obj.get_scalar_parameter_value(n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(obj)}
        except Exception as e:
            info['scalar_values'] = 'ERR:%s' % e
        try:
            tv = {}
            for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(obj):
                v = obj.get_texture_parameter_value(n)
                tv[str(n)] = v.get_path_name() if v else None
            info['tex_values'] = tv
        except Exception as e:
            info['tex_values'] = 'ERR:%s' % e
        try:
            vv = {}
            for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(obj):
                v = obj.get_vector_parameter_value(n)
                vv[str(n)] = [round(v.r, 4), round(v.g, 4), round(v.b, 4), round(v.a, 4)] if v else None
            info['vector_values'] = vv
        except Exception as e:
            info['vector_values'] = 'ERR:%s' % e
    if isinstance(base, unreal.Material):
        for prop in ('blend_mode', 'shading_model', 'material_domain', 'two_sided', 'opacity_mask_clip_value', 'material_decals'):
            try:
                info['base_' + prop] = s(base.get_editor_property(prop))
            except Exception as e:
                info['base_' + prop] = 'ERR'
        try:
            info['tex_params'] = [str(n) for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(base)]
        except Exception as e:
            info['tex_params'] = 'ERR:%s' % e
        try:
            info['scalar_params'] = [str(n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(base)]
        except Exception as e:
            info['scalar_params'] = 'ERR:%s' % e
        try:
            info['vector_params'] = [str(n) for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(base)]
        except Exception as e:
            info['vector_params'] = 'ERR:%s' % e
        try:
            info['used_textures'] = [t.get_path_name() for t in unreal.MaterialEditingLibrary.get_used_textures(base) if t]
        except Exception as e:
            info['used_textures'] = 'ERR'
        try:
            info['is_default_loaded'] = bool(base.get_editor_property('blend_mode'))
        except Exception:
            pass
    return info


def main():
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for p in TARGETS:
        e = describe(p)
        REPORT['materials'].append(e)
        log('MAT %s class=%s parent=%s blend=%s shade=%s domain=%s twosided=%s tex_params=%s scalar_params=%s vector_params=%s tex_values=%s scalar_values=%s vector_values=%s used=%s err=%s' % (
            p, e.get('class'), e.get('parent'), e.get('base_blend_mode'), e.get('base_shading_model'), e.get('base_material_domain'), e.get('base_two_sided'),
            e.get('tex_params'), e.get('scalar_params'), e.get('vector_params'), e.get('tex_values'), e.get('scalar_values'), e.get('vector_values'), e.get('used_textures'), e.get('error')))
    for path, key in (('/Game/CBJQ/VFX', 'vfx_assets'), ('/Game/CBJQ/Generated/Materials', 'mainui_assets'), ('/Game/CBJQ/MainUI', 'mainui_assets')):
        try:
            for ad in reg.get_assets_by_path(path, recursive=True):
                cls = str(ad.asset_class_path.asset_name) if hasattr(ad, 'asset_class_path') else ''
                if 'StaticMesh' in cls or 'SkeletalMesh' in cls or 'Material' in cls or 'Texture' in cls:
                    REPORT[key].append({'path': str(ad.package_name), 'class': cls})
        except Exception as e:
            REPORT['errors'].append('%s: %r' % (path, e))
    # Extra textures: VFX textures and radial-ish textures under /Game/CBJQ/VFX and /Game/CBJQ/Generated
    for ad in reg.get_assets_by_path('/Game/CBJQ/VFX', recursive=True):
        cls = str(ad.asset_class_path.asset_name) if hasattr(ad, 'asset_class_path') else ''
        if 'Texture' in cls:
            try:
                t = unreal.load_asset(str(ad.package_name))
                REPORT['textures_extra'].append({'path': str(ad.package_name), 'size': [t.blueprint_get_size_x(), t.blueprint_get_size_y()] if t else None})
            except Exception as e:
                REPORT['textures_extra'].append({'path': str(ad.package_name), 'error': repr(e)})
    # BasicShapes mesh bounds (validates the plane is 100x100 and its orientation/normal axis)
    try:
        plane = unreal.load_asset('/Engine/BasicShapes/Plane')
        b = plane.get_bounds() if plane else None
        REPORT['engine_plane_bounds'] = {'origin': [b.origin.x, b.origin.y, b.origin.z], 'extent': [b.box_extent.x, b.box_extent.y, b.box_extent.z]} if b else None
    except Exception as e:
        REPORT['engine_plane_bounds'] = 'ERR:%r' % e
    REPORT['ok'] = True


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
