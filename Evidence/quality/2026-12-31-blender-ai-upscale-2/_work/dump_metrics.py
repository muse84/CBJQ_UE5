# -*- coding: utf-8 -*-
import io
import json
import os

EV = r"G:\CBJQ_UE5\Evidence\quality\2026-12-31-blender-ai-upscale-2"
m = json.load(io.open(os.path.join(EV, "metrics.json"), encoding="utf-8"))
out = []
out.append("COND " + json.dumps(m["condition_check"], ensure_ascii=False))
for v in ("A", "B"):
    l = m["render_logs"][v]
    outs = {k: (o["bytes"], o["resolution"], o["samples"], o["frame"]) for k, o in l["outputs"].items()}
    out.append(f"LOG {v} sec {l['render_seconds']} total {l['total_seconds']} outputs {outs}")
for shot, rec in m["shots"].items():
    out.append(f"SHOT {shot} A bytes {rec['A']['bytes']} B bytes {rec['B']['bytes']} full_diff {json.dumps(rec['full']['diff'])}")
    fa, fb = rec["full"]["A"], rec["full"]["B"]
    out.append(f"  full A luma {fa['mean_luma']} std {fa['luma_std']} sat {fa['mean_sat']} ge250 {fa['luma_ge250_pct']} | B luma {fb['mean_luma']} std {fb['luma_std']} sat {fb['mean_sat']} ge250 {fb['luma_ge250_pct']} | delta {json.dumps(rec['full']['delta'])}")
    for name, r in rec["rois"].items():
        A, B, d, hr = r["A"], r["B"], r["delta"], r["hf_ratio_B_over_A"]
        out.append(f"  ROI {name}: box {r['box']}")
        out.append(f"    A luma {A['mean_luma']} std {A['luma_std']} p05 {A['luma_p05']} p95 {A['luma_p95']} sat {A['mean_sat']} ge250 {A['luma_ge250_pct']} rgb {A['mean_rgb']}")
        out.append(f"    B luma {B['mean_luma']} std {B['luma_std']} p05 {B['luma_p05']} p95 {B['luma_p95']} sat {B['mean_sat']} ge250 {B['luma_ge250_pct']} rgb {B['mean_rgb']}")
        out.append(f"    delta {json.dumps(d)}")
        out.append(f"    hf A {json.dumps(A['hf'])} B {json.dumps(B['hf'])} ratio {json.dumps(hr)}")
        out.append(f"    diff {json.dumps(r['diff'])}")
out.append("BOARDS " + json.dumps(m["boards"], ensure_ascii=False))
out.append("REF " + json.dumps(m["reference_check"], ensure_ascii=False))
txt = "\n".join(out)
io.open(os.path.join(EV, "_work", "metrics_dump.txt"), "w", encoding="utf-8").write(txt)
print(txt)

