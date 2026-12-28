# -*- coding: utf-8 -*-
"""Prepare R1 skin-only img2img inputs + masks (girl001 base face + girl007a_04 body skin).
Read-only sources: Evidence/m6/character_materials/src_tex/T_girl001_face01_d.png
                   G:/cbjq_recon/work/characters_unpack/meshes/girl007a_04/**/girl007a_04_body00_d.png
Outputs (gitignored): Evidence/m6/realism_pilot/tex_src/{girl001_face01_d.png, girl007a_04_body00_d.png, *_mask.png, *_mask_overlay.png}
Run: python Pipeline/make_realism_masks.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
OUT = os.path.join(EV, 'tex_src')
FACE_SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'src_tex', 'T_girl001_face01_d.png')
BODY_SRC_CANDIDATES = [
    r'G:\cbjq_recon\work\characters_unpack\meshes\girl007a_04',
]


def find_body():
    for base in BODY_SRC_CANDIDATES:
        for dp, dn, fn in os.walk(base):
            for f in fn:
                if f.lower() == 'girl007a_04_body00_d.png':
                    return os.path.join(dp, f)
    return None


def blur(arr, r):
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32) / 255.0


def morph(mask, op, k):
    im = Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), 'L')
    im = im.filter(ImageFilter.MaxFilter(k) if op == 'dilate' else ImageFilter.MinFilter(k))
    return np.asarray(im).astype(np.float32) / 255.0


def skin_mask(rgb, kind):
    r = rgb[..., 0]; g = rgb[..., 1]; b = rgb[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx = rgb.max(axis=2); mn = rgb.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    # warm human skin range, excluding dark linework/hair and bluish/green cloth
    skin = (r > 0.28) & (r > g * 1.03) & (r > b * 1.10) & (g > b * 0.82) & (lum > 0.20) & (lum < 0.94) & (sat > 0.10) & (sat < 0.62)
    # lips (strong red saturated) excluded for a single consistent skin-only rule
    lip = (sat > 0.50) & (r > 0.50) & (r > g * 1.30)
    lip = morph(lip.astype(np.float32), 'dilate', 9)
    mask = (skin & ~(lip > 0.5)).astype(np.float32)
    # remove small speckles / close holes
    mask = morph(mask, 'erode', 5)
    mask = morph(mask, 'dilate', 7)
    mask = (blur(mask, 3.0) > 0.5).astype(np.float32)
    mask = blur(mask, 2.5)
    if kind == 'face':
        # keep the feathered mask away from the image border where atlas islands end
        mask[:4, :] = 0; mask[-4:, :] = 0; mask[:, :4] = 0; mask[:, -4:] = 0
    return np.clip(mask, 0, 1)


def process(kind, src, dst_stem):
    im = Image.open(src).convert('RGB')
    rgb = np.asarray(im).astype(np.float32) / 255.0
    m = skin_mask(rgb, kind)
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, dst_stem + '.png'))
    Image.fromarray((m * 255 + 0.5).astype(np.uint8), 'L').save(os.path.join(OUT, dst_stem + '_mask.png'))
    overlay = rgb.copy()
    overlay[..., 0] = np.clip(overlay[..., 0] * (1 - 0.55 * m) + 0.55 * m * 0.1, 0, 1)
    overlay[..., 1] = np.clip(overlay[..., 1] * (1 - 0.55 * m) + 0.55 * m * 0.9, 0, 1)
    overlay[..., 2] = np.clip(overlay[..., 2] * (1 - 0.55 * m) + 0.55 * m * 0.1, 0, 1)
    Image.fromarray((overlay * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(OUT, dst_stem + '_mask_overlay.png'))
    return {'source': src, 'size': list(im.size), 'mask_mean_coverage': round(float(m.mean()), 4),
            'mask_path': os.path.join(OUT, dst_stem + '_mask.png'), 'input': os.path.join(OUT, dst_stem + '.png'),
            'overlay': os.path.join(OUT, dst_stem + '_mask_overlay.png')}


def main():
    os.makedirs(OUT, exist_ok=True)
    rec = {'face': process('face', FACE_SRC, 'girl001_face01_d')}
    body = find_body()
    if body:
        rec['body'] = process('body', body, 'girl007a_04_body00_d')
    else:
        rec['body'] = {'error': 'girl007a_04_body00_d.png not found'}
    with io.open(os.path.join(EV, 'mask_report.json'), 'w', encoding='utf-8') as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == '__main__':
    main()
