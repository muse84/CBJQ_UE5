"""Compare two upscaler preset-shot directories (e.g. OpenSR vs FSR).

Usage: python Pipeline/compare_upscaler_shots.py <baseline_dir> <candidate_dir> [out.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"G:\CBJQ_UE5")


def laplacian_var(gray: np.ndarray) -> float:
    g = gray.astype(np.float32) / 255.0
    lap = (
        -4.0 * g[1:-1, 1:-1]
        + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    )
    return float(lap.var() * 255.0 * 255.0)


def compare(a_path: Path, b_path: Path) -> dict:
    a = np.asarray(Image.open(a_path).convert("RGB"), dtype=np.float32)
    b = np.asarray(Image.open(b_path).convert("RGB"), dtype=np.float32)
    if a.shape != b.shape:
        raise ValueError(f"size mismatch: {a_path} {a.shape} vs {b_path} {b.shape}")
    diff = np.abs(a - b)
    mse = float(np.mean((a - b) ** 2))
    psnr = float("inf") if mse == 0 else float(10.0 * np.log10(255.0 * 255.0 / mse))
    ga = np.asarray(Image.open(a_path).convert("L"))
    gb = np.asarray(Image.open(b_path).convert("L"))
    sa, sb = laplacian_var(ga), laplacian_var(gb)
    return {
        "width": int(a.shape[1]),
        "height": int(a.shape[0]),
        "mae": round(float(diff.mean()), 4),
        "psnr_db": round(psnr, 4),
        "sharpness_a": round(sa, 4),
        "sharpness_b": round(sb, 4),
        "sharpness_b_over_a": round(sb / sa, 4) if sa > 0 else None,
        "mean_luma_a": round(float(ga.mean()), 3),
        "mean_luma_b": round(float(gb.mean()), 3),
    }


def main() -> int:
    a_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Evidence/m6/upscale_backends/opensr"
    b_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "Evidence/m6/upscale_backends/fsr"
    out = dict(a_dir=str(a_dir), b_dir=str(b_dir), styles={})
    for name in ("realistic", "original"):
        ap, bp = a_dir / f"{name}.png", b_dir / f"{name}.png"
        if ap.exists() and bp.exists():
            out["styles"][name] = compare(ap, bp)
    out_path = Path(sys.argv[3]) if len(sys.argv) > 3 else b_dir / "compare_vs_opensr.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
