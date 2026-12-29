# -*- coding: utf-8 -*-
"""R1-B3 analysis: mid-closeup 1920x1080 before vs 5 pilot modes; skin ROI metrics, horizontal boards, 1:1 crops.
Modes: before, m1=whole tile085_dn055, m2=whole tile085_dn065, m3=PBR weak, m4=PBR strong, m5=tile085_dn055+PBR strong
Run: python Pipeline/analyze_body_v3.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B3 = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot', 'body_v3')
SHOTS = os.path.join(B3, 'compare', 'shots_mid')
CMP = os.path.join(B3, 'compare')
MODES = ['before', 'm1', 'm2', 'm3', 'm4', 'm5']
LABELS = {'before': 'before', 'm1': 'Plan2 tile085 dn055', 'm2': 'Plan2 tile085 dn065', 'm3': 'Plan3 PBR weak 1.0/1.15', 'm4': 'Plan3 PBR strong 1.4/1.3', 'm5': 'Plan2 dn055 + PBR strong'}
ROI = (0.34, 0.24, 0.68, 0.96)  # exposed skin: arms/hands/chest/waist/thighs in mid shot (excludes background)
CROPS = {'shoulder': (0.40, 0.30, 0.62, 0.58), 'arm': (0.28, 0.42, 0.48, 0.72), 'hand': (0.56, 0.48, 0.76, 0.78)}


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
            'clipped_hi_px': int((lum >= 0.98).sum()), 'clipped_hi_frac': round(float((lum > 0.92).mean()), 6)}


def main():
    os.makedirs(os.path.join(CMP, 'one_to_one'), exist_ok=True)
    m = {'roi': ROI, 'modes': LABELS, 'pairs': {}}
    for s in (0, 1):
        ims = {}
        for mode in MODES:
            p = os.path.join(SHOTS, '%s_s%d.png' % (mode, s))
            if os.path.isfile(p):
                ims[mode] = Image.open(p)
        if 'before' not in ims:
            continue
        base_c = crop(ims['before'], ROI)
        base_a = np.asarray(base_c.convert('RGB')).astype(np.float32) / 255.0
        base_st = stats(base_c)
        for mode in MODES[1:]:
            if mode not in ims:
                continue
            c = crop(ims[mode], ROI)
            a = np.asarray(c.convert('RGB')).astype(np.float32) / 255.0
            st = stats(c)
            mae = float(np.abs(a - base_a).mean()); mse = float(((a - base_a) ** 2).mean())
            psnr = float(10.0 * np.log10(1.0 / max(mse, 1e-12)))
            m['pairs']['s%d_%s' % (s, mode)] = {
                'label': LABELS[mode], 'before': base_st, 'after': st,
                'mae_rgb': round(mae, 5), 'psnr_db': round(psnr, 3),
                'd_mean_lum': round(st['mean_lum'] - base_st['mean_lum'], 5),
                'd_mean_sat': round(st['mean_sat'] - base_st['mean_sat'], 5),
                'd_sharp_grad': round(st['sharp_grad'] - base_st['sharp_grad'], 5),
                'd_sharp_lap': round(st['sharp_lap'] - base_st['sharp_lap'], 5),
                'd_clipped_hi_frac': round(st['clipped_hi_frac'] - base_st['clipped_hi_frac'], 6),
                'clipped_hi_px_delta': st['clipped_hi_px'] - base_st['clipped_hi_px']}
        # horizontal board: 6 panels of ROI at width 400 each => 2400+ wide at 1920x1080 shots
        cw, ch = base_c.size
        pw = 400; ph = int(pw * ch / cw)
        board = Image.new('RGB', (pw * len(MODES) + 6 * (len(MODES) - 1), ph + 46), (18, 18, 20))
        d = ImageDraw.Draw(board)
        for i, mode in enumerate(MODES):
            if mode in ims:
                board.paste(crop(ims[mode], ROI).resize((pw, ph), Image.LANCZOS), (i * (pw + 6), 46))
                d.text((i * (pw + 6) + 4, 4), 'style%d %s' % (s, LABELS[mode]), fill=(235, 235, 235))
                d.text((i * (pw + 6) + 4, 22), mode, fill=(170, 200, 255))
        board.save(os.path.join(CMP, 'mid_board_s%d.png' % s))
        # also full-frame 1920-wide board? store individual 1:1 crops for before/m1/m2/m3/m4/m5
        for part, box in CROPS.items():
            for mode in MODES:
                if mode in ims:
                    crop(ims[mode], box).save(os.path.join(CMP, 'one_to_one', '%s_s%d_%s.png' % (part, s, mode)))
    with io.open(os.path.join(B3, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    for k, v in m['pairs'].items():
        print(k, 'MAE', v['mae_rgb'], 'PSNR', v['psnr_db'], 'dLum', v['d_mean_lum'], 'dSat', v['d_mean_sat'],
              'dLap', v['d_sharp_lap'], 'dHiPx', v['clipped_hi_px_delta'])


if __name__ == '__main__':
    main()
