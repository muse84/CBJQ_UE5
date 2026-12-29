# -*- coding: utf-8 -*-
"""Build variant skill boards: per-girl boards of the 20 outfit-variant shots + one 20-cell overview."""
import os
from PIL import Image, ImageDraw

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_variants')
RAW = os.path.join(EVID, 'raw')
OUT = os.path.join(EVID, 'boards')
os.makedirs(OUT, exist_ok=True)

GROUPS = {
    'girl001': ['girl001_02', 'girl001_03', 'girl001a_02', 'girl001a_03', 'girl001b_02'],
    'girl002': ['girl002_02', 'girl002_03', 'girl002_04', 'girl002a_02', 'girl002a_03', 'girl002a_04', 'girl002b_02', 'girl002b_03'],
    'girl007': ['girl007a_02', 'girl007a_04', 'girl007a_05'],
    'girl020': ['girl020_02', 'girl020_03', 'girl020_04', 'girl020a_02'],
}
CELL_W, CELL_H = 640, 360
THUMB_W, THUMB_H = 480, 270
COLS = 4


def load(var):
    p = os.path.join(RAW, var + '_Burst_s0.png')
    if not os.path.exists(p):
        return None
    return Image.open(p).convert('RGB')


def label(draw, x, y, text, w):
    draw.rectangle([x, y, x + w, y + 22], fill=(18, 18, 22))
    draw.text((x + 6, y + 5), text, fill=(235, 235, 235))


def board_for(girl, variants):
    cols = min(COLS, len(variants))
    rows = (len(variants) + cols - 1) // cols
    pad, top = 12, 34
    W = cols * CELL_W + (cols + 1) * pad
    H = top + rows * CELL_H + (rows + 1) * pad
    im = Image.new('RGB', (W, H), (24, 24, 28))
    d = ImageDraw.Draw(im)
    d.text((pad, 8), '%s — outfit variant skill shots (Burst, Realistic)' % girl, fill=(240, 240, 240))
    for i, var in enumerate(variants):
        r, c = divmod(i, cols)
        x = pad + c * (CELL_W + pad)
        y = top + pad + r * (CELL_H + pad)
        src = load(var)
        if src is not None:
            t = src.resize((CELL_W, CELL_H), Image.LANCZOS)
            im.paste(t, (x, y))
        else:
            d.rectangle([x, y, x + CELL_W, y + CELL_H], outline=(255, 80, 80))
        label(d, x, y + CELL_H - 22, var, CELL_W)
    p = os.path.join(OUT, '%s_variants_board.jpg' % girl)
    im.save(p, quality=88)
    print('board', p)


def overview():
    allv = [v for g in GROUPS for v in GROUPS[g]]
    cols = 5
    rows = (len(allv) + cols - 1) // cols
    pad, top = 10, 34
    W = cols * THUMB_W + (cols + 1) * pad
    H = top + rows * THUMB_H + (rows + 1) * pad
    im = Image.new('RGB', (W, H), (24, 24, 28))
    d = ImageDraw.Draw(im)
    d.text((pad, 8), '20 non-unit outfit variants — Burst preset fallback pose (skeleton mismatch -> timeline)', fill=(240, 240, 240))
    for i, var in enumerate(allv):
        r, c = divmod(i, cols)
        x = pad + c * (THUMB_W + pad)
        y = top + pad + r * (THUMB_H + pad)
        src = load(var)
        if src is not None:
            im.paste(src.resize((THUMB_W, THUMB_H), Image.LANCZOS), (x, y))
        else:
            d.rectangle([x, y, x + THUMB_W, y + THUMB_H], outline=(255, 80, 80))
        label(d, x, y + THUMB_H - 22, var, THUMB_W)
    p = os.path.join(OUT, 'variant_overview.jpg')
    im.save(p, quality=88)
    print('overview', p)


if __name__ == '__main__':
    for g, vs in GROUPS.items():
        board_for(g, vs)
    overview()
