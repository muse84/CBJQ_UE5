"""Re-import girl002/girl007 44-bone faces from UModel glTF + original PSA clips.

Why: the old /Game/CBJQ/Operators/*/Meshes/*_Face assets were exported by the
C# CharacterExporter with sparse morph targets, which UE 5.9 Interchange turned
into SkeletalMesh bounds.box_extent = [0,0,0].  UModel's .gltf has targets=0 and
imports with real bounds.

Run (editor commandlet):
  Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_team3_faces.py \
      -ReportName team3_faces\report.json
"""
import json
import os
import struct
import time
import traceback

import unreal

WORK_ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SOURCE_ROOT = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
EVID_DIR = os.path.join(WORK_ROOT, 'Evidence', 'team3_faces')
os.makedirs(EVID_DIR, exist_ok=True)

MATDIR = '/Game/CBJQ/Operators/Materials'
STAGING_ROOT = '/Game/CBJQ/Operators/_FaceStaging'

TEAM = {
    'girl002': {
        'gltf': os.path.join(SOURCE_ROOT, 'work', 'characters_unpack', 'meshes', 'girl002',
                             'girl002_face01_skm', 'Game', 'Characters', 'Girl', 'girl002',
                             'girl002_face01_skm.gltf'),
        'psa_dir': os.path.join(SOURCE_ROOT, 'work', 'characters_unpack', 'anims', 'girl002', 'AnimPart00'),
        'anim_names': ['girl002_a_stand01', 'girl002_show_idle01', 'girl002_ui_sayhello02'],
        'mesh_dest': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face',
        'skel_dest': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face_Skeleton',
        'anim_dir': '/Game/CBJQ/Operators/girl002/Animations/Face',
        'mi_prefix': 'MI_',
    },
    'girl007': {
        'gltf': os.path.join(SOURCE_ROOT, 'work', 'characters_unpack', 'meshes', 'girl007',
                             'girl007_face01_skm', 'Game', 'Characters', 'Girl', 'girl007',
                             'girl007_face01_skm.gltf'),
        'psa_dir': os.path.join(SOURCE_ROOT, 'work', 'characters_unpack', 'anims', 'girl007', 'AnimPart00'),
        'anim_names': ['girl007_a_stand01', 'girl007_show_idle01'],
        'mesh_dest': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face',
        'skel_dest': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face_Skeleton',
        'anim_dir': '/Game/CBJQ/Operators/girl007/Animations/Face',
        'mi_prefix': 'MI_',
    },
}

report = {
    'schema': 'team3-face-reimport-v1', 'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'),
    'errors': [], 'warnings': [], 'characters': {},
}

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def pkg_path(obj):
    return obj.get_path_name().split('.')[0]


def load_obj(p):
    o = unreal.load_asset(p)
    if o is None and '.' in p.rsplit('/', 1)[-1]:
        o = unreal.load_asset(p.split('.')[0])
    return o


def save_obj(obj):
    try:
        return bool(eal.save_loaded_asset(obj, False))
    except Exception:
        return bool(eal.save_asset(pkg_path(obj), False))


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds != 120 or nb != 44:
        raise RuntimeError('unexpected PSA layout %s ds=%s nb=%s' % (os.path.basename(path), ds, nb))
    names = [d[64 + i * ds:64 + i * ds + 64].split(b'\0', 1)[0].decode('ascii') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch %s tb=%s kq=%s nf=%s nb=%s rate=%s'
                           % (os.path.basename(path), tb, kq, nf, nb, rate))
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    frames = []
    for f in range(nf):
        base = f * nb * 8
        frames.append([arr[base + b * 8:base + b * 8 + 8] for b in range(nb)])
    return names, nf, rate, frames


def import_face(name, cfg, rec):
    staging = STAGING_ROOT + '/' + name
    if eal.does_directory_exist(staging):
        eal.delete_directory(staging, True)
    else:
        # also clean files if directory bookkeeping is stale
        for p in list(eal.list_assets(staging, recursive=True, include_folder=False)):
            eal.delete_asset(str(p))
    for dest in (cfg['mesh_dest'], cfg['skel_dest']):
        if eal.does_asset_exist(dest):
            eal.delete_asset(dest)

    task = unreal.AssetImportTask()
    task.filename = cfg['gltf']
    task.destination_path = staging
    task.destination_name = os.path.splitext(os.path.basename(cfg['gltf']))[0]
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    task.factory = None
    task.options = None
    at.import_asset_tasks([task])
    imported = [str(x) for x in (task.get_editor_property('imported_object_paths') or [])]
    assets = []
    for p in eal.list_assets(staging, recursive=True, include_folder=False):
        o = load_obj(str(p))
        if o is None:
            continue
        assets.append({'path': pkg_path(o), 'class': o.get_class().get_name()})
    rec['imported'] = imported
    rec['stagedAssets'] = assets

    meshes = [load_obj(a['path']) for a in assets if a['class'] == 'SkeletalMesh']
    skels = [load_obj(a['path']) for a in assets if a['class'] == 'Skeleton']
    if not meshes or not skels:
        raise RuntimeError('%s: staged SkeletalMesh=%d Skeleton=%d assets=%s'
                           % (name, len(meshes), len(skels), assets))
    mesh = meshes[0]
    skel = skels[0]

    # Rename skeleton first, then mesh; UE updates references on rename.
    def rename_asset(obj, dest):
        old_p = pkg_path(obj)
        if old_p == dest:
            loaded = load_obj(dest)
            return loaded or obj
        if eal.does_asset_exist(dest):
            eal.delete_asset(dest)
        ok = eal.rename_asset(old_p, dest)
        if not ok:
            eal.delete_asset(dest)
            ok = eal.rename_asset(old_p, dest)
        if not ok:
            raise RuntimeError('rename_asset failed %s -> %s' % (old_p, dest))
        loaded = load_obj(dest)
        if loaded is None:
            raise RuntimeError('reload failed after rename: ' + dest)
        save_obj(loaded)
        return loaded

    skel = rename_asset(skel, cfg['skel_dest'])
    mesh = rename_asset(mesh, cfg['mesh_dest'])

    # Bind 4 face MIs by material slot name.
    mats = list(mesh.get_editor_property('materials') or [])
    slot_names = [str(m.get_editor_property('material_slot_name')) for m in mats]
    rec['slotNames'] = slot_names
    bindings = []
    for i, m in enumerate(mats):
        sn = slot_names[i]
        base = sn.split('.')[0]
        candidates = [MATDIR + '/MI_' + base, MATDIR + '/' + base]
        mi = None
        used = None
        for c in candidates:
            mi = load_obj(c)
            if mi is not None:
                used = c
                break
        if mi is None:
            raise RuntimeError('%s: no MI for slot %r candidates=%s' % (name, sn, candidates))
        m.set_editor_property('material_interface', mi)
        bindings.append({'index': i, 'slot': sn, 'mi': used})
    mesh.set_editor_property('materials', mats)
    save_obj(mesh)
    rec['materialBindings'] = bindings
    rec['mesh'] = cfg['mesh_dest']
    rec['skeleton'] = cfg['skel_dest']
    rec['meshClass'] = mesh.get_class().get_name()
    rec['skelClass'] = skel.get_class().get_name()
    try:
        b = mesh.get_bounds()
        ext = [float(b.box_extent.x), float(b.box_extent.y), float(b.box_extent.z)]
        org = [float(b.origin.x), float(b.origin.y), float(b.origin.z)]
        rec['bounds'] = {'origin': [round(x, 4) for x in org],
                         'extent': [round(x, 4) for x in ext],
                         'maxExtentCm': round(max(ext), 4)}
        if max(ext) <= 5.0:
            raise RuntimeError('%s: imported face bounds too small: %s' % (name, ext))
    except RuntimeError:
        raise
    except Exception as exc:
        rec['boundsError'] = repr(exc)

    # Re-import native 44-bone face clips from PSA.
    anims = []
    fac_cls = unreal.AnimSequenceFactory
    for an in cfg['anim_names']:
        src = os.path.join(cfg['psa_dir'], an + '.psa')
        arec = {'name': an, 'source': src}
        try:
            names, nf, rate, frames = parse_psa(src)
            arec.update({'frames': nf, 'rate': rate, 'bones': len(names)})
            asset_path = cfg['anim_dir'] + '/' + an
            if eal.does_asset_exist(asset_path):
                eal.delete_asset(asset_path)
            fac = fac_cls()
            fac.set_editor_property('target_skeleton', skel)
            seq = at.create_asset(an, cfg['anim_dir'], unreal.AnimSequence, fac)
            if not seq:
                raise RuntimeError('create_asset returned None')
            ctrl = seq.controller
            frame_rate = unreal.FrameRate(numerator=30, denominator=1)
            ue_frames = int(round(nf * 30.0 / rate))
            arec['ue_frames_30fps'] = ue_frames
            ctrl.open_bracket('CBJQ face PSA import ' + name + ' ' + an, False)
            ctrl.set_frame_rate(frame_rate, False)
            ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
            added = 0
            for bi, bn in enumerate(names):
                try:
                    if ctrl.add_bone_curve(bn, False):
                        added += 1
                except Exception as exc:
                    arec.setdefault('add_errors', []).append([bn, repr(exc)])
            tracked = 0
            for bi, bn in enumerate(names):
                pos, rot = [], []
                for f in range(nf):
                    k = frames[f][bi]
                    pos.append(unreal.Vector(x=float(k[0]), y=-float(k[1]), z=float(k[2])))
                    rot.append(unreal.Quat(x=float(k[3]), y=-float(k[4]), z=float(k[5]), w=float(k[6])))
                scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
                try:
                    if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                        tracked += 1
                    else:
                        arec.setdefault('track_errors', []).append([bn, 'returned False'])
                except Exception as exc:
                    arec.setdefault('track_errors', []).append([bn, repr(exc)])
            ctrl.close_bracket(False)
            try:
                seq.set_preview_skeletal_mesh(mesh)
            except Exception:
                pass
            arec.update({'assetPath': asset_path, 'added': added, 'tracked': tracked})
            saved = bool(eal.save_loaded_asset(seq, False))
            arec['saved'] = saved
            reloaded = load_obj(asset_path)
            arec['loads'] = reloaded is not None
            if reloaded is not None:
                arec['playLength'] = float(reloaded.get_play_length())
            arec['ok'] = bool(added == len(names) and tracked == len(names) and saved
                              and arec.get('loads') and arec.get('playLength', 0.0) > 0.0)
        except Exception:
            arec['ok'] = False
            arec['error'] = traceback.format_exc()
        anims.append(arec)
    rec['animations'] = anims
    rec['ok'] = bool(rec.get('bounds', {}).get('maxExtentCm', 0) > 5.0
                     and all(a.get('ok') for a in anims) and len(anims) == len(cfg['anim_names']))
    if not rec['ok']:
        report['errors'].append(name + ': import incomplete')


def main():
    for name, cfg in TEAM.items():
        rec = {'gltf': cfg['gltf']}
        report['characters'][name] = rec
        try:
            import_face(name, cfg, rec)
        except Exception:
            rec['ok'] = False
            rec['error'] = traceback.format_exc()
            report['errors'].append(name + ': ' + rec['error'].splitlines()[-1])
    report['ok'] = bool(not report['errors'] and all(c.get('ok') for c in report['characters'].values()))


try:
    main()
except Exception:
    report['errors'].append(traceback.format_exc())
finally:
    report['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    for out in [os.path.join(EVID_DIR, 'report.json'), os.environ.get('CBJQ_PY_REPORT')]:
        if not out:
            continue
        try:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    unreal.log('TEAM3_FACES_IMPORT ok=%s errors=%d' % (report['ok'], len(report['errors'])))
