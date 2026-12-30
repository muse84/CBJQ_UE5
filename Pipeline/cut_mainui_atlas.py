# -*- coding: utf-8 -*-
"""Cut the original main-lobby UI atlas (UI/UI/Mainnew2/Textures/Main.png, exported by export_mainui_assets.py)
into named sprite crops used by the C++ main widget, and rename the main backgrounds.

The 47 sprite rectangles come from connected-component analysis of the atlas (alpha + non-black content,
4-px merge); indices are stable for the current atlas export. Output:
  Evidence/m6/mainmenu/orig/exported/Game/UI/UI/Mainnew2/Sprites/final/<Name>.png
  Evidence/m6/mainmenu/orig/mainui_sprites.json (index -> name / size / rect)
"""
import json
import os
import numpy as np
from PIL import Image

ROOT = r'G:\CBJQ_UE5'
EXP = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'orig', 'exported', 'Game')
ATLAS = os.path.join(EXP, 'UI', 'UI', 'Mainnew2', 'Textures', 'Main.png')
SPR = os.path.join(EXP, 'UI', 'UI', 'Mainnew2', 'Sprites')
FINAL = os.path.join(SPR, 'final')
META = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'orig', 'mainui_sprites.json')
os.makedirs(FINAL, exist_ok=True)

# atlas sprite index (sNNN) -> semantic asset name
NAMES = {
    4: 'T_Main_BannerBlue',     # 266x113 blue banner + star badge
    5: 'T_Main_CloseBtn',       # 34x45 small dark square button
    6: 'T_Main_AvatarFrame',    # 101x99 white frame + blue bar
    7: 'T_Main_BannerGreen',    # 266x113 green banner + triquetra
    8: 'T_Main_BannerPurple',   # 266x113 purple banner + gift
    10: 'T_Main_Emblem',        # 164x156 diamond emblem
    12: 'T_Main_IconEnvelope',  # 70x155 eye/envelope icon
    14: 'T_Main_IconLadder',    # 91x140 directional icon
    15: 'T_Main_PanelWide',     # 237x134 slanted blue panel with two rows
    16: 'T_Main_CornerDark',    # 178x173 dark triangle corner
    17: 'T_Main_BattleBtn',     # 266x113 yellow battle button bar
    19: 'T_Main_PlateWhite',    # 229x81 white plate
    20: 'T_Main_BarSpeaker',    # 236x63 blue speaker bar (公告)
    22: 'T_Main_NotOpen',       # 48x48 yellow X mark
    24: 'T_Main_PanelDark',     # 181x88 dark rounded panel
    25: 'T_Main_IconDevice',    # 89x51 device icon
    26: 'T_Main_BarOrange',     # 276x84 orange doc/pen bar (任务)
    27: 'T_Main_PlateGrey',     # 230x80 grey slanted plate
    29: 'T_Main_IconPhoto',     # 43x34 photo icon (图鉴)
    32: 'T_Main_CardCube',      # 216x114 purple card with cube
    33: 'T_Main_IconList',      # 38x30 list icon (任务)
    34: 'T_Main_IconPeople',    # 43x88 three people (角色)
    36: 'T_Main_DiamondSm',     # 31x30 small diamond
    37: 'T_Main_Diamond',       # 100x100 diamond (currency)
    41: 'T_Main_IconSwap',      # 69x69 cyan double arrow
    42: 'T_Main_IconCube',      # 36x40 cube (背包)
    43: 'T_Main_IconGear',      # 58x117 play/refresh circles (设置)
    46: 'T_Main_DiamondXs',     # 32x32 tiny diamond
}


# extra atlas sprites (Common / Riki sheets) -> named copies in final/ ; (atlas, sprite index) -> name
EXTRA_NAMES = {
    ('Common', 45): 'T_Main_CardFrame',      # 53x82 rounded square frame (blue glow)
    ('Common', 61): 'T_Main_FrameRound',     # 65x65 rounded square outline
    ('Common', 21): 'T_Main_Check',          # 29x19 check mark
    ('Common', 47): 'T_Main_Gear2',          # 50x50 gear
    ('Common', 52): 'T_Main_Cube',           # 46x46 white cube
    ('Common', 34): 'T_Main_EmblemRed',      # 52x42 orange diamond emblem
    ('Common', 37): 'T_Main_EmblemBlue',     # 82x83 blue diamond emblem
    ('Common', 27): 'T_Main_DiamondIcon',    # 98x107 diamond outline icon
    ('Common', 41): 'T_Main_CircleRing',     # 122x122 ring
    ('Common', 36): 'T_Main_SettingGear',    # 78x78 white gear outline (settings button, v4)
    ('Riki', 28): 'T_Main_PlateBlack',       # 167x46 black slanted plate
}


def copy_extra():
    import shutil
    base = os.path.join(SPR, 'extra')
    for (atlas, idx), name in EXTRA_NAMES.items():
        src = os.path.join(base, atlas, '%s_s%03d.png' % (atlas, idx))
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(FINAL, name + '.png'))
        else:
            print('extra missing', src)


def main():
    im = Image.open(ATLAS).convert('RGBA')
    a = np.asarray(im)
    alpha = a[:, :, 3] > 8
    rgb = a[:, :, :3].astype(int).sum(axis=2)
    mask = alpha & (rgb > 12)
    H, W = mask.shape
    K = 4
    small = mask[:H // K * K, :W // K * K].reshape(H // K, K, W // K, K).any(axis=(1, 3))
    dil = small.copy()
    dil[1:, :] |= small[:-1, :]; dil[:-1, :] |= small[1:, :]; dil[:, 1:] |= small[:, :-1]; dil[:, :-1] |= small[:, 1:]
    h, w = dil.shape
    seen = np.zeros_like(dil, dtype=bool)
    boxes = []
    from collections import deque
    for y in range(h):
        for x in range(w):
            if dil[y, x] and not seen[y, x]:
                q = deque([(y, x)]); seen[y, x] = True
                x0 = x1 = x; y0 = y1 = y; cnt = 0
                while q:
                    cy, cx = q.popleft(); cnt += 1
                    if cx < x0: x0 = cx
                    if cx > x1: x1 = cx
                    if cy < y0: y0 = cy
                    if cy > y1: y1 = cy
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and dil[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; q.append((ny, nx))
                if cnt < 3:
                    continue
                X0, X1 = max(0, x0 * K - 2), min(W, (x1 + 1) * K + 2)
                Y0, Y1 = max(0, y0 * K - 2), min(H, (y1 + 1) * K + 2)
                sub = mask[Y0:Y1, X0:X1]
                ys, xs = np.nonzero(sub)
                if len(xs) == 0:
                    continue
                bx0, bx1 = X0 + int(xs.min()), X0 + int(xs.max()) + 1
                by0, by1 = Y0 + int(ys.min()), Y0 + int(ys.max()) + 1
                if bx1 - bx0 < 12 or by1 - by0 < 12:
                    continue
                boxes.append((bx0, by0, bx1, by1))
    boxes.sort(key=lambda b: (b[1] // 48, b[0]))
    out = {'atlas': ATLAS.replace('\\', '/'), 'count': len(boxes), 'sprites': []}
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        crop = im.crop((x0, y0, x1, y1))
        name = NAMES.get(i)
        rec = {'index': i, 'name': name, 'rect': [x0, y0, x1 - x0, y1 - y0]}
        if name:
            crop.save(os.path.join(FINAL, name + '.png'))
        rec['file'] = (name + '.png') if name else None
        out['sprites'].append(rec)
    json.dump(out, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    copy_extra()
    print('sprites', len(boxes), 'named', len(NAMES), '+extra', len(EXTRA_NAMES))


if __name__ == '__main__':
    main()
