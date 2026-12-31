# Round 06 性能与增强 — 基线调查（2026-12-31，HEAD=183aa4e）

## 1. 文档要点（Verified，读自磁盘）

- `docs/QUALITY.md:17-22`「画面模糊、闪烁或帧率低」：
  - 先确认实际使用 RX 9070 XT、实际窗口像素和内部渲染尺寸（曾有请求 1440p 而实际窗口 1554×874）。
  - 同段镜头比较当前 OpenSR、原生分辨率参考、可用的 FSR；先关插帧和额外锐化，保持输出与曝光一致；内部像素不同要注明，不能把差异全归算法。
  - 建议预热后各跑三次、记录帧时间中位数与 P95、显存峰值、退出码；缺采样工具就标未测；观察发丝、细线、运动拖影和 UI；超分方案确定后再单独测插帧。
  - 超分、插帧、神经材质增强分别评估。
- `docs/QUALITY.md:24-30`：RX 9070 XT 不在 DLSS 5 原生支持列表；附录 Z 的 NeuralHub 0.9.0 + FSR 宿主实验暂停，不自动改引擎目录。
- `docs/QUALITY.md:32`：一行记录格式 = 版本 / 实际分辨率 / 唯一变量 / A、B 证据位置 / 帧时 / 退出结果 / 保留哪版及原因。
- `docs/LOOKDEV.md:22-30` 后续顺序：空间与接触 → 服装和装备 → 头发与眼睛 → 皮肤 → **性能与增强**（固定材质和灯光后单测超分、插帧或神经渲染；记录运动画质、帧时间和正常退出，未实测不下结论）。Round 06 为最后一步。
- `docs/LOCAL_ENV.md` **不存在**；环境信息在 `docs/LOCAL_HARDWARE.md`（Verified）：CPU Ryzen 7 7800X3D，GPU AMD Radeon RX 9070 XT 16GB（驱动 32.0.32031.5009，另有一个虚拟显示器适配器 OrayIddDriver / GameViewer），内存 47.6GB，UE 5.9 位于 `D:\Epic Games\UE_5.9\UE_5.9`，Blender 5.2.6 LTS。

## 2. `-CBJQUpscaler` 实现（Verified，源码核对）

- 仲裁层在插件 `CBJQ/Plugins/CBJQUpscale/Source/CBJQUpscale/Private/CBJQUpscaleArbiter.cpp`（不在 `CBJQ/Source` 内；`CBJQ/Source` 只有 `CBJQMainMenuGameMode.cpp:778,1127` 读取 `r.ScreenPercentage` 打印日志）。
- 支持值（`-CBJQUpscaler=<value>` 或 CVar `r.CBJQ.Upscaler`，默认 `opensr`）：`auto | tsr | opensr | fsr | dlss`；未知值或显式请求但不可用 → 回退 TSR 并打 Warning。命令行优先于 CVar（`CBJQUpscaleArbiter.cpp:72-135`）。
- 各值行为（`CBJQUpscaleArbiter.cpp:143-166`）：
  - `tsr`：`r.CBJQ.OpenSR.Enabled=0`、`r.FidelityFX.FSR.Enabled=0`、`r.FidelityFX.FSR3.Enabled=0`、`r.NGX.DLSS.Enable=0`，走引擎内置 TSR（**不设置** `r.TemporalAA.Upsampling` / `r.AntiAliasingMethod`）。
  - `fsr`：需 `r.FidelityFX.FSR.Enabled` 或 `r.FidelityFX.FSR3.Enabled` 存在（进程级 `-EnablePlugins=FSR` 加载引擎 Marketplace 里的 5.9 重编 FSR 4.1.2 插件），同时设 `r.TemporalAA.Upsampling=1`、`r.AntiAliasingMethod=4`。
  - `dlss`：需 `r.NGX.DLSS.Enable` 存在；本机未安装 DLSS/Streamline 插件（`available_dlss=0`）。
  - `opensr`：需 OpenSR 运行时可用（本地 `OpenSrRuntime.dll`，`available_opensr=1`），用 `r.CBJQ.OpenSR.ScreenPercentage`（默认 66.6667）控制内部渲染比例，失败锁定回退 TSR。
  - `auto`：DLSS → FSR → OpenSR → TSR。
- 日志：`CBJQ_UPSCALER backend=<...> requested=<...> available_dlss=<> available_fsr=<> available_opensr=<>`，首帧 tick 一次性仲裁（`CBJQUpscaleModule.cpp:54` `ApplyOnFirstFrame`），运行中改 CVar 不保证热切换。
- 项目配置：`CBJQ/Config/DefaultGame.ini:6-7` `[/Script/CBJQUpscale.CBJQUpscaleSettings] bEnableOpenSR=True`；`CBJQ.uproject` 启用 `CBJQUpscale`，未启用 FSR。拍摄脚本一直显式传 `-CBJQUpscaler=tsr`（覆盖 ini 默认 opensr），所以现有 A 基线实际是内置 TSR。
- 现有拍摄脚本同一机制传 `-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100`，日志可核对（`Evidence/quality/2026-12-31-round05c-skin-specular-080/A_full.log`）：`LogConfig: Set CVar [[r.ScreenPercentage:100]]`、`CBJQ_UPSCALER backend=tsr requested=tsr ... available_opensr=1`、`lookdev_shot ... viewport=1920x1080 screenpct=100.0`。引擎默认 `r.ScreenPercentage=100`（DefaultEngine.ini 未覆盖）。

## 3. 既有帧时 / 性能数据（Verified 出处；无 L_Main 整帧数据）

- `Evidence/m4_opensr/README.md`（2026-12-24，PIE 阶段）：OpenSR 自身 `gpu_ms_last`（复制+输入+网络+输出，**不是整帧 GPU/帧率**）在 PIE 注入视口 `653x367→978x550` 587 个非零样本 mean 0.3552 ms / P50 0.3332 / P95 0.4348 / max 1.0547 ms；独立新窗口 live `1037x583→1554x874` 623 非零样本 mean 0.9176 ms / P50 1.0052 / P95 1.1404 / max 1.5814 ms。1440p 实时与整帧 FPS 门禁当时未测。`Evidence/opensr/report.json` 是离线 D3D12 台架（preset K 1080p `gpu_ms_p50=0.9834` 等），非游戏帧时。
- `Evidence/m6/dlss5_nr_external/README.md`：第三方 Magpie-DLSS5-AMD 外部宿主，overlay/oneshot 帧间隔 0.31 版 42–47 FPS（21.1–24.2 ms）、0.46 版 900 档 Realistic 37.0 ms / Original 20.3 ms、1080 档 47.8 ms / 27.3 ms；**明确写着 raw 游戏 FPS 未单独 instrument**，且用户决定暂停 DLSS-NR 外部实验、基础画面不依赖神经渲染。
- `Evidence/m6/upscale_backends/README.md`：
  - 2026-12-26/27 FSR 4.1.2（UE 5.9 本地补丁重编）跑通：`CBJQ_UPSCALER backend=fsr ... available_fsr=1`、`FSR Upscaling provider 4.1.2`；仅画质对比（较 OpenSR 锐度 0.69–0.74×），无帧时数据。
  - 2026-12-29 FSR 回归：`fsr_regress/` 功能通过但进程 exit=777004（退出期 `EXCEPTION_ACCESS_VIOLATION 0x3d8`），1/3 间歇；`fsr_retry`/`fsr2` 重试 exit=0。**FSR 路径存在退出崩溃风险且是本地补丁支持，不适合作为本轮基线或单变量。**
- `Evidence/quality/2026-12-31-round05c-*` 等前几轮报告：均无帧时/FPS 记录（grep 过 `Evidence/quality/*/report.md`、`metrics.json`）。
- 结论：**L_Main 大厅 1920×1080 此前没有任何整帧帧时测量**（无既有 benchmark 入口），本轮新增 `-CBJQMainPerfLog` 即最小测量工具；`shots_run.json` 的 wallSeconds 是进程墙钟（启动~18.6s，其中含启动/加载/截图退出，不是帧时）。

## 4. 单变量选择：TSR 屏幕百分比 100 → 67

- 选 TSR 100→67 的原因（Derived，基于上述事实）：
  1. 现有默认路线 `-CBJQUpscaler=tsr` + `r.ScreenPercentage=100`，超分内置 TSR 已启用；只把 `r.ScreenPercentage` 改 67，**只变一个因素**（内部渲染像素 ~0.449×，输出仍 1920×1080），不切换上采样器、不加载外部插件、不碰神经渲染/DLSS-NR。
  2. FSR 是进程级加载的本地补丁插件、退出期有 1/3 崩溃风险，若改用 FSR 同时会变 upscaler+screenpct 两个因素（或需另做同屏百分比），且对比基线不存在；不适合本轮。
  3. OpenSR 默认 66.6667 与候选 B 的 67 接近，但切换 OpenSR 会同时变 upscaler 与 screenpct，违背单变量；且其运行时 DLL 为 GPL 本地私用。DLSS 本机不可用（本机无插件）。
- 67 的取整：1920×0.67=1286.4、1080×0.67=723.6；UE 内部实际像素由引擎向上/取整决定，日志 `render_est` 记录估算值 1286×724（实际以引擎日志/或 `render_est` 注明的估算为准，未直接读到 view rect 时标 Estimated）。
- 拍摄时 `-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=67` 与现有 `=100` 同一机制，启动日志 `LogConfig: Set CVar [[r.ScreenPercentage:67]]` 可核对生效；若取整或配置无效会在日志中体现，必要时改用有效值并记录。

## 5. 帧时测量设计（`-CBJQMainPerfLog`，默认关闭）

- 位置：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h/.cpp`，`FParse::Param(..., "CBJQMainPerfLog")`；不传时不采样、不输出，A/A2 行为不变（零开销，仅一次 bool 判断）。
- 采样：`Now>=3.0s`（机位/姿势/材质/TSR 历史已稳定）到截图时刻（ShotDelay=8s），逐游戏 Tick 取 `FPlatformTime::Seconds()` 相邻差 ×1000ms。选择原因：`FApp::GetDeltaTime()` 可能受引擎 clamp/平滑影响，wall-clock tick 间隔记录真实帧节奏（含渲染线程/GPU 反压等待）；口径 = 游戏线程相邻 Tick 墙钟间隔（`clock=wall_tick`），非 GPU timestamp、非 PresentMon。
- 输出：截图前一行 `CBJQ_MAIN perf frames=N avg_ms=? p50_ms=? p95_ms=? p99_ms=? min_ms=? max_ms=? fps=1000/avg vsync=<> maxfps=<> screenpct=<> viewport=WxH render_est=WxH sample_from=3.00 sample_to=<> clock=wall_tick`；百分位取 nearest-rank（排序后 `ceil(p*N)-1`）。
- 垂直同步：拍摄命令加 `-ini:Engine:[ConsoleVariables]:r.VSync=0`（与 screenpct 同机制）；日志 `perf` 行的 `vsync=` 值直接核对是否生效。若 avg 接近 16.7/8.3 ms 等刷新率整数倍会排查（如 `-unattended` 窗口/前台焦点、DWM 限制）；首次测量后另做一次不加 `-unattended` 的普通运行对照（不重复）确认窗口在前台与否对帧时影响。

## 6. Unknown / 待测（开工时）

- Unknown：L_Main 1920×1080 TSR 100 与 TSR 67 的整帧帧时、p50/p95/p99、提速比（本轮测）。
- Unknown：`-ini:...r.VSync=0` 在本机 UE 5.9 是否生效（日志 vsync 字段核对）。
- Unknown：`r.ScreenPercentage=67` 实际内部渲染像素取整（估算 1286×724，以引擎行为为准）。
- 未测项（范围外）：插帧未测；其他百分比（如 50/75/85）未测；FSR/OpenSR/DLSS 未测；显存峰值未测；运动画面/录屏拖影未测（本轮为静态冻结帧视觉对照 + 帧时）；VRAM 未测。

## 7. 实测后核对（2026-12-31，8 次正式运行 + 1 次前台诊断）

- Verified：`-ini:Engine:[ConsoleVariables]:r.VSync=0` 生效（每份日志 `LogConfig: Set CVar [[r.VSync:0]]`，perf 行 `vsync=0 maxfps=0`）；`r.ScreenPercentage` 100/67 生效（`LogConfig: Set CVar [[r.ScreenPercentage:100/67]]`，`lookdev_scene`/`lookdev_shot` screenpct=100.0/67.0，perf screenpct=100.00/67.00）。
- Verified：8/8 份日志 `CBJQ_UPSCALER backend=tsr requested=tsr available_dlss=0 available_fsr=0 available_opensr=1`，viewport=1920×1080；B 的 `render_est=1286x724`（估算，非引擎 view rect 实数）。
- Verified：8/8 exit=0、无重试；不加 `-unattended` 的普通运行 `A_full_1_fg`：窗口 5s 时不在前台（fg_pid≠game_pid），perf avg 4.16ms vs 正式 A_full_1 4.17ms → `-unattended`/前台状态对帧时无可见影响。
- Verified：A full 3 次 avg 4.17ms/240.0fps，B full 3 次 avg 3.41ms/292.9fps（提速 1.222×，+22.03% fps）；B 超过 240Hz 刷新率，排除全局 vsync/刷新率钳制（A 的 4.17ms 恰为 240Hz 周期，按 GPU 负载瓶颈记录）。
- Derived：TSR 67% 使全图梯度能量约 −3.5%、拉普拉斯能量 −6.7%，发丝 ROI 约 −10.6%/−12.2%，色彩/亮度均值几乎不变；静态对照轻微变软、无明显结构性退化。运动/插帧/VRAM/UI 文字仍未测。
