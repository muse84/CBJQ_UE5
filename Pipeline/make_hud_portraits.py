from PIL import Image
import os
src = r"G:\CBJQ_UE5\Evidence\m4_opensr\opensr\shots\m4_opensr_lineup_static.png"
im = Image.open(src).convert("RGB")
print("size", im.size)
boxes = {
    "Portrait_Girl001": (272, 105, 528, 361),
    "Portrait_Girl002": (1152, 92, 1408, 348),
    "Portrait_Girl007": (2079, 139, 2335, 395),
}
outdir = r"G:\CBJQ_UE5\Pipeline\ue\hud_src"
for name, box in boxes.items():
    crop = im.crop(box).resize((256, 256), Image.LANCZOS)
    crop.save(os.path.join(outdir, name + ".png"))
m = Image.new("RGB", (256 * 3, 256))
for i, name in enumerate(boxes):
    m.paste(Image.open(os.path.join(outdir, name + ".png")), (i * 256, 0))
m.save(r"G:\CBJQ_UE5\Evidence\m6\hud_portraits_preview.png")
print("done")
