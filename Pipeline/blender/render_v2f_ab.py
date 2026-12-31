"""Blender v2f A/B render: skin_v2 baseline lights (A) vs skin_v2 + all studio lights Energy x0.7 (B).

UE v2f semantics: only the character lighting is reduced to 0.7x, background/world unchanged.
Blender equivalent implemented here: every area light from pilot_common.build_lights
(Key / Fill / Rim / Top = the 4 studio lights; UE has 6 directional lights) gets data.energy *= 0.7.
World strength (0.55), AgX / look / exposure, camera, skin_v2 material, pose, frame 60,
2560x1440, 128 spp HIP are all identical between A and B. One variant per Blender process:

  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P Pipeline/blender/render_v2f_ab.py -- \
      --variant A --outdir Evidence/quality/2026-12-31-blender-v2f/A --device HIP --samples 128
  ... --variant B --outdir .../B     (default light scale 0.7 for B, 1.0 for A; override with --light-scale)

Outputs in --outdir: closeup_face_2k.png, closeup_bust_2k.png, hero_girl001_2k.png, render_log.json
render_log.json records per-light energy before/after and world strength before/after (proof of single variable).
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
    p = argparse.ArgumentParser(description="girl001 skin_v2 v2f lights A/B render")
    p.add_argument("--variant", choices=["A", "B"], required=True)
    p.add_argument("--outdir", required=True)
    p.add_argument("--light-scale", type=float, default=None,
                   help="energy multiplier for all studio lights (default: A=1.0, B=0.7)")
    p.add_argument("--tex-dir", default=str(pc.SKIN_V2_TEX_DIR))
    p.add_argument("--device", default="HIP")
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--res", default="2560x1440")
    p.add_argument("--frame", type=int, default=60)
    p.add_argument("--only", default="face,bust,hero", help="comma list of face,bust,hero")
    return p.parse_args(argv)


def world_bg_strength(scene):
    try:
        for n in scene.world.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBackground":
                return float(n.inputs["Strength"].default_value)
    except Exception:
        pass
    return None


def main():
    args = parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    res_x, res_y = (int(v) for v in args.res.lower().split("x"))
    shots = [s.strip().lower() for s in args.only.split(",") if s.strip()]
    light_scale = float(args.light_scale) if args.light_scale is not None else (0.7 if args.variant == "B" else 1.0)

    t0 = time.perf_counter()
    scene = pc.reset_scene(enable_addon=True)
    src = pc.DEFAULT_SRC
    anim = pc.DEFAULT_ANIM
    report = {
        "variant": args.variant,
        "skin_v2_enabled": True,
        "light_scale": light_scale,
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
    report["materials"]["body"] = pc.build_materials_for_mesh(rig["mesh"], lib, skin_v2=True, skin_tex_dir=Path(args.tex_dir))
    report["materials"]["face"] = pc.build_materials_for_mesh(rig["face_mesh"], lib, skin_v2=True, skin_tex_dir=Path(args.tex_dir))

    act, info = pc.import_psa(rig["arm"], anim / pc.ASSETS["girl001_body"]["psa"], scene)
    rig["action"] = act
    report["animation"] = info

    # ---- studio (identical to render_skin_v2_ab.py / render_closeups.py) ----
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

    # ---- single variable: scale every studio light's Energy by light_scale (world untouched) ----
    report["world"] = {
        "name": scene.world.name if scene.world else None,
        "background_strength_before": world_bg_strength(scene),
        "background_strength_after": None,
    }
    report["view_settings"] = {
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
        "gamma": scene.view_settings.gamma,
    }
    lights_log = {}
    for key, ob in lights.items():
        before = float(ob.data.energy)
        after = round(before * light_scale, 4)
        ob.data.energy = after
        lights_log[ob.name] = {
            "key": key, "object": ob.name, "data_name": ob.data.name, "type": ob.data.type,
            "energy_before": before, "energy_after": float(ob.data.energy), "scale": light_scale,
            "size": float(ob.data.size), "color": [round(float(c), 4) for c in ob.data.color],
        }
    # sanity: record every LIGHT object in the scene (there should be exactly the 4 studio lights)
    all_lights = {}
    for ob in bpy.data.objects:
        if ob.type == "LIGHT":
            all_lights[ob.name] = {"type": ob.data.type, "energy": float(ob.data.energy)}
    report["lights"] = lights_log
    report["all_light_objects"] = all_lights
    report["world"]["background_strength_after"] = world_bg_strength(scene)
    print("LIGHTS", json.dumps({k: (v["energy_before"], v["energy_after"]) for k, v in lights_log.items()}))
    print("WORLD_STRENGTH", report["world"]["background_strength_before"], report["world"]["background_strength_after"])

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
