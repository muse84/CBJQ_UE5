# -*- coding: utf-8 -*-
"""Boundary comparison board: b1 (inside first segment) vs b2 (past last-segment start) per composite skill."""
import os
from PIL import Image, ImageDraw

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_b')
RAW = os.path.join(EV, 'raw_b')
PAIRS = [('girl001', 'Burst', '1.0', '3.6'), ('girl020', 'Normal', '0.5', '1.8'), ('girl002b', 'Burst', '1.0', '5.0')]
CELL_W, CELL_H = 640, 360
OUT = os.path.join(EV, 'boards')
os.makedirs(OUT, exist_ok=True)

rows = len(PAIRS)
W = 2 * CELL_W + 30
H = rows * (CELL_H + 26) + 16
im = Image.new('RGB', (W, H), (24, 24, 28))
d = ImageDraw.Draw(im)
for r, (unit, role, t1, t2) in enumerate(PAIRS):
    y = 8 + r * (CELL_H + 26)
    for c, (tag, t) in enumerate([('b1', t1), ('b2', t2)]):
        p = os.path.join(RAW, '%s_%s_%s.png' % (unit, role, tag))
        x = 10 + c * (CELL_W + 10)
        if os.path.exists(p):
            im.paste(Image.open(p).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS), (x, y))
        d.rectangle([x, y, x + 250, y + 22], fill=(18, 18, 22))
        d.text((x + 6, y + 5), '%s %s t=%ss (%s)' % (unit, role, t, 'seg1' if tag == 'b1' else 'last-seg'), fill=(235, 235, 235))
out = os.path.join(OUT, 'boundary_compare_board.jpg')
im.save(out, quality=88)
print('board', out)
