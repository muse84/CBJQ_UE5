# -*- coding: utf-8 -*-
"""Copy the girl001 skin texture set used by SkinC/weak MIs into the evidence textures/ dir.

Sources are the existing local PNGs under Evidence/m6 (exported/derived from the UE assets
/Game/CBJQ/Characters/girl001/Derived/* and /Game/Girl001/ColorLookdev/Textures/*).
Writes textures/manifest.json with sha256 + channel stats.
"""
import hashlib
import io
import json
import os
import shutil

import numpy as np
from PIL import Image

ROOT = r"G:\CBJQ_UE5"
EV = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-skin-v2")
OUT = os.path.join(EV, "textures")
M6 = os.path.join(ROOT, "Evidence", "m6")
PSK = os.path.join(M6, "blender_pilot", "src", "psk")

FILES = [
    # (dst name, src path, role, slot, colorspace, gamma_preencoded, ue_asset)
    ("face01_d.png", os.path.join(M6, "character_materials", "src_tex", "T_girl001_face01_d.png"),
     "DiffuseTex", "face", "sRGB", False, "/Game/Girl001/ColorLookdev/Textures/T_girl001_face01_d"),
    # IMPORTANT: the baseline A path (pilot_common.TextureLibrary) resolves 'girl001_body00_d' to the
    # girl001_01 copy first (sorted rglob -> 'girl001_01_...' < 'girl001_body01_...'). To keep A/B a pure
    # material comparison, B uses the SAME body diffuse pixels as A.
    ("body00_d.png", os.path.join(PSK, "girl001_01_body01_skm", "Game", "Characters", "Girl", "girl001_01", "girl001_body00_d.png"),
     "DiffuseTex", "body (same as A TextureLibrary first-match)", "sRGB", False,
     "pilot src: girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png (A first-match)"),
    # Reference only (not wired into B): UE SkinC weak body MI DiffuseTex T_girl001_body00_d (brighter/warmer).
    ("body00_d_ue_girl001.png", os.path.join(M6, "character_materials", "src_tex", "T_girl001_body00_d.png"),
     "DiffuseTex (reference, unused)", "body UE MI", "sRGB", False, "/Game/Girl001/ColorLookdev/Textures/T_girl001_body00_d"),
    ("face_skin_n.png", os.path.join(M6, "character_materials", "src_tex", "T_girl001_face01_skin_n.png"),
     "NormalTex", "face", "Non-Color", False, "/Game/Girl001/ColorLookdev/Textures/T_girl001_face01_skin_n"),
    ("body00_n.png", os.path.join(M6, "character_materials", "src_tex", "T_girl001_body00_n.png"),
     "NormalTex", "body", "Non-Color", False, "/Game/Girl001/ColorLookdev/Textures/T_girl001_body00_n"),
    ("face_blood_r.png", os.path.join(M6, "character_materials", "derived_src", "T_Char_girl001_FaceBlood_r.png"),
     "BloodMaskTex", "face", "Non-Color+pow2.2", True, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_FaceBlood_r"),
    ("body_blood_r.png", os.path.join(M6, "character_materials", "derived_src", "T_Char_girl001_BodyBlood_r.png"),
     "BloodMaskTex", "body", "Non-Color+pow2.2", True, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_BodyBlood_r"),
    ("face_detail_d.png", os.path.join(M6, "character_life", "derived_src", "T_Char_girl001_FaceDetail_d.png"),
     "DetailAlbedoTex", "face+body (MI uses FaceDetail_d for both)", "Non-Color+pow2.2", True,
     "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_FaceDetail_d"),
    ("face_roughc_weak_r.png", os.path.join(M6, "realism_pilot", "skin_c", "rough_src", "T_Char_girl001_FaceRoughC_weak_r.png"),
     "RoughnessTex", "face", "Non-Color+pow2.2", True, "/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_FaceRoughC_weak_r"),
    ("body_roughc_weak_r.png", os.path.join(M6, "realism_pilot", "skin_c", "rough_src", "T_Char_girl001_BodyRoughC_weak_r.png"),
     "RoughnessTex", "body", "Non-Color+pow2.2", True, "/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_BodyRoughC_weak_r"),
    ("oilmask_r.png", os.path.join(M6, "character_life", "derived_src", "T_Char_girl001_OilMask_r.png"),
     "OilMaskTex", "face+body", "Non-Color+pow2.2", True, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_OilMask_r"),
    ("face_pore_n.png", os.path.join(M6, "character_materials", "derived_src", "T_Char_girl001_Pore_n.png"),
     "PoreNormalTex", "face", "Non-Color", False, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_Pore_n"),
    ("body_pore_n.png", os.path.join(M6, "character_materials", "derived_src", "T_Char_girl001_BodyPore_n.png"),
     "PoreNormalTex", "body", "Non-Color", False, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_BodyPore_n"),
    ("face_porefine_n.png", os.path.join(M6, "character_life", "derived_src", "T_Char_girl001_PoreFine_n.png"),
     "FinePoreNormalTex", "face", "Non-Color", False, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_PoreFine_n"),
    ("body_porefine_n.png", os.path.join(M6, "character_life", "derived_src", "T_Char_girl001_BodyPoreFine_n.png"),
     "FinePoreNormalTex", "body", "Non-Color", False, "/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_BodyPoreFine_n"),
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {"textures": [], "notes": []}
    for dst, src, role, slot, cs, gamma_enc, ue in FILES:
        if not os.path.isfile(src):
            raise SystemExit("missing source " + src)
        d = os.path.join(OUT, dst)
        shutil.copyfile(src, d)
        im = Image.open(d)
        a = np.asarray(im).astype(np.float32) / 255.0
        lin = a ** 2.2 if gamma_enc else a
        st = {
            "file": dst, "role": role, "slot": slot, "source_png": src,
            "source_rel": os.path.relpath(src, ROOT).replace("\\", "/"),
            "ue_asset": ue, "blender_colorspace": cs, "gamma_preencoded_2p2": gamma_enc,
            "mode": im.mode, "size": list(im.size), "bytes": os.path.getsize(d),
            "sha256": sha256(d),
            "encoded_mean_rgb": [round(float(x), 4) for x in a.reshape(-1, a.shape[-1]).mean(0)],
            "linear_mean_rgb": [round(float(x), 4) for x in lin.reshape(-1, lin.shape[-1]).mean(0)],
            "linear_p05_p50_p95": [round(float(x), 4) for x in np.percentile(lin.reshape(-1, lin.shape[-1]) if lin.ndim == 3 else lin.reshape(-1), [5, 50, 95])],
        }
        manifest["textures"].append(st)
        print("COPIED", dst, st["mode"], st["size"], st["bytes"], "sha", st["sha256"][:12])

    # sanity: blender src diffuse/normal vs src_tex copies (A path uses the blender pilot src files)
    pairs = [
        (os.path.join(PSK, "Game", "Characters", "Girl", "girl001", "girl001_face01_d.png"), "face01_d.png"),
        (os.path.join(PSK, "girl001_01_body01_skm", "Game", "Characters", "Girl", "girl001_01", "girl001_body00_d.png"), "body00_d.png"),
        (os.path.join(PSK, "girl001_body01_skm", "Game", "Characters", "Girl", "girl001", "girl001_body00_n.png"), "body00_n.png"),
    ]
    manifest["a_path_src_check"] = []
    for p, dst in pairs:
        if os.path.isfile(p):
            same = sha256(p) == sha256(os.path.join(OUT, dst))
            ia = np.asarray(Image.open(p).convert("RGBA")).astype(np.int16)
            ib = np.asarray(Image.open(os.path.join(OUT, dst)).convert("RGBA")).astype(np.int16)
            px_same = bool(ia.shape == ib.shape and int(np.abs(ia - ib).max()) == 0)
            manifest["a_path_src_check"].append({"blender_src": p, "v2_tex": dst, "sha256_equal": same, "pixels_equal": px_same})
            print("SRC_CHECK", dst, "sha_equal", same, "pixels_equal", px_same)
    manifest["notes"] = [
        "All 14 PNGs come from existing Evidence/m6 local PNG sources (no new UE export was necessary); "
        "each source_rel PNG corresponds to the UE asset named in ue_asset and the MI texture slot mapping "
        "recorded in Evidence/quality/2026-12-31-round05-skin/skin_probe.json (SkinC/weak MIs).",
        "Exactly as in the UE pipeline, *_r masks, FaceDetail_d and OilMask are stored gamma-preencoded (v^(1/2.2)); "
        "Blender loads them as Non-Color and applies POWER 2.2 to recover linear values (mirrors UE sRGB decode).",
        "FaceDetail_d is shared by face and body MIs in UE (SkinC weak MIs point both slots at T_Char_girl001_FaceDetail_d).",
        "BODY DIFFUSE QUIRK: pilot_common.TextureLibrary.png('girl001_body00_d') first-matches "
        "girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png (mean RGB 199/163/153), which is what baseline A "
        "renders. The UE SkinC weak body MI actually uses T_girl001_body00_d (mean RGB 228/173/157, kept here as "
        "body00_d_ue_girl001.png, unused). B uses the A-matching copy so A/B isolates the material change only.",
    ]
    with io.open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("WROTE", os.path.join(OUT, "manifest.json"))


if __name__ == "__main__":
    main()
