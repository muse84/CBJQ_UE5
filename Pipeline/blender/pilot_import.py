"""Headless import validation for the Blender pilot.

Usage (from anywhere, Blender 5.2 LTS portable):
  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P G:/CBJQ_UE5/Pipeline/blender/pilot_import.py -- \
      --src G:/CBJQ_UE5/Evidence/m6/blender_pilot/src/psk \
      --anim G:/cbjq_recon/anka_pack/animations \
      --out G:/CBJQ_UE5/Evidence/m6/blender_pilot/import_report.json

Imports:
  * girl001 (UnitId) body PSK + legacy_raw login animation PSA
  * girl001_01 (outfit) body PSK + outfit idle PSA
  * wp07a_a001a weapon PSKX
and writes a JSON report with object names, bones, verts/faces, material slots,
UVs, raw dimensions, skeleton differences, PSA playback checks and timings.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot_common as pc  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="CBJQ Blender pilot import validation")
    p.add_argument("--src", default=str(pc.DEFAULT_SRC))
    p.add_argument("--anim", default=str(pc.DEFAULT_ANIM))
    p.add_argument("--out", default=str(pc.DEFAULT_OUT / "import_report.json"))
    return p.parse_args(argv)


def main():
    args = parse_args()
    src = Path(args.src)
    anim = Path(args.anim)
    t_total = time.perf_counter()

    pc.reset_scene(enable_addon=True)
    report = {
        "blender": pc.blender_info(),
        "addon": {
            "module": pc.ADDON_MODULE,
            "enabled": pc.ADDON_MODULE in [a.module for a in bpy.context.preferences.addons],
            "operators": {
                "psk.import_file": hasattr(bpy.ops.psk, "import_file"),
                "psa.import_all": hasattr(bpy.ops.psa, "import_all"),
            },
        },
        "units": {"raw_to_meters": pc.RAW_TO_METERS, "note": "PSK keeps UE centimetres; scale 0.01 needed"},
        "assets": {},
        "animations": {},
        "timings": {},
        "issues": [],
    }

    arms = {}
    meshes = {}

    # --- meshes ------------------------------------------------------------
    for key in ("girl001_body", "girl001_01_outfit", "wp07a_weapon"):
        spec = pc.ASSETS[key]
        psk_path = src / spec["psk"]
        arm, mesh, dt, _objs = pc.import_psk(psk_path)
        st = pc.mesh_stats(mesh, arm)
        st["label"] = spec["label"]
        st["source"] = str(psk_path).replace("\\", "/")
        st["import_seconds"] = round(dt, 3)
        if key != "wp07a_weapon":
            st["mesh_facing_x_sign"] = pc.REST_MESH_FACING_X[key]
            st["toe_bone_facing_x_sign"] = pc.facing_sign(arm)
        report["assets"][key] = st
        arms[key] = arm
        meshes[key] = mesh
        print("IMPORTED", key, "bones", st["bones"], "verts", st["verts"], "tris", st["tris"],
              "mats", st["material_slots"], "dims", st["raw_dims"], "sec", dt)

    # --- faces (separate SKMs attached to the body armature) -----------------
    report["faces"] = {}
    for body_key, face_spec in pc.FACE_ASSETS.items():
        face_path = src / face_spec["psk"]
        if not face_path.exists():
            report["faces"][body_key] = {"error": f"missing {face_path}"}
            report["issues"].append(f"face SKM missing: {face_path}")
            continue
        f_arm, f_mesh, f_dt, _ = pc.import_psk(face_path)
        fst = pc.mesh_stats(f_mesh, f_arm)
        fst["source"] = str(face_path).replace("\\", "/")
        fst["import_seconds"] = round(f_dt, 3)
        fst["attach"] = pc.attach_face(f_arm, f_mesh, arms[body_key], yaw=pc.REST_MESH_YAW[body_key])
        bpy.context.view_layer.update()
        fmn, fmx = pc.eval_world_bbox([f_mesh])
        fst["bbox_after_attach_raw"] = {"min": [round(v, 2) for v in fmn], "max": [round(v, 2) for v in fmx]}
        report["faces"][body_key] = fst
        print("FACE", body_key, "bones", fst["bones"], "verts", fst["verts"], "mats", fst["materials"],
              "attach", fst["attach"], "bbox", fst["bbox_after_attach_raw"])

    # --- skeleton diff (girl001 body vs outfit) -----------------------------
    report["skeleton_diff_outfit_vs_girl001"] = pc.skeleton_diff(
        arms["girl001_body"], arms["girl001_01_outfit"]
    )
    print("SKEL_DIFF", json.dumps(report["skeleton_diff_outfit_vs_girl001"], ensure_ascii=False))

    # --- animations --------------------------------------------------------
    for key in ("girl001_body", "girl001_01_outfit"):
        spec = pc.ASSETS[key]
        if not spec["psa"]:
            continue
        psa_path = anim / spec["psa"]
        if not psa_path.exists():
            report["issues"].append(f"PSA missing: {psa_path}")
            continue
        action, info = pc.import_psa(arms[key], psa_path, bpy.context.scene)
        info["label"] = spec["label"]
        fr = info["frame_range"]
        f0 = int(fr[0])
        f_mid = int(round((fr[0] + fr[1]) / 2.0))
        f1 = int(fr[1])
        info["pose_motion_start_to_mid"] = pc.pose_motion(arms[key], f0, f_mid)
        info["pose_motion_start_to_end"] = pc.pose_motion(arms[key], f0, f1)
        info["action_slots"] = [s.identifier for s in action.slots] if action else []
        report["animations"][key] = info
        print("PSA", key, json.dumps(info, ensure_ascii=False))

    # --- global checks -----------------------------------------------------
    trimesh = pc.pose_motion(arms["girl001_body"], 0, 1)
    report["timings"]["total_seconds"] = round(time.perf_counter() - t_total, 2)

    if report["assets"]["girl001_body"]["auto_image_texture_nodes"] == 0:
        report["issues"].append(
            "PSK importer does not attach textures: every material comes in as a bare material "
            "with the slot name only; textures must be wired from UModel PNGs + <slot>.props.txt"
        )
    if report["skeleton_diff_outfit_vs_girl001"]["only_a"] or report["skeleton_diff_outfit_vs_girl001"]["only_b"]:
        report["issues"].append("outfit armature is not bone-identical to girl001 body (see skeleton_diff)")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", out_path, "total_sec", report["timings"]["total_seconds"])


if __name__ == "__main__":
    main()
