# -*- coding: utf-8 -*-
"""Derive second-layer skin / outfit / hair detail textures for character_life (local Python).

Reads existing source PNGs in Evidence/m6/character_materials/src_tex and writes NEW versioned
maps to Evidence/m6/character_life/derived_src/ (old derived_src/ and original textures untouched).
The 'V2' layers are additive overlays: linear channels centered on 0.5 for detail albedo, masks
0..1, tileable normal maps. UE import is done by Pipeline/ue/character_life_materials.py.
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'src_tex')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_life', 'derived_src')
GIRLS = ('girl001', 'girl002', 'girl007')
SEEDS = {'girl001': 1101, 'girl002': 1202, 'girl007': 1707}
FACE_D = {'girl001': 'T_girl001_face01_d.png', 'girl002': 'girl002_face01_d.png', 'girl007': 'girl007_face01_d.png'}


def value_noise(size, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells)).astype(np.float32)
    y = np.linspace(0, cells, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0, cells, size, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(int); xi = np.floor(x).astype(int)
    yf = y - yi; xf = x - xi
    yf = yf * yf * (3 - 2 * yf); xf = xf * xf * (3 - 2 * xf)
    y0 = yi % cells; y1 = (yi + 1) % cells
    x0 = xi % cells; x1 = (xi + 1) % cells
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
    top = a + (b - a) * xf[None, :]
    bot = c + (d - c) * xf[None, :]
    return top + (bot - top) * yf[:, None]


def fbm(size, base_cells, octaves, seed, persistence=0.55):
    out = np.zeros((size, size), np.float32); amp = 1.0; norm = 0.0; cells = base_cells
    for o in range(octaves):
        out += amp * value_noise(size, cells, seed + o * 17)
        norm += amp; amp *= persistence; cells *= 2
    return out / norm


def aniso_noise(size, cells_x, cells_y, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells_y, cells_x)).astype(np.float32)
    y = np.linspace(0, cells_y, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0, cells_x, size, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(int); xi = np.floor(x).astype(int)
    yf = y - yi; xf = x - xi
    yf = yf * yf * (3 - 2 * yf); xf = xf * xf * (3 - 2 * xf)
    y0 = yi % cells_y; y1 = (yi + 1) % cells_y
    x0 = xi % cells_x; x1 = (xi + 1) % cells_x
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
    top = a + (b - a) * xf[None, :]
    bot = c + (d - c) * xf[None, :]
    return top + (bot - top) * yf[:, None]


def blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def ellipse(h, w, cx, cy, sx, sy):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx / w - cx) / sx; v = (yy / h - cy) / sy
    return np.exp(-(u * u + v * v))


def make_normal_from_height(height, strength_x, strength_y):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dx * strength_x; ny = -dy * strength_y; nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln, ny / ln, nz / ln], axis=-1) * 0.5 + 0.5


def save_png(arr, name, gamma_encode=False):
    os.makedirs(OUT, exist_ok=True)
    a = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if gamma_encode:
        a = np.power(a, 1.0 / 2.2)
    mode = 'RGB' if a.ndim == 3 else 'L'
    Image.fromarray(np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8), mode).save(os.path.join(OUT, name))


def load_rgb(fname, size):
    im = Image.open(os.path.join(SRC, fname)).convert('RGB')
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


def face_masks(size=1024):
    cheeks = 0.5 * (ellipse(size, size, 0.26, 0.47, 0.11, 0.12) + ellipse(size, size, 0.74, 0.47, 0.11, 0.12))
    tzone = np.clip(0.75 * ellipse(size, size, 0.50, 0.27, 0.075, 0.20) +
                    0.65 * ellipse(size, size, 0.50, 0.10, 0.24, 0.07), 0, 1)
    nose = ellipse(size, size, 0.50, 0.47, 0.045, 0.055)
    lids = 0.5 * (ellipse(size, size, 0.355, 0.315, 0.075, 0.055) + ellipse(size, size, 0.645, 0.315, 0.075, 0.055))
    lips = np.clip(ellipse(size, size, 0.50, 0.625, 0.115, 0.07) + 0.9 * ellipse(size, size, 0.50, 0.665, 0.075, 0.04), 0, 1)
    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    hairline = np.clip((0.17 - yy) / 0.10, 0, 1) * np.ones((1, size), np.float32)
    return cheeks, tzone, nose, lids, lips, hairline


def face_detail(girl):
    size = 1024
    seed = SEEDS[girl]
    cheeks, tzone, nose, lids, lips, hairline = face_masks(size)
    mott = (fbm(size, 7, 3, seed + 1) - 0.5) * 0.030
    blot = np.clip((fbm(size, 4, 2, seed + 2) - 0.55) * 2.0, 0, 1) * 0.020
    freckle_n = fbm(size, 96, 2, seed + 3)
    freckles = blur(np.clip((freckle_n - 0.60) / 0.10, 0, 1), 1.1) * np.clip(0.55 * cheeks + 0.35 * nose + 0.15, 0, 1)
    # Center every channel: additive shader detail must not change ROI mean skin colour.
    dr = 0.055 * cheeks + 0.040 * lids + 0.070 * freckles + 0.025 * lips + mott + blot - 0.060 * hairline
    dg = -0.022 * cheeks - 0.016 * lids - 0.026 * freckles - 0.010 * lips + 0.6 * mott + 0.6 * blot - 0.060 * hairline
    db = -0.018 * cheeks - 0.012 * lids - 0.020 * freckles - 0.008 * lips + 0.5 * mott + 0.5 * blot - 0.055 * hairline
    diff = np.stack([dr, dg, db], axis=-1)
    diff -= diff.reshape(-1, 3).mean(axis=0, keepdims=True)
    diff = np.clip(diff, -0.11, 0.11)
    detail = 0.5 + diff
    save_png(detail, 'T_Char_%s_FaceDetail_d.png' % girl, gamma_encode=True)
    return {
        'detail_mean_linear': [round(float(x), 6) for x in detail.reshape(-1, 3).mean(axis=0)],
        'detail_min_linear': [round(float(x), 4) for x in detail.min(axis=(0, 1))],
        'detail_max_linear': [round(float(x), 4) for x in detail.max(axis=(0, 1))],
        'freckle_frac': round(float((freckles > 0.2).mean()), 4),
    }


def oil_masks(girl):
    size = 1024
    cheeks, tzone, nose, lids, lips, hairline = face_masks(size)
    oil = np.clip(0.60 * tzone + 0.55 * nose + 0.30 * lids + 0.45 * lips, 0, 1)
    save_png(oil, 'T_Char_%s_OilMask_r.png' % girl, gamma_encode=True)
    return {'oil_mean': round(float(oil.mean()), 4), 'oil_max': round(float(oil.max()), 4)}


def fine_normals(girl):
    seed = SEEDS[girl]
    out = {}
    for tag, cells, sx, sy in (('PoreFine', (40, 80, 160), 5.5, 5.5), ('BodyPoreFine', (32, 64, 128), 5.0, 5.0)):
        h = 0.50 * value_noise(512, cells[0], seed + 20) + 0.32 * value_noise(512, cells[1], seed + 21) + 0.18 * value_noise(512, cells[2], seed + 22)
        n = make_normal_from_height(h, sx, sy)
        save_png(n, 'T_Char_%s_%s_n.png' % (girl, tag))
        out[tag] = {'height_std': round(float(h.std()), 4)}
    return out


def hair_fine(girl):
    size = 1024
    seed = SEEDS[girl] + 30
    h = 0.55 * aniso_noise(size, 150, 4, seed) + 0.45 * aniso_noise(size, 300, 10, seed + 1)
    n = make_normal_from_height(h, 6.0, 2.2)
    save_png(n, 'T_Char_%s_HairFine_n.png' % girl)
    return {'hair_fine_height_std': round(float(h.std()), 4)}


def shared_outfit():
    size = 512
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    # tileable plain weave: over/under crossings + soft yarn noise
    weave = 0.5 + 0.24 * np.sin(2 * np.pi * 20 * xx) * np.sin(2 * np.pi * 20 * yy) \
        + 0.12 * value_noise(size, 64, 9101) + 0.07 * value_noise(size, 128, 9102)
    save_png(make_normal_from_height(weave, 5.5, 5.5), 'T_Char_ClothWeave_n.png')
    grain = 0.5 + 0.34 * fbm(size, 18, 4, 9201) + 0.16 * value_noise(size, 96, 9202)
    save_png(make_normal_from_height(grain, 5.0, 5.0), 'T_Char_LeatherGrain_n.png')
    patch = fbm(size, 12, 3, 9301)
    weave_hi = np.clip(0.5 + 0.5 * np.sin(2 * np.pi * 20 * (xx + 0.18 * fbm(size, 24, 2, 9302))), 0, 1)
    rough = np.clip(0.5 + 0.22 * (patch - 0.5) + 0.16 * (weave_hi - 0.5), 0.18, 0.82)
    save_png(rough, 'T_Char_ClothRough_r.png', gamma_encode=True)
    return {'weave_std': round(float(weave.std()), 4), 'grain_std': round(float(grain.std()), 4), 'rough_mean': round(float(rough.mean()), 4)}


def main():
    os.makedirs(OUT, exist_ok=True)
    summary = {'shared': shared_outfit(), 'girls': {}}
    for g in GIRLS:
        info = {}
        info.update(face_detail(g))
        info.update(oil_masks(g))
        info.update(fine_normals(g))
        info.update(hair_fine(g))
        summary['girls'][g] = info
        print(g, 'ok')
    with open(os.path.join(OUT, '_life_derive.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=1)
    print('files:', len([x for x in os.listdir(OUT) if x.endswith('.png')]))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
