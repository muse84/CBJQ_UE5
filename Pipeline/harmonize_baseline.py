#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline baseline resolver for official Snowbreak resource harmonization.

Pure stdlib. Reads the reconstructed resource pack read-only, writes generated
artifacts only under <work-root>/Generated/baseline (cleaned on each run) and
Evidence/baseline (fixed report files overwritten).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

AMEND_TABLES = [
    ("amend_2D", "amend_2D.txt", "tbAmend2D", "AmendImageId", "int", False),
    ("amend_Spine", "amend_Spine.txt", "tbAmendSpine", "AmendSpinePath", "str", False),
    ("amend_Sequence", "amend_Sequence.txt", "tbAmendSequence", "AmendSequencePath", "str", False),
    ("amend_3D", "amend_3D.txt", "tbAmend3D", "IsFix3DPath", "str", True),
    ("amend_Audio", "amend_Audio.txt", "tbAmendAudio", "AmendAudioId", "int", False),
    ("amend_CGSpine", "amend_CGSpine.txt", "tbCGSpine", "AmendCGSpinePath", "str", False),
]
_UNSET = object()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path: Path) -> str:
    b = path.read_bytes()
    if b.startswith(b"\xef\xbb\xbf"):
        return b.decode("utf-8-sig", errors="replace")
    if b.startswith((b"\xff\xfe", b"\xfe\xff")):
        return b.decode("utf-16", errors="replace")
    return b.decode("utf-8", errors="replace")


def parse_table_text(text: str) -> Tuple[List[str], List[Dict[str, str]], str]:
    """Parse Snowbreak hash+TSV tables, JSON, or INI without guessing row 1 as header."""
    s = text.lstrip("\ufeff")
    stripped = s.lstrip()
    if stripped.startswith(("{", "[")):
        try:
            obj = json.loads(stripped)
            if isinstance(obj, list):
                return ["value"], [{"value": x} for x in obj], "json"  # type: ignore[list-item]
            if isinstance(obj, dict):
                return ["key", "value"], [{"key": k, "value": v} for k, v in obj.items()], "json"
        except Exception:
            pass
    lines = s.splitlines()
    non = [(i, l) for i, l in enumerate(lines, 1) if l.strip()]
    if len(non) >= 2 and non[0][1].lstrip().startswith("xxx_") and "\t" in non[1][1]:
        hi, hl = non[1]
        hdr = make_unique_headers(hl.split("\t"))
        kind = "tsv_hash_header"
    else:
        cand = [(l.count("\t"), i, l) for i, l in non[:8] if "\t" in l]
        if not cand:
            return ["line"], [{"line": l} for _, l in non], "line_text"
        _, hi, hl = max(cand, key=lambda x: (x[0], -x[1]))
        hdr = make_unique_headers(hl.split("\t"))
        kind = "tsv_fallback"
    rows: List[Dict[str, str]] = []
    for i, l in non:
        if i <= hi:
            continue
        vals = l.split("\t")
        d = {h: (vals[j] if j < len(vals) else "") for j, h in enumerate(hdr)}
        if len(vals) > len(hdr):
            d["__extra_columns__"] = json.dumps(vals[len(hdr):], ensure_ascii=False)
        rows.append(d)
    return hdr, rows, kind


def make_unique_headers(raw: Iterable[str]) -> List[str]:
    out: List[str] = []
    for j, h in enumerate(raw):
        base = h.strip() or f"col{j}"
        name, k = base, 2
        while name in out:
            name = f"{base}__{k}"
            k += 1
        out.append(name)
    return out


def load_tsv(path: Path) -> Tuple[List[str], List[Dict[str, str]], str]:
    h, r, k = parse_table_text(read_text(path))
    return h, r, k


def parse_gdpl(raw: Any) -> Optional[List[Any]]:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if isinstance(raw, (list, tuple)):
        return list(raw)
    if isinstance(raw, str):
        t = raw.strip()
        try:
            v = json.loads(t)
            if isinstance(v, list):
                return v
        except Exception:
            pass
        if t.startswith("{") and t.endswith("}"):
            body = t[1:-1].strip()
            if not body:
                return None
            parts = [p.strip().strip('"\'') for p in body.split(",")]
            out: List[Any] = []
            for p in parts:
                try:
                    out.append(int(p))
                except ValueError:
                    try:
                        out.append(float(p))
                    except ValueError:
                        out.append(p)
            return out
    return None


def parse_atime(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if value > 0 else float(value)
    s = str(value).strip()
    if len(s) >= 2 and s[0] == "[" and s[-1] == "]":
        s = s[1:-1]  # Lua string.sub(sTime, 2, -2)
    s = s.strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        pass
    for fmt in ("%Y%m%d%H%M%S", "%Y%m%d%H%M", "%Y%m%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(s, fmt).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError:
            continue
    return None


DEFAULT_CONFIG: Dict[str, Any] = {
    "scenario": "official_harmonized_fresh_account_no_grandfathering",
    "localization": 0,
    "bNegated": False,
    "SKIN_AMEND_SWITCH": 1,
    "bOpenAmend": True,
    "bServerShield": False,
    "possession_mode": "fresh_after_atime",
    "n_get_time": None,
    "exclude_paks_mods": True,
    "paks_mods_rule": "Exclude Paks/mods override packages; official PAK/catalog baseline only.",
    "age_protect_level": None,
    "scope_disclaimer": (
        "Represents only the selected clean official-harmonized baseline for a fresh account "
        "acquiring items after the amend effective time (or not yet holding them); it is NOT "
        "the actual state of every historically acquired item on an existing live account."
    ),
}


def make_config(overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    if overrides:
        cfg.update(overrides)
    if "bNegated" not in (overrides or {}):
        cfg["bNegated"] = (int(cfg["localization"]) == 1)
    else:
        cfg["bNegated"] = bool(cfg["bNegated"])
    if "bOpenAmend" not in (overrides or {}) and "SKIN_AMEND_SWITCH" in (overrides or {}):
        cfg["bOpenAmend"] = int(cfg["SKIN_AMEND_SWITCH"]) > 0
    cfg["bOpenAmend"] = bool(cfg["bOpenAmend"])
    cfg["bServerShield"] = bool(cfg["bServerShield"])
    cfg["localization"] = int(cfg["localization"])
    cfg["SKIN_AMEND_SWITCH"] = int(cfg["SKIN_AMEND_SWITCH"])
    return cfg


class TemplateIndex:
    """Offline approximation of UItem.FindTemplate over Settings/item/templates TSVs."""

    def __init__(self, settings_dir: Path):
        self.dir = settings_dir / "item" / "templates"
        self.rows: Dict[Tuple[str, str, str, str], Dict[str, str]] = {}
        self.sources: List[Path] = []
        if self.dir.is_dir():
            for p in sorted(self.dir.glob("*.txt")):
                hdr, rows, _ = load_tsv(p)
                if not {"Genre", "Detail", "Particular", "Level"}.issubset(hdr):
                    continue
                self.sources.append(p)
                for r in rows:
                    key = tuple(r.get(k, "") for k in ("Genre", "Detail", "Particular", "Level"))
                    if not all(key):
                        continue
                    if key not in self.rows or (not self.rows[key].get("ATime") and r.get("ATime")):
                        self.rows[key] = dict(r, _source_file=p.relative_to(settings_dir).as_posix())

    def find(self, gdpl: List[Any]) -> Optional[Dict[str, str]]:
        if len(gdpl) < 4:
            return None
        key = tuple(str(int(x)) if isinstance(x, (int, float)) else str(x) for x in gdpl[:4])
        return self.rows.get(key)


class HarmonizeBaseline:
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        tables: Optional[Dict[str, Dict[Any, Dict[str, Any]]]] = None,
        template_lookup: Optional[Callable[[List[Any]], Optional[Dict[str, Any]]]] = None,
    ):
        self.config = make_config(config)
        self.tables: Dict[str, Dict[Any, Dict[str, Any]]] = tables or {c: {} for c, *_ in AMEND_TABLES}
        self.template_lookup = template_lookup or (lambda gdpl: None)

    @property
    def b_negated(self) -> bool:
        return bool(self.config["bNegated"])

    @property
    def b_open_amend(self) -> bool:
        return bool(self.config["bOpenAmend"])

    def is_fix(self) -> bool:
        return (not self.b_negated) and self.b_open_amend

    def is_negated(self) -> bool:
        return self.b_negated

    def check_time_detail(
        self,
        tb_gdpl: Any,
        n_get_time: Optional[float] = None,
        owned: Optional[bool] = None,
        template: Any = _UNSET,
        a_time: Any = _UNSET,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        meta: Dict[str, Any] = {}
        if self.config["bServerShield"]:
            return True, "bServerShield=true", meta
        if not tb_gdpl or not isinstance(tb_gdpl, (list, tuple)) or len(tb_gdpl) < 4:
            return True, "no_GDPL_or_invalid_GDPL", meta
        if template is _UNSET:
            template = self.template_lookup(list(tb_gdpl))
        if template is None:
            return True, "template_not_found", meta
        s_atime = template.get("ATime") if a_time is _UNSET else a_time
        meta["ATime_raw"] = s_atime
        if s_atime is None or str(s_atime).strip() == "":
            return True, "no_ATime", meta
        n_atime = parse_atime(s_atime)
        meta["nATime"] = n_atime
        if n_atime is None or n_atime <= 0:
            return True, "ATime_missing_or_not_positive", meta

        # Offline clean-baseline policy: an item not held, or newly obtained after ATime,
        # passes CheckTime; explicit n_get_time/owned arguments simulate historical ownership.
        if n_get_time is None and owned is False:
            return True, "item_not_owned", meta
        mode = self.config.get("possession_mode")
        if n_get_time is None and mode == "unowned":
            return True, "item_not_owned", meta
        if n_get_time is None and mode == "fresh_after_atime":
            return True, "fresh_after_atime_policy(assumed_nGetTime>nATime)", meta
        if n_get_time is None and mode == "owned_at_or_before_atime":
            n_get_time = n_atime
        if n_get_time is None:
            n_get_time = self.config.get("n_get_time")
        if n_get_time is None:
            n_get_time = -1  # Lua default before item lookup; 0/negative branch is explicit below
        n_get_time = float(n_get_time)
        meta["nGetTime"] = n_get_time
        if n_get_time <= 0:
            return False, "nGetTime<=0", meta
        if n_get_time > n_atime:
            return True, "nGetTime>nATime", meta
        return False, ("nGetTime==nATime(strict_>_fails)" if n_get_time == n_atime else "nGetTime<nATime"), meta

    def check_time(self, tb_gdpl: Any, **kwargs: Any) -> bool:
        return self.check_time_detail(tb_gdpl, **kwargs)[0]

    def is_fix_gdpl(self, g: Any = None, d: Any = None, p: Any = None, l: Any = None) -> bool:
        if all(x is not None for x in (g, d, p, l)) and float(g) > 0:
            return self.is_fix() and self.check_time([g, d, p, l])
        return self.is_fix()

    def is_fix_3d_flag(self, s_path: Any) -> bool:
        """Return boolean policy flag ONLY; never returns a replacement path.

        Lua truthiness: empty string '' is truthy (GirlRush passes ''), only nil/false is false.
        """
        if s_path is None or s_path is False:
            return False
        if not self.is_fix():
            return False
        row = self.tables.get("amend_3D", {}).get(str(s_path))
        if row is None:
            return True
        return self.check_time(row.get("tbGDPL"))

    def resolve(self, category: str, key: Any, **check_kwargs: Any) -> Tuple[Any, bool, str]:
        key_types = {c: kt for c, _, _, _, kt, _ in AMEND_TABLES}
        kt = key_types[category]
        lookup_key = self._coerce_key(key, kt)
        original = self._coerce_value(key, kt)
        if original is None:
            return None, False, "nil_input"
        if not self.is_fix():
            return original, False, "switch_off_or_localization_negated"
        row = self.tables.get(category, {}).get(lookup_key)
        if row is None:
            return original, False, "table_miss"
        if category == "amend_3D":
            flag = self.is_fix_3d_flag(str(lookup_key))
            return original, False, f"3D_no_path_replacement_is_fix_3d_flag={flag}"
        if category == "amend_CGSpine":
            target = row.get("target")
            return (target, True, "CGSpine_table_hit_skip_CheckTime") if target is not None else (original, False, "target_missing")
        ok, reason, _ = self.check_time_detail(row.get("tbGDPL"), **check_kwargs)
        if not ok:
            return original, False, f"CheckTime_false:{reason}"
        target = row.get("target")
        if category == "amend_Audio" and target is None:
            return original, False, "CheckTime_true_but_Audio_target_nil_fallback"
        if target is None:
            return original, False, "target_nil"
        if target == original:
            return original, False, "target_equals_input"
        return target, True, f"table_hit+{reason}"

    @staticmethod
    def _coerce_key(key: Any, kt: str) -> Any:
        if kt == "int":
            try:
                return int(key)
            except (TypeError, ValueError):
                return key
        return str(key)

    @staticmethod
    def _coerce_value(key: Any, kt: str) -> Any:
        if key is None:
            return None
        if kt == "int":
            try:
                return int(key)
            except (TypeError, ValueError):
                return key
        return str(key)

    def amend_image_id(self, n_id: Any) -> Any:
        return self.resolve("amend_2D", n_id)[0]

    def amend_spine_path(self, s: Any) -> Any:
        return self.resolve("amend_Spine", s)[0]

    def amend_sequence_path(self, s: Any) -> Any:
        return self.resolve("amend_Sequence", s)[0]

    def amend_cg_spine_path(self, s: Any) -> Any:
        return self.resolve("amend_CGSpine", s)[0]

    def amend_movie_path(self, s: Any) -> Any:
        # Source reuses tbAmendSpine, with identical CheckTime semantics.
        return self.resolve("amend_Spine", s)[0]

    def amend_audio_id(self, n_id: Any) -> Any:
        return self.resolve("amend_Audio", n_id)[0]


def load_amend_tables(source_root: Path) -> Tuple[Dict[str, Dict[Any, Dict[str, Any]]], Dict[str, Any], List[Path]]:
    d = source_root / "client_pak" / "Settings" / "resource" / "resource_amend"
    tables: Dict[str, Dict[Any, Dict[str, Any]]] = {}
    meta: Dict[str, Any] = {}
    paths: List[Path] = []
    for cat, fname, lua_table, method, kt, is_3d in AMEND_TABLES:
        p = d / fname
        paths.append(p)
        hdr, raw_rows, kind = load_tsv(p)
        out: Dict[Any, Dict[str, Any]] = {}
        nonempty_rows = 0
        for r in raw_rows:
            raw_key = r.get("Original_Path", "")
            if raw_key == "" and not any(v != "" for v in r.values()):
                continue  # physical blank spacer lines
            nonempty_rows += 1
            key: Any = int(raw_key) if kt == "int" and raw_key.lstrip("-").isdigit() else raw_key
            target_raw = r.get("18ban_path")
            if kt == "int":
                target = int(target_raw) if target_raw and target_raw.lstrip("-").isdigit() else None
            else:
                target = target_raw if target_raw != "" else (None if "18ban_path" in hdr else None)
            gdpl = parse_gdpl(r.get("GDPL", ""))
            out[key] = {
                "target": target,
                "tbGDPL": gdpl,
                "raw_row": r,
                "lua_table": lua_table,
                "is_3d": is_3d,
            }
        tables[cat] = out
        meta[cat] = {
            "file": str(p),
            "headers": hdr,
            "format": kind,
            "rows_loaded": len(out),
            "nonempty_physical_data_rows": nonempty_rows,
            "lua_table": lua_table,
            "amend_method": method,
            "key_type": kt,
            "has_18ban_path_column": "18ban_path" in hdr,
        }
    return tables, meta, paths


def props_to_dict(props: Any) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    if isinstance(props, dict):
        return props
    if isinstance(props, list):
        for item in props:
            if isinstance(item, dict):
                if "Name" in item and ("Value" in item or "Tag" in item):
                    out[str(item["Name"])] = item.get("Value", item.get("Tag"))
                elif "Name" in item:
                    out[str(item["Name"])] = item.get("Tag")
    return out


def find_row_maps(obj: Any) -> List[Dict[str, Any]]:
    """Recursively find RowMap in SnowProps extra ({Name,Value}) or props lists."""
    found: List[Dict[str, Any]] = []
    if isinstance(obj, dict):
        if obj.get("Name") == "RowMap" and isinstance(obj.get("Value"), dict):
            found.append(obj["Value"])
        ex = obj.get("extra")
        if isinstance(ex, dict) and ex.get("Name") == "RowMap" and isinstance(ex.get("Value"), dict):
            found.append(ex["Value"])
        for v in obj.values():
            if isinstance(v, (dict, list)):
                found.extend(find_row_maps(v))
    elif isinstance(obj, list):
        for v in obj:
            if isinstance(v, (dict, list)):
                found.extend(find_row_maps(v))
    # de-duplicate by object identity while keeping order
    uniq: List[Dict[str, Any]] = []
    seen = set()
    for m in found:
        if id(m) not in seen:
            seen.add(id(m))
            uniq.append(m)
    return uniq


def analyze_mechanism(
    source_root: Path,
    work_root: Path,
    settings_dir: Path,
    engine: HarmonizeBaseline,
    tables_meta: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[Path]]:
    input_files: List[Path] = []
    lua_root = source_root / "client_lua" / "Script"
    patterns = [
        "bSkinPartModifyAllAge", "bSkinPartModify", "SKIN_AMEND_SWITCH",
        "AGE_PROTECT_LEVEL", "nHolyLight_a", "nMouseDeformation_a",
        "SkinPart", "skin_part", "ModifyAllAge", "ViewMain.IsFixModel",
    ]
    regex = re.compile("|".join(re.escape(p) for p in patterns))
    matches_by_pattern = {p: [] for p in patterns}
    total_by_pattern = {p: 0 for p in patterns}
    for p in sorted(lua_root.rglob("*.lua")):
        lines = read_text(p).splitlines()
        for i, line in enumerate(lines, 1):
            if regex.search(line):
                for pat in patterns:
                    if pat in line:
                        # Do not double count bare bSkinPartModify inside AllAge-only lines unless present verbatim (it is a prefix).
                        total_by_pattern[pat] += 1
                        if len(matches_by_pattern[pat]) < 80:
                            matches_by_pattern[pat].append({
                                "file": p.relative_to(lua_root).as_posix(), "line": i,
                                "context": line.strip()[:300],
                            })

    probe_dir = work_root / "Generated" / "probe" / "view_main"
    probe_summary: Dict[str, Any] = {}
    for p in sorted(probe_dir.glob("*.json")):
        input_files.append(p)
        d = json.loads(read_text(p))
        exports = d.get("exports", [])
        rowmaps = find_row_maps(d)
        functions = [e.get("name") for e in exports if e.get("cls") == "Function"]
        class_props: Dict[str, Any] = {}
        export_types: Dict[str, int] = {}
        for e in exports:
            export_types[e.get("cls", "?")] = export_types.get(e.get("cls", "?"), 0) + 1
            if e.get("cls") == "View_Main_bp_C":
                class_props = props_to_dict(e.get("props"))
        dt_info = []
        for e in exports:
            rms = find_row_maps(e)
            if rms:
                for rm in rms:
                    fields = sorted({k for v in rm.values() if isinstance(v, dict) for k in v})
                    struct_prop = next((x.get("Tag", {}).get("ObjectName") for x in (e.get("props") or [])
                                        if isinstance(x, dict) and x.get("Name") == "RowStruct"), None)
                    dt_info.append({
                        "export_name": e.get("name"),
                        "row_struct": struct_prop,
                        "row_count": len(rm),
                        "fields": fields,
                        "sample_entries": list(rm.items())[:4],
                        "all_anim_res_names": sorted({str(v.get("AnimResName")) for v in rm.values() if isinstance(v, dict) and "AnimResName" in v}),
                    })
        probe_summary[p.name] = {
            "asset": d.get("asset"),
            "export_count": len(exports),
            "export_class_counts": export_types,
            "function_exports": functions,
            "view_main_bp_c_properties": class_props,
            "rowmaps": dt_info,
            "note": "SnowProps extra is {'Name':'RowMap','Value':{...}}; props is a list of property descriptors, not direct RowMap.",
        }

    sup_path = settings_dir / "manifestation" / "support_manifestation.txt"
    card_skin_path = settings_dir / "item" / "templates" / "card_skin.txt"
    part_path = settings_dir / "item" / "templates" / "card_skin_parts.txt"
    input_files.extend([sup_path, card_skin_path, part_path])
    for rel in ["Resource/ResourceAmend.lua", "Preview/ViewMain.lua", "Preview/PreviewSkin.lua", "GirlRush/GirlRushLevelCfg.lua", "Item/Fashion.lua"]:
        input_files.append(lua_root / rel)
    _, sup_rows, _ = load_tsv(sup_path)
    _, skin_rows, _ = load_tsv(card_skin_path)
    _, part_rows, _ = load_tsv(part_path)

    def to_lua_int(v: str) -> int:
        try:
            return int(v)
        except Exception:
            return 0

    sup_stats = {
        "rows": len(sup_rows),
        "nHolyLight_a_values_from_tonumber_or_0": sorted({to_lua_int(r.get("HolyLight_a", "")) for r in sup_rows}),
        "HolyLight_a_raw_nonzero_rows": sum(r.get("HolyLight_a", "") not in ("", "0") for r in sup_rows),
        "nMouseDeformation_a_values_from_tonumber_or_0": sorted({to_lua_int(r.get("MouseDeformation_a", "")) for r in sup_rows}),
        "nEntranceGreenLevel_from_csv_initial": sorted({to_lua_int(r.get("EntranceGreenLevel", "")) for r in sup_rows}),
        "sample_fields": [{k: r.get(k, "") for k in ("Id", "ArtScene", "UiId", "UiId_a", "EntranceGreenLevel", "HolyLight_a", "MouseDeformation_a")} for r in sup_rows[:3]],
        "server_override": "PreviewSkin.lua:478-490 s2c ReqEntranceGreenLevel overwrites cfg.nEntranceGreenLevel = info[2] or 0.",
    }

    # Check whether any Settings table has an explicit AllAge/bSkinPartModifyAllAge/SkinPartBodyName header.
    matching_headers: List[Dict[str, Any]] = []
    for p in sorted(settings_dir.rglob("*.txt")):
        hdr, _, _ = load_tsv(p)
        hits = [h for h in hdr if any(t in h.lower() for t in ("allage", "skinpartmodify", "skinpartbodyname"))]
        if hits:
            matching_headers.append({"file": p.relative_to(settings_dir).as_posix(), "fields": hits})

    db_path = source_root / "indexes" / "asset_path_index.sqlite"
    input_files.append(db_path)
    con = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)
    modify_assets = con.execute(
        "SELECT package_path, pak_name FROM asset_packages JOIN asset_pak_locations USING(package_path) "
        "WHERE package_path LIKE 'Game/Content/Blueprints/View/DataAsset/%/Modify/%' "
        "AND pak_name NOT LIKE 'mods/%' AND lower(pak_name) NOT LIKE '%antiamend%' "
        "ORDER BY package_path LIMIT 20"
    ).fetchall()
    bp_paks = con.execute(
        "SELECT pak_name FROM asset_pak_locations WHERE package_path='Game/Blueprints/View/View_Main_bp' "
        "OR package_path='Game/Content/Blueprints/View/View_Main_bp' LIMIT 5"
    ).fetchall()
    con.close()

    amend_3d_rows = []
    for key, r in engine.tables["amend_3D"].items():
        amend_3d_rows.append({
            "Original_Path": key,
            "GDPL": r["tbGDPL"],
            "is_fix_3d_flag_baseline": engine.is_fix_3d_flag(key),
            "resolved_path_is_unchanged": True,
        })

    # GirlRush special case: Lua '' is truthy, '' is absent from tbAmend3D, so IsFix() makes it True.
    girlrush_empty_probe = engine.is_fix_3d_flag("")

    data = {
        "conclusion": {
            "amend_3d_is_path_redirect_table": False,
            "is_fix_3d_flag_returns": "bool",
            "path_replacement_for_3d": False,
            "mechanism_summary": (
                "IsFix() gates 3D harmonization. IsFix3DPath(sPath) returns true for paths NOT in "
                "amend_3D, and for listed paths returns CheckTime(tbGDPL); it never returns a mesh/material path. "
                "ViewMain.IsFixModel resolves a root actor's SkeletalMesh path and passes the boolean as "
                "bSkinPartModifyAllAge to BPViewMain:Main. Therefore baseline switches AllAge skin-part/MID handling "
                "rather than replacing Original_Path with 18ban_path."
            ),
            "native_boundary": "native_boundary",
            "native_boundary_detail": (
                "Lua passes bSkinPartModify, bSkinPartModifyAllAge, partArray and skin part actors into Blueprint "
                "View_Main_bp.Main (and native helpers UItemLibrary.GetSkinPartTemplate / UItem templates). "
                "SnowProps Function exports in View_Main_bp.json have empty props and do not expose Blueprint graph "
                "bytecode/pin logic; Lua CSVs do not expose the concrete mesh/MID swap table. The exact swap execution "
                "layer is BP View_Main_bp graph plus native C++ character/skin-part components (native_boundary)."
            ),
        },
        "lua_semantics": {
            "ViewMain.IsFixModel": "Preview/ViewMain.lua:30-54: IsFix() required; otherwise mesh path -> ResourceAmend.IsFix3DPath(sPath); fallback bFix when actor/mesh unavailable.",
            "GirlRushLevelCfg": {
                "file": "GirlRush/GirlRushLevelCfg.lua:414-419",
                "call": "ResourceAmend.IsFix3DPath('')",
                "lua_empty_string_truthy": True,
                "empty_string_in_amend_3D": "" in engine.tables["amend_3D"],
                "baseline_return": girlrush_empty_probe,
                "effect": "If true and PlayerCameraManager.StopCameraFade exists, calls StopCameraFade() on bunker spawn.",
            },
            "IsFixGDPL": "ResourceAmend.lua:148-155: valid g,d,p,l and tonumber(g)>0 -> IsFix() and CheckTime; otherwise IsFix() and true.",
        },
        "amend_3D": {
            "table_meta": tables_meta["amend_3D"],
            "rows": amend_3d_rows,
            "outside_table_is_fix_3d_example": engine.is_fix_3d_flag("/Game/Characters/Girl/NotInAmend3D.NotInAmend3D"),
            "bSkinPartModify_note": (
                "Lua PreviewByRowName defaults input bSkinPartModify to false (Preview.lua callers may pass values); "
                "View_Main_bp_C default property SkinPartModify=True is a BP class default and is NOT the same field as "
                "the BPViewMain:Main parameter bSkinPartModify. bSkinPartModifyAllAge is separately computed by IsFixModel."
            ),
            "bSkinPartModifyAllAge_baseline": engine.is_fix() and True,
        },
        "view_main_probe": probe_summary,
        "grep": {
            "root": str(lua_root),
            "patterns": patterns,
            "total_matching_lines_by_pattern_note": "A line matching both bSkinPartModify and bSkinPartModifyAllAge counts once per pattern (substring semantics).",
            "total_counts": total_by_pattern,
            "matches_capped_80_per_pattern": matches_by_pattern,
        },
        "settings_evidence": {
            "support_manifestation": {
                "path": str(sup_path),
                "lua_loader": "Preview/PreviewSkin.lua:612-647 (tonumber(x) or 0 for nHolyLight_a, nMouseDeformation_a, nEntranceGreenLevel)",
                **sup_stats,
            },
            "card_skin": {
                "path": str(card_skin_path),
                "relevant_fields": ["Genre", "Detail", "Particular", "Level", "ATime", "AppearID", "SkinPartsID", "ManifestationId", "profile"],
                "rows": len(skin_rows),
                "examples": [{k: r.get(k, "") for k in ("Genre", "Detail", "Particular", "Level", "ATime", "AppearID", "SkinPartsID", "ManifestationId")} for r in skin_rows if r.get("SkinPartsID")][:5] or [{k: skin_rows[0].get(k, "") for k in ("Genre", "Detail", "Particular", "Level", "AppearID", "SkinPartsID")}],
            },
            "card_skin_parts": {
                "path": str(part_path),
                "relevant_fields": ["Genre", "Detail", "Particular", "Level", "CardSkinID", "AppearID", "CameraID"],
                "lua_loader": "Item/Fashion.lua:520-538 maps GDPL -> {CameraID, AppearID, tbSkinGDPL=Eval(CardSkinID), ...}; Fashion.GetSkinPartCfg / tbPartsID flow into Preview.",
                "rows": len(part_rows),
                "examples": [{k: r.get(k, "") for k in ("Genre", "Detail", "Particular", "Level", "CardSkinID", "AppearID", "CameraID")} for r in part_rows[:4]],
            },
            "settings_headers_named_allage_or_modify": matching_headers,
            "is_explicit_part_replacement_table_in_csv": False,
            "candidate_asset_layer": {
                "proven_in_official_pak_samples": [{"package_path": a, "pak_name": pak} for a, pak in modify_assets],
                "view_main_bp_pak_locations": [r[0] for r in bp_paks],
                "interpretation": "Asset names under Blueprints/View/DataAsset/.../Modify and *_h_* / *_a variants exist in official PAKs, consistent with AllAge/alternate model/material assets, but CSV/Lua evidence alone does NOT prove a 1:1 table lookup key -> replacement mesh mapping; that binding is behind native_boundary.",
            },
            "green_preview_datatables": {
                "finding": "The two *_green DataTables are animation-name mapping tables (fields AnimResName, VariableName, WidgetContainer, optional bUseWeaponSubType / bUseOriginalSkin), not mesh replacement tables.",
            },
        },
        "holy_mouse_green_policy": {
            "sources": ["Preview/PreviewSkin.lua:23-45", "Preview/PreviewSkin.lua:400-415", "Preview/PreviewSkin.lua:478-499", "Preview/PreviewSkin.lua:640-655", "Condition/Condition.lua:26,423-426"],
            "holy_light": "PreviewSkin.IsFix(cfg): cfg and cfg.nHolyLight_a==1 and PreviewSkin.IsFixGDPL() (which is ResourceAmend.IsFixGDPL of manifestation GDPL). Used in umg uw_girlroom_common.lua:95. In current CSV nHolyLight_a parses to 0 for all 14 rows (raw HolyLight_a empty).",
            "mouse_deformation": "PreviewSkin.IsMouseFix(cfg): cfg and cfg.nMouseDeformation_a==1 and PreviewSkin.IsFixGDPL(). In current CSV nMouseDeformation_a=1 for all 14 rows; caller umg_girlroom2.lua:1529 blocks trigger when not IsMouseFix.",
            "entrance_green": "PreviewSkin.CheckOpen: if not ResourceAmend.IsNegated() and cfg.nEntranceGreenLevel and IsFixGDPL(manifestation GDPL): blocks when cfg.nEntranceGreenLevel < me:GetGlobalAttr('AGE_PROTECT_LEVEL'). CSV initial 50 is runtime-overwritten by s2c ReqEntranceGreenLevel. Also CheckAgeProtect compares nAgeLevel < current AGE_PROTECT_LEVEL (set to 0 if not IsFixGDPL).",
        },
        "proven_matrix": [
            {"layer": "Lua ResourceAmend flags and IsFix3DPath boolean", "status": "proven_lua"},
            {"layer": "Lua ViewMain.IsFixModel -> BPViewMain:Main(bSkinPartModify, bSkinPartModifyAllAge, partArray)", "status": "proven_lua"},
            {"layer": "support_manifestation HolyLight/Mouse/Green and AGE_PROTECT_LEVEL gating", "status": "proven_lua_and_csv"},
            {"layer": "CSV-only exact original body mesh -> AllAge body mesh replacement table", "status": "not_found_in_Settings_csv"},
            {"layer": "Concrete mesh/material/MID swap and Set Replace Skin Part Mesh Actor execution", "status": "native_boundary"},
            {"layer": "View_Main_bp BP graph internal branch bytecode (not emitted by SnowProps Function exports)", "status": "blueprint_graph_boundary_native_boundary"},
        ],
    }
    return data, sorted(set(input_files))


def write_mechanism_markdown(path: Path, data: Dict[str, Any]) -> None:
    c = data["conclusion"]
    lines = [
        "# 3D 和谐 / AllAge 部件机制基线调查",
        "",
        "## 核心结论",
        "",
        "- `amend_3D.txt` **不是路径替换表**：只有 `GDPL`、`Original_Path` 两列（10 条），没有 `18ban_path`。",
        "- `ResourceAmend.IsFix3DPath(sPath)` **只返回 bool，绝不返回替换路径**：`sPath` 为 nil/false 返回 false；`IsFix()` 为 false 返回 false；路径**不在表内返回 true**；在表内返回 `CheckTime(tbGDPL)`。",
        "- Lua 中 `''` 是真值：`GirlRushLevelCfg.lua:414` 调用 `IsFix3DPath('')`，空串不在表内，所以基线下返回 **" + str(data["lua_semantics"]["GirlRushLevelCfg"]["baseline_return"]) + "**，用于触发 `StopCameraFade()`。",
        "- 主链路（已证实 Lua）：`ViewMain.IsFixModel(Model)` 取 Actor/模型 SkeletalMesh 路径（`Preview/ViewMain.lua:30-54`），调 `IsFix3DPath`，把 bool 作为 `bSkinPartModifyAllAge` 传给 `BPViewMain:Main(...)`；另一参数是 `bSkinPartModify`（Lua 默认 false）与 `partArray`（来自 `GetSkinPartTemplate(id)` / `partArray`）。",
        "- 基线默认 `bSkinPartModifyAllAge=true`（开关开启且这 10 条对应 GDPL 均无有效正数 ATime，CheckTime 因无 ATime/未持有新获得策略为 true）；3D 路径本身保持不变。",
        f"- **native_boundary = `{c['native_boundary']}`**：具体网格/材质/MID 替换发生在 `{c['native_boundary_detail']}`",
        "",
        "## View_Main_bp SnowProps 解析（格式已核实）",
        "",
        "`props` 是 `[{Name, Tag, ...}]` 列表，不是 RowMap；`extra` 是 `{'Name':'RowMap','Value':{...}}`。本调查递归提取 `extra.Value`，并用 `props` 名称映射还原类默认属性：",
    ]
    for fname, info in data["view_main_probe"].items():
        lines.append(f"\n### `{fname}`\n")
        if "View_Main_bp" in fname:
            lines.append(f"- `View_Main_bp_C.SkinPartModify` 默认 Tag = `{info['view_main_bp_c_properties'].get('SkinPartModify')}`（BP 类属性，不等于 Main 形参 `bSkinPartModify`）。")
            interesting = [x for x in info["function_exports"] if any(k in x.lower() for k in ("skin", "all age", "allage", "body", "head", "replace", "main"))]
            lines.append("- 相关 Function exports：" + ", ".join(f"`{x}`" for x in interesting))
            lines.append("- SnowProps 对这些 Function 只导出 `props=[]`，不含蓝图节点图字节码，因此无法从这里直接读出替换表。")
        else:
            for rm in info["rowmaps"]:
                lines.append(f"- DataTable `{rm['export_name']}` RowStruct `{rm['row_struct']}`：{rm['row_count']} 行，字段 `{rm['fields']}`，示例 AnimResName `{rm['all_anim_res_names'][:8]}`。")
            lines.append("- 结论：这两张 green 表是预览动作/动画名映射，不是模型部件替换表。")
    g = data["grep"]
    lines += ["\n## Lua grep 汇总（匹配文件+行号+上下文）\n", "| 模式 | 命中行数 | 已收录条数 |", "|---|---:|---:|"]
    for p in g["patterns"]:
        lines.append(f"| `{p}` | {g['total_counts'][p]} | {len(g['matches_capped_80_per_pattern'][p])} |")
    lines.append("\n重点匹配明细（每模式最多 80 条，完整结构化见 `mechanism_3d.json`）：")
    for p in ["bSkinPartModifyAllAge", "SKIN_AMEND_SWITCH", "AGE_PROTECT_LEVEL", "nHolyLight_a", "nMouseDeformation_a", "ViewMain.IsFixModel", "ModifyAllAge"]:
        lines.append(f"\n### `{p}`")
        for m in g["matches_capped_80_per_pattern"][p][:35]:
            lines.append(f"- `{m['file']}:{m['line']}` `{m['context']}`")
    se = data["settings_evidence"]
    sup = se["support_manifestation"]
    lines += [
        "\n## Settings 表与参数来源\n",
        f"- `{sup['path']}`：14 行；`nHolyLight_a`（tonumber(raw) or 0）值集合 `{sup['nHolyLight_a_values_from_tonumber_or_0']}`（原始 `HolyLight_a` 全为空字符串），`nMouseDeformation_a` 值集合 `{sup['nMouseDeformation_a_values_from_tonumber_or_0']}`，`EntranceGreenLevel` CSV 初值 `{sup['nEntranceGreenLevel_from_csv_initial']}`（运行时被服务器 `ReqEntranceGreenLevel` 回包覆盖）。",
        "- HolyLight 来源与门槛：`PreviewSkin.IsFix(cfg)` = `cfg.nHolyLight_a==1 and PreviewSkin.IsFixGDPL()`（`PreviewSkin.lua:31-37`；调用点 `uw_girlroom_common.lua:95`）。当前 CSV 解析为 0，因此 Lua 侧不因该字段开启圣光。",
        "- 鼠标/形变来源与门槛：`PreviewSkin.IsMouseFix(cfg)` = `cfg.nMouseDeformation_a==1 and IsFixGDPL()`（`PreviewSkin.lua:39-45`；`umg_girlroom2.lua:1529` 调用），当前表 14 行全为 1。",
        "- Green / 年龄保护：`CheckOpen`（`PreviewSkin.lua:410-415`）要求 `not IsNegated()` 且 `IsFixGDPL(manifestation GDPL)`，当 `nEntranceGreenLevel < AGE_PROTECT_LEVEL` 时拒绝开放；`AGE_PROTECT_LEVEL` 来自 `me:GetGlobalAttr`（`Condition.lua` 同名保护等级属性，GM 可设），服务器也可通过回包改写 EntranceGreenLevel。",
        "- `card_skin.txt`：`SkinPartsID` 指向部件 GDPL 集合，`AppearID` 对应外观；`card_skin_parts.txt`：`CardSkinID`（所属皮肤 GDPL）、`AppearID`、`CameraID`（例如 `role_fashion_parts_leg`）。这些是皮肤部件外观/部件配置，不是 AllAge 和谐替换映射。",
        f"- Settings 表头中含 `AllAge` / `SkinPartModify` / `SkinPartBodyName` 的字段搜索结果：`{se['settings_headers_named_allage_or_modify']}`。`SkinPartBodyName` 由原生 `UItemLibrary.GetSkinPartTemplate(id)` 返回，在 Lua 中用于把角色名拼成 `sRoleName .. '_' .. SkinPartBodyName`（`ViewMain.lua:63-66,84-87`）。",
        "- 官方 PAK 中存在 `Blueprints/View/DataAsset/.../Modify/...`（含 `Main_girl..._h_body...`、`..._a`）候选资产，但 CSV/Lua 未给出已证实的原网格→和谐网格 1:1 映射表；具体绑定与换装执行标为 `native_boundary`。\n",
        "## 分层与证据状态\n",
        "| 层 | 结论 | 是否已证实 |",
        "|---|---|---|",
    ]
    for row in data["proven_matrix"]:
        lines.append(f"| `{row['layer']}` | {row['status']} | {'是' if row['status'].startswith('proven') else '边界外/未在CSV证实'} |")
    lines.append("\n3D 全局策略和 10 条逐条 bool 结果同时写入 `Generated/baseline/baseline_3d_policy.json`。")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_mods_exclusion(source_root: Path) -> Tuple[Dict[str, Any], Path]:
    db = source_root / "indexes" / "asset_path_index.sqlite"
    con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
    where = "(lower(pak_name) LIKE 'mods/%' OR lower(pak_name) LIKE '%anti-censorship%' OR lower(pak_name) LIKE '%antiamend%')"
    loc_rows = con.execute(f"SELECT pak_name, COUNT(*) FROM asset_pak_locations WHERE {where} GROUP BY pak_name").fetchall()
    cat_rows = con.execute(f"SELECT pak_name, COUNT(*) FROM catalog_non_uasset WHERE {where} GROUP BY pak_name").fetchall()
    counts: Dict[str, Dict[str, int]] = {}
    for pak, n in loc_rows:
        counts.setdefault(pak, {"asset_pak_locations_rows": 0, "catalog_non_uasset_rows": 0})["asset_pak_locations_rows"] = n
    for pak, n in cat_rows:
        counts.setdefault(pak, {"asset_pak_locations_rows": 0, "catalog_non_uasset_rows": 0})["catalog_non_uasset_rows"] = n
    mods_paks = sorted(counts)

    other_mod_named = [r[0] for r in con.execute(
        "SELECT DISTINCT pak_name FROM asset_pak_locations WHERE (lower(pak_name) LIKE '%mod%') "
        "AND NOT (lower(pak_name) LIKE 'mods/%' OR lower(pak_name) LIKE '%anti-censorship%' OR lower(pak_name) LIKE '%antiamend%') ORDER BY 1"
    )]

    clean_official = "pak_name NOT LIKE 'mods/%' AND lower(pak_name) NOT LIKE '%anti-censorship%' AND lower(pak_name) NOT LIKE '%antiamend%'"
    anka_rows = con.execute(
        f"SELECT DISTINCT package_path, pak_name, entry_size1, entry_size2, compression FROM asset_pak_locations "
        f"WHERE (lower(package_path) LIKE '%anka%' OR lower(package_path) LIKE '%ankaxiya%') AND {clean_official} "
        "ORDER BY package_path LIMIT 12"
    ).fetchall()
    anka_samples = [
        {"package_path": p, "pak_name": pak, "entry_size1": s1, "entry_size2": s2, "compression": comp, "in_official_pak": True}
        for p, pak, s1, s2, comp in anka_rows
    ]
    # Also show official and mod locations for assets overridden by the 10 packages, proving official PAK holds them too.
    overlap = con.execute(
        f"SELECT package_path, pak_name FROM asset_pak_locations WHERE package_path IN ("
        f"SELECT DISTINCT package_path FROM asset_pak_locations WHERE pak_name IN ({','.join('?' for _ in mods_paks)})"
        f") AND {clean_official} ORDER BY package_path LIMIT 12",
        mods_paks,
    ).fetchall()
    con.close()
    result = {
        "sqlite_index": str(db),
        "criterion": "pak_name lower LIKE 'mods/%' OR contains 'anti-censorship' OR contains 'antiamend' (union of asset_pak_locations and catalog_non_uasset)",
        "mods_pak_count": len(mods_paks),
        "expected_mods_pak_count": 10,
        "count_matches_expected_10": len(mods_paks) == 10,
        "mods_paks": [{"pak_name": p, **counts[p]} for p in mods_paks],
        "paks_named_Mod_outside_rule": other_mod_named,
        "exclusion_declaration": "Baseline asset resolution uses ONLY official PAK/catalog baseline and excludes these 10 Paks/mods override packages (no override resolution is consulted).",
        "anka_official_pak_samples": anka_samples,
        "anka_official_sample_count": len(anka_samples),
        "assets_present_in_official_paks_despite_mod_override": [{"package_path": p, "official_pak_name": pak} for p, pak in overlap],
    }
    return result, db


def parse_bool(s: str) -> bool:
    if s.lower() in ("1", "true", "yes"):
        return True
    if s.lower() in ("0", "false", "no"):
        return False
    raise argparse.ArgumentTypeError(f"invalid boolean: {s}")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-root", type=Path, default=Path(r"G:\cbjq_recon\ue5_rebuild_resource_pack"))
    ap.add_argument("--work-root", type=Path, default=Path(r"G:\CBJQ_UE5"))
    ap.add_argument("--config-override", help="JSON object string or path to JSON file overriding frozen baseline flags")
    ap.add_argument("--localization", type=int, choices=(0, 1))
    ap.add_argument("--b-open-amend", type=parse_bool)
    ap.add_argument("--b-server-shield", type=parse_bool)
    ap.add_argument("--possession-mode", choices=("fresh_after_atime", "unowned", "owned_at_or_before_atime", "owned_get_time"))
    ap.add_argument("--n-get-time", type=float)
    ap.add_argument("--skip-tests", action="store_true")
    return ap.parse_args(argv)


def overrides_from_args(args: argparse.Namespace) -> Dict[str, Any]:
    ov: Dict[str, Any] = {}
    if args.config_override:
        raw = args.config_override
        p = Path(raw)
        ov.update(json.loads(read_text(p) if p.is_file() else raw))
    if args.localization is not None:
        ov["localization"] = args.localization
    if args.b_open_amend is not None:
        ov["bOpenAmend"] = args.b_open_amend
        ov["SKIN_AMEND_SWITCH"] = 1 if args.b_open_amend else 0
    if args.b_server_shield is not None:
        ov["bServerShield"] = args.b_server_shield
    if args.possession_mode is not None:
        ov["possession_mode"] = args.possession_mode
    if args.n_get_time is not None:
        ov["n_get_time"] = args.n_get_time
        if args.possession_mode is None:
            ov["possession_mode"] = "owned_get_time"
    return ov


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    source_root, work_root = args.source_root.resolve(), args.work_root.resolve()
    gen_dir = work_root / "Generated" / "baseline"
    ev_dir = work_root / "Evidence" / "baseline"
    expected = (work_root / "Generated" / "baseline").resolve()
    if gen_dir.resolve() != expected or gen_dir.parent != (work_root / "Generated").resolve():
        raise RuntimeError("refusing to clean unexpected directory")
    if gen_dir.exists():
        shutil.rmtree(gen_dir)
    gen_dir.mkdir(parents=True, exist_ok=True)
    ev_dir.mkdir(parents=True, exist_ok=True)

    overrides = overrides_from_args(args)
    cfg = make_config(overrides)
    settings_dir = source_root / "client_pak" / "Settings"
    tables, tables_meta, amend_files = load_amend_tables(source_root)
    tindex = TemplateIndex(settings_dir)
    engine = HarmonizeBaseline(cfg, tables, tindex.find)
    off_engine = HarmonizeBaseline({"bOpenAmend": False, "SKIN_AMEND_SWITCH": 0}, tables, tindex.find)

    (gen_dir / "baseline_config.json").write_text(json.dumps({
        **cfg,
        "active_IsFix": engine.is_fix(),
        "active_bNegated": engine.b_negated,
        "active_bOpenAmend": engine.b_open_amend,
        "IsShield_source_semantics": "GID=117,SID_BLACK=17 self shield >0, or LOCALIZATION_TIME_SWITCH / LOCALIZATION_TIME_OVER_SWITCH window relative to account CreateTime; Logged-in bServerShield forces bNegated=false at login, whereas IsFix() still requires IsOpenAmend and not current bNegated.",
        "table_meta": tables_meta,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    jsonl_path = gen_dir / "resolved_paths_baseline.jsonl"
    method_map = {c: m for c, _, _, m, _, _ in AMEND_TABLES}
    counts: Dict[str, Dict[str, int]] = {}
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
        for cat, *_ in AMEND_TABLES:
            st = {"total": 0, "applied": 0, "unchanged": 0}
            for key in sorted(engine.tables[cat].keys(), key=lambda x: (str(type(x)), x)):
                row = engine.tables[cat][key]
                resolved, applied, reason = engine.resolve(cat, key)
                control_val, control_applied, control_reason = off_engine.resolve(cat, key)
                if cat == "amend_3D":
                    flag = engine.is_fix_3d_flag(key)
                    reason = f"3D_no_path_replacement(boolean_policy_only,is_fix_3d_flag={flag}); underlying={reason}"
                    applied_out = False
                else:
                    flag = None
                    applied_out = applied
                rec = {
                    "category": cat,
                    "lua_table": tables_meta[cat]["lua_table"],
                    "method": method_map[cat],
                    "input_key": key,
                    "resolved_value": resolved,
                    "applied": applied_out,
                    "redirect_applied": applied if cat != "amend_3D" else False,
                    "reason": reason,
                    "gdpl": row["tbGDPL"],
                    "is_fix_3d_flag": flag,
                    "control_disabled": {
                        "resolved_value": control_val,
                        "applied": control_applied,
                        "reason": control_reason,
                        "unchanged_as_input": control_val == engine._coerce_value(key, tables_meta[cat]["key_type"]),
                    },
                }
                f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
                st["total"] += 1
                st["applied"] += 1 if applied_out else 0
                st["unchanged"] += 0 if applied_out else 1
            counts[cat] = st

    mech_data, mech_inputs = analyze_mechanism(source_root, work_root, settings_dir, engine, tables_meta)
    mech_json = ev_dir / "mechanism_3d.json"
    mech_md = ev_dir / "mechanism_3d.md"
    mech_json.write_text(json.dumps(mech_data, ensure_ascii=False, indent=2), encoding="utf-8")
    write_mechanism_markdown(mech_md, mech_data)

    policy = {
        "scenario": cfg["scenario"],
        "global_3d_policy": {
            "IsFix": engine.is_fix(),
            "localization": cfg["localization"],
            "SKIN_AMEND_SWITCH": cfg["SKIN_AMEND_SWITCH"],
            "bOpenAmend": engine.b_open_amend,
            "bNegated": engine.b_negated,
            "bServerShield": cfg["bServerShield"],
            "is_fix_3d_flag_for_unlisted_path": engine.is_fix_3d_flag("/Game/Example/AnyBodyMesh.AnyBodyMesh"),
            "is_fix_3d_flag_for_empty_string_GirlRush": engine.is_fix_3d_flag(""),
            "bSkinPartModify": {
                "lua_caller_argument_default": False,
                "source": "Preview/ViewMain.lua:57 bSkinPartModify = bSkinPartModify or false; Preview.lua StartViewControl forwards caller bSkinPartModify",
                "bp_class_default_SkinPartModify": mech_data["view_main_probe"][[k for k in mech_data["view_main_probe"] if "View_Main_bp" in k][0]]["view_main_bp_c_properties"].get("SkinPartModify"),
                "proven": True,
            },
            "bSkinPartModifyAllAge": {
                "baseline_value": engine.is_fix() and True,
                "computation": "ViewMain.IsFixModel(Model): IsFix() then IsFix3DPath(SkeletalMesh path) (or bFix if mesh unavailable)",
                "passed_as": "BPViewMain:Main(..., bSkinPartModify, bSkinPartModifyAllAge, partArray)",
                "proven": True,
            },
            "paths_unchanged_by_Amend3D": True,
        },
        "amend_3D_mapping_rows": mech_data["amend_3D"]["rows"],
        "holy_light_mouse_green": mech_data["holy_mouse_green_policy"],
        "support_manifestation_field_values": mech_data["settings_evidence"]["support_manifestation"],
        "layer_verification": mech_data["proven_matrix"],
        "native_boundary": mech_data["conclusion"]["native_boundary"],
    }
    (gen_dir / "baseline_3d_policy.json").write_text(json.dumps(policy, ensure_ascii=False, indent=2), encoding="utf-8")

    mods_data, db_path = build_mods_exclusion(source_root)
    (gen_dir / "mods_exclusion_check.json").write_text(json.dumps(mods_data, ensure_ascii=False, indent=2), encoding="utf-8")

    test_result: Dict[str, Any]
    if args.skip_tests:
        test_result = {"ran": False}
    else:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "-v", "test_harmonize_baseline.py"],
            cwd=str(Path(__file__).resolve().parent), env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        tail = proc.stderr.strip().splitlines()
        test_result = {
            "ran": True, "returncode": proc.returncode, "passed": proc.returncode == 0,
            "command": "python -m unittest -v test_harmonize_baseline.py",
            "summary_tail": tail[-4:], "stdout_tail": proc.stdout[-1000:], "stderr_full_tail": proc.stderr[-4000:],
        }

    input_files = sorted(set(
        amend_files + tindex.sources + mech_inputs + [db_path,
        source_root / "client_lua" / "Script" / "Resource" / "ResourceAmend.lua"]
    ))
    input_hashes = {str(p): sha256_file(p) for p in input_files if p.is_file()}
    outputs = sorted([p for p in gen_dir.iterdir() if p.is_file()] + [mech_json, mech_md])
    manifest = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "python_version": sys.version,
        "script": {"path": str(Path(__file__).resolve()), "sha256": sha256_file(Path(__file__).resolve())},
        "test_module": {"path": str((Path(__file__).parent / "test_harmonize_baseline.py").resolve()),
                        "sha256": sha256_file(Path(__file__).parent / "test_harmonize_baseline.py")},
        "scenario": cfg["scenario"],
        "active_config": cfg,
        "input_files_sha256": input_hashes,
        "outputs_sha256_excluding_manifest": {str(p): sha256_file(p) for p in outputs},
        "unittest": test_result,
        "statistics": {
            "resolved_paths_rows": sum(v["total"] for v in counts.values()),
            "by_table": counts,
            "amend_3D_rows": len(engine.tables["amend_3D"]),
            "mods_excluded_paks": mods_data["mods_pak_count"],
            "anka_official_samples": mods_data["anka_official_sample_count"],
            "template_index_gdpl_entries": len(tindex.rows),
        },
        "source_boundaries": {
            "source_root_read_only": str(source_root),
            "reads_only_reconstructed_pack_and_existing_probe_json": True,
            "D_drive_not_accessed_or_modified": True,
            "mods_paks_excluded": True,
            "offline_template_note": "Offline template index reads item/templates/*.txt ATime columns; native UItem.FindTemplate and account possession/GetTime caches are simulated by explicit policy parameters.",
            "native_boundary": "native_boundary",
        },
    }
    (gen_dir / "baseline_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": True, "gen_dir": str(gen_dir), "ev_dir": str(ev_dir),
        "stats": manifest["statistics"], "unittest_passed": test_result.get("passed"),
        "active_IsFix": engine.is_fix(),
    }, ensure_ascii=False, indent=2))
    return 0 if test_result.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
