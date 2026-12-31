"""UE skin v2f-default: metrics + review boards comparing default runs vs approved v2f B and -CBJQMainLightScale=1 vs v2f A."""
import argparse
import json
import math
import os
from collections import deque
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-ue-skin-v2f-default')
    ap.add_argument('--ref-dir', default=r'Evidence\quality\2026-12-31-ue-skin-v2f')
    return ap.parse_args()


ARGS = parse_args()
RAW = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
REF = ARGS.ref_dir if os.path.isabs(ARGS.ref_dir) else os.path.join(ROOT, ARGS.ref_dir)
PRESETS = ['full', 'half', 'face']
LABELS = {
    'refB': 'v2f B (approved: 6 dir lights x0.7)',
    'default': 'default (no -CBJQMainLightScale arg)',
    'refA': 'v2f A (legacy: 6 dir lights unchanged)',
    'override1': 'override -CBJQMainLightScale=1',
}
PRESET_CFG = {
    'full': {
        'face_skin': [722, 215, 750, 238],
        'body_skin': [630, 600, 700, 740],
        'outfit_control': [660, 300, 760, 420],
        'background': [120, 120, 420, 360],
        'zoom': {
            'face_skin': ([700, 170, 762, 248], 6.0, 'face skin'),
            'body_skin': ([620, 580, 710, 750], 3.0, 'body skin (thigh)'),
            'outfit_control': ([650, 280, 770, 440], 3.0, 'outfit ctrl'),
        },
    },
    'half': {
        'face_skin': [930, 310, 1005, 338],
        'body_skin': [800, 900, 875, 1060],
        'outfit_control': [840, 500, 1000, 640],
        'background': [120, 120, 420, 360],
        'zoom': {
            'face_skin': ([890, 230, 1050, 360], 3.0, 'face skin'),
            'body_skin': ([790, 870, 890, 1070], 3.0, 'body skin (thigh)'),
            'outfit_control': ([840, 490, 1010, 650], 3.0, 'outfit ctrl'),
        },
    },
    'face': {
        'face_skin': [895, 622, 992, 690],
        'body_skin': None,
        'outfit_control': [1040, 760, 1200, 900],
        'background': [120, 120, 420, 360],
        'zoom': {
            'face_skin': ([840, 560, 1030, 740], 3.0, 'face skin'),
            'outfit_control': ([1020, 740, 1220, 910], 2.0, 'outfit ctrl'),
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


def structured_bbox(p, q, thr=25, min_count=8):
    a = np.asarray(Image.open(p).convert('L'), dtype=np.int16)
    b = np.asarray(Image.open(q).convert('L'), dtype=np.int16)
    mask = np.abs(a - b) >= thr
    rows = mask.sum(axis=1)
    cols = mask.sum(axis=0)
    r = np.where(rows >= min_count)[0]
    c = np.where(cols >= min_count)[0]
    if len(r) < 12 or len(c) < 12:
        return None, {'pixels_ge_thr': int(mask.sum()), 'qualifying_rows': int(len(r)), 'qualifying_cols': int(len(c))}
    return ([int(c[0]), int(r[0]), int(c[-1]) + 1, int(r[-1]) + 1],
            {'pixels_ge_thr': int(mask.sum()), 'qualifying_rows': int(len(r)), 'qualifying_cols': int(len(c))})


def region_stats(p, box):
    im = Image.open(p).convert('RGB').crop(box)
    st = ImageStat.Stat(im)
    g = np.asarray(im.convert('L'), dtype=np.float32)
    rgb = np.asarray(im, dtype=np.float32)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) * 0.5
    gy[1:-1, :] = (g[2:, :] - g[:-2, :]) * 0.5
    grad = np.sqrt(gx * gx + gy * gy)
    pad = np.pad(g, 1, mode='edge')
    blur = (pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:] +
            pad[1:-1, :-2] + pad[1:-1, 1:-1] + pad[1:-1, 2:] +
            pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]) / 9.0
    hp = g - blur
    cmax = rgb.max(axis=2)
    cmin = rgb.min(axis=2)
    sat = np.where(cmax > 1.0, (cmax - cmin) / np.maximum(cmax, 1.0), 0.0)
    return {
        'box': [int(v) for v in box],
        'mean_luma': round(float(g.mean()), 3),
        'std_luma': round(float(g.std()), 3),
        'p05_luma': round(float(np.percentile(g, 5)), 2),
        'p95_luma': round(float(np.percentile(g, 95)), 2),
        'p99_luma': round(float(np.percentile(g, 99)), 2),
        'max_luma': round(float(g.max()), 2),
        'luma_ge_250_pct': round(100.0 * float((g >= 250).sum()) / g.size, 3),
        'grad_mean_abs': round(float(grad.mean()), 4),
        'highpass_std': round(float(hp.std()), 4),
        'mean_r_minus_g': round(float(rgb[:, :, 0].mean() - rgb[:, :, 1].mean()), 3),
        'mean_g_minus_b': round(float(rgb[:, :, 1].mean() - rgb[:, :, 2].mean()), 3),
        'mean_saturation': round(float(sat.mean()), 4),
        'mean_rgb': [round(v, 3) for v in st.mean],
    }


def delta_stats(x, ref):
    return {
        'delta_luma': round(x['mean_luma'] - ref['mean_luma'], 3),
        'delta_std': round(x['std_luma'] - ref['std_luma'], 3),
        'delta_p05': round(x['p05_luma'] - ref['p05_luma'], 2),
        'delta_p95': round(x['p95_luma'] - ref['p95_luma'], 2),
        'delta_p99': round(x['p99_luma'] - ref['p99_luma'], 2),
        'delta_max_luma': round(x['max_luma'] - ref['max_luma'], 2),
        'delta_ge250_pct': round(x['luma_ge_250_pct'] - ref['luma_ge_250_pct'], 3),
        'delta_grad_mean_abs_pct': round(100.0 * (x['grad_mean_abs'] / ref['grad_mean_abs'] - 1.0), 2) if ref['grad_mean_abs'] else None,
        'delta_highpass_std_pct': round(100.0 * (x['highpass_std'] / ref['highpass_std'] - 1.0), 2) if ref['highpass_std'] else None,
        'delta_saturation': round(x['mean_saturation'] - ref['mean_saturation'], 4),
        'delta_r_minus_g': round(x['mean_r_minus_g'] - ref['mean_r_minus_g'], 3),
        'delta_g_minus_b': round(x['mean_g_minus_b'] - ref['mean_g_minus_b'], 3),
    }


def img_stats(p):
    w, h = Image.open(p).size
    return region_stats(p, (0, 0, w, h))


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


def row_for_pair(x_path, y_path, label_x, label_y, m, sub_cam):
    x = Image.open(x_path).convert('RGB')
    y = Image.open(y_path).convert('RGB')
    diff4 = Image.eval(ImageChops.difference(x, y), lambda v: min(255, v * 4))
    return hcat([
        panel_img(x, 960, label_x, sub_cam),
        panel_img(y, 960, label_y, sub_cam),
        panel_img(diff4, 960, 'B - A x4 (abs diff)',
                  f'MAE {m.get("mae")} | changed>4: {m.get("changed_gt4_pct")}% | changed>20: {m.get("changed_gt20_pct")}% | bbox {m.get("diff_bbox")}'),
    ])


def make_board(preset, m, cfg, cur_default, cur_override):
    ref_b = os.path.join(REF, f'B_{preset}.png')
    ref_a = os.path.join(REF, f'A_{preset}.png')
    sub_cam = f'{preset} | 1920x1080 | TSR 100% | pose t=0.8s | face clip dlg_stand01 | no UI'
    rows = [row_for_pair(ref_b, cur_default, LABELS['refB'], LABELS['default'], m['default_vs_refB'], sub_cam)]
    a = Image.open(ref_b).convert('RGB')
    b = Image.open(cur_default).convert('RGB')
    diff4 = Image.eval(ImageChops.difference(a, b), lambda v: min(255, v * 4))
    zooms = {}
    for key, (box, zscale, title) in cfg['zoom'].items():
        rows.append(hcat([
            crop_panel(a, box, zscale, 1000, f'v2f B {zscale:g}x {title}', f'box {box}'),
            crop_panel(b, box, zscale, 1000, f'default {zscale:g}x {title}', 'same crop'),
            crop_panel(diff4, box, zscale, 1000, f'default - v2f B x4 {zscale:g}x {title}', 'diff x4'),
        ]))
        zooms[key] = {'box': list(box), 'scale': zscale}
    if cur_override and os.path.exists(cur_override):
        rows.append(row_for_pair(ref_a, cur_override, LABELS['refA'], LABELS['override1'], m['override1_vs_refA'], sub_cam))
    W = max(r.size[0] for r in rows)
    H = sum(r.size[1] for r in rows) + 8 * (len(rows) - 1)
    out = Image.new('RGB', (W, H), (18, 18, 20))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.size[1] + 8
    out_path = os.path.join(RAW, f'review_{preset}_AB.jpg')
    out.save(out_path, quality=76, optimize=True)
    return {'path': out_path, 'size': list(out.size), 'bytes': os.path.getsize(out_path), 'zooms': zooms}


def main():
    result = {'out_dir': RAW, 'reference_dir': REF, 'presets': {}, 'boards': {}}
    for p in PRESETS:
        cfg = PRESET_CFG[p]
        ref_b = os.path.join(REF, f'B_{p}.png')
        ref_a = os.path.join(REF, f'A_{p}.png')
        cur_def = os.path.join(RAW, f'default_{p}.png')
        cur_ov = os.path.join(RAW, f'override1_{p}.png')
        x = {
            'default_vs_refB': metrics(ref_b, cur_def),
            'default_vs_refA': metrics(ref_a, cur_def),
            'default_vs_refB_thr25_bbox': structured_bbox(ref_b, cur_def, thr=25)[0],
            'default_vs_refB_thr25_stats': structured_bbox(ref_b, cur_def, thr=25)[1],
            'global': {
                'refA': img_stats(ref_a), 'refB': img_stats(ref_b), 'default': img_stats(cur_def),
                'default_vs_refB': delta_stats(img_stats(cur_def), img_stats(ref_b)),
                'default_vs_refA': delta_stats(img_stats(cur_def), img_stats(ref_a)),
            },
        }
        if os.path.exists(cur_ov):
            x['override1_vs_refA'] = metrics(ref_a, cur_ov)
            x['override1_vs_refB'] = metrics(ref_b, cur_ov)
            x['override1_vs_refA_thr25_bbox'] = structured_bbox(ref_a, cur_ov, thr=25)[0]
            x['override1_vs_refA_thr25_stats'] = structured_bbox(ref_a, cur_ov, thr=25)[1]
            x['global']['override1'] = img_stats(cur_ov)
            x['global']['override1_vs_refA'] = delta_stats(img_stats(cur_ov), img_stats(ref_a))
        bases = {
            'face_skin': 'face skin (cheek/mouth/chin, below bangs, away from eyes and side hair; face01 slots)',
            'body_skin': 'body skin (clean thigh skin; body00 slot; face framing has no visible bare body skin)',
            'outfit_control': 'outfit cloth/jacket/straps control region (lit by the same 6 dir lights -> scales with light scale)',
            'background': 'background wall/panel ROI top-left (MainBGPlane is Unlit -> expected unchanged under light scale)',
        }
        for rname in ('face_skin', 'body_skin', 'outfit_control', 'background'):
            box = cfg.get(rname)
            if not box:
                x[f'{rname}_region'] = {'box': None, 'box_basis': bases[rname], 'note': 'not visible without outfit/glove in this framing'}
                continue
            box = tuple(box)
            sa, sb, sde = region_stats(ref_a, box), region_stats(ref_b, box), region_stats(cur_def, box)
            r = {
                'box_basis': bases[rname], 'box': list(box),
                'refA': sa, 'refB': sb, 'default': sde,
                'default_vs_refB': delta_stats(sde, sb),
                'default_vs_refA': delta_stats(sde, sa),
                'diff_default_vs_refB': region_diff_stats(ref_b, cur_def, box),
                'diff_default_vs_refA': region_diff_stats(ref_a, cur_def, box),
            }
            if os.path.exists(cur_ov):
                sov = region_stats(cur_ov, box)
                r['override1'] = sov
                r['override1_vs_refA'] = delta_stats(sov, sa)
                r['override1_vs_refB'] = delta_stats(sov, sb)
                r['diff_override1_vs_refA'] = region_diff_stats(ref_a, cur_ov, box)
            x[f'{rname}_region'] = r
        result['presets'][p] = x
        result['boards'][p] = make_board(p, x, cfg, cur_def, cur_ov if os.path.exists(cur_ov) else None)
    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
