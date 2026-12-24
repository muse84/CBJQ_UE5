import json, os, glob, hashlib, subprocess
import numpy as np
from PIL import Image

EV = r"G:\CBJQ_UE5\Evidence\opensr"
EXT = r"G:\CBJQ_UE5\ReferenceCache\opensr\upstream_v0.1.4\extracted"
DLSS = r"D:\cbjq\game\Game\snowbreak\game\Game\Binaries\Win64\nvngx_dlss.dll"
PRESETS = {0: "K", 1: "L", 2: "M"}

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def version_info(p):
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"(Get-Item '{p}').VersionInfo.FileVersion"],
        capture_output=True, text=True).stdout.strip()
    return out

# Convert selected raws to PNG (tonemapped) and compute stats for all saved raws
runs = []
for p in sorted(glob.glob(os.path.join(EV, "*.json"))):
    base = os.path.basename(p)
    if base in ("check.json", "report.json"):
        continue
    with open(p, encoding="utf-8") as f:
        r = json.load(f)
    img_stats = []
    tag = r["tag"]
    ow, oh = r["output_width"], r["output_height"]
    for idx, fn in enumerate(r.get("saved_raw", [])):
        raw_path = os.path.join(EV, fn)
        if not os.path.exists(raw_path):
            continue
        arr = np.fromfile(raw_path, dtype=np.float16).reshape(oh, ow, 4)
        rgb = arr[..., :3].astype(np.float32)
        finite = bool(np.isfinite(arr).all())
        nan_cnt = int(np.isnan(arr).sum())
        mean_v = float(np.nanmean(np.where(np.isfinite(rgb), rgb, 0)))
        var_v = float(np.var(rgb[np.isfinite(rgb)])) if np.isfinite(rgb).any() else 0.0
        entry = {"file": fn, "finite": finite, "nan_count": nan_cnt,
                 "mean_linear_rgb": round(mean_v, 5), "variance_rgb": round(var_v, 6)}
        # Save 4 PNGs for K_q, and 2 per other run (last accumulation frame + reset)
        want_png = (tag == "K_q" and idx in (0, 1, 3)) or (tag != "K_q" and idx in (3, 4))
        if want_png:
            c = np.clip(np.nan_to_num(rgb, nan=0.0), 0.0, None)
            t = c / (1.0 + c)  # Reinhard tonemap
            srgb = np.where(t <= 0.0031308, 12.92 * t, 1.055 * np.power(np.maximum(t, 0), 1 / 2.4) - 0.055)
            png_name = fn.replace(".rgba16f", ".png")
            Image.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(EV, png_name))
            entry["png"] = png_name
        img_stats.append(entry)
    r["image_checks"] = img_stats
    # Keep non-zero gpu timestamps note; steady percentiles computed in C++
    r["image_ok"] = bool(img_stats) and all(s["finite"] and s["nan_count"] == 0 and s["mean_linear_rgb"] > 0.001 and s["variance_rgb"] > 1e-5 for s in img_stats)
    r["ok"] = bool(r.get("ok")) and r["image_ok"]
    runs.append(r)

with open(os.path.join(EV, "check.json"), encoding="utf-8") as f:
    check = json.load(f)

by_preset = {}
for pid, name in PRESETS.items():
    pr = [r for r in runs if r["preset"] == pid]
    by_preset[name] = {
        "ok": all(r["ok"] for r in pr) and len(pr) > 0,
        "runs": [{k: r[k] for k in ("tag", "ok", "render_width", "render_height", "output_width", "output_height",
                                    "create_ms", "steady_frames_measured", "gpu_ms_p50", "gpu_ms_p95",
                                    "gpu_ms_avg_steady", "gpu_ms_average_info", "gpu_ms_parts_avg",
                                    "network_width", "network_height", "image_ok", "last_error_end", "fail_error")}
                 for r in pr]
    }

all_ok = check.get("ok", False) and all(v["ok"] for v in by_preset.values())
report = {
    "ok": all_ok,
    "summary": ("PASS: Check + presets K/L/M all succeeded at 1280x720->1920x1080 (Quality) and 1920x1080->1920x1080, "
                "32 frames + OSR_FRAME_RESET each" if all_ok else "PARTIAL: see presets breakdown"),
    "stage": "phase0 OpenSR standalone offscreen D3D12 verification (no game injection, no ReShade/OptiScaler)",
    "environment": {
        "gpu": check.get("adapter_name"), "vendor_id": check.get("vendor_id"), "device_id": check.get("device_id"),
        "adapter_luid_hex": check.get("adapter_luid_hex"),
        "amd_driver_version_reported_by_user": "26.12.1",
        "compiler": "MinGW g++ (x86_64-w64-mingw32, C++17, static libgcc/libstdc++/winpthread)",
        "api_header": "opensr_api.h tag v0.1.4 (SHA256 " + sha256(r"G:\CBJQ_UE5\Tools\OpenSRProbe\opensr_api.h") + ")",
        "opensr_abi_version": check.get("api_abi"),
    },
    "check": check,
    "binaries": {
        "OpenSrRuntime_dll_version_info": version_info(os.path.join(EXT, "OpenSrRuntime.dll")) or "(no version resource)",
        "OpenSrRuntime_sha256": sha256(os.path.join(EXT, "OpenSrRuntime.dll")),
        "nvngx_dlss_path": DLSS,
        "nvngx_dlss_version": version_info(DLSS),
        "nvngx_dlss_sha256": sha256(DLSS),
        "weights_note": "Runtime message: weights found by content from nvngx_dlss.dll (message mentions 'other build of 310.9.16' while file version resource is 310.8.0.0; Check and all presets accepted it).",
        "imports_of_OpenSrRuntime": ["vulkan-1.dll", "d3d12.dll", "dxgi.dll", "SHELL32.dll", "ole32.dll", "bcrypt.dll",
                                      "KERNEL32.dll", "GDI32.dll", "ADVAPI32.dll", "CFGMGR32.dll"],
        "runtime_deps_present": True,
    },
    "config_used": {
        "flags": "OSR_CREATE_HDR | OSR_CREATE_MV_LOW_RES | OSR_CREATE_AUTO_EXPOSURE (header: HDR and MV_LOW_RES required in this build)",
        "color": "RGBA16F linear HDR (pow(sRGB,2.2) gradient + HDR boxes + checker/grid edges)",
        "depth": "R32_FLOAT (normal Z, 0.1..0.95)", "motion": "RG16_FLOAT zero (current->previous), mv_scale=1, jitter Halton-like +/-0.625 px",
        "output": "RGBA16F UNORDERED_ACCESS, copied to READBACK buffer after fence wait",
        "data_dir": EXT + "\\opensr (folder directly containing .spv; header default is <dll_dir>\\opensr)",
        "cache_dir": r"G:\CBJQ_UE5\Generated\opensr_cache", "options": 0,
    },
    "presets": by_preset,
    "runs_detail": runs,
    "unverified": [
        "In-game hooking/injection and real game frame content (out of scope for stage 0)",
        "Non-zero motion vectors / camera translation accuracy (motion tested at 0)",
        "Visual image-quality comparison against DLSS output (no reference captured)",
        "Vulkan host backend (OsrApi2 / ABI 2), OSR_CREATE_DEPTH_INVERTED, MV_JITTERED, explicit 1x1 exposure texture",
        "L/M OSR_OPTION_FAST and FILTER_FAST option variants (options=0 used)",
    ],
    "license_note": "Repository licensing: MIT-PERMISSION grants permission only to three named individuals; other users are under GPL-3.0-or-later (opensr_api.h SPDX-License-Identifier: GPL-3.0-or-later). Personal local testing on this machine is permitted and was performed; redistribution/use outside that scope is subject to GPL-3.0-or-later.",
}
with open(os.path.join(EV, "report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
print("report ok =", report["ok"])
for k, v in by_preset.items():
    print(k, v["ok"], [(x["tag"], round(x["gpu_ms_p50"], 3), round(x["gpu_ms_p95"], 3), round(x["create_ms"], 0), x["image_ok"]) for x in v["runs"]])
