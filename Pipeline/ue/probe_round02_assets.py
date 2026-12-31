# -*- coding: utf-8 -*-
"""Round 02 contact-shadow asset probe (AssetRegistry only, no disk scan).

Lists Material / MaterialInstance / Texture assets under /Game/CBJQ, /Engine/EngineMaterials and
/Engine/EngineResources whose names match shadow/soft/gradient/radial/glow/blob/dot/circle/fade/alpha,
plus every Material under /Game/CBJQ with BlendMode/ShadingModel/Domain so translucent/unlit world
candidates are visible. Writes asset_probe.json next to the round02 evidence folder.
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round02-contact')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'asset_probe.json')
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'keywords': [],
          'keyword_hits_materials': [], 'keyword_hits_textures': [], 'all_cbjq_materials': [],
          'engine_materials_sample': [], 'notes': []}
KEYWORDS = ['shadow', 'soft', 'gradient', 'radial', 'glow', 'blob', 'dot', 'circle', 'fade', 'alpha']


def log(m):
    unreal.log('CBJQ_PROBE ' + str(m))


def enum_name(v):
    try:
        return str(v)
    except Exception:
        return '?'


def material_info(mat):
    info = {'path': mat.get_path_name(), 'class': mat.get_class().get_name()}
    for prop in ('blend_mode', 'shading_model', 'material_domain', 'two_sided', 'opacity_mask_clip_value'):
        try:
            info[prop] = enum_name(mat.get_editor_property(prop))
        except Exception as e:
            info[prop] = 'ERR:%s' % e
    try:
        info['tex_params'] = [str(n) for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(mat)]
    except Exception as e:
        info['tex_params'] = 'ERR:%s' % e
    try:
        info['scalar_params'] = [str(n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(mat)]
    except Exception as e:
        info['scalar_params'] = 'ERR:%s' % e
    try:
        info['vector_params'] = [str(n) for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(mat)]
    except Exception as e:
        info['vector_params'] = 'ERR:%s' % e
    try:
        info['used_textures'] = [t.get_path_name() for t in unreal.MaterialEditingLibrary.get_used_textures(mat) if t]
    except Exception as e:
        info['used_textures'] = 'ERR:%s' % e
    if isinstance(mat, unreal.MaterialInstance):
        try:
            base = mat.get_base_material()
            info['parent'] = base.get_path_name() if base else None
        except Exception as e:
            info['parent'] = 'ERR:%s' % e
        try:
            tp = {}
            for n in (info.get('tex_params') or []):
                try:
                    v = mat.get_texture_parameter_value(n)
                    tp[n] = v.get_path_name() if v else None
                except Exception as e:
                    tp[n] = 'ERR:%s' % e
            info['tex_values'] = tp
        except Exception:
            pass
    return info


def texture_info(tex):
    info = {'path': tex.get_path_name(), 'class': tex.get_class().get_name()}
    for prop in ('compression_settings', 'lod_group', 'srgb', 'never_stream'):
        try:
            info[prop] = enum_name(tex.get_editor_property(prop))
        except Exception as e:
            info[prop] = None
    try:
        info['size'] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    except Exception:
        pass
    return info


def main():
    REPORT['keywords'] = KEYWORDS
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    reg.scan_paths_synchronous(['/Game/CBJQ'], force_rescan=False)
    try:
        reg.scan_paths_synchronous(['/Engine/EngineMaterials', '/Engine/EngineResources'], force_rescan=False)
    except Exception as e:
        REPORT['notes'].append('engine scan: %r' % e)

    def collect(path):
        try:
            return list(reg.get_assets_by_path(path, recursive=True))
        except Exception as e:
            REPORT['errors'].append('%s: %r' % (path, e))
            return []

    cbjq = collect('/Game/CBJQ')
    engine = collect('/Engine/EngineMaterials') + collect('/Engine/EngineResources')
    REPORT['counts'] = {'cbjq_assets': len(cbjq), 'engine_assets': len(engine)}
    log('cbjq_assets=%d engine_assets=%d' % (len(cbjq), len(engine)))

    mat_classes = ('Material', 'MaterialInstanceConstant', 'MaterialInstance', 'MaterialFunction')
    for ad in cbjq + engine:
        ap = str(ad.package_name)
        an = str(ad.asset_name)
        cls = str(ad.asset_class_path.asset_name) if hasattr(ad, 'asset_class_path') else ''
        low = ap.lower() + '/' + an.lower()
        is_mat = any(c.lower() in cls.lower() for c in ('Material',))
        is_tex = 'Texture' in cls
        if is_mat and ap.startswith('/Game/CBJQ'):
            REPORT['all_cbjq_materials'].append({'path': ap, 'name': an, 'class': cls})
        if is_mat or is_tex:
            if any(k in low for k in KEYWORDS):
                try:
                    asset = ad.get_asset()
                    if not asset:
                        asset = unreal.load_asset(ap)
                    if asset is None:
                        entry = {'path': ap, 'name': an, 'class': cls, 'load': 'missing'}
                    elif is_mat:
                        entry = material_info(asset)
                    else:
                        entry = texture_info(asset)
                except Exception as e:
                    entry = {'path': ap, 'name': an, 'class': cls, 'error': repr(e)}
                if is_mat:
                    REPORT['keyword_hits_materials'].append(entry)
                else:
                    REPORT['keyword_hits_textures'].append(entry)
        if ap.startswith('/Engine/EngineMaterials') and is_mat:
            REPORT['engine_materials_sample'].append({'path': ap, 'name': an, 'class': cls})

    # Engine textures with gradient/white/black names that could serve as default masks.
    for ad in engine:
        ap = str(ad.package_name)
        an = str(ad.asset_name)
        cls = str(ad.asset_class_path.asset_name) if hasattr(ad, 'asset_class_path') else ''
        if 'Texture' in cls and any(k in an.lower() for k in ('white', 'black', 'gray', 'grey', 'default', 'gradient', 'radial')):
            try:
                asset = ad.get_asset() or unreal.load_asset(ap)
                REPORT.setdefault('engine_textures_useful', []).append(texture_info(asset) if asset else {'path': ap, 'load': 'missing'})
            except Exception as e:
                REPORT.setdefault('engine_textures_useful', []).append({'path': ap, 'error': repr(e)})

    log('hits mats=%d tex=%d cbjq_mats=%d' % (
        len(REPORT['keyword_hits_materials']), len(REPORT['keyword_hits_textures']), len(REPORT['all_cbjq_materials'])))
    # Compact log of the material hits so the run log itself carries the evidence.
    for e in REPORT['keyword_hits_materials']:
        log('MAT %s blend=%s shade=%s domain=%s parent=%s tex=%s scalar=%s' % (
            e.get('path'), e.get('blend_mode'), e.get('shading_model'), e.get('material_domain'),
            e.get('parent'), e.get('tex_params'), e.get('scalar_params')))
    for e in REPORT['keyword_hits_textures']:
        log('TEX %s size=%s' % (e.get('path'), e.get('size')))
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
