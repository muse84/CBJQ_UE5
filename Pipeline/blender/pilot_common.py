"""Shared helpers for the Blender 5.2 headless PSK/PSA pilot (CBJQ_UE5).

Used by pilot_import.py and pilot_render.py. Runs inside Blender's bundled Python
(`blender -b --factory-startup ... -P script.py -- ...`).

What this module does:
  * enables the io_scene_psk_psa extension installed in the portable Blender dir
  * imports PSK/PSKX meshes and PSA animations and measures them (bones / tris / motion)
  * rebuilds Cycles materials from the original game textures exported by UModel
    (texture slots come from the per-material `<slot>.props.txt` files)
  * builds the studio (gradient world, 3-point area lights, ground, shelves)
"""
from __future__ import annotations

import math
import re
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------------------
# Paths and asset table (all read-only inputs live under Evidence/, gitignored)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]          # G:/CBJQ_UE5
EVIDENCE_DIR = PROJECT_ROOT / "Evidence" / "m6" / "blender_pilot"
DEFAULT_SRC = EVIDENCE_DIR / "src" / "psk"                  # UModel PSK/PSKX + PNG + props
DEFAULT_ANIM = Path("G:/cbjq_recon/anka_pack/animations")   # read-only PSA sources
DEFAULT_OUT = EVIDENCE_DIR

ADDON_MODULE = "bl_ext.user_default.io_scene_psk_psa"

ASSETS = {
    "girl001_body": {
        "label": "girl001 (UnitId) body",
        "psk": "girl001_body01_skm/Game/Characters/Girl/girl001/girl001_body01_skm.psk",
        "psa": "legacy_raw/rep_girl001__girl001_ui_login01.psa",
    },
    "girl001_01_outfit": {
        "label": "girl001_01 (outfit) body",
        "psk": "girl001_01_body01_skm/Game/Characters/Girl/girl001_01/girl001_01_body01_skm.psk",
        "psa": "girl001_01/Anim/girl001_01_spine_stand.psa",
    },
    "wp07a_weapon": {
        "label": "wp07a_a001a (weapon) static mesh",
        "psk": "wp07a_a001a_sm/Game/Characters/Weapon/wp07a_001a/wp07a_a001a_sm.pskx",
        "psa": None,
    },
}

# The face is a separate skeletal mesh (face01 = 44-bone facial rig) attached to a head socket.
FACE_ASSETS = {
    "girl001_body": {"psk": "Game/Characters/Girl/girl001/girl001_face01_skm.psk", "socket": "socket_face01"},
    "girl001_01_outfit": {"psk": "Game/Characters/Girl/girl001_01/girl001_01_face01_skm.psk", "socket": "socket_face01"},
}

# Raw PSK units are Unreal centimetres (character mesh height ~161 raw units -> 1.61 m).
RAW_TO_METERS = 0.01


# ---------------------------------------------------------------------------
# Blender session / add-on
# ---------------------------------------------------------------------------
def reset_scene(enable_addon: bool = True):
    """Start from an empty factory scene and enable the PSK/PSA extension."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if enable_addon:
        enable_psk_addon()
    return bpy.context.scene


def enable_psk_addon() -> str:
    mod = ADDON_MODULE
    try:
        bpy.ops.preferences.addon_enable(module=mod)
    except Exception:
        # Fallback: look up whatever module name the extension got installed as.
        import addon_utils

        for m in addon_utils.modules():
            if "psk_psa" in m.__name__:
                mod = m.__name__
                bpy.ops.preferences.addon_enable(module=mod)
                break
        else:
            raise RuntimeError("io_scene_psk_psa extension is not installed")
    if not hasattr(bpy.ops.psk, "import_file"):
        raise RuntimeError(f"add-on {mod} enabled but psk.import_file is missing")
    return mod


def blender_info() -> dict:
    return {
        "version": bpy.app.version_string,
        "build_hash": bpy.app.build_hash.decode() if isinstance(bpy.app.build_hash, bytes) else str(bpy.app.build_hash),
        "python": sys.version.split()[0],
    }


# ---------------------------------------------------------------------------
# Import helpers
# ---------------------------------------------------------------------------
def _new_objects(before_names: set[str]):
    new = [o for o in bpy.data.objects if o.name not in before_names]
    arms = [o for o in new if o.type == "ARMATURE"]
    meshes = [o for o in new if o.type == "MESH"]
    return new, (arms[-1] if arms else None), (meshes[-1] if meshes else None)


def import_psk(path: Path):
    """Import one PSK/PSKX with add-on defaults; return (arm, mesh, seconds, objects)."""
    before = {o.name for o in bpy.data.objects}
    t0 = time.perf_counter()
    res = bpy.ops.psk.import_file(filepath=str(path))
    dt = time.perf_counter() - t0
    if "FINISHED" not in res:
        raise RuntimeError(f"psk import failed for {path}: {res}")
    new, arm, mesh = _new_objects(before)
    if mesh is None:
        raise RuntimeError(f"no mesh object created for {path}")
    return arm, mesh, dt, new


def mesh_stats(mesh: bpy.types.Object, arm: bpy.types.Object | None) -> dict:
    me = mesh.data
    mats = [m.name if m else None for m in me.materials]
    auto_images = 0
    for m in me.materials:
        if m and getattr(m, "node_tree", None):
            auto_images += sum(1 for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
    corners = [mesh.matrix_world @ Vector(c) for c in mesh.bound_box]
    mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    arm_mods = [m for m in mesh.modifiers if m.type == "ARMATURE"]
    return {
        "mesh": mesh.name,
        "armature": arm.name if arm else None,
        "parent": mesh.parent.name if mesh.parent else None,
        "armature_modifiers": len(arm_mods),
        "modifier_target": arm_mods[0].object.name if arm_mods and arm_mods[0].object else None,
        "bones": len(arm.data.bones) if arm and arm.type == "ARMATURE" else 0,
        "verts": len(me.vertices),
        "polys": len(me.polygons),
        "tris": sum(len(p.vertices) - 2 for p in me.polygons),
        "material_slots": len(me.materials),
        "materials": mats,
        "uv_layers": [u.name for u in me.uv_layers],
        "color_attributes": [c.name for c in me.color_attributes],
        "shape_keys": bool(me.shape_keys),
        "vertex_groups": len(mesh.vertex_groups),
        "auto_image_texture_nodes": auto_images,
        "raw_bbox_min": [round(v, 3) for v in mn],
        "raw_bbox_max": [round(v, 3) for v in mx],
        "raw_dims": [round(mx.x - mn.x, 3), round(mx.y - mn.y, 3), round(mx.z - mn.z, 3)],
        "armature_scale": [round(v, 4) for v in arm.scale] if arm else None,
        "armature_rot_euler": [round(math.degrees(v), 2) for v in arm.rotation_euler] if arm else None,
    }


def action_fcurves(action: bpy.types.Action):
    """Return all fcurves of an Action across the 5.x layered/slotted API."""
    out = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                try:
                    bags = list(strip.channelbags)
                except Exception:
                    bags = []
                    for slot in action.slots:
                        try:
                            cb = strip.channelbag(slot)
                            if cb:
                                bags.append(cb)
                        except Exception:
                            pass
                for bag in bags:
                    out.extend(list(bag.fcurves))
    except Exception:
        try:
            out = list(action.fcurves)  # legacy API
        except Exception:
            pass
    return out


def import_psa(arm: bpy.types.Object, psa_path: Path, scene: bpy.types.Scene | None = None):
    """Import every sequence in a PSA file onto `arm` and make the first action active."""
    scene = scene or bpy.context.scene
    before = {a.name for a in bpy.data.actions}
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    t0 = time.perf_counter()
    res = bpy.ops.psa.import_all(filepath=str(psa_path))
    dt = time.perf_counter() - t0
    if "FINISHED" not in res:
        raise RuntimeError(f"psa import failed for {psa_path}: {res}")
    new_actions = [a for a in bpy.data.actions if a.name not in before]
    action = new_actions[-1] if new_actions else None
    assigned = False
    if action is not None:
        if arm.animation_data is None:
            arm.animation_data_create()
        arm.animation_data.action = action
        try:
            if action.slots:
                arm.animation_data.action_slot = action.slots[0]
            assigned = True
        except Exception as exc:  # pragma: no cover - API guard
            print("ACTION_SLOT_ASSIGN_ERR", repr(exc))
    fcurves = action_fcurves(action) if action else []
    bone_paths = sorted({fc.data_path.split('"')[1] for fc in fcurves if fc.data_path.startswith("pose.bones[")})
    fr = list(action.frame_range) if action else [0, 0]
    info = {
        "file": psa_path.name,
        "seconds": round(dt, 3),
        "actions": [a.name for a in new_actions],
        "assigned": assigned,
        "frames": int(round(fr[1] - fr[0])),
        "frame_range": [round(fr[0], 2), round(fr[1], 2)],
        "fcurves": len(fcurves),
        "animated_bones": len(bone_paths),
    }
    # Scene fps: read the action metadata the importer stores (custom property) if present.
    try:
        pg = action.psa_export  # property group added by the add-on
        info["fps"] = round(float(pg.fps), 3)
    except Exception:
        pass
    if info.get("fps"):
        scene.render.fps = int(round(info["fps"])) or 30
    return action, info


def pose_motion(arm: bpy.types.Object, frame_a: int, frame_b: int, eps: float = 0.01) -> dict:
    """Measure how far pose bones travel between two scene frames (world space, raw units)."""
    scene = bpy.context.scene

    def sample(frame):
        scene.frame_set(int(frame))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(dg)
        mw = ev.matrix_world
        return {pb.name: (mw @ pb.matrix).translation.copy() for pb in ev.pose.bones}

    a = sample(frame_a)
    b = sample(frame_b)
    moving = 0
    max_d = 0.0
    max_bone = None
    for name, pa in a.items():
        if name not in b:
            continue
        d = (b[name] - pa).length
        if d > eps:
            moving += 1
        if d > max_d:
            max_d, max_bone = d, name
    return {"moving_bones": moving, "max_delta_raw": round(max_d, 3), "max_bone": max_bone}


def skeleton_diff(arm_a: bpy.types.Object, arm_b: bpy.types.Object, max_list: int = 12) -> dict:
    """Compare two rest armatures: bone-name sets and rest head positions (raw units)."""
    a = {b.name: b for b in arm_a.data.bones}
    b = {b.name: b for b in arm_b.data.bones}
    common = sorted(set(a) & set(b))
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    mw_a = arm_a.matrix_world
    mw_b = arm_b.matrix_world
    deltas = []
    for n in common:
        pa = mw_a @ a[n].head_local
        pb = mw_b @ b[n].head_local
        deltas.append(((pa - pb).length, n))
    deltas.sort(reverse=True)
    return {
        "bones_a": len(a),
        "bones_b": len(b),
        "common": len(common),
        "only_a": len(only_a),
        "only_b": len(only_b),
        "only_a_sample": only_a[:max_list],
        "only_b_sample": only_b[:max_list],
        "common_max_head_delta_raw": round(deltas[0][0], 4) if deltas else None,
        "common_max_head_delta_bone": deltas[0][1] if deltas else None,
        "common_head_delta_gt_1cm": sum(1 for d, _ in deltas if d > 1.0),
    }


# ---------------------------------------------------------------------------
# Textures / props / materials
# ---------------------------------------------------------------------------
class TextureLibrary:
    """Index of exported PNGs and material .props.txt files under src/psk."""

    def __init__(self, src_root: Path):
        self.src_root = Path(src_root)
        self.png_by_name: dict[str, Path] = {}
        self.props_by_slot: dict[str, Path] = {}
        for p in sorted(self.src_root.rglob("*.png"), key=lambda q: str(q).lower()):
            self.png_by_name.setdefault(p.name.lower(), p)
        cands: dict[str, list[Path]] = {}
        for p in sorted(self.src_root.rglob("*.props.txt"), key=lambda q: str(q).lower()):
            stem = p.name[: -len(".props.txt")]
            cands.setdefault(stem, []).append(p)
        for stem, paths in cands.items():
            # Prefer the character-local props over shared CommonFace/.../Materials copies
            # (the common copy can point at a different face texture, e.g. girl001b_face01_d).
            def rank(p: Path):
                s = str(p).replace("\\", "/")
                return (1 if "/CommonFace/" in s or "/Materials/" in s else 0, s)
            self.props_by_slot[stem] = sorted(paths, key=rank)[0]

    def png(self, name: str | None) -> Path | None:
        if not name:
            return None
        return self.png_by_name.get((name + ".png").lower())

    def props(self, slot: str) -> Path | None:
        return self.props_by_slot.get(slot)


_TEX_PARAM_RE = re.compile(r"Name=(\w+)\s*\}\s*\n\s*ParameterValue = Texture2D'([^']+)'")
_SCALAR_RE = re.compile(r"Name=(\w+)\s*\}\s*\n\s*ParameterValue = ([-\d.eE+]+)\s*\n")
_PARENT_RE = re.compile(r"Parent = Material3'([^']+)'")


def parse_props(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    tex = {}
    for k, v in _TEX_PARAM_RE.findall(text):
        tex[k] = v.split("/")[-1].split(".")[0]
    scal = {}
    for k, v in _SCALAR_RE.findall(text):
        try:
            scal[k] = float(v)
        except ValueError:
            pass
    m = _PARENT_RE.search(text)
    parent = m.group(1).split("/")[-1].split(".")[0] if m else ""
    return {"parent": parent, "textures": tex, "scalars": scal}


def _set_input(node, name: str, value):
    try:
        node.inputs[name].default_value = value
        return True
    except Exception:
        return False


def _add_image(nt, path: Path, colorspace: str, x: float, y: float):
    img = bpy.data.images.load(str(path), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = img
    node.label = path.name
    node.location = (x, y)
    return node


def _normal_chain(nt, tex_node, bsdf):
    """DirectX-style normal map (G = Y-) -> Blender OpenGL normal map: green' = 1 - G."""
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-520, -420)
    nt.links.new(tex_node.outputs["Color"], sep.inputs["Color"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    inv.location = (-320, -480)
    nt.links.new(sep.outputs["Green"], inv.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineColor")
    comb.location = (-150, -420)
    nt.links.new(sep.outputs["Red"], comb.inputs["Red"])
    nt.links.new(inv.outputs[0], comb.inputs["Green"])
    nt.links.new(sep.outputs["Blue"], comb.inputs["Blue"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (20, -420)
    try:
        nmap.inputs["Strength"].default_value = 1.0
    except Exception:
        pass
    nt.links.new(comb.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])


# ---------------------------------------------------------------------------
# Skin v2 (optional, default OFF): layered skin material for the Blender pilot
# ---------------------------------------------------------------------------
# Mirrors the UE M_Char_Skin_CWeak master graph + SkinC/weak girl001 MIs (see
# Evidence/quality/2026-12-31-round05-skin/investigation.md and
# Evidence/quality/2026-12-31-blender-skin-v2/investigation.md):
#   Base Color = Diffuse * tint, lerp toward Diffuse*WarmTint by BloodMask*BloodStrength,
#                multiplicative DetailAlbedo overlay (2*detail centered on 1.0);
#   Roughness  = clamp(RoughC_weak_linear * RoughnessScale, 0.18, 0.75) pulled toward
#                OilRoughTarget by OilMask; Coat Weight also driven by OilMask;
#   Normal     = real skin normal + tiled Pore (5x) + tiled FinePore (9x), combined in
#                tangent space and normalized (xy strengths, z reconstructed);
#   Principled = Random Walk (Skin) SSS, radius (1.0, 0.35, 0.2), 3-6 mm scale.
SKIN_V2_TEX_DIR = PROJECT_ROOT / "Evidence" / "quality" / "2026-12-31-blender-skin-v2" / "textures"

# Per-part texture file names inside skin_tex_dir.
SKIN_V2_TEXTURES = {
    "common": {
        "detail": "face_detail_d.png",       # SkinC weak MIs use FaceDetail_d for face AND body
        "oil": "oilmask_r.png",              # shared T-zone/lip oil mask
    },
    "face": {
        "diffuse": "face01_d.png",
        "blood": "face_blood_r.png",
        "rough": "face_roughc_weak_r.png",
        "normal": "face_skin_n.png",
        "pore": "face_pore_n.png",
        "porefine": "face_porefine_n.png",
        "diffuse_fallback": "girl001_face01_d",
    },
    "body": {
        "diffuse": "body00_d.png",
        "blood": "body_blood_r.png",
        "rough": "body_roughc_weak_r.png",
        "normal": "body00_n.png",
        "pore": "body_pore_n.png",
        "porefine": "body_porefine_n.png",
        "diffuse_fallback": "girl001_body00_d",
    },
}

SKIN_V2_PARAMS = {
    # base colour (r2 after first A/B review: toned down pores + blood blotches)
    "tint": (1.0, 1.0, 1.0),              # UE MI Tint (1.015, 0.975, 0.945) left neutral on purpose
    "warm_tint": (0.93, 0.72, 0.66),      # UE WarmTint
    "blood_strength_face": 0.14,          # r1 0.16; UE SkinC weak face 0.16
    "blood_strength_body": 0.05,          # r1 0.14 made legs blotchy/sunburnt in hero; brief 0.05-0.15
    "detail_strength_face": 0.24,         # r1 0.28; brief 0.15-0.3 (UE weak face 0.42)
    "detail_strength_body": 0.16,         # r1 0.18; brief 0.15-0.3 (UE weak body 0.231)
    # roughness / oil
    "roughness_scale": 1.0,
    "rough_min": 0.18,
    "rough_max": 0.75,
    "oil_mix_scale": 0.75,                # oil_lin * scale -> lerp weight toward oil_rough_target
    "oil_mix_max": 0.60,
    "oil_rough_target": 0.22,
    # normals (r1 0.90 / 0.60 / 0.38 read as coarse orange peel in the 2x face crop)
    "dx_flip_green": True,                # DirectX (G=Y-) -> Blender OpenGL tangent space
    "normal_strength": 0.80,
    "pore_tiling": 5.0,
    "pore_strength": 0.40,
    "fine_pore_tiling": 9.0,
    "fine_pore_strength": 0.26,
    # SSS (r3: body weight 0.90->0.85, scale 0.0045->0.0035 to cut the red/dark SSS terminator on the thighs)
    "subsurface_method": "RANDOM_WALK_SKIN",
    "subsurface_weight_face": 0.90,
    "subsurface_weight_body": 0.85,
    "subsurface_radius": (1.0, 0.35, 0.2),
    "subsurface_scale_face": 0.004,       # metres
    "subsurface_scale_body": 0.0035,      # metres
    "subsurface_ior": 1.40,
    "subsurface_anisotropy": 0.80,
    # surface / coat
    "ior": 1.40,
    "specular_ior_level": 0.46,
    "anisotropic": 0.0,                   # specular anisotropy left 0 (brief's 0.8 -> Subsurface Anisotropy)
    "coat_oil_scale": 0.32,               # Coat Weight = clamp(oil_lin * scale, 0, coat_max)
    "coat_max": 0.22,
    "coat_roughness": 0.14,
    "coat_ior": 1.36,
}


def is_skin_v2_slot(slot_name: str) -> bool:
    """True for girl001 skin slots (face01_inst / face01_inst_2 / body00_inst), never eye/shadow."""
    low = re.sub(r"\.\d{3}$", "", slot_name or "").lower()
    if "shadow" in low or "eye" in low:
        return False
    return ("face01_inst" in low) or ("body00_inst" in low)


def _skin_v2_part(slot_name: str) -> str:
    low = re.sub(r"\.\d{3}$", "", slot_name or "").lower()
    return "face" if "face01_inst" in low else "body"


def _sk2_node(nt, ntype: str, loc, label: str | None = None):
    n = nt.nodes.new(ntype)
    n.location = loc
    if label:
        n.label = label
    return n


def _sk2_math(nt, op: str, loc, label: str | None = None, clamp: bool = False, a=None, b=None, c=None):
    n = _sk2_node(nt, "ShaderNodeMath", loc, label)
    n.operation = op
    n.use_clamp = clamp
    for idx, val in ((0, a), (1, b), (2, c)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            n.inputs[idx].default_value = float(val)
        else:
            nt.links.new(val, n.inputs[idx])
    return n.outputs[0]


def _sk2_mixrgb(nt, blend: str, loc, label: str | None = None, fac=1.0, c1=None, c2=None):
    n = _sk2_node(nt, "ShaderNodeMixRGB", loc, label)
    n.blend_type = blend
    n.use_clamp = True
    if isinstance(fac, (int, float)):
        n.inputs["Fac"].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs["Fac"])
    for sock_name, val in (("Color1", c1), ("Color2", c2)):
        if val is None:
            continue
        if isinstance(val, (tuple, list)):
            n.inputs[sock_name].default_value = val if len(val) == 4 else (*val, 1.0)
        else:
            nt.links.new(val, n.inputs[sock_name])
    return n


def _sk2_decode_r(nt, img_node, loc, label: str | None = None):
    """Linear value of a gamma-preencoded *_r mask: SeparateColor.R -> POWER 2.2."""
    sep = _sk2_node(nt, "ShaderNodeSeparateColor", (loc[0], loc[1]), (label or "") + " sep")
    nt.links.new(img_node.outputs["Color"], sep.inputs["Color"])
    return _sk2_math(nt, "POWER", (loc[0] + 170, loc[1] - 40), (label or "") + " ^2.2", a=sep.outputs["Red"], b=2.2)


def _sk2_normal_xy(nt, img_node, strength: float, flip_green: bool, loc, tag: str):
    """Tangent-space normal map RGB -> (x, y, 0) colour with strength applied to XY only."""
    sep = _sk2_node(nt, "ShaderNodeSeparateColor", loc, tag + " sep")
    nt.links.new(img_node.outputs["Color"], sep.inputs["Color"])
    g_out = sep.outputs["Green"]
    if flip_green:
        g_out = _sk2_math(nt, "SUBTRACT", (loc[0] + 170, loc[1] - 120), tag + " 1-G", a=1.0, b=g_out)
    x = _sk2_math(nt, "MULTIPLY", (loc[0] + 170, loc[1] + 40), tag + " 2R", a=sep.outputs["Red"], b=2.0)
    x = _sk2_math(nt, "SUBTRACT", (loc[0] + 340, loc[1] + 40), tag + " 2R-1", a=x, b=1.0)
    x = _sk2_math(nt, "MULTIPLY", (loc[0] + 510, loc[1] + 40), tag + " *strength", a=x, b=strength)
    y = _sk2_math(nt, "MULTIPLY", (loc[0] + 340, loc[1] - 120), tag + " 2G", a=g_out, b=2.0)
    y = _sk2_math(nt, "SUBTRACT", (loc[0] + 510, loc[1] - 120), tag + " 2G-1", a=y, b=1.0)
    y = _sk2_math(nt, "MULTIPLY", (loc[0] + 680, loc[1] - 120), tag + " *strength", a=y, b=strength)
    comb = _sk2_node(nt, "ShaderNodeCombineColor", (loc[0] + 860, loc[1]), tag + " xy")
    nt.links.new(x, comb.inputs["Red"])
    nt.links.new(y, comb.inputs["Green"])
    comb.inputs["Blue"].default_value = 0.0
    return comb.outputs["Color"]


def build_skin_material_v2(mat: bpy.types.Material, slot_name: str, lib: TextureLibrary,
                           tex_dir: Path | None = None, params: dict | None = None) -> dict:
    """Layered skin material (skin_v2) for the girl001 face/body skin slots. Returns a log record."""
    slot = re.sub(r"\.\d{3}$", "", slot_name)
    part = _skin_v2_part(slot)
    p = dict(SKIN_V2_PARAMS)
    if params:
        p.update(params)
    tex_root = Path(tex_dir) if tex_dir else SKIN_V2_TEX_DIR
    props_path = lib.props(slot)
    props = parse_props(props_path) if props_path else {"parent": "", "textures": {}, "scalars": {}}
    log = {
        "slot": slot,
        "material": mat.name,
        "props_file": props_path.name if props_path else None,
        "parent": props["parent"],
        "skin_v2": True,
        "part": part,
        "tex_dir": str(tex_root),
        "textures_used": {},
        "missing_textures": [],
        "textures_missing": [],
        "roughness_scale": p["roughness_scale"],
        "emissive_level": None,
        "alpha_linked": False,
        "normal_linked": True,
        "material_map_linked": False,
        "params": {},
    }

    # Resolve texture files (common + part-specific).
    files = {}
    for key, fn in SKIN_V2_TEXTURES["common"].items():
        files[key] = tex_root / fn
    for key, val in SKIN_V2_TEXTURES[part].items():
        if key == "diffuse_fallback":
            continue
        files[key] = tex_root / val
    # Diffuse / normal fall back to the A-path TextureLibrary if a v2 copy is missing.
    fb_d = lib.png(SKIN_V2_TEXTURES[part]["diffuse_fallback"])
    fb_n = lib.png(props["textures"].get("NormalMap")) if props.get("textures") else None
    for key in ("diffuse", "normal"):
        if not files[key].is_file() and (fb_d if key == "diffuse" else fb_n) is not None:
            files[key] = (fb_d if key == "diffuse" else fb_n)
            log.setdefault("fallbacks", {})[key] = files[key].name
    missing = [k for k, path in files.items() if not Path(path).is_file()]
    if missing:
        raise RuntimeError(f"skin_v2 missing textures for {slot} in {tex_root}: {missing}")
    log["textures_missing"] = missing

    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = _sk2_node(nt, "ShaderNodeOutputMaterial", (1250, 0), "SK2 Output")
    bsdf = _sk2_node(nt, "ShaderNodeBsdfPrincipled", (860, 0), "SK2 Principled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def add_img(key, role, colorspace, x, y):
        path = Path(files[key])
        node = _add_image(nt, path, colorspace, x, y)
        node.label = f"SK2 {role}: {path.name}"
        node.name = f"SK2 {role}"
        log["textures_used"][role] = path.name if path.parent == tex_root else f"{path.name} (fallback)"
        return node

    img_d = add_img("diffuse", "DiffuseTex", "sRGB", -1560, 620)
    img_blood = add_img("blood", "BloodMaskTex", "Non-Color", -1560, 360)
    img_detail = add_img("detail", "DetailAlbedoTex", "Non-Color", -1560, 120)
    img_rough = add_img("rough", "RoughnessTex", "Non-Color", -1560, -160)
    img_oil = add_img("oil", "OilMaskTex", "Non-Color", -1560, -440)
    img_n = add_img("normal", "NormalTex", "Non-Color", -1560, -760)
    img_pore = add_img("pore", "PoreNormalTex", "Non-Color", -1560, -1180)
    img_fine = add_img("porefine", "FinePoreNormalTex", "Non-Color", -1560, -1620)

    # ---- Base Color: Diffuse -> blood warm lerp -> tint -> detail overlay ----
    blood_lin = _sk2_decode_r(nt, img_blood, (-1300, 360), "blood")
    blood_strength = p["blood_strength_face"] if part == "face" else p["blood_strength_body"]
    blood_fac = _sk2_math(nt, "MULTIPLY", (-900, 360), "blood*strength", a=blood_lin, b=blood_strength, clamp=True)
    warm_mul = _sk2_mixrgb(nt, "MULTIPLY", (-1000, 560), "diffuse*WarmTint", fac=1.0,
                           c1=img_d.outputs["Color"], c2=p["warm_tint"])
    base_blood = _sk2_mixrgb(nt, "MIX", (-760, 620), "SK2 blood warm", fac=blood_fac,
                             c1=img_d.outputs["Color"], c2=warm_mul.outputs["Color"])
    base_tint = _sk2_mixrgb(nt, "MULTIPLY", (-560, 620), "SK2 tint", fac=1.0,
                            c1=base_blood.outputs["Color"], c2=p["tint"])

    sep_det = _sk2_node(nt, "ShaderNodeSeparateColor", (-1300, 120), "detail sep")
    nt.links.new(img_detail.outputs["Color"], sep_det.inputs["Color"])
    det_r = _sk2_math(nt, "POWER", (-1100, 180), "detail R^2.2", a=sep_det.outputs["Red"], b=2.2)
    det_g = _sk2_math(nt, "POWER", (-1100, 100), "detail G^2.2", a=sep_det.outputs["Green"], b=2.2)
    det_b = _sk2_math(nt, "POWER", (-1100, 20), "detail B^2.2", a=sep_det.outputs["Blue"], b=2.2)
    det_comb = _sk2_node(nt, "ShaderNodeCombineColor", (-900, 120), "SK2 detail linear")
    nt.links.new(det_r, det_comb.inputs["Red"])
    nt.links.new(det_g, det_comb.inputs["Green"])
    nt.links.new(det_b, det_comb.inputs["Blue"])
    det2 = _sk2_mixrgb(nt, "MULTIPLY", (-720, 120), "SK2 detail*2", fac=1.0,
                       c1=det_comb.outputs["Color"], c2=(2.0, 2.0, 2.0, 1.0))
    base_shaded = _sk2_mixrgb(nt, "MULTIPLY", (-360, 520), "SK2 base*detail2", fac=1.0,
                              c1=base_tint.outputs["Color"], c2=det2.outputs["Color"])
    detail_strength = p["detail_strength_face"] if part == "face" else p["detail_strength_body"]
    base_final = _sk2_mixrgb(nt, "MIX", (-140, 620), "SK2 base final", fac=detail_strength,
                             c1=base_tint.outputs["Color"], c2=base_shaded.outputs["Color"])
    nt.links.new(base_final.outputs["Color"], bsdf.inputs["Base Color"])

    # ---- Roughness: clamp(RoughC*scale) -> lerp toward oil target by OilMask ----
    rc_lin = _sk2_decode_r(nt, img_rough, (-1300, -160), "roughc")
    r_scaled = _sk2_math(nt, "MULTIPLY", (-900, -140), "rough*RoughnessScale", a=rc_lin, b=p["roughness_scale"])
    r_lo = _sk2_math(nt, "MAXIMUM", (-720, -140), "clamp min", a=r_scaled, b=p["rough_min"])
    r_clamped = _sk2_math(nt, "MINIMUM", (-540, -140), "clamp max", a=r_lo, b=p["rough_max"])
    oil_lin = _sk2_decode_r(nt, img_oil, (-1300, -440), "oil")
    oil_w0 = _sk2_math(nt, "MULTIPLY", (-1060, -420), "oil*OilMixScale", a=oil_lin, b=p["oil_mix_scale"])
    oil_w = _sk2_math(nt, "MINIMUM", (-880, -420), "oil weight clamp", a=oil_w0, b=p["oil_mix_max"], clamp=True)
    oil_delta = _sk2_math(nt, "SUBTRACT", (-160, -420), "target - rough", a=p["oil_rough_target"], b=r_clamped)
    oil_mul = _sk2_math(nt, "MULTIPLY", (20, -420), "oil lerp step", a=oil_delta, b=oil_w)
    r_oiled = _sk2_math(nt, "ADD", (200, -220), "rough + oil step", a=r_clamped, b=oil_mul)
    r_final_lo = _sk2_math(nt, "MAXIMUM", (380, -220), "SK2 rough final min", a=r_oiled, b=p["rough_min"])
    r_final = _sk2_math(nt, "MINIMUM", (560, -220), "SK2 rough final max", a=r_final_lo, b=p["rough_max"])
    nt.links.new(r_final, bsdf.inputs["Roughness"])

    # ---- Coat: OilMask-driven wet highlight on T-zone / lips ----
    coat_w0 = _sk2_math(nt, "MULTIPLY", (-1060, -600), "oil*CoatScale", a=oil_lin, b=p["coat_oil_scale"])
    coat_w = _sk2_math(nt, "MINIMUM", (-880, -600), "SK2 coat weight", a=coat_w0, b=p["coat_max"], clamp=True)
    nt.links.new(coat_w, bsdf.inputs["Coat Weight"])

    # ---- Normals: base + tiled pore + tiled fine pore, tangent-space sum/normalize ----
    tc_p = _sk2_node(nt, "ShaderNodeTexCoord", (-2020, -1180), "SK2 UV pore")
    map_p = _sk2_node(nt, "ShaderNodeMapping", (-1820, -1180), "SK2 pore tiling")
    map_p.inputs["Scale"].default_value = (p["pore_tiling"], p["pore_tiling"], 1.0)
    nt.links.new(tc_p.outputs["UV"], map_p.inputs["Vector"])
    nt.links.new(map_p.outputs["Vector"], img_pore.inputs["Vector"])
    tc_f = _sk2_node(nt, "ShaderNodeTexCoord", (-2020, -1620), "SK2 UV porefine")
    map_f = _sk2_node(nt, "ShaderNodeMapping", (-1820, -1620), "SK2 porefine tiling")
    map_f.inputs["Scale"].default_value = (p["fine_pore_tiling"], p["fine_pore_tiling"], 1.0)
    nt.links.new(tc_f.outputs["UV"], map_f.inputs["Vector"])
    nt.links.new(map_f.outputs["Vector"], img_fine.inputs["Vector"])

    flip = bool(p["dx_flip_green"])
    n_base = _sk2_normal_xy(nt, img_n, p["normal_strength"], flip, (-1260, -760), "nbase")
    n_pore = _sk2_normal_xy(nt, img_pore, p["pore_strength"], flip, (-1260, -1180), "npore")
    n_fine = _sk2_normal_xy(nt, img_fine, p["fine_pore_strength"], flip, (-1260, -1620), "nfine")
    v_add1 = _sk2_node(nt, "ShaderNodeVectorMath", (0, -760), "SK2 n base+pore")
    v_add1.operation = "ADD"
    nt.links.new(n_base, v_add1.inputs[0])
    nt.links.new(n_pore, v_add1.inputs[1])
    v_add2 = _sk2_node(nt, "ShaderNodeVectorMath", (180, -760), "SK2 n +fine")
    v_add2.operation = "ADD"
    nt.links.new(v_add1.outputs["Vector"], v_add2.inputs[0])
    nt.links.new(n_fine, v_add2.inputs[1])
    v_addz = _sk2_node(nt, "ShaderNodeVectorMath", (360, -760), "SK2 n +z")
    v_addz.operation = "ADD"
    nt.links.new(v_add2.outputs["Vector"], v_addz.inputs[0])
    v_addz.inputs[1].default_value = (0.0, 0.0, 1.0)
    v_norm = _sk2_node(nt, "ShaderNodeVectorMath", (540, -760), "SK2 n normalize")
    v_norm.operation = "NORMALIZE"
    nt.links.new(v_addz.outputs["Vector"], v_norm.inputs[0])
    v_half = _sk2_node(nt, "ShaderNodeVectorMath", (720, -760), "SK2 n *0.5")
    v_half.operation = "MULTIPLY"
    nt.links.new(v_norm.outputs["Vector"], v_half.inputs[0])
    v_half.inputs[1].default_value = (0.5, 0.5, 0.5)
    v_enc = _sk2_node(nt, "ShaderNodeVectorMath", (900, -760), "SK2 n +0.5")
    v_enc.operation = "ADD"
    nt.links.new(v_half.outputs["Vector"], v_enc.inputs[0])
    v_enc.inputs[1].default_value = (0.5, 0.5, 0.5)
    nmap = _sk2_node(nt, "ShaderNodeNormalMap", (1080, -760), "SK2 NormalMap (strength 1)")
    nmap.space = "TANGENT"
    nmap.inputs["Strength"].default_value = 1.0
    nt.links.new(v_enc.outputs["Vector"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # ---- Principled scalar settings ----
    try:
        bsdf.subsurface_method = p["subsurface_method"]
    except Exception as exc:  # pragma: no cover - API guard
        log["subsurface_method_error"] = repr(exc)
    sss_scale = p["subsurface_scale_face"] if part == "face" else p["subsurface_scale_body"]
    sss_weight = p["subsurface_weight_face"] if part == "face" else p["subsurface_weight_body"]
    scalars = {
        "Metallic": 0.0,
        "IOR": p["ior"],
        "Specular IOR Level": p["specular_ior_level"],
        "Anisotropic": p["anisotropic"],
        "Subsurface Weight": sss_weight,
        "Subsurface Radius": p["subsurface_radius"],
        "Subsurface Scale": sss_scale,
        "Subsurface IOR": p["subsurface_ior"],
        "Subsurface Anisotropy": p["subsurface_anisotropy"],
        "Coat Roughness": p["coat_roughness"],
        "Coat IOR": p["coat_ior"],
        "Coat Tint": (1.0, 1.0, 1.0, 1.0),
        "Specular Tint": (1.0, 1.0, 1.0, 1.0),
        "Sheen Weight": 0.0,
        "Emission Strength": 0.0,
        "Alpha": 1.0,
    }
    for k, v in scalars.items():
        _set_input(bsdf, k, v)

    log["subsurface_method"] = getattr(bsdf, "subsurface_method", None)
    log["nodes"] = len(nt.nodes)
    log["params"] = {
        "tint": list(p["tint"]),
        "warm_tint": list(p["warm_tint"]),
        "blood_strength": blood_strength,
        "detail_strength": detail_strength,
        "roughness_scale": p["roughness_scale"],
        "rough_clamp": [p["rough_min"], p["rough_max"]],
        "oil_mix_scale": p["oil_mix_scale"],
        "oil_mix_max": p["oil_mix_max"],
        "oil_rough_target": p["oil_rough_target"],
        "normal_strength": p["normal_strength"],
        "pore_tiling": p["pore_tiling"],
        "pore_strength": p["pore_strength"],
        "fine_pore_tiling": p["fine_pore_tiling"],
        "fine_pore_strength": p["fine_pore_strength"],
        "dx_flip_green": flip,
        "subsurface_method": log["subsurface_method"],
        "subsurface_weight": sss_weight,
        "subsurface_radius": list(p["subsurface_radius"]),
        "subsurface_scale": sss_scale,
        "subsurface_ior": p["subsurface_ior"],
        "subsurface_anisotropy": p["subsurface_anisotropy"],
        "ior": p["ior"],
        "specular_ior_level": p["specular_ior_level"],
        "anisotropic": p["anisotropic"],
        "coat_oil_scale": p["coat_oil_scale"],
        "coat_max": p["coat_max"],
        "coat_roughness": p["coat_roughness"],
        "coat_ior": p["coat_ior"],
    }
    return log


def build_material(mat: bpy.types.Material, slot_name: str, lib: TextureLibrary, overrides: dict | None = None,
                   skin_v2: bool = False, skin_tex_dir: Path | None = None, skin_params: dict | None = None) -> dict:
    """(Re)build one Cycles material from the original game textures. Returns a log record."""
    slot = re.sub(r"\.\d{3}$", "", slot_name)
    if skin_v2 and is_skin_v2_slot(slot):
        return build_skin_material_v2(mat, slot, lib, skin_tex_dir, skin_params)
    props_path = lib.props(slot)
    props = parse_props(props_path) if props_path else {"parent": "", "textures": {}, "scalars": {}}
    parent = props["parent"]
    tex = dict(props["textures"])
    scal = dict(props["scalars"])
    if overrides:
        tex.update(overrides)
    log = {
        "slot": slot,
        "material": mat.name,
        "props_file": props_path.name if props_path else None,
        "parent": parent,
        "textures_used": {},
        "missing_textures": [],
        "roughness_scale": scal.get("RoughnessScale"),
        "emissive_level": scal.get("E_EmissiveLevel"),
        "alpha_linked": False,
        "normal_linked": False,
        "material_map_linked": False,
    }

    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)

    # The `*_hair01_shadow_inst` slot is a face-hugging shadow/decal shell that UE draws
    # with a special multiply pass. As opaque PBR geometry in Cycles it paints the face black,
    # so it is replaced with a fully transparent BSDF (it only exists to fake hair shadows in UE).
    if "shadow" in slot.lower():
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(transp.outputs["BSDF"], out.inputs["Surface"])
        log["hidden_as_shadow_layer"] = True
        return log

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    is_hair = "hair" in parent.lower() or "hair" in slot.lower()
    is_skin = "skin" in parent.lower() or "skin" in slot.lower()
    is_weapon = "weapon" in parent.lower() or slot.startswith("wp")

    # --- BaseColor ---------------------------------------------------------
    d_path = lib.png(tex.get("DiffuseColor"))
    base_tex = None
    if d_path is not None:
        base_tex = _add_image(nt, d_path, "sRGB", -620, 260)
        nt.links.new(base_tex.outputs["Color"], bsdf.inputs["Base Color"])
        log["textures_used"]["DiffuseColor"] = d_path.name
    else:
        log["missing_textures"].append(f"DiffuseColor:{tex.get('DiffuseColor')}")
        _set_input(bsdf, "Base Color", (0.55, 0.55, 0.55, 1.0))

    # --- Normal ------------------------------------------------------------
    n_path = lib.png(tex.get("NormalMap"))
    if n_path is not None:
        n_tex = _add_image(nt, n_path, "Non-Color", -620, -380)
        _normal_chain(nt, n_tex, bsdf)
        log["normal_linked"] = True
        log["textures_used"]["NormalMap"] = n_path.name
    elif tex.get("NormalMap"):
        log["missing_textures"].append(f"NormalMap:{tex.get('NormalMap')}")

    # --- MaterialMap (_r: R=metal, G=roughness, B=emissive) -----------------
    r_path = lib.png(tex.get("MaterialMap"))
    if r_path is not None:
        r_tex = _add_image(nt, r_path, "Non-Color", -620, 20)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-300, 20)
        nt.links.new(r_tex.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
        rscale = float(scal.get("RoughnessScale", 1.0) or 1.0)
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        mul.inputs[1].default_value = max(0.0, min(1.0, rscale))
        mul.location = (-120, -60)
        nt.links.new(sep.outputs["Green"], mul.inputs[0])
        clamp = nt.nodes.new("ShaderNodeMath")
        clamp.operation = "MAXIMUM"
        clamp.inputs[1].default_value = 0.12
        clamp.location = (30, -60)
        nt.links.new(mul.outputs[0], clamp.inputs[0])
        nt.links.new(clamp.outputs[0], bsdf.inputs["Roughness"])
        # emissive: MaterialMap.B (near zero in all four sampled textures) * E_EmissiveLevel
        elevel = float(scal.get("E_EmissiveLevel", 0.0) or 0.0)
        em = nt.nodes.new("ShaderNodeMath")
        em.operation = "MULTIPLY"
        em.inputs[1].default_value = max(0.0, min(elevel, 4.0))
        em.location = (-120, -260)
        nt.links.new(sep.outputs["Blue"], em.inputs[0])
        if base_tex is not None:
            nt.links.new(base_tex.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(em.outputs[0], bsdf.inputs["Emission Strength"])
        log["material_map_linked"] = True
        log["textures_used"]["MaterialMap"] = r_path.name
    else:
        if tex.get("MaterialMap"):
            log["missing_textures"].append(f"MaterialMap:{tex.get('MaterialMap')}")
        if is_hair:
            _set_input(bsdf, "Roughness", 0.32)
        elif is_skin:
            _set_input(bsdf, "Roughness", 0.42)
        else:
            _set_input(bsdf, "Roughness", 0.45)
        _set_input(bsdf, "Metallic", 0.0)

    if is_weapon:
        _set_input(bsdf, "Specular IOR Level", 0.6)
    elif is_hair:
        _set_input(bsdf, "Specular IOR Level", 0.55)
    elif is_skin:
        _set_input(bsdf, "Specular IOR Level", 0.5)
        # subtle subsurface scattering so skin does not read as plastic
        if _set_input(bsdf, "Subsurface Weight", 0.12):
            _set_input(bsdf, "Subsurface Radius", (1.0, 0.35, 0.2))
            _set_input(bsdf, "Subsurface Scale", 0.012)
    else:
        _set_input(bsdf, "Specular IOR Level", 0.55)

    # --- Alpha (hair cards / decals / icon mask) ---------------------------
    alpha_slots = is_hair or ("part" in slot) or ("iconmask" in slot)
    if base_tex is not None and alpha_slots:
        nt.links.new(base_tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        log["alpha_linked"] = True
        try:
            mat.surface_render_method = "DITHERED"
        except Exception:
            pass
        try:
            mat.blend_method = "HASHED"
        except Exception:
            pass

    return log


def build_materials_for_mesh(mesh_obj: bpy.types.Object, lib: TextureLibrary,
                             skin_v2: bool = False, skin_tex_dir: Path | None = None,
                             skin_params: dict | None = None) -> list[dict]:
    logs = []
    seen = {}
    for slot in mesh_obj.material_slots:
        mat = slot.material
        if mat is None:
            continue
        if mat.name in seen:
            logs.append(seen[mat.name])
            continue
        rec = build_material(mat, mat.name, lib, skin_v2=skin_v2, skin_tex_dir=skin_tex_dir, skin_params=skin_params)
        seen[mat.name] = rec
        logs.append(rec)
    return logs


# ---------------------------------------------------------------------------
# Scene: world, lights, ground, camera
# ---------------------------------------------------------------------------
def look_at(obj: bpy.types.Object, location, target):
    obj.location = Vector(location)
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_world(scene: bpy.types.Scene, strength: float = 0.55):
    world = bpy.data.worlds.new("PilotWorld")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Generated gives view direction components in [-1, 1]; remap Z to [0,1]
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.6
    mr.inputs["From Max"].default_value = 0.8
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.008, 0.012, 0.022, 1.0)     # deep navy floor of the sky
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.16, 0.25, 0.40, 1.0)       # cool horizon glow
    e = cr.elements.new(0.42)
    e.color = (0.035, 0.065, 0.12, 1.0)
    e = cr.elements.new(0.72)
    e.color = (0.09, 0.15, 0.26, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    return world


def build_ground(scene: bpy.types.Scene, size: float = 40.0, z: float = 0.0):
    me = bpy.data.meshes.new("PilotGround")
    h = size / 2
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    me.update()
    ob = bpy.data.objects.new("PilotGround", me)
    ob.location.z = z
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("PilotGroundMat")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_input(bsdf, "Base Color", (0.035, 0.045, 0.06, 1.0))
    _set_input(bsdf, "Roughness", 0.34)
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Specular IOR Level", 0.4)
    me.materials.append(mat)
    return ob


def add_area_light(scene, name, location, target, energy, size, color=(1.0, 1.0, 1.0)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    look_at(ob, location, target)
    return ob


def build_lights(scene: bpy.types.Scene):
    """Classic 3-point studio rig around a ~1.7 m subject standing at the origin."""
    lights = {
        "key": add_area_light(scene, "Key", (2.3, -3.0, 2.7), (0.0, 0.0, 1.05), 420.0, 2.2, (1.0, 0.95, 0.88)),
        "fill": add_area_light(scene, "Fill", (-2.9, -2.2, 1.5), (0.0, 0.0, 0.95), 150.0, 3.0, (0.72, 0.84, 1.0)),
        "rim": add_area_light(scene, "Rim", (1.5, 2.6, 2.5), (0.0, 0.0, 1.25), 520.0, 1.4, (1.0, 0.80, 0.90)),
        "top": add_area_light(scene, "Top", (-0.4, 0.4, 3.4), (0.0, 0.0, 1.1), 160.0, 1.6, (0.9, 0.95, 1.0)),
    }
    return lights


# Rest-space facing of each *mesh* as imported (+1 = +X, -1 = -X), verified by render.
# girl001 body faces +X (toes point +X). The girl001_01 outfit mesh is authored facing -X:
# its toe bones still point +X, but its back cut-out / hair / face seat show -X in renders.
# So the outfit is placed with a 180 deg yaw offset and its face shell is rotated 180 deg too.
REST_MESH_FACING_X = {"girl001_body": 1, "girl001_01_outfit": -1, "wp07a_weapon": 1}
REST_MESH_YAW = {"girl001_body": 0.0, "girl001_01_outfit": math.pi, "wp07a_weapon": 0.0}


def facing_sign(arm: bpy.types.Object) -> int:
    """+1 if the rig faces +X in its own rest space, -1 if it faces -X.

    Measured from the left foot -> toe bone vector (UE forward is +X). Most unit skeletons
    (girl001) face +X, but the girl001_01 outfit rig faces -X, so the sheet must flip it.
    """
    b = arm.data.bones
    for foot, toe in (("Bip001-L-Foot", "Bip001-L-Toe0"), ("Bone_L_Foot", "Bone_L_Foot1"), ("Bip001-L-Foot", "Bone_L_Foot1")):
        if foot in b and toe in b and foot != toe:
            v = b[toe].head_local - b[foot].head_local
            if abs(v.x) > 1e-4:
                return 1 if v.x > 0 else -1
    return 1


def attach_face(face_arm, face_mesh, body_arm, yaw: float = 0.0):
    """Attach a face SKM to the body's head (Bip001-Head; see note below). yaw=pi for the -X outfit mesh.

    The face mesh sits at its own origin in raw centimetres. We rebase its vertices into the
    target bone's rest frame (pure translation to the bone head) and drive the face armature
    with a Copy Transforms constraint targeting that bone, so it rigidly follows head motion.
    """
    # Drive the face from the real head bone, not `socket_face01`: the socket bone carries its
    # own keyed curves in the PSAs (it is one of the 200 animated bones) whose pose does not
    # rigidly follow the head, so attaching to it makes the face twist away during animation.
    # `socket_face01` rest head coincides with `Bip001-Head` head, which is our rest anchor.
    used = None
    for cand in ("Bip001-Head", "Bip001_Head", "socket_face01"):
        if cand in body_arm.data.bones:
            used = cand
            break
    if used is None:
        raise RuntimeError(f"cannot attach face: no Bip001-Head / socket_face01 on {body_arm.name}")
    bone = body_arm.data.bones[used]
    head_pos = bone.head_local.copy()
    rest_frame = Matrix.Translation(head_pos) @ Matrix.Rotation(yaw, 4, "Z")
    xform = bone.matrix_local.inverted() @ rest_frame
    face_mesh.data.transform(xform)
    face_mesh.data.update()
    face_arm.matrix_world = body_arm.matrix_world @ bone.matrix_local
    con = face_arm.constraints.new("COPY_TRANSFORMS")
    con.name = "AttachToBody"
    con.target = body_arm
    con.subtarget = used
    con.target_space = "WORLD"
    con.owner_space = "WORLD"
    return {
        "attach_bone": used,
        "socket_head_raw": [round(v, 2) for v in head_pos],
        "yaw_deg": round(math.degrees(yaw), 1),
    }


def make_rig(arm, mesh, face_arm=None, face_mesh=None, action=None):
    return {"arm": arm, "mesh": mesh, "face_arm": face_arm, "face_mesh": face_mesh, "action": action}


def rig_objects(rig):
    return [o for o in (rig.get("arm"), rig.get("mesh"), rig.get("face_arm"), rig.get("face_mesh")) if o is not None]


def rig_meshes(rig):
    return [o for o in (rig.get("mesh"), rig.get("face_mesh")) if o is not None]


def set_rig_visible(rig, visible: bool):
    for o in rig_objects(rig):
        o.hide_render = not visible
        for ch in getattr(o, "children_recursive", []):
            ch.hide_render = not visible


def place_rig(rig, location=(0, 0, 0), rot_z=0.0, rot_x=0.0, scale=RAW_TO_METERS):
    arm = rig["arm"]
    arm.location = Vector(location)
    arm.rotation_euler = (rot_x, 0.0, rot_z)
    arm.scale = (scale, scale, scale)


def duplicate_rig(scene, rig, action=None):
    """Duplicate a full rig (armature + mesh + face) for the contact-sheet side row.

    Mesh data is linked (shared); armatures and constraints are retargeted to the copies.
    """
    arm2 = rig["arm"].copy()
    arm2.data = rig["arm"].data.copy()
    arm2.name = rig["arm"].name + "_side"
    scene.collection.objects.link(arm2)
    act = action if action is not None else rig.get("action")
    if act is not None:
        arm2.animation_data_create()
        arm2.animation_data.action = act
        try:
            arm2.animation_data.action_slot = act.slots[0]
        except Exception:
            pass
    mesh2 = rig["mesh"].copy()
    mesh2.name = rig["mesh"].name + "_side"
    scene.collection.objects.link(mesh2)
    mesh2.parent = arm2
    try:
        mesh2.matrix_parent_inverse = rig["mesh"].matrix_parent_inverse.copy()
    except Exception:
        pass
    for m in mesh2.modifiers:
        if m.type == "ARMATURE":
            m.object = arm2
    face_arm2 = face_mesh2 = None
    if rig.get("face_arm") is not None:
        face_arm2 = rig["face_arm"].copy()
        face_arm2.data = rig["face_arm"].data.copy()
        face_arm2.name = rig["face_arm"].name + "_side"
        scene.collection.objects.link(face_arm2)
        for con in face_arm2.constraints:
            if con.type == "COPY_TRANSFORMS":
                con.target = arm2
        face_mesh2 = rig["face_mesh"].copy()
        face_mesh2.name = rig["face_mesh"].name + "_side"
        scene.collection.objects.link(face_mesh2)
        face_mesh2.parent = face_arm2
        try:
            face_mesh2.matrix_parent_inverse = rig["face_mesh"].matrix_parent_inverse.copy()
        except Exception:
            pass
        for m in face_mesh2.modifiers:
            if m.type == "ARMATURE":
                m.object = face_arm2
    return make_rig(arm2, mesh2, face_arm2, face_mesh2, act)


def make_camera(scene: bpy.types.Scene, name="PilotCam"):
    cam_data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


# ---------------------------------------------------------------------------
# Asset placement
# ---------------------------------------------------------------------------
def asset_roots(arm, mesh):
    """Objects whose transform must be set to move the whole rig (armature and/or unparented mesh)."""
    if mesh is not None and mesh.parent is arm:
        return [arm]
    return [o for o in (arm, mesh) if o is not None]


def place_asset(arm, mesh, location=(0, 0, 0), rot_z=0.0, scale=RAW_TO_METERS, rot_x=0.0):
    for o in asset_roots(arm, mesh):
        o.location = Vector(location)
        o.rotation_euler = (rot_x, 0.0, rot_z)
        o.scale = (scale, scale, scale)


def eval_world_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e18, 1e18, 1e18))
    mx = Vector((-1e18, -1e18, -1e18))
    for o in objs:
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except Exception:
            continue
        mw = ev.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            if p.x < mn.x: mn.x = p.x
            if p.y < mn.y: mn.y = p.y
            if p.z < mn.z: mn.z = p.z
            if p.x > mx.x: mx.x = p.x
            if p.y > mx.y: mx.y = p.y
            if p.z > mx.z: mx.z = p.z
        ev.to_mesh_clear()
    return mn, mx


# ---------------------------------------------------------------------------
# Rendering / devices
# ---------------------------------------------------------------------------
def configure_cycles(scene: bpy.types.Scene, device: str = "HIP", samples: int = 64):
    """Set Cycles + GPU (HIP for the AMD RX 9070 XT) or fall back to CPU."""
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen = {"device_requested": device, "device_used": "CPU", "compute_device_type": None, "devices": []}
    if device in ("CUDA", "OPTIX", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = device
            prefs.get_devices()
            gpus = []
            for d in prefs.devices:
                d.use = (d.type == device)
                gpus.append({"name": d.name, "type": d.type, "use": bool(d.use)})
            if any(g["use"] for g in gpus):
                cy.device = "GPU"
                chosen["device_used"] = "GPU"
            chosen["compute_device_type"] = device
            chosen["devices"] = gpus
        except Exception as exc:
            chosen["error"] = repr(exc)
            chosen["device_used"] = "CPU"
    if chosen["device_used"] == "CPU":
        try:
            prefs.compute_device_type = "NONE"
        except Exception:
            pass
        cy.device = "CPU"
    cy.samples = int(samples)
    cy.use_adaptive_sampling = True
    try:
        cy.adaptive_threshold = 0.02
    except Exception:
        pass
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    try:
        cy.denoising_use_gpu = False
    except Exception:
        pass
    cy.max_bounces = 6
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 3
    cy.transmission_bounces = 4
    cy.transparent_max_bounces = 8
    cy.use_preview_denoising = False
    scene.render.film_transparent = False
    # Color management: AgX with medium-high contrast look for a punchier character read.
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return chosen


def set_render_output(scene: bpy.types.Scene, path: Path, width: int, height: int, png_rgb=True):
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB" if png_rgb else "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 30
    scene.render.filepath = str(path)


def render_still(scene: bpy.types.Scene, path: Path, width: int, height: int):
    set_render_output(scene, path, width, height)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 2)


def report_images_summary() -> list[dict]:
    out = []
    for img in bpy.data.images:
        if img.name in ("Render Result", "Viewer Node"):
            continue
        out.append({
            "name": img.name,
            "filepath": img.filepath.replace("//", ""),
            "size": [int(img.size[0]), int(img.size[1])],
            "colorspace": img.colorspace_settings.name if img.colorspace_settings else None,
            "loaded": bool(img.size[0] > 0),
        })
    return out
