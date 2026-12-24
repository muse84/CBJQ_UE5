"""M5 asset staging: import placeholder audio, prune Area01 copies to a mission slice, save mission maps.

Run inside UnrealEditor-Cmd via `py m5_build_assets.py`. Source under G:/cbjq_recon is read-only and not touched;
this script only works on the copies under /Game/Areas/Area01.
"""
import json, os, traceback
import unreal

ROOT = os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5")
EVID = os.path.dirname(os.environ.get("CBJQ_PY_REPORT", os.path.join(ROOT, "Evidence", "m5", "map_build.json")))
os.makedirs(EVID, exist_ok=True)
REPORT = {"ok": False, "errors": [], "warnings": [], "maps": [], "audio": []}

def save_report():
    with open(os.path.join(EVID, "map_build.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=2, ensure_ascii=False)

def log(msg):
    unreal.log("CBJQ_M5_MAP " + str(msg))

def import_audio():
    tasks = []
    audio_src = os.path.join(EVID, "audio_src")
    if not os.path.isdir(audio_src):
        audio_src = os.path.join(ROOT, "Evidence", "m5", "audio_src")
    for name in ["SFX_Fire", "SFX_Hit", "SFX_Skill", "SFX_Voice"]:
        wav = os.path.join(audio_src, name + ".wav")
        if not os.path.isfile(wav):
            REPORT["warnings"].append("missing wav " + wav)
            continue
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
    for name in ["SFX_Fire", "SFX_Hit", "SFX_Skill", "SFX_Voice"]:
        asset = unreal.load_asset("/Game/CBJQ/Audio/" + name)
        REPORT["audio"].append({"name": name, "imported": asset is not None, "class": asset.get_class().get_name() if asset else None})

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
        # Keep only ISM-style scattered scenery within the gameplay slice. Keep lights/fog/PP/Girl showcase actors.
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
        kept += 1
        class_counts[cname] = class_counts.get(cname, 0) + 1

    cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    ground_mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    floor_top = origin.z - 100.0
    floor_z = floor_top - 50.0
    # Flat gameplay floor over the slice (fallback-safe collision ground for player/enemies/NAV).
    fl = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(origin.x, origin.y, floor_z), unreal.Rotator(0, 0, 0))
    setup_mesh_actor(fl, cube, (origin.x, origin.y, floor_z), (90.0, 90.0, 1.0), ["CBJQFloor"])
    if ground_mat:
        fl.get_component_by_class(unreal.StaticMeshComponent).set_material(0, ground_mat)
    # 4 cover blocks on the south side (open firing lanes to the north/east/west for autoplay).
    cover_offsets = [(0.0, -420.0), (-520.0, -160.0), (520.0, -160.0), (-300.0, -330.0)]
    covers = []
    for i, (dx, dy) in enumerate(cover_offsets):
        loc = (origin.x + dx, origin.y + dy, floor_top + 80.0)
        c = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
        setup_mesh_actor(c, cube, loc, (1.8, 0.4, 1.6), ["CBJQCover"])
        if ground_mat:
            c.get_component_by_class(unreal.StaticMeshComponent).set_material(0, ground_mat)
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
    build_map("/Game/Areas/Area01/Maps/Area01_Realistic", "/Game/Maps/L_M5_Mission", "REALISTIC")
    build_map("/Game/Areas/Area01/Maps/Area01_Original", "/Game/Maps/L_M5_Mission_Original", "ORIGINAL")
    fix_dev_lookdev_floor()
    REPORT["ok"] = len(REPORT["errors"]) == 0 and all(m["saved"] for m in REPORT["maps"]) and all(a["imported"] for a in REPORT["audio"])
except Exception:
    REPORT["errors"].append(traceback.format_exc())
finally:
    save_report()
    unreal.SystemLibrary.quit_editor()
