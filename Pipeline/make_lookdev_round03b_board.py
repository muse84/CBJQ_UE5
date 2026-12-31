"""Lookdev round 03b (leather vs cloth): metrics + compressed A|B review boards (evidence dir only, no docs/)."""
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
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-round03b-leather')
    ap.add_argument('--b-roughness', default='0.38')
    return ap.parse_args()


ARGS = parse_args()
RAW = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
PRESETS = ['full', 'half']
LABELS = {
    'A': 'A  baseline (leather Roughness 0.52)',
    'B': f'B  -CBJQMainOutfitLeatherRoughness={ARGS.b_roughness} (leather MID Roughness)',
    'A2': 'A2  restored (no leather switch)',
}
# Cloth control boxes (x0, y0, x1, y1) in 1920x1080 pixels, chosen from the gridded A frames:
# torso jacket / overskirt cloth panels (body01/body02 cloth slots), clear of the leather change region:
# - full: lilac jacket hem panel left of the dark overskirt [625,405,715,465]
# - half: dark overskirt cloth panel left of the hip pouch [965,505,1035,615]
PRESET_CFG = {
    'full': {'cloth_box': [625, 405, 715, 465]},
    'half': {'cloth_box': [965, 505, 1035, 615]},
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
    """Strict |gray diff| >= thr structured bbox (rows/cols with >= min_count px, >= 12 rows & cols).
    For round 03b the roughness change is a subtle sheen shift, so this is recorded for reference only."""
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


def coherent_leather_bbox(p, q, q_noise, block=24, thr=0.6, noise_thr=0.35):
    """Noise-aware localization of the leather change: per block-mean signed gray diff (B-A) >= thr in magnitude
    while the A-vs-A2 run-to-run noise control block mean stays < noise_thr. TSR speckle averages out per block,
    a coherent sheen shift on the leather slots does not. Returns the largest connected component of qualifying blocks."""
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
        return None, {'method': 'block-mean signed gray diff', 'block': block, 'thr': thr, 'noise_thr': noise_thr,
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
    l = ImageStat.Stat(im.convert('L')).mean[0]
    return {'box': [int(v) for v in box], 'mean_luma': round(l, 3),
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


def crop_panel(im, box, scale, label, sub):
    """Exact integer zoom crop (LANCZOS upscale) with a title bar above."""
    c = im.crop(box)
    c = c.resize((max(1, round(c.size[0] * scale)), max(1, round(c.size[1] * scale))), Image.LANCZOS)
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


def make_board(preset, m, cfg, leather_box, cloth_box):
    a_path = os.path.join(RAW, f'A_{preset}.png')
    b_path = os.path.join(RAW, f'B_{preset}.png')
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')
    ab = m['A_vs_B']
    diff = ImageChops.difference(a, b)
    diff4 = Image.eval(diff, lambda v: min(255, v * 4))
    sub_cam = '1920x1080 native | TSR 100% | pose t=0.8s | no UI'
    width = 960
    pa = panel_img(a, width, LABELS['A'], f'{preset} | {sub_cam}')
    pb = panel_img(b, width, LABELS['B'], f'{preset} | same camera / pose / exposure')
    pd = panel_img(diff4, width, 'B - A  x4 (abs diff)',
                   f'MAE {ab.get("mae")} | changed>4: {ab.get("changed_gt4_pct")}% | changed>20: {ab.get("changed_gt20_pct")}% | bbox {ab.get("diff_bbox")}')
    row1 = hcat([pa, pb, pd])

    # Row 2: leather change region (coherent block-mean diff box), 2x zoom.
    lbasis = m['leather_region']['box_basis']
    za = crop_panel(a, leather_box, 2.0, 'A 2x leather', 'leather diff box +16px')
    zb = crop_panel(b, leather_box, 2.0, 'B 2x leather', 'same crop')
    zd = crop_panel(diff4, leather_box, 2.0, 'B - A x4 2x', 'diff x4')
    row2 = hcat([za, zb, zd])

    # Row 3: cloth control region (torso cloth slots body01/body02), 2x zoom, A | B.
    oa = crop_panel(a, cloth_box, 2.0, 'A 2x cloth ctrl', 'cloth control box')
    ob = crop_panel(b, cloth_box, 2.0, 'B 2x cloth ctrl', 'same crop')
    row3 = hcat([oa, ob])

    W = max(row1.size[0], row2.size[0], row3.size[0])
    H = row1.size[1] + 8 + row2.size[1] + 8 + row3.size[1]
    out = Image.new('RGB', (W, H), (18, 18, 20))
    out.paste(row1, (0, 0))
    out.paste(row2, (0, row1.size[1] + 8))
    out.paste(row3, (0, row1.size[1] + 8 + row2.size[1] + 8))
    out_path = os.path.join(RAW, f'review_{preset}_AB.jpg')
    out.save(out_path, quality=86, optimize=True)
    return {'path': out_path, 'size': list(out.size), 'bytes': os.path.getsize(out_path),
            'leather_zoom_box': list(leather_box), 'leather_zoom_basis': lbasis,
            'cloth_zoom_box': list(cloth_box)}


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
        # Strict |gray|>=25 diff box: recorded for reference; for this subtle sheen change it has no structured bbox
        # (TSR run-to-run noise in A vs A2 reaches the same pixel magnitudes), so localization uses the noise-gated
        # coherent block-mean diff below.
        thr25_box, thr25_info = structured_bbox(a, b, thr=25)
        thr25_noise_box, thr25_noise_info = structured_bbox(a, a2, thr=25)
        m['A_vs_B']['structured_bbox_thr25_leather'] = thr25_box
        m['A_vs_B']['thr25_stats'] = thr25_info
        m['A_vs_A2']['structured_bbox_thr25'] = thr25_noise_box
        m['A_vs_A2']['thr25_stats'] = thr25_noise_info
        for t in (8, 12, 20, 25):
            m['A_vs_B'][f'pixels_ge_{t}'] = diff_counts(a, b, t)
            m['A_vs_A2'][f'pixels_ge_{t}'] = diff_counts(a, a2, t)
        coal_box, coal_info = coherent_leather_bbox(a, b, a2)
        m['A_vs_B']['coherent_leather_bbox'] = coal_box
        m['A_vs_B']['coherent_leather_info'] = coal_info
        w, h = Image.open(a).size
        pad = 16
        if coal_box:
            lbox = (max(0, coal_box[0] - pad), max(0, coal_box[1] - pad),
                    min(w, coal_box[2] + pad), min(h, coal_box[3] + pad))
            lbasis = ('coherent diff box: 24px blocks with |mean gray(B-A)|>=0.6 and |mean gray(A2-A)|<0.35 '
                      '(TSR noise gate), main connected component, +16px pad')
        else:
            lbox = (0, 0, w, h)
            lbasis = 'fallback full frame (no coherent diff block found)'
        cbox = tuple(cfg['cloth_box'])
        l_a, l_b, l_a2 = region_stats(a, lbox), region_stats(b, lbox), region_stats(a2, lbox)
        c_a, c_b, c_a2 = region_stats(a, cbox), region_stats(b, cbox), region_stats(a2, cbox)
        m['leather_region'] = {
            'box_basis': lbasis,
            'box_px': list(lbox),
            'note': ('leather change region localized automatically from the B-A difference (no garment-part guessing); '
                     'strict |gray|>=25 structured bbox was empty because the sheen change is diffuse (see thr25_stats)'),
            'A': l_a, 'B': l_b, 'A2': l_a2,
            'delta_luma_B_minus_A': round(l_b['mean_luma'] - l_a['mean_luma'], 3),
            'delta_luma_A2_minus_A': round(l_a2['mean_luma'] - l_a['mean_luma'], 3),
            'delta_luma_B_minus_A2': round(l_b['mean_luma'] - l_a2['mean_luma'], 3),
            'diff_A_vs_B': region_diff_stats(a, b, lbox),
            'diff_A_vs_A2': region_diff_stats(a, a2, lbox),
            'diff_B_vs_A2': region_diff_stats(b, a2, lbox),
        }
        m['cloth_control_region'] = {
            'note': ('cloth control region = torso cloth panels (body01/body02 slots: jacket hem / overskirt, '
                     'chosen from the gridded A frames), clear of the leather change region; the leather switch must not change it'),
            'A': c_a, 'B': c_b, 'A2': c_a2,
            'delta_luma_B_minus_A': round(c_b['mean_luma'] - c_a['mean_luma'], 3),
            'delta_luma_A2_minus_A': round(c_a2['mean_luma'] - c_a['mean_luma'], 3),
            'delta_luma_B_minus_A2': round(c_b['mean_luma'] - c_a2['mean_luma'], 3),
            'diff_A_vs_B': region_diff_stats(a, b, cbox),
            'diff_A_vs_A2': region_diff_stats(a, a2, cbox),
            'diff_B_vs_A2': region_diff_stats(b, a2, cbox),
        }
        result['presets'][p] = m
        result['boards'][p] = make_board(p, m, cfg, lbox, cbox)

    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
