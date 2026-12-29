# -*- coding: utf-8 -*-
"""R1-C roughness breakup textures (FaceRoughC / BodyRoughC, weak/strong) for girl001/002/007.
Base: Evidence/m6/character_materials/derived_src/T_Char_<g>_{Face,Body}Rough_r.png (gamma-preencoded)
Oil mask: Evidence/m6/character_life/derived_src/T_Char_<g>_OilMask_r.png
Layers: low-frequency blotch breakup + oil zone lowering + dry zone raising + high-frequency grain;
ranges widened: Face 0.28-0.54 -> weak 0.24-0.58 / strong 0.22-0.62; Body 0.41-0.43 -> weak 0.34-0.54 / strong 0.30-0.58.
Outputs: Evidence/m6/realism_pilot/skin_c/rough_src/T_Char_<g>_{Face,Body}RoughC_{weak,strong}_r.png
Run: python Pipeline/make_skin_c_roughness.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6')
BASE = os.path.join(EV, 'character_materials', 'derived_src')
OIL = os.path.join(EV, 'character_life', 'derived_src')
OUT = os.path.join(EV, 'realism_pilot', 'skin_c', 'rough_src')
GIRLS = ('girl001', 'girl002', 'girl007')
TIERS = {
    'weak': {'low_amp': 0.12, 'high_amp': 0.04, 'oil_boost': 0.10, 'dry_boost': 0.03},
    'strong': {'low_amp': 0.18, 'high_amp': 0.06, 'oil_boost': 0.14, 'dry_boost': 0.05},
}
RANGES = {
    'Face': {'weak': (0.24, 0.58), 'strong': (0.22, 0.62)},
    'Body': {'weak': (0.34, 0.54), 'strong': (0.30, 0.58)},
}


def blur(arr, r):
    return np.asarray(Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0


def fbm(size, base_cells, octaves, seed, persistence=0.55):
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size), np.float32); amp = 1.0; norm = 0.0; cells = base_cells
    for o in range(octaves):
        g = rng.random((cells, cells)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8), 'L').resize((size, size), Image.BICUBIC)
        out += amp * (np.asarray(im).astype(np.float32) / 255.0)
        norm += amp; amp *= persistence; cells = min(cells * 2, size)
    return out / norm


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {'tiers': TIERS, 'ranges': RANGES, 'files': {}}
    for gi, g in enumerate(GIRLS):
        for part in ('Face', 'Body'):
            src = os.path.join(BASE, 'T_Char_%s_%sRough_r.png' % (g, part))
            if not os.path.isfile(src):
                # skins derived dir fallback
                src = os.path.join(EV, 'character_life', 'derived_src', 'T_Char_%s_%sRough_r.png' % (g, part))
            im = Image.open(src).convert('L')
            base_enc = np.asarray(im).astype(np.float32) / 255.0
            base_lin = np.power(np.clip(base_enc, 1e-4, 1.0), 2.2)
            lo, hi = float(np.percentile(base_lin, 2)), float(np.percentile(base_lin, 98))
            norm = np.clip((base_lin - lo) / max(hi - lo, 1e-4), 0, 1)
            size = base_lin.shape[0]
            oil_path = os.path.join(OIL, 'T_Char_%s_OilMask_r.png' % g)
            if os.path.isfile(oil_path):
                oil_im = Image.open(oil_path).convert('L')
                if oil_im.size != (size, size):
                    oil_im = oil_im.resize((size, size), Image.LANCZOS)
                oil = np.power(np.asarray(oil_im).astype(np.float32) / 255.0, 2.2)
                oil = blur(oil, 2.0)
            else:
                oil = np.zeros((size, size), np.float32)
            low = (fbm(size, 5, 2, 9100 + gi * 31 + (0 if part == 'Face' else 7)) - 0.5) * 2.0
            low = blur(low * 0.5 + 0.5, 6.0) * 2.0 - 1.0
            high = (fbm(size, 96, 2, 9500 + gi * 17 + (0 if part == 'Face' else 5)) - 0.5) * 2.0
            dry = np.clip(-low, 0, 1) * (1.0 - np.clip(oil * 2.0, 0, 1))
            for tier, cfg in TIERS.items():
                tlo, thi = RANGES[part][tier]
                v = tlo + (thi - tlo) * norm
                v = v + cfg['low_amp'] * 0.5 * low + cfg['high_amp'] * high
                v = v - cfg['oil_boost'] * np.clip(oil, 0, 1) + cfg['dry_boost'] * dry
                v = np.clip(v, tlo, thi)
                enc = np.power(v, 1.0 / 2.2)
                name = 'T_Char_%s_%sRoughC_%s_r.png' % (g, part, tier)
                Image.fromarray(np.clip(enc * 255 + 0.5, 0, 255).astype(np.uint8), 'L').save(os.path.join(OUT, name))
                meta['files']['%s_%s_%s' % (g, part, tier)] = {
                    'file': name, 'src': src, 'range': [tlo, thi],
                    'linear_mean': round(float(v.mean()), 4), 'linear_min': round(float(v.min()), 4), 'linear_max': round(float(v.max()), 4),
                    'orig_linear_mean': round(float(base_lin.mean()), 4), 'oil_mean': round(float(oil.mean()), 4)}
            print(g, part, 'base', round(float(base_lin.min()), 3), round(float(base_lin.max()), 3))
    with io.open(os.path.join(EV, 'realism_pilot', 'skin_c', 'rough_meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('files', len(meta['files']))


if __name__ == '__main__':
    main()
