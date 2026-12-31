# 当前任务（CURRENT）

> 每轮只写一个主要目标；完成后更新或清空。更新于 2026-12-31。

## 状态：Round 07 环境光（SkyLight 1x/4x）无可见收益、方向停止 → 保留候选 2 项 + 性能候选 1 项，等待用户/外部审图与下一轮方向决定

- 已完成：工作规则升级（`7ca1a30`）；Round 01 补光线关闭（`25e3c00` + 睁眼复查 `48789d1`）；Round 02 脚底接触阴影保留 B 候选（`b0ef912` + 报告/复查 `712b6e6`）；Round 03 武器金属度保留 B 候选（`aa8d5e3` + 报告 `e9ac194`）；Round 03b 皮革 0.38/0.20 均弱正向、方向停止（`0787d8b` / `dd00e7d` / `255aa86`）；Round 04 头发 Roughness 0.52/0.20 均弱正向不可见、方向停止（`9d325c4` / `2bbba25` / `547f230`）；Round 05/05b/05c 皮肤 SubsurfaceStrength 惰性、Specular 0.62/0.80 不可见/触白、方向停止（`4c310c2` / `183aa4e`）；Round 06 性能与增强：TSR 100→67 帧时 +22% fps、细发丝/硬边轻微变软，保留 A 默认、B 为性能候选（代码 `f05028e` + 报告 `9ac498f`）；五步原始证据入 Git（`d6bf364`）；Round 07 环境光 `-CBJQMainEnvLight`（SkyLight SLS_CapturedScene 观察者位置捕获，`SkyDistanceThreshold=5.0`）1x 与 4x 两轮均无可见明暗层次收益 → **停止环境光方向，不保留候选，保留 A 基线**（代码/脚本 `ce4a01a` + 本报告）。
- Round 07 结论（Verified）：开关默认关闭、clamp 0..4；1x（intensity=1）full/half/face A_vs_B MAE 0.3547/0.3934/0.4282（A_vs_A2 噪声 0.3281/0.3309/0.2882），ROI Δluma +0.050~+0.503/255；4x（intensity=4）MAE 0.4685/0.5523/0.6192（噪声 0.3710/0.3816/0.3502），ROI Δluma +0.051~+1.813/255，所有 ROI std 略降（−0.06~−2.13）、p95 基本不变 → 均匀提亮暗部、略压平对比，无高光层次增强；18/18 exit=0、无重试、log_check 两轮 ok=true；总控实看 1x/4x 全图 A/B 肉眼几乎不可辨，B−A×4 仅轮廓/边缘带。根因 Derived：捕获场景辐照度低（`irr_l0=0.11261`）+ 6 盏方向光主导；要接近原版需 3D 大厅场景/反射捕获/材质与灯光重平衡（美术/架构方向，需用户决定）。
- 已保留候选（默认关闭开关）：接触阴影 `-CBJQMainContactShadow`（Round02 + girl002a 复查通过）、武器金属 `-CBJQMainOutfitWeaponMetallic`（Round03）；性能候选：TSR 67%（`-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=67`，运行时，不改默认配置）。
- 未决/未知：Round 06 未测项——插帧、其他 screenpct（50/75/85）、FSR/OpenSR/DLSS 对照、运动画面拖影/发丝闪烁、VRAM 峰值、UI 文字清晰度（NoUI）、GPU 硬件时间戳；武器偏暗是否需反射捕获/降 roughness；接触阴影仅 strength=1 一档、无真实地面；睁眼 clip 仅测 1 个；`hair01_shadow` 槽对应部位未知；皮肤 SubsurfaceStrength 惰性根因 Unknown；OilSpecBoost / `-CBJQPilotSkinD` 预设未测；环境光其他捕获位置/指定 cubemap/反射捕获未测（记 BACKLOG）；皮革/头发 Roughness/皮肤/环境光方向均已停止或排除。
- 下一步：等待用户/外部审图与下一轮方向决定（候选：3D 大厅/反射捕获/灯光重平衡等美术方向决策、TSR 75/85 折中、动态与 VRAM 补充测量、ROADMAP 项：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 验收发布）。
