"""A/B render of the girl001 skin material v2 (layered) vs baseline in the Blender pilot scene.

Scene / lights / world / ground / pose (frame 60) / cameras are identical to
Evidence/quality/2026-12-31-blender-look/render_closeups.py + hero framing from pilot_render.py.
One variant per invocation so A and B never share scene state:

  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P Pipeline/blender/render_skin_v2_ab.py -- \
      --variant A --outdir Evidence/quality/2026-12-31-blender-skin-v2/A --device HIP --samples 128
  ... --variant B --outdir .../B --skin-v2 [--tex-dir .../textures] [--params-json '{...}']

Outputs in --outdir: closeup_face_2k.png, closeup_bust_2k.png, hero_girl001_2k.png, render_log.json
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
import pilot_render as pr  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="girl001 skin v2 A/B render")
    p.add_argument("--variant", choices=["A", "B"], default="A")
    p.add_argument("--outdir", required=True)
    p.add_argument("--tex-dir", default=str(pc.SKIN_V2_TEX_DIR))
    p.add_argument("--skin-v2", action="store_true", help="enable the layered skin v2 material (forced for --variant B)")
    p.add_argument("--params-json", default=None, help="JSON dict overriding SKIN_V2_PARAMS")
    p.add_argument("--params-file", default=None, help="path to a JSON file overriding SKIN_V2_PARAMS")
    p.add_argument("--device", default="HIP")
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--res", default="2560x1440")
    p.add_argument("--frame", type=int, default=60)
    p.add_argument("--only", default="face,bust,hero", help="comma list of face,bust,hero")
    p.add_argument("--prefix", default="", help="optional output filename prefix (e.g. r2_)")
    return p.parse_args(argv)


def main():
    args = parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    res_x, res_y = (int(v) for v in args.res.lower().split("x"))
    shots = [s.strip().lower() for s in args.only.split(",") if s.strip()]
    use_v2 = bool(args.skin_v2 or args.variant == "B")
    skin_params = json.loads(args.params_json) if args.params_json else None
    if args.params_file:
        override = json.loads(Path(args.params_file).read_text(encoding="utf-8"))
        skin_params = dict(skin_params or {}, **override)

    t0 = time.perf_counter()
    scene = pc.reset_scene(enable_addon=True)
    src = pc.DEFAULT_SRC
    anim = pc.DEFAULT_ANIM
    report = {
        "variant": args.variant,
        "skin_v2_enabled": use_v2,
        "args": {k: v for k, v in vars(args).items()},
        "blender": pc.blender_info(),
        "render_seconds": {},
        "outputs": {},
        "materials": {},
    }

    arm, mesh, dt, _ = pc.import_psk(src / pc.ASSETS["girl001_body"]["psk"])
    rig = pc.make_rig(arm, mesh)
    f_arm, f_mesh, f_dt, _ = pc.import_psk(src / pc.FACE_ASSETS["girl001_body"]["psk"])
    pc.attach_face(f_arm, f_mesh, rig["arm"], yaw=pc.REST_MESH_YAW["girl001_body"])
    rig["face_arm"] = f_arm
    rig["face_mesh"] = f_mesh

    lib = pc.TextureLibrary(src)
    report["materials"]["body"] = pc.build_materials_for_mesh(
        rig["mesh"], lib, skin_v2=use_v2, skin_tex_dir=Path(args.tex_dir), skin_params=skin_params)
    report["materials"]["face"] = pc.build_materials_for_mesh(
        rig["face_mesh"], lib, skin_v2=use_v2, skin_tex_dir=Path(args.tex_dir), skin_params=skin_params)

    act, info = pc.import_psa(rig["arm"], anim / pc.ASSETS["girl001_body"]["psa"], scene)
    rig["action"] = act
    report["animation"] = info

    pc.build_world(scene, strength=0.55)
    ground = pc.build_ground(scene)
    lights = pc.build_lights(scene)
    cam = pc.make_camera(scene)
    report["device"] = pc.configure_cycles(scene, device=args.device, samples=args.samples)
    pr.aim_lights(lights, "hero")
    pc.set_rig_visible(rig, True)
    pc.place_rig(rig, (0, 0, 0), rot_z=math.radians(-90.0))
    ground.location.z = 0.0
    scene.frame_set(args.frame)
    bpy.context.view_layer.update()
    mn, mx = pc.eval_world_bbox(pc.rig_meshes(rig))
    report["bbox_min"] = [round(v, 4) for v in mn]
    report["bbox_max"] = [round(v, 4) for v in mx]
    print("BBOX", [round(v, 3) for v in mn], [round(v, 3) for v in mx])

    # Verify the material assignment state actually built (guard against silent no-op).
    mat_nodes = {}
    for m in bpy.data.materials:
        if m.node_tree is not None:
            bs = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]
            mat_nodes[m.name] = {
                "nodes": len(m.node_tree.nodes),
                "subsurface_method": getattr(bs[0], "subsurface_method", None) if bs else None,
            }
    report["material_nodes"] = mat_nodes

    def render_one(name, sec_tag):
        path = outdir / (args.prefix + name)
        sec = pc.render_still(scene, path, res_x, res_y)
        size = path.stat().st_size if path.exists() else None
        report["render_seconds"][sec_tag] = sec
        report["outputs"][sec_tag] = {
            "file": path.name, "resolution": [res_x, res_y], "samples": args.samples,
            "frame": args.frame, "render_seconds": sec, "bytes": size,
        }
        print("RENDERED", args.variant, sec_tag, path.name, "sec", sec, "bytes", size)

    def shotgun_closeup(name, sec_tag, z_frac_from_top, lens, dist, az_deg, el_deg):
        cam.data.type = "PERSP"
        cam.data.lens = lens
        cam.data.sensor_width = 36.0
        cam.data.sensor_fit = "HORIZONTAL"
        h = mx.z - mn.z
        center = Vector(((mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0, mx.z - h * z_frac_from_top))
        az, el = math.radians(az_deg), math.radians(el_deg)
        offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
        pc.look_at(cam, center + offset, center)
        report.setdefault("cameras", {})[sec_tag] = {
            "lens": lens, "distance": dist, "az_deg": az_deg, "el_deg": el_deg,
            "center": [round(v, 4) for v in center], "z_frac_from_top": round(z_frac_from_top, 5),
        }
        render_one(name, sec_tag)

    def shotgun_hero(name, sec_tag):
        # identical to pilot_render.frame_hero_camera defaults (az 28, el 5, fill 0.86, lens 55)
        cam.data.type = "PERSP"
        cam.data.lens = 55.0
        cam.data.sensor_width = 36.0
        cam.data.sensor_fit = "HORIZONTAL"
        az_deg, el_deg, fill, lens = 28.0, 5.0, 0.86, 55.0
        height = mx.z - mn.z
        fov_v = 2.0 * math.atan((36.0 * res_y / res_x * 0.5) / lens)
        dist = (height / fill) / (2.0 * math.tan(fov_v / 2.0))
        target = Vector(((mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0, mn.z + height * 0.52))
        az, el = math.radians(az_deg), math.radians(el_deg)
        offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
        pc.look_at(cam, target + offset, target)
        report.setdefault("cameras", {})[sec_tag] = {
            "lens": lens, "distance": round(dist, 4), "az_deg": az_deg, "el_deg": el_deg,
            "target": [round(v, 4) for v in target], "fill": fill,
        }
        render_one(name, sec_tag)

    # Order and framing identical to render_closeups.py (face, bust) + pilot_render.py hero.
    if "face" in shots:
        shotgun_closeup("closeup_face_2k.png", "face", 0.155 / (mx.z - mn.z), 85.0, 1.25, az_deg=14.0, el_deg=1.0)
    if "bust" in shots:
        shotgun_closeup("closeup_bust_2k.png", "bust", 0.34 / (mx.z - mn.z), 50.0, 1.25, az_deg=18.0, el_deg=2.0)
    if "hero" in shots:
        shotgun_hero("hero_girl001_2k.png", "hero")

    report["images"] = pc.report_images_summary()
    report["total_seconds"] = round(time.perf_counter() - t0, 2)
    log_name = "render_log.json" if not args.prefix else f"render_log_{args.prefix.rstrip('_')}.json"
    (outdir / log_name).write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print("WROTE", outdir / log_name, "total_sec", report["total_seconds"])


if __name__ == "__main__":
    main()
