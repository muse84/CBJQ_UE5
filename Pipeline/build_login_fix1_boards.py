# -*- coding: utf-8 -*-
"""fix1 evidence boards: before/after (5 versions), 002 background candidates (3), after overview (6)."""
import json
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r'G:\CBJQ_UE5'
FIX = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'fix1')
RAW = os.path.join(FIX, 'raw')
OLD = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'raw')
os.makedirs(FIX, exist_ok=True)


def font(size):
    for p in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\segoeui.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def cell(im, draw, x, y, path, label, w=800, h=450):
    if os.path.exists(path):
        im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y))
    else:
        draw.rectangle([x, y, x + w, y + h], outline=(255, 80, 80))
    draw.rectangle([x, y + h - 26, x + w, y + h], fill=(12, 12, 16))
    draw.text((x + 8, y + h - 23), label, fill=(240, 240, 240), font=font(15))


def main():
    f = font(15)
    # 1) before/after: 5 versions
    rows = [('001', 'bg_PlotLogin_001'), ('002', 'bg_Login_bg002_01 + 2 Spine layers'), ('005', 'bg_Login_bg005_01'),
            ('012', 'bg_Login_bg012_01 (4800x2160)'), ('020', 'pic_login_bg020')]
    W, H = 800 * 2 + 30, 30 + len(rows) * (450 + 30)
    im = Image.new('RGB', (W, H), (18, 18, 22))
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'Login Spine fix1 — before (Spine only, no bg) vs after (original bg + Spine + gradient shade)', fill=(240, 240, 240), font=font(18))
    for i, (k, note) in enumerate(rows):
        y = 34 + i * (450 + 30)
        cell(im, d, 10, y, os.path.join(OLD, 'login_login_spine%s.png' % k), 'BEFORE %s (no background picture)' % k)
        cell(im, d, 820, y, os.path.join(RAW, 'login_login_spine%s.png' % k), 'AFTER %s (%s)' % (k, note))
    im.save(os.path.join(FIX, 'before_after_board.jpg'), quality=88)

    # 2) 002 candidates
    W2 = 800 * 3 + 40
    im2 = Image.new('RGB', (W2, 34 + 480), (18, 18, 22))
    d2 = ImageDraw.Draw(im2)
    d2.text((12, 6), '002 background/layer tests (chosen: bg_Login_bg002_01 + layers 01 -> 02)', fill=(240, 240, 240), font=font(18))
    cands = [('login_login_spine002_bgb1.png', 'bg_PlotLogin_002 (dark snow) layers 01->02'),
             ('login_login_spine002_bgalt.png', 'bg_Login_bg002_01 (hall) layers 01->02  <-- chosen'),
             ('login_login_spine002_order0201.png', 'bg_Login_bg002_01 layers 02->01 (diff 0.13%)')]
    for i, (fn, lab) in enumerate(cands):
        cell(im2, d2, 10 + i * 810, 34, os.path.join(RAW, fn), lab)
    im2.save(os.path.join(FIX, 'board_002_candidates.jpg'), quality=88)

    # 3) after overview 6 versions (3x2)
    vers = ['001', '002', '005', '012', '020', '025']
    W3, H3 = 800 * 3 + 40, 34 + 2 * (450 + 30) + 6
    im3 = Image.new('RGB', (W3, H3), (18, 18, 22))
    d3 = ImageDraw.Draw(im3)
    d3.text((12, 6), 'Login fix1 after — 001/002/005/012/020/025 (original bg picture + Spine layers + smooth left shade)', fill=(240, 240, 240), font=font(18))
    for i, k in enumerate(vers):
        r, c = divmod(i, 3)
        cell(im3, d3, 10 + c * 810, 34 + r * 480, os.path.join(RAW, 'login_login_spine%s.png' % k), 'Version %s' % k)
    im3.save(os.path.join(FIX, 'after_overview_board.jpg'), quality=88)
    print('boards written')


if __name__ == '__main__':
    main()
