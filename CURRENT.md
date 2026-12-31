# 当前任务（CURRENT）

> 每轮只写一个主要目标；完成后更新或清空。更新于 2026-12-31。

## 状态：Round 05c 皮肤 Specular 0.80 弱正向不可见且脸部高光触白（不保留）→ 皮肤方向关闭，进入 Round 06「性能与增强」

- 已完成：工作规则升级（`7ca1a30`）；Round 01 补光线关闭（`25e3c00`）；Round 02 脚底接触阴影保留 B 候选（`b0ef912` + 报告 `712b6e6`）；Round 03 武器金属度保留 B 候选（`aa8d5e3` + 报告 `e9ac194`）；Round 03b 皮革 0.38/0.20 均弱正向、皮革方向停止（`0787d8b` / `dd00e7d` / `255aa86`）；Round 04 头发 Roughness 0.52/0.20 均弱正向不可见、头发粗糙度方向停止（`9d325c4` / `2bbba25` / `547f230`）；Round 05 皮肤 SubsurfaceStrength 0.70→0.82 惰性无效果、不保留（报告 `docs/screens/lookdev/round05/report.md`）；Round 05b 皮肤 Specular 0.46→0.62 弱正向不可见、暂不保留（报告 `docs/screens/lookdev/round05b/report.md`）；Round 05c 皮肤 Specular 0.46→0.80 普通距离不可见且脸部高光触白、不保留（报告 `docs/screens/lookdev/round05c/report.md`）。
- 结论（Round 05）：大厅 3 皮肤槽 `face01_inst` / `face01_inst_2` / `body00_inst` → `SkinC/weak` MI，父 `M_Char_Skin_CWeak`（`MSM_SUBSURFACE_PROFILE`，`SP_Char_Skin_CWeak`）；SkinD 相对 SkinC 仅 3 个标量差：Specular 0.46→0.62（3 槽）、SubsurfaceStrength 0.70→0.82（3 槽）、OilSpecBoost body 0.08→0.12。实测 SubsurfaceStrength 0.82 与极端值 0.01/1.00 均无画面差异 → 标量惰性，原因 Unknown；不保留，SubsurfaceStrength 不再调参。
- 结论（Round 05b）：`-CBJQMainSkinSpecular=0.62`（3 槽 Specular 0.460→0.620，回读 applied=3）→ 5 个皮肤 ROI Δluma 全部同向 +0.247～+0.590/255，全图 MAE 与 A/A2 噪声同量级，强差异框无；总控审图 full/half 不可辨、3× 脸部/大腿 B 略亮略润、无塑料/油光/过曝 → 弱正向不可见，暂不保留，追加 0.80 对照。
- 结论（Round 05c）：`-CBJQMainSkinSpecular=0.8`（3 槽 Specular 0.460→0.800，回读 applied=3）→ 5 个皮肤 ROI Δluma +0.471～+1.229/255（约 0.62 档 1.7–2.1 倍，A2−A ≤±0.045），全图 MAE 0.3697/0.3794/0.3558 与 A/A2 噪声同量级，强差异框无；但脸部皮肤 ROI `luma≥250` 占比 half 0.048→0.619%、face 0.424→1.273%，luma_max 250→253 / 252→255（下巴/鼻梁高光触白）。总控审图：3× 脸部 B 略亮更润，无油光/塑料感/过锐；full 全身不可辨 → **皮肤 Specular 连续两轮无可见收益且出现触白风险，停止方向，不保留候选**（开关保持默认关闭）。
- 眼睛：大厅默认 `r.CBJQ.PilotEye=1` → `MI_girl001_eye01_V4_inst`（ClearCoat，V4 已调 10 标量），各轮作对照未覆盖；不新增眼睛开关。
- 用户授权（2026-12-31）：按 `docs/LOOKDEV.md` 五步顺序自主连续推进（空间与接触 → 服装和装备 → 头发与眼睛 → 皮肤 → 性能与增强），每步总控派 Worker、审图验收。
- 当前：皮肤方向已关闭；下一步 Round 06「性能与增强」（帧时测量 + 超分/插帧评估；基础画面不依赖神经渲染；DLSS-NR 暂停）。
- 已保留候选（默认关闭开关）：接触阴影 `-CBJQMainContactShadow`（Round02 + 复查通过）、武器金属 `-CBJQMainOutfitWeaponMetallic`（Round03）。
- 未决/未知：帧时未测（各轮均未测，Round 06 首要）；武器偏暗是否需反射捕获/降 roughness；接触阴影仅 strength=1 一档、无真实地面；睁眼 clip 仅测 1 个；`hair01_shadow` 槽对应部位未知；皮肤 SubsurfaceStrength 惰性根因 Unknown（未导节点图）；OilSpecBoost / `-CBJQPilotSkinD` 预设未测（记入 BACKLOG）；皮革/头发 Roughness/皮肤 SubsurfaceStrength/Specular 方向均已停止或排除。
