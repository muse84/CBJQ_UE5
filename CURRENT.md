# 当前任务（CURRENT）

> 每轮只写一个主要目标；完成后更新或清空。更新于 2026-12-31。

## 状态：Round 02「空间与接触」完成（保留 B 候选，复查通过），进入 Round 03「服装和装备」

- 已完成：工作规则升级（`7ca1a30`）；Round 01 补光线关闭（`25e3c00`，报告 `docs/screens/lookdev/round01/report.md`，含睁眼复查）；Round 02 脚底接触阴影（代码 `b0ef912`，报告 `docs/screens/lookdev/round02/report.md`，含 girl002a/skin02202 复查）。
- 结论：Round 01 保留 A（补光 ×0.5 无改善）；Round 02 **保留 B 候选**（运行时开关 `-CBJQMainContactShadow=<strength>` 默认 0 关闭；full 接触区亮度 −18.5，换装复查 −18.1，定位正确）。
- 用户授权（2026-12-31）：按 `docs/LOOKDEV.md` 五步顺序自主连续推进（空间与接触 → 服装和装备 → 头发与眼睛 → 皮肤 → 性能与增强），每步总控派 Worker、审图验收。
- 当前：Round 03「服装和装备」——基线调查 + 最小变量候选（布料/皮革/金属材质区分），Worker 执行中。
- 未决/未知：帧时未测（各轮均未测）；接触阴影仅 strength=1 一档、无真实地面；睁眼 clip 仅测 1 个。
