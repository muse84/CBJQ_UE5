# -*- coding: utf-8 -*-
"""Generate Eye V3 derived textures (limbus ring / sclera rim redness / lower tear wet mask).

Local Python; reads Evidence/m6/character_materials/src_tex eye diffuse, writes
Evidence/m6/character_eye_v3/derived_src/T_Char_<girl>_EyeDetail_d.png and EyeWetMask_r.png.
Original textures untouched; details are linear-centered around 0.5 (gamma-preencoded like other _d/_r maps).
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'src_tex')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_eye_v3', 'derived_src')
GIRLS = ('girl001', 'girl002', 'girl007')
EYE_D = {'girl001': 'T_girl001_eye01_d.png', 'girl002': 'girl002_eye01_d.png', 'girl007': 'girl007_eye01_d.png'}
SEEDS = {'girl001': 2101, 'girl002': 2202, 'girl007': 2707}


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


def blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def save_png(arr, name, gamma_encode=False):
    os.makedirs(OUT, exist_ok=True)
    a = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if gamma_encode:
        a = np.power(a, 1.0 / 2.2)
    mode = 'RGB' if a.ndim == 3 else 'L'
    Image.fromarray(np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8), mode).save(os.path.join(OUT, name))


def load_rgb(name, size=512):
    im = Image.open(os.path.join(SRC, name)).convert('RGB')
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


def process(girl):
    size = 512
    seed = SEEDS[girl]
    d = load_rgb(EYE_D[girl], size)
    mx = d.max(axis=2); mn = d.min(axis=2)
    sat = np.clip((mx - mn) / np.maximum(mx, 1e-4), 0, 1)
    lum = 0.2126 * d[..., 0] + 0.7152 * d[..., 1] + 0.0722 * d[..., 2]
    detail = np.abs(lum - blur(lum, 3.0))
    detail_n = np.clip(detail / max(float(np.percentile(detail, 95)), 1e-4), 0, 1)
    iris = np.clip(blur(((detail_n > 0.36) & (lum > 0.08)).astype(np.float32), 4.0) * 1.8, 0, 1)
    iris_bin = (iris > 0.5).astype(np.float32)
    sclera = ((~(iris > 0.5)) & (sat < 0.15) & (lum > 0.55)).astype(np.float32)

    # Limbus: dark band straddling the iris outer boundary.
    limbus = np.clip((blur(iris_bin, 3.0) - blur(iris_bin, 12.0)) * 2.2, 0, 1) * np.clip(blur(iris_bin, 15.0) * 2.0, 0, 1)
    # Sclera rim redness + faint veins; never tint iris disc.
    sedge = np.clip((blur(sclera, 2.0) - blur(sclera, 9.0)) * 2.2, 0, 1) * sclera
    veins = np.clip((fbm(size, 36, 2, seed + 11) - 0.54) / 0.12, 0, 1) * sclera * 0.55
    # Detail RGB deltas around 0.5.
    dr = -0.16 * limbus + 0.09 * sedge + 0.06 * veins
    dg = -0.12 * limbus - 0.03 * sedge - 0.015 * veins
    db = -0.10 * limbus - 0.03 * sedge - 0.015 * veins
    diff = np.stack([dr, dg, db], axis=-1)
    # Subtle warm-brown iris rim inside limbus edge (keep hue, no global color shift); recenter all channels.
    diff -= diff.reshape(-1, 3).mean(axis=0, keepdims=True)
    diff = np.clip(diff, -0.24, 0.22)
    detail_map = 0.5 + diff
    save_png(detail_map, 'T_Char_%s_EyeDetail_d.png' % girl, gamma_encode=True)

    # Tear line / lower wet margin mask (0..1): lower half of limbus ring + lower sclera rim.
    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    lower_ring = limbus * np.clip((yy - 0.50) / 0.10, 0, 1)
    lower_sclera = sclera * np.clip((yy - 0.62) / 0.16, 0, 1)
    wet = np.clip(blur(lower_ring * 0.95 + lower_sclera * 0.5, 1.2), 0, 1)
    save_png(wet, 'T_Char_%s_EyeWetMask_r.png' % girl, gamma_encode=True)
    print(girl, 'limbus mean/max', round(float(limbus.mean()), 4), round(float(limbus.max()), 3),
          'sedge mean', round(float(sedge.mean()), 4), 'wet mean/max', round(float(wet.mean()), 4), round(float(wet.max()), 3))
    return {'limbus_mean': round(float(limbus.mean()), 5), 'limbus_max': round(float(limbus.max()), 4),
            'sclera_edge_mean': round(float(sedge.mean()), 5), 'veins_mean': round(float(veins.mean()), 5),
            'detail_linear_mean': [round(float(x), 6) for x in detail_map.reshape(-1, 3).mean(axis=0)],
            'detail_linear_min': [round(float(x), 4) for x in detail_map.min(axis=(0, 1))],
            'detail_linear_max': [round(float(x), 4) for x in detail_map.max(axis=(0, 1))],
            'wet_mean': round(float(wet.mean()), 5), 'wet_max': round(float(wet.max()), 4)}


def main():
    os.makedirs(OUT, exist_ok=True)
    summary = {}
    for g in GIRLS:
        summary[g] = process(g)
    with open(os.path.join(OUT, '_eye_v3_derive.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=1)
    print('files', len([x for x in os.listdir(OUT) if x.endswith('.png')]))


if __name__ == '__main__':
    main()
