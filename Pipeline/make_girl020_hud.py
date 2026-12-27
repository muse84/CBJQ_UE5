# -*- coding: utf-8 -*-
"""Build the girl020 HUD portrait source (256x256) from our own girl020 close-up render.
Output: Pipeline/ue/hud_src/Portrait_Girl020.png ; imported by Pipeline/ue/import_girl020_ui.py to
/Game/CBJQ/UI/T_Portrait_Girl020. Same naming convention as Pipeline/make_hud_portraits.py.
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_girl020', 'raw', 'girl020_s0_cu.png')
OUT = os.path.join(ROOT, 'Pipeline', 'ue', 'hud_src', 'Portrait_Girl020.png')
# 1600x900 close-up: face centred around (800, 470); square crop around head+shoulders.
BOX = (800 - 300, 470 - 300, 800 + 300, 470 + 300)


def main():
    if not os.path.exists(SRC):
        print('missing closeup render:', SRC)
        return 1
    im = Image.open(SRC).convert('RGB')
    crop = im.crop(BOX).resize((256, 256), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    crop.save(OUT)
    print('portrait', OUT, crop.size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
