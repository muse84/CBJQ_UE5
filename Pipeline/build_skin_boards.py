# -*- coding: utf-8 -*-
"""Stitch per-girl skin boards (Evidence/m6/character_skins/girl00X_skins_board.jpg) and
skins_all_girls.jpg overview from the raw shots in Evidence/m6/character_skins/raw/.
Row = one skin: [label | Realistic closeup | Original closeup | Realistic full body]
Also writes board_manifest.json with the inputs found.
Usage: python Pipeline/build_skin_boards.py
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
RAW = os.path.join(EVID, 'raw')

SKINS = {
    'girl001': [
        ('skin01101', 'girl001', u'Acacia (base)'),
        ('skin01102', 'girl001_02', u'Unbeatable Rank'),
        ('skin01103', 'girl001_03', u'Idle Cooldown'),
        ('skin01201', 'girl001a', u'Kaguya'),
        ('skin01202', 'girl001a_02', u'Dimensional Memory'),
        ('skin01203', 'girl001a_03', u'Allure of Lotus'),
        ('skin01301', 'girl001b', u'Chrono Echo'),
        ('skin01302', 'girl001b_02', u'Echo of Destiny'),
    ],
    'girl002': [
        ('skin02101', 'girl002', u'Lyfe (base)'),
        ('skin02102', 'girl002_02', u'Interstellar Voyager'),
        ('skin02103', 'girl002_03', u'Devoted Voyager'),
        ('skin02104', 'girl002_04', u'Unbreakable Silver'),
        ('skin02201', 'girl002a', u'Wild Hunt'),
        ('skin02202', 'girl002a_02', u'Nightfall Scarlet'),
        ('skin02203', 'girl002a_03', u'Ice Dancer'),
        ('skin02204', 'girl002a_04', u'Street Code'),
        ('skin02301', 'girl002b', u'Infinite Sight'),
        ('skin02302', 'girl002b_02', u'Frozen in Love'),
        ('skin02303', 'girl002b_03', u'Ride the Breeze'),
    ],
    'girl007': [
        ('skin07101', 'girl007', u'Cherno (base)'),
        ('skin07201', 'girl007a', u'Enigma'),
        ('skin07202', 'girl007a_02', u'Apprentice Maid'),
        ('skin07203', 'girl007a_04', u'Tidal Whispers'),
        ('skin07204', 'girl007a_05', u'Dual Tranquility'),
    ],
}
COLS = [('s0_cu', 'Realistic close-up'), ('s1_cu', 'Original close-up'), ('s0_body', 'Realistic full body')]
CELL_W, CELL_H = 640, 360
LABEL_W = 300
HEADER_H = 34
ROW_H = CELL_H + 4


def font(size):
    for p in (r'C:\Windows\Fonts\segoeui.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_cell(variant, tag):
    cands = ['%s_%s.png' % (variant, tag), '%s%s.png' % (variant, tag)]
    p = None
    for c in cands:
        cp = os.path.join(RAW, c)
        if os.path.exists(cp):
            p = cp
            break
    if p is None or not os.path.exists(p):
        return None, os.path.join(RAW, cands[0])
    try:
        im = Image.open(p).convert('RGB')
        return im.resize((CELL_W, CELL_H), Image.LANCZOS), p
    except Exception:
        return None, p


def build_girl_board(girl):
    rows = SKINS[girl]
    width = LABEL_W + len(COLS) * CELL_W
    height = HEADER_H + len(rows) * ROW_H
    board = Image.new('RGB', (width, height), (24, 24, 28))
    dr = ImageDraw.Draw(board)
    f_head = font(18)
    f_label = font(20)
    f_small = font(15)
    for ci, (tag, title) in enumerate(COLS):
        dr.text((LABEL_W + ci * CELL_W + 10, 8), title, fill=(230, 230, 235), font=f_head)
    manifest = []
    for ri, (skin_id, variant, en) in enumerate(rows):
        y = HEADER_H + ri * ROW_H
        dr.text((12, y + 120), skin_id, fill=(255, 255, 255), font=f_label)
        dr.text((12, y + 150), variant, fill=(180, 220, 255), font=f_small)
        dr.text((12, y + 172), en, fill=(170, 170, 180), font=f_small)
        rec = {'skin_id': skin_id, 'variant': variant, 'cells': {}}
        for ci, (tag, _t) in enumerate(COLS):
            im, path = load_cell(variant, tag)
            x = LABEL_W + ci * CELL_W
            if im is not None:
                board.paste(im, (x, y))
                rec['cells'][tag] = {'file': os.path.basename(path), 'ok': True}
            else:
                dr.rectangle([x, y, x + CELL_W - 1, y + CELL_H - 1], outline=(80, 40, 40))
                dr.text((x + 20, y + CELL_H // 2), 'missing', fill=(200, 80, 80), font=f_small)
                rec['cells'][tag] = {'file': os.path.basename(path), 'ok': False}
        manifest.append(rec)
    out = os.path.join(EVID, '%s_skins_board.jpg' % girl)
    board.save(out, quality=90)
    return out, manifest


def main():
    if not os.path.isdir(RAW):
        print('missing raw dir:', RAW)
        return 1
    manifest = {}
    thumbs = {}
    for girl in ('girl001', 'girl002', 'girl007'):
        out, man = build_girl_board(girl)
        manifest[girl] = {'board': os.path.basename(out), 'rows': man}
        thumbs[girl] = Image.open(out).convert('RGB')
        print('board', out, len(man), 'rows')
    # overview: three columns, each the girl board scaled to 1100px wide
    col_w = 1100
    scaled = []
    for girl in ('girl001', 'girl002', 'girl007'):
        im = thumbs[girl]
        h = int(im.height * col_w / im.width)
        scaled.append((girl, im.resize((col_w, h), Image.LANCZOS)))
    top_h = 44
    total_w = col_w * 3 + 4 * 10
    total_h = top_h + max(s[1].height for s in scaled) + 10
    allb = Image.new('RGB', (total_w, total_h), (16, 16, 18))
    dr = ImageDraw.Draw(allb)
    fh = font(24)
    for i, (girl, im) in enumerate(scaled):
        x = 10 + i * (col_w + 10)
        dr.text((x + 6, 8), girl + '  (row = skin: close-up Realistic | close-up Original | full body)', fill=(235, 235, 240), font=fh)
        allb.paste(im, (x, top_h))
    out_all = os.path.join(EVID, 'skins_all_girls.jpg')
    allb.save(out_all, quality=88)
    manifest['all_girls'] = {'file': os.path.basename(out_all), 'size': list(allb.size)}
    with open(os.path.join(EVID, 'board_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print('overview', out_all, allb.size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
