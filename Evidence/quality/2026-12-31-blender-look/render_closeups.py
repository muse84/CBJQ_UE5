"""Lookdev close-up renders (face + bust) of girl001 using the Blender pilot assets."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, r"G:/CBJQ_UE5/Pipeline/blender")
import pilot_common as pc  # noqa: E402
import pilot_render as pr  # noqa: E402

outdir = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else Path(r"G:/CBJQ_UE5/Evidence/quality/2026-12-31-blender-look")
outdir.mkdir(parents=True, exist_ok=True)

scene = pc.reset_scene(enable_addon=True)
src = pc.DEFAULT_SRC
anim = pc.DEFAULT_ANIM

arm, mesh, dt, _ = pc.import_psk(src / pc.ASSETS["girl001_body"]["psk"])
rig = pc.make_rig(arm, mesh)
f_arm, f_mesh, f_dt, _ = pc.import_psk(src / pc.FACE_ASSETS["girl001_body"]["psk"])
pc.attach_face(f_arm, f_mesh, rig["arm"], yaw=pc.REST_MESH_YAW["girl001_body"])
rig["face_arm"] = f_arm
rig["face_mesh"] = f_mesh

lib = pc.TextureLibrary(src)
pc.build_materials_for_mesh(rig["mesh"], lib)
pc.build_materials_for_mesh(rig["face_mesh"], lib)

act, info = pc.import_psa(rig["arm"], anim / pc.ASSETS["girl001_body"]["psa"], scene)
rig["action"] = act

pc.build_world(scene, strength=0.55)
ground = pc.build_ground(scene)
lights = pc.build_lights(scene)
cam = pc.make_camera(scene)
pc.configure_cycles(scene, device="HIP", samples=128)
pr.aim_lights(lights, "hero")
pc.set_rig_visible(rig, True)
pc.place_rig(rig, (0, 0, 0), rot_z=math.radians(-90.0))
ground.location.z = 0.0
scene.frame_set(60)
bpy.context.view_layer.update()
mn, mx = pc.eval_world_bbox(pc.rig_meshes(rig))
print("BBOX", [round(v, 3) for v in mn], [round(v, 3) for v in mx])


def shot(name, z_frac_from_top, lens, dist, az_deg=16.0, el_deg=1.5):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.sensor_width = 36.0
    cam.data.sensor_fit = "HORIZONTAL"
    h = mx.z - mn.z
    center = Vector(((mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0, mx.z - h * z_frac_from_top))
    az, el = math.radians(az_deg), math.radians(el_deg)
    offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    pc.look_at(cam, center + offset, center)
    sec = pc.render_still(scene, outdir / name, 2560, 1440)
    print("RENDERED", name, "sec", sec, "center", [round(v, 3) for v in center], "dist", dist)


# face: head top ~mx.z; face center ~0.155 m below top; 85mm at 1.25m -> ~0.30 m vertical coverage
shot("closeup_face_2k.png", 0.155 / (mx.z - mn.z), 85.0, 1.25, az_deg=14.0, el_deg=1.0)
# bust: head + shoulders; 50mm at 1.25m -> ~0.51 m vertical coverage
shot("closeup_bust_2k.png", 0.34 / (mx.z - mn.z), 50.0, 1.25, az_deg=18.0, el_deg=2.0)
