# -*- coding: utf-8 -*-
"""Login evidence board: 6 cells (Login, Switch, Notice, Connecting, ConnectFail, Main HUD after login)."""
import os
from PIL import Image, ImageDraw

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'login')
RAW = os.path.join(EV, 'raw')
CELLS = [
    ('login_login.png', 'Login (initial)'),
    ('login_switch.png', 'Switch account (new Tgame_ token)'),
    ('login_notice.png', 'Notice dialog'),
    ('login_connecting.png', 'Connecting overlay'),
    ('login_connectfail.png', 'ConnectFail dialog'),
    ('login_login_spine001.png', 'Version 001 — original Spine animation (route A)'),
    ('login_login_spine002.png', 'Version 002 — original Spine animation (route A)'),
    ('login_login_spine012.png', 'Version 012 — original Spine animation (route A)'),
    ('login_login_spine020.png', 'Version 020 — original Spine animation (route A)'),
    ('login_login_bgdlc24.png', 'DLC24 (original key art, no Spine data)'),
    ('main_hud_after_login.png', 'L_M5_Mission after login (HUD)'),
]
CELL_W, CELL_H = 800, 450
COLS = 2
rows = (len(CELLS) + COLS - 1) // COLS
im = Image.new('RGB', (COLS * CELL_W + 30, rows * (CELL_H + 30) + 10), (20, 20, 24))
d = ImageDraw.Draw(im)
seen = []
for i, (fn, label) in enumerate(CELLS):
    r, c = divmod(i, COLS)
    x = 10 + c * (CELL_W + 10)
    y = 10 + r * (CELL_H + 30)
    p = os.path.join(RAW, fn)
    if os.path.exists(p):
        im.paste(Image.open(p).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS), (x, y))
        seen.append(fn)
    else:
        d.rectangle([x, y, x + CELL_W, y + CELL_H], outline=(255, 80, 80))
    d.rectangle([x, y + CELL_H, x + 420, y + CELL_H + 24], fill=(18, 18, 22))
    d.text((x + 6, y + CELL_H + 6), label, fill=(235, 235, 235))
out = os.path.join(EV, 'board.jpg')
im.save(out, quality=88)
print('board', out, 'cells', len(seen), '/', len(CELLS))
