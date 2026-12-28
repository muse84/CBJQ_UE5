# -*- coding: utf-8 -*-
"""Before/after comparison for the 8 non-isomorphic face-UV variants.

before: Evidence/m6/skin_face_masks/before/<variant>s{0,1}_cu.png (base Derived face masks)
after : Evidence/m6/skin_face_masks/after/<variant>s{0,1}_cu.png  (variant own 3D-baked masks)
Outputs: metrics.json, face_1to1/<variant>s{0,1}_cu_face.png (1:1 crop, no scaling),
         compare_<variant>s{0,1}.png (before|after side by side, face crop 2x for review).
Run: python Pipeline/analyze_skin_face_masks.py
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'Evidence', 'm6', 'skin_face_masks')
BEFORE = os.path.join(BASE, 'before')
AFTER = os.path.join(BASE, 'after')
CROP = os.path.join(BASE, 'face_1to1')
CMP = os.path.join(BASE, 'compare')
VARIANTS = ['girl001b', 'girl001b_02', 'girl002b', 'girl002b_02',
            'girl007a', 'girl007a_02', 'girl007a_04', 'girl007a_05']
# 1:1 face crop box in the 1600x900 close-up (character faces screen-left, face ~x700-830, y500-640)
FACE_BOX = (620, 400, 960, 720)


def font(size):
    for p in (r'C:\Windows\Fonts\segoeui.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def stats(a):
    """a: float RGB 0..1 array."""
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    return {
        'mean_rgb': [round(float(a[..., i].mean()), 4) for i in range(3)],
        'mean_lum': round(float(lum.mean()), 4),
        'lum_std': round(float(lum.std()), 4),
        'sat_mean': round(float(sat.mean()), 4),
        'clipped_hi_frac': round(float((lum > 0.92).mean()), 5),
        'clipped_lo_frac': round(float((lum < 0.08).mean()), 5),
    }


def main():
    os.makedirs(CROP, exist_ok=True)
    os.makedirs(CMP, exist_ok=True)
    out = {'face_box_1to1': FACE_BOX, 'pairs': {}, 'variants': {}, 'summary': {}}
    f = font(22)
    dl, ds, dc, dcnt = [], [], [], []
    for v in VARIANTS:
        vrec = {}
        for sty in (0, 1):
            tag = 's%d_cu' % sty
            pb = os.path.join(BEFORE, '%s%s.png' % (v, tag))
            pa = os.path.join(AFTER, '%s%s.png' % (v, tag))
            if not (os.path.exists(pb) and os.path.exists(pa)):
                vrec[tag] = {'missing': [os.path.exists(pb), os.path.exists(pa)]}
                continue
            ib = Image.open(pb).convert('RGB')
            ia = Image.open(pa).convert('RGB')
            ab = np.asarray(ib).astype(np.float32) / 255.0
            aa = np.asarray(ia).astype(np.float32) / 255.0
            h, w = ab.shape[:2]
            # central closeup ROI (same as analyze_skin_derived)
            ys, ye, xs, xe = int(h * 0.20), int(h * 0.82), int(w * 0.28), int(w * 0.72)
            fb = stats(ab[ys:ye, xs:xe])
            fa = stats(aa[ys:ye, xs:xe])
            # face ROI from FACE_BOX
            x0, y0, x1, y1 = FACE_BOX
            x1 = min(x1, w); y1 = min(y1, h)
            cb = ab[y0:y1, x0:x1]
            ca = aa[y0:y1, x0:x1]
            sb = stats(cb)
            sa = stats(ca)
            # pixel diff inside face box
            dlum = np.abs((0.2126 * ca[..., 0] + 0.7152 * ca[..., 1] + 0.0722 * ca[..., 2]) -
                          (0.2126 * cb[..., 0] + 0.7152 * cb[..., 1] + 0.0722 * cb[..., 2]))
            smx = ca.max(axis=2); smn = ca.min(axis=2)
            sat_a = np.where(smx > 1e-4, (smx - smn) / np.maximum(smx, 1e-4), 0.0)
            tmx = cb.max(axis=2); tmn = cb.min(axis=2)
            sat_b = np.where(tmx > 1e-4, (tmx - tmn) / np.maximum(tmx, 1e-4), 0.0)
            dsat = np.abs(sat_a - sat_b)
            la = 0.2126 * ca[..., 0] + 0.7152 * ca[..., 1] + 0.0722 * ca[..., 2]
            rec = {
                'closeup_roi': {'before': fb, 'after': fa,
                                'd_mean_lum': round(fa['mean_lum'] - fb['mean_lum'], 4),
                                'd_mean_sat': round(fa['sat_mean'] - fb['sat_mean'], 4),
                                'd_clipped_hi': round(fa['clipped_hi_frac'] - fb['clipped_hi_frac'], 5),
                                'd_clipped_lo': round(fa['clipped_lo_frac'] - fb['clipped_lo_frac'], 5)},
                'face_roi': {'before': sb, 'after': sa,
                             'd_mean_lum': round(sa['mean_lum'] - sb['mean_lum'], 4),
                             'd_mean_sat': round(sa['sat_mean'] - sb['sat_mean'], 4),
                             'd_lum_std': round(sa['lum_std'] - sb['lum_std'], 4),
                             'd_clipped_hi': round(sa['clipped_hi_frac'] - sb['clipped_hi_frac'], 5),
                             'd_clipped_lo': round(sa['clipped_lo_frac'] - sb['clipped_lo_frac'], 5),
                             'abs_d_lum_mean': round(float(dlum.mean()), 4),
                             'abs_d_lum_p95': round(float(np.percentile(dlum, 95)), 4),
                             'abs_d_sat_mean': round(float(dsat.mean()), 4),
                             'overexposed_px_before': int((cb.max(axis=2) >= 0.98).sum()),
                             'overexposed_px_after': int((ca.max(axis=2) >= 0.98).sum())},
            }
            vrec[tag] = rec
            out['pairs'][v + tag] = rec
            # 1:1 crop
            cb_im = ib.crop(FACE_BOX)
            ca_im = ia.crop(FACE_BOX)
            cb_im.save(os.path.join(CROP, '%s%s_face.png' % (v, tag)))
            ca_im.save(os.path.join(CROP, '%s%s_face_after.png' % (v, tag)))
            x2b = cb_im.resize((cb_im.width * 2, cb_im.height * 2), Image.LANCZOS)
            x2a = ca_im.resize((ca_im.width * 2, ca_im.height * 2), Image.LANCZOS)
            board = Image.new('RGB', (x2b.width * 2 + 12, x2b.height + 44), (24, 24, 24))
            board.paste(x2b, (0, 44))
            board.paste(x2a, (x2b.width + 12, 44))
            dr = ImageDraw.Draw(board)
            dr.text((8, 8), '%s %s  BEFORE (base mask)  lum%+.3f sat%+.3f' % (
                v, tag, rec['face_roi']['d_mean_lum'], rec['face_roi']['d_mean_sat']), font=f, fill=(240, 240, 240))
            dr.text((x2b.width + 20, 8), 'AFTER (own 3D-baked mask)  |dLum| %.3f  |dSat| %.3f' % (
                rec['face_roi']['abs_d_lum_mean'], rec['face_roi']['abs_d_sat_mean']), font=f, fill=(240, 240, 240))
            board.save(os.path.join(CMP, '%s%s_compare.png' % (v, tag)))
            dl.append(abs(rec['closeup_roi']['d_mean_lum']))
            ds.append(abs(rec['closeup_roi']['d_mean_sat']))
            dc.append(rec['face_roi']['overexposed_px_after'])
            dcnt.append((rec['closeup_roi']['before']['clipped_hi_frac']))
        out['variants'][v] = vrec
    if dl:
        out['summary'] = {
            'pairs': len(dl),
            'max_abs_d_mean_lum_closeup': round(float(max(dl)), 4),
            'max_abs_d_mean_sat_closeup': round(float(max(ds)), 4),
            'max_overexposed_px_face_after': int(max(dc)),
            'max_clipped_hi_closeup_before': round(float(max(dcnt)), 5),
        }
    with open(os.path.join(BASE, 'metrics.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out['summary'], ensure_ascii=False))
    for v in VARIANTS:
        for tag in ('s0_cu', 's1_cu'):
            r = out['pairs'].get(v + tag)
            if r:
                fr = r['face_roi']
                print('%-12s %s dLum=%+.4f dSat=%+.4f |dLum|=%.4f |dSat|=%.4f over(px) %d->%d clipHi %+.5f' % (
                    v, tag, fr['d_mean_lum'], fr['d_mean_sat'], fr['abs_d_lum_mean'], fr['abs_d_sat_mean'],
                    fr['overexposed_px_before'], fr['overexposed_px_after'], fr['d_clipped_hi']))


if __name__ == '__main__':
    main()
