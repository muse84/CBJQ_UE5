# -*- coding: utf-8 -*-
"""Compare the AI-upscale-2 A/B renders (v2 textures vs AI 4x ALL skin textures): metrics + boards.

A = skin_v2 material + Evidence/quality/2026-12-31-blender-skin-v2/textures (original 1024/512)
B = same material + Evidence/quality/2026-12-31-blender-ai-upscale-2/B_textures
    (albedo = round1 AI 4K; Normal/Pore/FinePore/RoughC/Detail/Blood/OilMask = round2 AI 4x + normal normalize)
Only variable: the 14 skin_v2 textures (same ROIs / board crops as round1 for direct comparison).

Reads  EV/{A,B}/{closeup_face_2k,closeup_bust_2k,hero_girl001_2k}.png + render_log.json
Writes EV/{metrics.json,review_face_AB.jpg,review_bust_AB.jpg,review_hero_AB.jpg}
Run: python Pipeline/make_blender_ai_upscale2_board.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-ai-upscale-2")
V2 = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-skin-v2")
R1 = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-ai-upscale")

SHOTS = {
    "face": {"file": "closeup_face_2k.png", "label": "face closeup (85mm)"},
    "bust": {"file": "closeup_bust_2k.png", "label": "bust closeup (50mm)"},
    "hero": {"file": "hero_girl001_2k.png", "label": "hero 2K (55mm)"},
}

# ROIs identical to round1 / skin_v2 report (2560x1440 pixel coords).
ROIS = {
    "face": {
        "face_skin": [640, 940, 1180, 1280],
        "face_wide": [560, 820, 1260, 1320],
        "face_skin_pure": [700, 1060, 1160, 1270],
    },
    "bust": {
        "face_skin": [800, 250, 1080, 435],
        "face_skin_pure": [850, 275, 1050, 420],
    },
    "hero": {
        "face_skin": [1120, 220, 1260, 340],
        "thigh_skin": [1165, 840, 1235, 995],
    },
}

BOARD_CROPS = {
    "face": [("face 2x", [620, 900, 1220, 1320], 2), ("cheek/nose/lips 3x", [800, 1000, 1080, 1250], 3)],
    "bust": [("face 2x", [780, 190, 1180, 470], 2), ("face 3x", [830, 250, 1090, 440], 3)],
    "hero": [("face 2x", [1090, 190, 1290, 365], 2), ("face 3x", [1110, 210, 1270, 350], 3),
             ("thigh skin 2x", [1120, 800, 1420, 1160], 2), ("thigh skin 3x", [1150, 820, 1290, 1010], 3)],
}

FONT_PATH = r"C:\Windows\Fonts\arial.ttf"


def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def load_rgb(path):
    return Image.open(path).convert("RGB")


def arr(im):
    return np.asarray(im).astype(np.float32)


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def hf_metrics(a):
    L = luma(a)
    lap = L[1:-1, 1:-1] * 4.0 - L[:-2, 1:-1] - L[2:, 1:-1] - L[1:-1, :-2] - L[1:-1, 2:]
    lap_rms = float(np.sqrt((lap ** 2).mean()))
    L8 = Image.fromarray(np.clip(L, 0, 255).astype(np.uint8), "L")
    blur = np.asarray(L8.filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32)
    hp = L - blur
    hp_rms = float(np.sqrt((hp ** 2).mean()))
    grad = float((np.abs(np.diff(L, axis=1)).mean() + np.abs(np.diff(L, axis=0)).mean()) * 0.5)
    return {"lap_rms": round(lap_rms, 4), "hp_rms_sigma2": round(hp_rms, 4), "grad_mean": round(grad, 4)}


def stats(im, box=None):
    x0, y0, x1, y1 = box if box else (0, 0, im.width, im.height)
    a = arr(im.crop((x0, y0, x1, y1))) if box else arr(im)
    L = luma(a)
    mx = a.max(2)
    mn = a.min(2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    return {
        "mean_rgb": [round(float(v), 3) for v in a.reshape(-1, 3).mean(0)],
        "mean_luma": round(float(L.mean()), 3),
        "luma_std": round(float(L.std()), 3),
        "luma_p05": round(float(np.percentile(L, 5)), 3),
        "luma_p95": round(float(np.percentile(L, 95)), 3),
        "luma_ge250_pct": round(float((L >= 250.0).mean() * 100.0), 4),
        "luma_ge250_px": int((L >= 250.0).sum()),
        "mean_sat": round(float(sat.mean()), 5),
        "hf": hf_metrics(a),
    }


def diff_metrics(im_a, im_b, box=None):
    if box:
        x0, y0, x1, y1 = box
        a = arr(im_a.crop((x0, y0, x1, y1)))
        b = arr(im_b.crop((x0, y0, x1, y1)))
    else:
        a = arr(im_a)
        b = arr(im_b)
    ad = np.abs(a - b)
    per_px = ad.mean(2)
    mae = float(ad.mean())
    mse = float(((a - b) ** 2).mean())
    psnr = float(10.0 * np.log10((255.0 ** 2) / max(mse, 1e-12)))
    return {
        "mae": round(mae, 4),
        "psnr_db": round(psnr, 3),
        "changed_gt4_pct": round(float((per_px > 4.0).mean() * 100.0), 4),
        "changed_gt20_pct": round(float((per_px > 20.0).mean() * 100.0), 4),
        "max_abs_channel": int(ad.max()),
    }


def signed_diff_panel(im_a, im_b, box=None, gain=4):
    if box:
        im_a = im_a.crop(box)
        im_b = im_b.crop(box)
    d = np.clip(128.0 + gain * (arr(im_b) - arr(im_a)), 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(d, "RGB")


def paste_with_label(board, im, x, y, text, f_small):
    d = ImageDraw.Draw(board)
    d.rectangle([x, y - 24, x + 8 * len(text) + 12, y - 2], fill=(24, 24, 28))
    d.text((x + 6, y - 22), text, fill=(240, 240, 240), font=f_small)
    board.paste(im, (x, y))


def make_board(shot, im_a, im_b, out_path):
    f_title = font(24)
    f_small = font(17)
    pad = 14
    full_w, full_h = 1024, 576
    rows = [("full", [
        (f"A - skin_v2 + original 1K/512 textures ({SHOTS[shot]['label']})", im_a.resize((full_w, full_h), Image.LANCZOS)),
        ("B - skin_v2 + AI 4x ALL skin textures (albedo r1, normal/rough/detail/blood/oil r2)", im_b.resize((full_w, full_h), Image.LANCZOS)),
        ("B-A x4 (signed, +128)", signed_diff_panel(im_a, im_b).resize((full_w, full_h), Image.LANCZOS)),
    ], full_w, full_h)]
    for title, box, zoom in BOARD_CROPS[shot]:
        ca, cb = im_a.crop(box), im_b.crop(box)
        cd = signed_diff_panel(im_a, im_b, box=box)
        cw, ch = ca.width * zoom, ca.height * zoom
        rows.append((title, [
            (f"A - {title}", ca.resize((cw, ch), Image.LANCZOS)),
            (f"B - {title}", cb.resize((cw, ch), Image.LANCZOS)),
            (f"B-A x4 - {title}", cd.resize((cw, ch), Image.LANCZOS)),
        ], cw, ch))
    board_w = max(3 * r[2] + 2 * pad + 2 * pad for r in rows)
    board_h = 52 + sum(r[3] + 34 + pad for r in rows) + pad
    board = Image.new("RGB", (board_w, board_h), (16, 16, 20))
    d = ImageDraw.Draw(board)
    d.text((pad, 12), f"girl001 Blender AI-upscale-2 A/B - {shot} - 2560x1440 128spp HIP frame 60 - ALL skin textures AI 4x (albedo r1 + normal/rough/detail/blood/oil r2) - A | B | (B-A)*4",
           fill=(245, 245, 245), font=f_title)
    y = 52
    for row_title, panels, pw, ph in rows:
        x = pad
        for label, pim in panels:
            paste_with_label(board, pim, x, y + 26, label, f_small)
            x += pw + pad
        y += ph + 34 + pad
    board.save(out_path, quality=92, subsampling=1)
    return {"file": os.path.basename(out_path), "size": [board_w, board_h], "bytes": os.path.getsize(out_path)}


def main():
    out = {
        "generated_by": "Pipeline/make_blender_ai_upscale2_board.py",
        "evidence_dir": EV,
        "resolution": [2560, 1440],
        "samples": 128,
        "device": "HIP",
        "single_variable": "ALL 14 skin_v2 textures replaced by AI 4x versions (albedo = round1 AI 4K; Normal/Pore/FinePore/RoughC/Detail/Blood/OilMask = round2 AI 4x, normals re-normalized); material params/scene unchanged",
        "rois": ROIS,
        "board_crops": {k: [{"title": t, "box": b, "zoom": z} for t, b, z in v] for k, v in BOARD_CROPS.items()},
        "textures": {},
        "render_logs": {},
        "shots": {},
        "reference_check": {},
        "boards": {},
    }
    for name, p in (("round2_textures_manifest", os.path.join(EV, "textures", "manifest.json")),
                    ("round2_b_textures_manifest", os.path.join(EV, "B_textures", "manifest.json")),
                    ("round1_ai_manifest", os.path.join(R1, "textures", "ai_upscale_manifest.json")),
                    ("v2_textures_manifest", os.path.join(V2, "textures", "manifest.json"))):
        if os.path.isfile(p):
            with io.open(p, encoding="utf-8") as f:
                out["textures"][name] = json.load(f)
    for variant in ("A", "B"):
        lp = os.path.join(EV, variant, "render_log.json")
        if os.path.isfile(lp):
            with io.open(lp, encoding="utf-8") as f:
                log = json.load(f)
            out["render_logs"][variant] = {
                "variant": log.get("variant"),
                "skin_v2_enabled": log.get("skin_v2_enabled"),
                "tex_dir": log.get("tex_dir"),
                "device": log.get("device"),
                "render_seconds": log.get("render_seconds"),
                "outputs": log.get("outputs"),
                "total_seconds": log.get("total_seconds"),
                "blender": log.get("blender"),
                "material_nodes": {k: v for k, v in (log.get("material_nodes") or {}).items() if "girl001" in k},
                "diffuse_images": log.get("diffuse_images") or {},
                "cameras": log.get("cameras"),
                "bbox_min": log.get("bbox_min"),
                "bbox_max": log.get("bbox_max"),
            }
    for shot, spec in SHOTS.items():
        pa, pb = os.path.join(EV, "A", spec["file"]), os.path.join(EV, "B", spec["file"])
        im_a, im_b = load_rgb(pa), load_rgb(pb)
        rec = {
            "file": spec["file"], "label": spec["label"],
            "A": {"path": os.path.relpath(pa, ROOT).replace("\\", "/"), "size": list(im_a.size), "bytes": os.path.getsize(pa)},
            "B": {"path": os.path.relpath(pb, ROOT).replace("\\", "/"), "size": list(im_b.size), "bytes": os.path.getsize(pb)},
            "full": {"A": stats(im_a), "B": stats(im_b), "delta": {}, "diff": diff_metrics(im_a, im_b)},
            "rois": {},
        }
        sa, sb = stats(im_a), stats(im_b)
        rec["full"]["delta"] = {
            "mean_luma": round(sb["mean_luma"] - sa["mean_luma"], 3),
            "luma_std": round(sb["luma_std"] - sa["luma_std"], 3),
            "mean_sat": round(sb["mean_sat"] - sa["mean_sat"], 5),
            "luma_ge250_pct": round(sb["luma_ge250_pct"] - sa["luma_ge250_pct"], 4),
        }
        for name, box in ROIS[shot].items():
            ra, rb = stats(im_a, box), stats(im_b, box)
            dm = diff_metrics(im_a, im_b, box)
            rec["rois"][name] = {
                "box": box, "A": ra, "B": rb,
                "delta": {
                    "mean_luma": round(rb["mean_luma"] - ra["mean_luma"], 3),
                    "luma_std": round(rb["luma_std"] - ra["luma_std"], 3),
                    "luma_p05": round(rb["luma_p05"] - ra["luma_p05"], 3),
                    "luma_p95": round(rb["luma_p95"] - ra["luma_p95"], 3),
                    "luma_ge250_pct": round(rb["luma_ge250_pct"] - ra["luma_ge250_pct"], 4),
                    "mean_sat": round(rb["mean_sat"] - ra["mean_sat"], 5),
                    "hp_rms": round(rb["hf"]["hp_rms_sigma2"] - ra["hf"]["hp_rms_sigma2"], 4),
                    "lap_rms": round(rb["hf"]["lap_rms"] - ra["hf"]["lap_rms"], 4),
                    "grad_mean": round(rb["hf"]["grad_mean"] - ra["hf"]["grad_mean"], 4),
                },
                "hf_ratio_B_over_A": {
                    "hp_rms_sigma2": round(rb["hf"]["hp_rms_sigma2"] / max(ra["hf"]["hp_rms_sigma2"], 1e-6), 4),
                    "lap_rms": round(rb["hf"]["lap_rms"] / max(ra["hf"]["lap_rms"], 1e-6), 4),
                    "grad_mean": round(rb["hf"]["grad_mean"] / max(ra["hf"]["grad_mean"], 1e-6), 4),
                },
                "diff": dm,
            }
        out["shots"][shot] = rec

        refs = {}
        ref_v2 = os.path.join(V2, "B", spec["file"])
        if os.path.isfile(ref_v2):
            im_r = load_rgb(ref_v2)
            refs["ref_v2_B"] = {"ref": os.path.relpath(ref_v2, ROOT).replace("\\", "/"),
                                "A_vs_ref": diff_metrics(im_a, im_r), "B_vs_ref": diff_metrics(im_b, im_r)}
        ref_r1 = os.path.join(R1, "B", spec["file"])
        if os.path.isfile(ref_r1):
            im_r1 = load_rgb(ref_r1)
            refs["ref_round1_B"] = {"ref": os.path.relpath(ref_r1, ROOT).replace("\\", "/"),
                                    "A_vs_ref": diff_metrics(im_a, im_r1), "B_vs_ref": diff_metrics(im_b, im_r1)}
        out["reference_check"][shot] = refs
        out["boards"][shot] = make_board(shot, im_a, im_b, os.path.join(EV, f"review_{shot}_AB.jpg"))
        print("BOARD", shot, out["boards"][shot])

    la, lb = out["render_logs"].get("A"), out["render_logs"].get("B")
    if la and lb:
        # summarize the loaded skin texture sizes per variant (proof B loaded 4096/2048 versions)
        def sizes(log):
            agg = {}
            for k, v in (log.get("diffuse_images") or {}).items():
                mat, node = k.split(" :: ", 1)
                key = node.split(":")[0].strip() + " | " + os.path.basename(v["filepath"])
                agg[key] = {"size": v["size"], "filepath": v["filepath"]}
            return dict(sorted(agg.items()))
        out["condition_check"] = {
            "A_tex_dir": la.get("tex_dir"), "B_tex_dir": lb.get("tex_dir"),
            "A_device": (la.get("device") or {}).get("device_used"), "B_device": (lb.get("device") or {}).get("device_used"),
            "A_loaded_textures": sizes(la), "B_loaded_textures": sizes(lb),
            "same_bbox": (la.get("bbox_min"), la.get("bbox_max")) == (lb.get("bbox_min"), lb.get("bbox_max")),
            "same_cameras": la.get("cameras") == lb.get("cameras"),
            "same_material_nodes": la.get("material_nodes") == lb.get("material_nodes"),
            "A_skin_v2_enabled": la.get("skin_v2_enabled"), "B_skin_v2_enabled": lb.get("skin_v2_enabled"),
        }

    with io.open(os.path.join(EV, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    for shot, rec in out["shots"].items():
        d = rec["full"]["diff"]
        print(f"[{shot}] full A-B: MAE {d['mae']} PSNR {d['psnr_db']} >4 {d['changed_gt4_pct']}% >20 {d['changed_gt20_pct']}% max {d['max_abs_channel']}")
        for name, r in rec["rois"].items():
            dd, dl, hr = r["diff"], r["delta"], r["hf_ratio_B_over_A"]
            print(f"  ROI {name}: dLuma {dl['mean_luma']:+.3f} (A {r['A']['mean_luma']:.2f} -> B {r['B']['mean_luma']:.2f}) "
                  f"std {r['A']['luma_std']:.2f}->{r['B']['luma_std']:.2f} sat {r['A']['mean_sat']:.4f}->{r['B']['mean_sat']:.4f} "
                  f"ge250% {r['A']['luma_ge250_pct']:.3f}->{r['B']['luma_ge250_pct']:.3f} "
                  f"MAE {dd['mae']} PSNR {dd['psnr_db']} >4 {dd['changed_gt4_pct']}% >20 {dd['changed_gt20_pct']}% "
                  f"| HF hpRMS A {r['A']['hf']['hp_rms_sigma2']:.3f} B {r['B']['hf']['hp_rms_sigma2']:.3f} ratio {hr['hp_rms_sigma2']} lap ratio {hr['lap_rms']}")
    for shot, refs in out.get("reference_check", {}).items():
        for rk, rc in refs.items():
            print(f"[{shot}] {rk}: A vs ref MAE {rc['A_vs_ref']['mae']} PSNR {rc['A_vs_ref']['psnr_db']} | B vs ref MAE {rc['B_vs_ref']['mae']} PSNR {rc['B_vs_ref']['psnr_db']}")
    print("WROTE", os.path.join(EV, "metrics.json"))


if __name__ == "__main__":
    main()
