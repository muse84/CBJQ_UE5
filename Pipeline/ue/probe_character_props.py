import json
import os
import unreal


def main():
    out = {}
    for cname in ("CBJQOperativeCharacter", "CBJQTeamSubsystem", "CBJQTrainingTarget"):
        cls = getattr(unreal, cname, None)
        if not cls:
            out[cname] = "missing"
            continue
        names = [n for n in dir(cls) if any(k in n.lower() for k in (
            "cover", "fire", "skill", "ammo", "aim", "timeline", "hit", "ownership", "weapon"))]
        out[cname] = sorted(names)
    out["SkillSlotKind"] = [n for n in dir(unreal.CBJQSkillSlotKind) if not n.startswith("_")]
    payload = {"ok": True, "errors": [], "names": out}
    path = os.environ.get("CBJQ_PY_REPORT") or r"G:\CBJQ_UE5\Evidence\character_props_probe.json"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


main()
