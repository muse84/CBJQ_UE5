"""Probe Blender 5.2.6 Principled BSDF sockets / properties for the skin v2 material."""
import bpy

mat = bpy.data.materials.new("ProbeSkin")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

print("PROBE_VERSION", bpy.app.version_string)
print("PROBE_BSDF_INPUTS")
for i, sock in enumerate(bsdf.inputs):
    try:
        dv = sock.default_value
        if hasattr(dv, "__len__"):
            dv = [round(float(v), 4) for v in dv]
        else:
            dv = round(float(dv), 4)
    except Exception as exc:
        dv = repr(exc)
    print("  ", i, repr(sock.name), sock.type, "default=", dv)

print("PROBE_BSDF_PROPS")
for p in sorted(bpy.types.ShaderNodeBsdfPrincipled.bl_rna.properties.keys()):
    if p in ("rna_type", "name", "label", "location", "width", "height", "inputs", "outputs", "parent", "select", "hide", "mute", "color", "use_custom_color", "show_options", "show_preview", "show_texture", "bl_idname", "bl_label", "bl_description", "bl_icon", "bl_static_type", "bl_width_default", "bl_width_min", "bl_width_max", "bl_height_default", "bl_height_min", "bl_height_max", "internal_links", "dimensions", "type", "warning_propagation"):
        continue
    try:
        v = getattr(bsdf, p)
        if hasattr(v, "name"):
            v = v.name
        print("  ", p, "=", repr(v)[:160])
    except Exception as exc:
        print("  ", p, "ERR", repr(exc))

for enum_name in ("subsurface_method",):
    prop = bpy.types.ShaderNodeBsdfPrincipled.bl_rna.properties.get(enum_name)
    if prop is not None:
        print("PROBE_ENUM", enum_name, [e.identifier for e in prop.enum_items])
    else:
        print("PROBE_ENUM", enum_name, "MISSING on node")

print("PROBE_MATERIAL_PROPS")
for p in ("surface_render_method", "blend_method", "use_nodes", "subsurface_method", "cycles"):
    if hasattr(mat, p):
        v = getattr(mat, p)
        print("  mat.", p, "=", repr(v)[:120])
    else:
        print("  mat.", p, "MISSING")

print("PROBE_CYCLES_PROPS")
for p in ("samples", "use_adaptive_sampling", "adaptive_threshold", "use_denoising", "denoiser", "max_bounces", "diffuse_bounces", "glossy_bounces", "transmission_bounces", "transparent_max_bounces"):
    print("  scene.cycles." + p, "=", repr(getattr(bpy.context.scene.cycles, p, "MISSING")) if hasattr(bpy.context.scene, "cycles") else "no cycles")

for ntype in ("ShaderNodeNormalMap", "ShaderNodeMix", "ShaderNodeMixRGB", "ShaderNodeTexImage", "ShaderNodeMapping", "ShaderNodeTexCoord", "ShaderNodeMath", "ShaderNodeSeparateColor", "ShaderNodeCombineColor", "ShaderNodeValToRGB", "ShaderNodeBsdfPrincipled"):
    try:
        n = nt.nodes.new(ntype)
        socks = [(s.name, s.type) for s in n.inputs]
        print("PROBE_NODE", ntype, "inputs:", socks)
        if ntype == "ShaderNodeNormalMap":
            print("   NormalMap props:", [p for p in n.bl_rna.properties.keys() if p in ("space", "uv_map", "strength", "invert_green", "invert_blue", "invert_red")])
            try:
                print("   space enum:", [e.identifier for e in n.bl_rna.properties["space"].enum_items], "default:", n.space)
            except Exception as exc:
                print("   space ERR", exc)
        if ntype == "ShaderNodeMix":
            print("   Mix props:", [p for p in n.bl_rna.properties.keys() if p in ("data_type", "blend_type", "clamp_factor", "clamp_result", "factor_mode")], "default data_type", n.data_type, "blend_type", n.blend_type)
        if ntype == "ShaderNodeTexImage":
            print("   TexImage props:", [p for p in n.bl_rna.properties.keys() if p in ("interpolation", "projection", "extension", "image")], "default interpolation", n.interpolation, "extension", n.extension)
    except Exception as exc:
        print("PROBE_NODE", ntype, "ERR", repr(exc))

# image colorspace names
img = bpy.data.images.new("ProbeImg", 4, 4)
print("PROBE_COLORSPACES", [c.identifier for c in img.colorspace_settings.bl_rna.properties["name"].enum_items][:20])

# check Principled output socket names
print("PROBE_BSDF_OUTPUTS", [s.name for s in bsdf.outputs])
