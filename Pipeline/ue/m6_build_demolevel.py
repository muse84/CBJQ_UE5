"""Build an editable UE 5.9 DemoLevel_1021 layout slice from the real extracted map actor transforms.

Source map DemoLevel_1021 and Demo_Girl1021 only exist as cooked PAK packages; UE 5.9 cannot open
their Blueprint classes. This script re-uses the real map's PlayerStart, 50 BP_Blindage positions
and NPCSpawnPoints as a gameplay layout on L_M5_DemoLevel_1021 while the GameMode/C++ runs the
DemoLevel_1021 rules from CBJQ/Config/DemoLevel_1021_Slice.json.
"""
import json, math, os, traceback
import unreal

ROOT = os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5")
EVID = os.path.dirname(os.environ.get("CBJQ_PY_REPORT", os.path.join(ROOT, "Evidence", "m6", "demolevel", "report.json")))
os.makedirs(EVID, exist_ok=True)
LAYOUT = os.path.join(ROOT, "Pipeline", "ue", "demolevel_1021_layout.json")
DEST_MAP = "/Game/Maps/L_M5_DemoLevel_1021"
REPORT = {"ok": False, "errors": [], "destMap": DEST_MAP, "sourceLayout": LAYOUT, "counts": {}}


def save_report():
    with open(os.path.join(EVID, "map_build.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=2, ensure_ascii=False)


def log(msg):
    unreal.log("CBJQ_M6_DEMO " + str(msg))


def yaw_from_quat(q):
    if not q or len(q) < 4:
        return 0.0
    x, y, z, w = q[:4]
    return math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))


def setup_mesh_actor(actor, mesh, loc, scale, tags=None, collision="BlockAll"):
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    if comp is None:
        REPORT["errors"].append("no StaticMeshComponent on spawned actor")
        return
    comp.set_static_mesh(mesh)
    actor.set_actor_location(unreal.Vector(*loc), False, False)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    comp.set_collision_profile_name(collision)
    if tags:
        actor.set_editor_property("tags", tags)


def build():
    layout = json.load(open(LAYOUT, encoding="utf-8"))
    actors = layout.get("actors", [])
    players = [a for a in actors if a.get("type") == "PlayerStart"]
    if not players:
        raise RuntimeError("no PlayerStart in DemoLevel layout")
    ps = players[0]
    origin = ps["p"]
    spawn_points = [a for a in actors if a.get("type") == "NPCSpawnPoint"]
    blindages = [a for a in actors if a.get("type") == "BP_Blindage_C"]

    unreal.EditorLevelLibrary.load_level("/Game/Maps/L_M5_Mission")
    world = unreal.EditorLevelLibrary.get_editor_world()
    keep_keys = ("Light", "Sky", "Fog", "PostProcess", "WorldSettings", "SkyAtmosphere")
    deleted = 0
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        try:
            if any(k in a.get_class().get_name() for k in keep_keys):
                continue
            unreal.EditorLevelLibrary.destroy_actor(a)
            deleted += 1
        except Exception:
            pass

    cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    ground_mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    floor_top = 0.0
    floor_center = (4600.0, 17000.0, floor_top - 50.0)
    fl = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*floor_center), unreal.Rotator(0, 0, 0))
    setup_mesh_actor(fl, cube, floor_center, (135.0, 112.0, 1.0), ["CBJQFloor"])
    if ground_mat:
        fl.get_component_by_class(unreal.StaticMeshComponent).set_material(0, ground_mat)

    cover_count = 0
    for b in blindages:
        p = b.get("p")
        loc = (p[0], p[1], floor_top + 55.0)
        c = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, yaw_from_quat(b.get("q"))))
        setup_mesh_actor(c, cube, loc, (1.8, 0.45, 1.1), ["CBJQCover"])
        if ground_mat:
            c.get_component_by_class(unreal.StaticMeshComponent).set_material(0, ground_mat)
        cover_count += 1

    ps_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PlayerStart,
        unreal.Vector(origin[0], origin[1], origin[2]),
        unreal.Rotator(0, 0, yaw_from_quat(ps.get("q"))))
    nav = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.NavMeshBoundsVolume,
        unreal.Vector(floor_center[0], floor_center[1], floor_top + 250.0),
        unreal.Rotator(0, 0, 0))
    nav.set_actor_scale3d(unreal.Vector(150.0, 125.0, 25.0))

    gm_class = unreal.load_class(None, "/Script/CBJQ.CBJQMissionGameMode")
    world.get_world_settings().set_editor_property("default_game_mode", gm_class)

    # Replace any engine fallback material left on retained environment actors.
    fixed = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        for comp in a.get_components_by_class(unreal.MeshComponent):
            try:
                for i in range(comp.get_num_materials()):
                    mat = comp.get_material(i)
                    mname = mat.get_name() if mat else ""
                    if mat is None or any(k in mname for k in ("WorldGridMaterial", "DefaultMaterial", "MI_Fallback")):
                        if ground_mat:
                            comp.set_material(i, ground_mat)
                            fixed += 1
            except Exception:
                pass

    saved = False
    try:
        saved = bool(unreal.EditorLoadingAndSavingUtils.save_map(world, DEST_MAP))
    except Exception as e:
        REPORT["errors"].append("save_map: %s" % e)

    REPORT["counts"] = {
        "layoutActors": len(actors),
        "deletedFromBaseMap": deleted,
        "blindageCovers": cover_count,
        "npcSpawnPoints": len(spawn_points),
        "fixedFallbackSlots": fixed,
    }
    REPORT["origin"] = origin
    REPORT["playerStart"] = [origin[0], origin[1], origin[2]]
    REPORT["spawnPoints"] = [a["p"] for a in spawn_points]
    REPORT["saved"] = saved
    REPORT["ok"] = saved and len(REPORT["errors"]) == 0 and cover_count > 0 and len(spawn_points) > 0


try:
    build()
except Exception:
    REPORT["errors"].append(traceback.format_exc())
finally:
    save_report()
    unreal.SystemLibrary.quit_editor()
