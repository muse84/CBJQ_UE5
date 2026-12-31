# 当前任务（CURRENT）

> 每轮只写一个主要目标；完成后更新或清空。更新于 2026-12-31。

## 状态：Round 04 头发方向已停止（0.52/0.20 均无可见层次），进入 Round 05「皮肤」

- 已完成：工作规则升级（`7ca1a30`）；Round 01 补光线关闭（`25e3c00`）；Round 02 脚底接触阴影保留 B 候选（`b0ef912` + 报告 `712b6e6`）；Round 03 武器金属度保留 B 候选（`aa8d5e3` + 报告 `e9ac194`）；Round 03b 皮革 0.38 弱正向不保留（`0787d8b` + `dd00e7d`）；Round 03b-2 皮革 0.20 弱正向不保留、皮革方向停止（`255aa86`）；Round 04 头发 Roughness 0.52 弱正向不保留（`9d325c4` + `2bbba25`）；Round 04-2 头发 Roughness 0.20 弱正向不可见、头发粗糙度方向停止（本轮提交，报告 `docs/screens/lookdev/round04/report.md` 补充节）。
- 结论（Round 04-2）：3 头发槽 Roughness 0.360→0.200 回读一致 applied=3；全图 A vs B MAE 0.350/0.384/0.187（A vs A2 噪声 0.239/0.349/0.357），强差异框三机位全空，头发 ROI Δ −0.18/−0.20/−0.16（<0.3%，方向与 0.52 相反）；总控审图 full/half 不可辨，face 2× 仅 B−A×4 有边缘级发丝细线，无成片高光/层次，无过亮/塑料感 → 不保留，头发 Roughness 方向停止。
- 眼睛：大厅默认 `r.CBJQ.PilotEye=1` → `MI_girl001_eye01_V4_inst`（ClearCoat，V4 已调 10 标量），本轮作对照未覆盖；不新增眼睛开关。
- 用户授权（2026-12-31）：按 `docs/LOOKDEV.md` 五步顺序自主连续推进（空间与接触 → 服装和装备 → 头发与眼睛 → 皮肤 → 性能与增强），每步总控派 Worker、审图验收。
- 当前：Round 05「皮肤」已派 worker；之后 Round 06「性能与增强」。
- 已保留候选（默认关闭开关）：接触阴影 `-CBJQMainContactShadow`（Round02 + 复查通过）、武器金属 `-CBJQMainOutfitWeaponMetallic`（Round03）。
- 未决/未知：帧时未测（各轮均未测）；武器偏暗是否需反射捕获/降 roughness；接触阴影仅 strength=1 一档、无真实地面；睁眼 clip 仅测 1 个；`hair01_shadow` 槽对应部位未知；头发 Specular/Anisotropy/BacklightStrength 与眼睛参数未测；皮革方向已停、头发 Roughness 方向已停。
