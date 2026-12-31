"""Lookdev round 07 (environment light / SkyLight): metrics + compressed A|B review boards (evidence dir only, no docs/)."""
import argparse
import json
import math
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-round07-envlight')
    ap.add_argument('--b-env', default='1')
    return ap.parse_args()


ARGS = parse_args()
RAW = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
PRESETS = ['full', 'half', 'face']
LABELS = {
    'A': 'A  baseline (no SkyLight in L_Main)',
    'B': f'B  -CBJQMainEnvLight={ARGS.b_env} (runtime Movable SkyLight, SLS_CapturedScene)',
    'A2': 'A2  restored (no env switch)',
}
# ROI boxes (x0, y0, x1, y1) in 1920x1080 px, reused verbatim from round 03/04/05c gridded A frames (same cameras):
# face = cheek/mouth/chin skin; hair = top/side hair mass + bangs; eye = both eyes (dlg_stand01 open);
# skin = clean thigh skin (full/half); outfit = cloth/jacket/straps; metal = weapon slot region (hidden in face preset).
PRESET_CFG = {
    'full': {
        'regions': {
            'face': [722, 215, 750, 238],
            'hair': [680, 120, 800, 214],
            'eye': [710, 216, 764, 242],
            'skin': [630, 620, 740, 760],
            'outfit': [660, 300, 760, 420],
            'metal': [495, 95, 650, 290],
        },
        'zooms': {
            'face': ([690, 160, 770, 255], 4.0, 'face'),
            'hair': ([660, 100, 820, 230], 2.5, 'hair'),
            'outfit': ([640, 250, 780, 450], 2.5, 'outfit'),
            'metal': ([495, 95, 650, 290], 2.0, 'metal / weapon'),
        },
    },
    'half': {
        'regions': {
            'face': [930, 310, 1005, 338],
            'hair': [875, 170, 1060, 285],
            'eye': [905, 285, 1020, 325],
            'skin': [800, 900, 875, 1060],
            'outfit': [840, 500, 1000, 640],
            'metal': [640, 130, 840, 430],
        },
        'zooms': {
            'face': ([880, 230, 1050, 360], 3.0, 'face'),
            'hair': ([860, 150, 1080, 300], 2.0, 'hair'),
            'outfit': ([840, 490, 1010, 650], 2.5, 'outfit'),
            'metal': ([640, 130, 840, 430], 2.0, 'metal / weapon'),
        },
    },
    'face': {
        'regions': {
            'face': [895, 622, 992, 690],
            'hair': [745, 300, 1195, 555],
            'eye': [870, 560, 1075, 625],
            'skin': None,
            'outfit': [1040, 760, 1200, 900],
            'metal': None,
        },
        'zooms': {
            'face': ([840, 560, 1030, 740], 2.5, 'face'),
            'hair': ([745, 300, 1195, 555], 1.5, 'hair'),
            'outfit': ([1020, 740, 1220, 910], 2.0, 'outfit'),
        },
    },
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
    sa = ImageStat.Stat(a.convert('L')).mean[0]
    sb = ImageStat.Stat(b.convert('L')).mean[0]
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


def diff_counts(p, q, thr):
    a = np.asarray(Image.open(p).convert('L'), dtype=np.int16)
    b = np.asarray(Image.open(q).convert('L'), dtype=np.int16)
    return int((np.abs(a - b) >= thr).sum())


def region_stats(p, box):
    im = Image.open(p).convert('RGB').crop(box)
    st = ImageStat.Stat(im)
    arr = np.asarray(im.convert('L'), dtype=np.float32)
    l = float(arr.mean())
    return {'box': [int(v) for v in box], 'mean_luma': round(l, 3),
            'luma_p05': round(float(np.percentile(arr, 5)), 3), 'luma_p50': round(float(np.percentile(arr, 50)), 3),
            'luma_p95': round(float(np.percentile(arr, 95)), 3), 'luma_std': round(float(arr.std()), 3),
            'mean_rgb': [round(v, 3) for v in st.mean]}


def region_diff_stats(p, q, box):
    a = Image.open(p).convert('RGB').crop(box)
    b = Image.open(q).convert('RGB').crop(box)
    diff = ImageChops.difference(a, b)
    st = ImageStat.Stat(diff)
    gray = np.asarray(diff.convert('L'), dtype=np.int16)
    total = gray.size
    return {
        'mae': round(sum(st.mean) / 3.0, 4),
        'mean_signed_gray': round(float(np.asarray(b.convert('L'), dtype=np.float32).mean()
                                         - np.asarray(a.convert('L'), dtype=np.float32).mean()), 3),
        'max_abs_gray': int(gray.max()),
        'changed_gt4_pct': round(100.0 * int((gray > 4).sum()) / total, 3),
        'changed_gt20_pct': round(100.0 * int((gray > 20).sum()) / total, 3),
    }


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


def crop_panel(im, box, scale, max_w, label, sub):
    c = im.crop(box)
    s = min(scale, max_w / max(1, c.size[0]))
    c = c.resize((max(1, round(c.size[0] * s)), max(1, round(c.size[1] * s))), Image.LANCZOS)
    bar = 44
    out = Image.new('RGB', (c.size[0] + 8, c.size[1] + bar), (18, 18, 20))
    out.paste(c, (4, bar))
    d = ImageDraw.Draw(out)
    d.text((8, 4), label, fill=(240, 240, 240), font=font(19))
    d.text((8, 25), sub, fill=(170, 170, 170), font=font(13))
    return out


def hcat(panels, gap=8):
    w = sum(p.size[0] for p in panels) + gap * (len(panels) - 1)
    h = max(p.size[1] for p in panels)
    out = Image.new('RGB', (w, h), (18, 18, 20))
    x = 0
    for p in panels:
        out.paste(p, (x, 0))
        x += p.size[0] + gap
    return out


def make_board(preset, m, cfg):
    a_path = os.path.join(RAW, f'A_{preset}.png')
    b_path = os.path.join(RAW, f'B_{preset}.png')
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')
    ab = m['A_vs_B']
    diff = ImageChops.difference(a, b)
    diff4 = Image.eval(diff, lambda v: min(255, v * 4))
    sub_cam = '1920x1080 | TSR 100% | pose t=0.8s | face clip dlg_stand01 | no UI'
    width = 960
    pa = panel_img(a, width, LABELS['A'], f'{preset} | {sub_cam}')
    pb = panel_img(b, width, LABELS['B'], f'{preset} | same camera / pose / exposure')
    pd = panel_img(diff4, width, 'B - A  x4 (abs diff)',
                   f'MAE {ab.get("mae")} | changed>4: {ab.get("changed_gt4_pct")}% | changed>20: {ab.get("changed_gt20_pct")}% | bbox {ab.get("diff_bbox")}')
    rows = [hcat([pa, pb, pd])]

    def zoom_row(box, zscale, title):
        return hcat([
            crop_panel(a, box, zscale, 1000, f'A {zscale:g}x {title}', f'box {box}'),
            crop_panel(b, box, zscale, 1000, f'B {zscale:g}x {title}', 'same crop'),
            crop_panel(diff4, box, zscale, 1000, f'B - A x4 {zscale:g}x {title}', 'diff x4'),
        ])

    for name, (box, zscale, title) in cfg['zooms'].items():
        rows.append(zoom_row(box, zscale, title))

    W = max(r.size[0] for r in rows)
    H = sum(r.size[1] for r in rows) + 8 * (len(rows) - 1)
    out = Image.new('RGB', (W, H), (18, 18, 20))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.size[1] + 8
    out_path = os.path.join(RAW, f'review_{preset}_AB.jpg')
    out.save(out_path, quality=78, optimize=True)
    return {'path': out_path, 'size': list(out.size), 'bytes': os.path.getsize(out_path),
            'zoom_boxes': {k: list(v[0]) for k, v in cfg['zooms'].items()}}


def main():
    result = {'source': RAW, 'presets': {}, 'boards': {}}
    for p in PRESETS:
        cfg = PRESET_CFG[p]
        a = os.path.join(RAW, f'A_{p}.png')
        b = os.path.join(RAW, f'B_{p}.png')
        a2 = os.path.join(RAW, f'A2_{p}.png')
        m = {
            'A_vs_B': metrics(a, b),
            'A_vs_A2': metrics(a, a2),
            'B_vs_A2': metrics(b, a2),
        }
        for t in (8, 12, 20, 25):
            m['A_vs_B'][f'pixels_ge_{t}'] = diff_counts(a, b, t)
            m['A_vs_A2'][f'pixels_ge_{t}'] = diff_counts(a, a2, t)
            m['B_vs_A2'][f'pixels_ge_{t}'] = diff_counts(b, a2, t)
        regions = {}
        for rname, box in cfg['regions'].items():
            if box is None:
                regions[rname] = None
                continue
            ra, rb, ra2 = region_stats(a, box), region_stats(b, box), region_stats(a2, box)
            regions[rname] = {
                'box': box,
                'A': ra, 'B': rb, 'A2': ra2,
                'delta_luma_B_minus_A': round(rb['mean_luma'] - ra['mean_luma'], 3),
                'delta_luma_A2_minus_A': round(ra2['mean_luma'] - ra['mean_luma'], 3),
                'delta_luma_B_minus_A2': round(rb['mean_luma'] - ra2['mean_luma'], 3),
                'delta_p05_B_minus_A': round(rb['luma_p05'] - ra['luma_p05'], 3),
                'delta_p95_B_minus_A': round(rb['luma_p95'] - ra['luma_p95'], 3),
                'delta_std_B_minus_A': round(rb['luma_std'] - ra['luma_std'], 3),
                'diff_A_vs_B': region_diff_stats(a, b, box),
                'diff_A_vs_A2': region_diff_stats(a, a2, box),
                'diff_B_vs_A2': region_diff_stats(b, a2, box),
            }
        m['regions'] = regions
        result['presets'][p] = m
        result['boards'][p] = make_board(p, m, cfg)

    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
