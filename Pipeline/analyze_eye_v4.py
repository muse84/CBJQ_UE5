# -*- coding: utf-8 -*-
"""Analyze Eye V4 pilot before/after shots: eye ROI metrics + eye crop compare boards.
Run: python Pipeline/analyze_eye_v4.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
ROI = json.load(io.open(os.path.join(ROOT, 'Evidence', 'm6', 'character_eye_v3', 'roi_boxes.json'), encoding='utf-8'))
GIRLS = {0: 'girl001', 1: 'girl002', 2: 'girl007'}


def stats(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx = a.max(axis=2); mn = a.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    gx = np.abs(np.diff(lum, axis=1)).mean(); gy = np.abs(np.diff(lum, axis=0)).mean()
    lap = np.abs(lum[1:-1, 1:-1] * 4 - lum[:-2, 1:-1] - lum[2:, 1:-1] - lum[1:-1, :-2] - lum[1:-1, 2:]).mean()
    return {'mean_lum': round(float(lum.mean()), 5), 'mean_sat': round(float(sat.mean()), 5),
            'clipped_hi_frac': round(float((lum > 0.95).mean()), 6), 'clipped_lo_frac': round(float((lum < 0.05).mean()), 6),
            'sharp_grad': round(float((gx + gy) * 0.5), 5), 'sharp_lap': round(float(lap), 5)}


def crop_box(im, box):
    w, h = im.size
    return im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))


def main():
    outdir = os.environ.get('PILOT_OUT', os.path.join(EV, 'tex_compare'))
    before_dir = os.environ.get('PILOT_BEFORE', os.path.join(EV, 'shots_before'))
    after_dir = os.environ.get('PILOT_AFTER', os.path.join(EV, 'shots_after'))
    metrics_name = os.environ.get('PILOT_METRICS', 'metrics_eye_v4.json')
    os.makedirs(outdir, exist_ok=True)
    metrics = {'roi': 'eye_diag eye ROI from character_eye_v3/roi_boxes.json', 'pairs': {}}
    for s in (0, 1):
        for n in (0, 1, 2):
            g = GIRLS[n]
            name = 's%d_slot%d' % (s, n)
            pb = os.path.join(before_dir, 'before_%s.png' % name)
            pa = os.path.join(after_dir, 'after_%s.png' % name)
            if not (os.path.isfile(pb) and os.path.isfile(pa)):
                continue
            ib = Image.open(pb); ia = Image.open(pa)
            eb = crop_box(ib, ROI[g]['eye']); ea = crop_box(ia, ROI[g]['eye'])
            fb = crop_box(ib, ROI[g]['face']); fa = crop_box(ia, ROI[g]['face'])
            sb = stats(eb); sa = stats(ea)
            ab = np.asarray(eb.convert('RGB')).astype(np.float32) / 255.0
            aa = np.asarray(ea.convert('RGB')).astype(np.float32) / 255.0
            mae = float(np.abs(ab - aa).mean()) if ab.shape == aa.shape else None
            # face ROI (includes eyes) for identity/eyesight check; outside-eye diff of full image should be 0 (pilot only changes eye material)
            f_ab = np.asarray(fb.convert('RGB')).astype(np.float32) / 255.0
            f_aa = np.asarray(fa.convert('RGB')).astype(np.float32) / 255.0
            face_mae = float(np.abs(f_ab - f_aa).mean()) if f_ab.shape == f_aa.shape else None
            metrics['pairs'][name] = {'girl': g, 'eye_roi': {'before': sb, 'after': sa,
                                      'd_mean_lum': round(sa['mean_lum'] - sb['mean_lum'], 5),
                                      'd_mean_sat': round(sa['mean_sat'] - sb['mean_sat'], 5),
                                      'd_sharp_lap': round(sa['sharp_lap'] - sb['sharp_lap'], 5),
                                      'd_clipped_hi': round(sa['clipped_hi_frac'] - sb['clipped_hi_frac'], 6)},
                                      'eye_mae_rgb': round(mae, 5) if mae is not None else None,
                                      'face_mae_rgb': round(face_mae, 5) if face_mae is not None else None}
            # compare board: eye crop 3x zoom before|after + face crop 1x
            scale = 4
            ew, eh = eb.size
            board = Image.new('RGB', (ew * scale * 2 + 12, max(eh * scale, fb.size[1]) + 28), (20, 20, 22))
            board.paste(eb.resize((ew * scale, eh * scale), Image.LANCZOS), (0, 28))
            board.paste(ea.resize((ew * scale, eh * scale), Image.LANCZOS), (ew * scale + 12, 28))
            d = ImageDraw.Draw(board)
            d.text((4, 6), '%s %s  BEFORE (V3)' % (g, name), fill=(235, 235, 235))
            d.text((ew * scale + 16, 6), 'AFTER (V4 pilot)', fill=(235, 235, 235))
            board.save(os.path.join(outdir, 'eye_%s_before_after.png' % name))
            # full face board 1x
            fw, fh = fb.size
            fb2 = Image.new('RGB', (fw * 2 + 8, fh + 24), (20, 20, 22))
            fb2.paste(fb, (0, 24)); fb2.paste(fa, (fw + 8, 24))
            d2 = ImageDraw.Draw(fb2)
            d2.text((4, 4), '%s %s BEFORE face' % (g, name), fill=(235, 235, 235))
            d2.text((fw + 12, 4), 'AFTER V4 face', fill=(235, 235, 235))
            fb2.save(os.path.join(outdir, 'face_%s_before_after.png' % name))
    with io.open(os.path.join(EV, metrics_name), 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=1)
    for k, v in metrics['pairs'].items():
        print(k, v['girl'], 'eyeMAE', v['eye_mae_rgb'], 'faceMAE', v['face_mae_rgb'], 'dLum', v['eye_roi']['d_mean_lum'],
              'dSat', v['eye_roi']['d_mean_sat'], 'dLap', v['eye_roi']['d_sharp_lap'], 'dClip', v['eye_roi']['d_clipped_hi'])


if __name__ == '__main__':
    main()
