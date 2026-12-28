# -*- coding: utf-8 -*-
"""Before/after analysis for per-variant derived textures.

before images (shared base Derived) come from the earlier raw shots:
  21 variants + girl001/2/7 bases : Evidence/m6/character_skins/raw/<variant>s0_cu.png
  girl020 base                    : Evidence/m6/character_girl020/raw/girl020_s0_cu.png
  girl020 family new variants     : Evidence/m6/character_units/outfit_shots/<variant>s0_cu.png
after images (variant's own Derived) are expected at
  Evidence/m6/character_skins/derived_before_after/after/<variant>s0_cu.png (+ extra s1_cu pairs)
Writes before/ copies, metrics.json and compare boards in derived_before_after/.
Run: python Pipeline/analyze_skin_derived.py
"""
import io
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6')
SK = os.path.join(EV, 'character_skins')
RAW = os.path.join(SK, 'raw')
G20 = os.path.join(EV, 'character_girl020', 'raw')
G20OUT = os.path.join(EV, 'character_units', 'outfit_shots')
DBA = os.path.join(SK, 'derived_before_after')
AFTER = os.path.join(DBA, 'after')
BEFORE = os.path.join(DBA, 'before')
MANIFEST = os.path.join(SK, 'derived_work_manifest.json')


def font(size):
    for p in (r'C:\Windows\Fonts\segoeui.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def find_before(variant, tag):
    cands = []
    if variant == 'girl020':
        cands.append(os.path.join(G20, 'girl020_%s.png' % tag))
    if variant.startswith('girl020'):
        cands += [os.path.join(G20OUT, variant + tag + '.png'), os.path.join(G20OUT, variant + '_' + tag + '.png')]
    cands += [os.path.join(RAW, variant + tag + '.png'), os.path.join(RAW, variant + '_' + tag + '.png')]
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def region_stats(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255.0
    h, w, _ = a.shape
    roi = a[int(h * 0.20):int(h * 0.82), int(w * 0.28):int(w * 0.72)]
    lum = 0.2126 * roi[..., 0] + 0.7152 * roi[..., 1] + 0.0722 * roi[..., 2]
    mx = roi.max(axis=2); mn = roi.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    gx = np.abs(np.diff(lum, axis=1)).mean()
    gy = np.abs(np.diff(lum, axis=0)).mean()
    lap = np.abs(lum[1:-1, 1:-1] * 4 - lum[:-2, 1:-1] - lum[2:, 1:-1] - lum[1:-1, :-2] - lum[1:-1, 2:]).mean()
    return {
        'mean_r': round(float(roi[..., 0].mean()), 4), 'mean_g': round(float(roi[..., 1].mean()), 4), 'mean_b': round(float(roi[..., 2].mean()), 4),
        'mean_lum': round(float(lum.mean()), 4), 'lum_std': round(float(lum.std()), 4),
        'sat_mean': round(float(sat.mean()), 4), 'hf_grad': round(float((gx + gy) * 0.5), 5), 'hf_lap': round(float(lap), 5),
        'warmth_r_over_b': round(float(roi[..., 0].mean() / max(roi[..., 2].mean(), 1e-4)), 4),
        'clipped_hi_frac': round(float((lum > 0.92).mean()), 4), 'clipped_lo_frac': round(float((lum < 0.08).mean()), 4),
    }


def main():
    os.makedirs(AFTER, exist_ok=True)
    os.makedirs(BEFORE, exist_ok=True)
    manifest = json.load(io.open(MANIFEST, encoding='utf-8'))
    metrics = {'pairs': {}, 'roi': 'central face region (x 28%-72%, y 20%-82%)', 'variants': {}}
    rows = []
    for variant, info in manifest['variants'].items():
        vrec = {'girl': info['girl'], 'skin_id': info['skin_id'], 'fallback_base': info.get('fallback_base', []),
                'face_uv_isomorphic': info['uv']['face01']['isomorphic'], 'body_uv_isomorphic': info['uv']['body01']['isomorphic'], 'pairs': {}}
        for tag in ('s0_cu', 's1_cu'):
            b = find_before(variant, tag)
            a = os.path.join(AFTER, '%s%s.png' % (variant, tag))
            if not (b and os.path.exists(a)):
                if tag == 's0_cu' and (not b or not os.path.exists(a)):
                    vrec['pairs'][tag] = {'ok': False, 'before': b, 'after': os.path.exists(a)}
                continue
            bp = os.path.join(BEFORE, '%s%s.png' % (variant, tag))
            ap = os.path.join(AFTER, '%s%s.png' % (variant, tag))
            if os.path.abspath(b) != os.path.abspath(bp):
                shutil.copyfile(b, bp)
            bi = Image.open(bp).convert('RGB'); ai = Image.open(ap).convert('RGB')
            bm = region_stats(bi); am = region_stats(ai)
            ba = np.asarray(bi).astype(np.float32); aa = np.asarray(ai).astype(np.float32)
            h, w = ba.shape[:2]
            roi = (slice(int(h * 0.20), int(h * 0.82)), slice(int(w * 0.28), int(w * 0.72)))
            mad = float(np.abs(aa[roi] - ba[roi]).mean())
            vrec['pairs'][tag] = {'ok': True, 'before_img': bp, 'after_img': ap, 'before': bm, 'after': am,
                                  'delta': {k: round(am[k] - bm[k], 4) for k in bm},
                                  'roi_mean_abs_pixel_diff_0_255': round(mad, 3)}
            if tag == 's0_cu':
                rows.append((variant, bp, ap))
        metrics['variants'][variant] = vrec
    with io.open(os.path.join(DBA, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=1)
    # comparison board
    cw, ch = 560, 315
    lw = 240
    board = Image.new('RGB', (lw + 2 * cw, 34 + len(rows) * (ch + 4)), (22, 22, 26))
    dr = ImageDraw.Draw(board)
    fh, fl, fs = font(18), font(20), font(13)
    dr.text((lw + 10, 7), 'BEFORE (shared base Derived)', fill=(240, 220, 180), font=fh)
    dr.text((lw + cw + 10, 7), 'AFTER (variant own Derived)', fill=(180, 235, 210), font=fh)
    for i, (v, bp, ap) in enumerate(rows):
        y = 34 + i * (ch + 4)
        dr.text((10, y + 110), v, fill=(255, 255, 255), font=fl)
        rec = metrics['variants'][v]
        dr.text((10, y + 140), 'fb: %s' % (','.join(rec['fallback_base']) or '-'), fill=(190, 190, 200), font=fs)
        d = rec['pairs']['s0_cu']['delta']
        dr.text((10, y + 160), 'dLum %+.4f dSat %+.4f' % (d['mean_lum'], d['sat_mean']), fill=(190, 190, 200), font=fs)
        dr.text((10, y + 178), 'dHF %+.5f mad %.2f' % (d['hf_lap'], rec['pairs']['s0_cu']['roi_mean_abs_pixel_diff_0_255']), fill=(190, 190, 200), font=fs)
        board.paste(Image.open(bp).resize((cw, ch), Image.LANCZOS), (lw, y))
        board.paste(Image.open(ap).resize((cw, ch), Image.LANCZOS), (lw + cw, y))
    out = os.path.join(DBA, 'compare_before_after.jpg')
    board.save(out, quality=90)
    ok = sum(1 for v in metrics['variants'].values() if v['pairs'].get('s0_cu', {}).get('ok'))
    print('pairs ok', ok, '/', len(manifest['variants']), 'board', out)
    return 0 if ok == len(manifest['variants']) else 1


if __name__ == '__main__':
    sys.exit(main())
