# -*- coding: utf-8 -*-
"""R1-B2 body pilot arm-closeup analysis: before vs dn055/dn065/noTile/best (two styles).
Inputs: Evidence/m6/realism_pilot/body_v2/compare/shots/{before,dn055,dn065,noTile,best}_s{0,1}.png
Outputs: metrics.json, boards (arm_s{0,1}_board.png), 1:1 arm crops.
Run: python Pipeline/analyze_body_v2.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B2 = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot', 'body_v2')
SHOTS = os.path.join(B2, 'compare', 'shots')
CMP = os.path.join(B2, 'compare')
MODES = ['before', 'dn055', 'dn065', 'noTile', 'best']
ROI = (0.12, 0.05, 0.72, 0.95)  # arm skin region (upper arm occupies left-center)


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
            'clipped_hi_px': int((lum >= 0.98).sum()), 'clipped_lo_px': int((lum <= 0.02).sum()),
            'clipped_hi_frac': round(float((lum > 0.92).mean()), 6)}


def main():
    m = {'roi': ROI, 'modes': MODES, 'pairs': {}}
    for s in (0, 1):
        ims = {}
        for mode in MODES:
            p = os.path.join(SHOTS, '%s_s%d.png' % (mode, s))
            if os.path.isfile(p):
                ims[mode] = Image.open(p)
        if 'before' not in ims:
            continue
        base_im = ims['before']
        base_c = crop(base_im, ROI)
        base_a = np.asarray(base_c.convert('RGB')).astype(np.float32) / 255.0
        base_st = stats(base_c)
        for mode in MODES[1:]:
            if mode not in ims:
                continue
            c = crop(ims[mode], ROI)
            a = np.asarray(c.convert('RGB')).astype(np.float32) / 255.0
            st = stats(c)
            mae = float(np.abs(a - base_a).mean()) if a.shape == base_a.shape else None
            mse = float(((a - base_a) ** 2).mean()) if a.shape == base_a.shape else None
            psnr = float(10.0 * np.log10(1.0 / max(mse, 1e-12))) if mse else None
            # seam/high-frequency boundary probe: max row/col mean gradient (large jumps at island borders)
            diff = np.abs(a - base_a).mean(axis=2) if a.shape == base_a.shape else None
            rowjump = float(np.abs(np.diff(a.mean(axis=1), axis=0)).max()) if a.shape == base_a.shape else None
            coljump = float(np.abs(np.diff(a.mean(axis=0), axis=1)).max()) if a.shape == base_a.shape else None
            m['pairs']['s%d_%s' % (s, mode)] = {
                'before': base_st, 'after': st,
                'mae_rgb': round(mae, 5) if mae is not None else None,
                'psnr_db': round(psnr, 3) if psnr is not None else None,
                'd_mean_lum': round(st['mean_lum'] - base_st['mean_lum'], 5),
                'd_mean_sat': round(st['mean_sat'] - base_st['mean_sat'], 5),
                'd_sharp_grad': round(st['sharp_grad'] - base_st['sharp_grad'], 5),
                'd_sharp_lap': round(st['sharp_lap'] - base_st['sharp_lap'], 5),
                'd_clipped_hi_frac': round(st['clipped_hi_frac'] - base_st['clipped_hi_frac'], 6),
                'clipped_hi_px_delta': st['clipped_hi_px'] - base_st['clipped_hi_px'],
                'max_row_lum_jump': round(rowjump, 5) if rowjump is not None else None,
                'max_col_lum_jump': round(coljump, 5) if coljump is not None else None,
            }
        # board: ROI crops side by side at 1/2 scale, plus 1:1 seam crop [0.15,0.1,0.65,0.75]
        cw, ch = base_c.size
        bw, bh = 420, int(420 * ch / cw)
        board = Image.new('RGB', (bw * len(MODES) + 8 * (len(MODES) - 1), bh + 24), (20, 20, 22))
        d = ImageDraw.Draw(board)
        for i, mode in enumerate(MODES):
            if mode in ims:
                board.paste(crop(ims[mode], ROI).resize((bw, bh), Image.LANCZOS), (i * (bw + 8), 24))
                d.text((i * (bw + 8) + 4, 5), 'style%d %s' % (s, mode), fill=(235, 235, 235))
        board.save(os.path.join(CMP, 'arm_s%d_board.png' % s))
        # 1:1 arm crops per mode (native pixel crop 800x640)
        w, h = base_im.size
        box = (int(w * 0.10), int(h * 0.10), int(w * 0.10) + 800, int(h * 0.10) + 640)
        for mode in MODES:
            if mode in ims:
                ims[mode].crop(box).save(os.path.join(CMP, 'arm_1to1_s%d_%s.png' % (s, mode)))
    with io.open(os.path.join(B2, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    for k, v in m['pairs'].items():
        print(k, 'MAE', v['mae_rgb'], 'PSNR', v['psnr_db'], 'dLum', v['d_mean_lum'], 'dSat', v['d_mean_sat'],
              'dLap', v['d_sharp_lap'], 'dHiPx', v['clipped_hi_px_delta'], 'rowJ', v['max_row_lum_jump'], 'colJ', v['max_col_lum_jump'])


if __name__ == '__main__':
    main()
