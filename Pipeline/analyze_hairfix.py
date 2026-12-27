# -*- coding: utf-8 -*-
"""Hair-fix analysis: blue-hair pixel coverage / vertical span in head ROI, before vs after, vs aim baseline."""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_hairfix')
SHOTS = os.path.join(EVID, 'shots')
OLD = os.path.join(ROOT, 'Evidence', 'm6', 'character_bodyanim', 'frames')
CMP = os.path.join(EVID, 'compare')
STATES = ['base_idle01', 'shoot_stand', 'show_victory_stand']


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def blue_mask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b > r + 18) & (b > 105) & (g > r + 6) & (b >= g - 12) & (b < 252)


def hair_metrics(a, roi):
    x0, y0, x1, y1 = roi
    sub = a[y0:y1, x0:x1]
    m = blue_mask(sub)
    n = int(m.sum())
    frac = float(n) / float(m.size)
    if n == 0:
        return {'bluePixels': 0, 'blueFrac': 0.0, 'spanY': 0.0, 'p95Y': 0.0}
    ys = np.nonzero(m)[0]
    return {'bluePixels': n, 'blueFrac': round(frac, 5),
            'spanY': int(ys.max() - ys.min()), 'p95Y': int(np.percentile(ys, 95))}


def mae(a, b, roi):
    x0, y0, x1, y1 = roi
    return round(float(np.abs(a[y0:y1, x0:x1] - b[y0:y1, x0:x1]).mean()), 4)


def main():
    os.makedirs(CMP, exist_ok=True)
    out = {'ok': True, 'roi': 'head/hair box (fractions of frame)', 'pairs': {}, 'old_vs_fixed': {}, 'slots': {}}
    w, h = 1600, 900
    roi = (int(0.28 * w), int(0.04 * h), int(0.72 * w), int(0.92 * h))
    out['roiPx'] = list(roi)
    base = {}
    for slot in (0, 1, 2):
        pb = os.path.join(SHOTS, 'r_slot%d_aim_preset.png' % slot)
        if not os.path.exists(pb):
            continue
        b = load(pb)
        base[slot] = b
        row = {'baseline': hair_metrics(b, roi)}
        for st in STATES:
            pf = os.path.join(SHOTS, 'r_slot%d_%s.png' % (slot, st))
            if not os.path.exists(pf):
                out['ok'] = False
                continue
            a = load(pf)
            row[st] = hair_metrics(a, roi)
            row[st]['maeVsBaseline'] = mae(a, b, roi)
        out['slots'][str(slot)] = row
    # Old (before fix) frames for girl002 vs fixed frames / baseline
    b1 = base.get(1)
    for st in STATES:
        po = os.path.join(OLD, 'girl002_%s.png' % st)
        pn = os.path.join(SHOTS, 'r_slot1_%s.png' % st)
        if not (os.path.exists(po) and os.path.exists(pn) and b1 is not None):
            continue
        oa = load(po); na = load(pn)
        out['old_vs_fixed'][st] = {
            'old': hair_metrics(oa, roi), 'fixed': hair_metrics(na, roi),
            'oldMaeVsBaseline': mae(oa, b1, roi), 'fixedMaeVsBaseline': mae(na, b1, roi),
        }
    # Original slot1 baseline vs idle
    po = os.path.join(SHOTS, 'o_slot1_aim_preset.png'); pn = os.path.join(SHOTS, 'o_slot1_base_idle01.png')
    if os.path.exists(po) and os.path.exists(pn):
        oa = load(po); na = load(pn)
        out['original_slot1'] = {'baseline': hair_metrics(oa, roi), 'base_idle01': hair_metrics(na, roi),
                                 'maeVsBaseline': mae(na, oa, roi)}
    with open(os.path.join(EVID, 'stats_hairfix.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # Compare sheet: row1 old(girl002 3 states) vs baseline vs fixed; rows per slot fixed states
    def tile(names, outname, cell=(400, 360)):
        cw, ch = cell
        sh = Image.new('RGB', (cw * len(names), ch), (16, 16, 16))
        for i, p in enumerate(names):
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert('RGB').crop(roi).resize((cw, ch), Image.LANCZOS)
            sh.paste(im, (i * cw, 0))
        sh.save(os.path.join(CMP, outname), quality=88)

    tile([os.path.join(OLD, 'girl002_%s.png' % s) for s in STATES] +
         [os.path.join(SHOTS, 'r_slot1_aim_preset.png')] +
         [os.path.join(SHOTS, 'r_slot1_%s.png' % s) for s in STATES], 'girl002_old3_baseline_fixed3.jpg')
    for slot in (0, 1, 2):
        tile([os.path.join(SHOTS, 'r_slot%d_aim_preset.png' % slot)] +
             [os.path.join(SHOTS, 'r_slot%d_%s.png' % (slot, s)) for s in STATES],
             'r_slot%d_baseline_states.jpg' % slot)
        tile([os.path.join(SHOTS, 'o_slot%d_aim_preset.png' % slot),
              os.path.join(SHOTS, 'o_slot%d_base_idle01.png' % slot)], 'o_slot%d_baseline_idle.jpg' % slot)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:2600])


if __name__ == '__main__':
    main()
