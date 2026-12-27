# -*- coding: utf-8 -*-
"""Outfit V3 before/after metrics + compare sheets (local Python)."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_outfit_v3')
BEFORE = os.path.join(EVID, 'before')
AFTER = os.path.join(EVID, 'after')
CMP = os.path.join(EVID, 'compare')
NAMES = ['realistic_slot0', 'realistic_slot1', 'realistic_slot2', 'realistic_team',
         'original_slot0', 'original_slot1', 'original_slot2', 'original_team']


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32)


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def region(a, box):
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1]


def metrics(ba, aa):
    d = np.abs(ba - aa)
    mae = float(d.mean())
    mse = float(((ba - aa) ** 2).mean())
    psnr = None if mse <= 1e-9 else float(10.0 * np.log10(255.0 * 255.0 / mse))
    lb = lum(ba); la = lum(aa)
    return {
        'mae': round(mae, 4), 'psnr_db': None if psnr is None else round(psnr, 4),
        'rgb_before': [round(float(x), 3) for x in ba.reshape(-1, 3).mean(axis=0)],
        'rgb_after': [round(float(x), 3) for x in aa.reshape(-1, 3).mean(axis=0)],
        'lum_before': round(float(lb.mean()), 3), 'lum_after': round(float(la.mean()), 3),
        'lum_before_max': round(float(lb.max()), 3), 'lum_after_max': round(float(la.max()), 3),
        'over250_before': int((lb >= 250).sum()), 'over250_after': int((la >= 250).sum()),
        'dark8_before': int((lb <= 8).sum()), 'dark8_after': int((la <= 8).sum()),
    }


def main():
    os.makedirs(CMP, exist_ok=True)
    out = {'ok': True, 'pairs': {}, 'errors': [], 'missing': []}
    for n in NAMES:
        pb = os.path.join(BEFORE, n + '.png'); pa = os.path.join(AFTER, n + '.png')
        if not (os.path.exists(pb) and os.path.exists(pa)):
            out['missing'].append(n); continue
        b = load(pb); a = load(pa)
        if b.shape != a.shape:
            out['errors'].append('%s shape mismatch %s vs %s' % (n, b.shape, a.shape)); continue
        h, w = b.shape[:2]
        # Character/outfit ROI: central 50% x 87% region (covers body + outfit in preset closeup/team framing).
        roi = (int(0.25 * w), int(0.08 * h), int(0.75 * w), int(0.95 * h))
        out['pairs'][n] = {'res': [w, h], 'roi': list(roi),
                           'full': metrics(b, a), 'roi': metrics(region(b, roi), region(a, roi))}
        # before|after side-by-side (downscaled)
        cw, ch = 720, 405
        sh = Image.new('RGB', (cw * 2, ch), (16, 16, 16))
        sh.paste(Image.fromarray(b.astype(np.uint8)).resize((cw, ch), Image.LANCZOS), (0, 0))
        sh.paste(Image.fromarray(a.astype(np.uint8)).resize((cw, ch), Image.LANCZOS), (cw, 0))
        sh.save(os.path.join(CMP, 'before_after_%s.jpg' % n), quality=90)
        # 1:1 crop of outfit ROI (no resize)
        cx0, cy0, cx1, cy1 = intro_crop(n, w, h)
        cb = Image.fromarray(b.astype(np.uint8)).crop((cx0, cy0, cx1, cy1))
        ca = Image.fromarray(a.astype(np.uint8)).crop((cx0, cy0, cx1, cy1))
        cw2, ch2 = cb.size
        sh2 = Image.new('RGB', (cw2 * 2 + 4, ch2), (255, 40, 40))
        sh2.paste(cb, (0, 0)); sh2.paste(ca, (cw2 + 4, 0))
        sh2.save(os.path.join(CMP, 'crop1to1_%s.png' % n))
    out['ok'] = not out['errors'] and not out['missing']
    with open(os.path.join(EVID, 'stats_outfit_v3.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    for n in NAMES:
        if n in out['pairs']:
            p = out['pairs'][n]; r = p['roi']; f = p['full']
            dr = [round(a - b, 2) for a, b in zip(r['rgb_before'], r['rgb_after'])]
            print(n, 'roi mae=%.3f psnr=%s rgbDrift=%s over %d->%d dark %d->%d | full mae=%.3f' % (
                r['mae'], r['psnr_db'], dr, r['over250_before'], r['over250_after'],
                r['dark8_before'], r['dark8_after'], f['mae']))
    print('pairs', len(out['pairs']), 'missing', out['missing'], 'errors', out['errors'])


def intro_crop(name, w, h):
    # 1:1 outfit crop in original pixel space (deterministic per name/role)
    if name.endswith('_team'):
        return (int(0.42 * w), int(0.42 * h), int(0.58 * w), int(0.86 * h))
    # single-character closeup: torso / outfit area
    return (int(0.60 * w), int(0.52 * h), int(0.86 * w), int(0.90 * h))


if __name__ == '__main__':
    main()
