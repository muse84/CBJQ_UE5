# 当前任务（CURRENT）

> 每轮只写一个主要目标；完成后更新或清空。更新于 2026-12-31。

## 状态：Round 06 性能与增强完成（保留 A 默认；TSR 67% 为性能候选）→ 五步 LOOKDEV 全部完成，等待外部审图与下一轮方向决定

- 已完成：工作规则升级（`7ca1a30`）；Round 01 补光线关闭（`25e3c00`）；Round 02 脚底接触阴影保留 B 候选（`b0ef912` + 报告 `712b6e6`）；Round 03 武器金属度保留 B 候选（`aa8d5e3` + 报告 `e9ac194`）；Round 03b 皮革 0.38/0.20 均弱正向、方向停止（`0787d8b` / `dd00e7d` / `255aa86`）；Round 04 头发 Roughness 0.52/0.20 均弱正向不可见、方向停止（`9d325c4` / `2bbba25` / `547f230`）；Round 05/05b/05c 皮肤 SubsurfaceStrength 惰性、Specular 0.62/0.80 不可见/触白、方向停止（`4c310c2` / `183aa4e`）；Round 06 性能与增强：TSR 100→67 帧时 +22% fps、细发丝/硬边轻微变软，保留 A 默认、B 为性能候选（代码 `f05028e` + 报告 `docs/screens/lookdev/round06/report.md`）。
- Round 06 结论（Verified）：新增默认关闭运行时开关 `-CBJQMainPerfLog`（3.0s→8.0s 采样 game tick 墙钟间隔，输出 frames/avg/p50/p95/p99/min/max/fps/vsync/maxfps/screenpct/viewport/render_est）；`-CBJQUpscaler=tsr` 关闭全部外部后端走内置 TSR；`r.VSync=0` 下 A full 三次 avg 4.17ms（240.0fps，p95 4.85ms）、B full 三次 avg 3.41ms（292.9fps，p95 4.20ms）→ avg 提速 1.222×（−18.15%，fps +22.03%），p95 1.156×，p99 1.104×；face 单次 4.17→3.33ms（1.252×）；内部渲染估算 1920×1080→1286×724；A vs B full MAE 0.5433 / face 0.5615，亮度均值 +0.03；总控实看：全图几乎相同，5× 头部/2× 发丝 B 细发丝与硬边略软（hair lap 0.878、全图 lap 0.933），无锯齿/鬼影/色偏/破图 → **保留 A（TSR 100%）为默认，B（TSR 67%）作为性能候选**（是否设默认或试 75/85 折中由用户决定）。
- 已保留候选（默认关闭开关）：接触阴影 `-CBJQMainContactShadow`（Round02 + 复查通过）、武器金属 `-CBJQMainOutfitWeaponMetallic`（Round03）；性能候选：TSR 67%（`-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=67`，运行时，不改默认配置）。
- 未决/未知：Round 06 未测项——插帧、其他 screenpct（50/75/85）、FSR/OpenSR/DLSS 对照、运动画面拖影/发丝闪烁、VRAM 峰值、UI 文字清晰度（NoUI）、GPU 硬件时间戳；武器偏暗是否需反射捕获/降 roughness；接触阴影仅 strength=1 一档、无真实地面；睁眼 clip 仅测 1 个；`hair01_shadow` 槽对应部位未知；皮肤 SubsurfaceStrength 惰性根因 Unknown；OilSpecBoost / `-CBJQPilotSkinD` 预设未测（记 BACKLOG）；皮革/头发 Roughness/皮肤方向均已停止或排除。
- 下一步：等待用户/外部审图与下一轮方向决定（候选：75/85 折中、动态与 VRAM 补充测量、ROADMAP 项：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 验收发布）。
