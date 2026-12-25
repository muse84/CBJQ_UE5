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


VFX_TEXTURES = [
    ("T_VFX_Glow", "vfx_glow.png"),
    ("T_VFX_Spark", "vfx_spark.png"),
    ("T_VFX_Smoke", "vfx_smoke.png"),
    ("T_VFX_Ring", "vfx_ring.png"),
]


def _vfx_texture_asset(name):
    return "/Game/CBJQ/VFX/Textures/%s.%s" % (name, name)


def build_vfx_material():
    """Import soft-edge sprite textures and build textured VFX materials.

    Replaces the old BasicShapes pure-colour orb look: muzzle flash / hit sparks use the
    additive glow & spark sprites, smoke uses a translucent soft puff, and skill casts use
    a billboard ring + glow + spark burst.  Textures are imported with stock PNG defaults
    (post-import property mutation previously produced black platform data in -game).
    """
    pkg = "/Game/CBJQ/VFX"
    tex_pkg = pkg + "/Textures"
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary
    try:
        src_dir = os.path.join(ROOT, "Pipeline", "ue", "vfx_src")
        tasks = []
        for tex_name, fname in VFX_TEXTURES:
            src = os.path.join(src_dir, fname)
            if not os.path.exists(src):
                raise RuntimeError("missing VFX source texture " + src)
            task = unreal.AssetImportTask()
            task.filename = src
            task.destination_path = tex_pkg
            task.destination_name = tex_name
            task.automated = True
            task.replace_existing = True
            task.save = True
            tasks.append(task)
        tools.import_asset_tasks(tasks)
        textures = {}
        REPORT["vfxTextures"] = []
        for tex_name, fname in VFX_TEXTURES:
            tex = eal.load_asset(os.path.join(tex_pkg, tex_name))
            if tex is None:
                raise RuntimeError("VFX texture import failed " + tex_name)
            textures[tex_name] = tex
            REPORT["vfxTextures"].append({"name": tex_name, "path": os.path.join(tex_pkg, tex_name),
                                          "source": fname, "imported": True})

        def build_mat(name, blend, default_tex, default_color, default_intensity, with_opacity):
            path = pkg + "/" + name
            if eal.does_asset_exist(path):
                mat = eal.load_asset(path)
            else:
                mat = tools.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
            if mat is None:
                raise RuntimeError("create VFX material failed " + path)
            mel.delete_all_material_expressions(mat)
            mat.set_editor_property("blend_mode", blend)
            mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
            mat.set_editor_property("two_sided", True)
            tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1080, 40)
            tex.set_editor_property("parameter_name", "Tex")
            tex.set_editor_property("texture", default_tex)
            tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
            col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1080, -220)
            col.set_editor_property("parameter_name", "Color")
            col.set_editor_property("default_value", default_color)
            inten = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1080, -400)
            inten.set_editor_property("parameter_name", "Intensity")
            inten.set_editor_property("default_value", default_intensity)
            m_c1 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -760, -180)
            mel.connect_material_expressions(col, "RGB", m_c1, "A")
            mel.connect_material_expressions(inten, "", m_c1, "B")
            # VFX sprite PNGs are alpha-premultiplied (RGB carries the soft shape) so additive
            # sprites fade at the edges even though additive blend ignores the alpha channel.
            m_c2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -520, 0)
            mel.connect_material_expressions(m_c1, "", m_c2, "A")
            mel.connect_material_expressions(tex, "RGB", m_c2, "B")
            if not mel.connect_material_property(m_c2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
                raise RuntimeError("connect emissive failed " + name)
            if with_opacity:
                op = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, 320)
                op.set_editor_property("parameter_name", "Opacity")
                op.set_editor_property("default_value", 0.55)
                m_op = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -480, 300)
                mel.connect_material_expressions(tex, "A", m_op, "A")
                mel.connect_material_expressions(op, "", m_op, "B")
                if not mel.connect_material_property(m_op, "", unreal.MaterialProperty.MP_OPACITY):
                    raise RuntimeError("connect opacity failed " + name)
            res = mel.recompile_material(mat)
            eal.save_asset(path, False)
            item = {"path": path, "compiled": not (res is False), "compileResult": str(res)}
            log("vfx material saved=%s compiled=%s" % (path, not (res is False)))
            return item

        mats = []
        mats.append(build_mat("M_CBJQ_VFX", unreal.BlendMode.BLEND_ADDITIVE, textures["T_VFX_Glow"],
                              unreal.LinearColor(1.0, 0.62, 0.25, 1.0), 7.0, False))
        mats.append(build_mat("M_CBJQ_VFX_Smoke", unreal.BlendMode.BLEND_TRANSLUCENT, textures["T_VFX_Smoke"],
                              unreal.LinearColor(0.62, 0.62, 0.64, 1.0), 0.42, True))
        mats.append(build_mat("M_CBJQ_VFX_Ring", unreal.BlendMode.BLEND_ADDITIVE, textures["T_VFX_Ring"],
                              unreal.LinearColor(0.3, 0.8, 1.0, 1.0), 5.0, False))
        REPORT["vfxMaterials"] = mats
        REPORT["vfxMaterial"] = mats[0]
        if not all(m["compiled"] for m in mats):
            REPORT["errors"].append("one or more VFX materials failed to compile: %s" % [m["path"] for m in mats if not m["compiled"]])
    except Exception as e:
        REPORT["errors"].append("vfx materials: %s" % e)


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


A01_PLAN_JSON = r"G:\cbjq_recon\work\ue_area01\import_src\ue_import_plan.json"
_A01_TEX_CACHE = {}


def _a01_tex(path):
    if path not in _A01_TEX_CACHE:
        _A01_TEX_CACHE[path] = unreal.load_asset(path) if path else None
    return _A01_TEX_CACHE[path]


def _a01_mi_tex(mi, pname):
    try:
        return unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, pname)
    except Exception:
        return None


def _a01_set_scalar(mi, name, value, changes):
    try:
        if unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, float(value)):
            changes.append("%s=%s" % (name, round(float(value), 4)))
            return True
    except Exception as e:
        REPORT["warnings"].append("MI scalar %s failed: %s" % (name, e))
    return False


def _a01_set_tint(mi, rgb, changes):
    try:
        c = unreal.LinearColor(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
        if unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, "Tint", c):
            changes.append("Tint=[%.2f,%.2f,%.2f]" % (rgb[0], rgb[1], rgb[2]))
            return True
    except Exception as e:
        REPORT["warnings"].append("MI tint failed: %s" % e)
    return False


def _a01_set_vec(mi, name, rgb, changes):
    try:
        c = unreal.LinearColor(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
        if unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, name, c):
            changes.append("%s=[%.2f,%.2f,%.2f]" % (name, rgb[0], rgb[1], rgb[2]))
            return True
    except Exception as e:
        REPORT["warnings"].append("MI vector %s failed: %s" % (name, e))
    return False


def _a01_set_tex(mi, name, path, changes):
    t = _a01_tex(path)
    if t is None:
        REPORT["warnings"].append("MI tex missing %s for %s" % (path, name))
        return False
    try:
        if unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi, name, t):
            changes.append("%s=%s" % (name, path.rsplit("/", 1)[-1]))
            return True
    except Exception as e:
        REPORT["warnings"].append("MI tex %s failed: %s" % (name, e))
    return False


def tune_area01_mis():
    """Re-tune the DSH-approx Area01 material instances in our project copy only.
    DSH's spec left every pbr roughness at 1.0 (Realistic *0.84), terrain/foliage/mask roughness
    maps mostly white, translucency 0.55 over dark puddles, proxies flat dark grey and the broken
    roof MI with flat normal + white roughness. All values are absolute and idempotent."""
    profiles = {}
    try:
        with open(A01_PLAN_JSON, "r", encoding="utf-8") as f:
            for m in json.load(f).get("materials", []):
                profiles[str(m.get("name", ""))] = str(m.get("profile", ""))
    except Exception as e:
        REPORT["warnings"].append("area01 plan read failed: %s" % e)
    stats = {}
    saved_all = True
    changed_total = 0
    errors_before = len(REPORT["errors"])
    for style, prefix in (("Realistic", "MI_Real_"), ("Original", "MI_Orig_")):
        is_real = (style == "Realistic")
        # style-specific base colour sources for proxy slots
        base_lookup = {}
        for key in ("ar01_jz001_t01_inst", "gr001_t02_inst"):
            try:
                ref = unreal.load_asset("/Game/Areas/Area01/Materials/%s/%s%s" % (style, prefix, key))
                bt = _a01_mi_tex(ref, "BaseColorTex") if ref else None
                if bt is not None:
                    base_lookup[key] = bt.get_path_name().split(".")[0]
            except Exception:
                pass
        concrete_base = base_lookup.get("ar01_jz001_t01_inst")
        cycle_base = base_lookup.get("gr001_t02_inst")
        concrete_n = "/Game/Areas/Area01/Textures/T_ar01_jz001_t01_n"
        concrete_r = "/Game/Areas/Area01/Textures/T_ar01_jz001_t01_r"
        cycle_n = "/Game/Areas/Area01/Textures/T_gr001_t02_n"
        cycle_r = "/Game/Areas/Area01/Textures/T_gr001_t02_r"
        try:
            assets = unreal.EditorAssetLibrary.list_assets("/Game/Areas/Area01/Materials/%s" % style, recursive=False, include_folder=False)
        except Exception as e:
            REPORT["errors"].append("list %s MIs failed: %s" % (style, e))
            continue
        for ap in assets:
            name = str(ap).split("/")[-1].split(".")[0]
            if not name.startswith(prefix) or "fallback" in name.lower():
                continue
            base = name[len(prefix):]
            bl = base.lower()
            try:
                mi = unreal.load_asset(ap)
                if mi is None or not isinstance(mi, unreal.MaterialInstanceConstant):
                    continue
                parent = mi.get_editor_property("parent")
                parent_name = parent.get_name().lower() if parent else ""
                prof = profiles.get(base, "")
                if not prof:
                    if "translucent" in parent_name:
                        prof = "translucent"
                    elif "masked" in parent_name:
                        prof = "mask"
                    elif "sky" in parent_name:
                        prof = "sky"
                    else:
                        prof = "pbr"
                rough_tex = _a01_mi_tex(mi, "RoughnessTex")
                rough_name = rough_tex.get_name() if rough_tex else ""
                flat_rough = "LinearWhite" in rough_name
                try:
                    cur_rough = float(unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, "RoughnessScale"))
                except Exception:
                    cur_rough = 0.84
                cat = None
                ch = []
                if "broken" in bl:
                    cat = "broken_roof"
                    _a01_set_tex(mi, "NormalTex", concrete_n, ch)
                    _a01_set_tex(mi, "RoughnessTex", concrete_r, ch)
                    _a01_set_scalar(mi, "RoughnessScale", 0.88 if is_real else 0.94, ch)
                    _a01_set_scalar(mi, "Specular", 0.34 if is_real else 0.30, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.45 if is_real else 1.35, ch)
                    # The broken chunks are mostly seen from their shadowed side in the panorama,
                    # so keep them light warm concrete (not charcoal) to avoid a dead black slab.
                    _a01_set_tint(mi, (1.25, 1.18, 1.08) if is_real else (0.85, 0.80, 0.78), ch)
                    # Backlit rubble faces sit almost fully in shadow under Lumen; a small self-lit
                    # concrete floor keeps them dark grey instead of pure black without lifting sunlit faces.
                    _a01_set_vec(mi, "EmissiveTint", (0.62, 0.58, 0.54) if is_real else (0.46, 0.46, 0.52), ch)
                    _a01_set_scalar(mi, "EmissiveStrength", 0.22 if is_real else 0.14, ch)
                    # The baked broken-building mesh shows its interior faces: backface culling leaves
                    # black holes from this camera. Render it two-sided so the concrete shader covers both sides.
                    try:
                        ov = mi.get_editor_property("base_property_overrides")
                        ov.set_editor_property("override_two_sided", True)
                        ov.set_editor_property("two_sided", True)
                        mi.set_editor_property("base_property_overrides", ov)
                        ch.append("two_sided=True")
                    except Exception as exc:
                        REPORT["warnings"].append("broken two_sided failed: %s" % exc)
                elif "create008" in bl:
                    cat = "brand"
                    _a01_set_scalar(mi, "RoughnessScale", 0.58 if is_real else 0.66, ch)
                    _a01_set_scalar(mi, "OpacityScale", 0.46 if is_real else 0.50, ch)
                    _a01_set_scalar(mi, "EmissiveStrength", 0.20 if is_real else 0.16, ch)
                    _a01_set_tint(mi, (0.84, 0.88, 0.94) if is_real else (0.90, 0.88, 0.84), ch)
                elif prof == "translucent" or "translucent" in parent_name:
                    cat = "translucent_puddle_glass"
                    _a01_set_scalar(mi, "OpacityScale", 0.34 if is_real else 0.46, ch)
                    _a01_set_scalar(mi, "RoughnessScale", 0.10 if is_real else 0.14, ch)
                    _a01_set_scalar(mi, "Specular", 0.84 if is_real else 0.80, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.40 if is_real else 1.25, ch)
                    _a01_set_tint(mi, (0.72, 0.78, 0.84) if is_real else (0.58, 0.60, 0.68), ch)
                elif prof == "proxy" or bl.startswith("worldgridmaterial") or bl.startswith("ditheropacity") or bl.startswith("cyclefloor"):
                    cat = "proxy_surfaces"
                    if bl.startswith("cyclefloor"):
                        if cycle_base:
                            _a01_set_tex(mi, "BaseColorTex", cycle_base, ch)
                        _a01_set_tex(mi, "NormalTex", cycle_n, ch)
                        _a01_set_tex(mi, "RoughnessTex", cycle_r, ch)
                    else:
                        if concrete_base:
                            _a01_set_tex(mi, "BaseColorTex", concrete_base, ch)
                        _a01_set_tex(mi, "NormalTex", concrete_n, ch)
                        _a01_set_tex(mi, "RoughnessTex", concrete_r, ch)
                    _a01_set_scalar(mi, "RoughnessScale", 0.84 if is_real else 0.90, ch)
                    _a01_set_scalar(mi, "Specular", 0.32, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.30 if is_real else 1.20, ch)
                    _a01_set_tint(mi, (0.58, 0.57, 0.55) if is_real else (0.40, 0.39, 0.40), ch)
                elif prof == "board":
                    cat = "board"
                    _a01_set_scalar(mi, "RoughnessScale", 0.58 if is_real else 0.66, ch)
                    _a01_set_scalar(mi, "Specular", 0.45, ch)
                    _a01_set_tint(mi, (0.93, 0.92, 0.90) if is_real else (0.82, 0.78, 0.74), ch)
                elif bl.startswith("gr001_t02"):
                    cat = "road_wet"
                    _a01_set_scalar(mi, "RoughnessScale", 0.60 if is_real else 0.72, ch)
                    _a01_set_scalar(mi, "Specular", 0.48, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.35 if is_real else 1.25, ch)
                elif prof == "terrain" or bl.startswith("gr00") or bl.startswith("ar01_t") or bl.startswith("ar00_wj001"):
                    cat = "terrain"
                    _a01_set_scalar(mi, "RoughnessScale", 0.68 if is_real else 0.78, ch)
                    _a01_set_scalar(mi, "Specular", 0.42, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.36 if is_real else 1.26, ch)
                elif prof == "foliage":
                    cat = "foliage"
                    _a01_set_scalar(mi, "RoughnessScale", 0.66 if is_real else 0.78, ch)
                    _a01_set_scalar(mi, "Specular", 0.30, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.20 if is_real else 1.10, ch)
                elif prof == "mask":
                    cat = "mask"
                    _a01_set_scalar(mi, "RoughnessScale", 0.76 if is_real else 0.86, ch)
                    _a01_set_scalar(mi, "Specular", 0.38, ch)
                    _a01_set_scalar(mi, "NormalStrength", 1.30 if is_real else 1.20, ch)
                elif prof == "pbr":
                    if bl.startswith("ar01_jz004"):
                        cat = "pbr_facade_dominant"
                        _a01_set_scalar(mi, "RoughnessScale", 0.80 if is_real else 0.88, ch)
                        _a01_set_scalar(mi, "Specular", 0.46, ch)
                        _a01_set_scalar(mi, "NormalStrength", 1.36 if is_real else 1.28, ch)
                    elif flat_rough:
                        cat = "pbr_flat_roughness"
                        _a01_set_scalar(mi, "RoughnessScale", 0.78 if is_real else 0.86, ch)
                        _a01_set_scalar(mi, "Specular", 0.42, ch)
                        _a01_set_scalar(mi, "NormalStrength", 1.30 if is_real else 1.22, ch)
                    elif bl.startswith("ar01_wj") or bl.startswith("ar01_jz") or bl.startswith("dc01") or bl.startswith("dc009"):
                        cat = "pbr_dominant"
                        _a01_set_scalar(mi, "RoughnessScale", round(cur_rough * 0.955, 4), ch)
                        _a01_set_scalar(mi, "Specular", 0.46 if is_real else 0.45, ch)
                        if cur_rough > 0:
                            _a01_set_scalar(mi, "NormalStrength", max(1.30 if is_real else 1.22, 1.30 if is_real else 1.22), ch)
                if cat and ch:
                    ok = bool(unreal.EditorAssetLibrary.save_loaded_asset(mi, True))
                    if not ok:
                        saved_all = False
                        REPORT["errors"].append("save tuned MI failed: " + name)
                    changed_total += 1
                    stats[cat] = stats.get(cat, 0) + 1
            except Exception:
                REPORT["errors"].append("tune MI %s: %s" % (name, traceback.format_exc()))
    REPORT["materialTuning"] = {"changed": changed_total, "byCategory": stats, "saved": saved_all and len(REPORT["errors"]) == errors_before,
                                "values": {"realistic": {"puddle_opacity": 0.34, "puddle_rough": 0.10, "puddle_spec": 0.84, "broken_rough": 0.88, "terrain_rough": 0.68, "road_rough": 0.60, "foliage_rough": 0.66, "mask_rough": 0.76, "proxy_rough": 0.84},
                                           "original": {"puddle_opacity": 0.46, "puddle_rough": 0.14, "puddle_spec": 0.80, "broken_rough": 0.94, "terrain_rough": 0.78, "road_rough": 0.72, "foliage_rough": 0.78, "mask_rough": 0.86, "proxy_rough": 0.90}}}
    log("area01 MI tuning changed=%d byCategory=%s saved=%s" % (changed_total, stats, REPORT["materialTuning"]["saved"]))


def fix_weapon_nanite_usage():
    """Weapon MIs log 'missing usage flag Nanite' at runtime; enable the flag on their parents."""
    mel = unreal.MaterialEditingLibrary
    eal = unreal.EditorAssetLibrary
    mi_paths = ["/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst",
                "/Game/CBJQ/Operators/Materials/MI_wp01a_a001a_inst"]
    items = []
    for p in mi_paths:
        mi = unreal.load_asset(p)
        if not mi:
            REPORT["warnings"].append("weapon MI missing: " + p)
            items.append({"mi": p, "ok": False, "error": "missing"})
            continue
        try:
            parent = mi.get_editor_property("parent")
            pname = parent.get_path_name() if parent else ""
            if not parent or not isinstance(parent, unreal.Material):
                REPORT["warnings"].append("weapon MI has no Material parent: " + p)
                items.append({"mi": p, "parent": pname, "ok": False, "error": "no_material_parent"})
                continue
            before = bool(parent.get_editor_property("used_with_nanite"))
            if not before:
                parent.set_editor_property("used_with_nanite", True)
            res = mel.recompile_material(parent)
            saved = bool(eal.save_loaded_asset(parent, True))
            after = bool(parent.get_editor_property("used_with_nanite"))
            items.append({"mi": p, "parent": pname, "before": before, "after": after,
                          "compiled": not (res is False), "saved": saved})
            log("weapon nanite usage %s parent=%s before=%s after=%s saved=%s" % (p, pname, before, after, saved))
        except Exception:
            REPORT["errors"].append("weapon nanite usage failed for %s:\n%s" % (p, traceback.format_exc()))
            items.append({"mi": p, "ok": False, "error": "exception"})
    REPORT["weaponNanite"] = items


def fix_area01_broken_materials():
    """Roof black-face root cause: DSH's approx material for ar01_broken_T01_inst lost the
    original crack/UV detail shader, leaving huge dark destroyed-roof chunks in the hero view.
    In our project copy only, assign the tuned textured broken-roof MI (concrete normal+rough,
    charred tint) of the matching style; source stays read-only."""
    for src, mat_path in (("/Game/Areas/Area01/Maps/Area01_Realistic", "/Game/Areas/Area01/Materials/Realistic/MI_Real_ar01_broken_T01_inst"),
                          ("/Game/Areas/Area01/Maps/Area01_Original", "/Game/Areas/Area01/Materials/Original/MI_Orig_ar01_broken_T01_inst")):
        mat = unreal.load_asset(mat_path)
        if mat is None:
            REPORT["errors"].append("broken roof MI missing: " + mat_path)
        item = {"map": src, "brokenMeshNames": [], "beforeMaterials": [], "replacedSlots": 0,
                "replacedComponents": 0, "fixMaterial": mat_path, "saved": False}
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
    tune_area01_mis()
    fix_weapon_nanite_usage()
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
