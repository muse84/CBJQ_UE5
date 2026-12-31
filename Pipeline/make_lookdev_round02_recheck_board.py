"""Lookdev round 02 recheck (space & contact on a different character/outfit): metrics + compressed A|B review board.

Standalone copy-of-record for the recheck sample (girl002a / skin02202); does not touch the round 02 script.
Evidence dir only, no docs/.
"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'
RAW = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round02-contact-recheck')
PRESETS = ['full']
LABELS = {
    'A': 'A  baseline (girl002a / skin02202, no contact shadow)',
    'B': 'B  -CBJQMainContactShadow=1 (soft radial plane)',
    'A2': 'A2  restored (no contact shadow)',
}


def metrics(p, q):
    a = Image.open(p).convert('RGB')
    b = Image.open(q).convert('RGB')
    if a.size != b.size:
        return {'error': f'size mismatch {a.size} vs {b.size}'}
    diff = ImageChops.difference(a, b)
    st = ImageStat.Stat(diff)
    mae = sum(st.mean) / 3.0
    mse = sum(r * r for r in st.rms) / 3.0
    psnr = (10.0 * math.log10(255.0 * 255.0 / mse)) if mse > 1e-9 else 999.0
    gray = diff.convert('L')
    hist = gray.histogram()
    total = a.size[0] * a.size[1]
    changed = sum(hist[5:])
    changed20 = sum(hist[21:])
    bbox = diff.getbbox()
    # signed mean luminance delta (q - p) over the whole frame
    la = a.convert('L')
    lb = b.convert('L')
    sa = ImageStat.Stat(la).mean[0]
    sb = ImageStat.Stat(lb).mean[0]
    out = {
        'size': list(a.size), 'mae': round(mae, 4), 'psnr_db': round(psnr, 2),
        'changed_gt4_pct': round(100.0 * changed / total, 3),
        'changed_gt20_pct': round(100.0 * changed20 / total, 3),
        'diff_bbox': list(bbox) if bbox else None,
        'mean_luma_a': round(sa, 3), 'mean_luma_b': round(sb, 3), 'mean_luma_delta': round(sb - sa, 3),
    }
    if bbox:
        out['diff_bbox_area_px'] = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
    return out


def contact_bbox(p, q, thr=12, min_count=8, peak_frac=0.10):
    """Bounding box of the structured contact diff (|gray diff| >= thr), adaptive to wherever the
    feet are in this frame and robust to scattered TSR shimmer over the character/background:
    a qualifying row/col must have at least max(min_count, peak_frac * peak count) changed pixels,
    so only the dense 2D contact blob (the shadow plane) survives. Returns None if no dense blob."""
    a = np.asarray(Image.open(p).convert('L'), dtype=np.int16)
    b = np.asarray(Image.open(q).convert('L'), dtype=np.int16)
    mask = np.abs(a - b) >= thr
    rows = mask.sum(axis=1)
    rpeak = int(rows.max()) if rows.size else 0
    rmin = max(min_count, int(np.ceil(rpeak * peak_frac)))
    r = np.where(rows >= rmin)[0]
    if len(r) < 12:
        return None
    # keep the largest contiguous row band (gap tolerance 4 rows for small occlusion gaps)
    bands, start, prev = [], r[0], r[0]
    for y in r[1:]:
        if y - prev > 4:
            bands.append((start, prev))
            start = y
        prev = y
    bands.append((start, prev))
    r0, r1 = max(bands, key=lambda ab: (ab[1] - ab[0], int(rows[ab[0]:ab[1] + 1].sum())))
    band = mask[r0:r1 + 1, :]
    cols = band.sum(axis=0)
    cpeak = int(cols.max()) if cols.size else 0
    cmin = max(min_count, int(np.ceil(cpeak * peak_frac)))
    c = np.where(cols >= cmin)[0]
    if len(c) < 12:
        return None
    return [int(c[0]), int(r0), int(c[-1]) + 1, int(r1) + 1]


def region_stats(p, box, label):
    """Mean luminance / RGB inside a crop box (x0, y0, x1, y1)."""
    im = Image.open(p).convert('RGB').crop(box)
    st = ImageStat.Stat(im)
    l = ImageStat.Stat(im.convert('L')).mean[0]
    return {'box': [int(v) for v in box], 'mean_luma': round(l, 3),
            'mean_rgb': [round(v, 3) for v in st.mean]}


def font(size):
    for f in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


def panel_img(im, width, label, sub):
    h = round(im.size[1] * width / im.size[0])
    im = im.resize((width, h), Image.LANCZOS)
    bar = 44
    out = Image.new('RGB', (width, h + bar), (18, 18, 20))
    out.paste(im, (0, bar))
    d = ImageDraw.Draw(out)
    d.text((10, 4), label, fill=(240, 240, 240), font=font(20))
    d.text((10, 25), sub, fill=(170, 170, 170), font=font(13))
    return out


def make_board(preset, m, width=960):
    a_path = os.path.join(RAW, f'A_{preset}.png')
    b_path = os.path.join(RAW, f'B_{preset}.png')
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')
    ab = m['A_vs_B']
    diff = ImageChops.difference(a, b)
    # B-A x4 amplified difference panel (abs diff)
    diff4 = Image.eval(diff, lambda v: min(255, v * 4))
    sub_cam = '1920x1080 native | TSR 100% | pose t=0.8s | no UI'
    pa = panel_img(a, width, LABELS['A'], f'{preset} | {sub_cam}')
    pb = panel_img(b, width, LABELS['B'], f'{preset} | same camera / pose / exposure')
    pd = panel_img(diff4, width, 'B - A  x4 (abs diff)',
                   f'MAE {ab.get("mae")} | changed>4: {ab.get("changed_gt4_pct")}% | changed>20: {ab.get("changed_gt20_pct")}% | bbox {ab.get("diff_bbox")}')
    gap = 8
    row1 = Image.new('RGB', (width * 3 + gap * 2, pa.size[1]), (18, 18, 20))
    row1.paste(pa, (0, 0))
    row1.paste(pb, (width + gap, 0))
    row1.paste(pd, (width * 2 + gap * 2, 0))

    # Row 2: 2x zoom on the contact region (structured A-vs-B diff bbox padded, else bottom strip).
    w, h = a.size
    bbox = m['A_vs_B'].get('contact_bbox_thr12')
    if bbox:
        pad = 70
        box = [max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(w, bbox[2] + pad), min(h, bbox[3] + pad)]
        # keep a landscape-ish crop for the zoom row
        bw, bh = box[2] - box[0], box[3] - box[1]
        if bh > bw * 0.75:
            cy = (box[1] + box[3]) // 2
            nh = int(bw * 0.75)
            y0 = max(0, min(h - nh, cy - nh // 2))
            box = [box[0], y0, box[2], y0 + nh]
        zoom_note = f'contact bbox {bbox} + {pad}px pad -> crop {box}'
    else:
        box = [0, int(h * 0.55), w, h]
        zoom_note = 'no structured A-vs-B diff (contact shadow not in this frame) -> bottom strip'
    za = panel_img(a.crop(box), width, 'A zoom (contact region, 2x)', zoom_note)
    zb = panel_img(b.crop(box), width, 'B zoom (contact region, 2x)', f'{zoom_note} | same crop')
    row2 = Image.new('RGB', (width * 2 + gap, max(za.size[1], zb.size[1])), (18, 18, 20))
    row2.paste(za, (0, 0))
    row2.paste(zb, (width + gap, 0))

    out = Image.new('RGB', (row1.size[0], row1.size[1] + gap + row2.size[1]), (18, 18, 20))
    out.paste(row1, (0, 0))
    out.paste(row2, (0, row1.size[1] + gap))
    out_path = os.path.join(RAW, f'review_{preset}_AB.jpg')
    out.save(out_path, quality=86, optimize=True)
    return {'path': out_path, 'size': list(out.size), 'bytes': os.path.getsize(out_path),
            'zoom_box': list(box), 'contact_bbox': bbox}


def main():
    result = {'source': RAW, 'sample': {'unit': 'girl002a', 'outfit': 'skin02202'}, 'presets': {}, 'boards': {}}
    for p in PRESETS:
        a = os.path.join(RAW, f'A_{p}.png')
        b = os.path.join(RAW, f'B_{p}.png')
        a2 = os.path.join(RAW, f'A2_{p}.png')
        m = {
            'A_vs_B': metrics(a, b),
            'A_vs_A2': metrics(a, a2),
            'B_vs_A2': metrics(b, a2),
        }
        # Contact-region luminance: structured A-vs-B diff bbox (gray>=12, rows/cols>=8 px) padded by 16px.
        cb = contact_bbox(a, b)
        m['A_vs_B']['contact_bbox_thr12'] = cb
        m['A_vs_B']['contact_bbox_area_px'] = ((cb[2] - cb[0]) * (cb[3] - cb[1])) if cb else 0
        m['A_vs_B']['contact_bbox_method'] = ('adaptive dense-blob bbox: |gray diff|>=12, rows/cols >= max(8, 10% of peak), '
                                              'largest contiguous row band (gap<=4)')
        if cb:
            w, h = Image.open(a).size
            pad = 16
            box = (max(0, cb[0] - pad), max(0, cb[1] - pad), min(w, cb[2] + pad), min(h, cb[3] + pad))
            ra, rb, ra2 = region_stats(a, box, 'A'), region_stats(b, box, 'B'), region_stats(a2, box, 'A2')
            m['contact_region'] = {
                'note': 'crop box = structured A-vs-B contact bbox (|gray diff|>=12, rows/cols with >=8 px) padded by 16 px',
                'A': ra, 'B': rb, 'A2': ra2,
                'delta_luma_B_minus_A': round(rb['mean_luma'] - ra['mean_luma'], 3),
                'delta_luma_A2_minus_A': round(ra2['mean_luma'] - ra['mean_luma'], 3),
                'delta_luma_B_minus_A2': round(rb['mean_luma'] - ra2['mean_luma'], 3),
            }
        else:
            m['contact_region'] = {'note': 'no structured A-vs-B diff (shadow out of frame or not rendered)', 'box': None}
        result['presets'][p] = m
        result['boards'][p] = make_board(p, m)

    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
