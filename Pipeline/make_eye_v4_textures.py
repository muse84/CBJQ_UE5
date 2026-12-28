# -*- coding: utf-8 -*-
"""Eye V4 pilot textures (reuses Eye V3 segmentation of the character eye albedo):
stronger limbus ring, iris crypts/radial texture, darker pupil, restrained sclera rim/veins, lower tear wet mask.
Outputs (gitignored Evidence): Evidence/m6/realism_pilot/eye_v4_src/T_Char_<girl>_EyeDetailV4_d.png / EyeWetMaskV4_r.png
Run: python Pipeline/make_eye_v4_textures.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'src_tex')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot', 'eye_v4_src')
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
    core = np.clip(blur(iris_bin, 9.0), 0, 1)
    sclera = ((~(iris > 0.5)) & (sat < 0.15) & (lum > 0.55)).astype(np.float32)

    # Limbus V4: darker, slightly wider outer ring.
    limbus = np.clip((blur(iris_bin, 3.5) - blur(iris_bin, 13.0)) * 2.6, 0, 1) * np.clip(blur(iris_bin, 17.0) * 2.0, 0, 1)
    # Pupil: darkest core inside iris (never touch sclera).
    iris_lum = lum[iris_bin > 0.5]
    p_thr = float(np.percentile(iris_lum, 16)) if iris_lum.size else 0.1
    pupil = np.clip(blur(((lum <= p_thr) & (iris_bin > 0.5)).astype(np.float32), 2.0), 0, 1) * iris_bin
    # Iris crypts + radial fiber texture inside the iris (weaker near limbus/pupil).
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32) / size
    wgt = iris_bin
    cy = float((ys * wgt).sum() / max(wgt.sum(), 1e-4)); cx = float((xs * wgt).sum() / max(wgt.sum(), 1e-4))
    dx = xs - cx; dy = ys - cy
    rad = np.sqrt(dx * dx + dy * dy) / 0.5
    ang = np.arctan2(dy, dx)
    fiber = np.clip(0.5 + 0.5 * np.sin(ang * 28.0 + 5.0 * rad + (fbm(size, 8, 2, seed + 41) - 0.5) * 2.2), 0, 1)
    crypt_n = fbm(size, 22, 2, seed + 31)
    crypt = np.clip((crypt_n - 0.46) * 2.2, 0, 1) * iris_bin * np.clip(iris - limbus * 0.8, 0, 1) * np.clip(1.0 - pupil * 1.2, 0, 1)
    crypt_mix = (0.55 + 0.45 * fiber) * crypt
    # Sclera rim redness + faint veins (restrained, same/lower than V3).
    sedge = np.clip((blur(sclera, 2.0) - blur(sclera, 10.0)) * 2.0, 0, 1) * sclera
    veins = np.clip((fbm(size, 40, 2, seed + 11) - 0.55) / 0.12, 0, 1) * sclera * 0.45

    # Neutral density darkening for limbus/pupil/crypts (keeps iris hue; V3-style chroma tint desaturated yellow iris in pilot).
    dark = -0.230 * limbus - 0.170 * pupil - 0.085 * crypt_mix
    dr = dark + 0.070 * sedge + 0.045 * veins
    dg = dark - 0.020 * sedge - 0.010 * veins
    db = dark - 0.020 * sedge - 0.010 * veins
    diff = np.stack([dr, dg, db], axis=-1)
    diff -= diff.reshape(-1, 3).mean(axis=0, keepdims=True)
    diff = np.clip(diff, -0.30, 0.20)
    detail_map = 0.5 + diff
    save_png(detail_map, 'T_Char_%s_EyeDetailV4_d.png' % girl, gamma_encode=True)

    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    lower_ring = limbus * np.clip((yy - 0.48) / 0.10, 0, 1)
    lower_sclera = sclera * np.clip((yy - 0.60) / 0.16, 0, 1)
    wet = np.clip(blur(lower_ring * 1.0 + lower_sclera * 0.55, 1.3), 0, 1)
    save_png(wet, 'T_Char_%s_EyeWetMaskV4_r.png' % girl, gamma_encode=True)
    rec = {'limbus_mean': round(float(limbus.mean()), 5), 'limbus_max': round(float(limbus.max()), 4),
           'pupil_mean': round(float(pupil.mean()), 5), 'crypt_mean': round(float(crypt.mean()), 5),
           'sclera_edge_mean': round(float(sedge.mean()), 5), 'veins_mean': round(float(veins.mean()), 5),
           'wet_mean': round(float(wet.mean()), 5), 'wet_max': round(float(wet.max()), 4),
           'detail_linear_min': [round(float(x), 4) for x in detail_map.min(axis=(0, 1))],
           'detail_linear_max': [round(float(x), 4) for x in detail_map.max(axis=(0, 1))]}
    print(girl, rec)
    return rec


def main():
    os.makedirs(OUT, exist_ok=True)
    summary = {}
    for g in GIRLS:
        summary[g] = process(g)
    with io.open(os.path.join(OUT, '_eye_v4_derive.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=1)
    print('files', len([x for x in os.listdir(OUT) if x.endswith('.png')]))


if __name__ == '__main__':
    main()
