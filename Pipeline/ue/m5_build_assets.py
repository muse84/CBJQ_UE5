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
          "skillIcons": [], "enemyMaterials": [], "enemyModels": [], "roofBlack": {"maps": []}}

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
    player_starts = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    if player_starts:
        origin = player_starts[0].get_actor_location()
    # Destroy old game-mode related pawns/starts so only our M5 spawn point remains.
    for a in player_starts:
        unreal.EditorLevelLibrary.destroy_actor(a)

    kept = deleted = 0
    showcase_removed = 0
    showcase_names = []
    class_counts = {}
    ism_total = 0
    ism_kept = 0
    actor_seq = 0
    for a in actors:
        actor_seq += 1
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
        # Keep only ISM-style scattered scenery within the gameplay slice. Keep lights/fog/PP.
        try:
            ism_comps = a.get_components_by_class(unreal.InstancedStaticMeshComponent)
        except Exception:
            ism_comps = []
        if "InstancedStaticMesh" in cname or len(ism_comps) > 0:
            ism_total += 1
            near = False
            sampled = False
            min_d = 1e9
            for comp in ism_comps:
                try:
                    cnt = comp.get_instance_count()
                    step = max(1, cnt // 24)
                    for idx in range(0, cnt, step):
                        try:
                            tr = comp.get_instance_transform(idx, True)
                            p = tr.translation
                            sampled = True
                            d = ((p.x - origin.x) ** 2 + (p.y - origin.y) ** 2) ** 0.5
                            if d < min_d:
                                min_d = d
                        except Exception:
                            break
                except Exception:
                    pass
            # Keep a representative scenery ring as backdrop, but clear a 18m combat arena
            # so walls/props do not block the player's firing lane or trap enemies.
            if not sampled:
                near = (actor_seq % 25 == 0) and (actor_seq % 25 != 0)  # fallback keeps none
            else:
                near = (min_d >= 1800.0 and min_d <= radius)
            if not near:
                unreal.EditorLevelLibrary.destroy_actor(a)
                deleted += 1
                continue
            ism_kept += 1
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

    cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    ground_mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    style_prefix = "Real" if lighting_name == "REALISTIC" else "Orig"
    mat_dir = "/Game/Areas/Area01/Materials/%s/" % ("Realistic" if lighting_name == "REALISTIC" else "Original")

    def area01_mesh(folder, asset):
        return unreal.load_asset("/Game/Areas/Area01/Meshes/%s/StaticMeshes/%s.%s" % (folder, asset, asset))

    floor_mesh = area01_mesh("dc005_07_sm", "SM_dc005_07_sm")
    floor_mat = unreal.load_asset(mat_dir + "MI_%s_dc005_t01_inst" % style_prefix)
    cover_mesh = area01_mesh("ar01_wj010_08_sm", "SM_ar01_wj010_08_sm")
    cover_mat = unreal.load_asset(mat_dir + "MI_%s_ar01_wj010_t03_inst" % style_prefix)
    if floor_mesh is None:
        REPORT["errors"].append("floor mesh missing for " + dst_map)
    if floor_mat is None:
        REPORT["errors"].append("floor material missing for " + dst_map)
    if cover_mesh is None:
        REPORT["errors"].append("cover mesh missing for " + dst_map)
    if cover_mat is None:
        REPORT["errors"].append("cover material missing for " + dst_map)

    floor_top = origin.z - 100.0
    floor_z = floor_top - 50.0
    # Invisible collision slab (fallback-safe ground for player/enemies/Nav); visual floor is real Area01 geometry below.
    fl = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(origin.x, origin.y, floor_z), unreal.Rotator(0, 0, 0))
    setup_mesh_actor(fl, cube, (origin.x, origin.y, floor_z), (90.0, 90.0, 1.0), ["CBJQFloor"])
    fl.set_actor_hidden_in_game(True)
    set_all_materials(fl, floor_mat if floor_mat is not None else ground_mat)
    # Real ground tiles (Area01 SM_dc005_07_sm, 35.3m x 18.2m each) cover the 90m x 90m arena.
    floor_tiles = 0
    if floor_mesh is not None:
        gy_off = 2360.0
        for dy in (-gy_off, gy_off):
            loc = (origin.x, origin.y + dy, floor_top + 0.15)
            g = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            setup_mesh_actor(g, floor_mesh, loc, (2.6, 2.6, 1.0), ["CBJQFloorVisual"], collision="NoCollision")
            set_all_materials(g, floor_mat)
            floor_tiles += 1
    # 4 real cover props on the south side (open firing lanes to the north/east/west for autoplay).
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
    ps = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(origin.x, origin.y, floor_top + 92.0 + 8.0), unreal.Rotator(0, -90.0, 0))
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
        "covers": len(covers), "playerStart": bool(ps), "navVolume": bool(nav),
        "showcaseRemoved": showcase_removed, "showcaseRemovedActors": showcase_names,
        "floorVisualMesh": "SM_dc005_07_sm" if floor_mesh is not None else None,
        "floorVisualMaterial": floor_mat.get_path_name() if floor_mat is not None else None,
        "floorVisualTiles": floor_tiles,
        "coverMesh": "SM_ar01_wj010_08_sm" if cover_mesh is not None else None,
        "coverMaterial": cover_mat.get_path_name() if cover_mat is not None else None,
        "fixedFallbackMaterialSlots": fixed_fallbacks,
        "saved": ok_save, "gameMode": gm_class.get_path_name() if gm_class else None,
    })
    log("built %s kept=%d deleted=%d saved=%s" % (dst_map, kept, deleted, ok_save))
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
    fix_area01_broken_materials()
    build_map("/Game/Areas/Area01/Maps/Area01_Realistic", "/Game/Maps/L_M5_Mission", "REALISTIC")
    build_map("/Game/Areas/Area01/Maps/Area01_Original", "/Game/Maps/L_M5_Mission_Original", "ORIGINAL")
    fix_dev_lookdev_floor()
    REPORT["ok"] = (len(REPORT["errors"]) == 0 and all(m["saved"] for m in REPORT["maps"])
                    and all(a["imported"] for a in REPORT["audio"])
                    and all(p["imported"] for p in REPORT["portraits"])
                    and all(e.get("saved") for e in REPORT["enemyMaterials"]))
except Exception:
    REPORT["errors"].append(traceback.format_exc())
finally:
    save_report()
    unreal.SystemLibrary.quit_editor()
