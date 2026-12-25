"""Full editor-side material audit for every M6 map (including hidden actors)."""
import json
import os
import traceback

import unreal

ROOT = os.environ.get("CBJQ_WORK_ROOT", r"G:\CBJQ_UE5")
REPORT_PATH = os.environ.get("CBJQ_PY_REPORT", os.path.join(ROOT, "Evidence", "m6", "full_audit", "audit.json"))
MAPS = [
    "/Game/Maps/L_M5_Mission",
    "/Game/Maps/L_M5_Mission_Original",
    "/Game/Maps/L_Dev_Lookdev",
    "/Game/Maps/L_M5_DemoLevel_1021",
]
BAD_NAMES = ("DefaultMaterial", "WorldGridMaterial", "MI_Fallback")
REPORT = {
    "ok": False,
    "errors": [],
    "maps": [],
    "actorsTotal": 0,
    "meshActorsTotal": 0,
    "hiddenMeshActorsTotal": 0,
    "componentsChecked": 0,
    "materialSlotsChecked": 0,
    "instanceSlotsChecked": 0,
    "materialUniqueCount": 0,
    "materialFallbackCount": 0,
    "fallbackDetails": [],
}


def save_report():
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=2, ensure_ascii=False)


def is_fallback(mat):
    if mat is None:
        return True, "<null>"
    try:
        name = mat.get_name()
    except Exception:
        name = ""
    try:
        path = mat.get_path_name()
    except Exception:
        path = ""
    if any(bad in name for bad in BAD_NAMES):
        return True, f"name:{name}"
    if "/Engine/EngineMaterials/" in path or "/Engine/EngineDebugMaterials/" in path:
        return True, f"engine:{path}"
    return False, ""


def mesh_components(actor):
    found = []
    seen = set()
    classes = []
    for attr in ("MeshComponent", "StaticMeshComponent", "InstancedStaticMeshComponent", "SkeletalMeshComponent"):
        cls = getattr(unreal, attr, None)
        if cls is not None:
            classes.append(cls)
    for cls in classes:
        try:
            comps = actor.get_components_by_class(cls)
        except Exception:
            continue
        for comp in comps or []:
            try:
                key = comp.get_path_name()
            except Exception:
                key = str(id(comp))
            if key in seen:
                continue
            seen.add(key)
            found.append(comp)
    return found


def audit_map(map_path):
    entry = {
        "map": map_path,
        "loaded": False,
        "worldPath": None,
        "actorsTotal": 0,
        "meshActorCount": 0,
        "hiddenMeshActorCount": 0,
        "componentsChecked": 0,
        "materialSlotsChecked": 0,
        "instanceSlotsChecked": 0,
        "materialUniqueCount": 0,
        "materialFallbackCount": 0,
        "fallbackInstanceCount": 0,
        "uniqueMaterials": [],
        "fallbackDetails": [],
    }
    try:
        loaded = unreal.EditorLevelLibrary.load_level(map_path)
        world = unreal.EditorLevelLibrary.get_editor_world()
        entry["loaded"] = bool(loaded) and world is not None
        if world is not None:
            try:
                entry["worldPath"] = world.get_path_name()
            except Exception:
                entry["worldPath"] = str(world)
        if not entry["loaded"]:
            REPORT["errors"].append(f"failed to load map {map_path}")
            return entry
        actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
        entry["actorsTotal"] = len(actors)
        unique = set()
        for actor in actors:
            try:
                if actor is None or actor.is_actor_being_destroyed():
                    continue
            except Exception:
                pass
            comps = mesh_components(actor)
            if not comps:
                continue
            entry["meshActorCount"] += 1
            hidden = False
            try:
                hidden = bool(actor.get_editor_property("hidden"))
            except Exception:
                hidden = False
            if hidden:
                entry["hiddenMeshActorCount"] += 1
            for comp in comps:
                try:
                    n = int(comp.get_num_materials())
                except Exception:
                    n = 0
                entry["componentsChecked"] += 1
                instances = 1
                try:
                    if isinstance(comp, unreal.InstancedStaticMeshComponent):
                        instances = max(1, int(comp.get_instance_count()))
                except Exception:
                    instances = 1
                for i in range(n):
                    mat = None
                    try:
                        mat = comp.get_material(i)
                    except Exception:
                        mat = None
                    entry["materialSlotsChecked"] += 1
                    entry["instanceSlotsChecked"] += instances
                    if mat is not None:
                        try:
                            unique.add(mat.get_path_name())
                        except Exception:
                            pass
                    bad, reason = is_fallback(mat)
                    if bad:
                        entry["materialFallbackCount"] += 1
                        entry["fallbackInstanceCount"] += instances
                        if len(entry["fallbackDetails"]) < 50:
                            try:
                                actor_label = actor.get_actor_label()
                            except Exception:
                                actor_label = "<unknown>"
                            mat_path = None
                            if mat is not None:
                                try:
                                    mat_path = mat.get_path_name()
                                except Exception:
                                    mat_path = None
                            entry["fallbackDetails"].append({
                                "actor": actor_label,
                                "actorClass": actor.get_class().get_name(),
                                "component": comp.get_name(),
                                "slot": i,
                                "instances": instances,
                                "reason": reason,
                                "material": mat_path,
                            })
        entry["materialUniqueCount"] = len(unique)
        entry["uniqueMaterials"] = sorted(unique)
        REPORT["maps"].append(entry)
        REPORT["actorsTotal"] += entry["actorsTotal"]
        REPORT["meshActorsTotal"] += entry["meshActorCount"]
        REPORT["hiddenMeshActorsTotal"] += entry["hiddenMeshActorCount"]
        REPORT["componentsChecked"] += entry["componentsChecked"]
        REPORT["materialSlotsChecked"] += entry["materialSlotsChecked"]
        REPORT["instanceSlotsChecked"] += entry["instanceSlotsChecked"]
        REPORT["materialFallbackCount"] += entry["materialFallbackCount"]
        if len(REPORT["fallbackDetails"]) < 80:
            remaining = 80 - len(REPORT["fallbackDetails"])
            for d in entry["fallbackDetails"][:remaining]:
                d = dict(d)
                d["map"] = map_path
                REPORT["fallbackDetails"].append(d)
    except Exception as exc:
        REPORT["errors"].append(f"audit_map {map_path}: {exc}\n{traceback.format_exc()}")
    return entry


try:
    for mp in MAPS:
        audit_map(mp)
    all_unique = set()
    for entry in REPORT["maps"]:
        all_unique.update(entry.get("uniqueMaterials", []))
    REPORT["materialUniqueCount"] = len(all_unique)
    REPORT["ok"] = (
        not REPORT["errors"]
        and len(REPORT["maps"]) == len(MAPS)
        and all(m.get("loaded") for m in REPORT["maps"])
        and REPORT["materialSlotsChecked"] > 0
        and REPORT["materialFallbackCount"] == 0
    )
except Exception as exc:
    REPORT["errors"].append(f"top-level: {exc}\n{traceback.format_exc()}")
finally:
    save_report()
    unreal.SystemLibrary.quit_editor()
