# -*- coding: utf-8 -*-
"""Build skill-anim showcase boards from Evidence/m6/skill_anim/raw:
  boards/<unit>_board.jpg : 10 unit boards, 3 columns Normal/Burst/Support (Realistic s0; girl001 also Original s1 row)
  boards/overview.jpg     : 10 units x 3 roles overview
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', os.environ.get('CBJQ_SKILL_EVID_SUBDIR', 'skill_anim'))
RAW = os.path.join(EV, 'raw')
OUT = os.path.join(EV, 'boards')
os.makedirs(OUT, exist_ok=True)
UNITS = [
    ('girl001', '安卡希雅'), ('girl001a', '安卡希雅-辉夜'), ('girl001b', '安卡希雅-时之重奏'),
    ('girl002', '里芙'), ('girl002a', '里芙-狂猎'), ('girl002b', '里芙-无限之视'),
    ('girl007', '琴诺'), ('girl007a', '琴诺-悖谬'),
    ('girl020', '卜卜-小天师'), ('girl020a', '卜卜-灵鉴'),
]
ROLES = ['Normal', 'Burst', 'Support']
CELL_W, CELL_H = 640, 360
HEAD_H = 44
LABEL_H = 30


def font(size):
    for p in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\segoeui.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_shot(unit, role, style=0):
    p = os.path.join(RAW, '%s_%s_s%d.png' % (unit, role, style))
    if not os.path.exists(p):
        return None
    return Image.open(p).convert('RGB')


def make_board(unit, cname):
    rows = [(0, 'Realistic')]
    if all(os.path.exists(os.path.join(RAW, '%s_%s_s1.png' % (unit, r))) for r in ROLES):
        rows.append((1, 'Original'))
    W = CELL_W * 3
    H = HEAD_H + len(rows) * (CELL_H + LABEL_H)
    img = Image.new('RGB', (W, H), (24, 24, 28))
    d = ImageDraw.Draw(img)
    d.text((12, 8), '%s  %s  —  Skill poses (Normal / Burst / Support)' % (unit, cname), fill=(240, 240, 240), font=font(24))
    y = HEAD_H
    for style, sname in rows:
        for i, role in enumerate(ROLES):
            x = i * CELL_W
            d.text((x + 8, y + 4), '%s  [%s]' % (role, sname), fill=(255, 220, 120), font=font(18))
            shot = load_shot(unit, role, style)
            if shot is not None:
                img.paste(shot.resize((CELL_W, CELL_H), Image.LANCZOS), (x, y + LABEL_H))
            else:
                d.text((x + 20, y + LABEL_H + 20), 'MISSING', fill=(255, 80, 80), font=font(24))
        y += CELL_H + LABEL_H
    out = os.path.join(OUT, '%s_board.jpg' % unit)
    img.save(out, quality=90)
    return out


def make_overview():
    tw, th = 480, 270
    lh = 26
    W = tw * 3 + 130
    H = 50 + len(UNITS) * (th + lh)
    img = Image.new('RGB', (W, H), (22, 22, 26))
    d = ImageDraw.Draw(img)
    d.text((10, 10), 'Skill anim overview — Realistic s0: Normal / Burst / Support (10 units)', fill=(240, 240, 240), font=font(22))
    y = 50
    for unit, cname in UNITS:
        d.text((8, y + th // 2 - 12), '%s\n%s' % (unit, cname), fill=(230, 230, 230), font=font(15))
        for i, role in enumerate(ROLES):
            x = 130 + i * tw
            d.text((x + 6, y + 2), role, fill=(255, 220, 120), font=font(15))
            shot = load_shot(unit, role, 0)
            if shot is not None:
                img.paste(shot.resize((tw, th), Image.LANCZOS), (x, y + lh - 4))
        y += th + lh
    out = os.path.join(OUT, 'overview.jpg')
    img.save(out, quality=88)
    return out


def main():
    outs = []
    for unit, cname in UNITS:
        outs.append(make_board(unit, cname))
        print('board', outs[-1])
    print('overview', make_overview())


if __name__ == '__main__':
    main()
