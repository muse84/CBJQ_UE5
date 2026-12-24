import json
from pathlib import Path

path = Path(r"G:\CBJQ_UE5\CBJQ\Content\CBJQ\Config\three_operator_skills.json")
data = json.loads(path.read_text(encoding="utf-8"))
known = {"1001101": 0.9667, "1001301": 4.2333, "1001401": 0.7808}
for row in data["skills"]:
    sid = row["id"]
    if sid in known:
        row["montageLength"] = known[sid]
        row["montageLengthProvenance"] = (
            "Verified from combat_config_probe REPORT/CDO: real AM montage play length "
            "(girl001 skill01=0.9667s skill03=4.2333s skill04=0.7808s)"
        )
    else:
        row["montageLengthProvenance"] = (
            "Placeholder: real montage length not extracted; C++ uses GetCastLockDuration fallback"
        )
    row.setdefault(
        "montageBindingNote",
        "SkillInfo montage path is preserved; real UE AnimMontage asset is not imported, "
        "C++ scheduler uses MontageLength/SkillInfo timeline",
    )
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated", path)
