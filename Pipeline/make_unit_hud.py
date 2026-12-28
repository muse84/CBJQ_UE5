# -*- coding: utf-8 -*-
"""Build 256x256 unit HUD portraits from the unit close-up renders:
  Evidence/m6/character_units/shots/<unit>_s0_cu.png -> Evidence/m6/character_units/portraits/Unit_<unit>.png
Imported to /Game/CBJQ/UI/T_UnitPortrait_<unit> by Pipeline/ue/import_unit_ui.py.
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'Evidence', 'm6', 'character_units', 'shots')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_units', 'portraits')
UNITS = ['girl001', 'girl001a', 'girl001b', 'girl002', 'girl002a', 'girl002b', 'girl007', 'girl007a', 'girl020', 'girl020a']
BOX = (800 - 300, 470 - 300, 800 + 300, 470 + 300)


def main():
    os.makedirs(OUT, exist_ok=True)
    ok = 0
    for u in UNITS:
        src = os.path.join(SHOTS, '%s_s0_cu.png' % u)
        if not os.path.exists(src):
            print('missing', src)
            continue
        im = Image.open(src).convert('RGB')
        crop = im.crop(BOX).resize((256, 256), Image.LANCZOS)
        crop.save(os.path.join(OUT, 'Unit_%s.png' % u))
        ok += 1
    print('portraits', ok, '/', len(UNITS))
    return 0 if ok == len(UNITS) else 1


if __name__ == '__main__':
    sys.exit(main())
