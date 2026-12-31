"""Lookdev round 03 (outfit & equipment): metrics + compressed A|B review boards (evidence dir only, no docs/)."""
import json
import math
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'
RAW = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round03-outfit')
PRESETS = ['full', 'half']
LABELS = {
    'A': 'A  baseline (no outfit switch)',
    'B': 'B  -CBJQMainOutfitWeaponMetallic=0.9 (weapon MID Metallic)',
    'A2': 'A2  restored (no outfit switch)',
}
# Outfit/equipment crop boxes (x0, y0, x1, y1) in 1920x1080 pixels, from visual inspection of A_full/A_half:
# - outfit_control_box: torso + skirt/shorts + thigh straps (cloth body01/body02 + leather part01/part01_2 slots);
#   control region, the round-03 switch must NOT change it.
# - weapon_fallback_box: hand-held weapon (equipment slot wp04a_a001a_inst) shown when no structured diff is found.
PRESET_CFG = {
    'full': {'outfit_box': [625, 235, 905, 745], 'weapon_fallback': [495, 95, 650, 290]},
    'half': {'outfit_box': [770, 315, 1225, 905], 'weapon_fallback': [640, 130, 840, 430]},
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


def structured_bbox(p, q, thr=12, min_count=8):
    """Bounding box of the structured diff (gray >= thr), ignoring scattered TSR noise:
    only rows/cols with at least min_count changed pixels count; requires >= 12 qualifying rows and cols."""
    a = np.asarray(Image.open(p).convert('L'), dtype=np.int16)
    b = np.asarray(Image.open(q).convert('L'), dtype=np.int16)
    mask = np.abs(a - b) >= thr
    rows = mask.sum(axis=1)
    cols = mask.sum(axis=0)
    r = np.where(rows >= min_count)[0]
    c = np.where(cols >= min_count)[0]
    if len(r) < 12 or len(c) < 12:
        return None
    return [int(c[0]), int(r[0]), int(c[-1]) + 1, int(r[-1]) + 1]


def region_stats(p, box):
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


def make_board(preset, m, cfg):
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

    # Row 2: weapon / equipment region (structured A-vs-B diff bbox padded, else visual fallback box), 2x zoom.
    w, h = a.size
    sb = m['A_vs_B'].get('structured_bbox_thr25_weapon')
    if sb:
        pad = 28
        wbox = [max(0, sb[0] - pad), max(0, sb[1] - pad), min(w, sb[2] + pad), min(h, sb[3] + pad)]
        wbasis = f'weapon diff bbox (|gray|>=25) {sb} + {pad}px pad'
    else:
        wbox = cfg['weapon_fallback']
        wbasis = 'fallback visual crop (no structured diff)'
    m['weapon_region']['zoom_box'] = wbox
    za = crop_panel(a, wbox, 2.0, 'A 2x weapon/equipment', wbasis)
    zb = crop_panel(b, wbox, 2.0, 'B 2x weapon/equipment', f'{wbasis} | same crop')
    zd = crop_panel(diff4, wbox, 2.0, 'B - A x4 2x', 'difference amplified x4')
    row2 = hcat([za, zb, zd])

    # Row 3: outfit control region (torso cloth + leather), 2x zoom, A | B.
    obox = cfg['outfit_box']
    oa = crop_panel(a, obox, 2.0, 'A 2x outfit control (cloth+leather)', f'control box {obox} (visual)')
    ob = crop_panel(b, obox, 2.0, 'B 2x outfit control (cloth+leather)', f'control box {obox} | same crop')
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
            'weapon_zoom_box': wbox, 'weapon_zoom_basis': wbasis, 'outfit_zoom_box': obox,
            'structured_bbox_thr12': m['A_vs_B'].get('structured_bbox_thr12'), 'weapon_bbox_thr25': sb}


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
        sb = structured_bbox(a, b, thr=12)
        wb = structured_bbox(a, b, thr=25)
        m['A_vs_B']['structured_bbox_thr12'] = sb
        m['A_vs_B']['structured_bbox_thr12_area_px'] = ((sb[2] - sb[0]) * (sb[3] - sb[1])) if sb else 0
        m['A_vs_B']['structured_bbox_thr25_weapon'] = wb
        m['A_vs_B']['structured_bbox_thr25_area_px'] = ((wb[2] - wb[0]) * (wb[3] - wb[1])) if wb else 0
        w, h = Image.open(a).size
        if wb:
            pad = 16
            wbox = (max(0, wb[0] - pad), max(0, wb[1] - pad), min(w, wb[2] + pad), min(h, wb[3] + pad))
            wbasis = 'crop box = weapon diff bbox (|gray diff|>=25, rows/cols with >=8 px; strong change isolates the weapon from TSR noise) padded by 16 px'
        else:
            wbox = tuple(cfg['weapon_fallback'])
            wbasis = 'fallback visual crop of the hand-held weapon (no structured A-vs-B diff found)'
        obox = tuple(cfg['outfit_box'])
        ra, rb, ra2 = region_stats(a, wbox), region_stats(b, wbox), region_stats(a2, wbox)
        oa, ob, oa2 = region_stats(a, obox), region_stats(b, obox), region_stats(a2, obox)
        m['weapon_region'] = {
            'note': wbasis, 'A': ra, 'B': rb, 'A2': ra2,
            'delta_luma_B_minus_A': round(rb['mean_luma'] - ra['mean_luma'], 3),
            'delta_luma_A2_minus_A': round(ra2['mean_luma'] - ra['mean_luma'], 3),
            'delta_luma_B_minus_A2': round(rb['mean_luma'] - ra2['mean_luma'], 3),
        }
        m['outfit_control_region'] = {
            'note': 'control crop box (torso cloth + leather) chosen by visual inspection of the 1920x1080 frame; the weapon switch must not change it',
            'A': oa, 'B': ob, 'A2': oa2,
            'delta_luma_B_minus_A': round(ob['mean_luma'] - oa['mean_luma'], 3),
            'delta_luma_A2_minus_A': round(oa2['mean_luma'] - oa['mean_luma'], 3),
            'delta_luma_B_minus_A2': round(ob['mean_luma'] - oa2['mean_luma'], 3),
        }
        result['presets'][p] = m
        result['boards'][p] = make_board(p, m, cfg)

    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
