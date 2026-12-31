"""UE skin v2f: metrics (global + ROI luma/std/p05/p95/p99/max, luma>=250, R-G, saturation, background ROI, gated blocks) + compressed A|B review boards (evidence dir only, no docs/)."""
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
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-ue-skin-v2f')
    ap.add_argument('--light-scale', default='0.7')
    return ap.parse_args()


ARGS = parse_args()
RAW = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
PRESETS = ['full', 'half', 'face']
LABELS = {
    'A': 'A  sRGB-fixed baseline (no light switch, 6 dir lights unchanged)',
    'B': f'B  -CBJQMainLightScale={ARGS.light_scale} (all 6 directional lights x{ARGS.light_scale})',
    'A2': 'A2  restored (no light switch, same sRGB-fixed assets)',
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


def coherent_bbox(p, q, q_noise, block=24, thr=1.0, noise_thr=0.5):
    """Noise-aware localization: 24px block-mean signed gray diff (B-A) magnitude >= thr while the
    A-vs-A2 noise control block mean stays < noise_thr. Largest connected component of qualifying blocks."""
    a = np.asarray(Image.open(p).convert('L'), dtype=np.float32)
    b = np.asarray(Image.open(q).convert('L'), dtype=np.float32)
    n = np.asarray(Image.open(q_noise).convert('L'), dtype=np.float32)
    H, W = a.shape
    bh, bw = H // block, W // block
    mb = (b - a)[:bh * block, :bw * block].reshape(bh, block, bw, block).mean(axis=(1, 3))
    m0 = (n - a)[:bh * block, :bw * block].reshape(bh, block, bw, block).mean(axis=(1, 3))
    mask = (np.abs(mb) >= thr) & (np.abs(m0) < noise_thr)
    seen = np.zeros_like(mask, dtype=bool)
    comps = []
    for by in range(bh):
        for bx in range(bw):
            if not mask[by, bx] or seen[by, bx]:
                continue
            dq = deque([(by, bx)])
            seen[by, bx] = True
            cells = []
            while dq:
                cy, cx = dq.popleft()
                cells.append((cy, cx))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < bh and 0 <= nx < bw and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            dq.append((ny, nx))
            comps.append(cells)
    if not comps:
        return None, {'method': '24px block-mean signed gray diff', 'block': block, 'thr': thr, 'noise_thr': noise_thr,
                      'qualifying_blocks': 0, 'components': 0}
    comps.sort(key=lambda cs: -sum(abs(float(mb[cy, cx])) for cy, cx in cs))
    main = comps[0]
    extra = [c for cs in comps[1:] for c in cs]
    ys = [c[0] for c in main]
    xs = [c[1] for c in main]
    x0, y0, x1, y1 = min(xs) * block, min(ys) * block, (max(xs) + 1) * block, (max(ys) + 1) * block
    peak = max(main, key=lambda c: abs(float(mb[c[0], c[1]])))
    info = {
        'method': f'24px block-mean signed gray diff |B-A|>={thr} with |A2-A|<{noise_thr} noise gate, largest connected component, +16px pad',
        'block': block, 'thr': thr, 'noise_thr': noise_thr,
        'qualifying_blocks': int(mask.sum()), 'components': len(comps),
        'main_component_blocks': len(main), 'other_component_blocks': len(extra),
        'main_bbox_blocks_px': [int(x0), int(y0), int(x1), int(y1)],
        'peak_block_xy': [int(peak[1]) * block, int(peak[0]) * block],
        'peak_mean_signed_gray_diff': round(float(mb[peak[0], peak[1]]), 3),
        'main_block_list': sorted([[int(cx) * block, int(cy) * block, round(float(mb[cy, cx]), 3)] for cy, cx in main],
                                  key=lambda t: (t[1], t[0])),
        'other_block_list': sorted([[int(cx) * block, int(cy) * block, round(float(mb[cy, cx]), 3)] for cy, cx in extra],
                                   key=lambda t: (t[1], t[0])),
    }
    return [int(x0), int(y0), int(x1), int(y1)], info


def diff_counts(p, q, thr):
    a = np.asarray(Image.open(p).convert('L'), dtype=np.int16)
    b = np.asarray(Image.open(q).convert('L'), dtype=np.int16)
    return int((np.abs(a - b) >= thr).sum())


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
    # 3x3 box blur high-pass (luma minus local mean), edge-replicated pad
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
        'delta_grad_mean_abs': round(x['grad_mean_abs'] - ref['grad_mean_abs'], 4),
        'delta_grad_mean_abs_pct': round(100.0 * (x['grad_mean_abs'] / ref['grad_mean_abs'] - 1.0), 2) if ref['grad_mean_abs'] else None,
        'delta_highpass_std': round(x['highpass_std'] - ref['highpass_std'], 4),
        'delta_highpass_std_pct': round(100.0 * (x['highpass_std'] / ref['highpass_std'] - 1.0), 2) if ref['highpass_std'] else None,
        'delta_r_minus_g': round(x['mean_r_minus_g'] - ref['mean_r_minus_g'], 3),
        'delta_g_minus_b': round(x['mean_g_minus_b'] - ref['mean_g_minus_b'], 3),
        'delta_saturation': round(x['mean_saturation'] - ref['mean_saturation'], 4),
    }


def image_stats(p):
    return region_stats(p, (0, 0, Image.open(p).size[0], Image.open(p).size[1]))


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
        'changed_ge25_pct': round(100.0 * int((gray >= 25).sum()) / total, 3),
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

    zooms = {}
    for key, (box, zscale, title) in cfg['zoom'].items():
        rows.append(hcat([
            crop_panel(a, box, zscale, 1000, f'A {zscale:g}x {title}', f'box {box}'),
            crop_panel(b, box, zscale, 1000, f'B {zscale:g}x {title}', 'same crop'),
            crop_panel(diff4, box, zscale, 1000, f'B - A x4 {zscale:g}x {title}', 'diff x4'),
        ]))
        zooms[key] = {'box': list(box), 'scale': zscale}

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
        for tag, q in (('A_vs_B', b), ('A_vs_A2', a2), ('B_vs_A2', a2)):
            m[tag]['structured_bbox_thr25'] = structured_bbox(a if tag != 'B_vs_A2' else b, q, thr=25)[0]
        thr25_box, thr25_info = structured_bbox(a, b, thr=25)
        thr25_noise_box, thr25_noise_info = structured_bbox(a, a2, thr=25)
        m['A_vs_B']['thr25_stats'] = thr25_info
        m['A_vs_A2']['structured_bbox_thr25'] = thr25_noise_box
        m['A_vs_A2']['thr25_stats'] = thr25_noise_info
        for t in (8, 12, 20, 25):
            m['A_vs_B'][f'pixels_ge_{t}'] = diff_counts(a, b, t)
            m['A_vs_A2'][f'pixels_ge_{t}'] = diff_counts(a, a2, t)
        coal_box, coal_info = coherent_bbox(a, b, a2)
        m['A_vs_B']['coherent_skin_bbox'] = coal_box
        m['A_vs_B']['coherent_skin_info'] = coal_info
        bases = {
            'face_skin': 'face skin (cheek/mouth/chin, below bangs, away from eyes and side hair; face01 slots)',
            'body_skin': 'body skin (clean thigh skin; body00 slot; face framing has no visible bare body skin)',
            'outfit_control': 'outfit cloth/jacket/straps control region (outfit slots; expected untouched by skin/PPV? note: PPV affects whole frame including outfit)',
            'background': 'background wall/panel ROI top-left (no character; MainBGPlane is Unlit so it is NOT lit by the 6 directional lights: expected unchanged under light scale)',
        }
        ga, gb, ga2 = image_stats(a), image_stats(b), image_stats(a2)
        m['global'] = {
            'A': ga, 'B': gb, 'A2': ga2,
            'delta_B_minus_A': delta_stats(gb, ga),
            'delta_A2_minus_A': delta_stats(ga2, ga),
            'delta_B_minus_A2': delta_stats(gb, ga2),
            'diff_A_vs_B': region_diff_stats(a, b, (0, 0, ga['box'][2], ga['box'][3])),
            'diff_A_vs_A2': region_diff_stats(a, a2, (0, 0, ga['box'][2], ga['box'][3])),
        }
        for rname in ('face_skin', 'body_skin', 'outfit_control', 'background'):
            box = cfg.get(rname)
            if not box:
                m[f'{rname}_region'] = {'box': None, 'box_basis': bases[rname], 'note': 'not visible without outfit/glove in this framing'}
                continue
            box = tuple(box)
            ra, rb, ra2 = region_stats(a, box), region_stats(b, box), region_stats(a2, box)
            m[f'{rname}_region'] = {
                'box_basis': bases[rname],
                'A': ra, 'B': rb, 'A2': ra2,
                'delta_B_minus_A': delta_stats(rb, ra),
                'delta_A2_minus_A': delta_stats(ra2, ra),
                'delta_B_minus_A2': delta_stats(rb, ra2),
                'delta_luma_B_minus_A': round(rb['mean_luma'] - ra['mean_luma'], 3),
                'delta_luma_A2_minus_A': round(ra2['mean_luma'] - ra['mean_luma'], 3),
                'delta_luma_B_minus_A2': round(rb['mean_luma'] - ra2['mean_luma'], 3),
                'diff_A_vs_B': region_diff_stats(a, b, box),
                'diff_A_vs_A2': region_diff_stats(a, a2, box),
                'diff_B_vs_A2': region_diff_stats(b, a2, box),
            }
        m['coherent_skin_localization'] = {
            'box_px': coal_box, 'basis': '24px block-mean signed gray diff |B-A|>=1.0 with |A2-A|<0.5 noise gate, main component +16px pad',
        }
        result['presets'][p] = m
        result['boards'][p] = make_board(p, m, cfg)

    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
