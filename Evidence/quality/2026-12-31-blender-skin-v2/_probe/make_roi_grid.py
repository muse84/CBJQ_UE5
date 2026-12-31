# -*- coding: utf-8 -*-
"""Debug helper: draw a 100px grid on the A renders (half size) + save candidate ROI crops."""
import os
from PIL import Image, ImageDraw, ImageFont

EV = r"G:\CBJQ_UE5\Evidence\quality\2026-12-31-blender-skin-v2"
TMP = os.path.join(EV, "_probe")

CAND = {
    "face": {"face_skin": (620, 900, 1180, 1260), "cheek": (700, 950, 1100, 1160)},
    "bust": {"face_skin": (790, 220, 1130, 440)},
    "hero": {"face_skin": (1120, 220, 1260, 340), "thigh_skin": (1140, 820, 1380, 1130)},
}
FILES = {"face": "closeup_face_2k.png", "bust": "closeup_bust_2k.png", "hero": "hero_girl001_2k.png"}
try:
    font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 18)
except Exception:
    font = ImageFont.load_default()

for shot, fn in FILES.items():
    im = Image.open(os.path.join(EV, "A", fn)).convert("RGB")
    g = im.copy()
    d = ImageDraw.Draw(g)
    for x in range(0, im.width, 100):
        d.line([(x, 0), (x, im.height)], fill=(255, 255, 0) if x % 500 else (255, 80, 80), width=1)
        d.text((x + 3, 3), str(x), fill=(255, 255, 0), font=font)
    for y in range(0, im.height, 100):
        d.line([(0, y), (im.width, y)], fill=(255, 255, 0) if y % 500 else (255, 80, 80), width=1)
        d.text((3, y + 3), str(y), fill=(255, 255, 0), font=font)
    for name, box in CAND[shot].items():
        d.rectangle(box, outline=(0, 255, 255), width=3)
    g.resize((1280, 720), Image.LANCZOS).save(os.path.join(TMP, f"grid_{shot}.jpg"), quality=90)
    for name, box in CAND[shot].items():
        im.crop(box).save(os.path.join(TMP, f"roi_{shot}_{name}.png"))
    print("wrote", shot)
