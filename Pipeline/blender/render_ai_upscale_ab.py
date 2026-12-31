"""A/B render for the AI-upscaled skin albedo test (both variants use the skin_v2 material).

Single variable = skin albedo textures:
  A: Evidence/quality/2026-12-31-blender-skin-v2/textures        (current v2 textures, 1024x1024 albedo)
  B: Evidence/quality/2026-12-31-blender-ai-upscale/B_textures   (same files except face01_d.png / body00_d.png
                                                                   replaced by AI 4x 4096x4096 albedo)

Scene / lights / world / ground / pose (frame 60) / cameras / sampling are identical to
render_skin_v2_ab.py / render_closeups.py / pilot_render.py. One variant per Blender process:

  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P Pipeline/blender/render_ai_upscale_ab.py -- \
      --variant A --outdir Evidence/quality/2026-12-31-blender-ai-upscale/A --device HIP --samples 128
  ... --variant B --outdir .../B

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

EV_AI = pc.PROJECT_ROOT / "Evidence" / "quality" / "2026-12-31-blender-ai-upscale"
DEFAULT_TEX_DIRS = {
    "A": pc.SKIN_V2_TEX_DIR,
    "B": EV_AI / "B_textures",
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="girl001 AI-upscale skin albedo A/B render (skin_v2 on both sides)")
    p.add_argument("--variant", choices=["A", "B"], required=True)
    p.add_argument("--outdir", required=True)
    p.add_argument("--tex-dir", default=None, help="skin_v2 texture dir (defaults: A=skin-v2/textures, B=ai-upscale/B_textures)")
    p.add_argument("--device", default="HIP")
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--res", default="2560x1440")
    p.add_argument("--frame", type=int, default=60)
    p.add_argument("--only", default="face,bust,hero", help="comma list of face,bust,hero")
    return p.parse_args(argv)


def main():
    args = parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    tex_dir = Path(args.tex_dir) if args.tex_dir else DEFAULT_TEX_DIRS[args.variant]
    res_x, res_y = (int(v) for v in args.res.lower().split("x"))
    shots = [s.strip().lower() for s in args.only.split(",") if s.strip()]

    t0 = time.perf_counter()
    scene = pc.reset_scene(enable_addon=True)
    src = pc.DEFAULT_SRC
    anim = pc.DEFAULT_ANIM
    report = {
        "variant": args.variant,
        "skin_v2_enabled": True,
        "tex_dir": str(tex_dir),
        "args": {k: v for k, v in vars(args).items()},
        "blender": pc.blender_info(),
        "render_seconds": {},
        "outputs": {},
        "materials": {},
        "diffuse_images": {},
    }

    arm, mesh, dt, _ = pc.import_psk(src / pc.ASSETS["girl001_body"]["psk"])
    rig = pc.make_rig(arm, mesh)
    f_arm, f_mesh, f_dt, _ = pc.import_psk(src / pc.FACE_ASSETS["girl001_body"]["psk"])
    pc.attach_face(f_arm, f_mesh, rig["arm"], yaw=pc.REST_MESH_YAW["girl001_body"])
    rig["face_arm"] = f_arm
    rig["face_mesh"] = f_mesh

    lib = pc.TextureLibrary(src)
    # skin_v2 is ON for both variants; only tex_dir differs (single variable = albedo texture resolution/source).
    report["materials"]["body"] = pc.build_materials_for_mesh(rig["mesh"], lib, skin_v2=True, skin_tex_dir=tex_dir)
    report["materials"]["face"] = pc.build_materials_for_mesh(rig["face_mesh"], lib, skin_v2=True, skin_tex_dir=tex_dir)

    # Record the actually loaded image file/size for every SK2 DiffuseTex / NormalTex node (proves B hit AI 4x files).
    for m in bpy.data.materials:
        if m.node_tree is None:
            continue
        for n in m.node_tree.nodes:
            if n.bl_idname == "ShaderNodeTexImage" and n.image is not None and str(n.label).startswith("SK2 "):
                key = f"{m.name} :: {n.label}"
                report["diffuse_images"][key] = {
                    "filepath": bpy.path.abspath(n.image.filepath),
                    "size": [int(n.image.size[0]), int(n.image.size[1])],
                    "source": n.image.source,
                }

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
    print("TEX_DIR", tex_dir)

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
        path = outdir / name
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

    if "face" in shots:
        shotgun_closeup("closeup_face_2k.png", "face", 0.155 / (mx.z - mn.z), 85.0, 1.25, az_deg=14.0, el_deg=1.0)
    if "bust" in shots:
        shotgun_closeup("closeup_bust_2k.png", "bust", 0.34 / (mx.z - mn.z), 50.0, 1.25, az_deg=18.0, el_deg=2.0)
    if "hero" in shots:
        shotgun_hero("hero_girl001_2k.png", "hero")

    report["images"] = pc.report_images_summary()
    report["total_seconds"] = round(time.perf_counter() - t0, 2)
    (outdir / "render_log.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print("WROTE", outdir / "render_log.json", "total_sec", report["total_seconds"])


if __name__ == "__main__":
    main()
