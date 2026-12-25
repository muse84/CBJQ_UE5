"""M5 asset staging: import placeholder audio, prune Area01 copies to a mission slice, save mission maps.

Run inside UnrealEditor-Cmd via `py m5_build_assets.py`. Source under G:/cbjq_recon is read-only and not touched;
this script only works on the copies under /Game/Areas/Area01.
"""
import json, os, traceback
import unreal

ROOT = os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5")
EVID = os.path.dirname(os.environ.get("CBJQ_PY_REPORT", os.path.join(ROOT, "Evidence", "m5", "map_build.json")))
os.makedirs(EVID, exist_ok=True)
REPORT = {"ok": False, "errors": [], "warnings": [], "maps": [], "audio": [], "portraits": [],
          "skillIcons": [], "enemyMaterials": [], "enemyModels": [], "enemyTextures": [],
          "enemyMaterialUpdates": [], "vfxMaterial": None, "roofBlack": {"maps": []}}

def save_report():
    with open(os.path.join(EVID, "map_build.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=2, ensure_ascii=False)

def log(msg):
    unreal.log("CBJQ_M5_MAP " + str(msg))

def import_audio():
    tasks = []
    audio_names = [
        "SFX_Fire", "SFX_Hit", "SFX_Skill", "SFX_Burst", "SFX_Voice",
        "SFX_Skill_Slot0", "SFX_Skill_Slot1", "SFX_Skill_Slot2",
        "SFX_Burst_Slot0", "SFX_Burst_Slot1", "SFX_Burst_Slot2",
        "SFX_Voice_Slot0", "SFX_Voice_Slot1", "SFX_Voice_Slot2",
    ]
    voice_src = os.path.join(ROOT, "Pipeline", "ue", "voice_src")
    fallback_dirs = [voice_src, os.path.join(EVID, "audio_src"),
                     os.path.join(ROOT, "Evidence", "m6", "audio_src"),
                     os.path.join(ROOT, "Evidence", "m5", "audio_src")]
    # SFX_Fire remains the real girl001 fire voice from the read-only anka pack.
    anka_fire = r"G:\cbjq_recon\anka_pack\voice\wav\Play_Mo_girl001_fire01_072.wav"
    chosen = {}
    for name in audio_names:
        wav = None
        src_name = name
        if name == "SFX_Fire" and os.path.isfile(anka_fire):
            wav = anka_fire
        if wav is None:
            # Legacy aliases SFX_Skill/SFX_Voice/SFX_Burst share Slot0 source.
            if name in ("SFX_Skill", "SFX_Burst", "SFX_Voice"):
                src_name = name + "_Slot0"
            for d in fallback_dirs:
                cand = os.path.join(d, src_name + ".wav")
                if os.path.isfile(cand):
                    wav = cand
                    break
        if wav is None:
            REPORT["warnings"].append("missing wav " + name)
            continue
        chosen[name] = wav
        t = unreal.AssetImportTask()
        t.filename = wav
        t.destination_path = "/Game/CBJQ/Audio"
        t.destination_name = name
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for name in audio_names:
        asset = unreal.load_asset("/Game/CBJQ/Audio/" + name)
        REPORT["audio"].append({"name": name, "imported": asset is not None,
                                "class": asset.get_class().get_name() if asset else None,
                                "source": chosen.get(name)})

def import_portraits():
    src = os.path.join(ROOT, "Pipeline", "ue", "hud_src")
    names = ["Portrait_Girl001", "Portrait_Girl002", "Portrait_Girl007"]
    tasks = []
    for name in names:
        png = os.path.join(src, name + ".png")
        if not os.path.isfile(png):
            REPORT["warnings"].append("missing portrait " + png)
            continue
        t = unreal.AssetImportTask()
        t.filename = png
        t.destination_path = "/Game/CBJQ/UI"
        t.destination_name = "T_" + name
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for name in names:
        asset = unreal.load_asset("/Game/CBJQ/UI/T_" + name)
        REPORT["portraits"].append({"name": "T_" + name, "imported": asset is not None,
                                    "class": asset.get_class().get_name() if asset else None})


def import_skill_icons():
    src = os.path.join(ROOT, "Pipeline", "ue", "hud_src")
    tasks = []
    names = []
    for cid in ["girl001", "girl002", "girl007"]:
        for sym in ["E", "Q"]:
            names.append("Skill_%s_%s" % (cid, sym))
    for name in names:
        png = os.path.join(src, name + ".png")
        if not os.path.isfile(png):
            REPORT["warnings"].append("missing skill icon " + png)
            continue
        t = unreal.AssetImportTask()
        t.filename = png
        t.destination_path = "/Game/CBJQ/UI"
        t.destination_name = "T_" + name
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for name in names:
        asset = unreal.load_asset("/Game/CBJQ/UI/T_" + name)
        REPORT["skillIcons"].append({"name": "T_" + name, "imported": asset is not None,
                                     "class": asset.get_class().get_name() if asset else None})


def import_enemy_models():
    specs = [
        ("mon005", r"G:\cbjq_recon\work\asset_pilot_recon\enemy_mon005\Game\Characters\Monster\mon005\mon005_skm.gltf", "/Game/CBJQ/Enemies/mon005"),
        ("mon001", os.path.join(ROOT, "Evidence", "m6", "enemy_melee", "Game", "Characters", "Monster", "mon001", "mon001_body01_skm.gltf"), "/Game/CBJQ/Enemies/mon001"),
        ("boss002", os.path.join(ROOT, "Evidence", "m6", "enemy_shield", "Game", "Characters", "Boss", "boss002", "boss002_body01_skm.gltf"), "/Game/CBJQ/Enemies/boss002"),
    ]
    for key, src, dest in specs:
        info = {"key": key, "source": src, "exists": os.path.isfile(src), "destination": dest, "assets": [], "error": None}
        if not info["exists"]:
            REPORT["warnings"].append("missing enemy gltf " + src)
            REPORT["enemyModels"].append(info)
            if key == "mon005":
                REPORT["mon005Import"] = info
            continue
        try:
            t = unreal.AssetImportTask()
            t.filename = src
            t.destination_path = dest
            t.automated = True
            t.replace_existing = True
            t.save = True
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
            assets = unreal.EditorAssetLibrary.list_assets(dest, recursive=True, include_folder=False)
            info["assets"] = [str(a) for a in assets][:40]
        except Exception as e:
            info["error"] = str(e)
            REPORT["warnings"].append("%s import failed: %s" % (key, e))
        REPORT["enemyModels"].append(info)
        if key == "mon005":
            REPORT["mon005Import"] = info


def enemy_model_specs():
    return [
        ("mon005", r"G:\cbjq_recon\work\asset_pilot_recon\enemy_mon005\Game\Characters\Monster\mon005", "/Game/CBJQ/Enemies/mon005"),
        ("mon001", os.path.join(ROOT, "Evidence", "m6", "enemy_melee", "Game", "Characters", "Monster", "mon001"), "/Game/CBJQ/Enemies/mon001"),
        ("boss002", os.path.join(ROOT, "Evidence", "m6", "enemy_shield", "Game", "Characters", "Boss", "boss002"), "/Game/CBJQ/Enemies/boss002"),
    ]


def _tex_kind(stem):
    suffix = stem.rsplit("_", 1)[-1]
    return suffix[0] if suffix else "d"


def import_enemy_textures():
    """Import the umodel-exported _d/_n/_r/_a PNGs next to the three enemy glTFs with stock
    PNG import settings (_d sRGB, _n normal map, _r/_a linear); the master's sampler types
    must match those settings exactly or the material fails to compile in -game."""
    eal = unreal.EditorAssetLibrary
    specs = enemy_model_specs()
    tasks = []
    meta = []
    for key, src_dir, _dest in specs:
        if not os.path.isdir(src_dir):
            REPORT["warnings"].append("missing enemy texture dir " + src_dir)
            continue
        for fn in sorted(os.listdir(src_dir)):
            if not fn.lower().endswith(".png"):
                continue
            stem = os.path.splitext(fn)[0]
            kind = _tex_kind(stem)
            dest = "/Game/CBJQ/Enemies/%s/Textures" % key
            asset_path = dest + "/T_" + stem
            t = unreal.AssetImportTask()
            t.filename = os.path.join(src_dir, fn)
            t.destination_path = dest
            t.destination_name = "T_" + stem
            t.automated = True
            t.replace_existing = True
            t.save = True
            tasks.append(t)
            meta.append((key, stem, asset_path, kind))
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    # NOTE: do not mutate compression_settings/srgb after import. In this commandlet a
    # post-import property change + save produced textures whose platform data sampled black
    # in -game. Import with stock PNG defaults and match the master's sampler types to them.
    for key, stem, path, kind in meta:
        tex = unreal.load_asset(path)
        item = {"key": key, "name": "T_" + stem, "path": path, "imported": tex is not None,
                "kind": kind, "compression": None, "srgb": None, "error": None}
        if tex is not None:
            try:
                cs = str(tex.get_editor_property("compression_settings"))
                srgb = bool(tex.get_editor_property("srgb"))
                item["compression"], item["srgb"] = cs, srgb
            except Exception as e:
                item["error"] = str(e)
                REPORT["errors"].append("enemy texture %s: %s" % (path, e))
        else:
            REPORT["errors"].append("enemy texture import failed " + path)
        REPORT["enemyTextures"].append(item)


# Longest prefix first: maps imported glTF MIC names to (key, texture stem, texture suffix).
ENEMY_MIC_MAP = [
    ("boss002_body02_02", "boss002", "boss002_body02", "2"),
    ("boss002_body02_01", "boss002", "boss002_body02", ""),
    ("boss002_body01", "boss002", "boss002_body01", ""),
    ("boss002_body03", "boss002", "boss002_body03", ""),
    ("mon001_body01", "mon001", "mon001_body01", ""),
    ("mon001_wp01", "mon001", "mon001_wp01", ""),
    ("mon005_body01", "mon005", "mon005_body01", ""),
]
# With real Lumen GI the _a channel as emissive turned the enemy textures into glowing white
# silhouettes at any non-zero level; the exported _a map is not a usable emissive mask here.
ENEMY_EMISSIVE = {
    "mon001_body01": 0.0, "mon001_wp01": 0.0, "mon005_body01": 0.0,
    "boss002_body01": 0.0, "boss002_body02": 0.0, "boss002_body03": 0.0,
}


def _load_enemy_tex(key, stem, kind, suffix=""):
    return unreal.load_asset("/Game/CBJQ/Enemies/%s/Textures/T_%s_%s%s" % (key, stem, kind, suffix))


def _match_enemy_mic(name):
    for prefix, key, stem, suffix in ENEMY_MIC_MAP:
        if name.startswith(prefix):
            return key, stem, suffix
    return None


def build_enemy_textured_material():
    """Master + reparent the imported glTF MICs to real _d/_n/_r/_a textures."""
    pkg = "/Game/CBJQ/Enemies"
    path = pkg + "/M_Enemy_Textured"
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary
    try:
        if eal.does_asset_exist(path):
            mat = eal.load_asset(path)
        else:
            mat = tools.create_asset("M_Enemy_Textured", pkg, unreal.Material, unreal.MaterialFactoryNew())
        if mat is None:
            REPORT["errors"].append("create enemy textured master failed " + path)
            return
        mel.delete_all_material_expressions(mat)
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        mat.set_editor_property("two_sided", False)
        for prop in ("used_with_skeletal_mesh", "bUsedWithSkeletalMesh", "b_used_with_skeletal_mesh"):
            try:
                mat.set_editor_property(prop, True)
                if mat.get_editor_property(prop):
                    break
            except Exception:
                continue

        def find_default(kind):
            for e in REPORT["enemyTextures"]:
                if e.get("imported") and _tex_kind(e["name"]) == kind:
                    return unreal.load_asset(e["path"])
            return None

        def node(cls, x, y):
            return mel.create_material_expression(mat, cls, x, y)

        def tex_param(pname, default_tex, sampler, x, y):
            n = node(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
            n.set_editor_property("parameter_name", pname)
            if default_tex is not None:
                n.set_editor_property("texture", default_tex)
            n.set_editor_property("sampler_type", sampler)
            return n

        def mask(src, r, g, b, a, x, y):
            m = node(unreal.MaterialExpressionComponentMask, x, y)
            for k, v in (("r", r), ("g", g), ("b", b), ("a", a)):
                m.set_editor_property(k, v)
            mel.connect_material_expressions(src, "RGB", m, "")
            return m

        def prop(src, out_pin, mat_prop):
            if not mel.connect_material_property(src, out_pin, mat_prop):
                raise RuntimeError("connect_material_property failed: %s" % mat_prop)

        # Stock PNG import: _d is sRGB (COLOR), _n is TC_NORMALMAP (NORMAL), _r/_a are linear
        # (LINEAR_COLOR). The sampler type must match the imported texture's settings or the
        # master fails to compile and enemies fall back to the black default material.
        base = tex_param("BaseColorTex", find_default("d"), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -950, -360)
        prop(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        nrm = tex_param("NormalTex", find_default("n"), unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -950, -80)
        prop(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
        packed = tex_param("PackedTex", find_default("r"), unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, -950, 220)
        prop(mask(packed, True, False, False, False, -700, 160), "", unreal.MaterialProperty.MP_METALLIC)
        prop(mask(packed, False, True, False, False, -700, 260), "", unreal.MaterialProperty.MP_ROUGHNESS)
        prop(mask(packed, False, False, True, False, -700, 360), "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        emis = tex_param("EmissiveTex", find_default("a"), unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, -950, 520)
        strength = node(unreal.MaterialExpressionScalarParameter, -950, 770)
        strength.set_editor_property("parameter_name", "EmissiveStrength")
        strength.set_editor_property("default_value", 5.0)
        mul = node(unreal.MaterialExpressionMultiply, -620, 560)
        mel.connect_material_expressions(emis, "RGB", mul, "A")
        mel.connect_material_expressions(strength, "", mul, "B")
        prop(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        res = mel.recompile_material(mat)
        REPORT["enemyTexturedMaster"] = {"path": path, "compiled": not (res is False),
                                         "compileResult": str(res)}
        eal.save_asset(path, False)
    except Exception as e:
        REPORT["errors"].append("enemy textured master: %s\n%s" % (e, traceback.format_exc()))
        return

    master = eal.load_asset(path)
    for key, _src, dest in enemy_model_specs():
        folder = dest
        try:
            assets = list(eal.list_assets(folder, recursive=True, include_folder=False))
        except Exception as e:
            REPORT["warnings"].append("list enemy materials %s: %s" % (folder, e))
            continue
        for asset_path in assets:
            mic = eal.load_asset(str(asset_path))
            if not isinstance(mic, unreal.MaterialInstanceConstant):
                continue
            name = mic.get_name()
            matched = _match_enemy_mic(name)
            item = {"key": key, "material": name, "asset": str(asset_path), "textures": {},
                    "parentSet": False, "saved": False, "error": None}
            if not matched:
                item["error"] = "no texture mapping"
                REPORT["warnings"].append("unmapped enemy MIC " + name)
                REPORT["enemyMaterialUpdates"].append(item)
                continue
            try:
                _mkey, stem, suffix = matched
                mel.set_material_instance_parent(mic, master)
                parent = None
                try:
                    parent = mic.get_editor_property("parent")
                except Exception:
                    parent = None
                item["parentSet"] = parent is not None
                if parent is None:
                    raise RuntimeError("set_material_instance_parent failed (parent still None)")
                for kind, pname in (("d", "BaseColorTex"), ("n", "NormalTex"), ("r", "PackedTex"), ("a", "EmissiveTex")):
                    tex = _load_enemy_tex(key, stem, kind, suffix)
                    if tex is None:
                        item["textures"][kind] = None
                        REPORT["errors"].append("missing enemy texture %s %s %s%s" % (key, stem, kind, suffix))
                        continue
                    ok = bool(mel.set_material_instance_texture_parameter_value(mic, pname, tex))
                    item["textures"][kind] = {"path": tex.get_path_name(), "ok": ok}
                    if not ok:
                        REPORT["errors"].append("set texture %s on %s failed" % (pname, name))
                strength = ENEMY_EMISSIVE.get(stem, 5.0)
                mel.set_material_instance_scalar_parameter_value(mic, "EmissiveStrength", strength)
                item["emissiveStrength"] = strength
                eal.save_loaded_asset(mic, False)
                item["saved"] = True
            except Exception as e:
                item["error"] = str(e)
                REPORT["errors"].append("enemy MIC %s: %s" % (name, e))
            REPORT["enemyMaterialUpdates"].append(item)


def fix_shared_material_usage():
    """M_CBJQ_WorldOpaque is used on ISM components (roof fix + 5 proxy slots); add the required
    usage flags so cooked/runtime does not silently substitute DefaultMaterial."""
    path = "/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque"
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary
    item = {"path": path, "flags": {}, "compiled": False}
    try:
        mat = eal.load_asset(path)
        if mat is None:
            REPORT["errors"].append("missing " + path)
            REPORT["sharedMaterialUsage"] = item
            return
        for prop in ("used_with_instanced_static_meshes", "used_with_nanite"):
            try:
                mat.set_editor_property(prop, True)
                item["flags"][prop] = bool(mat.get_editor_property(prop))
            except Exception as e:
                item["flags"][prop] = "error: %s" % e
        res = mel.recompile_material(mat)
        item["compiled"] = not (res is False)
        eal.save_asset(path, False)
        if not item["compiled"]:
            REPORT["errors"].append("M_CBJQ_WorldOpaque recompile failed: %s" % res)
        if not all(v is True for v in item["flags"].values()):
            REPORT["errors"].append("M_CBJQ_WorldOpaque usage flags incomplete: %s" % item["flags"])
        REPORT["sharedMaterialUsage"] = item
        log("shared material usage flags %s compiled=%s" % (item["flags"], item["compiled"]))
    except Exception as e:
        REPORT["errors"].append("shared material usage: %s" % e)
        REPORT["sharedMaterialUsage"] = item


def build_vfx_material():
    """Unlit emissive material used by short-lived muzzle/hit/skill burst actors."""
    pkg = "/Game/CBJQ/VFX"
    path = pkg + "/M_CBJQ_VFX"
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary
    try:
        if eal.does_asset_exist(path):
            mat = eal.load_asset(path)
        else:
            mat = tools.create_asset("M_CBJQ_VFX", pkg, unreal.Material, unreal.MaterialFactoryNew())
        if mat is None:
            REPORT["errors"].append("create VFX material failed " + path)
            return
        mel.delete_all_material_expressions(mat)
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("two_sided", True)
        col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, 0)
        col.set_editor_property("parameter_name", "Color")
        col.set_editor_property("default_value", unreal.LinearColor(1.0, 0.7, 0.2, 1.0))
        inten = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 220)
        inten.set_editor_property("parameter_name", "Intensity")
        inten.set_editor_property("default_value", 8.0)
        mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -420, 80)
        mel.connect_material_expressions(col, "RGB", mul, "A")
        mel.connect_material_expressions(inten, "", mul, "B")
        if not mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
            raise RuntimeError("connect emissive failed")
        res = mel.recompile_material(mat)
        eal.save_asset(path, False)
        REPORT["vfxMaterial"] = {"path": path, "compiled": not (res is False), "compileResult": str(res)}
        log("vfx material saved=%s compiled=%s" % (path, not (res is False)))
    except Exception as e:
        REPORT["errors"].append("vfx material: %s" % e)


def build_enemy_materials():
    specs = {
        "M_Enemy_Ranged": (0.14, 0.22, 0.36, 0.50, 0.25),
        "M_Enemy_Melee": (0.56, 0.07, 0.07, 0.42, 0.20),
        "M_Enemy_Shield": (0.30, 0.14, 0.56, 0.38, 0.45),
        "M_Enemy_Accent": (0.98, 0.72, 0.12, 0.28, 0.75),
    }
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary
    pkg = "/Game/CBJQ/Enemies"
    for name, (r, g, b, rough, metal) in specs.items():
        path = pkg + "/" + name
        try:
            if eal.does_asset_exist(path):
                eal.delete_asset(path)
            mat = tools.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
            if mat is None:
                REPORT["errors"].append("create enemy material failed " + path)
                continue
            c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -340, -90)
            c.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0))
            mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
            rc = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -340, 60)
            rc.set_editor_property("r", rough)
            mel.connect_material_property(rc, "", unreal.MaterialProperty.MP_ROUGHNESS)
            mc = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -340, 170)
            mc.set_editor_property("r", metal)
            mel.connect_material_property(mc, "", unreal.MaterialProperty.MP_METALLIC)
            mel.recompile_material(mat)
            eal.save_asset(path, False)
            REPORT["enemyMaterials"].append({"name": name, "saved": True})
        except Exception as e:
            REPORT["errors"].append("enemy material %s: %s" % (name, e))


def fix_area01_broken_materials():
    """Roof black-face root cause: DSH's approx material for ar01_broken_T01_inst lost the
    original crack/UV detail shader, leaving huge dark destroyed-roof chunks in the hero view.
    In our project copy only, remap those slots to neutral concrete; source stays read-only."""
    mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    for src in ["/Game/Areas/Area01/Maps/Area01_Realistic", "/Game/Areas/Area01/Maps/Area01_Original"]:
        item = {"map": src, "brokenMeshNames": [], "beforeMaterials": [], "replacedSlots": 0,
                "replacedComponents": 0, "fixMaterial": "/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque", "saved": False}
        try:
            unreal.EditorLevelLibrary.load_level(src)
            world = unreal.EditorLevelLibrary.get_editor_world()
            seen = set()
            for actor in unreal.EditorLevelLibrary.get_all_level_actors():
                for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
                    key = comp.get_path_name()
                    if key in seen:
                        continue
                    seen.add(key)
                    try:
                        sm = comp.get_editor_property("static_mesh")
                    except Exception:
                        sm = None
                    if sm is None:
                        continue
                    mname = sm.get_name()
                    if "broken" not in mname.lower():
                        continue
                    if mname not in item["brokenMeshNames"]:
                        item["brokenMeshNames"].append(mname)
                    item["replacedComponents"] += 1
                    try:
                        n = int(comp.get_num_materials())
                    except Exception:
                        n = 0
                    for i in range(n):
                        try:
                            old = comp.get_material(i)
                        except Exception:
                            old = None
                        oldname = old.get_name() if old is not None else "<null>"
                        if oldname not in item["beforeMaterials"]:
                            item["beforeMaterials"].append(oldname)
                        if mat is not None:
                            comp.set_material(i, mat)
                            item["replacedSlots"] += 1
            item["saved"] = bool(unreal.EditorLoadingAndSavingUtils.save_map(world, src))
            if not item["saved"]:
                REPORT["errors"].append("save_map returned false for roof fix " + src)
        except Exception:
            REPORT["errors"].append("roof fix %s: %s" % (src, traceback.format_exc()))
        REPORT["roofBlack"]["maps"].append(item)
        log("roof fix %s components=%d slots=%d meshes=%s saved=%s" % (
            src, item["replacedComponents"], item["replacedSlots"], item["brokenMeshNames"], item["saved"]))


def setup_mesh_actor(actor, mesh, loc, scale, tags=None, collision="BlockAll"):
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    if comp is None:
        REPORT["errors"].append("no StaticMeshComponent on spawned actor")
        return
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name(collision)
    actor.set_actor_location_and_rotation(unreal.Vector(loc[0], loc[1], loc[2]), unreal.Rotator(0, 0, 0), False, False)
    actor.set_actor_scale3d(unreal.Vector(scale[0], scale[1], scale[2]))
    if tags:
        actor.set_editor_property("tags", tags)

def replace_fallback_materials(ground_mat):
    """Replace null / engine default material slots on every mesh component in the loaded level."""
    if ground_mat is None:
        REPORT["errors"].append("ground material M_CBJQ_WorldOpaque failed to load")
        return 0
    fixed = 0
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
            try:
                n = int(comp.get_num_materials())
            except Exception:
                continue
            for i in range(n):
                try:
                    mat = comp.get_material(i)
                except Exception:
                    mat = None
                bad = mat is None
                if mat is not None:
                    try:
                        mname = mat.get_name()
                    except Exception:
                        mname = ""
                    bad = ("WorldGridMaterial" in mname) or ("DefaultMaterial" in mname) or ("MI_Fallback" in mname)
                if bad:
                    comp.set_material(i, ground_mat)
                    fixed += 1
    return fixed


def set_all_materials(actor, mat):
    if mat is None:
        return 0
    n_set = 0
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        try:
            n = int(comp.get_num_materials())
        except Exception:
            n = 0
        for i in range(n):
            comp.set_material(i, mat)
            n_set += 1
    return n_set


def build_map(src_map, dst_map, lighting_name, radius=4200.0):
    unreal.EditorLevelLibrary.load_level(src_map)
    world = unreal.EditorLevelLibrary.get_editor_world()
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
    origin = unreal.Vector(-6700.0, 17500.0, 108.3)
    ps_rot = unreal.Rotator(0.0, 0.0, 0.0)
    player_starts = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    if player_starts:
        ps_loc = player_starts[0].get_actor_location()
        ps_rot = player_starts[0].get_actor_rotation()
        # Full Area01 map: keep the authored street spawn but drop the old 130cm PlayerStart
        # height to the measured PIE pawn height (ground top ~16cm, capsule bottom ~16cm).
        origin = unreal.Vector(ps_loc.x, ps_loc.y, 108.3)
    # Destroy old game-mode related pawns/starts so only our M5 spawn point remains.
    for a in player_starts:
        unreal.EditorLevelLibrary.destroy_actor(a)

    kept = deleted = 0
    showcase_removed = 0
    showcase_names = []
    class_counts = {}
    ism_total = 0
    ism_kept = 0
    ism_instances_total = 0
    ism_instances_kept = 0
    for a in actors:
        if a in player_starts or not unreal.EditorLevelLibrary.get_all_level_actors():
            continue
        try:
            if not a or a.is_actor_being_destroyed():
                continue
        except Exception:
            continue
        cname = a.get_class().get_name()
        label = ""
        try:
            label = a.get_actor_label()
        except Exception:
            pass
        try:
            ism_comps = a.get_components_by_class(unreal.InstancedStaticMeshComponent)
        except Exception:
            ism_comps = []
        if "InstancedStaticMesh" in cname or len(ism_comps) > 0:
            # Full Area01 basemap: keep all 501 ISM actors / 14,400 instances with their real
            # collision profiles and materials. Only showcase/safety actors are removed below.
            ism_total += 1
            ism_kept += 1
            for comp in ism_comps:
                try:
                    cnt = int(comp.get_instance_count())
                except Exception:
                    cnt = 0
                ism_instances_total += cnt
                ism_instances_kept += cnt
        else:
            # Remove the DSH Girl001 showcase actors (body/face SkeletalMeshActor) and the leftover
            # showcase SafetyFloor (its top sits 65cm above our arena floor and lifts characters).
            low_label = (label or "").lower()
            if cname == "SkeletalMeshActor" or "showcase" in low_label or "safetyfloor" in low_label:
                unreal.EditorLevelLibrary.destroy_actor(a)
                deleted += 1
                showcase_removed += 1
                showcase_names.append(label or a.get_name())
                continue
        kept += 1
        class_counts[cname] = class_counts.get(cname, 0) + 1

    ground_mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    style_prefix = "Real" if lighting_name == "REALISTIC" else "Orig"
    mat_dir = "/Game/Areas/Area01/Materials/%s/" % ("Realistic" if lighting_name == "REALISTIC" else "Original")

    def area01_mesh(folder, asset):
        return unreal.load_asset("/Game/Areas/Area01/Meshes/%s/StaticMeshes/%s.%s" % (folder, asset, asset))

    cover_mesh = area01_mesh("ar01_wj010_08_sm", "SM_ar01_wj010_08_sm")
    cover_mat = unreal.load_asset(mat_dir + "MI_%s_ar01_wj010_t03_inst" % style_prefix)
    if cover_mesh is None:
        REPORT["errors"].append("cover mesh missing for " + dst_map)
    if cover_mat is None:
        REPORT["errors"].append("cover material missing for " + dst_map)

    # Full Area01 map: no fake slab, no re-laid floor tiles. The authored 14,400 ISM instances
    # carry the real ground/wall collision + materials; floor_top is only the visual ground line
    # used to seat the four extra gameplay covers and the spawn point.
    floor_top = origin.z - 100.0
    cover_offsets = [(0.0, -420.0), (-520.0, -160.0), (520.0, -160.0), (-300.0, -330.0)]
    covers = []
    cover_scale = (0.9, 0.9, 1.05)
    if cover_mesh is not None:
        b = cover_mesh.get_bounds()
        cover_min_z = (b.origin.z - b.box_extent.z) * cover_scale[2]
        for i, (dx, dy) in enumerate(cover_offsets):
            loc = (origin.x + dx, origin.y + dy, floor_top - cover_min_z)
            c = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            setup_mesh_actor(c, cover_mesh, loc, cover_scale, ["CBJQCover"])
            set_all_materials(c, cover_mat if cover_mat is not None else ground_mat)
            covers.append(c)
    ps = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(origin.x, origin.y, origin.z), ps_rot)
    nav = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(origin.x, origin.y, origin.z + 100.0), unreal.Rotator(0, 0, 0))
    nav.set_actor_scale3d(unreal.Vector(60.0, 60.0, 15.0))
    # Override GameMode on map world settings.
    gm_class = unreal.load_class(None, "/Script/CBJQ.CBJQMissionGameMode")
    ws = world.get_world_settings()
    ws.set_editor_property("default_game_mode", gm_class)
    fixed_fallbacks = replace_fallback_materials(ground_mat)

    ok_save = False
    try:
        ok_save = bool(unreal.EditorLoadingAndSavingUtils.save_map(world, dst_map))
    except Exception as e:
        REPORT["errors"].append("save_map %s: %s" % (dst_map, e))
    REPORT["maps"].append({
        "source": src_map, "output": dst_map, "style": lighting_name,
        "origin": [origin.x, origin.y, origin.z], "keptActors": kept, "deletedActors": deleted,
        "classCounts": class_counts, "ismTotal": ism_total, "ismKept": ism_kept,
        "ismInstancesTotal": ism_instances_total, "ismInstancesKept": ism_instances_kept,
        "fullMapKept": ism_total == ism_kept,
        "covers": len(covers), "playerStart": bool(ps), "navVolume": bool(nav),
        "showcaseRemoved": showcase_removed, "showcaseRemovedActors": showcase_names,
        "floorVisualMesh": None,
        "floorVisualMaterial": None,
        "floorVisualTiles": 0,
        "floorCollisionSource": "Area01 ISM real collision (BlockAll per DSH slot mapping)",
        "coverMesh": "SM_ar01_wj010_08_sm" if cover_mesh is not None else None,
        "coverMaterial": cover_mat.get_path_name() if cover_mat is not None else None,
        "fixedFallbackMaterialSlots": fixed_fallbacks,
        "saved": ok_save, "gameMode": gm_class.get_path_name() if gm_class else None,
    })
    log("built %s kept=%d deleted=%d ism=%d/%d instances=%d saved=%s" % (
        dst_map, kept, deleted, ism_kept, ism_total, ism_instances_kept, ok_save))
    if not ok_save:
        REPORT["errors"].append("save_map returned false for " + dst_map)

def fix_dev_lookdev_floor():
    """L_Dev_Lookdev is the M0 greybox regression map; give its WorldGrid floor a real material once."""
    dev_map = "/Game/Maps/L_Dev_Lookdev"
    ground_mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    try:
        unreal.EditorLevelLibrary.load_level(dev_map)
        world = unreal.EditorLevelLibrary.get_editor_world()
        fixed = replace_fallback_materials(ground_mat)
        saved = bool(unreal.EditorLoadingAndSavingUtils.save_map(world, dev_map))
        REPORT["maps"].append({"output": dev_map, "devFix": True, "fixedFallbackMaterialSlots": fixed, "saved": saved})
        if not saved:
            REPORT["errors"].append("save_map returned false for " + dev_map)
    except Exception:
        REPORT["errors"].append(traceback.format_exc())


try:
    import_audio()
    import_portraits()
    import_skill_icons()
    build_enemy_materials()
    import_enemy_models()
    import_enemy_textures()
    build_enemy_textured_material()
    fix_shared_material_usage()
    build_vfx_material()
    fix_area01_broken_materials()
    build_map("/Game/Areas/Area01/Maps/Area01_Realistic", "/Game/Maps/L_M5_Mission", "REALISTIC")
    build_map("/Game/Areas/Area01/Maps/Area01_Original", "/Game/Maps/L_M5_Mission_Original", "ORIGINAL")
    fix_dev_lookdev_floor()
    REPORT["ok"] = (len(REPORT["errors"]) == 0 and all(m["saved"] for m in REPORT["maps"])
                    and all(a["imported"] for a in REPORT["audio"])
                    and all(p["imported"] for p in REPORT["portraits"])
                    and all(e.get("saved") for e in REPORT["enemyMaterials"])
                    and all(not m.get("error") for m in REPORT["enemyModels"])
                    and all(t.get("imported") for t in REPORT["enemyTextures"])
                    and all(u.get("saved") for u in REPORT["enemyMaterialUpdates"])
                    and bool(REPORT.get("vfxMaterial") and REPORT["vfxMaterial"].get("compiled")))
except Exception:
    REPORT["errors"].append(traceback.format_exc())
finally:
    save_report()
    unreal.SystemLibrary.quit_editor()
