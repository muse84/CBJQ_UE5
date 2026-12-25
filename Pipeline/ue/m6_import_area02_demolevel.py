"""Import the extracted area02 static geometry slice and rebuild L_M5_DemoLevel_1021.

Inputs (read-only evidence under Evidence/m6/area02_work):
  - glb/*.glb: one untextured GLB per unique area02 mesh (SBGEO001 positions/indices only)
  - manifest.json: mesh list + decomposed instance transforms from GeoExtract area02_world.sbgeo
The real DemoLevel_1021 layout (PlayerStart, 50 BP_Blindage_C cover positions, 12 NPCSpawnPoints)
is still loaded from Pipeline/ue/demolevel_1021_layout.json. Imported environment geometry is
visual-only (NoCollision); the safety floor and 50 CBJQCover cubes remain the gameplay collision.
"""
import json
import math
import os
import time
import traceback

import unreal

ROOT = os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5")
REPORT_PATH = os.environ.get("CBJQ_PY_REPORT", os.path.join(ROOT, "Evidence", "m6", "demolevel_area02", "map_build.json"))
EVID = os.path.dirname(REPORT_PATH)
os.makedirs(EVID, exist_ok=True)
MANIFEST = os.environ.get("CBJQ_AREA02_MANIFEST", os.path.join(ROOT, "Evidence", "m6", "area02_work", "manifest.json"))
LAYOUT = os.path.join(ROOT, "Pipeline", "ue", "demolevel_1021_layout.json")
DEST_MAP = "/Game/Maps/L_M5_DemoLevel_1021"
MESH_DEST = "/Game/CBJQ/Areas/Area02/Meshes"
MAT_DEST = "/Game/CBJQ/Areas/Area02/Materials"
REPORT = {"ok": False, "errors": [], "warnings": [], "counts": {}, "materials": [], "elapsedSec": 0}
T0 = time.time()


def log(msg):
    unreal.log("CBJQ_AREA02_DEMO " + str(msg))


def save_report():
    REPORT["elapsedSec"] = round(time.time() - T0, 2)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=2, ensure_ascii=False)


def yaw_from_quat(q):
    if not q or len(q) < 4:
        return 0.0
    x, y, z, w = q[:4]
    return math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))


def ensure_material(name, color, roughness=0.85):
    eal = unreal.EditorAssetLibrary
    path = MAT_DEST + "/" + name
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    at = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary
    mat = at.create_asset(name, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    if not mat:
        return None
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -320, 0)
    c.set_editor_property("constant", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 160)
    r.set_editor_property("r", roughness)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, False)
    return mat


def import_meshes(manifest):
    at = unreal.AssetToolsHelpers.get_asset_tools()
    meshes = manifest["meshes"]
    BATCH = 16
    imported = 0
    for bi in range(0, len(meshes), BATCH):
        batch = meshes[bi:bi + BATCH]
        tasks = []
        for m in batch:
            task = unreal.AssetImportTask()
            task.filename = os.path.abspath(m["glb"])
            task.destination_path = MESH_DEST
            task.destination_name = "SM_" + m["name"]
            task.automated = True
            task.replace_existing = True
            task.replace_existing_settings = True
            task.save = True
            tasks.append(task)
        try:
            at.import_asset_tasks(tasks)
        except Exception:
            REPORT["errors"].append("import batch %d: %s" % (bi, traceback.format_exc()))
            continue
        imported += len(batch)
        if bi % 80 == 0:
            log("import progress %d/%d elapsed %.1f" % (min(bi + BATCH, len(meshes)), len(meshes), time.time() - T0))
            save_report()
    return imported


def find_mesh_asset(name):
    cands = [
        MESH_DEST + "/%s/StaticMeshes/SM_%s" % (name, name),
        MESH_DEST + "/%s/StaticMeshes/SM_%s.%s" % (name, name, name),
        MESH_DEST + "/SM_%s" % name,
    ]
    for p in cands:
        sm = unreal.load_asset(p)
        if sm:
            return sm
    return None


def setup_cube_actor(actor, mesh, loc, scale, tags=None, collision="BlockAll"):
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    if comp is None:
        REPORT["errors"].append("no StaticMeshComponent on cover actor")
        return
    comp.set_static_mesh(mesh)
    actor.set_actor_location(unreal.Vector(*loc), False, False)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    comp.set_collision_profile_name(collision)
    if tags:
        actor.set_editor_property("tags", tags)


def build(manifest):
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

    mats = {
        "ground": ensure_material("M_Area02_Ground", (0.24, 0.22, 0.19), 0.92),
        "building": ensure_material("M_Area02_Building", (0.40, 0.41, 0.43), 0.78),
        "prop": ensure_material("M_Area02_Prop", (0.17, 0.18, 0.20), 0.85),
        "other": ensure_material("M_Area02_Other", (0.30, 0.31, 0.32), 0.88),
    }
    for k, v in mats.items():
        REPORT["materials"].append({"key": k, "ok": bool(v)})

    cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    ground_mat = unreal.load_asset("/Game/CBJQ/Generated/Materials/M_CBJQ_WorldOpaque")
    floor_top = -5.0
    floor_center = (4600.0, 17000.0, floor_top - 50.0)
    fl = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*floor_center), unreal.Rotator(0, 0, 0))
    setup_cube_actor(fl, cube, floor_center, (135.0, 112.0, 1.0), ["CBJQFloor"])
    if ground_mat:
        fl.get_component_by_class(unreal.StaticMeshComponent).set_material(0, ground_mat)

    cover_count = 0
    for b in blindages:
        p = b.get("p")
        loc = (p[0], p[1], floor_top + 55.0)
        c = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, yaw_from_quat(b.get("q"))))
        setup_cube_actor(c, cube, loc, (1.8, 0.45, 1.1), ["CBJQCover"])
        if ground_mat:
            c.get_component_by_class(unreal.StaticMeshComponent).set_material(0, ground_mat)
        cover_count += 1

    sea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    subsys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    made = 0
    inst_total = 0
    missing = []
    for mi, m in enumerate(manifest["meshes"]):
        name = m["name"]
        try:
            sm = find_mesh_asset(name)
            if not sm:
                missing.append(name)
                continue
            act = sea.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
            act.set_actor_label("ISM_" + name)
            act.set_folder_path("DemoLevel_1021/Area02")
            handles = subsys.k2_gather_subobject_data_for_instance(act)
            params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.InstancedStaticMeshComponent, blueprint_context=None)
            subsys.add_new_subobject(params)
            comps = act.get_components_by_class(unreal.InstancedStaticMeshComponent)
            if not comps:
                raise RuntimeError("no ISM component")
            comp = comps[0]
            comp.set_static_mesh(sm)
            key = "other"
            if "db" in name:
                key = "ground"
            elif "jz" in name:
                key = "building"
            elif "wj" in name:
                key = "prop"
            mat = mats.get(key) or ground_mat
            if mat:
                comp.set_material(0, mat)
            comp.set_collision_profile_name("NoCollision")
            ts = []
            for row in m["instances"]:
                t = row["transform"]
                ts.append(unreal.Transform(
                    location=unreal.Vector(t[0], t[1], t[2]),
                    rotation=unreal.Quat(x=t[3], y=t[4], z=t[5], w=t[6]).rotator(),
                    scale=unreal.Vector(t[7], t[8], t[9])))
            if ts:
                comp.add_instances(ts, False)
            made += 1
            inst_total += len(ts)
            if made % 40 == 0:
                log("ISM progress %d/%d instances %d elapsed %.1f" % (made, len(manifest["meshes"]), inst_total, time.time() - T0))
                save_report()
        except Exception as e:
            REPORT["errors"].append("ISM %s: %s" % (name, e))
            if len(REPORT["errors"]) < 5:
                log(traceback.format_exc())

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
        "area02MeshesImported": len(manifest["meshes"]),
        "area02IsmActors": made,
        "area02Instances": inst_total,
        "missingMeshAssets": len(missing),
        "fixedFallbackSlots": fixed,
    }
    REPORT["missingMeshes"] = missing[:30]
    REPORT["origin"] = origin
    REPORT["playerStart"] = [origin[0], origin[1], origin[2]]
    REPORT["spawnPoints"] = [a["p"] for a in spawn_points]
    REPORT["saved"] = saved
    REPORT["ok"] = (saved and len(REPORT["errors"]) == 0 and cover_count > 0 and len(spawn_points) > 0
                    and made > 0 and inst_total > 0)


try:
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    import_meshes(manifest)
    build(manifest)
except Exception:
    REPORT["errors"].append(traceback.format_exc())
finally:
    save_report()
    unreal.SystemLibrary.quit_editor()
