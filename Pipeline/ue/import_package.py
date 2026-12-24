# -*- coding: utf-8 -*-
"""Import package_manifest.json into /Game/CBJQ/Generated in UE 5.9.

Prerequisites: material_builder.py has created M_CBJQ_* masters.
Idempotent per target asset under /Game/CBJQ/Generated only; never wipes Content.
"""
from collections import Counter
import json
import os
import struct
import sys
import traceback

import unreal

_HERE = os.path.dirname(os.path.abspath(globals().get('__file__', __file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from pipeline_logic import (  # noqa: E402
    GENERATED_ROOT, MASTER_DIR, ManifestError, extract_material_values,
    map_material_parameters, merge_unmapped_counter, read_json,
    resolve_master_name, resolve_source_material_index, safe_asset_name,
    skeleton_group_key, summarize_report, texture_ref_keys, validate_manifest,
    write_json_atomic,
)

TEX_DIR = GENERATED_ROOT + '/Textures'
MESH_DIR = GENERATED_ROOT + '/Meshes'
ANIM_DIR = GENERATED_ROOT + '/Animations'
MI_DIR = GENERATED_ROOT + '/MaterialInstances'

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def arg_value(flag):
    argv = list(sys.argv or [])
    if flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            return argv[i + 1]
    return None


def save_package(asset):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([asset.get_outermost()], False)
    except Exception:
        eal.save_loaded_asset(asset, False)


def delete_target(path):
    if eal.does_asset_exist(path):
        eal.delete_asset(path)


def resolve_file(src, base_dir, root_dir=None):
    src = os.path.expandvars(str(src))
    if os.path.isabs(src):
        return src
    roots = [base_dir]
    if root_dir:
        roots.insert(0, root_dir if os.path.isabs(root_dir) else os.path.join(base_dir, root_dir))
    for r in roots:
        cand = os.path.normpath(os.path.join(r, src))
        if os.path.exists(cand):
            return cand
    return os.path.normpath(os.path.join(roots[0], src))


def run_task(filename, dest_dir, dest_name, options=None):
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = dest_dir
    task.destination_name = dest_name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    if options is not None:
        task.options = options
    at.import_asset_tasks([task])
    loaded = []
    for p in (task.get_editor_property('imported_object_paths') or []):
        obj = unreal.load_asset(str(p))
        if obj is not None:
            loaded.append(obj)
    return task, loaded


def import_texture(entry, base_dir, root_dir):
    name = safe_asset_name(entry['name'])
    path = TEX_DIR + '/' + name
    delete_target(path)
    src = resolve_file(entry.get('source') or entry.get('file'), base_dir, root_dir)
    _, objs = run_task(src, TEX_DIR, name)
    tex = next((o for o in objs if isinstance(o, unreal.Texture)), None) or eal.load_asset(path)
    if tex is None:
        raise RuntimeError('texture import returned None: %s' % src)
    kind = entry.get('kind', 'color')
    if kind == 'normal':
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property('srgb', False)
    elif kind in ('mask', 'linear'):
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property('srgb', False)
    else:
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
    save_package(tex)
    return tex, path


def make_fbx_options(skeleton=None, animations=False):
    ui = unreal.FbxImportUI()
    ui.set_editor_property('import_mesh', not animations)
    ui.set_editor_property('import_animations', bool(animations))
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_textures', False)
    if skeleton is not None:
        ui.set_editor_property('skeleton', skeleton)
    if animations:
        try:
            asd = ui.get_editor_property('anim_sequence_import_data')
            if asd is not None:
                asd.set_editor_property('import_uniform_scale', 1.0)
        except Exception:
            pass
    return ui


def import_mesh(entry, base_dir, root_dir, skeleton_assets, errors):
    name = safe_asset_name(entry['name'])
    dest_name = name if name.startswith(('SK_', 'SM_')) else (
        ('SK_' if entry.get('skeletal') else '') + name)
    path = MESH_DIR + '/' + dest_name
    delete_target(path)
    src = resolve_file(entry.get('source') or entry.get('file'), base_dir, root_dir)
    group = skeleton_group_key(entry)
    skel = skeleton_assets.get(group)
    ext = os.path.splitext(src)[1].lower()
    opts = make_fbx_options(skel, False) if ext == '.fbx' else None
    _, objs = run_task(src, MESH_DIR, dest_name, opts)
    skms = [o for o in objs if isinstance(o, unreal.SkeletalMesh)]
    sms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    mesh = skms[0] if skms else (sms[0] if sms else None)
    if mesh is None:
        cand = eal.load_asset(path)
        if isinstance(cand, (unreal.SkeletalMesh, unreal.StaticMesh)):
            mesh = cand
    if mesh is None:
        raise RuntimeError('mesh import returned None: %s' % src)
    if isinstance(mesh, unreal.SkeletalMesh):
        imported_skel = mesh.get_editor_property('skeleton')
        if imported_skel is not None:
            if group in skeleton_assets and skeleton_assets[group] is not imported_skel:
                # Keep canonical skeleton reference for later tasks; only rebind if explicitly requested.
                if entry.get('forceSkeletonRebind'):
                    mesh.set_editor_property('skeleton', skeleton_assets[group])
                    save_package(mesh)
            else:
                skeleton_assets[group] = imported_skel
    return mesh, mesh.get_path_name().split('.')[0], group


def parse_psa(path):
    """ActorX .psa reader (8-float frame-bone stride: pos3 quat4 time1)."""
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds <= 0 or nb <= 0 or nb > 4096:
        raise RuntimeError('bad PSA bone header: size=%d bones=%d' % (ds, nb))
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore')
             for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if tb != nb or kq != nf * nb or nf < 1 or rate <= 0:
        raise RuntimeError('unsupported PSA header')
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    frames = [[arr[f * nb * 8 + b * 8:f * nb * 8 + b * 8 + 8] for b in range(nb)] for f in range(nf)]
    return names, nf, rate, frames


def import_psa_anim(entry, src, skel, base_dir, root_dir):
    names, nf, rate, frames = parse_psa(src)
    name = safe_asset_name(entry['name'])
    dest_path = ANIM_DIR + '/' + name
    delete_target(dest_path)
    fac = unreal.AnimSequenceFactory()
    fac.set_editor_property('target_skeleton', skel)
    seq = at.create_asset(name, ANIM_DIR, unreal.AnimSequence, fac)
    if not seq:
        raise RuntimeError('AnimSequenceFactory create_asset returned None')
    ctrl = seq.controller
    fr = unreal.FrameRate(numerator=30, denominator=1)
    ue_frames = max(1, int(round(nf * 30.0 / rate)))
    mirror_y = bool(entry.get('mirrorY', True))
    sy = -1.0 if mirror_y else 1.0
    ctrl.open_bracket('CBJQ PSA ' + name, False)
    ctrl.set_frame_rate(fr, False)
    ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
    tracked = 0
    for bn in names:
        try:
            ctrl.add_bone_curve(bn, False)
        except Exception:
            pass
    for bi, bn in enumerate(names):
        pos, rot = [], []
        for f in range(nf):
            k = frames[f][bi]
            pos.append(unreal.Vector(x=float(k[0]), y=sy * float(k[1]), z=float(k[2])))
            rot.append(unreal.Quat(x=float(k[3]), y=sy * float(k[4]), z=float(k[5]), w=float(k[6])))
        scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
        try:
            if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                tracked += 1
        except Exception:
            pass
    ctrl.close_bracket(False)
    save_package(seq)
    seq = eal.load_asset(dest_path) or seq
    return seq, tracked, len(names)


def resolve_anim_skeleton(entry, skeleton_assets, mesh_records, errors):
    ref = str(entry.get('skeleton') or '')
    if ref.startswith('/'):
        obj = unreal.load_asset(ref)
        if isinstance(obj, unreal.Skeleton):
            return obj
        if isinstance(obj, unreal.SkeletalMesh):
            return obj.get_editor_property('skeleton')
    if ref in mesh_records and mesh_records[ref]['skeletal']:
        m = unreal.load_asset(mesh_records[ref]['asset'])
        return m.get_editor_property('skeleton') if m else None
    key = skeleton_group_key(entry)
    if key in skeleton_assets:
        return skeleton_assets[key]
    if entry.get('skeletonGroup'):
        gk = 'face|%s' % ('group:' + str(entry['skeletonGroup'])) if entry.get('skeletonKind') in ('face', 'face44') else 'body|group:%s' % entry['skeletonGroup']
        if gk in skeleton_assets:
            return skeleton_assets[gk]
    skind = str(entry.get('skeletonKind') or entry.get('skeleton_kind') or '').lower()
    family = 'face' if skind in ('face', 'face44', 'facial') else ('body' if skind == 'body' else None)
    cands = [v for k, v in skeleton_assets.items() if family is None or k.startswith(family + '|')]
    uniq = []
    for c in cands:
        if c not in uniq:
            uniq.append(c)
    return uniq[0] if len(uniq) == 1 else None


def import_animation(entry, base_dir, root_dir, skeleton_assets, mesh_records):
    src = resolve_file(entry.get('source') or entry.get('file'), base_dir, root_dir)
    skel = resolve_anim_skeleton(entry, skeleton_assets, mesh_records, [])
    if skel is None:
        raise RuntimeError('animation %s: no unambiguous target Skeleton' % entry['name'])
    fmt = str(entry.get('format') or os.path.splitext(src)[1].lstrip('.')).lower()
    if fmt == 'psa':
        seq, tracked, total_bones = import_psa_anim(entry, src, skel, base_dir, root_dir)
        length = float(seq.get_play_length())
        if length <= 0 or tracked == 0:
            raise RuntimeError('PSA sequence invalid: play_length=%s tracked=%d/%d' % (length, tracked, total_bones))
        return {'asset': seq.get_path_name().split('.')[0], 'playLength': length, 'trackedBones': tracked}

    name = safe_asset_name(entry['name'])
    dest_path = ANIM_DIR + '/' + name
    delete_target(dest_path)
    _, objs = run_task(src, ANIM_DIR, name, make_fbx_options(skel, True))
    seq = next((o for o in objs if isinstance(o, unreal.AnimSequence)), None) or eal.load_asset(dest_path)
    if seq is None or not isinstance(seq, unreal.AnimSequence):
        raise RuntimeError('animation import returned no AnimSequence: %s' % src)
    length = float(seq.get_play_length())
    if length <= 0:
        raise RuntimeError('animation play_length must be >0 (got %s): %s' % (length, src))
    save_package(seq)
    return {'asset': seq.get_path_name().split('.')[0], 'playLength': length}


def to_linear_color(v):
    if isinstance(v, dict):
        r = v.get('r', v.get('R', 1.0))
        g = v.get('g', v.get('G', 1.0))
        b = v.get('b', v.get('B', 1.0))
        a = v.get('a', v.get('A', 1.0))
        return unreal.LinearColor(float(r), float(g), float(b), float(a))
    if isinstance(v, str) and v.startswith('#'):
        h = v[1:]
        vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
        lin = [(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in vals]
        return unreal.LinearColor(lin[0], lin[1], lin[2], 1.0)
    vals = list(v)
    return unreal.LinearColor(float(vals[0]), float(vals[1]), float(vals[2]),
                              float(vals[3]) if len(vals) > 3 else 1.0)


def create_instances(materials, manifest, mi_by_name, tex_lookup, param_maps, unmapped_counter, report):
    for m in materials:
        mname = m['name']
        master_name = resolve_master_name(m.get('master'), m)
        try:
            master = eal.load_asset(MASTER_DIR + '/' + master_name)
            if master is None:
                raise RuntimeError('parent master missing: %s (run material_builder.py first)' % master_name)
            aname = 'MI_' + safe_asset_name(mname)
            path = MI_DIR + '/' + aname
            delete_target(path)
            mi = at.create_asset(aname, MI_DIR, unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(mi, master)
            texs, scs, vecs, _ = extract_material_values(m)
            overrides = {}
            overrides.update((manifest.get('paramMap') or {}).get(mname) or {})
            overrides.update(m.get('paramMap') or {})
            rec = {'textures': 0, 'scalars': 0, 'vectors': 0}
            for cat, vals in (('textures', texs), ('scalars', scs), ('vectors', vecs)):
                mapped = map_material_parameters(master_name, vals, cat, overrides)
                merge_unmapped_counter(unmapped_counter, mapped)
                report['materials_detail'].append({'material': mname, 'category': cat,
                                                   'details': mapped['details'],
                                                   'unmapped': list(mapped['unmapped'].keys())})
                for target, val in mapped['mapped'].items():
                    if cat == 'textures':
                        tex = None
                        for k in texture_ref_keys(val):
                            if k in tex_lookup:
                                tex = tex_lookup[k]
                                break
                        if tex is None and isinstance(val, str):
                            tex = unreal.load_asset(val.split('.')[0])
                        if tex is None:
                            report['errors'].append({'stage': 'mi_texture', 'material': mname,
                                                     'param': target, 'value': str(val)})
                            continue
                        mel.set_material_instance_texture_parameter_value(mi, target, tex)
                        got = mi.get_texture_parameter_value(target)
                        if got is None:
                            report['errors'].append({'stage': 'mi_texture_verify', 'material': mname, 'param': target})
                        else:
                            rec['textures'] += 1
                    elif cat == 'scalars':
                        mel.set_material_instance_scalar_parameter_value(mi, target, float(val))
                        rec['scalars'] += 1
                    else:
                        mel.set_material_instance_vector_parameter_value(mi, target, to_linear_color(val))
                        rec['vectors'] += 1
            mel.update_material_instance(mi)
            if not mi.get_editor_property('parent'):
                raise RuntimeError('MI parent is None after set_material_instance_parent')
            save_package(mi)
            mi_by_name[mname] = mi
            report['counts']['materials']['ok'] += 1
            report['materials'][mname] = {'asset': path, 'master': master_name, 'applied': rec}
        except Exception:
            report['counts']['materials']['failed'] += 1
            report['errors'].append({'stage': 'material_instance', 'material': mname, 'trace': traceback.format_exc()})


def find_mi_ref(ref, materials, mi_by_name):
    if isinstance(ref, dict):
        ref = ref.get('material') or ref.get('name') or ref.get('index')
    if isinstance(ref, int) and 0 <= ref < len(materials):
        ref = materials[ref]['name']
    return mi_by_name.get(str(ref))


def bind_mesh_materials(mesh, mesh_entry, manifest_materials, mi_by_name, report):
    is_skel = isinstance(mesh, unreal.SkeletalMesh)
    prop = 'materials' if is_skel else 'static_materials'
    slots = list(mesh.get_editor_property(prop) or [])
    bound = 0
    for i, s in enumerate(slots):
        try:
            slot_name = str(s.get_editor_property('material_slot_name'))
        except Exception:
            slot_name = str(getattr(s, 'material_slot_name', 'Slot_%d' % i))
        try:
            src_idx = resolve_source_material_index(slot_name, i, mesh_entry, len(mesh_entry.get('materials') or []))
            refs = mesh_entry.get('materials') or []
            mi = find_mi_ref(refs[src_idx] if 0 <= src_idx < len(refs) else None, manifest_materials, mi_by_name)
            if mi is None:
                raise RuntimeError('no imported MI for source material index %d' % src_idx)
            s.set_editor_property('material_interface', mi)
            if not is_skel:
                try:
                    mesh.set_material(i, mi)
                except Exception:
                    pass
            slots[i] = s
            bound += 1
        except Exception as ex:
            report['errors'].append({'stage': 'slot_bind', 'mesh': mesh_entry['name'], 'slot': slot_name, 'error': str(ex)})
    mesh.set_editor_property(prop, slots)
    save_package(mesh)
    return bound, len(slots)


def run():
    manifest_arg = (os.environ.get('CBJQ_PACKAGE_MANIFEST', '').strip() or
                    os.environ.get('CBJQ_MANIFEST', '').strip() or arg_value('--manifest'))
    rep_path = os.environ.get('CBJQ_PY_REPORT', '').strip() or arg_value('--report')
    unmapped_counter = Counter()
    report = {
        'manifest': manifest_arg,
        'counts': {k: {'ok': 0, 'failed': 0} for k in ('textures', 'materials', 'meshes', 'animations')},
        'materials': {}, 'materials_detail': [], 'meshes': [], 'animations': [],
        'slot_bindings': 0, 'skeleton_groups': {}, 'unmapped_parameters': {}, 'errors': [],
    }
    tex_lookup = {}
    mi_by_name = {}
    skeleton_assets = {}
    mesh_records = {}
    manifest = {}
    try:
        if not manifest_arg:
            raise ManifestError('set CBJQ_PACKAGE_MANIFEST or pass --manifest <package_manifest.json>')
        manifest = read_json(manifest_arg)
        validate_manifest(manifest)
        base_dir = os.path.dirname(os.path.abspath(manifest_arg))
        root_dir = manifest.get('rootDir')
        if root_dir and not os.path.isabs(root_dir):
            root_dir = os.path.normpath(os.path.join(base_dir, root_dir))

        for t in manifest.get('textures', []):
            try:
                tex, path = import_texture(t, base_dir, root_dir)
                for key in texture_ref_keys(t.get('source') or t.get('file')) + texture_ref_keys(t['name']) + [path]:
                    tex_lookup[key] = tex
                tex_lookup.setdefault(os.path.basename(str(t.get('source') or t.get('file'))).rsplit('.', 1)[0], tex)
                report['counts']['textures']['ok'] += 1
            except Exception:
                report['counts']['textures']['failed'] += 1
                report['errors'].append({'stage': 'texture_import', 'name': t.get('name'), 'trace': traceback.format_exc()})

        create_instances(manifest.get('materials', []), manifest, mi_by_name, tex_lookup,
                         manifest.get('paramMap') or {}, unmapped_counter, report)

        for m in manifest.get('meshes', []):
            try:
                mesh, path, group = import_mesh(m, base_dir, root_dir, skeleton_assets, report['errors'])
                bound, total_slots = bind_mesh_materials(mesh, m, manifest.get('materials', []), mi_by_name, report)
                report['slot_bindings'] += bound
                is_skel = isinstance(mesh, unreal.SkeletalMesh)
                mesh_records[m['name']] = {'asset': path, 'skeletal': is_skel, 'group': group}
                report['counts']['meshes']['ok'] += 1
                report['meshes'].append({'name': m['name'], 'asset': path, 'skeletal': is_skel,
                                         'group': group, 'slotsBound': bound, 'slotsTotal': total_slots})
            except Exception:
                report['counts']['meshes']['failed'] += 1
                report['errors'].append({'stage': 'mesh_import', 'name': m.get('name'), 'trace': traceback.format_exc()})

        report['skeleton_groups'] = {k: v.get_path_name() for k, v in skeleton_assets.items()}

        for a in manifest.get('animations', []):
            try:
                info = import_animation(a, base_dir, root_dir, skeleton_assets, mesh_records)
                report['counts']['animations']['ok'] += 1
                report['animations'].append(dict({'name': a['name']}, **info))
            except Exception:
                report['counts']['animations']['failed'] += 1
                report['errors'].append({'stage': 'anim_import', 'name': a.get('name'), 'trace': traceback.format_exc()})
    except Exception:
        report['errors'].append({'stage': 'manifest_or_fatal', 'trace': traceback.format_exc()})

    report['unmapped_parameters'] = dict(unmapped_counter)
    summarize_report(report)
    targets = []
    if rep_path:
        targets.append(rep_path)
    if manifest_arg:
        sibling = os.path.join(os.path.dirname(os.path.abspath(manifest_arg)), 'import_report.json')
        if os.path.abspath(sibling) not in [os.path.abspath(x) for x in targets]:
            targets.append(sibling)
    if not targets:
        targets.append(os.path.join(unreal.Paths.project_saved_dir(), 'import_report.json'))
    for p in targets:
        write_json_atomic(p, report)
    unreal.log('CBJQ_IMPORT_PACKAGE_DONE ok=%s errors=%d slotBindings=%d' % (
        report['ok'], len(report['errors']), report['slot_bindings']))
    return report


if __name__ == '__main__':
    run()
