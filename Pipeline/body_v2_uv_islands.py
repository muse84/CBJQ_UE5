# -*- coding: utf-8 -*-
"""R1-B2: UV connected-island split of girl007a_04 body00 skin primitive + skin classification + crops.
Read-only source: G:/cbjq_recon/work/characters_unpack/meshes/girl007a_04/.../*.gltf + body00_d.png
Outputs (gitignored): Evidence/m6/realism_pilot/body_v2/tex_src/{girl007a_04_body00_d.png, body00_skinmask.png,
  body00_islands_overlay.png, crops/<id>_crop.png, _mask.png, _overlay.png} + islands.json
Run: python Pipeline/body_v2_uv_islands.py
"""
import io
import json
import os
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
OUT = os.path.join(EV, 'body_v2')
TEX_OUT = os.path.join(OUT, 'tex_src')
CROPS = os.path.join(TEX_OUT, 'crops')
GLTF = r'G:\cbjq_recon\work\characters_unpack\meshes\girl007a_04\girl007a_04_body01_skm\Game\Characters\Girl\girl007a_04\girl007a_04_body01_skm.gltf'
ALBEDO = r'G:\cbjq_recon\work\characters_unpack\meshes\girl007a_04\girl007a_04_body01_skm\Game\Characters\Girl\girl007a_04\girl007a_04_body00_d.png'
MAX_ISLANDS = 16


def read_gltf(path):
    d = json.load(io.open(path, encoding='utf-8'))
    base = os.path.dirname(path)
    bin_data = open(os.path.join(base, d['buffers'][0]['uri']), 'rb').read()
    return d, bin_data


CT = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def acc(d, bin_data, idx):
    a = d['accessors'][idx]
    bv = d['bufferViews'][a['bufferView']]
    fmt, sz = CT[a['componentType']]
    n = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', n * sz)
    out = []
    for i in range(a['count']):
        vals = struct.unpack_from('<' + fmt * n, bin_data, off + i * stride)
        out.append(vals if n > 1 else vals[0])
    return np.array(out)


def skin_classifier(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx = rgb.max(2); mn = rgb.min(2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    return (r > 0.28) & (r > g * 1.03) & (r > b * 1.10) & (g > b * 0.82) & (lum > 0.20) & (lum < 0.94) & (sat > 0.10) & (sat < 0.62)


def main():
    os.makedirs(CROPS, exist_ok=True)
    alb_im = Image.open(ALBEDO).convert('RGB')
    W, H = alb_im.size
    alb = np.asarray(alb_im).astype(np.float32) / 255.0
    alb_im.save(os.path.join(TEX_OUT, 'girl007a_04_body00_d.png'))
    skin_px = skin_classifier(alb)

    d, bin_data = read_gltf(GLTF)
    prim = None
    for m in d['meshes']:
        for p in m['primitives']:
            mat = d['materials'][p['material']]['name'] if 'material' in p else ''
            if 'body00' in mat.lower():
                prim = p
                mat_name = mat
                break
    if prim is None:
        raise SystemExit('body00 primitive not found')
    pos = acc(d, bin_data, prim['attributes']['POSITION']).astype(np.float32)
    uv = acc(d, bin_data, prim['attributes']['TEXCOORD_0']).astype(np.float32)
    idx = acc(d, bin_data, prim['indices']).astype(np.int64).reshape(-1)
    nv = len(pos)

    # welded position ids
    wr = np.round(pos / 2e-4).astype(np.int64)
    wmap = {}
    wid = np.zeros(nv, dtype=np.int64)
    for i in range(nv):
        k = (int(wr[i, 0]), int(wr[i, 1]), int(wr[i, 2]))
        if k not in wmap:
            wmap[k] = len(wmap)
        wid[i] = wmap[k]

    parent = list(range(nv))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # connect vertices sharing same welded position AND same UV (seam-safe UV island connectivity)
    key_rep = {}
    for i in range(nv):
        k = (int(wid[i]), int(round(float(uv[i, 0]) * 16384)), int(round(float(uv[i, 1]) * 16384)))
        if k in key_rep:
            union(key_rep[k], i)
        else:
            key_rep[k] = i
    tris = idx.reshape(-1, 3)
    for t in tris:
        union(int(t[0]), int(t[1])); union(int(t[0]), int(t[2]))

    # islands by root of each triangle
    root_tris = {}
    for ti, t in enumerate(tris):
        root_tris.setdefault(find(int(t[0])), []).append(ti)

    # per-island raster mask + uv bbox + 3D stats
    uv_pix = np.stack([uv[:, 0] * W, (1.0 - uv[:, 1]) * H], axis=1)
    ymin, ymax = float(pos[:, 1].min()), float(pos[:, 1].max())
    zmax = float(np.abs(pos[:, 2]).max())
    islands = []
    for root, tlist in root_tris.items():
        tri_pts = tris[tlist]
        verts = np.unique(tri_pts.reshape(-1))
        u = uv_pix[verts]
        x0, y0 = int(np.floor(u[:, 0].min())), int(np.floor(u[:, 1].min()))
        x1, y1 = int(np.ceil(u[:, 0].max())), int(np.ceil(u[:, 1].max()))
        x0 = max(0, min(W - 1, x0)); y0 = max(0, min(H - 1, y0)); x1 = max(1, min(W, x1)); y1 = max(1, min(H, y1))
        m = Image.new('L', (W, H), 0)
        dr = ImageDraw.Draw(m)
        for ti in tlist:
            t = tris[ti]
            pts = [(float(uv_pix[v, 0]), float(uv_pix[v, 1])) for v in t]
            dr.polygon(pts, fill=255, outline=255)
        ma = np.asarray(m) > 0
        area = int(ma.sum())
        if area == 0:
            continue
        frac = float(skin_px[ma].mean())
        c = pos[verts].mean(axis=0)
        yn = (float(c[1]) - ymin) / max(ymax - ymin, 1e-4)
        zn = abs(float(c[2])) / max(zmax, 1e-4)
        if yn < 0.45:
            region = 'leg_foot'
        elif zn > 0.55:
            region = 'shoulder' if yn > 0.75 else 'arm_forearm_hand'
        elif yn > 0.86:
            region = 'neck_head'
        else:
            region = 'torso'
        islands.append({'root': int(root), 'area_px': area, 'skin_frac': round(frac, 4), 'region': region,
                        'uv_bbox_px': [x0, y0, x1, y1], 'centroid3d': [round(float(x), 4) for x in c],
                        'tri_count': len(tlist), 'mask': ma})
    islands.sort(key=lambda i: -i['area_px'])
    skin_islands = [i for i in islands if i['skin_frac'] >= 0.35 and i['area_px'] >= 500][:MAX_ISLANDS]
    for n, isl in enumerate(skin_islands):
        isl['id'] = 'isl%02d_%s' % (n, isl['region'])

    # global skin mask = union of selected skin islands (binary, full-res)
    gmask = np.zeros((H, W), dtype=bool)
    for isl in skin_islands:
        gmask |= isl['mask']
    Image.fromarray((gmask * 255).astype(np.uint8), 'L').save(os.path.join(TEX_OUT, 'body00_skinmask.png'))

    # overlay visualisation
    ov = alb.copy()
    palette = [(0.1, 0.9, 0.2), (0.9, 0.2, 0.2), (0.2, 0.4, 0.95), (0.95, 0.75, 0.1), (0.8, 0.2, 0.8), (0.1, 0.85, 0.85)]
    for n, isl in enumerate(skin_islands):
        col = palette[n % len(palette)]
        ma = isl['mask']
        for ch in range(3):
            ov[..., ch] = np.where(ma, ov[..., ch] * 0.35 + col[ch] * 0.65, ov[..., ch])
    ov_im = Image.fromarray(np.clip(ov * 255, 0, 255).astype(np.uint8), 'RGB')
    dr = ImageDraw.Draw(ov_im)
    for isl in skin_islands:
        x0, y0, x1, y1 = isl['uv_bbox_px']
        dr.rectangle([x0, y0, x1, y1], outline=(255, 255, 255))
        dr.text((x0 + 2, y0 + 2), isl['id'], fill=(255, 255, 255))
    ov_im.save(os.path.join(TEX_OUT, 'body00_islands_overlay.png'))

    # per-island crops (margin 8% of bbox, size 512..1024, square padded with original pixels)
    for isl in skin_islands:
        x0, y0, x1, y1 = isl['uv_bbox_px']
        bw, bh = x1 - x0, y1 - y0
        margin = max(12, int(round(0.10 * max(bw, bh))))
        cx0, cy0, cx1, cy1 = x0 - margin, y0 - margin, x1 + margin, y1 + margin
        # expand to square of side 512..1024
        side = int(min(1024, max(512, max(cx1 - cx0, cy1 - cy0))))
        ccx, ccy = (x0 + x1) // 2, (y0 + y1) // 2
        cx0, cy0 = ccx - side // 2, ccy - side // 2
        cx1, cy1 = cx0 + side, cy0 + side
        # pad original albedo by edge replicate for out-of-bounds areas
        pad = side
        apad = np.pad(alb, ((pad, pad), (pad, pad), (0, 0)), mode='edge')
        mpad = np.pad(isl['mask'], ((pad, pad), (pad, pad)), mode='constant')
        ax0, ay0 = cx0 + pad, cy0 + pad
        crop = apad[ay0:ay0 + side, ax0:ax0 + side]
        cmask = mpad[ay0:ay0 + side, ax0:ax0 + side]
        crop_im = Image.fromarray((crop * 255 + 0.5).astype(np.uint8), 'RGB')
        crop_im.save(os.path.join(CROPS, isl['id'] + '_crop.png'))
        mask_im = Image.fromarray((cmask * 255).astype(np.uint8), 'L')
        mask_im.save(os.path.join(CROPS, isl['id'] + '_mask.png'))
        # overlay preview
        ovc = crop.copy()
        ovc[..., 1] = np.where(cmask, ovc[..., 1] * 0.3 + 0.7, ovc[..., 1])
        ovc[..., 0] = np.where(cmask, ovc[..., 0] * 0.7, ovc[..., 0])
        ovc[..., 2] = np.where(cmask, ovc[..., 2] * 0.7, ovc[..., 2])
        Image.fromarray((ovc * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(CROPS, isl['id'] + '_overlay.png'))
        isl['crop_rect_global'] = [cx0, cy0, cx1, cy1]
        isl['crop_size'] = side

    manifest = {'gltf': GLTF, 'albedo': ALBEDO, 'texture_size': [W, H], 'material': mat_name,
                'total_islands': len(islands), 'skin_islands': len(skin_islands),
                'skin_mask_coverage': round(float(gmask.mean()), 4),
                'all_islands': [{k: v for k, v in i.items() if k != 'mask'} for i in islands[:40]],
                'islands': [{k: v for k, v in i.items() if k != 'mask'} for i in skin_islands]}
    with io.open(os.path.join(OUT, 'islands.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print('islands total', len(islands), 'skin', len(skin_islands), 'coverage', manifest['skin_mask_coverage'])
    for i in skin_islands:
        print(i['id'], 'area', i['area_px'], 'skin', i['skin_frac'], 'bbox', i['uv_bbox_px'], 'crop', i['crop_size'])


if __name__ == '__main__':
    main()
