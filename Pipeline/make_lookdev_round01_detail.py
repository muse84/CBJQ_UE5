"""Lookdev round 01: 1:1 character crops + signed difference panels + region luminance stats."""
import json
import os
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = r'G:\CBJQ_UE5'
RAW = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-round01')
OUT = os.path.join(ROOT, 'docs', 'screens', 'lookdev', 'round01')

# Fixed review crops (pixels in the 1920x1080 frame) around the character only.
CROPS = {
    'full': (500, 40, 880, 1040),
    'half_upper': (380, 20, 1000, 640),
    'half_lower': (380, 560, 1000, 1080),
    'face': (380, 240, 1280, 1080),
}


def font(size):
    for f in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


def lum(im):
    return ImageStat.Stat(im.convert('L')).mean[0]


def amp(v):
    x = 128 + (v - 128) * 4
    return 0 if x < 0 else (255 if x > 255 else int(x))


stats = {}
for name, box in CROPS.items():
    preset = name.split('_')[0]
    a = Image.open(os.path.join(RAW, f'A_{preset}.png')).convert('RGB')
    b = Image.open(os.path.join(RAW, f'B_{preset}.png')).convert('RGB')
    a2 = Image.open(os.path.join(RAW, f'A2_{preset}.png')).convert('RGB')
    ca, cb, ca2 = a.crop(box), b.crop(box), a2.crop(box)
    la, lb, la2 = lum(ca), lum(cb), lum(ca2)
    sa = ImageStat.Stat(ca).mean
    sb = ImageStat.Stat(cb).mean
    diff = ImageChops.subtract(cb, ca, 1.0, 128).convert('L').point(amp).convert('RGB')
    stats[name] = {
        'box': list(box), 'lum_A': round(la, 2), 'lum_B': round(lb, 2), 'lum_A2': round(la2, 2),
        'lum_B_minus_A': round(lb - la, 2), 'lum_A2_minus_A': round(la2 - la, 2),
        'rgb_A': [round(v, 2) for v in sa], 'rgb_B': [round(v, 2) for v in sb],
        'rgb_delta': [round(sb[i] - sa[i], 2) for i in range(3)],
    }
    gap, bar = 8, 34
    w = ca.size[0] * 3 + gap * 2
    out = Image.new('RGB', (w, ca.size[1] + bar), (18, 18, 20))
    out.paste(ca, (0, bar))
    out.paste(cb, (ca.size[0] + gap, bar))
    out.paste(diff, (ca.size[0] * 2 + gap * 2, bar))
    dr = ImageDraw.Draw(out)
    dr.text((8, 7), f'{name}  A baseline (fill 1.9/1.5)  1:1 crop {box}', fill=(235, 235, 235), font=font(17))
    dr.text((ca.size[0] + gap + 8, 7), f'B fill x0.5 (0.95/0.75)  lum B-A {lb - la:+.2f}', fill=(235, 235, 235), font=font(17))
    dr.text((ca.size[0] * 2 + gap * 2 + 8, 7), 'B - A x4  (128=no change, dark=less light)', fill=(235, 235, 235), font=font(17))
    out.save(os.path.join(OUT, f'detail_{name}.jpg'), quality=88, optimize=True)

print(json.dumps(stats, ensure_ascii=False, indent=2))
for fn in sorted(os.listdir(OUT)):
    print(fn, os.path.getsize(os.path.join(OUT, fn)))
