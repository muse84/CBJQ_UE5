# -*- coding: utf-8 -*-
"""R1-C analysis: 3 slots x 2 styles before/weak/strong 1920x1080 closeups.
Metrics: face ROI + shoulder/arm ROI (MAE/PSNR/sharpness/d_lum/d_sat/overexposed px/highlight pts).
Boards: 3-panel horizontal (2880 wide) + 1:1 face/arm crops.
Run: python Pipeline/analyze_skin_c.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot', 'skin_c')
SHOTS = os.path.join(SC, 'shots')
CMP = os.path.join(SC, 'compare')
SLOTS = {0: 'girl001', 1: 'girl002', 2: 'girl007'}
MODES = ['before', 'weak', 'strong']
ROIS = {'face': (0.38, 0.18, 0.64, 0.70), 'shoulder_arm': (0.20, 0.42, 0.86, 0.95)}


def crop(im, box):
    w, h = im.size
    return im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))


def stats(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx = a.max(2); mn = a.min(2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    gx = np.abs(np.diff(lum, axis=1)).mean(); gy = np.abs(np.diff(lum, axis=0)).mean()
    lap = np.abs(lum[1:-1, 1:-1] * 4 - lum[:-2, 1:-1] - lum[2:, 1:-1] - lum[1:-1, :-2] - lum[1:-1, 2:]).mean()
    return {'mean_lum': round(float(lum.mean()), 5), 'mean_sat': round(float(sat.mean()), 5), 'lum_std': round(float(lum.std()), 5),
            'sharp_grad': round(float((gx + gy) * 0.5), 5), 'sharp_lap': round(float(lap), 5),
            'overexposed_px': int((lum >= 0.98).sum()), 'highlight_px': int((lum > 0.92).sum()),
            'clipped_hi_frac': round(float((lum > 0.92).mean()), 6)}


def main():
    os.makedirs(CMP, exist_ok=True)
    os.makedirs(os.path.join(CMP, 'one_to_one'), exist_ok=True)
    m = {'rois': ROIS, 'slots': SLOTS, 'pairs': {}}
    for s in (0, 1):
        for n in (0, 1, 2):
            ims = {}
            for mode in MODES:
                p = os.path.join(SHOTS, '%s_s%d_slot%d.png' % (mode, s, n))
                if os.path.isfile(p):
                    ims[mode] = Image.open(p)
            if 'before' not in ims:
                continue
            for part, box in ROIS.items():
                bc = crop(ims['before'], box)
                ba = np.asarray(bc.convert('RGB')).astype(np.float32) / 255.0
                bs = stats(bc)
                for mode in ('weak', 'strong'):
                    if mode not in ims:
                        continue
                    ac = crop(ims[mode], box)
                    aa = np.asarray(ac.convert('RGB')).astype(np.float32) / 255.0
                    st = stats(ac)
                    mae = float(np.abs(aa - ba).mean()); mse = float(((aa - ba) ** 2).mean())
                    psnr = float(10.0 * np.log10(1.0 / max(mse, 1e-12)))
                    m['pairs']['s%d_slot%d_%s_%s' % (s, n, part, mode)] = {
                        'girl': SLOTS[n], 'part': part, 'mode': mode, 'before': bs, 'after': st,
                        'mae_rgb': round(mae, 5), 'psnr_db': round(psnr, 3),
                        'd_mean_lum': round(st['mean_lum'] - bs['mean_lum'], 5),
                        'd_mean_sat': round(st['mean_sat'] - bs['mean_sat'], 5),
                        'd_sharp_grad': round(st['sharp_grad'] - bs['sharp_grad'], 5),
                        'd_sharp_lap': round(st['sharp_lap'] - bs['sharp_lap'], 5),
                        'overexposed_px_delta': st['overexposed_px'] - bs['overexposed_px'],
                        'highlight_px_delta': st['highlight_px'] - bs['highlight_px']}
            # 3-panel full board 2880 wide
            pw, ph = 960, 540
            board = Image.new('RGB', (pw * 3 + 16, ph + 34), (18, 18, 20))
            d = ImageDraw.Draw(board)
            for i, mode in enumerate(MODES):
                if mode in ims:
                    board.paste(ims[mode].resize((pw, ph), Image.LANCZOS), (i * (pw + 8), 34))
                    d.text((i * (pw + 8) + 6, 10), 'style%d slot%d %s  %s' % (s, n, SLOTS[n], mode.upper()), fill=(235, 235, 235))
            board.save(os.path.join(CMP, 'board_s%d_slot%d.png' % (s, n)))
            # 1:1 crops for face and arm per mode
            for part, box in ROIS.items():
                for mode in MODES:
                    if mode in ims:
                        crop(ims[mode], box).save(os.path.join(CMP, 'one_to_one', '%s_s%d_slot%d_%s.png' % (part, s, n, mode)))
    with io.open(os.path.join(SC, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    for k, v in m['pairs'].items():
        print(k, 'MAE', v['mae_rgb'], 'PSNR', v['psnr_db'], 'dLum', v['d_mean_lum'], 'dSat', v['d_mean_sat'],
              'dLap', v['d_sharp_lap'], 'hiDelta', v['highlight_px_delta'], 'over', v['overexposed_px_delta'])


if __name__ == '__main__':
    main()
