# -*- coding: utf-8 -*-
"""Round AI-upscale-2: AI 4x upscale of ALL non-albedo skin_v2 textures + normal post-process.

Inputs : Evidence/quality/2026-12-31-blender-skin-v2/textures/  (14 skin_v2 PNGs, A set)
         Evidence/quality/2026-12-31-blender-ai-upscale/textures/ai4x_{face01_d,body00_d}.png (round1 albedo, reused)
Outputs: Evidence/quality/2026-12-31-blender-ai-upscale-2/textures/  (ai4x_* final PNGs + manifest.json)
         Evidence/quality/2026-12-31-blender-ai-upscale-2/B_textures/ (skin_v2 filenames -> AI versions + manifest.json)
         _work/ai_raw/ (raw Real-ESRGAN RGBA output, untouched)
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import time

import numpy as np
from PIL import Image

ROOT = r"G:\CBJQ_UE5"
V2 = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-skin-v2", "textures")
R1 = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-ai-upscale")
EV = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-ai-upscale-2")
OUT = os.path.join(EV, "textures")
B_DIR = os.path.join(EV, "B_textures")
RAW = os.path.join(EV, "_work", "ai_raw")
EXE = r"D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe"
MODEL = "realesrgan-x4plus-anime"

# name in skin_v2/textures -> (role, kind, output name)
SPEC = [
    ("face01_d.png", "DiffuseTex face", "reuse_albedo", "ai4x_face01_d.png"),
    ("body00_d.png", "DiffuseTex body", "reuse_albedo", "ai4x_body00_d.png"),
    ("face_skin_n.png", "NormalTex face", "normal", "ai4x_face_skin_n.png"),
    ("body00_n.png", "NormalTex body", "normal", "ai4x_body00_n.png"),
    ("face_blood_r.png", "BloodMaskTex face", "gray", "ai4x_face_blood_r.png"),
    ("body_blood_r.png", "BloodMaskTex body", "gray", "ai4x_body_blood_r.png"),
    ("face_detail_d.png", "DetailAlbedoTex (face+body)", "rgb", "ai4x_face_detail_d.png"),
    ("face_roughc_weak_r.png", "RoughnessTex face (RoughC weak)", "gray", "ai4x_face_roughc_weak_r.png"),
    ("body_roughc_weak_r.png", "RoughnessTex body (RoughC weak)", "gray", "ai4x_body_roughc_weak_r.png"),
    ("oilmask_r.png", "OilMaskTex (face+body)", "gray", "ai4x_oilmask_r.png"),
    ("face_pore_n.png", "PoreNormalTex face", "normal", "ai4x_face_pore_n.png"),
    ("body_pore_n.png", "PoreNormalTex body", "normal", "ai4x_body_pore_n.png"),
    ("face_porefine_n.png", "FinePoreNormalTex face", "normal", "ai4x_face_porefine_n.png"),
    ("body_porefine_n.png", "FinePoreNormalTex body", "normal", "ai4x_body_porefine_n.png"),
]
ALBEDO_REUSE = {
    "face01_d.png": os.path.join(R1, "textures", "ai4x_face01_d.png"),
    "body00_d.png": os.path.join(R1, "textures", "ai4x_body00_d.png"),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def normal_stats(arr_u8):
    """arr_u8: HxWx3 uint8 encoded 0..255 -> vector stats in DirectX convention (R=X, G=Y, B=Z)."""
    v = arr_u8[..., :3].astype(np.float32) / 255.0 * 2.0 - 1.0
    L = np.sqrt((v * v).sum(axis=2))
    xy = np.stack([v[..., 0], v[..., 1]], axis=-1)
    return {
        "mean_len": round(float(L.mean()), 4), "std_len": round(float(L.std()), 4),
        "min_len": round(float(L.min()), 4), "max_len": round(float(L.max()), 4),
        "x_std": round(float(v[..., 0].std()), 4), "y_std": round(float(v[..., 1].std()), 4),
        "xy_std": round(float(xy.std()), 4),
        "mean_xyz": [round(float(v[..., i].mean()), 4) for i in range(3)],
        "mean_G_u8": round(float(arr_u8[..., 1].mean()), 3),
        "frac_G_gt128": round(float((arr_u8[..., 1] > 128).mean()), 4),
        "z_lt0_frac": round(float((v[..., 2] < 0).mean()), 5),
    }


def load_rgb(im):
    return np.asarray(im.convert("RGB"))


def stats_vs_src(post_im, src_im, kind):
    """Downscale the post-processed output to the source size and compare (no manual color fixes applied)."""
    src = load_rgb(src_im).astype(np.float32)
    down_im = post_im.convert("RGB").resize(src_im.size, Image.LANCZOS)
    down = np.asarray(down_im).astype(np.float32)
    d = down - src
    rec = {
        "downscaled_mae_vs_src": round(float(np.abs(d).mean()), 3),
        "downscaled_dmean_rgb": [round(float(x), 3) for x in d.reshape(-1, 3).mean(0)],
        "downscaled_maxabs": int(np.abs(d).max()),
    }
    if kind != "normal":
        rec["mean_shift_flag_gt3"] = bool(np.abs(d.reshape(-1, 3).mean(0)).max() > 3.0)
    rec["src_mean_rgb"] = [round(float(x), 3) for x in src.reshape(-1, 3).mean(0)]
    rec["post_mean_rgb"] = [round(float(x), 3) for x in load_rgb(post_im).astype(np.float32).reshape(-1, 3).mean(0)]
    return rec


def main():
    for d in (OUT, B_DIR, RAW):
        os.makedirs(d, exist_ok=True)
    manifest = {
        "round": "2026-12-31-blender-ai-upscale-2",
        "tool": "realesrgan-ncnn-vulkan (20220424 windows, v0.2.5.0 release zip)",
        "tool_exe": EXE, "model": MODEL, "scale": 4, "flags": "-s 4 -f png",
        "input_dir": V2, "output_dir": OUT,
        "albedo_reused_from_round1": ALBEDO_REUSE,
        "normal_postprocess": "decode DirectX RGB->xyz (v = u8/255*2-1), normalize to unit length, encode back (v*0.5+0.5)*255 round; alpha=255; no green flip (DirectX G=Y- kept; Blender material flips G at sampling)",
        "files": [],
    }
    b_manifest = {"A_dir": V2, "B_dir": B_DIR, "files": {}, "notes": []}
    for name, role, kind, out_name in SPEC:
        src_p = os.path.join(V2, name)
        out_p = os.path.join(OUT, out_name)
        src_im = Image.open(src_p)
        rec = {"name": name, "role": role, "kind": kind, "out_file": out_name,
               "src_size": list(src_im.size), "src_mode": src_im.mode, "src_bytes": os.path.getsize(src_p),
               "src_sha256": sha(src_p)}
        if kind == "reuse_albedo":
            r1p = ALBEDO_REUSE[name]
            shutil.copyfile(r1p, out_p)
            im = Image.open(out_p)
            rec.update({"action": "reused from round1 AI 4K albedo", "reused_from": r1p,
                        "out_size": list(im.size), "out_mode": im.mode, "out_bytes": os.path.getsize(out_p),
                        "out_sha256": sha(out_p), "postprocess": "none (round1 output, RGBA as produced)"})
        else:
            raw_p = os.path.join(RAW, name.replace(".png", "_raw.png"))
            t0 = time.perf_counter()
            cmd = [EXE, "-i", src_p, "-o", raw_p, "-n", MODEL, "-s", "4", "-f", "png"]
            pr = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            dt = round(time.perf_counter() - t0, 2)
            raw_im = Image.open(raw_p)
            rec.update({"cmd": cmd, "exit_code": pr.returncode, "wall_seconds": dt,
                        "raw_size": list(raw_im.size), "raw_mode": raw_im.mode, "raw_bytes": os.path.getsize(raw_p),
                        "raw_sha256": sha(raw_p)})
            if kind == "normal":
                raw_rgb = load_rgb(raw_im)
                v = raw_rgb.astype(np.float32) / 255.0 * 2.0 - 1.0
                L = np.sqrt((v * v).sum(axis=2, keepdims=True))
                v = v / np.maximum(L, 1e-6)
                enc = np.clip(np.round((v * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
                h, w = enc.shape[:2]
                if src_im.mode == "RGBA":
                    out_arr = np.dstack([enc, np.full((h, w, 1), 255, np.uint8)])
                    Image.fromarray(out_arr, "RGBA").save(out_p)
                else:
                    Image.fromarray(enc, "RGB").save(out_p)
                post_im = Image.open(out_p)
                rec["postprocess"] = "normalize RGB vectors (DirectX) to unit length; alpha=255; mode " + src_im.mode
                rec["normal_stats"] = {
                    "src": normal_stats(load_rgb(src_im)),
                    "ai_raw_unnormalized": normal_stats(raw_rgb),
                    "post_normalized": normal_stats(load_rgb(post_im)),
                }
            elif kind == "gray":
                gray = raw_im.convert("L")
                gray.save(out_p)
                post_im = Image.open(out_p)
                rec["postprocess"] = "AI raw RGBA -> L (ITU-R 601 luma), clamp via uint8, single-channel L mode kept"
            elif kind == "rgb":
                raw_im.convert("RGB").save(out_p)
                post_im = Image.open(out_p)
                rec["postprocess"] = "AI raw RGBA -> RGB (alpha dropped), RGB mode kept, no gamma/tone change"
            else:
                raise RuntimeError(kind)
            rec.update({"out_size": list(post_im.size), "out_mode": post_im.mode, "out_bytes": os.path.getsize(out_p),
                        "out_sha256": sha(out_p), "vs_src": stats_vs_src(post_im, src_im, kind)})
            if kind == "gray":
                # also record gray-channel identity of raw output (R vs G vs B equality)
                ra = np.asarray(raw_im.convert("RGB")).astype(np.int16)
                rec["raw_channel_maxdiff_R_G_B"] = [int(np.abs(ra[..., 0] - ra[..., 1]).max()), int(np.abs(ra[..., 0] - ra[..., 2]).max())]
        manifest["files"].append(rec)
        bdst = os.path.join(B_DIR, name)
        shutil.copyfile(out_p, bdst)
        b_manifest["files"][name] = {
            "role": role, "kind": kind, "A_sha256": rec["src_sha256"], "B_sha256": sha(bdst),
            "B_bytes": os.path.getsize(bdst), "B_size": rec["out_size"], "B_mode": rec["out_mode"],
            "source_ai_file": out_name, "changed": sha(bdst) != rec["src_sha256"],
        }
        vs = rec.get("vs_src", {})
        print("OK", name, "->", out_name, rec["out_size"], rec["out_mode"], rec["out_bytes"], "sec", rec.get("wall_seconds", "-"),
              "exit", rec.get("exit_code", "-"), "dmean", vs.get("downscaled_dmean_rgb"), "mae", vs.get("downscaled_mae_vs_src"),
              "flag", vs.get("mean_shift_flag_gt3"))
        if kind == "normal":
            ns = rec["normal_stats"]
            print("   NORMAL src len", ns["src"]["mean_len"], "xy_std", ns["src"]["xy_std"], "| raw len", ns["ai_raw_unnormalized"]["mean_len"],
                  "| post len", ns["post_normalized"]["mean_len"], "xy_std", ns["post_normalized"]["xy_std"],
                  "meanG src/raw/post", ns["src"]["mean_G_u8"], ns["ai_raw_unnormalized"]["mean_G_u8"], ns["post_normalized"]["mean_G_u8"],
                  "fracG>128 src/post", ns["src"]["frac_G_gt128"], ns["post_normalized"]["frac_G_gt128"])

    b_manifest["notes"] = [
        "B_textures = all 14 skin_v2 textures for the skin_v2 material; albedo = round1 AI 4K, other 12 = round2 AI 4x + postprocess.",
        "Everything else (pilot_common.py skin_params, scene/lights/cameras/pose/sampling in render_ai_upscale_ab.py) is unchanged; "
        "the only variable vs A (Evidence/quality/2026-12-31-blender-skin-v2/textures) is the 14 skin textures.",
    ]
    with io.open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    with io.open(os.path.join(B_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(b_manifest, f, ensure_ascii=False, indent=2)
    print("WROTE", os.path.join(OUT, "manifest.json"))
    print("WROTE", os.path.join(B_DIR, "manifest.json"))
    print("SWAPPED", sum(1 for v in b_manifest["files"].values() if v["changed"]), "of", len(b_manifest["files"]))


if __name__ == "__main__":
    main()
