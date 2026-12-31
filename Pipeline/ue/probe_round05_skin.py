# -*- coding: utf-8 -*-
"""Round 05 skin baseline probe (AssetRegistry + MaterialEditingLibrary, no disk scan).

Writes Evidence/quality/2026-12-31-round05-skin/skin_probe.json with:
- girl001 body/face mesh material slots (skin slots)
- MI parent + effective scalar/vector/texture values for original / SkinC weak / SkinC strong / SkinD weak skin MIs
- parent material shading model / blend mode / parameter names + defaults + subsurface profile
- asset lists under RealismPilot/{SkinC,SkinD,Skin,Body}
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round05-skin')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'skin_probe.json')
MEL = unreal.MaterialEditingLibrary
REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'meshes': {},
          'materials': {}, 'mis': {}, 'asset_lists': {}}


def log(m):
    unreal.log('CBJQ_PROBE5 ' + str(m))


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def mesh_slots(path):
    row = {'path': path, 'loaded': False, 'slots': []}
    try:
        m = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        return row
    if not m:
        row['error'] = 'not_found'
        return row
    row['loaded'] = True
    row['class'] = m.get_class().get_name()
    try:
        for sm in m.get_editor_property('materials'):
            row['slots'].append({
                'slot': str(sm.get_editor_property('material_slot_name')),
                'material': pn(sm.get_editor_property('material_interface')),
            })
    except Exception as e:
        row['error'] = repr(e)
    return row


def dump_mat(path):
    row = {'path': path, 'loaded': False}
    try:
        a = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        REPORT['materials'][path] = row
        return row
    if not a:
        row['error'] = 'not_found'
        REPORT['materials'][path] = row
        return row
    row['loaded'] = True
    row['class'] = a.get_class().get_name()
    for prop in ('shading_model', 'blend_mode', 'two_sided', 'subsurface_profile'):
        try:
            v = a.get_editor_property(prop)
            row[prop] = pn(v) if prop == 'subsurface_profile' else str(v)
        except Exception as e:
            row[prop] = 'ERR:%s' % e
    for key, fn in (('scalar_names', MEL.get_scalar_parameter_names),
                    ('vector_names', MEL.get_vector_parameter_names),
                    ('texture_names', MEL.get_texture_parameter_names),
                    ('static_switch_names', MEL.get_static_switch_parameter_names)):
        try:
            row[key] = [str(x) for x in fn(a)]
        except Exception as e:
            row[key] = 'ERR:%s' % e
    scalars = {}
    for n in (row.get('scalar_names') if isinstance(row.get('scalar_names'), list) else []):
        try:
            scalars[n] = round(float(MEL.get_material_default_scalar_parameter_value(a, n)), 5)
        except Exception as e:
            scalars[n] = 'ERR:%s' % e
    row['scalar_defaults'] = scalars
    vectors = {}
    for n in (row.get('vector_names') if isinstance(row.get('vector_names'), list) else []):
        try:
            v = MEL.get_material_default_vector_parameter_value(a, n)
            vectors[n] = [round(v.r, 4), round(v.g, 4), round(v.b, 4), round(v.a, 4)] if v else None
        except Exception as e:
            vectors[n] = 'ERR:%s' % e
    row['vector_defaults'] = vectors
    try:
        row['used_textures'] = [t.get_path_name() for t in MEL.get_used_textures(a) if t]
    except Exception as e:
        row['used_textures'] = 'ERR:%s' % e
    REPORT['materials'][path] = row
    return row


def dump_mi(path):
    row = {'path': path, 'loaded': False}
    try:
        a = unreal.load_asset(path)
    except Exception as e:
        row['error'] = repr(e)
        REPORT['mis'][path] = row
        return row
    if not a:
        row['error'] = 'not_found'
        REPORT['mis'][path] = row
        return row
    row['loaded'] = True
    row['class'] = a.get_class().get_name()
    try:
        row['parent'] = pn(a.get_editor_property('parent'))
    except Exception as e:
        row['parent'] = 'ERR:%s' % e
    try:
        row['base_material'] = pn(a.get_base_material())
    except Exception as e:
        row['base_material'] = 'ERR:%s' % e
    for prop in ('shading_model', 'blend_mode', 'two_sided'):
        try:
            row[prop] = str(a.get_editor_property(prop))
        except Exception as e:
            row[prop] = 'ERR:%s' % e
    try:
        row['overrides'] = {
            'scalars': [str(x.get_editor_property('parameter_info').get_editor_property('name')) for x in a.get_editor_property('scalar_parameter_values')],
            'vectors': [str(x.get_editor_property('parameter_info').get_editor_property('name')) for x in a.get_editor_property('vector_parameter_values')],
            'textures': [str(x.get_editor_property('parameter_info').get_editor_property('name')) for x in a.get_editor_property('texture_parameter_values')],
        }
    except Exception as e:
        row['overrides'] = 'ERR:%s' % e
    scalars = {}
    for n in MEL.get_scalar_parameter_names(a):
        try:
            scalars[str(n)] = round(float(MEL.get_material_instance_scalar_parameter_value(a, n)), 5)
        except Exception as e:
            scalars[str(n)] = 'ERR:%s' % e
    row['scalars'] = scalars
    vectors = {}
    for n in MEL.get_vector_parameter_names(a):
        try:
            v = MEL.get_material_instance_vector_parameter_value(a, n)
            vectors[str(n)] = [round(v.r, 4), round(v.g, 4), round(v.b, 4), round(v.a, 4)] if v else None
        except Exception as e:
            vectors[str(n)] = 'ERR:%s' % e
    row['vectors'] = vectors
    tex = {}
    for n in MEL.get_texture_parameter_names(a):
        try:
            tex[str(n)] = pn(MEL.get_material_instance_texture_parameter_value(a, n))
        except Exception as e:
            tex[str(n)] = 'ERR:%s' % e
    row['textures'] = tex
    REPORT['mis'][path] = row
    return row


def main():
    for key, p in (
        ('girl001_body', '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary'),
        ('girl001_face', '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade'),
    ):
        REPORT['meshes'][key] = mesh_slots(p)
        log('MESH %s loaded=%s' % (key, REPORT['meshes'][key].get('loaded')))
        for s in REPORT['meshes'][key].get('slots', []):
            log('  slot=%s mat=%s' % (s.get('slot'), s.get('material')))

    names = [
        'MI_UpgradeFace_girl001_face01_inst',
        'MI_UpgradeFace_girl001_face01_inst_2',
        'MI_UpgradePBR_girl001_body00_inst',
    ]
    mi_list = []
    for n in names:
        mi_list.append('/Game/Girl001/ColorLookdev/Materials/' + n)
    for folder in ('SkinC/weak', 'SkinC/strong', 'SkinD/weak'):
        for n in names:
            mi_list.append('/Game/CBJQ/RealismPilot/%s/%s' % (folder, n))
    parents = set()
    for p in mi_list:
        r = dump_mi(p)
        log('MI %s loaded=%s parent=%s' % (p, r.get('loaded'), r.get('parent')))
        log('   scalars=%s' % (r.get('scalars') if r.get('loaded') else r.get('error')))
        if r.get('loaded') and isinstance(r.get('parent'), str) and r.get('parent'):
            parents.add(r['parent'].split('.')[0])
            if r.get('base_material'):
                parents.add(r['base_material'].split('.')[0])

    for extra in (
        '/Game/CBJQ/RealismPilot/SkinC/M_Char_Skin_CWeak',
        '/Game/CBJQ/RealismPilot/SkinC/M_Char_Skin_CStrong',
        '/Game/CBJQ/Characters/Materials/M_Char_Skin_V2',
        '/Game/CBJQ/RealismPilot/SkinC/SP_Char_Skin_CWeak',
        '/Game/CBJQ/RealismPilot/SkinC/SP_Char_Skin_CStrong',
    ):
        parents.add(extra)
    for p in sorted(parents):
        r = dump_mat(p)
        log('MAT %s loaded=%s class=%s shade=%s blend=%s scalars=%s' % (
            p, r.get('loaded'), r.get('class'), r.get('shading_model'), r.get('blend_mode'), r.get('scalar_defaults')))

    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    paths = ['/Game/CBJQ/RealismPilot/SkinC', '/Game/CBJQ/RealismPilot/SkinD',
             '/Game/CBJQ/RealismPilot/Skin', '/Game/CBJQ/RealismPilot/Body',
             '/Game/CBJQ/RealismPilot/Eye',
             '/Game/CBJQ/Characters/girl001/Derived/RealismC']
    try:
        reg.scan_paths_synchronous(paths, force_rescan=False)
    except Exception as e:
        REPORT['errors'].append('scan: %r' % e)
    for p in paths:
        try:
            REPORT['asset_lists'][p] = sorted(['%s.%s' % (str(ad.package_name), str(ad.asset_name)) for ad in reg.get_assets_by_path(p, recursive=True)])
        except Exception as e:
            REPORT['asset_lists'][p] = 'ERR:%s' % e
    REPORT['ok'] = not REPORT['errors']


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
