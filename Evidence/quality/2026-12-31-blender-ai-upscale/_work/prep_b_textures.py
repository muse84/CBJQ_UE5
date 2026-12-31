# -*- coding: utf-8 -*-
"""Build B_textures/ (skin_v2 material texture dir with ONLY albedo swapped to the AI 4x versions).

A dir = Evidence/quality/2026-12-31-blender-skin-v2/textures (unchanged v2 textures)
B dir = Evidence/quality/2026-12-31-blender-ai-upscale/B_textures:
    face01_d.png, body00_d.png  <- AI 4x (realesrgan-x4plus-anime)
    every other skin_v2 texture <- byte-identical copy from the A dir
Also writes B_textures/manifest.json recording per-file hashes and the single-variable diff.
"""
import hashlib
import io
import json
import os
import shutil

from PIL import Image

ROOT = r"G:\CBJQ_UE5"
A_DIR = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-skin-v2", "textures")
EV = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-ai-upscale")
AI_DIR = os.path.join(EV, "textures")
B_DIR = os.path.join(EV, "B_textures")

USED = ["face01_d.png", "body00_d.png", "face_skin_n.png", "body00_n.png", "face_blood_r.png", "body_blood_r.png",
        "face_detail_d.png", "face_roughc_weak_r.png", "body_roughc_weak_r.png", "oilmask_r.png",
        "face_pore_n.png", "body_pore_n.png", "face_porefine_n.png", "body_porefine_n.png"]
SWAP = {"face01_d.png": "ai4x_face01_d.png", "body00_d.png": "ai4x_body00_d.png"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    os.makedirs(B_DIR, exist_ok=True)
    rec = {"A_dir": A_DIR, "B_dir": B_DIR, "files": {}, "swapped": SWAP, "single_variable": "albedo only: face01_d.png + body00_d.png -> AI 4x"}
    for fn in USED:
        src_a = os.path.join(A_DIR, fn)
        dst = os.path.join(B_DIR, fn)
        if fn in SWAP:
            ai = os.path.join(AI_DIR, SWAP[fn])
            shutil.copyfile(ai, dst)
            im = Image.open(dst)
            rec["files"][fn] = {"A_sha256": sha(src_a), "B_sha256": sha(dst), "B_source": ai,
                                "B_size": list(im.size), "B_bytes": os.path.getsize(dst), "swapped": True}
        else:
            shutil.copyfile(src_a, dst)
            rec["files"][fn] = {"A_sha256": sha(src_a), "B_sha256": sha(dst), "swapped": False}
            assert rec["files"][fn]["A_sha256"] == rec["files"][fn]["B_sha256"], fn
    with io.open(os.path.join(B_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    for fn, r in rec["files"].items():
        print(("SWAP " if r["swapped"] else "same ") + fn, r["B_sha256"][:12], r.get("B_size", ""))
    print("WROTE", os.path.join(B_DIR, "manifest.json"))


if __name__ == "__main__":
    main()
