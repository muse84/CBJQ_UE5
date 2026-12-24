"""Generate small HUD skill icon PNGs (not original game icons; stylized placeholders)."""
from PIL import Image, ImageDraw
import os

ROOT = os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5")
OUT = os.path.join(ROOT, "Pipeline", "ue", "hud_src")
os.makedirs(OUT, exist_ok=True)
BODY = {"girl001": (34, 118, 188), "girl002": (82, 170, 214), "girl007": (138, 82, 196)}
ACCENT = {"girl001": (120, 220, 255), "girl002": (225, 245, 255), "girl007": (241, 219, 74)}


def icon(key, accent, symbol):
    size = 128
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, size - 6, size - 6), radius=18, fill=(8, 16, 26, 235), outline=accent + (255,), width=5)
    if symbol == "E":
        # lightning / energy core
        d.ellipse((32, 32, 96, 96), fill=(accent[0] // 3, accent[1] // 3, accent[2] // 3, 255), outline=accent + (255,), width=4)
        d.polygon([(70, 26), (42, 70), (60, 70), (52, 102), (88, 56), (68, 56)], fill=accent + (255,))
    else:
        # burst diamond
        d.polygon([(64, 18), (108, 64), (64, 110), (20, 64)], fill=(accent[0] // 3, accent[1] // 3, accent[2] // 3, 255), outline=accent + (255,))
        d.ellipse((44, 44, 84, 84), fill=accent + (255,))
        d.rectangle((59, 26, 69, 102), fill=(8, 16, 26, 255))
        d.rectangle((26, 59, 102, 69), fill=(8, 16, 26, 255))
    path = os.path.join(OUT, "Skill_%s_%s.png" % (key, symbol))
    im.save(path)
    return path


for cid in ("girl001", "girl002", "girl007"):
    for sym in ("E", "Q"):
        print(icon(cid, ACCENT[cid], sym))
