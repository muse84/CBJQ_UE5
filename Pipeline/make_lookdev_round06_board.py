"""Lookdev round 06 (TSR 100 -> 67): frame-time summary + visual metrics + compressed A|B review boards (no docs/).

- metrics.json: full/face A_vs_B MAE/PSNR/changed>4/changed>20; repeat consistency (A_full_1..3, B_full_1..3);
  sharpness/detail proxies (luma mean |gradient| and Laplacian RMS) whole image + ROIs, B/A ratio;
  frame-time summary per phase (3 runs each): avg/p50/p95/p99/min/max/fps mean/stdev and speedup.
- review_full_AB.jpg / review_face_AB.jpg: A | B | B-A x4 + zoom crops (hair/eyes/edges/lines), Pillow compressed.
"""
import argparse
import io
import json
import math
import os
import re
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'
PRESETS = ['full', 'face']
RUNS = {
    'full': {'A': ['A_full_1', 'A_full_2', 'A_full_3'], 'B': ['B_full_1', 'B_full_2', 'B_full_3']},
    'face': {'A': ['A_face_1'], 'B': ['B_face_1']},
}
# ROI boxes (x0, y0, x1, y1) in 1920x1080 output pixels; face box/zoom inherited from round 05c gridded frames
# (face_skin [895,622,992,690] and zoom [840,560,1030,740] confirmed the face/eye framing).
PRESET_CFG = {
    'full': {
        'zooms': [
            ('head', [640, 110, 800, 270], 5.0, 'head (hair/eyes)'),
            ('outfit', [650, 280, 770, 440], 3.0, 'outfit edges/straps'),
            ('bg_lines', [900, 60, 1200, 220], 3.0, 'background thin lines'),
            ('boots', [560, 790, 820, 960], 3.0, 'boot / floor edge'),
        ],
        'sharp_rois': {
            'whole': None,
            'head': [640, 110, 800, 270],
            'outfit': [650, 280, 770, 440],
            'bg_lines': [900, 60, 1200, 220],
            'boots': [560, 790, 820, 960],
        },
    },
    'face': {
        'zooms': [
            ('eye', [820, 520, 1040, 700], 4.0, 'eyes / bangs edge'),
            ('hair', [620, 250, 1060, 600], 2.0, 'hair strands / bangs'),
            ('outfit', [1020, 740, 1220, 910], 2.0, 'outfit control'),
            ('bg_lines', [700, 50, 1120, 230], 2.0, 'background thin lines'),
        ],
        'sharp_rois': {
            'whole': None,
            'eye': [820, 520, 1040, 700],
            'hair': [620, 250, 1060, 600],
            'face_skin': [840, 560, 1030, 740],
            'outfit': [1020, 740, 1220, 910],
            'bg_lines': [700, 50, 1120, 230],
        },
    },
}


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-round06-perf')
    ap.add_argument('--jpeg-quality', type=int, default=46)
    return ap.parse_args()


ARGS = parse_args()
RAW = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)


def font(size):
    for f in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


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
    return {
        'size': list(a.size), 'mae': round(mae, 4), 'psnr_db': round(psnr, 2),
        'changed_gt4_pct': round(100.0 * changed / total, 3),
        'changed_gt20_pct': round(100.0 * changed20 / total, 3),
        'diff_bbox': list(bbox) if bbox else None,
        'mean_luma_a': round(sa, 3), 'mean_luma_b': round(sb, 3), 'mean_luma_delta': round(sb - sa, 3),
    }


def sharpness(path, box=None):
    im = Image.open(path).convert('L')
    if box:
        im = im.crop(box)
    L = np.asarray(im, dtype=np.float32)
    if L.shape[0] < 3 or L.shape[1] < 3:
        return {'error': 'roi too small'}
    gx = np.abs(np.diff(L, axis=1)).mean()
    gy = np.abs(np.diff(L, axis=0)).mean()
    grad = float((gx + gy) / 2.0)
    lap = 4.0 * L[1:-1, 1:-1] - L[:-2, 1:-1] - L[2:, 1:-1] - L[1:-1, :-2] - L[1:-1, 2:]
    lap_rms = float(np.sqrt((lap * lap).mean()))
    return {'grad_mean_abs': round(grad, 4), 'laplacian_rms': round(lap_rms, 4),
            'roi': list(box) if box else 'whole'}


def sharpness_compare(a_path, b_path, rois):
    out = {}
    for name, box in rois.items():
        sa = sharpness(a_path, box)
        sb = sharpness(b_path, box)
        def ratio(k):
            return round(sb[k] / sa[k], 4) if sa.get(k) else None
        out[name] = {
            'box': box if box else 'whole', 'A': sa, 'B': sb,
            'ratio_B_over_A': {'grad_mean_abs': ratio('grad_mean_abs'), 'laplacian_rms': ratio('laplacian_rms')},
        }
    return out


def parse_perf(name):
    path = os.path.join(RAW, f'{name}.log')
    if not os.path.exists(path):
        return None
    with io.open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if 'CBJQ_MAIN perf ' in line:
                s = line.split('CBJQ_MAIN perf ', 1)[1].strip()
                d = {'raw': s}
                for tok in s.split():
                    if '=' not in tok:
                        continue
                    k, v = tok.split('=', 1)
                    if re.fullmatch(r'-?\d+', v):
                        d[k] = int(v)
                    else:
                        try:
                            d[k] = float(v)
                        except ValueError:
                            d[k] = v
                return d
    return None


def stats(vals):
    n = len(vals)
    if n == 0:
        return None
    mean = sum(vals) / n
    var = sum((x - mean) ** 2 for x in vals) / (n - 1) if n > 1 else 0.0
    return {'n': n, 'mean': round(mean, 3), 'stdev': round(math.sqrt(var), 3),
            'min': round(min(vals), 3), 'max': round(max(vals), 3)}


def summarize_perf(perf_by_run):
    keys = ['frames', 'avg_ms', 'p50_ms', 'p95_ms', 'p99_ms', 'min_ms', 'max_ms', 'fps']
    out = {'runs': {}}
    for k in keys:
        vals = [perf_by_run[n][k] for n in perf_by_run if perf_by_run.get(n) and k in perf_by_run[n]]
        out[k] = stats(vals)
    return out


def build_perf(shots):
    shot_by_name = {s['name']: s for s in shots}
    perf = {n: parse_perf(n) for n in shot_by_name}
    res = {'source': RAW, 'metric': 'wall-clock tick-to-tick interval sampled in ACBJQMainMenuGameMode::Tick from wall 3.0s to shot (ShotDelay=8s); nearest-rank percentiles; fps=1000/avg', 'runs': {}}
    for n in shot_by_name:
        s = shot_by_name[n]
        p = dict(perf[n]) if perf.get(n) else None
        res['runs'][n] = {
            'phase': s.get('phase'), 'preset': s.get('preset'), 'screenpct': s.get('screenpct'),
            'exit': s.get('exit'), 'timedOut': s.get('timedOut'), 'wallSeconds': s.get('wallSeconds'),
            'attempts': s.get('attempts'), 'retryNote': s.get('retryNote'), 'perf': p,
        }
    res['groups'] = {}
    for preset, phases in RUNS.items():
        if not all(all(os.path.exists(os.path.join(RAW, n + '.png')) for n in names) for names in phases.values()):
            continue
        g = {}
        for ph, names in phases.items():
            g[ph] = summarize_perf({n: perf.get(n) for n in names if perf.get(n)})
        if 'A' in g and 'B' in g and g['A'].get('avg_ms') and g['B'].get('avg_ms'):
            a_avg = g['A']['avg_ms']['mean']
            b_avg = g['B']['avg_ms']['mean']
            a_p95 = g['A']['p95_ms']['mean']
            b_p95 = g['B']['p95_ms']['mean']
            a_fps = g['A']['fps']['mean']
            b_fps = g['B']['fps']['mean']
            g['comparison'] = {
                'avg_ms_speedup_A_over_B': round(a_avg / b_avg, 3) if b_avg else None,
                'avg_ms_reduction_pct': round(100.0 * (a_avg - b_avg) / a_avg, 2) if a_avg else None,
                'p95_ms_speedup_A_over_B': round(a_p95 / b_p95, 3) if b_p95 else None,
                'fps_ratio_B_over_A': round(b_fps / a_fps, 3) if a_fps else None,
                'fps_gain_pct': round(100.0 * (b_fps - a_fps) / a_fps, 2) if a_fps else None,
            }
        res['groups'][preset] = g
    return res


def panel_img(im, width, label, sub):
    h = round(im.size[1] * width / im.size[0])
    im = im.resize((width, h), Image.LANCZOS)
    bar = 48
    out = Image.new('RGB', (width, h + bar), (18, 18, 20))
    out.paste(im, (0, bar))
    d = ImageDraw.Draw(out)
    d.text((10, 4), label, fill=(240, 240, 240), font=font(20))
    d.text((10, 28), sub, fill=(170, 170, 170), font=font(13))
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


def perf_sub(grp, ph):
    if not grp or not grp.get(ph) or not grp[ph].get('avg_ms'):
        return ''
    a = grp[ph]['avg_ms']['mean']
    p95 = grp[ph]['p95_ms']['mean']
    fps = grp[ph]['fps']['mean']
    return f' | perf avg {a:.2f} ms p95 {p95:.2f} ms {fps:.1f} fps'


def make_board(preset, m, grp, cfg):
    a_path = os.path.join(RAW, f'A_{preset}_1.png')
    b_path = os.path.join(RAW, f'B_{preset}_1.png')
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')
    ab = m['A_vs_B']
    diff = ImageChops.difference(a, b)
    diff4 = Image.eval(diff, lambda v: min(255, v * 4))
    if preset == 'full':
        sub_a = 'full | out 1920x1080 | internal 1920x1080 (TSR 100%)' + perf_sub(grp, 'A') + ' | run 1/3'
        sub_b = 'full | out 1920x1080 | internal ~1286x724 (TSR 67%)' + perf_sub(grp, 'B') + ' | run 1/3'
    else:
        sub_a = 'face | out 1920x1080 | internal 1920x1080 (TSR 100%)' + perf_sub(grp, 'A')
        sub_b = 'face | out 1920x1080 | internal ~1286x724 (TSR 67%)' + perf_sub(grp, 'B')
    sub_common = 'same camera / pose t=0.8s / face clip dlg_stand01 / exposure / no UI / vsync off / freeze 0.8s'
    width = 900
    pa = panel_img(a, width, 'A  baseline  TSR ScreenPercentage=100', sub_a)
    pb = panel_img(b, width, 'B  TSR ScreenPercentage=67', sub_b)
    pd = panel_img(diff4, width, 'B - A  x4 (abs diff)',
                   f'MAE {ab.get("mae")} | PSNR {ab.get("psnr_db")} dB | changed>4: {ab.get("changed_gt4_pct")}% | changed>20: {ab.get("changed_gt20_pct")}%')
    rows = [hcat([pa, pb, pd])]
    label_row = Image.new('RGB', (rows[0].size[0], 24), (18, 18, 20))
    ImageDraw.Draw(label_row).text((10, 4), sub_common, fill=(150, 150, 150), font=font(13))
    rows.append(label_row)
    max_w = 900
    zooms = {}
    for key, box, zscale, title in cfg['zooms']:
        rows.append(hcat([
            crop_panel(a, box, zscale, max_w, f'A {zscale:g}x {title}', f'box {box}'),
            crop_panel(b, box, zscale, max_w, f'B {zscale:g}x {title}', 'same crop'),
            crop_panel(diff4, box, zscale, max_w, f'B - A x4 {zscale:g}x {title}', 'diff x4'),
        ]))
        zooms[key] = {'box': box, 'scale': zscale}
    W = max(r.size[0] for r in rows)
    H = sum(r.size[1] for r in rows) + 8 * (len(rows) - 1)
    out = Image.new('RGB', (W, H), (18, 18, 20))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.size[1] + 8
    out_path = os.path.join(RAW, f'review_{preset}_AB.jpg')
    out.save(out_path, quality=ARGS.jpeg_quality, optimize=True)
    return {'path': out_path, 'size': list(out.size), 'bytes': os.path.getsize(out_path), 'zooms': zooms}


def main():
    with io.open(os.path.join(RAW, 'shots_run.json'), encoding='utf-8-sig') as f:
        shots = json.load(f)
    result = {'source': RAW, 'presets': {}, 'boards': {}, 'perf': build_perf(shots)}
    for p in PRESETS:
        cfg = PRESET_CFG[p]
        a = os.path.join(RAW, f'A_{p}_1.png')
        b = os.path.join(RAW, f'B_{p}_1.png')
        m = {'A_vs_B': metrics(a, b),
             'sharpness': sharpness_compare(a, b, cfg['sharp_rois'])}
        if p == 'full':
            as_ = RUNS['full']['A']
            bs = RUNS['full']['B']
            m['A_repeat'] = {
                'A1_vs_A2': metrics(os.path.join(RAW, as_[0] + '.png'), os.path.join(RAW, as_[1] + '.png')),
                'A1_vs_A3': metrics(os.path.join(RAW, as_[0] + '.png'), os.path.join(RAW, as_[2] + '.png')),
                'A2_vs_A3': metrics(os.path.join(RAW, as_[1] + '.png'), os.path.join(RAW, as_[2] + '.png')),
            }
            m['B_repeat'] = {
                'B1_vs_B2': metrics(os.path.join(RAW, bs[0] + '.png'), os.path.join(RAW, bs[1] + '.png')),
                'B1_vs_B3': metrics(os.path.join(RAW, bs[0] + '.png'), os.path.join(RAW, bs[2] + '.png')),
                'B2_vs_B3': metrics(os.path.join(RAW, bs[1] + '.png'), os.path.join(RAW, bs[2] + '.png')),
            }
        result['presets'][p] = m
        result['boards'][p] = make_board(p, m, result['perf'].get('groups', {}).get(p), cfg)
    with io.open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
