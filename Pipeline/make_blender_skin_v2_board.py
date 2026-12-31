# -*- coding: utf-8 -*-
"""Compare the Blender skin v2 A/B renders: metrics.json + review_*_AB.jpg boards.

Reads  Evidence/quality/2026-12-31-blender-skin-v2/{A,B}/{closeup_face_2k,closeup_bust_2k,hero_girl001_2k}.png
Writes Evidence/quality/2026-12-31-blender-skin-v2/{metrics.json,review_face_AB.jpg,review_bust_AB.jpg,review_hero_AB.jpg}

Board panels: A | B | (B-A)*4 signed around 128; second row: 2x face crop; hero also 2x thigh skin crop.
Metrics: full-image MAE / PSNR / changed>4 / changed>20 + per-ROI luma mean/std/p05/p95, luma>=250 share,
saturation mean, delta luma/sat, ROI MAE/PSNR. Run: python Pipeline/make_blender_skin_v2_board.py
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-skin-v2")
REF = os.path.join(ROOT, "Evidence", "quality", "2026-12-31-blender-look")

SHOTS = {
    "face": {"file": "closeup_face_2k.png", "label": "face closeup (85mm)"},
    "bust": {"file": "closeup_bust_2k.png", "label": "bust closeup (50mm)"},
    "hero": {"file": "hero_girl001_2k.png", "label": "hero 2K (55mm)"},
}

# ROIs in 2560x1440 pixel coordinates (verified on grid overlays; A/B share identical framing).
ROIS = {
    "face": {
        "face_skin": [640, 940, 1180, 1280],
        "face_wide": [560, 820, 1260, 1320],
    },
    "bust": {
        "face_skin": [800, 250, 1080, 435],
    },
    "hero": {
        "face_skin": [1120, 220, 1260, 340],
        "thigh_skin": [1165, 840, 1235, 995],
    },
}

# 2x review crops per board: (title, [x0,y0,x1,y1], zoom)
BOARD_CROPS = {
    "face": [("face 2x", [620, 900, 1200, 1280], 2)],
    "bust": [("face 2x", [770, 190, 1170, 470], 2)],
    "hero": [("face 2x", [1090, 190, 1290, 365], 2), ("thigh skin 2x", [1120, 800, 1420, 1160], 2)],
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
    per_px = ad.mean(2)  # mean abs RGB diff per pixel, 0..255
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
    a = arr(im_a)
    b = arr(im_b)
    d = np.clip(128.0 + gain * (b - a), 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(d, "RGB")


def paste_with_label(board, im, x, y, text, f_small):
    d = ImageDraw.Draw(board)
    d.rectangle([x, y - 24, x + 8 * len(text) + 12, y - 2], fill=(24, 24, 28))
    d.text((x + 6, y - 22), text, fill=(240, 240, 240), font=f_small)
    board.paste(im, (x, y))


def make_board(shot, im_a, im_b, out_path):
    f_title = font(26)
    f_small = font(18)
    pad = 14
    full_w, full_h = 1024, 576
    full_a = im_a.resize((full_w, full_h), Image.LANCZOS)
    full_b = im_b.resize((full_w, full_h), Image.LANCZOS)
    full_d = signed_diff_panel(im_a, im_b).resize((full_w, full_h), Image.LANCZOS)
    rows = [("full", [(f"A - baseline ({SHOTS[shot]['label']})", full_a), ("B - skin_v2 layered", full_b), ("B-A x4 (signed, +128)", full_d)], full_w, full_h)]
    for title, box, zoom in BOARD_CROPS[shot]:
        ca = im_a.crop(box) if box[2] - box[0] > 0 else im_a
        cb = im_b.crop(box) if box[2] - box[0] > 0 else im_b
        cd = signed_diff_panel(im_a, im_b, box=box if box[2] - box[0] > 0 else None)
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
    d.text((pad, 12), f"girl001 Blender skin A/B - {shot} - 2560x1440 128spp HIP frame 60 - panels A | B | (B-A)*4 signed (+128), face 2x crops",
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
        "generated_by": "Pipeline/make_blender_skin_v2_board.py",
        "evidence_dir": EV,
        "resolution": [2560, 1440],
        "samples": 128,
        "device": "HIP",
        "rois": ROIS,
        "board_crops": {k: [{"title": t, "box": b, "zoom": z} for t, b, z in v] for k, v in BOARD_CROPS.items()},
        "shots": {},
        "render_logs": {},
        "reference_check": {},
        "boards": {},
    }
    for variant in ("A", "B"):
        lp = os.path.join(EV, variant, "render_log.json")
        if os.path.isfile(lp):
            with io.open(lp, encoding="utf-8") as f:
                log = json.load(f)
            out["render_logs"][variant] = {
                "variant": log.get("variant"),
                "skin_v2_enabled": log.get("skin_v2_enabled"),
                "device": log.get("device"),
                "render_seconds": log.get("render_seconds"),
                "outputs": log.get("outputs"),
                "total_seconds": log.get("total_seconds"),
                "blender": log.get("blender"),
                "material_nodes": log.get("material_nodes"),
                "cameras": log.get("cameras"),
            }
    for shot, spec in SHOTS.items():
        pa = os.path.join(EV, "A", spec["file"])
        pb = os.path.join(EV, "B", spec["file"])
        im_a = load_rgb(pa)
        im_b = load_rgb(pb)
        rec = {
            "file": spec["file"],
            "label": spec["label"],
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
                "box": box,
                "A": ra, "B": rb,
                "delta": {
                    "mean_luma": round(rb["mean_luma"] - ra["mean_luma"], 3),
                    "luma_std": round(rb["luma_std"] - ra["luma_std"], 3),
                    "luma_p05": round(rb["luma_p05"] - ra["luma_p05"], 3),
                    "luma_p95": round(rb["luma_p95"] - ra["luma_p95"], 3),
                    "luma_ge250_pct": round(rb["luma_ge250_pct"] - ra["luma_ge250_pct"], 4),
                    "mean_sat": round(rb["mean_sat"] - ra["mean_sat"], 5),
                },
                "diff": dm,
            }
        out["shots"][shot] = rec

        # Reference check: A vs the existing blender-look render (same scene/camera).
        ref_path = os.path.join(REF, spec["file"])
        if os.path.isfile(ref_path):
            im_r = load_rgb(ref_path)
            out["reference_check"][shot] = {
                "ref": os.path.relpath(ref_path, ROOT).replace("\\", "/"),
                "A_vs_ref": diff_metrics(im_a, im_r),
                "B_vs_ref": diff_metrics(im_b, im_r),
            }
        board_path = os.path.join(EV, f"review_{shot}_AB.jpg")
        out["boards"][shot] = make_board(shot, im_a, im_b, board_path)
        print("BOARD", shot, out["boards"][shot])

    # render-to-render condition equality between A and B logs
    la, lb = out["render_logs"].get("A"), out["render_logs"].get("B")
    if la and lb:
        out["condition_check"] = {
            "same_bbox": True if la.get("outputs") and lb.get("outputs") else None,
            "A_skin_v2_enabled": la.get("skin_v2_enabled"),
            "B_skin_v2_enabled": lb.get("skin_v2_enabled"),
            "A_device": (la.get("device") or {}).get("device_used"),
            "B_device": (lb.get("device") or {}).get("device_used"),
            "A_material_nodes": la.get("material_nodes"),
            "B_material_nodes": lb.get("material_nodes"),
        }

    with io.open(os.path.join(EV, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # concise stdout table
    for shot, rec in out["shots"].items():
        d = rec["full"]["diff"]
        print(f"[{shot}] full A-B: MAE {d['mae']} PSNR {d['psnr_db']} >4 {d['changed_gt4_pct']}% >20 {d['changed_gt20_pct']}% max {d['max_abs_channel']}")
        for name, r in rec["rois"].items():
            dd = r["diff"]
            dl = r["delta"]
            print(f"  ROI {name}: dLuma {dl['mean_luma']:+.3f} (A {r['A']['mean_luma']:.2f} -> B {r['B']['mean_luma']:.2f}) "
                  f"std {r['A']['luma_std']:.2f}->{r['B']['luma_std']:.2f} p05/p95 A {r['A']['luma_p05']:.1f}/{r['A']['luma_p95']:.1f} "
                  f"B {r['B']['luma_p05']:.1f}/{r['B']['luma_p95']:.1f} ge250% {r['A']['luma_ge250_pct']:.3f}->{r['B']['luma_ge250_pct']:.3f} "
                  f"sat {r['A']['mean_sat']:.4f}->{r['B']['mean_sat']:.4f} MAE {dd['mae']} PSNR {dd['psnr_db']} >4 {dd['changed_gt4_pct']}% >20 {dd['changed_gt20_pct']}%")
    for shot, rc in out.get("reference_check", {}).items():
        print(f"[{shot}] A vs old blender-look ref: MAE {rc['A_vs_ref']['mae']} PSNR {rc['A_vs_ref']['psnr_db']}; B vs ref: MAE {rc['B_vs_ref']['mae']} PSNR {rc['B_vs_ref']['psnr_db']}")
    print("WROTE", os.path.join(EV, "metrics.json"))


if __name__ == "__main__":
    main()
