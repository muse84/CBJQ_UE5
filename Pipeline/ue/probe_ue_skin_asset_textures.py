# -*- coding: utf-8 -*-
"""UE skin asset texture probe: records the SkinC/weak girl001 skin MI mask textures (and all skin textures)
with srgb / compression / size / disk path / file size / SHA256. Output: texture_probe_<TAG>.json."""
import hashlib
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
TAG = os.environ.get('CBJQ_SKIN_PROBE_TAG', 'before')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-ue-skin-asset')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'texture_probe_%s.json' % TAG)
MEL = unreal.MaterialEditingLibrary
REPORT = {'ok': False, 'tag': TAG, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [],
          'textures': {}, 'mis': {}, 'masks_linear_srgb_true': [], 'material_mask_params': {}}


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def disk_info(pkg_path):
    rel = pkg_path.replace('/Game/', '')
    base = os.path.join(ROOT, 'CBJQ', 'Content', rel.replace('/', os.sep) + '.uasset')
    d = {'uasset': base, 'exists': os.path.exists(base)}
    if d['exists']:
        d['size'] = os.path.getsize(base)
        h = hashlib.sha256()
        with open(base, 'rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                h.update(chunk)
        d['sha256'] = h.hexdigest()
        # companion files (uexp/ubulk) if present
        comp = {}
        for ext in ('.uexp', '.ubulk', '.uptnl'):
            cp = base[:-len('.uasset')] + ext
            if os.path.exists(cp):
                hh = hashlib.sha256()
                with open(cp, 'rb') as f:
                    for chunk in iter(lambda: f.read(1024 * 1024), b''):
                        hh.update(chunk)
                comp[os.path.basename(cp)] = {'size': os.path.getsize(cp), 'sha256': hh.hexdigest()}
        if comp:
            d['companions'] = comp
    return d


def probe_texture(path):
    row = {'path': path}
    try:
        t = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        return row
    if not t:
        row['error'] = 'not_found'
        return row
    row['loaded'] = True
    row['class'] = t.get_class().get_name()
    for prop in ('srgb', 'compression_settings', 'lod_group', 'filter', 'mip_gen_settings',
                 'lod_bias', 'never_stream', 'virtual_texture_streaming', 'compression_quality',
                 'adjust_brightness', 'defer_compression', 'max_texture_size'):
        try:
            row[prop] = str(t.get_editor_property(prop))
        except Exception as e:
            row[prop] = 'ERR:%s' % e
    for fn, key in (('blueprint_get_size_x', 'size_x'), ('blueprint_get_size_y', 'size_y')):
        try:
            row[key] = int(getattr(t, fn)())
        except Exception as e:
            row['%s_err' % key] = repr(e)
    for prop in ('pixel_format', 'imported_size_x', 'imported_size_y', 'source_file', 'asset_import_data'):
        try:
            v = t.get_editor_property(prop)
            row[prop] = str(v)
        except Exception as e:
            pass
    for fn in ('get_pixel_format', 'blueprint_get_pixel_format'):
        if hasattr(t, fn):
            try:
                row[fn] = str(getattr(t, fn)())
            except Exception as e:
                row[fn + '_err'] = repr(e)
    d = disk_info(path.split('.')[0] if '.' in path.split('/')[-1] else path)
    row['disk'] = d
    return row


def main():
    mi_names = ['MI_UpgradeFace_girl001_face01_inst', 'MI_UpgradeFace_girl001_face01_inst_2', 'MI_UpgradePBR_girl001_body00_inst']
    tex_paths = []
    for name in mi_names:
        path = '/Game/CBJQ/RealismPilot/SkinC/weak/' + name
        row = {'path': path}
        try:
            a = unreal.load_asset(path)
            row['loaded'] = bool(a)
            if a:
                row['parent'] = pn(a.get_editor_property('parent'))
                tex = {}
                for n in MEL.get_texture_parameter_names(a):
                    t = MEL.get_material_instance_texture_parameter_value(a, n)
                    tp = pn(t)
                    tex[str(n)] = tp
                    if tp:
                        base = tp.split('.')[0]
                        if base not in [x.split('.')[0] for x in tex_paths]:
                            tex_paths.append(base)
                row['textures'] = tex
                row['scalars'] = {str(n): round(float(MEL.get_material_instance_scalar_parameter_value(a, n)), 4)
                                  for n in MEL.get_scalar_parameter_names(a)}
        except Exception as e:
            row['error'] = repr(e)
        REPORT['mis'][name] = row
    # also material graph sampler types for each texture parameter
    mat = unreal.load_asset('/Game/CBJQ/RealismPilot/SkinC/M_Char_Skin_CWeak')
    if mat:
        try:
            for e in MEL.get_material_expressions(mat):
                cn = e.get_class().get_name()
                if cn == 'MaterialExpressionTextureSampleParameter2D':
                    try:
                        pname = str(e.get_editor_property('parameter_name'))
                        stype = str(e.get_editor_property('sampler_type'))
                        REPORT['material_mask_params'][pname] = stype
                    except Exception:
                        pass
        except Exception as e:
            REPORT['errors'].append('material: %r' % e)
    for p in sorted(tex_paths):
        row = probe_texture(p)
        REPORT['textures'][p] = row
        srgb = row.get('srgb')
        cs = row.get('compression_settings', '')
        # material sampler type for this parameter name (match texture param name from MI map)
        samplers = [k for k, v in REPORT['material_mask_params'].items() if 'MASKS' in v]
        REPORT.setdefault('mask_sampler_params', REPORT['material_mask_params'])
        if srgb == 'True' and ('MASKS' in cs or True):
            # classify by whether any MI binds this texture to a MASKS parameter
            used_as_masks = False
            for mn, mr in REPORT['mis'].items():
                for pn_, tp_ in (mr.get('textures') or {}).items():
                    if tp_ and tp_.split('.')[0] == p and 'MASKS' in REPORT['material_mask_params'].get(pn_, ''):
                        used_as_masks = True
            if used_as_masks:
                REPORT['masks_linear_srgb_true'].append({'path': p, 'srgb': srgb, 'compression': cs,
                                                         'size_x': row.get('size_x'), 'size_y': row.get('size_y'),
                                                         'disk': row.get('disk')})
    REPORT['ok'] = len(REPORT['errors']) == 0 and len(REPORT['textures']) > 0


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
