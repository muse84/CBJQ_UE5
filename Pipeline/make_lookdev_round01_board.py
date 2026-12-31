"""Lookdev round 01: metrics + compressed A/B review boards (docs/screens/lookdev/round01)."""
import json
import math
import os
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'
RAW = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round01')
OUT = os.path.join(ROOT, 'docs', 'screens', 'lookdev', 'round01')
os.makedirs(OUT, exist_ok=True)

PRESETS = ['full', 'half', 'face']
LABELS = {
    'A': 'A  baseline  fill 1.9 / 1.5',
    'B': 'B  fill x0.5  0.95 / 0.75',
    'A2': 'A2  restored  fill 1.9 / 1.5',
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
    return {
        'size': list(a.size), 'mae': round(mae, 4), 'psnr_db': round(psnr, 2),
        'changed_gt4_pct': round(100.0 * changed / total, 3),
        'changed_gt20_pct': round(100.0 * changed20 / total, 3),
        'diff_bbox': list(bbox) if bbox else None,
    }


def font(size):
    for f in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


def panel(path, width, label, sub):
    im = Image.open(path).convert('RGB')
    h = round(im.size[1] * width / im.size[0])
    im = im.resize((width, h), Image.LANCZOS)
    bar = 44
    out = Image.new('RGB', (width, h + bar), (18, 18, 20))
    out.paste(im, (0, bar))
    d = ImageDraw.Draw(out)
    d.text((10, 4), label, fill=(240, 240, 240), font=font(20))
    d.text((10, 25), sub, fill=(170, 170, 170), font=font(13))
    return out


def pair(path_a, path_b, sub_a, sub_b, width, out_path, quality=86):
    pa = panel(path_a, width, LABELS['A'], sub_a)
    pb = panel(path_b, width, LABELS['B'], sub_b)
    gap = 8
    out = Image.new('RGB', (pa.size[0] + pb.size[0] + gap, max(pa.size[1], pb.size[1])), (18, 18, 20))
    out.paste(pa, (0, 0))
    out.paste(pb, (pa.size[0] + gap, 0))
    out.save(out_path, quality=quality, optimize=True)
    return out.size


def main():
    result = {'presets': {}, 'pairs': {}}
    for p in PRESETS:
        a = os.path.join(RAW, f'A_{p}.png')
        b = os.path.join(RAW, f'B_{p}.png')
        a2 = os.path.join(RAW, f'A2_{p}.png')
        result['presets'][p] = {
            'A_vs_B': metrics(a, b),
            'A_vs_A2': metrics(a, a2),
            'B_vs_A2': metrics(b, a2),
        }
    result['pairs']['full_AB.jpg'] = pair(
        os.path.join(RAW, 'A_full.png'), os.path.join(RAW, 'B_full.png'),
        '1920x1080 native | TSR 100% | pose t=0.8s | no UI', 'same camera / pose / exposure', 960,
        os.path.join(OUT, 'full_AB.jpg'))
    result['pairs']['half_AB.jpg'] = pair(
        os.path.join(RAW, 'A_half.png'), os.path.join(RAW, 'B_half.png'),
        'camera preset half (FOV 35, body mid)', 'same camera / pose / exposure', 960,
        os.path.join(OUT, 'half_AB.jpg'))
    result['pairs']['face_AB.jpg'] = pair(
        os.path.join(RAW, 'A_face.png'), os.path.join(RAW, 'B_face.png'),
        'camera preset face (FOV 35, unobstructed)', 'same camera / pose / exposure', 960,
        os.path.join(OUT, 'face_AB.jpg'))

    # Overview board: 3 rows (full / half / face) x 2 cols (A / B), 640px per panel.
    w = 640
    rows = []
    for p in PRESETS:
        ab = result['presets'][p]['A_vs_B']
        sub = f'MAE {ab.get("mae", "?")} / changed>4: {ab.get("changed_gt4_pct", "?")}%' if 'mae' in ab else str(ab)
        pa = panel(os.path.join(RAW, f'A_{p}.png'), w, LABELS['A'], f'{p} | {sub}')
        pb = panel(os.path.join(RAW, f'B_{p}.png'), w, LABELS['B'], f'{p} | same camera')
        row = Image.new('RGB', (w * 2 + 8, pa.size[1]), (18, 18, 20))
        row.paste(pa, (0, 0))
        row.paste(pb, (w + 8, 0))
        rows.append(row)
    bh = sum(r.size[1] for r in rows) + 8 * (len(rows) - 1)
    board = Image.new('RGB', (rows[0].size[0], bh), (18, 18, 20))
    y = 0
    for r in rows:
        board.paste(r, (0, y))
        y += r.size[1] + 8
    board_path = os.path.join(OUT, 'board_AB.jpg')
    board.save(board_path, quality=86, optimize=True)
    result['pairs']['board_AB.jpg'] = board.size

    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    for fn in sorted(os.listdir(OUT)):
        fp = os.path.join(OUT, fn)
        print(fn, os.path.getsize(fp))


if __name__ == '__main__':
    main()
