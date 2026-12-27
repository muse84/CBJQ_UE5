# -*- coding: utf-8 -*-
"""Generate Outfit V3 derived texture: per-girl metal roughness noise (512 gray PNG).

Output: Evidence/m6/character_outfit_v3/derived_src/T_Char_<girl>_MetalRough_r.png
Material maps Roughness = RoughMin(0.25) + texture.R * RoughSpan(0.20).
Original textures untouched.
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_outfit_v3', 'derived_src')
GIRLS = {'girl001': 3101, 'girl002': 3202, 'girl007': 3707}
SIZE = 512


def value_noise(size, cells_x, cells_y, seed):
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


def fbm(size, cx, cy, octaves, seed, persistence=0.55):
    out = np.zeros((size, size), np.float32); amp = 1.0; norm = 0.0
    for o in range(octaves):
        out += amp * value_noise(size, max(1, cx), max(1, cy), seed + o * 19)
        norm += amp; amp *= persistence; cx *= 2; cy *= 2
    return out / norm


def main():
    os.makedirs(OUT, exist_ok=True)
    summary = {}
    for girl, seed in GIRLS.items():
        # Anisotropic brushed streaks along X (long cells in X, high frequency in Y) + soft mottling.
        streak = fbm(SIZE, 14, 96, 3, seed)                 # 0..1
        mottle = fbm(SIZE, 6, 6, 3, seed + 101)             # 0..1
        fine = value_noise(SIZE, 180, 180, seed + 202)      # 0..1
        v = 0.55 * (streak - 0.5) + 0.30 * (mottle - 0.5) + 0.15 * (fine - 0.5)
        v = np.clip(0.5 + v * 1.35, 0.0, 1.0)
        img = (v * 255.0 + 0.5).astype(np.uint8)
        name = 'T_Char_%s_MetalRough_r.png' % girl
        Image.fromarray(img, 'L').save(os.path.join(OUT, name))
        summary[girl] = {'file': name, 'mean': round(float(v.mean()), 4), 'min': round(float(v.min()), 4),
                         'max': round(float(v.max()), 4), 'std': round(float(v.std()), 4),
                         'rough_mean': round(float(0.25 + 0.20 * v.mean()), 4),
                         'rough_range': [round(float(0.25 + 0.20 * v.min()), 4), round(float(0.25 + 0.20 * v.max()), 4)]}
        print(girl, summary[girl])
    with open(os.path.join(OUT, '_outfit_v3_derive.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
