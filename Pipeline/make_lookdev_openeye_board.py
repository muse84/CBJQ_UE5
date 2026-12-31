"""Lookdev round 01 open-eye follow-up: face-only A/B/A2 metrics + review JPG (Evidence only, no docs write)."""
import json
import os
import sys
from PIL import Image, ImageChops, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from make_lookdev_round01_board import metrics, panel, font, LABELS  # noqa: E402

ROOT = r'G:\CBJQ_UE5'
RAW = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round01-openeye')


def diff_panel(path_a, path_b, width, gain=4):
    a = Image.open(path_a).convert('RGB')
    b = Image.open(path_b).convert('RGB')
    d = ImageChops.difference(a, b)
    d = d.point(lambda v: min(255, v * gain))
    h = round(d.size[1] * width / d.size[0])
    d = d.resize((width, h), Image.LANCZOS)
    bar = 44
    out = Image.new('RGB', (width, h + bar), (18, 18, 20))
    out.paste(d, (0, bar))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(out)
    dr.text((10, 4), 'B - A  x4 diff', fill=(240, 240, 240), font=font(20))
    dr.text((10, 25), 'absolute pixel difference, amplified x4', fill=(170, 170, 170), font=font(13))
    return out


def main():
    result = {'faceClip': 'dlg_stand01', 'preset': 'face', 'pairs': {}}
    a = os.path.join(RAW, 'A_face.png')
    b = os.path.join(RAW, 'B_face.png')
    a2 = os.path.join(RAW, 'A2_face.png')
    result['A_vs_B'] = metrics(a, b)
    result['A_vs_A2'] = metrics(a, a2)
    result['B_vs_A2'] = metrics(b, a2)
    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    width = 960
    pa = panel(a, width, LABELS['A'], 'face preset | face clip dlg_stand01 | 1920x1080 native')
    pb = panel(b, width, LABELS['B'], 'face preset | same camera/pose/exposure')
    pd = diff_panel(a, b, width)
    gap = 8
    out = Image.new('RGB', (pa.size[0] + pb.size[0] + pd.size[0] + gap * 2, max(pa.size[1], pb.size[1], pd.size[1])), (18, 18, 20))
    out.paste(pa, (0, 0))
    out.paste(pb, (pa.size[0] + gap, 0))
    out.paste(pd, (pa.size[0] + pb.size[0] + gap * 2, 0))
    out_path = os.path.join(RAW, 'review_face_AB.jpg')
    out.save(out_path, quality=88, optimize=True)
    result['pairs']['review_face_AB.jpg'] = list(out.size)
    with open(os.path.join(RAW, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
