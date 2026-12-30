"""Headless Cycles render pilot: 2K character hero shot + asset contact sheet.

Usage (Blender 5.2 LTS portable, from anywhere):
  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P G:/CBJQ_UE5/Pipeline/blender/pilot_render.py -- \
      --src G:/CBJQ_UE5/Evidence/m6/blender_pilot/src/psk \
      --anim G:/cbjq_recon/anka_pack/animations \
      --outdir G:/CBJQ_UE5/Evidence/m6/blender_pilot \
      --device HIP --hero-samples 128 --sheet-samples 64

Outputs (in --outdir):
  hero_girl001_2k.png   2560x1440 Cycles render of girl001 (UnitId) in the login pose
  contact_sheet.png     2000x1500 orthographic sheet: girl001 / girl001_01 (outfit) / wp07a (weapon),
                        bottom row front view, top row side view, original textures
  render_report.json    device, samples, per-stage timings, material/texture logs, image list
Add --preview for a fast low-res sanity render (writes preview_*.png instead).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot_common as pc  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="CBJQ Blender pilot render")
    p.add_argument("--src", default=str(pc.DEFAULT_SRC))
    p.add_argument("--anim", default=str(pc.DEFAULT_ANIM))
    p.add_argument("--outdir", default=str(pc.DEFAULT_OUT))
    p.add_argument("--device", default="HIP", help="HIP | CUDA | OPTIX | ONEAPI | CPU")
    p.add_argument("--hero-samples", type=int, default=128)
    p.add_argument("--sheet-samples", type=int, default=64)
    p.add_argument("--hero-res", default="2560x1440")
    p.add_argument("--sheet-width", type=int, default=2000)
    p.add_argument("--hero-frame", type=int, default=60)
    p.add_argument("--sheet-frame", type=int, default=20)
    p.add_argument("--only", choices=["hero", "sheet"], default=None)
    p.add_argument("--preview", action="store_true")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Sheet helpers
# ---------------------------------------------------------------------------
def center_on_column(rig, col_x: float, shelf_top: float):
    """Center the evaluated mesh bbox on col_x and drop it onto shelf_top."""
    arm = rig["arm"]
    bpy.context.view_layer.update()
    mn, mx = pc.eval_world_bbox(pc.rig_meshes(rig))
    cx = (mn.x + mx.x) / 2.0
    arm.location.x += col_x - cx
    arm.location.z += shelf_top - mn.z
    bpy.context.view_layer.update()
    return pc.eval_world_bbox(pc.rig_meshes(rig))


def make_slab(scene, name, center_x, center_y, top_z, size_x, size_y, thickness, mat):
    me = bpy.data.meshes.new(name)
    hx, hy, h = size_x / 2, size_y / 2, thickness
    verts = [(-hx, -hy, -h), (hx, -hy, -h), (hx, hy, -h), (-hx, hy, -h),
             (-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = (center_x, center_y, top_z)
    scene.collection.objects.link(ob)
    me.materials.append(mat)
    return ob


def make_shelf_material():
    mat = bpy.data.materials.new("PilotShelfMat")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.022, 0.028, 0.042, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.2
    return mat


def make_label(scene, text, x, y, z, size=0.062):
    cu = bpy.data.curves.new(type="FONT", name="Label_" + text[:16])
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "BOTTOM_BASELINE"
    ob = bpy.data.objects.new("Label_" + text[:16], cu)
    ob.location = (x, y, z)
    ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.get("PilotLabelMat")
    if mat is None:
        mat = bpy.data.materials.new("PilotLabelMat")
        try:
            mat.use_nodes = True
        except Exception:
            pass
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1.0)
        em.inputs["Strength"].default_value = 1.4
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    cu.materials.append(mat)
    return ob


def aim_lights(lights, preset: str):
    specs = {
        "hero": {
            "key": ((2.3, -3.0, 2.7), (0.0, 0.0, 1.05), 420.0, 2.2),
            "fill": ((-2.9, -2.2, 1.5), (0.0, 0.0, 0.95), 150.0, 3.0),
            "rim": ((1.5, 2.6, 2.5), (0.0, 0.0, 1.25), 520.0, 1.4),
            "top": ((-0.4, 0.4, 3.4), (0.0, 0.0, 1.1), 160.0, 1.6),
        },
        "sheet": {
            "key": ((3.4, -4.2, 4.0), (0.0, 0.0, 1.95), 950.0, 3.2),
            "fill": ((-3.8, -3.4, 2.4), (0.0, 0.0, 1.85), 380.0, 4.2),
            "rim": ((2.2, 3.2, 3.6), (0.0, 0.0, 2.15), 900.0, 2.0),
            "top": ((0.0, 0.6, 5.2), (0.0, 0.0, 1.9), 420.0, 3.2),
        },
    }[preset]
    for name, (loc, target, energy, size) in specs.items():
        ob = lights[name]
        ob.data.energy = energy
        ob.data.size = size
        pc.look_at(ob, loc, target)


def frame_hero_camera(cam, mn: Vector, mx: Vector, az_deg=28.0, el_deg=5.0, fill=0.86, lens=55.0, res_x=2560, res_y=1440):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.sensor_width = 36.0
    cam.data.sensor_fit = "HORIZONTAL"
    height = mx.z - mn.z
    fov_v = 2.0 * math.atan((36.0 * res_y / res_x * 0.5) / lens)
    dist = (height / fill) / (2.0 * math.tan(fov_v / 2.0))
    target = Vector(((mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0, mn.z + height * 0.52))
    az, el = math.radians(az_deg), math.radians(el_deg)
    offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    pc.look_at(cam, target + offset, target)
    return {"distance": round(dist, 3), "target": [round(v, 3) for v in target], "lens": lens}


def setup_sheet_camera(cam, ortho_scale=5.5, center_z=1.88):
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho_scale
    cam.data.sensor_fit = "AUTO"
    pc.look_at(cam, (0.0, -14.0, center_z), (0.0, 0.0, center_z))


# ---------------------------------------------------------------------------
def main():
    args = parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    src = Path(args.src)
    anim = Path(args.anim)
    res_x, res_y = (int(v) for v in args.hero_res.lower().split("x"))
    sheet_w = int(args.sheet_width)
    sheet_h = int(round(sheet_w * 0.75))
    hero_name = "preview_hero.png" if args.preview else "hero_girl001_2k.png"
    sheet_name = "preview_sheet.png" if args.preview else "contact_sheet.png"
    hero_samples = 24 if args.preview else args.hero_samples
    sheet_samples = 16 if args.preview else args.sheet_samples
    if args.preview:
        res_x, res_y = 1280, 720
        sheet_w, sheet_h = 1000, 750

    t0 = time.perf_counter()
    scene = pc.reset_scene(enable_addon=True)
    report = {
        "blender": pc.blender_info(),
        "args": vars(args),
        "stage_seconds": {},
        "materials": {},
        "outputs": {},
        "sheet_layout": {
            "columns": ["girl001 (UnitId)", "girl001_01 (outfit)", "wp07a (weapon)"],
            "rows": ["front view (bottom)", "side view (top)"],
            "ortho_scale_m": 5.5,
        },
    }

    # ---- import assets (4 skm + face skms + 1 static mesh) -------------------
    t = time.perf_counter()
    rigs = {}
    for key in ("girl001_body", "girl001_01_outfit", "wp07a_weapon"):
        spec = pc.ASSETS[key]
        arm, mesh, dt, _ = pc.import_psk(src / spec["psk"])
        rigs[key] = pc.make_rig(arm, mesh)
        report.setdefault("import_seconds", {})[key] = round(dt, 3)
    report["faces"] = {}
    for body_key, face_spec in pc.FACE_ASSETS.items():
        face_path = src / face_spec["psk"]
        if not face_path.exists():
            report["faces"][body_key] = {"error": f"missing {face_path}"}
            continue
        f_arm, f_mesh, f_dt, _ = pc.import_psk(face_path)
        report["import_seconds"][body_key + "_face"] = round(f_dt, 3)
        att = pc.attach_face(f_arm, f_mesh, rigs[body_key]["arm"], yaw=pc.REST_MESH_YAW[body_key])
        rigs[body_key]["face_arm"] = f_arm
        rigs[body_key]["face_mesh"] = f_mesh
        report["faces"][body_key] = {"file": face_path.name, "import_seconds": round(f_dt, 3), **att}
    report["stage_seconds"]["import"] = round(time.perf_counter() - t, 3)

    # ---- materials from original textures ----------------------------------
    t = time.perf_counter()
    lib = pc.TextureLibrary(src)
    for key, rig in rigs.items():
        recs = pc.build_materials_for_mesh(rig["mesh"], lib)
        if rig.get("face_mesh") is not None:
            recs += pc.build_materials_for_mesh(rig["face_mesh"], lib)
        report["materials"][key] = recs
    report["stage_seconds"]["materials"] = round(time.perf_counter() - t, 3)

    # ---- animations ---------------------------------------------------------
    t = time.perf_counter()
    report["animations"] = {}
    for key in ("girl001_body", "girl001_01_outfit"):
        spec = pc.ASSETS[key]
        act, info = pc.import_psa(rigs[key]["arm"], anim / spec["psa"], scene)
        rigs[key]["action"] = act
        report["animations"][key] = info
    report["stage_seconds"]["animations"] = round(time.perf_counter() - t, 3)

    # ---- scene / studio -----------------------------------------------------
    t = time.perf_counter()
    pc.build_world(scene, strength=0.55)
    ground = pc.build_ground(scene)
    lights = pc.build_lights(scene)
    cam = pc.make_camera(scene)
    report["stage_seconds"]["studio"] = round(time.perf_counter() - t, 3)

    # ---- Cycles device ------------------------------------------------------
    device_info = pc.configure_cycles(scene, device=args.device, samples=hero_samples)
    report["device"] = device_info
    print("DEVICE", device_info.get("device_used"), device_info.get("compute_device_type"),
          [d["name"] for d in device_info.get("devices", []) if d["use"]])

    # =========================================================================
    # 1) Hero 2K render: girl001 only
    # =========================================================================
    if args.only in (None, "hero"):
        aim_lights(lights, "hero")
        for key, rig in rigs.items():
            pc.set_rig_visible(rig, key == "girl001_body")
        # PSK keeps UE axes (character faces +X); rot_z=-90 deg turns her to face -Y (camera).
        pc.place_rig(rigs["girl001_body"], (0, 0, 0), rot_z=math.radians(-90.0))
        ground.location.z = 0.0
        scene.frame_set(args.hero_frame)
        bpy.context.view_layer.update()
        mn, mx = pc.eval_world_bbox(pc.rig_meshes(rigs["girl001_body"]))
        report["hero_bbox_m"] = {"min": [round(v, 3) for v in mn], "max": [round(v, 3) for v in mx]}
        cam_info = frame_hero_camera(cam, mn, mx, res_x=res_x, res_y=res_y)
        report["hero_camera"] = cam_info
        scene.cycles.samples = hero_samples
        hero_sec = pc.render_still(scene, outdir / hero_name, res_x, res_y)
        report["outputs"]["hero"] = {
            "file": hero_name, "resolution": [res_x, res_y], "samples": hero_samples,
            "frame": args.hero_frame, "render_seconds": hero_sec, "camera": cam_info,
        }
        report.setdefault("render_seconds", {})["hero"] = hero_sec
        print("HERO_RENDERED", hero_name, res_x, res_y, "samples", hero_samples, "sec", hero_sec)

    # =========================================================================
    # 2) Contact sheet: 3 columns x 2 rows in one orthographic render
    # =========================================================================
    if args.only in (None, "sheet"):
        t_sheet = time.perf_counter()
        aim_lights(lights, "sheet")
        ground.location.z = -0.30
        cols = {"girl001_body": -1.8, "girl001_01_outfit": 0.0, "wp07a_weapon": 1.8}
        labels = {
            "girl001_body": "girl001 (UnitId)",
            "girl001_01_outfit": "girl001_01 (outfit)",
            "wp07a_weapon": "wp07a (weapon)",
        }
        shelf_top_1, shelf_top_2 = 0.0, 1.98
        # rest-space mesh facing: girl001 body faces +X, the girl001_01 outfit mesh faces -X
        signs = {k: pc.REST_MESH_FACING_X[k] for k in cols}
        report["sheet_facing_x_sign"] = signs
        print("SHEET_FACING", signs)

        # --- front row (bottom): original rigs, turned to face -Y (camera)
        for key, x in cols.items():
            rig = rigs[key]
            pc.set_rig_visible(rig, True)
            if key == "wp07a_weapon":
                # flat 41x19x4 cm slab in XY -> stand upright, face toward -Y
                pc.place_rig(rig, (x, 0.0, 0.0), rot_z=0.0, rot_x=math.radians(-90.0))
            else:
                pc.place_rig(rig, (x, 0.0, 0.0), rot_z=math.radians(-90.0 * signs[key]))
            mn, mx = center_on_column(rig, x, shelf_top_1)
            print("SHEET_ITEM front", key, "bbox", [round(v, 3) for v in mn], [round(v, 3) for v in mx])

        # --- side row (top): duplicates, turned to face +X (profile to camera)
        for key, x in cols.items():
            rig = rigs[key]
            rig2 = pc.duplicate_rig(scene, rig, rig.get("action"))
            if key == "wp07a_weapon":
                pc.place_rig(rig2, (x, 0.0, 0.0), rot_z=math.radians(90.0), rot_x=math.radians(-90.0))
            else:
                pc.place_rig(rig2, (x, 0.0, 0.0), rot_z=0.0 if signs[key] > 0 else math.radians(180.0))
            mn, mx = center_on_column(rig2, x, shelf_top_2)
            print("SHEET_ITEM side", key, "bbox", [round(v, 3) for v in mn], [round(v, 3) for v in mx])

        # --- shelves + labels
        shelf_mat = make_shelf_material()
        make_slab(scene, "ShelfBottom", 0.0, 0.0, shelf_top_1, 6.2, 1.9, 0.10, shelf_mat)
        make_slab(scene, "ShelfTop", 0.0, 0.0, shelf_top_2, 6.2, 1.9, 0.10, shelf_mat)
        for key, x in cols.items():
            # labels sit on the shelf front face (y=-0.95), inside the slab thickness
            make_label(scene, labels[key] + "  -  front", x, -0.958, shelf_top_1 - 0.082)
            make_label(scene, labels[key] + "  -  side", x, -0.958, shelf_top_2 - 0.082)

        scene.frame_set(args.sheet_frame)
        bpy.context.view_layer.update()
        setup_sheet_camera(cam, ortho_scale=5.5, center_z=1.88)
        scene.cycles.samples = sheet_samples
        sheet_sec = pc.render_still(scene, outdir / sheet_name, sheet_w, sheet_h)
        report["outputs"]["sheet"] = {
            "file": sheet_name, "resolution": [sheet_w, sheet_h], "samples": sheet_samples,
            "frame": args.sheet_frame, "render_seconds": sheet_sec,
        }
        report.setdefault("render_seconds", {})["sheet"] = sheet_sec
        report["stage_seconds"]["sheet_setup"] = round(time.perf_counter() - t_sheet - sheet_sec, 3)
        print("SHEET_RENDERED", sheet_name, sheet_w, sheet_h, "samples", sheet_samples, "sec", sheet_sec)

    # ---- image / texture audit + report -------------------------------------
    imgs = pc.report_images_summary()
    report["images_loaded"] = len([i for i in imgs if i["loaded"]])
    report["images_missing"] = [i["name"] for i in imgs if not i["loaded"]]
    report["images"] = imgs
    report["total_seconds"] = round(time.perf_counter() - t0, 2)
    print("IMAGES loaded", report["images_loaded"], "missing", report["images_missing"])

    rep_name = "preview_render_report.json" if args.preview else "render_report.json"
    (outdir / rep_name).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", outdir / rep_name, "total_sec", report["total_seconds"])


if __name__ == "__main__":
    main()
