"""Dry-run build of skin_v2 + baseline materials in Blender (no render)."""
import json
import sys

import bpy

sys.path.insert(0, r"G:/CBJQ_UE5/Pipeline/blender")
import pilot_common as pc

bpy.ops.wm.read_factory_settings(use_empty=True)
lib = pc.TextureLibrary(pc.DEFAULT_SRC)
slots = ["girl001_face01_inst", "girl001_face01_inst_2", "girl001_body00_inst",
         "girl001_eye01_inst", "girl001_hair01_inst", "girl001_hair01_shadow_inst"]

out = {"v2": [], "base": []}
for s in slots:
    mat = bpy.data.materials.new(s)
    rec = pc.build_material(mat, s, lib, skin_v2=True)
    rec["node_types"] = sorted({n.bl_idname for n in mat.node_tree.nodes})
    rec["link_count"] = len(mat.node_tree.links)
    out["v2"].append(rec)
    mat2 = bpy.data.materials.new(s + "_base")
    rec2 = pc.build_material(mat2, s, lib)
    out["base"].append(rec2)

# check principled values on the face v2 material
mat = bpy.data.materials["girl001_face01_inst"]
bsdf = [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"][0]
chk = {"subsurface_method": bsdf.subsurface_method}
for k in ("Base Color", "Roughness", "Normal", "Coat Weight", "Subsurface Weight", "Subsurface Radius",
          "Subsurface Scale", "Subsurface IOR", "Subsurface Anisotropy", "IOR", "Specular IOR Level", "Anisotropic",
          "Coat Roughness", "Coat IOR"):
    sock = bsdf.inputs[k]
    chk[k] = {"linked": bool(sock.is_linked),
              "from": [l.from_node.name for l in sock.links] if sock.is_linked else None,
              "default": (list(sock.default_value) if hasattr(sock.default_value, "__len__") else float(sock.default_value)) if not sock.is_linked else None}
out["face_check"] = chk
out["images"] = pc.report_images_summary()
path = r"G:\CBJQ_UE5\Evidence\quality\2026-12-31-blender-skin-v2\_probe\test_build_out.json"
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, default=str)
print("TEST_BUILD_OK", path)
for r in out["v2"]:
    print("V2", r["slot"], "skin_v2", r.get("skin_v2"), "nodes", r.get("nodes"), "sss", r.get("subsurface_method"), "tex", len(r.get("textures_used", {})), "missing", r.get("missing_textures"))
for r in out["base"]:
    print("BASE", r["slot"], "skin_v2", r.get("skin_v2"), "tex", list(r.get("textures_used", {}).keys()))
print("CHECK", json.dumps(chk, ensure_ascii=False))
