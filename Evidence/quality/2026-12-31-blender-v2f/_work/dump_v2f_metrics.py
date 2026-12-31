# -*- coding: utf-8 -*-
import io
import json
import os

EV = r"G:\CBJQ_UE5\Evidence\quality\2026-12-31-blender-v2f"
m = json.load(io.open(os.path.join(EV, "metrics.json"), encoding="utf-8"))
lines = []
for shot, rec in m["shots"].items():
    fa, fb = rec["full"]["A"], rec["full"]["B"]
    lines.append(f"SHOT {shot} A bytes {rec['A']['bytes']} B bytes {rec['B']['bytes']} full_diff {json.dumps(rec['full']['diff'])}")
    lines.append(f"  full A luma {fa['mean_luma']} std {fa['luma_std']} p05 {fa['luma_p05']} p95 {fa['luma_p95']} sat {fa['mean_sat']} ge250 {fa['luma_ge250_pct']} | B luma {fb['mean_luma']} std {fb['luma_std']} p05 {fb['luma_p05']} p95 {fb['luma_p95']} sat {fb['mean_sat']} ge250 {fb['luma_ge250_pct']} | delta {json.dumps(rec['full']['delta'])}")
    for name, r in rec["rois"].items():
        A, B, d, hr = r["A"], r["B"], r["delta"], r["hf_ratio_B_over_A"]
        lines.append(f"  ROI {name}: box {r['box']}")
        lines.append(f"    A luma {A['mean_luma']} std {A['luma_std']} p05 {A['luma_p05']} p95 {A['luma_p95']} sat {A['mean_sat']} ge250 {A['luma_ge250_pct']} rgb {A['mean_rgb']}")
        lines.append(f"    B luma {B['mean_luma']} std {B['luma_std']} p05 {B['luma_p05']} p95 {B['luma_p95']} sat {B['mean_sat']} ge250 {B['luma_ge250_pct']} rgb {B['mean_rgb']}")
        lines.append(f"    delta {json.dumps(d)}")
        lines.append(f"    hf A {json.dumps(A['hf'])} B {json.dumps(B['hf'])} ratio {json.dumps(hr)}")
        lines.append(f"    diff {json.dumps(r['diff'])}")
lines.append("REF " + json.dumps(m["reference_check"], ensure_ascii=False))
lines.append("BOARDS " + json.dumps(m["boards"], ensure_ascii=False))
lines.append("COND " + json.dumps(m.get("condition_check"), ensure_ascii=False))
for v in ("A", "B"):
    l = m["render_logs"][v]
    lines.append(f"LOG {v} sec {l['render_seconds']} total {l['total_seconds']} outputs " + json.dumps({k: (o['bytes'], o['resolution'], o['samples'], o['frame'], o['render_seconds']) for k, o in l["outputs"].items()}))
txt = "\n".join(lines)
io.open(os.path.join(EV, "_work", "metrics_dump.txt"), "w", encoding="utf-8").write(txt)
print(txt)
