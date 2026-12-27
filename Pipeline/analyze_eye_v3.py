# -*- coding: utf-8 -*-
"""Eye V3 before/after analysis (local Python; writes stats + contact sheets).

Reads Evidence/m6/character_eye_v3/shots/before_<...>.png and after_<...>.png pairs and
roi_boxes.json (fractions of width/height per girl: face box + eye box), computes ROI
MAE/PSNR/lum_max/overexposed/highlight counts/sharpness, and writes stats_eye_v3.json +
strips. No image is modified.
"""
import glob
import json
import math
import os
import re

import numpy as np
from PIL import Image

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_eye_v3')
SHOTS = os.path.join(EVID, 'shots')
SLOTS = {0: 'girl001', 1: 'girl002', 2: 'girl007'}
STYLES = {0: 'realistic', 1: 'original'}


def load_boxes():
    with open(os.path.join(EVID, 'roi_boxes.json'), 'r', encoding='utf-8') as f:
        return json.load(f)


def roi_px(box, w, h):
    x0, y0, x1, y1 = box
    return (max(0, int(round(x0 * w))), max(0, int(round(y0 * h))),
            min(w, int(round(x1 * w))), min(h, int(round(y1 * h))))


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def sharp(a):
    # Laplacian variance on luminance crop.
    l = lum(a.astype(np.float32))
    lap = (-4.0 * l[1:-1, 1:-1] + l[:-2, 1:-1] + l[2:, 1:-1] + l[1:-1, :-2] + l[1:-1, 2:])
    return float(lap.var())


def region_metrics(a, b):
    """a,b: uint8 float RGB arrays of same ROI."""
    d = np.abs(a - b).astype(np.float32)
    mae = float(d.mean())
    mse = float((d * d).mean())
    psnr = float('inf') if mse <= 1e-9 else 10.0 * math.log10(255.0 * 255.0 / mse)
    la = lum(a.astype(np.float32)); lb = lum(b.astype(np.float32))
    return {
        'mae': round(mae, 4), 'psnr_db': (None if math.isinf(psnr) else round(psnr, 3)),
        'lum_before_mean': round(float(la.mean()), 3), 'lum_after_mean': round(float(lb.mean()), 3),
        'lum_before_max': round(float(la.max()), 2), 'lum_after_max': round(float(lb.max()), 2),
        'overexposed_before': int((la >= 250.0).sum()), 'overexposed_after': int((lb >= 250.0).sum()),
        'highlight_before': int((la >= 230.0).sum()), 'highlight_after': int((lb >= 230.0).sum()),
        'sharp_before': round(sharp(a), 2), 'sharp_after': round(sharp(b), 2),
        'pixels': int(la.size),
    }


def main():
    boxes = load_boxes()
    out = {'ok': True, 'pairs': {}, 'missing': [], 'errors': []}
    for style in (0, 1):
        for slot in range(3):
            girl = SLOTS[slot]
            for resx, resy in ((1600, 900), (1920, 1080)):
                base = 's%d_slot%d_%dx%d' % (style, slot, resx, resy)
                pb = os.path.join(SHOTS, 'before_%s.png' % base)
                pa = os.path.join(SHOTS, 'after_%s.png' % base)
                if not (os.path.exists(pb) and os.path.exists(pa)):
                    out['missing'].append(base)
                    continue
                ib = Image.open(pb).convert('RGB')
                ia = Image.open(pa).convert('RGB')
                if ib.size != (resx, resy) or ia.size != (resx, resy):
                    out['errors'].append('%s size %s/%s' % (base, ib.size, ia.size))
                    continue
                ab = np.asarray(ib).astype(np.float32)
                aa = np.asarray(ia).astype(np.float32)
                gb = boxes[girl]
                row = {'style': STYLES[style], 'girl': girl, 'res': [resx, resy], 'boxes': {}, 'full': None}
                for k in ('face', 'eye'):
                    x0, y0, x1, y1 = roi_px(gb[k], resx, resy)
                    row['boxes'][k] = [x0, y0, x1, y1]
                    row[k] = region_metrics(ab[y0:y1, x0:x1], aa[y0:y1, x0:x1])
                    row[k]['pixels'] = int((x1 - x0) * (y1 - y0))
                # whole-frame diff (context: did anything outside the eye change?)
                row['full'] = region_metrics(ab, aa)
                out['pairs'][base] = row

    # Contact strips for each pair: before eye crop | after eye crop (2x), with face box overview.
    strips = []
    for base, row in out['pairs'].items():
        resx, resy = row['res']
        girl = row['girl']
        pb = os.path.join(SHOTS, 'before_%s.png' % base)
        pa = os.path.join(SHOTS, 'after_%s.png' % base)
        ib = Image.open(pb).convert('RGB'); ia = Image.open(pa).convert('RGB')
        x0, y0, x1, y1 = row['boxes']['eye']
        cb = ib.crop((x0, y0, x1, y1)); ca = ia.crop((x0, y0, x1, y1))
        scale = 2 if (x1 - x0) * 2 <= 900 else 1
        cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
        cb = cb.resize((cw, ch), Image.LANCZOS); ca = ca.resize((cw, ch), Image.LANCZOS)
        strip = Image.new('RGB', (cw * 2 + 12, ch + 24), (24, 24, 24))
        strip.paste(cb, (0, 24)); strip.paste(ca, (cw + 12, 24))
        sn = 'strip_before_after_%s.png' % base
        strip.save(os.path.join(SHOTS, sn))
        strips.append(sn)
        # face crop
        fx0, fy0, fx1, fy1 = row['boxes']['face']
        strip2 = Image.new('RGB', ((fx1 - fx0) * 2 + 12, (fy1 - fy0) + 24), (24, 24, 24))
        strip2.paste(ib.crop((fx0, fy0, fx1, fy1)), (0, 24)); strip2.paste(ia.crop((fx0, fy0, fx1, fy1)), ((fx1 - fx0) + 12, 24))
        sn2 = 'strip_face_before_after_%s.png' % base
        strip2.save(os.path.join(SHOTS, sn2))
        strips.append(sn2)
    out['strips'] = strips

    with open(os.path.join(EVID, 'stats_eye_v3.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # console digest
    for base, row in out['pairs'].items():
        e = row['eye']; fa = row['face']
        print('%-22s eye mae=%.3f psnr=%s lmax %s->%s over %d->%d hl %d->%d sharp %.0f->%.0f | face mae=%.3f' % (
            base, e['mae'], e['psnr_db'], e['lum_before_max'], e['lum_after_max'],
            e['overexposed_before'], e['overexposed_after'], e['highlight_before'], e['highlight_after'],
            e['sharp_before'], e['sharp_after'], fa['mae']))
    print('pairs', len(out['pairs']), 'missing', out['missing'], 'errors', out['errors'])


if __name__ == '__main__':
    main()
