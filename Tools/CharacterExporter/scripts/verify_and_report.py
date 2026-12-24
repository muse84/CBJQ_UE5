"""Independent structural verifier for CharacterExporter outputs.
Reads manifest.json + GLB binary/JSON + PNG (PIL), checks SHA256, vertex/skin counts,
bone hierarchy, animation tracks and actual motion; rewrites ok fields from evidence.
"""
from __future__ import annotations
import hashlib, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image

OUT_ROOT = Path(r"G:\CBJQ_UE5\Generated\characters")
EV_DIR = Path(r"G:\CBJQ_UE5\Evidence\characters")
CT = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "<f4"}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parse_glb(path: Path):
    data = path.read_bytes()
    magic, ver, total = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and ver == 2 and total == len(data), (path, magic, ver, total, len(data))
    off = 12
    gltf = None
    bin_chunk = b""
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from("<II", data, off)
        payload = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            gltf = json.loads(payload.decode("utf-8").rstrip("\x00 "))
        elif ctype == 0x004E4942:
            bin_chunk = payload
        off += 8 + clen
    assert gltf is not None, f"no JSON chunk in {path}"
    return gltf, bin_chunk


def accessor(gltf, buf: bytes, idx: int) -> np.ndarray:
    acc = gltf["accessors"][idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    boff = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    stride = bv.get("byteStride")
    dt = np.dtype(CT[acc["componentType"]])
    ncomp = NCOMP[acc["type"]]
    if stride and stride != dt.itemsize * ncomp:
        out = np.zeros((n, ncomp), dtype=dt)
        for i in range(n):
            s = boff + i * stride
            out[i] = np.frombuffer(buf, dtype=dt, count=ncomp, offset=s)
        arr = out
    else:
        arr = np.frombuffer(buf, dtype=dt, count=n * ncomp, offset=boff).reshape(n, ncomp)
    if acc.get("normalized"):
        arr = arr.astype(np.float32) / 255.0
    return arr


def inspect_glb(path: Path):
    gltf, buf = parse_glb(path)
    nodes = gltf.get("nodes", [])
    skins = gltf.get("skins", [])
    prim_info = []
    verts_total = 0
    has_weights = True
    weights_sum_min = None
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            at = pr.get("attributes", {})
            pcount = int(gltf["accessors"][at["POSITION"]]["count"]) if "POSITION" in at else 0
            verts_total += pcount
            wsum_range = None
            if "JOINTS_0" in at and "WEIGHTS_0" in at:
                j = accessor(gltf, buf, at["JOINTS_0"])
                w = accessor(gltf, buf, at["WEIGHTS_0"])
                ws = w.sum(axis=1)
                wsum_range = [round(float(ws.min()), 3), round(float(ws.max()), 3)]
                if len(j) != pcount or (ws.max() < 0.5):
                    has_weights = False
            else:
                has_weights = False
            prim_info.append({"position_vertices": pcount, "material": pr.get("material"), "weight_sum_range": wsum_range})
    joint_counts = [len(s.get("joints", [])) for s in skins]
    max_joint = 0
    if skins:
        for mesh in gltf.get("meshes", []):
            for pr in mesh.get("primitives", []):
                if "JOINTS_0" in pr["attributes"]:
                    j = accessor(gltf, buf, pr["attributes"]["JOINTS_0"])
                    max_joint = max(max_joint, int(j.max()))
    # hierarchy validity: parent indices exist
    parent_ok = True
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            if c < 0 or c >= len(nodes):
                parent_ok = False
    anims = []
    for a in gltf.get("animations", []):
        max_t = 0.0
        rot_motion = 0.0
        pos_motion = 0.0
        nch = len(a.get("channels", []))
        rot_channels = 0
        for ch in a.get("channels", []):
            smp = a["samplers"][ch["sampler"]]
            t = accessor(gltf, buf, smp["input"]).reshape(-1)
            v = accessor(gltf, buf, smp["output"])
            max_t = max(max_t, float(t.max()) if len(t) else 0.0)
            if len(v) > 1:
                diff = np.abs(np.diff(v, axis=0)).max()
                if ch["target"].get("path") == "rotation":
                    rot_motion = max(rot_motion, float(diff))
                    rot_channels += 1
                elif ch["target"].get("path") == "translation":
                    pos_motion = max(pos_motion, float(diff))
        anims.append({"name": a.get("name"), "channels": nch, "rot_channels": rot_channels,
                      "duration_max_input_s": round(max_t, 4), "max_frame_rot_delta": round(rot_motion, 5),
                      "max_frame_pos_delta": round(pos_motion, 5),
                      "moving": bool(rot_motion > 1e-4 or pos_motion > 1e-4)})
    return {
        "node_count": len(nodes), "mesh_vertices_total": int(verts_total),
        "skins": len(skins), "joint_counts": joint_counts, "max_joint_index": max_joint,
        "hierarchy_ok": parent_ok, "skin_weights_ok": has_weights,
        "primitives": prim_info,
        "materials": [m.get("name") for m in gltf.get("materials", [])],
        "animation_count": len(anims), "animations": anims,
        "animations_moving": sum(1 for x in anims if x["moving"]),
    }


def main():
    EV_DIR.mkdir(parents=True, exist_ok=True)
    mpath = OUT_ROOT / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    report = {
        "schema": "cbjq-girl001-export-verification/1",
        "manifest_path": str(mpath),
        "verified_with": "python GLB binary parser (numpy) + PIL.Image; file existence, size, SHA256, vertex/skin/joint/weight/track/motion checks",
        "groups": [],
    }
    overall_ok = True
    for g in manifest["groups"]:
        gname = g["group"]
        checks = []
        g_ok = True
        for a in g["assets"]:
            rel = a.get("file")
            t = a["type"]
            rec = {"type": t, "package_path": a.get("package_path"), "file": rel, "sha256_manifest": a.get("sha256"), "checks": {}}
            ok = True
            if t == "weapon_mesh" and a.get("status") == "missing":
                # Explicitly missing SKM is accepted per spec (no accessory substitution).
                rec["expected_missing"] = True
                rec["static_ref_check"] = None
                srel = a.get("static_weapon_reference_file")
                if srel:
                    sp = OUT_ROOT / srel
                    if sp.exists() and sp.stat().st_size > 0:
                        si = inspect_glb(sp)
                        rec["static_ref_check"] = {"file": srel, "vertices": si["mesh_vertices_total"], "ok": si["mesh_vertices_total"] > 0}
                rec["ok"] = True
                checks.append(rec)
                continue

            p = OUT_ROOT / rel if rel else None
            exists = p is not None and p.is_file()
            size = p.stat().st_size if exists else 0
            sha_ok = exists and sha256_file(p) == a.get("sha256")
            rec["checks"].update({"exists": exists, "bytes": size, "sha256_match": sha_ok})
            ok = exists and size > 0 and sha_ok
            if t == "texture" and exists:
                try:
                    with Image.open(p) as im:
                        im.load()
                        rec["checks"]["pil"] = {"format": im.format, "mode": im.mode, "size": list(im.size)}
                        ok = ok and im.size[0] > 0 and im.size[1] > 0
                except Exception as e:
                    rec["checks"]["pil_error"] = repr(e)
                    ok = False
            elif t in ("body_mesh", "face_mesh", "anim_body", "anim_face") and exists:
                try:
                    info = inspect_glb(p)
                    rec["checks"]["glb"] = info
                    ok = ok and info["mesh_vertices_total"] > 0 and info["skins"] > 0 and info["joint_counts"][0] > 0 and info["hierarchy_ok"] and info["max_joint_index"] < info["joint_counts"][0]
                    if t == "body_mesh":
                        ok = ok and info["skin_weights_ok"]
                    if t in ("anim_body", "anim_face"):
                        expected_min = 2 if t == "anim_body" else 1
                        ok = ok and info["animation_count"] >= expected_min and info["animations_moving"] >= expected_min
                        rec["moving_clip_names"] = [x["name"] for x in info["animations"] if x["moving"]]
                        rec["static_clip_names"] = [x["name"] for x in info["animations"] if not x["moving"]]
                except Exception as e:
                    rec["checks"]["glb_error"] = repr(e)
                    ok = False
            # Also verify secondary mesh_reference_file for anim entries
            if t in ("anim_body", "anim_face") and a.get("mesh_reference_file"):
                mp2 = OUT_ROOT / a["mesh_reference_file"]
                rec["checks"]["mesh_ref_exists"] = mp2.is_file() and mp2.stat().st_size > 0
            rec["ok"] = bool(ok)
            a["ok"] = bool(ok) if a.get("status") != "missing" else a.get("ok")
            checks.append(rec)
            if not ok:
                g_ok = False

        # Bone & skeleton independence summary
        bmesh = next((x for x in g["assets"] if x["type"] == "body_mesh"), {})
        fmesh = next((x for x in g["assets"] if x["type"] == "face_mesh"), {})
        banim = next((x for x in g["assets"] if x["type"] == "anim_body"), {})
        fanim = next((x for x in g["assets"] if x["type"] == "anim_face"), {})
        face_independent = bool(fmesh.get("skeleton_path") and fmesh.get("skeleton_path") != bmesh.get("skeleton_path") and fmesh.get("skeleton_is_independent_face"))
        if not (bmesh.get("ok") and fmesh.get("ok") and face_independent):
            g_ok = False
        g["ok"] = bool(g_ok)
        overall_ok = overall_ok and g_ok
        report["groups"].append({
            "group": gname,
            "ok": bool(g_ok),
            "body_skeleton": bmesh.get("skeleton_path"),
            "face_skeleton": fmesh.get("skeleton_path"),
            "face_skeleton_independent": face_independent,
            "face_head_bones": fmesh.get("head_bones"),
            "body_root_bone": bmesh.get("root_bone"),
            "face_root_bone": fmesh.get("root_bone"),
            "body_clips": banim.get("clip_count", 0),
            "face_clips": fanim.get("clip_count", 0),
            "weapon_mesh_status": next((x.get("status") for x in g["assets"] if x["type"] == "weapon_mesh"), None),
            "weapon_missing_reason": next((x.get("missing_reason") for x in g["assets"] if x["type"] == "weapon_mesh"), None),
            "warnings": g.get("warnings"),
            "unresolved": g.get("unresolved"),
            "asset_checks": checks,
        })
    manifest["ok"] = bool(overall_ok)
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    report["ok"] = bool(overall_ok)
    report["summary"] = {k: [r[k] for r in report["groups"]] for k in ("group", "ok", "body_clips", "face_clips", "face_skeleton_independent", "weapon_mesh_status")}
    out = EV_DIR / "girl001_export_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "summary": report["summary"], "report": str(out)}, ensure_ascii=False, indent=2))
    for gr in report["groups"]:
        bad = [c for c in gr["asset_checks"] if not c.get("ok")]
        print("bad assets:", [(b["type"], b["file"], b["checks"].get("glb_error")) for b in bad])
        for c in gr["asset_checks"]:
            if "moving_clip_names" in c:
                print(c["type"], "moving:", len(c["moving_clip_names"]), "static:", c["static_clip_names"])
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
