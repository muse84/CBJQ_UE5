# -*- coding: utf-8 -*-
"""R1-B2 PBR derivation fallback (self-made approximation, numpy/Sobel):
Materialize: GitHub repo only Unity source, no release exe; official Windows build gated behind key form -> not used.
CHORD: research-only heavy; not downloaded (per brief).
Derives skin-limited micro-normal, roughness, AO from the original body skin albedo + skin mask.
Outputs: Evidence/m6/realism_pilot/body_v2/pbr_src/T_Char_girl007a_04_BodySkinDetail_{n,r,ao}.png
Run: python Pipeline/body_v2_pbr_derive.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
B2 = os.path.join(EV, 'body_v2')
TEX = os.path.join(B2, 'tex_src')
OUT = os.path.join(B2, 'pbr_src')


def blur(arr, r):
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32) / 255.0


def main():
    os.makedirs(OUT, exist_ok=True)
    alb = np.asarray(Image.open(os.path.join(TEX, 'girl007a_04_body00_d.png')).convert('RGB')).astype(np.float32) / 255.0
    mask = np.asarray(Image.open(os.path.join(TEX, 'body00_skinmask.png')).convert('L')).astype(np.float32) / 255.0
    H, W = mask.shape
    lum = 0.2126 * alb[..., 0] + 0.7152 * alb[..., 1] + 0.0722 * alb[..., 2]
    # height proxy = high-pass + mid-pass luminance (skin pores / micro wrinkles); mask blur to avoid seams
    hp = lum - blur(lum, 4.0)
    mp = blur(lum, 4.0) - blur(lum, 16.0)
    height = (0.75 * hp + 0.45 * mp) * mask
    height = blur(height, 0.8)
    # Sobel gradient -> tangent-space normal (OpenGL/UE green convention: -dY as V up)
    gx = np.zeros_like(height); gy = np.zeros_like(height)
    gx[:, 1:-1] = (height[:, 2:] - height[:, :-2]) * 0.5
    gy[1:-1, :] = (height[2:, :] - height[:-2, :]) * 0.5
    strength = 5.0
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln; ny /= ln; nz /= ln
    m3 = mask[..., None]
    # outside skin: flat normal (0.5,0.5,1)
    nrm = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    flat = np.array([0.5, 0.5, 1.0], dtype=np.float32)
    nrm = nrm * m3 + flat * (1 - m3)
    Image.fromarray(np.clip(nrm * 255 + 0.5, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'T_Char_girl007a_04_BodySkinDetail_n.png'))

    # roughness: micro-contrast => rougher; smoother areas glossier. Neutral 0.55 outside mask.
    abs_hp = np.abs(hp)
    hf = np.clip(abs_hp / max(float(np.percentile(abs_hp[mask > 0.5], 90)), 1e-4), 0, 1) if (mask > 0.5).any() else abs_hp
    rough = np.clip(0.54 + 0.26 * blur(hf, 1.2) - 0.10 * mp / max(float(np.percentile(np.abs(mp), 90)), 1e-4), 0.25, 0.85)
    rough = rough * mask + 0.55 * (1 - mask)
    Image.fromarray(np.clip(rough * 255 + 0.5, 0, 255).astype(np.uint8), 'L').save(os.path.join(OUT, 'T_Char_girl007a_04_BodySkinDetail_r.png'))

    # AO: cavity proxy from mid-pass luminance darkening + local variation, neutral 1.0 outside mask
    mp_n = blur(mp, 3.0) / max(float(np.percentile(np.abs(mp[mask > 0.5]), 95)), 1e-4) if (mask > 0.5).any() else mp
    ao = np.clip(0.86 + 0.14 * (mp_n * 2.0) - 0.10 * np.clip(-mp_n, 0, 1), 0.55, 1.0)
    ao = ao * mask + 1.0 * (1 - mask)
    Image.fromarray(np.clip(ao * 255 + 0.5, 0, 255).astype(np.uint8), 'L').save(os.path.join(OUT, 'T_Char_girl007a_04_BodySkinDetail_ao.png'))

    info = {'method': 'self-made numpy/Sobel approximation (Materialize official build gated behind key form / GitHub repo only Unity source; CHORD not downloaded)',
            'inputs': ['girl007a_04_body00_d.png', 'body00_skinmask.png'],
            'normal': {'method': 'Sobel of high-pass+mixed luminance height', 'strength': strength},
            'roughness': {'method': 'micro-contrast (|high-pass|) + mid-pass modulation', 'min': 0.25, 'max': 0.85, 'mean_in_mask': round(float(rough[mask > 0.5].mean()), 4)},
            'ao': {'method': 'mid-pass cavity darkening proxy', 'min': 0.55, 'max': 1.0, 'mean_in_mask': round(float(ao[mask > 0.5].mean()), 4)},
            'skin_mask_mean': round(float(mask.mean()), 4)}
    with io.open(os.path.join(OUT, 'pbr_derive.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == '__main__':
    main()
