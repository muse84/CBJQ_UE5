# -*- coding: utf-8 -*-
"""Derive character skin/hair/eye helper textures from exported source PNGs.

Local (non-UE) script: reads Evidence/m6/character_materials/src_tex/*.png and writes
per-girl PNGs to Evidence/m6/character_materials/derived_src/. Original textures are
never modified; every map is derived/overlay data to be imported into
/Game/CBJQ/Characters/<girl>/Derived/ by Pipeline/ue/character_materials.py.

Naming follows the stock PNG import suffix convention: *_r = linear mask, *_n = normal,
*_d = sRGB colour.
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'src_tex')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'derived_src')
GIRLS = ('girl001', 'girl002', 'girl007')
FACE_D = {'girl001': 'T_girl001_face01_d.png', 'girl002': 'girl002_face01_d.png', 'girl007': 'girl007_face01_d.png'}
BODY_D = {'girl001': 'T_girl001_body00_d.png', 'girl002': 'girl002_body00_d.png', 'girl007': 'girl007_body00_d.png'}
HAIR_D = {'girl001': 'T_girl001_hair01_d.png', 'girl002': 'girl002_hair01_d.png', 'girl007': 'girl007_hair01_d.png'}
EYE_D = {'girl001': 'T_girl001_eye01_d.png', 'girl002': 'girl002_eye01_d.png', 'girl007': 'girl007_eye01_d.png'}
RM001 = 'T_girl001_face01_skin_rm.png'
SEEDS = {'girl001': 101, 'girl002': 202, 'girl007': 707}


def rng(girl, salt=0):
    return np.random.default_rng(SEEDS[girl] + salt)


def value_noise(size, cells, seed):
    """Periodic (tileable) bilinear value noise in [0,1], shape (h,w)."""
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
    """Gaussian blur of a float 2-D array in [0,1] via PIL."""
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), 'L').filter(
        ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def save_gray(arr, name):
    os.makedirs(OUT, exist_ok=True)
    # *_r PNGs import through the stock PNG path as sRGB colour (TC_DEFAULT, srgb=True).
    # Pre-encode with gamma 1/2.2 so the sampler's sRGB->linear decode returns the intended
    # linear mask value, without mutating texture properties after import.
    if name.endswith('_r.png'):
        arr = np.power(np.clip(arr, 0.0, 1.0), 1.0 / 2.2)
    Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8), 'L').save(os.path.join(OUT, name))


def save_rgb(arr, name):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, name))


def load_rgb(fname, size=None):
    im = Image.open(os.path.join(SRC, fname)).convert('RGB')
    if size and im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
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


def skin_barrier(final, r):
    """Map float roughness to uint8-mask range without hard clipping noise."""
    return np.clip(final, 0.18, 0.62)


def face_maps(girl):
    d = load_rgb(FACE_D[girl], 1024)
    R, G, B = d[..., 0], d[..., 1], d[..., 2]
    lum = 0.2126 * R + 0.7152 * G + 0.0722 * B
    redness = np.clip(R - 0.5 * (G + B), 0, 1)
    red_n = np.clip(blur(redness, 6) / max(float(np.percentile(redness, 99)), 1e-3), 0, 1)
    # region masks in face01_d portrait layout (forehead top, eyes ~0.31, nose ~0.47, lips ~0.63)
    cheeks = 0.5 * (ellipse(1024, 1024, 0.26, 0.47, 0.11, 0.12) + ellipse(1024, 1024, 0.74, 0.47, 0.11, 0.12))
    tzone = np.clip(0.75 * ellipse(1024, 1024, 0.50, 0.27, 0.075, 0.20) +
                    0.65 * ellipse(1024, 1024, 0.50, 0.10, 0.24, 0.07), 0, 1)
    nose = ellipse(1024, 1024, 0.50, 0.47, 0.045, 0.055)
    lids = 0.5 * (ellipse(1024, 1024, 0.355, 0.315, 0.075, 0.055) + ellipse(1024, 1024, 0.645, 0.315, 0.075, 0.055))
    lips_region = ellipse(1024, 1024, 0.50, 0.625, 0.115, 0.07)
    lip_red = np.clip((red_n - 0.28) / 0.35, 0, 1)
    lips = np.clip(blur(lip_red * lips_region, 5) * 1.5, 0, 1)
    # roughness: start around 0.46; oily T-zone/nose/lids/lips lower, cheeks slightly higher
    n = fbm(1024, 6, 4, SEEDS[girl] + 1)
    rough = 0.475 + (n - 0.5) * 0.08
    rough = rough - 0.105 * tzone - 0.085 * nose - 0.07 * lids - 0.165 * lips + 0.035 * cheeks
    if girl == 'girl001':
        rm = np.asarray(Image.open(os.path.join(SRC, RM001)).convert('L')).astype(np.float32) / 255.0
        rm = (rm - 0.59) / 0.12
        rough = rough + np.clip(rm, -1, 1) * 0.03
    rough = skin_barrier(rough, None)
    save_gray(rough, 'T_Char_%s_FaceRough_r.png' % girl)
    # blood / colour variation mask (0..1): cheeks and lips warm blotches + low-freq mottling
    low = fbm(1024, 4, 3, SEEDS[girl] + 2)
    blood = 0.55 * cheeks * (0.55 + 0.45 * red_n) + 0.35 * lips + 0.25 * np.clip((low - 0.45) * 2.2, 0, 1)
    blood = np.clip(blood, 0, 1)
    save_gray(blood, 'T_Char_%s_FaceBlood_r.png' % girl)
    return {'rough_min': float(rough.min()), 'rough_max': float(rough.max()), 'rough_mean': float(rough.mean()),
            'blood_mean': float(blood.mean()), 'lips_frac': float((lips > 0.3).mean())}


def body_maps(girl):
    size = 512
    d = load_rgb(BODY_D[girl], size)
    R, G, B = d[..., 0], d[..., 1], d[..., 2]
    redness = np.clip(R - 0.5 * (G + B), 0, 1)
    red_n = np.clip(blur(redness, 4) / max(float(np.percentile(redness, 99)), 1e-3), 0, 1)
    n = fbm(size, 5, 4, SEEDS[girl] + 3)
    # limbs: slightly drier around 0.45, more supple where redder/warmer
    rough = 0.45 + (n - 0.5) * 0.09 - 0.05 * red_n
    rough = np.clip(rough, 0.30, 0.58)
    save_gray(rough, 'T_Char_%s_BodyRough_r.png' % girl)
    low = fbm(size, 3, 3, SEEDS[girl] + 4)
    blood = np.clip(0.65 * np.clip((low - 0.42) * 2.0, 0, 1) + 0.35 * red_n, 0, 1)
    save_gray(blood, 'T_Char_%s_BodyBlood_r.png' % girl)
    return {'body_rough_mean': float(rough.mean()), 'body_blood_mean': float(blood.mean())}


def pore_maps(girl):
    out = {}
    for tag, size, base, seed_salt, sx, sy in (('Pore', 512, 24, 10, 9.0, 9.0), ('BodyPore', 512, 20, 11, 7.5, 7.5)):
        h = 0.55 * value_noise(size, base, SEEDS[girl] + seed_salt) + \
            0.30 * value_noise(size, base * 2, SEEDS[girl] + seed_salt + 1) + \
            0.15 * value_noise(size, base * 4, SEEDS[girl] + seed_salt + 2)
        nrm = make_normal_from_height(h, sx, sy)
        save_rgb(nrm, 'T_Char_%s_%s_n.png' % (girl, tag))
        out[tag] = {'height_std': float(h.std())}
    return out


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


def hair_normal(girl):
    size = 1024
    # procedural vertical strand normal (clean, tileable, independent of painted albedo shading);
    # albedo is still used only for the material BaseColor.
    h = 0.60 * aniso_noise(size, 110, 4, SEEDS[girl] + 20) + \
        0.40 * aniso_noise(size, 240, 9, SEEDS[girl] + 21)
    nrm = make_normal_from_height(h, 8.5, 2.5)
    save_rgb(nrm, 'T_Char_%s_HairNormal_n.png' % girl)
    d = load_rgb(HAIR_D[girl], size)
    lum = 0.2126 * d[..., 0] + 0.7152 * d[..., 1] + 0.0722 * d[..., 2]
    return {'hair_lum_std': float(lum.std())}


def eye_rough(girl):
    size = 512
    d = load_rgb(EYE_D[girl], size)
    mx = d.max(axis=2); mn = d.min(axis=2)
    sat = np.clip((mx - mn) / np.maximum(mx, 1e-4), 0, 1)
    lum = 0.2126 * d[..., 0] + 0.7152 * d[..., 1] + 0.0722 * d[..., 2]
    rough = np.full((size, size), 0.30, np.float32)         # unused black bg / lid rim
    detail = np.abs(lum - blur(lum, 3.0))
    detail_n = np.clip(detail / max(float(np.percentile(detail, 95)), 1e-4), 0, 1)
    iris = blur(((detail_n > 0.36) & (lum > 0.08)).astype(np.float32), 4.0)
    iris = np.clip(iris * 1.8, 0, 1)
    sclera = (~(iris > 0.5)) & (sat < 0.15) & (lum > 0.55)
    dark = (lum < 0.10) & (sat < 0.25)
    rough = rough - 0.215 * iris                                 # wet iris / cornea
    rough[dark] = 0.06                                           # pupil
    rough = np.where(sclera, 0.20, rough)                        # sclera wet-ish
    rough = blur(rough, 1.0)
    rough = np.clip(rough, 0.05, 0.35)
    save_gray(rough, 'T_Char_%s_EyeRough_r.png' % girl)
    return {'eye_rough_mean': float(rough.mean()), 'iris_frac': float((iris > 0.5).mean()), 'sclera_frac': float(sclera.mean())}


def main():
    os.makedirs(OUT, exist_ok=True)
    summary = {}
    for girl in GIRLS:
        info = {}
        info.update(face_maps(girl))
        info.update(body_maps(girl))
        info.update(pore_maps(girl))
        info.update(hair_normal(girl))
        info.update(eye_rough(girl))
        summary[girl] = info
        print(girl, 'ok', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in info.items()})
    import json
    with open(os.path.join(OUT, '_derive.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=1)
    print('derived files:', len([x for x in os.listdir(OUT) if x.endswith('.png')]))


if __name__ == '__main__':
    main()
