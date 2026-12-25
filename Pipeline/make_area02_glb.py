"""Convert the SBGEO001 area02 world extraction into one GLB per unique mesh plus an instance manifest.

Input is produced by G:\\cbjq_recon\\tools\\GeoExtract using the 9 area02 streaming map packages.
We have positions/indices only from GeoExtract, so this exporter computes smooth vertex normals
and emits zero UVs; textures/materials are not reconstructed here.
"""
import argparse
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np


def pad4(b, fill=b'\x00'):
    return b + fill * ((-len(b)) % 4)


def quat_from_rot(r):
    # r: 3x3 proper rotation, row-major columns = local axes.
    t = r[0, 0] + r[1, 1] + r[2, 2]
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        w = 0.25 * s
        x = (r[2, 1] - r[1, 2]) / s
        y = (r[0, 2] - r[2, 0]) / s
        z = (r[1, 0] - r[0, 1]) / s
    elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
        s = np.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2
        w = (r[2, 1] - r[1, 2]) / s
        x = 0.25 * s
        y = (r[0, 1] + r[1, 0]) / s
        z = (r[0, 2] + r[2, 0]) / s
    elif r[1, 1] > r[2, 2]:
        s = np.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2
        w = (r[0, 2] - r[2, 0]) / s
        x = (r[0, 1] + r[1, 0]) / s
        y = 0.25 * s
        z = (r[1, 2] + r[2, 1]) / s
    else:
        s = np.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2
        w = (r[1, 0] - r[0, 1]) / s
        x = (r[0, 2] + r[2, 0]) / s
        y = (r[1, 2] + r[2, 1]) / s
        z = 0.25 * s
    q = np.array([x, y, z, w], dtype=np.float64)
    q /= max(np.linalg.norm(q), 1e-12)
    return q


def decompose(m):
    cols = [m[:, i].copy() for i in range(3)]
    scale = [float(np.linalg.norm(c)) for c in cols]
    if np.linalg.det(m[:, :3]) < 0:
        cols[0] = -cols[0]
        scale[0] = -scale[0]
    rot = np.column_stack([c / max(np.linalg.norm(c), 1e-12) for c in cols])
    q = quat_from_rot(rot)
    t = m[:, 3]
    return [float(t[0]), float(t[1]), float(t[2]), float(q[0]), float(q[1]), float(q[2]), float(q[3]),
            float(scale[0]), float(scale[1]), float(scale[2])]


def build_glb(name, verts, indices, normals):
    """Write one untextured glTF 2.0 binary containing positions, normals, UV0 and indices."""
    nv = len(verts)
    ni = len(indices)
    pos = np.ascontiguousarray(verts, dtype='<f4')
    nrm = np.ascontiguousarray(normals, dtype='<f4')
    uv = np.zeros((nv, 2), dtype='<f4')
    idx = np.ascontiguousarray(indices, dtype='<u4')
    pbuf, nbuf, ubuf, ibuf = pad4(pos.tobytes()), pad4(nrm.tobytes()), pad4(uv.tobytes()), pad4(idx.tobytes())
    blob = pbuf + nbuf + ubuf + ibuf
    off_p = 0
    off_n = len(pbuf)
    off_u = off_n + len(nbuf)
    off_i = off_u + len(ubuf)
    views = [
        {'buffer': 0, 'byteOffset': off_p, 'byteLength': nv * 12, 'target': 34962},
        {'buffer': 0, 'byteOffset': off_n, 'byteLength': nv * 12, 'target': 34962},
        {'buffer': 0, 'byteOffset': off_u, 'byteLength': nv * 8, 'target': 34962},
        {'buffer': 0, 'byteOffset': off_i, 'byteLength': ni * 4, 'target': 34963},
    ]
    accessors = [
        {'bufferView': 0, 'componentType': 5126, 'count': nv, 'type': 'VEC3',
         'min': [float(x) for x in pos.min(0)], 'max': [float(x) for x in pos.max(0)]},
        {'bufferView': 1, 'componentType': 5126, 'count': nv, 'type': 'VEC3'},
        {'bufferView': 2, 'componentType': 5126, 'count': nv, 'type': 'VEC2'},
        {'bufferView': 3, 'componentType': 5125, 'count': ni, 'type': 'SCALAR'},
    ]
    doc = {
        'asset': {'version': '2.0', 'generator': 'CBJQ area02 SBGEO001 exporter'},
        'scene': 0,
        'scenes': [{'nodes': [0], 'name': name}],
        'nodes': [{'mesh': 0, 'name': name}],
        'meshes': [{'name': name, 'primitives': [{
            'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2},
            'indices': 3, 'material': 0, 'mode': 4}]}],
        'materials': [{'name': 'Slot_0',
                       'pbrMetallicRoughness': {'baseColorFactor': [0.55, 0.55, 0.55, 1.0],
                                                'metallicFactor': 0.0, 'roughnessFactor': 0.85},
                       'doubleSided': True}],
        'accessors': accessors,
        'bufferViews': views,
        'buffers': [{'byteLength': len(blob)}],
    }
    raw = json.dumps(doc, separators=(',', ':')).encode('utf-8')
    js = pad4(raw, b' ')
    total = 12 + 8 + len(js) + 8 + len(blob)
    return (struct.pack('<III', 0x46546C67, 2, total) + struct.pack('<II', len(js), 0x4E4F534A) + js
            + struct.pack('<II', len(blob), 0x004E4942) + blob)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sbgeo', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--manifest', required=True)
    args = ap.parse_args()
    sys.path.insert(0, r'G:\cbjq_recon\tools')
    import maps_read
    meshes, inst = maps_read.load(args.sbgeo)
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    inst_by_mesh = {}
    for mid, kind, m in inst:
        inst_by_mesh.setdefault(mid, []).append((kind, decompose(m)))
    t0 = time.time()
    man = {'source': args.sbgeo, 'meshes': [], 'stats': {}}
    total_tris = 0
    total_bytes = 0
    for m in meshes:
        mid = m['id']
        if mid not in inst_by_mesh:
            continue
        name = m['name']
        verts = m['verts'].astype('f4')
        idx = m['indices'].astype('u4')
        normals = np.zeros_like(verts, dtype='f4')
        if len(idx) >= 3:
            tri = idx[: (len(idx) // 3) * 3].reshape(-1, 3).astype('i8')
            a, b, c = verts[tri[:, 0]], verts[tri[:, 1]], verts[tri[:, 2]]
            fn = np.cross(b - a, c - a).astype('f8')
            # accumulate face normals to vertices
            for k in range(3):
                np.add.at(normals, tri[:, k], fn.astype('f4'))
        ln = np.linalg.norm(normals, axis=1, keepdims=True)
        normals = np.divide(normals, np.maximum(ln, 1e-8)).astype('f4')
        glb = build_glb(name, verts, idx, normals)
        p = out / (name + '.glb')
        p.write_bytes(glb)
        rows = inst_by_mesh[mid]
        total_tris += len(idx) // 3
        total_bytes += len(glb)
        man['meshes'].append({
            'id': mid, 'name': name, 'path': m['path'], 'glb': str(p), 'bytes': len(glb),
            'vertexCount': int(len(verts)), 'triangles': int(len(idx) // 3),
            'materialSlots': [str(x) for x in m['mats']],
            'sections': [list(map(int, s)) for s in m['sections']],
            'instances': [{'kind': int(k), 'transform': t} for k, t in rows],
        })
        if len(man['meshes']) % 50 == 0:
            print('built', len(man['meshes']), 'elapsed', round(time.time() - t0, 1), flush=True)
    man['stats'] = {
        'meshCount': len(man['meshes']), 'instanceCount': sum(len(x['instances']) for x in man['meshes']),
        'totalTriangles': total_tris, 'glbTotalBytes': total_bytes, 'elapsedSec': round(time.time() - t0, 2),
        'note': 'SBGEO001 has positions/indices only; normals computed, UVs zero, no source textures mapped.',
    }
    Path(args.manifest).write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done', man['stats'])


if __name__ == '__main__':
    main()
