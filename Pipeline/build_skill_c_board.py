# -*- coding: utf-8 -*-
"""C audit before/after board for the 4 changed unit x role skills (B v2 shot vs C changed shot)."""
import os
from PIL import Image, ImageDraw

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVB = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_b', 'raw')
EVC = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_c', 'changed')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_c', 'boards')
os.makedirs(OUT, exist_ok=True)
CASES = [('girl020', 'Normal', '0.35'), ('girl001', 'Support', '0.6'), ('girl001a', 'Support', '0.6'), ('girl002a', 'Normal', '0.35')]
CELL_W, CELL_H = 640, 360
W = 2 * CELL_W + 30
H = len(CASES) * (CELL_H + 26) + 10
im = Image.new('RGB', (W, H), (24, 24, 28))
d = ImageDraw.Draw(im)
for r, (unit, role, t) in enumerate(CASES):
    y = 6 + r * (CELL_H + 26)
    for c, (tag, folder) in enumerate([('before (B v2)', EVB), ('after (C)', EVC)]):
        p = os.path.join(folder, '%s_%s_s0.png' % (unit, role))
        x = 10 + c * (CELL_W + 10)
        if os.path.exists(p):
            im.paste(Image.open(p).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS), (x, y))
        d.rectangle([x, y, x + 360, y + 22], fill=(18, 18, 22))
        d.text((x + 6, y + 5), '%s %s %s t=%ss' % (unit, role, tag, t), fill=(235, 235, 235))
out = os.path.join(OUT, 'changed_before_after_board.jpg')
im.save(out, quality=88)
print('board', out)
