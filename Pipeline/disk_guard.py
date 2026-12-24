"""Shared G-disk safety guard for asset generation and build steps."""
from __future__ import annotations
import json
import shutil
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("workspace_config.json")


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def assert_capacity(planned_new_bytes: int = 0, reserve_gib: float | None = None, drive: str = "G:\\") -> dict:
    cfg = load_config()
    reserve = float(cfg["min_free_gib_reserve"] if reserve_gib is None else reserve_gib)
    free = shutil.disk_usage(drive).free
    projected_free = free - max(0, planned_new_bytes)
    report = {
        "drive": drive,
        "free_bytes": free,
        "planned_new_bytes": planned_new_bytes,
        "projected_free_gib": round(projected_free / (1024 ** 3), 3),
        "reserve_gib": reserve,
        "ok": projected_free >= reserve * (1024 ** 3),
    }
    if not report["ok"]:
        raise RuntimeError(f"Disk guard blocked write: {report}")
    return report
