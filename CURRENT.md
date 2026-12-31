# 当前任务（CURRENT）

> 每轮只写一个主要目标；完成后更新或清空。更新于 2026-12-31。

## 状态：Round 05 皮肤 SubsurfaceStrength 0.82 无效果（不保留），进行 Round 05b「Specular 0.46→0.62」

- 已完成：工作规则升级（`7ca1a30`）；Round 01 补光线关闭（`25e3c00`）；Round 02 脚底接触阴影保留 B 候选（`b0ef912` + 报告 `712b6e6`）；Round 03 武器金属度保留 B 候选（`aa8d5e3` + 报告 `e9ac194`）；Round 03b 皮革 0.38/0.20 均弱正向、皮革方向停止（`0787d8b` / `dd00e7d` / `255aa86`）；Round 04 头发 Roughness 0.52/0.20 均弱正向不可见、头发粗糙度方向停止（`9d325c4` / `2bbba25` / `547f230`）；Round 05 皮肤 SubsurfaceStrength 0.70→0.82 惰性无效果、不保留（本轮报告 `docs/screens/lookdev/round05/report.md`）。
- 结论（Round 05）：大厅 3 皮肤槽 `face01_inst` / `face01_inst_2` / `body00_inst` → `SkinC/weak` MI，父 `M_Char_Skin_CWeak`（`MSM_SUBSURFACE_PROFILE`，`SP_Char_Skin_CWeak`）；SkinD 相对 SkinC 仅 3 个标量差：Specular 0.46→0.62（3 槽）、SubsurfaceStrength 0.70→0.82（3 槽）、OilSpecBoost body 0.08→0.12。实测 SubsurfaceStrength 0.82 与极端值 0.01/1.00 均无画面差异（全图 A-B MAE 0.2914/0.3653/0.3288 ≈ A-A2 0.3376/0.3346/0.3391；face 皮肤 ROI Δ −0.007）→ 标量惰性，原因 Unknown；不保留，SubsurfaceStrength 不再调参。
- 眼睛：大厅默认 `r.CBJQ.PilotEye=1` → `MI_girl001_eye01_V4_inst`（ClearCoat，V4 已调 10 标量），各轮作对照未覆盖；不新增眼睛开关。
- 用户授权（2026-12-31）：按 `docs/LOOKDEV.md` 五步顺序自主连续推进（空间与接触 → 服装和装备 → 头发与眼睛 → 皮肤 → 性能与增强），每步总控派 Worker、审图验收。
- 当前：Round 05b「皮肤 Specular 0.46→0.62」（开关 `-CBJQMainSkinSpecular`，默认关闭）已派 worker；之后 Round 06「性能与增强」。
- 已保留候选（默认关闭开关）：接触阴影 `-CBJQMainContactShadow`（Round02 + 复查通过）、武器金属 `-CBJQMainOutfitWeaponMetallic`（Round03）。
- 未决/未知：帧时未测（各轮均未测）；武器偏暗是否需反射捕获/降 roughness；接触阴影仅 strength=1 一档、无真实地面；睁眼 clip 仅测 1 个；`hair01_shadow` 槽对应部位未知；皮肤 SubsurfaceStrength 惰性根因 Unknown（未导节点图）；Specular / OilSpecBoost / `-CBJQPilotSkinD` 预设未测（05b 测 Specular）；皮革方向已停、头发 Roughness 方向已停、皮肤 SubsurfaceStrength 方向已排除。
