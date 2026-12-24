"""Build the M6 delivery manifest from tracked files and evidence reports.

Pure standard library; safe to run any time. Writes Evidence/m6/build_manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5"))
OUT = Path(os.environ.get("CBJQ_MANIFEST_OUT", str(ROOT / "Evidence" / "m6" / "build_manifest.json")))
UE_ROOT = Path(os.environ.get("UE_ENGINE_ROOT", r"D:\Epic Games\UE_5.9\UE_5.9"))
UPROJECT = ROOT / "CBJQ" / "CBJQ.uproject"


def run_git(*args: str) -> str:
    try:
        p = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception as exc:  # pragma: no cover - diagnostics only
        return f"<git error: {exc}>"


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(rel: str):
    path = ROOT / rel
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return {"_error": str(exc)}


def summarize_run_summary(rel: str):
    data = load_json(rel)
    if not isinstance(data, dict):
        return None
    runs = []
    raw_runs = data.get("runs", data.get("results", []))
    for r in raw_runs if isinstance(raw_runs, list) else []:
        if not isinstance(r, dict):
            continue
        rep = r.get("reportObj") if isinstance(r.get("reportObj"), dict) else {}
        runs.append({
            "label": r.get("label"),
            "ok": r.get("ok"),
            "exitCode": r.get("processExit", r.get("exitCode")),
            "logicalSeconds": r.get("logicalSeconds", rep.get("logicalSeconds")),
            "wallSeconds": r.get("wallSeconds"),
            "kills": rep.get("kills"),
            "shots": rep.get("shots"),
            "hits": rep.get("hits"),
            "materialSlotsChecked": rep.get("materialSlotsChecked"),
            "materialFallbackCount": rep.get("materialFallbackCount"),
        })
    return {
        "path": rel,
        "ok": data.get("ok"),
        "count": data.get("count", data.get("runCount", len(runs))),
        "timeScale": data.get("timeScale"),
        "runs": runs,
    }


def main() -> int:
    tracked = [line for line in run_git("ls-files", "-z").split("\0") if line]
    files = []
    total_bytes = 0
    for rel in tracked:
        p = ROOT / rel
        if not p.is_file():
            files.append({"path": rel, "missing": True})
            continue
        size = p.stat().st_size
        total_bytes += size
        files.append({"path": rel, "size": size, "sha256": file_sha256(p)})

    evidence_root = ROOT / "Evidence"
    evidence_groups = []
    if evidence_root.exists():
        for child in sorted(evidence_root.iterdir()):
            if child.is_dir():
                all_files = [f for f in child.rglob("*") if f.is_file()]
                evidence_groups.append({
                    "name": child.name,
                    "fileCount": len(all_files),
                    "bytes": sum(f.stat().st_size for f in all_files),
                })

    automation = load_json("Evidence/automation/index.json") or {}
    cook = load_json("Evidence/m6/cook/cook_report.json") or {}
    audit = load_json("Evidence/m6/full_audit/audit.json") or {}
    map_build = load_json("Evidence/m6/map_build.json") or {}

    usage = shutil.disk_usage(ROOT)
    manifest = {
        "schema": "cbjq-m6-build-manifest/1",
        "generatedAt": datetime.now().astimezone().isoformat(timespec="seconds"),
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": sys.version.split()[0],
        },
        "project": {
            "root": str(ROOT),
            "uproject": str(UPROJECT),
            "engineRoot": str(UE_ROOT),
            "engineVersion": "5.9.0" if (UE_ROOT / "Engine" / "Build" / "Build.version").exists() else "unknown",
            "maps": ["/Game/Maps/L_Dev_Lookdev", "/Game/Maps/L_M5_Mission", "/Game/Maps/L_M5_Mission_Original"],
            "gameMode": "/Script/CBJQ.CBJQMissionGameMode",
        },
        "git": {
            "head": run_git("rev-parse", "HEAD"),
            "branch": run_git("branch", "--show-current") or "(detached)",
            "lastCommit": run_git("log", "-1", "--format=%h %s"),
            "dirtyEntries": [l for l in run_git("status", "--porcelain").splitlines() if l],
        },
        "workspace": {
            "trackedFileCount": len(tracked),
            "trackedBytes": total_bytes,
            "files": files,
        },
        "diskFreeBytes": {
            "g": usage.free,
        },
        "evidenceGroups": evidence_groups,
        "verified": {
            "automation": {
                "path": "Evidence/automation/index.json",
                "succeeded": automation.get("succeeded"),
                "failed": automation.get("failed"),
                "total": automation.get("succeeded", 0) + automation.get("failed", 0) if automation else None,
            },
            "cook": {
                "path": "Evidence/m6/cook/cook_report.json",
                "ok": cook.get("ok"),
                "processExit": cook.get("processExit"),
                "cookedAssetFileCount": cook.get("cookedAssetFileCount"),
                "cookedPackagesFromLog": cook.get("cookedPackagesFromLog"),
                "errorLineCount": cook.get("errorLineCount"),
                "fallbackLogHitCount": cook.get("fallbackLogHitCount"),
                "missingRequired": cook.get("missingRequired"),
            },
            "mapBuild": {
                "path": "Evidence/m6/map_build.json",
                "ok": map_build.get("ok"),
                "errors": map_build.get("errors"),
            },
            "realtime": summarize_run_summary("Evidence/m6/realtime/runs_summary.json"),
            "realtimeBatch2": summarize_run_summary("Evidence/m6/realtime_batch2/runs_summary.json"),
            "smoke10": summarize_run_summary("Evidence/m6/smoke10/runs_summary.json"),
            "fullAudit": {
                "path": "Evidence/m6/full_audit/audit.json",
                "ok": audit.get("ok"),
                "maps": audit.get("maps"),
                "materialSlotsChecked": audit.get("materialSlotsChecked"),
                "materialFallbackCount": audit.get("materialFallbackCount"),
            },
        },
        "licenseBoundary": {
            "engine": "UE 5.9.0 under Epic EULA; not redistributed in this repository.",
            "openSR": "CBJQUpscale plugin glue code is MIT; OpenSR runtime (OpenSrRuntime.dll, opensr_api.h, shaders) is GPL-3.0-or-later upstream. DLL/binaries are not tracked in git. Distribution must replace the runtime or comply with GPL before shipping.",
            "assets": "Area01 and Girl001 assets are derived from the local read-only game resources (D:\\cbjq, G:\\cbjq_recon); not redistributed. Read-only sources were not modified.",
            "generated": "CBJQ/Content, CBJQ/Binaries, CBJQ/Saved, CBJQ/Build, CBJQ/Intermediate, DDC and Evidence binaries are excluded from git; rebuilt by scripts.",
        },
        "knownLimits": [
            "Enemy tuning and 4 WAV cues are placeholder values; enemy visuals are boxes.",
            "HUD text/Slate boxes only; no portraits or skill icons; H toggle not wired.",
            "Two lighting presets use two separate maps plus runtime light overrides; no single-map material switching.",
            "Roof dark faces inherited from Area01 are not root-caused or fixed.",
            "Real 1440p live performance and 1% Low are deferred.",
            "DemoLevel original experience maps are not imported.",
            "Full asset fallback audit currently covers mission maps and visible runtime actors, not every project asset.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"manifest written: {OUT} ({OUT.stat().st_size} bytes, {len(tracked)} tracked files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
