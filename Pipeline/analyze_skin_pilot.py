# -*- coding: utf-8 -*-
"""Analyze R1 skin pilot shots (before vs dn030 vs dn045) + compare boards.
Expects: Evidence/m6/realism_pilot/skin_shots/{before,dn030,dn045}_{face,body}_s{0,1}.png
Run: python Pipeline/analyze_skin_pilot.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
SHOTS = os.path.join(EV, 'skin_shots')
OUT = os.path.join(EV, 'tex_compare')
ROIS = {
    'face': (0.39, 0.26, 0.60, 0.63),
    'body': (0.33, 0.12, 0.67, 0.92),
}


def crop(im, box):
    w, h = im.size
    return im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))


def stats(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx = a.max(axis=2); mn = a.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    gx = np.abs(np.diff(lum, axis=1)).mean(); gy = np.abs(np.diff(lum, axis=0)).mean()
    lap = np.abs(lum[1:-1, 1:-1] * 4 - lum[:-2, 1:-1] - lum[2:, 1:-1] - lum[1:-1, :-2] - lum[1:-1, 2:]).mean()
    return {'mean_lum': round(float(lum.mean()), 5), 'mean_sat': round(float(sat.mean()), 5),
            'lum_std': round(float(lum.std()), 5),
            'clipped_hi_frac': round(float((lum > 0.92).mean()), 6), 'clipped_lo_frac': round(float((lum < 0.08).mean()), 6),
            'sharp_grad': round(float((gx + gy) * 0.5), 5), 'sharp_lap': round(float(lap), 5)}


def main():
    os.makedirs(OUT, exist_ok=True)
    metrics = {'roi': ROIS, 'pairs': {}}
    for part in ('face', 'body'):
        for s in (0, 1):
            paths = {m: os.path.join(SHOTS, '%s_%s_s%d.png' % (m, part, s)) for m in ('before', 'dn030', 'dn045')}
            if not os.path.isfile(paths['before']):
                continue
            ims = {m: Image.open(p) for m, p in paths.items() if os.path.isfile(p)}
            if 'before' not in ims:
                continue
            base = stats(crop(ims['before'], ROIS[part]))
            a_img = np.asarray(crop(ims['before'], ROIS[part]).convert('RGB')).astype(np.float32) / 255.0
            for m in ('dn030', 'dn045'):
                if m not in ims:
                    continue
                st = stats(crop(ims[m], ROIS[part]))
                b_img = np.asarray(crop(ims[m], ROIS[part]).convert('RGB')).astype(np.float32) / 255.0
                mae = float(np.abs(a_img - b_img).mean()) if a_img.shape == b_img.shape else None
                metrics['pairs']['%s_s%d_%s' % (part, s, m)] = {
                    'before': base, 'after': st,
                    'd_mean_lum': round(st['mean_lum'] - base['mean_lum'], 5),
                    'd_mean_sat': round(st['mean_sat'] - base['mean_sat'], 5),
                    'd_sharp_lap': round(st['sharp_lap'] - base['sharp_lap'], 5),
                    'd_sharp_grad': round(st['sharp_grad'] - base['sharp_grad'], 5),
                    'd_clipped_hi': round(st['clipped_hi_frac'] - base['clipped_hi_frac'], 6),
                    'roi_mae_rgb': round(mae, 5) if mae is not None else None,
                }
            # compare board: before | dn030 | dn045 crops side by side
            cb = crop(ims['before'], ROIS[part])
            cw, ch = cb.size
            board = Image.new('RGB', (cw * 3 + 16, ch + 26), (20, 20, 22))
            for i, m in enumerate(('before', 'dn030', 'dn045')):
                if m in ims:
                    board.paste(crop(ims[m], ROIS[part]), (i * (cw + 8), 26))
            d = ImageDraw.Draw(board)
            for i, m in enumerate(('before', 'dn030', 'dn045')):
                d.text((i * (cw + 8) + 4, 5), '%s %s s%d %s' % (part, 'current' if m == 'before' else 'pilot ' + m, s, 'Tile w1.0'), fill=(235, 235, 235))
            board.save(os.path.join(OUT, 'skin_%s_s%d_compare.png' % (part, s)))
    with io.open(os.path.join(EV, 'skin_metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=1)
    for k, v in metrics['pairs'].items():
        print(k, 'dLum', v['d_mean_lum'], 'dSat', v['d_mean_sat'], 'dLap', v['d_sharp_lap'], 'dHi', v['d_clipped_hi'], 'MAE', v['roi_mae_rgb'])


if __name__ == '__main__':
    main()
