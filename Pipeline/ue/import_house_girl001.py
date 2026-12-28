# -*- coding: utf-8 -*-
"""Import house_girl001 static scene (from read-only rich.json export) into /Game/CBJQ/House/Girl001/
and build /Game/Maps/L_House_Girl001 with default game mode CBJQHouseGameMode.

Sources (READ-ONLY): G:/cbjq_recon/work/dorm_unpack/geo/house_girl001_rich.json
                     G:/cbjq_recon/work/dorm_unpack/raw_textures/*.png
Run: powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_house_girl001.py -TimeoutSec 1800
Rollback: Pipeline/ue/rollback_house_girl001.py
Report: Evidence/m6/character_house/house_import_report.json
"""
import io
import json
import math
import os
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC_JSON = os.environ.get('CBJQ_HOUSE_SRC', r'G:\cbjq_recon\work\dorm_unpack\geo\house_girl001_rich.json')
RAW_TEX = os.environ.get('CBJQ_HOUSE_TEX', r'G:\cbjq_recon\work\dorm_unpack\raw_textures')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_house')
WORK = os.path.join(EVID, 'work')
DEST = '/Game/CBJQ/House/Girl001'
MAP_PATH = '/Game/Maps/L_House_Girl001'
FALLBACK_MAT = '/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque'
SPAWN = (-120.0, -280.0, 95.0)
INTERACT = (-260.0, -440.0, 100.0)

eal = unreal.EditorAssetLibrary
ealib = unreal.EditorLevelLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
TC = unreal.TextureCompressionSettings

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [],
          'meshes': 0, 'instances': 0, 'textures': 0, 'textures_missing': [], 'materials': 0,
          'fallback_materials': [], 'fallback_count': 0, 'mesh_fallbacks': [], 'map': MAP_PATH,
          'static_mesh_fallbacks': 0}


def log(msg):
    unreal.log('CBJQ_HOUSE_IMPORT ' + str(msg))


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def safe_name(s):
    return ''.join(ch if (ch.isalnum() or ch == '_') else '_' for ch in s)


def tex_kind(name):
    low = name.lower()
    if low.endswith('_n'):
        return 'n'
    if low.endswith('_r'):
        return 'r'
    return 'd'


def import_png(src, dest_dir, name):
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = dest_dir
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.replace_existing_settings = True
    t.save = True
    at.import_asset_tasks([t])
    tex = unreal.load_asset(dest_dir + '/' + name)
    if tex is None:
        return None
    try:
        k = tex_kind(name)
        if k == 'n':
            tex.set_editor_property('compression_settings', TC.TC_NORMALMAP)
            tex.set_editor_property('srgb', False)
        elif k == 'r':
            tex.set_editor_property('compression_settings', TC.TC_MASKS)
            tex.set_editor_property('srgb', False)
        else:
            tex.set_editor_property('compression_settings', TC.TC_DEFAULT)
            tex.set_editor_property('srgb', True)
        save(tex)
    except Exception as exc:
        REPORT['warnings'].append('%s settings: %r' % (name, exc))
    return tex


def mat_key_to_objname(key):
    return key.split('.')[-1]


def write_gltf(mesh, mesh_idx, out_dir):
    # UE (x,y,z) -> glTF Y-up right-handed (x, z, -y), meters; the UE importer maps it back to the same local axes.
    verts = [[p[0] * 0.01, p[2] * 0.01, -p[1] * 0.01] for p in mesh['verts']]
    uvs = mesh.get('uvs') or []
    idx = mesh['indices']
    n = len(verts)
    if n == 0 or not idx:
        return None
    # Face-weighted vertex normals.
    acc = [[0.0, 0.0, 0.0] for _ in range(n)]
    for t in range(0, len(idx) - 2, 3):
        a, b, c = idx[t], idx[t + 1], idx[t + 2]
        if a >= n or b >= n or c >= n:
            continue
        ax, ay, az = verts[a]
        bx, by, bz = verts[b]
        cx, cy, cz = verts[c]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        for k in (a, b, c):
            acc[k][0] += nx
            acc[k][1] += ny
            acc[k][2] += nz
    norms = []
    for x, y, z in acc:
        l = math.sqrt(x * x + y * y + z * z) or 1.0
        norms.append([x / l, z / l, -y / l])
    if len(uvs) != n:
        uvs = [[0.0, 0.0] for _ in range(n)]
    mats = mesh.get('mats') or ['default']
    slots = mesh.get('slotKeys') or []
    sections = mesh.get('sections') or [[0, len(idx), 0]]

    # Build one primitive per section with a named gltf material.
    blobs = []
    off = 0

    def pack(fmt, data):
        return struct.pack('<' + str(len(data)) + fmt, *data)

    def add_view(raw, target=None):
        nonlocal off
        while off % 4:
            blobs.append(b'\x00')
            off += 1
        start = off
        blobs.append(raw)
        off += len(raw)
        v = {'buffer': 0, 'byteOffset': start, 'byteLength': len(raw)}
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    views = []
    pos_v = add_view(pack('f', [c for p in verts for c in p]), 34962)
    nrm_v = add_view(pack('f', [c for p in norms for c in p]), 34962)
    uv_v = add_view(pack('f', [c for uv in uvs for c in (uv[0], 1.0 - uv[1])]), 34962)
    accessors = [
        {'bufferView': pos_v, 'componentType': 5126, 'count': n, 'type': 'VEC3',
         'min': [min(p[i] for p in verts) for i in range(3)], 'max': [max(p[i] for p in verts) for i in range(3)]},
        {'bufferView': nrm_v, 'componentType': 5126, 'count': n, 'type': 'VEC3'},
        {'bufferView': uv_v, 'componentType': 5126, 'count': n, 'type': 'VEC2'},
    ]
    gltf_mats = []
    mat_names = []
    prims = []
    for si, sec in enumerate(sections):
        start = int(sec[0]) if len(sec) > 0 else 0
        count = int(sec[1]) if len(sec) > 1 else len(idx)
        mi = int(sec[2]) if len(sec) > 2 else min(si, len(mats) - 1)
        if count <= 0:
            continue
        sub = idx[start:start + count]
        # material for this section
        if slots and mi < len(slots) and slots[mi]:
            mkey = slots[mi]
        elif mi < len(mats):
            mkey = mats[mi]
        else:
            mkey = mats[0] if mats else 'default'
        mname = mat_key_to_objname(mkey) if '/' in mkey or '.' in mkey else mkey
        if mname not in mat_names:
            mat_names.append(mname)
            gltf_mats.append({'name': mname, 'pbrMetallicRoughness': {'baseColorFactor': [0.6, 0.6, 0.6, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.8}})
        ind_v = add_view(pack('I', sub), 34963)
        accessors.append({'bufferView': ind_v, 'componentType': 5125, 'count': len(sub), 'type': 'SCALAR'})
        prims.append({'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': len(accessors) - 1,
                      'material': mat_names.index(mname)})
    blob = b''.join(blobs)
    bin_name = 'mesh_%02d.bin' % mesh_idx
    gltf_name = 'mesh_%02d.gltf' % mesh_idx
    with open(os.path.join(out_dir, bin_name), 'wb') as f:
        f.write(blob)
    doc = {
        'asset': {'version': '2.0', 'generator': 'cbjq_house_export'},
        'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': 'SM_House_%02d' % mesh_idx}],
        'meshes': [{'name': 'SM_House_%02d' % mesh_idx, 'primitives': prims}],
        'materials': gltf_mats,
        'accessors': accessors, 'bufferViews': views,
        'buffers': [{'uri': bin_name, 'byteLength': len(blob)}],
    }
    gpath = os.path.join(out_dir, gltf_name)
    with io.open(gpath, 'w', encoding='utf-8') as f:
        json.dump(doc, f)
    return gpath, mat_names


def import_mesh(gltf_path, asset_name, dest_dir):
    path = dest_dir + '/' + asset_name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    task = unreal.AssetImportTask()
    task.filename = gltf_path
    task.destination_path = dest_dir
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    at.import_asset_tasks([task])
    mesh = unreal.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        # Search imported static mesh objects (gltf may nest under a different name).
        for o in (task.get_objects() or []):
            if isinstance(o, unreal.StaticMesh):
                mesh = o
                break
    if not isinstance(mesh, unreal.StaticMesh):
        return None
    try:
        unreal.EditorStaticMeshLibrary.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.BOX)
        unreal.EditorStaticMeshLibrary.set_convex_decomposition_collisions(mesh, 1, 8)
    except Exception as exc:
        REPORT['warnings'].append('%s collision: %r' % (asset_name, exc))
    save(mesh)
    return mesh


def build_master_material():
    pkg = DEST + '/Materials'
    path = pkg + '/M_House_Surface'
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = at.create_asset('M_House_Surface', pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('create M_House_Surface failed')
    nodes = {}
    for name, pname, x in (('BaseColor', 'BaseColor', -600), ('Normal', 'Normal', -600), ('Roughness', 'Roughness', -600)):
        n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, -250 if name == 'BaseColor' else (0 if name == 'Normal' else 250))
        n.set_editor_property('parameter_name', pname)
        # default texture: engine grey; sampler type inferred from texture at instance time
        default_tex = unreal.load_asset('/Engine/EngineResources/DefaultTexture')
        if default_tex:
            n.set_editor_property('texture', default_tex)
        nodes[name] = n
    for name, prop in (('BaseColor', unreal.MaterialProperty.MP_BASE_COLOR), ('Normal', unreal.MaterialProperty.MP_NORMAL), ('Roughness', unreal.MaterialProperty.MP_ROUGHNESS)):
        try:
            ok = mel.connect_material_property(nodes[name], '', prop)
            if ok is False:
                REPORT['warnings'].append('connect %s failed' % name)
        except Exception as exc:
            REPORT['warnings'].append('connect %s: %r' % (name, exc))
    try:
        mel.recompile_material(mat)
    except Exception:
        pass
    save(mat)
    return mat


def find_tex_path_for_key(m, key):
    # textures dict values are package paths / keys into texParams
    tx = m.get('texParams') or []
    base = None
    nor = None
    rough = None
    for item in tx:
        p = item.get('path') or ''
        if not p:
            continue
        base_name = p.split('.')[-1]
        low = base_name.lower()
        if low.endswith('_n') and nor is None:
            nor = base_name
        elif low.endswith('_r') and rough is None:
            rough = base_name
        elif (low.endswith('_d') or low.endswith('_d2')) and base is None:
            base = base_name
    if base is None:
        # fall back to textures dict values
        for v in (m.get('textures') or {}).values():
            if isinstance(v, str) and v:
                bn = v.split('.')[-1]
                low = bn.lower()
                if low.endswith('_n') and nor is None:
                    nor = bn
                elif low.endswith('_r') and rough is None:
                    rough = bn
                elif base is None:
                    base = bn
    return base, nor, rough


def make_mic(name, master, texmap, pkg):
    path = pkg + '/' + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mic = at.create_asset(name, pkg, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mic is None:
        return None
    mel.set_material_instance_parent(mic, master)
    for pname, tex in texmap.items():
        if tex is not None:
            try:
                mel.set_material_instance_texture_parameter_value(mic, pname, tex)
            except Exception as exc:
                REPORT['warnings'].append('%s %s: %r' % (name, pname, exc))
    try:
        mel.update_material_instance(mic)
    except Exception:
        pass
    save(mic)
    return mic


def import_house_anims():
    """Import house dialogue face + body PSAs into base girl001 and variant girl001b_02 anim folders."""
    src_dir = r'G:\cbjq_recon\anka_pack\animations\girl001_01\AnimPart00'
    body_src_dir = r'G:\cbjq_recon\anka_pack\animations\girl001_01\Anim\house'
    if not os.path.isdir(src_dir):
        REPORT['warnings'].append('house anim src missing')
        return 0
    face_clips = ['house_dialogue_happy01', 'house_dialogue_smile01', 'house_dialogue_talk01', 'house_dialogue_rest_idle01']
    body_clips = ['house_knee_idle01', 'house_watchtv_idle01', 'house_stand01']

    def parse_psa(path):
        d = open(path, 'rb').read()
        ds, nb = struct.unpack_from('<ii', d, 56)
        if ds <= 0 or nb <= 0 or nb > 4096:
            raise RuntimeError('bad PSA header ds=%s nb=%s' % (ds, nb))
        names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
        aoff = 64 + ds * nb
        o = aoff + 32
        tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
        tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
        if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
            raise RuntimeError('PSA count mismatch tb=%s kq=%s nf=%s nb=%s rate=%s' % (tb, kq, nf, nb, rate))
        ko = aoff + 32 + 168 + 32
        arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
        return names, nf, rate, arr

    def is_hair_track_name(name):
        n = name.lower()
        if 'lod0_hair' in n or 'bone_hair' in n or n == 'hair_bone':
            return True
        return ('_hair' in n) and not n.startswith('bip001')

    def is_collapsed_hair_track(arr, names, bi, nf):
        nb = len(names)
        for f in range(nf):
            k = arr[f * nb * 8 + bi * 8:f * nb * 8 + bi * 8 + 7]
            if (k[0] * k[0] + k[1] * k[1] + k[2] * k[2]) ** 0.5 > 0.01:
                return False
            if abs(k[6]) < 0.999 or abs(k[3]) > 0.01 or abs(k[4]) > 0.01 or abs(k[5]) > 0.01:
                return False
        return True

    def import_psa(asset_path, src, skel, mesh):
        arec = {'asset': asset_path, 'ok': False}
        try:
            names, nf, rate, arr = parse_psa(src)
            if eal.does_asset_exist(asset_path):
                eal.delete_asset(asset_path)
            asset_name = asset_path.rsplit('/', 1)[-1]
            anim_dir = asset_path.rsplit('/', 1)[0]
            fac = unreal.AnimSequenceFactory()
            fac.set_editor_property('target_skeleton', skel)
            seq = at.create_asset(asset_name, anim_dir, unreal.AnimSequence, fac)
            if seq is None:
                raise RuntimeError('create_asset returned None')
            ctrl = seq.controller
            ue_frames = max(1, int(round(nf * 30.0 / rate)))
            ctrl.open_bracket('CBJQ house PSA ' + asset_name, False)
            ctrl.set_frame_rate(unreal.FrameRate(numerator=30, denominator=1), False)
            ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
            kept = []
            skipped_hair = 0
            for bi, bn in enumerate(names):
                if is_hair_track_name(bn) and is_collapsed_hair_track(arr, names, bi, nf):
                    skipped_hair += 1
                    continue
                try:
                    if ctrl.add_bone_curve(bn, False):
                        kept.append(bi)
                except Exception:
                    pass
            tracked = 0
            for bi in kept:
                bn = names[bi]
                pos, rot = [], []
                for f in range(nf):
                    k = arr[f * len(names) * 8 + bi * 8:f * len(names) * 8 + bi * 8 + 8]
                    pos.append(unreal.Vector(x=float(k[0]), y=-float(k[1]), z=float(k[2])))
                    rot.append(unreal.Quat(x=float(k[3]), y=-float(k[4]), z=float(k[5]), w=float(k[6])))
                scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
                try:
                    if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                        tracked += 1
                except Exception:
                    pass
            ctrl.close_bracket(False)
            try:
                seq.set_preview_skeletal_mesh(mesh)
            except Exception:
                pass
            saved = save(seq)
            re = unreal.load_asset(asset_path)
            plen = round(float(re.get_play_length()), 4) if re is not None else 0.0
            arec.update({'added': len(kept), 'tracked': tracked, 'frames': nf, 'rate': rate, 'saved': bool(saved), 'playLength': plen})
            arec['ok'] = bool(tracked >= 1 and saved and re is not None and plen > 0.0)
        except Exception:
            arec['error'] = traceback.format_exc().splitlines()[-1]
        return arec

    targets = [
        ('girl001', '/Game/CBJQ/Characters/girl001/Anims/Face', '/Game/CBJQ/Characters/girl001/Anims/Body',
         '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
         '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary'),
        ('girl001b_02', '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Anims/Face', '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Anims/Body',
         '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Meshes/girl001b_02_Face',
         '/Game/CBJQ/Characters/girl001/Skins/girl001b_02/Meshes/girl001b_02_Body'),
    ]
    results = []
    okc = 0
    for tag, face_dir, body_dir, face_mesh_path, body_mesh_path in targets:
        try:
            face_mesh = unreal.load_asset(face_mesh_path)
            body_mesh = unreal.load_asset(body_mesh_path)
            face_skel = face_mesh.get_editor_property('skeleton') if isinstance(face_mesh, unreal.SkeletalMesh) else None
            body_skel = body_mesh.get_editor_property('skeleton') if isinstance(body_mesh, unreal.SkeletalMesh) else None
            if not face_skel or not body_skel:
                REPORT['warnings'].append('anim skeleton missing %s face_mesh=%s body_mesh=%s' % (tag, face_mesh_path, body_mesh_path))
                continue
            for clips, sub, dest_dir, skel, mesh in ((face_clips, 'Face', face_dir, face_skel, face_mesh), (body_clips, 'Body', body_dir, body_skel, body_mesh)):
                for clip in clips:
                    src = os.path.join(src_dir if sub == 'Face' else body_src_dir, 'girl001_01_%s.psa' % clip)
                    if not os.path.isfile(src):
                        REPORT['warnings'].append('psa missing ' + src)
                        continue
                    asset_name = '%s_%s' % (tag, clip)
                    rec = import_psa(dest_dir + '/' + asset_name, src, skel, mesh)
                    rec['target'] = tag
                    rec['clip'] = clip
                    results.append(rec)
                    if rec.get('ok'):
                        okc += 1
                    else:
                        REPORT['warnings'].append('anim failed %s/%s %s' % (tag, clip, rec.get('error', '')))
        except Exception as exc:
            REPORT['warnings'].append('anim target %s: %r' % (tag, exc))
    REPORT['anims_imported'] = okc
    REPORT['anims'] = results
    log('house anims imported=%d/%d' % (okc, len(results)))
    return okc


def build_map(instances, meshes, mesh_assets, mat_by_name):
    # New level with default game mode and simple interior lighting.
    try:
        if eal.does_asset_exist(MAP_PATH):
            eal.delete_asset(MAP_PATH)
    except Exception:
        pass
    ealib.new_level(MAP_PATH)
    world = ealib.get_editor_world()
    ws = world.get_world_settings()
    gm_cls = unreal.load_class(None, '/Script/CBJQ.CBJQHouseGameMode')
    if gm_cls:
        ws.set_editor_property('default_game_mode', gm_cls)
    else:
        REPORT['warnings'].append('CBJQHouseGameMode class not found')

    def spawn(cls, loc, rot=unreal.Rotator(0, 0, 0), label=None):
        a = ealib.spawn_actor_from_class(cls, loc, rot)
        if a and label:
            try:
                a.set_actor_label(label)
            except Exception:
                pass
        return a

    # Lighting: soft sun through windows + sky atmosphere + interior point lights (room x -400..450, y -600..580, z 0..370).
    dl = spawn(unreal.DirectionalLight, unreal.Vector(0, 0, 800), unreal.Rotator(pitch=-48.0, yaw=-35.0, roll=0.0), 'HouseSun')
    if dl:
        try:
            c = dl.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_intensity(3.2)
            c.set_editor_property('atmosphere_sun_light', True)
        except Exception as exc:
            REPORT['warnings'].append('sun: %r' % exc)
    sky = spawn(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), 'HouseSkyAtmosphere')
    sl = spawn(unreal.SkyLight, unreal.Vector(0, 0, 300), unreal.Rotator(0, 0, 0), 'HouseSkyLight')
    if sl:
        try:
            c = sl.get_component_by_class(unreal.SkyLightComponent)
            c.set_editor_property('real_time_capture', True)
            c.set_intensity(1.1)
        except Exception as exc:
            REPORT['warnings'].append('skylight: %r' % exc)
    for i, (lx, ly) in enumerate([(-120.0, -260.0), (150.0, 60.0), (150.0, 320.0), (-180.0, 150.0)]):
        pl = spawn(unreal.PointLight, unreal.Vector(lx, ly, 300.0), unreal.Rotator(0, 0, 0), 'HousePoint%d' % i)
        if pl:
            try:
                c = pl.get_component_by_class(unreal.PointLightComponent)
                c.set_intensity(9.0)
                c.set_editor_property('attenuation_radius', 900.0)
                c.set_light_color(unreal.LinearColor(1.0, 0.93, 0.82, 1.0))
                c.set_editor_property('source_radius', 12.0)
            except Exception as exc:
                REPORT['warnings'].append('point%d: %r' % (i, exc))
    # Spawn scene instances.
    placed = 0
    for inst in instances:
        mi = inst.get('mesh')
        if mi is None or mi >= len(meshes):
            continue
        mesh_name = 'SM_House_%02d' % mi
        sm = mesh_assets.get(mi)
        if sm is None:
            REPORT['static_mesh_fallbacks'] += 1
            continue
        m = inst.get('m') or [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
        loc = unreal.Vector(m[3], m[7], m[11])
        sx = math.sqrt(m[0] * m[0] + m[4] * m[4] + m[8] * m[8]) or 1.0
        sy = math.sqrt(m[1] * m[1] + m[5] * m[5] + m[9] * m[9]) or 1.0
        sz = math.sqrt(m[2] * m[2] + m[6] * m[6] + m[10] * m[10]) or 1.0
        # rotation from normalised axes (local X, Y, Z expressed in world)
        xax = unreal.Vector(m[0] / sx, m[4] / sx, m[8] / sx)
        yax = unreal.Vector(m[1] / sy, m[5] / sy, m[9] / sy)
        zax = unreal.Vector(m[2] / sz, m[6] / sz, m[10] / sz)
        # derive rotator: pitch from Z.x, yaw from Y.x, roll from Z.y (UE conventions)
        pitch = math.degrees(math.asin(max(-1.0, min(1.0, -zax.x)))) if hasattr(zax, 'x') else 0.0
        rot = unreal.Rotator(roll=0.0, pitch=pitch, yaw=math.degrees(math.atan2(yax.x, yax.y)))
        try:
            # Quaternion path is more robust for arbitrary rotations.
            mat = unreal.Matrix(
                unreal.Plane(xax.x, yax.x, zax.x, loc.x),
                unreal.Plane(xax.y, yax.y, zax.y, loc.y),
                unreal.Plane(xax.z, yax.z, zax.z, loc.z),
                unreal.Plane(0, 0, 0, 1))
            rot = mat.rotator()
        except Exception:
            pass
        actor = ealib.spawn_actor_from_object(sm, loc, rot)
        if not actor:
            REPORT['warnings'].append('spawn failed mesh %d' % mi)
            continue
        try:
            actor.set_actor_scale3d(unreal.Vector(sx, sy, sz))
            actor.set_actor_label('House_%s_%d' % (meshes[mi].get('name', mesh_name), placed))
            actor.set_folder_path('HouseScene')
            comp = actor.get_component_by_class(unreal.StaticMeshComponent)
            if comp:
                comp.set_collision_profile_name('BlockAll')
                if hasattr(comp, 'set_mobility'):
                    comp.set_mobility(unreal.ComponentMobility.STATIC)
        except Exception as exc:
            REPORT['warnings'].append('actor setup %d: %r' % (placed, exc))
        placed += 1
    # PlayerStart and an explicit marker for the interaction point.
    spawn(unreal.PlayerStart, unreal.Vector(*SPAWN), unreal.Rotator(0.0, 0.0, 0.0), 'HousePlayerStart')
    try:
        m = ealib.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(*INTERACT), unreal.Rotator(0, 0, 0))
        if m:
            m.set_actor_label('HouseInteractPoint')
    except Exception:
        pass
    try:
        saved = unreal.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH)
    except Exception:
        saved = ealib.save_current_level()
    REPORT['instances_placed'] = placed
    REPORT['map_saved'] = bool(saved)
    log('map saved=%s placed=%d' % (saved, placed))


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(EVID, exist_ok=True)
    rich = json.load(io.open(SRC_JSON, encoding='utf-8'))
    meshes = rich['meshes']
    instances = rich['instances']
    mats = rich['materials']
    REPORT['source_meshes'] = len(meshes)
    REPORT['source_instances'] = len(instances)
    REPORT['source_materials'] = len(mats)

    # 1) textures used by materials
    used_tex = {}
    mat_tex = {}
    for key, m in mats.items():
        base, nor, rough = find_tex_path_for_key(m, key)
        mat_tex[key] = (base, nor, rough)
        for t in (base, nor, rough):
            if t:
                used_tex[t] = None
    tex_assets = {}
    tex_dir = DEST + '/Textures'
    for t in sorted(used_tex):
        src = os.path.join(RAW_TEX, t + '.png')
        if not os.path.isfile(src):
            REPORT['textures_missing'].append(t)
            continue
        tex = import_png(src, tex_dir, 'T_' + safe_name(t))
        if tex is None:
            REPORT['textures_missing'].append(t)
            continue
        tex_assets[t] = tex
        REPORT['textures'] += 1
    log('textures imported=%d missing=%d' % (REPORT['textures'], len(REPORT['textures_missing'])))

    # 2) material master + MICs
    master = build_master_material()
    mat_pkg = DEST + '/Materials'
    fallback_a = unreal.load_asset(FALLBACK_MAT)
    mat_by_key = {}
    used_names = set()
    for key, m in mats.items():
        obj = mat_key_to_objname(key)
        base, nor, rough = mat_tex[key]
        if base and base in tex_assets:
            name = 'MI_House_' + safe_name(obj)
            while name.lower() in used_names:
                name += '_'
            used_names.add(name.lower())
            mic = make_mic(name, master, {
                'BaseColor': tex_assets.get(base),
                'Normal': tex_assets.get(nor) if nor else None,
                'Roughness': tex_assets.get(rough) if rough else None,
            }, mat_pkg)
            if mic:
                mat_by_key[key] = mic
                REPORT['materials'] += 1
                continue
        mat_by_key[key] = fallback_a
        REPORT['fallback_materials'].append(obj)
        REPORT['fallback_count'] += 1
    log('materials built=%d fallback=%d' % (REPORT['materials'], REPORT['fallback_count']))

    # 3) meshes from gltf
    mesh_dir = DEST + '/Meshes'
    mesh_assets = {}
    for i, mesh in enumerate(meshes):
        res = write_gltf(mesh, i, WORK)
        if not res:
            REPORT['mesh_fallbacks'].append(i)
            continue
        gpath, mat_names = res
        sm = import_mesh(gpath, 'SM_House_%02d' % i, mesh_dir)
        if sm is None:
            REPORT['warnings'].append('gltf mesh import failed %d' % i)
            continue
        mesh_assets[i] = sm
        REPORT['meshes'] += 1
    log('meshes imported=%d/%d' % (REPORT['meshes'], len(meshes)))

    # 4) assign materials to static mesh slots by slot name
    name_to_mat = {}
    for key, m in mats.items():
        obj = mat_key_to_objname(key)
        name_to_mat[obj] = mat_by_key.get(key, fallback_a)
        name_to_mat[safe_name(obj)] = mat_by_key.get(key, fallback_a)
    for i, sm in mesh_assets.items():
        try:
            slots = sm.get_editor_property('static_materials')
            for si, slot in enumerate(slots):
                sn = str(slot.get_editor_property('material_slot_name'))
                mat = name_to_mat.get(sn) or name_to_mat.get(safe_name(sn))
                if mat is None:
                    # try matching by section order of gltf material names
                    mat = fallback_a
                    REPORT['mesh_fallbacks'].append('%d:%s' % (i, sn))
                sm.set_material(si, mat)
            save(sm)
        except Exception as exc:
            REPORT['warnings'].append('assign mat mesh %d: %r' % (i, exc))

    # 5) map
    build_map(instances, meshes, mesh_assets, mat_by_key)

    # 6) house anims (face dialogue + body clips)
    try:
        import_house_anims()
    except Exception:
        REPORT['warnings'].append('anims: ' + traceback.format_exc())

    REPORT['ok'] = not REPORT['errors']
    log('DONE ok=%s meshes=%d instances=%d textures=%d mats=%d fallback=%d' % (
        REPORT['ok'], REPORT['meshes'], REPORT.get('instances_placed', 0), REPORT['textures'], REPORT['materials'], REPORT['fallback_count']))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(os.path.join(EVID, 'house_import_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
