"""Generate soft-edge VFX sprite textures (glow, spark, smoke, ring) into Pipeline/ue/vfx_src.

Small deterministic RGBA PNGs (256x256) imported by Pipeline/ue/m5_build_assets.py into
/Game/CBJQ/VFX/Textures and used by the textured VFX materials (additive glow/spark/ring,
translucent smoke).  They replace the old BasicShapes pure-colour spheres.
"""
import os
import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ue", "vfx_src")
os.makedirs(OUT, exist_ok=True)
N = 256
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
u = (xx + 0.5) / N * 2.0 - 1.0
v = (yy + 0.5) / N * 2.0 - 1.0
r = np.sqrt(u * u + v * v)


def save(name, alpha, rgb=None):
    a = np.clip(alpha, 0.0, 1.0)
    if rgb is None:
        # Premultiply the white sprite by its alpha: additive materials sample RGB only, so the
        # soft edge must live in RGB as well as in the alpha channel (otherwise quads are solid).
        rgb = np.repeat(a[:, :, None], 3, axis=2)
    arr = np.dstack([np.clip(rgb, 0.0, 1.0), a])
    img = Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), "RGBA")
    path = os.path.join(OUT, name)
    img.save(path)
    print(name, os.path.getsize(path), "alphaMean", round(float(a.mean()), 4))


# 1) Soft radial glow: hot core + wide halo, zero at the border.
glow = np.clip(np.exp(-(r * 2.6) ** 2) * 0.75 + np.clip(1.0 - r, 0.0, 1.0) ** 2.4 * 0.55, 0.0, 1.0)
glow *= np.clip((1.0 - r) / 0.08, 0.0, 1.0)
save("vfx_glow.png", glow)

# 2) Four-point spark: bright core, long thin horizontal/vertical streaks + faint diagonals.
ax, ay = np.abs(u), np.abs(v)
core = np.exp(-((u * u + v * v) * 90.0))
streak_h = np.exp(-(ay * 42.0)) * np.exp(-(ax * 2.1) ** 2)
streak_v = np.exp(-(ax * 42.0)) * np.exp(-(ay * 2.1) ** 2)
du = (u + v) * 0.7071
dv = (u - v) * 0.7071
diag = (np.exp(-(np.abs(du) * 60.0)) * np.exp(-(dv * 3.4) ** 2)
        + np.exp(-(np.abs(dv) * 60.0)) * np.exp(-(du * 3.4) ** 2)) * 0.45
spark = np.clip(core * 1.15 + streak_h * 0.95 + streak_v * 0.95 + diag * 0.55, 0.0, 1.0)
spark *= np.clip((1.0 - r) / 0.06, 0.0, 1.0)
save("vfx_spark.png", spark)

# 3) Smoke puff: multi-octave low-frequency noise masked by a soft radial falloff.
rng = np.random.default_rng(20261225)


def octave(size, blur):
    small = rng.random((size, size)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), "L").resize((N, N), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img).astype(np.float32) / 255.0


noise = octave(6, 14) * 0.55 + octave(12, 8) * 0.30 + octave(24, 4) * 0.15
noise = (noise - noise.min()) / max(1e-5, float(noise.max() - noise.min()))
mask = np.clip(1.0 - r, 0.0, 1.0) ** 1.35 * np.clip((1.0 - r) / 0.22, 0.0, 1.0)
smoke = np.clip((noise * 1.25 - 0.18) * mask * 1.55, 0.0, 1.0)
save("vfx_smoke.png", smoke)

# 4) Energy ring: bright thin band with soft inner/outer glow and slight angular variation.
ang = np.arctan2(v, u)
band = np.exp(-((r - 0.76) / 0.045) ** 2)
halo = np.exp(-((r - 0.76) / 0.12) ** 2) * 0.38
ripple = 1.0 + 0.16 * np.sin(ang * 6.0) + 0.08 * np.sin(ang * 13.0 + 1.7)
ring = np.clip((band + halo) * ripple, 0.0, 1.0)
ring *= np.clip((1.0 - r) / 0.05, 0.0, 1.0)
save("vfx_ring.png", ring)
print("vfx textures written to", OUT)
