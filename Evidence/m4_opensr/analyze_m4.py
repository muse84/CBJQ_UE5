import csv, json, math, os, statistics
from pathlib import Path

from PIL import Image

ROOT = Path(r"G:\CBJQ_UE5\Evidence\m4_opensr")
OUT = ROOT / "analysis.json"

STEPS = [
    "lineup_static",
    "closeup_girl001",
    "pan_right",
    "switch_slot0",
    "switch_slot1",
    "switch_slot2",
]


def pct(values, p):
    if not values:
        return None
    s = sorted(values)
    i = (len(s) - 1) * p
    lo = int(math.floor(i))
    hi = int(math.ceil(i))
    if lo == hi:
        return s[lo]
    return s[lo] * (hi - i) + s[hi] * (i - lo)


def pixel_stats(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    pixels = list(im.getdata())
    n = len(pixels)
    mean = [sum(p[c] for p in pixels) / n for c in range(3)]
    chroma = sum((max(p) - min(p)) for p in pixels) / n
    nonblack = sum(1 for p in pixels if max(p) > 8) / n
    return {"path": str(path), "size": [w, h], "bytes": path.stat().st_size,
            "meanRGB": [round(x, 2) for x in mean], "meanChroma": round(chroma, 2),
            "nonblackFrac": round(nonblack, 4)}


def compare(a_path, b_path):
    a = Image.open(a_path).convert("RGB")
    b = Image.open(b_path).convert("RGB")
    if a.size != b.size:
        return {"error": "size-mismatch", "a": a.size, "b": b.size}
    pa, pb = list(a.getdata()), list(b.getdata())
    n = len(pa)
    abs_sum = 0
    sq_sum = 0
    over8 = 0
    over32 = 0
    for x, y in zip(pa, pb):
        ds = [abs(x[c] - y[c]) for c in range(3)]
        m = max(ds)
        if m > 8:
            over8 += 1
        if m > 32:
            over32 += 1
        abs_sum += sum(ds) / 3.0
        sq_sum += sum(d * d for d in ds)
    mae = abs_sum / n
    mse = sq_sum / (n * 3)
    psnr = 99.0 if mse == 0 else 10.0 * math.log10(255.0 * 255.0 / mse)
    return {"mae": round(mae, 3), "psnr": round(psnr, 3),
            "frac_gt8": round(over8 / n, 4), "frac_gt32": round(over32 / n, 4)}


def main():
    result = {"csv": None, "tsr": {}, "opensr": {}, "compare": {}}
    csv_path = ROOT / "opensr" / "opensr_timing.csv"
    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        gl = [float(r["gpu_ms_last"]) for r in rows if r["gpu_ms_last"]]
        ga = [float(r["gpu_ms_avg"]) for r in rows if r["gpu_ms_avg"]]
        nonzero = [v for v in gl if v > 0]
        rcs = sorted(set(r["eval_rc"] for r in rows))
        result["csv"] = {
            "path": str(csv_path), "bytes": csv_path.stat().st_size,
            "rows": len(rows), "columns": list(rows[0].keys()) if rows else [],
            "gpu_ms_last_nonzero": len(nonzero),
            "gpu_ms_last_mean": round(statistics.mean(nonzero), 4) if nonzero else None,
            "gpu_ms_last_p50": round(pct(nonzero, 0.5), 4) if nonzero else None,
            "gpu_ms_last_p95": round(pct(nonzero, 0.95), 4) if nonzero else None,
            "gpu_ms_last_max": round(max(nonzero), 4) if nonzero else None,
            "gpu_ms_avg_nonzero": len([v for v in ga if v > 0]),
            "eval_rc_values": rcs,
            "eval_rc_nonzero": sum(1 for r in rows if r["eval_rc"] not in ("0", "0.0", "")),
            "first5": rows[:5],
            "last3": rows[-3:],
        }
    for mode in ("tsr", "opensr"):
        for step in STEPS:
            p = ROOT / mode / "shots" / f"m4_{mode}_{step}.png"
            if p.exists():
                result[mode][step] = pixel_stats(p)
    for step in STEPS:
        pa = ROOT / "tsr" / "shots" / f"m4_tsr_{step}.png"
        pb = ROOT / "opensr" / "shots" / f"m4_opensr_{step}.png"
        if pa.exists() and pb.exists():
            result["compare"][step] = compare(pa, pb)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
