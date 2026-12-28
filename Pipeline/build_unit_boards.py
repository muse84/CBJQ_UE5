# -*- coding: utf-8 -*-
"""Build unit / outfit showcase boards from the raw shots:
  Evidence/m6/character_units/units_overview.jpg      10 units x [R close-up, O close-up, R full body, O full body]
  Evidence/m6/character_units/slot0_units_board.jpg  outfit rows grouped by unit (slot0)
  ... slot1_units_board.jpg / slot2_units_board.jpg / slot3_units_board.jpg
Raw sources:
  unit shots      : Evidence/m6/character_units/shots/<unit>_s0_cu.png | _s1_cu | _s0_body | _s1_body
  outfit shots    : Evidence/m6/character_skins/raw/<variant>s0_cu/s1_cu/s0_body.png (21 variants + base girl001/2/7)
                    Evidence/m6/character_girl020/raw/girl020_s0_cu|s1_cu|s0_body.png (base girl020)
                    Evidence/m6/character_units/outfit_shots/<variant>s0_cu|s1_cu|s0_body.png (girl020 family variants)
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6')
UNIT_SHOTS = os.path.join(EV, 'character_units', 'shots')
OUT = os.path.join(EV, 'character_units')
SKIN_RAW = os.path.join(EV, 'character_skins', 'raw')
G20_RAW = os.path.join(EV, 'character_girl020', 'raw')
G20_OUT = os.path.join(EV, 'character_units', 'outfit_shots')

SLOTS = {
    0: [('girl001', '安卡希雅', [('skin01101', '默认', 'Acacia'), ('skin01102', '不灭榜首', 'Unbeatable Rank'), ('skin01103', '叶荫闲趣', 'Idle Cooldown')]),
        ('girl001a', '安卡希雅-辉夜', [('skin01201', '辉夜', 'Kaguya'), ('skin01202', '次元追忆', 'Dimensional Memory'), ('skin01203', '东流映荷', 'Allure of Lotus')]),
        ('girl001b', '安卡希雅-时之重奏', [('skin01301', '时之重奏', 'Chrono Echo'), ('skin01302', '缘音回响', 'Echo of Destiny')])],
    1: [('girl002', '里芙', [('skin02101', '里芙', 'Lyfe'), ('skin02102', '星宇巡游', 'Interstellar Voyager'), ('skin02103', '归航一心', 'Devoted Voyager'), ('skin02104', '不灭银星', 'Unbreakable Silver')]),
        ('girl002a', '里芙-狂猎', [('skin02201', '狂猎', 'Wild Hunt'), ('skin02202', '宵宴绯盏', 'Nightfall Scarlet'), ('skin02203', '霜舞盛典', 'Ice Dancer'), ('skin02204', '街头规则', 'Street Code')]),
        ('girl002b', '里芙-无限之视', [('skin02301', '无限之视', 'Infinite Sight'), ('skin02302', '爱意凝晶', 'Frozen in Love'), ('skin02303', '引风飒意', 'Ride the Breeze')])],
    2: [('girl007', '琴诺', [('skin07101', '琴诺', 'Cherno')]),
        ('girl007a', '琴诺-悖谬', [('skin07201', '悖谬', 'Enigma'), ('skin07202', '见习侍奉', 'Apprentice Maid'), ('skin07203', '静聆潮韵', 'Tidal Whispers'), ('skin07204', '清荷雅弈', 'Dual Tranquility')])],
    3: [('girl020', '卜卜-小天师', [('skin20101', '卜卜-小天师', 'Bubu - The Geomancer'), ('skin20102', '元气愈养', 'Vitality Checkup'), ('skin20103', '畅饮狂欢', 'Fizzy Revelry'), ('skin20104', '雨沁轻衫', 'Drizzle Gossamer')]),
        ('girl020a', '卜卜-灵鉴', [('skin20201', '卜卜-灵鉴', 'Bubu - Specular Soul'), ('skin20202', '绮恋星灵', 'Heartspell Magic')])],
}
VARIANTS = {
    'skin01101': 'girl001', 'skin01102': 'girl001_02', 'skin01103': 'girl001_03',
    'skin01201': 'girl001a', 'skin01202': 'girl001a_02', 'skin01203': 'girl001a_03',
    'skin01301': 'girl001b', 'skin01302': 'girl001b_02',
    'skin02101': 'girl002', 'skin02102': 'girl002_02', 'skin02103': 'girl002_03', 'skin02104': 'girl002_04',
    'skin02201': 'girl002a', 'skin02202': 'girl002a_02', 'skin02203': 'girl002a_03', 'skin02204': 'girl002a_04',
    'skin02301': 'girl002b', 'skin02302': 'girl002b_02', 'skin02303': 'girl002b_03',
    'skin07101': 'girl007', 'skin07201': 'girl007a', 'skin07202': 'girl007a_02', 'skin07203': 'girl007a_04', 'skin07204': 'girl007a_05',
    'skin20101': 'girl020', 'skin20102': 'girl020_02', 'skin20103': 'girl020_03', 'skin20104': 'girl020_04',
    'skin20201': 'girl020a', 'skin20202': 'girl020a_02',
}
UNITS = ['girl001', 'girl001a', 'girl001b', 'girl002', 'girl002a', 'girl002b', 'girl007', 'girl007a', 'girl020', 'girl020a']
UNIT_EN = {'girl001': 'Acacia', 'girl001a': 'Acacia - Kaguya', 'girl001b': 'Acacia - Chrono Echo', 'girl002': 'Lyfe',
           'girl002a': 'Lyfe - Wild Hunt', 'girl002b': 'Lyfe - Infinite Sight', 'girl007': 'Cherno', 'girl007a': 'Cherno - Enigma',
           'girl020': 'Bubu - The Geomancer', 'girl020a': 'Bubu - Specular Soul'}
CELL_W, CELL_H = 560, 315


def font(size):
    for p in (r'C:\Windows\Fonts\segoeui.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def outfit_shot(variant, tag):
    """tag in s0_cu / s1_cu / s0_body. Search the three raw folders with both naming variants."""
    cands = []
    if variant == 'girl020':
        cands.append(os.path.join(G20_RAW, 'girl020_%s.png' % tag))
        if tag == 's0_body':
            cands.append(os.path.join(G20_RAW, 'girl020_s0_body_aim.png'))
    if variant.startswith('girl020'):
        for base in (G20_OUT, SKIN_RAW):
            cands.append(os.path.join(base, variant + tag + '.png'))
            cands.append(os.path.join(base, variant + '_' + tag + '.png'))
    else:
        for base in (SKIN_RAW,):
            cands.append(os.path.join(base, variant + tag + '.png'))
            cands.append(os.path.join(base, variant + '_' + tag + '.png'))
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def load_cell(path):
    if not path or not os.path.exists(path):
        return None
    try:
        return Image.open(path).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS)
    except Exception:
        return None


def build_units_overview():
    cols = [('s0_cu', 'Realistic close-up'), ('s1_cu', 'Original close-up'), ('s0_body', 'Realistic full body'), ('s1_body', 'Original full body')]
    LW = 250
    HH, RH = 34, CELL_H + 4
    board = Image.new('RGB', (LW + len(cols) * CELL_W, HH + len(UNITS) * RH), (22, 22, 26))
    dr = ImageDraw.Draw(board)
    fh, fl, fs = font(18), font(22), font(15)
    for ci, (tag, title) in enumerate(cols):
        dr.text((LW + ci * CELL_W + 10, 7), title, fill=(235, 235, 240), font=fh)
    manifest = {'units': []}
    for ri, u in enumerate(UNITS):
        y = HH + ri * RH
        dr.text((12, y + 110), u, fill=(255, 255, 255), font=fl)
        rec = {'unit': u, 'cells': {}}
        for ci, (tag, _t) in enumerate(cols):
            p = os.path.join(UNIT_SHOTS, '%s_%s.png' % (u, tag))
            im = load_cell(p)
            x = LW + ci * CELL_W
            if im:
                board.paste(im, (x, y))
                rec['cells'][tag] = True
            else:
                dr.rectangle([x, y, x + CELL_W - 1, y + CELL_H - 1], outline=(90, 45, 45))
                dr.text((x + 20, y + CELL_H // 2), 'missing', fill=(210, 90, 90), font=fs)
                rec['cells'][tag] = False
        manifest['units'].append(rec)
    out = os.path.join(OUT, 'units_overview.jpg')
    board.save(out, quality=90)
    print('units overview', out, board.size)
    return manifest


def build_slot_board(slot):
    cols = [('s0_cu', 'Realistic close-up'), ('s1_cu', 'Original close-up'), ('s0_body', 'Realistic full body')]
    LW = 300
    HH, RH, UH = 34, CELL_H + 4, 40
    units = SLOTS[slot]
    total_rows = sum(1 + len(u[2]) for u in units)
    board = Image.new('RGB', (LW + len(cols) * CELL_W, HH + total_rows * RH + len(units) * UH), (22, 22, 26))
    dr = ImageDraw.Draw(board)
    fh, fl, fs, fu = font(18), font(21), font(14), font(24)
    for ci, (tag, title) in enumerate(cols):
        dr.text((LW + ci * CELL_W + 10, 7), title, fill=(235, 235, 240), font=fh)
    y = HH
    man = {'slot': slot, 'units': []}
    for (uid, uname, outfits) in units:
        dr.rectangle([0, y, board.width, y + UH - 2], fill=(38, 52, 72))
        dr.text((12, y + 5), '%s  [%s]' % (uid, UNIT_EN.get(uid, uid)), fill=(255, 230, 160), font=fu)
        y += UH
        urec = {'unit': uid, 'outfits': []}
        for (sid, name, en) in outfits:
            v = VARIANTS[sid]
            dr.text((12, y + 90), sid, fill=(255, 255, 255), font=fl)
            dr.text((12, y + 120), v, fill=(170, 215, 255), font=fs)
            dr.text((12, y + 142), en, fill=(170, 170, 180), font=fs)
            orec = {'skin_id': sid, 'variant': v, 'cells': {}}
            for ci, (tag, _t) in enumerate(cols):
                p = outfit_shot(v, tag)
                im = load_cell(p)
                x = LW + ci * CELL_W
                if im:
                    board.paste(im, (x, y))
                    orec['cells'][tag] = True
                else:
                    dr.rectangle([x, y, x + CELL_W - 1, y + CELL_H - 1], outline=(90, 45, 45))
                    dr.text((x + 20, y + CELL_H // 2), 'missing', fill=(210, 90, 90), font=fs)
                    orec['cells'][tag] = False
            urec['outfits'].append(orec)
            y += RH
        man['units'].append(urec)
    out = os.path.join(OUT, 'slot%d_units_board.jpg' % slot)
    board.save(out, quality=90)
    print('slot board', slot, out, board.size)
    return man


def main():
    os.makedirs(OUT, exist_ok=True)
    man = {'units_overview': build_units_overview(), 'slots': {}}
    for s in (0, 1, 2, 3):
        man['slots'][str(s)] = build_slot_board(s)
    with open(os.path.join(OUT, 'board_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
