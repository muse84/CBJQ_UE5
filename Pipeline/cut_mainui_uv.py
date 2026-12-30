# -*- coding: utf-8 -*-
"""Cut original UI sprites with exact PaperSprite BakedSourceUV/Dimension (Evidence/m6/mainmenu/v8/sprite_uv.json).
Replaces connected-component cutting of cut_mainui_atlas.py for all sprites present in the UV table; the old
T_Main_* connected-component crops are kept as fallback (legacy names not in the Frames table).
Run: python Pipeline/cut_mainui_uv.py [--out <dir>]"""
import argparse, glob, json, os
from PIL import Image

ROOT = r'G:\CBJQ_UE5'
UVT = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'v8', 'sprite_uv.json')
DEFAULT_ATLASS = {
    'Mainnew2/Textures/Main.': os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'orig', 'exported', 'Game', 'UI', 'UI', 'Mainnew2', 'Textures', 'Main.png'),
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'v8', 'frames_uv'))
    ap.add_argument('--all-atlases', action='store_true')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    uv = json.load(open(UVT, encoding='utf-8'))['sprites']
    imgs = {}
    n = 0
    for s in uv:
        atlas = None
        for key, path in DEFAULT_ATLASS.items():
            if key in s['atlas']:
                atlas = path
        if atlas is None:
            if not args.all_atlases:
                continue
            continue
        if atlas not in imgs:
            imgs[atlas] = Image.open(atlas).convert('RGBA')
        x, y = s['uv']; w, h = s['dim']
        if w <= 0 or h <= 0:
            continue
        imgs[atlas].crop((x, y, x + w, y + h)).save(os.path.join(args.out, s['name'] + '.png'))
        n += 1
    print('uv sprites cut', n, '->', args.out)

if __name__ == '__main__':
    main()
