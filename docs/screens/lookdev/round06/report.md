# Round 06 性能与增强 — 帧时基线 + TSR 屏幕百分比 100 → 67（L_Main / girl001 / skin01101）

日期：2026-12-31；仓库 `G:\CBJQ_UE5`（代码+脚本提交 `f05028e`；文档提交见 git log；未改资产/默认预设、未改 docs/opencode/AGENTS.md）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round06-perf\`。

## 1. 唯一变量与实现

- 唯一变量：`r.ScreenPercentage` 100 → 67（内置 TSR 上采样，输出仍 1920×1080；`-CBJQUpscaler=tsr` 两者相同，未加载 FSR/OpenSR/DLSS，未碰神经渲染/插帧）。内部渲染分辨率估算 1286×724（1920×0.67=1286.4、1080×0.67=723.6，日志 `render_est`；实际取整由引擎决定，未直接读 view rect）。
- 新增运行时开关 `-CBJQMainPerfLog`（默认关闭，仅在 `CBJQMainMenuGameMode.cpp` 解析；不传时零采样、零日志，前几轮 A/A2 行为不变）：
  - 采样：`Now>=3.0s`（机位/姿势/材质已稳定）到截图时刻（ShotDelay=8s），逐游戏 Tick 记录 `FPlatformTime::Seconds()` 相邻差 ×1000ms（未用 `FApp::GetDeltaTime()`，避免引擎 clamp/平滑；口径=游戏线程相邻 Tick 墙钟间隔 `clock=wall_tick`，不是 GPU timestamp / PresentMon）。
  - 输出：截图前一行 `CBJQ_MAIN perf frames=N avg_ms p50_ms p95_ms p99_ms min_ms max_ms fps vsync maxfps screenpct viewport render_est sample_from sample_to clock`（百分位 nearest-rank）。
- 改动文件：
  - `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`：注释 + `bPerfLog / PerfLastSample / PerfSamplesMs`。
  - `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`：解析 `-CBJQMainPerfLog`；Tick 采样；截图前输出 perf 行（含 `r.VSync`、`t.MaxFPS`、`r.ScreenPercentage`、viewport、render_est）。
  - `Pipeline/run_lookdev_round06.ps1`（新）：8 次拍摄（A_full_1..3、B_full_1..3、A_face_1、B_face_1），公共参数同任务书 + `-ini:Engine:[ConsoleVariables]:r.VSync=0` + `-CBJQMainPerfLog`；崩溃/超时同参数重试 1 次并记 retryNote；写 `shots_run.json`。
  - `Pipeline/make_lookdev_round06_board.py`（新）：`metrics.json` + `review_full_AB.jpg` / `review_face_AB.jpg`。
  - `Pipeline/check_lookdev_round06_logs.py`（新）：`log_check.json`。
- 基线调查见 `investigation.md`：`-CBJQUpscaler` 由 `CBJQUpscaleArbiter.cpp` 处理，支持 `auto|tsr|opensr|fsr|dlss`（默认 opensr，`-CBJQUpscaler=tsr` 关闭全部外部后端走内置 TSR）；既有数据只有 OpenSR 自身 GPU ms（M4）与外部 DLSS5 宿主帧间隔，且 FSR 本地补丁路径有 1/3 退出崩溃风险、无 L_Main 整帧帧时；因此选 TSR 100→67。

## 2. 构建与测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50`：
  - `Evidence\cpp_tests_summary.json`：buildOk=true，buildExitCode=0；tests passedMatches=50，failedMatches=0，ok=true；stdout `CPP build and automation checks succeeded.`
  - 日志副本：`Evidence/quality/2026-12-31-round06-perf/build_and_test.log`。

## 3. 拍摄（A ×3 / B ×3 full + A/B 各 1 face，共 8 次）

公共参数：`L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=<100|67> -ini:Engine:[ConsoleVariables]:r.VSync=0 -CBJQMainPerfLog -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<full|face>`；`__COMPAT_LAYER=HIGHDPIAWARE`；未传其它实验开关（FillScale/ContactShadow/OutfitWeaponMetallic/OutfitLeatherRoughness/OutfitHairRoughness/MainSkinSubsurface/MainSkinSpecular 全部默认关）。

| 运行 | 阶段 | 预设 | screenpct | exit | timedOut | wall(s) | attempts | retryNote |
|---|---|---|---:|---:|---|---:|---:|---|
| A_full_1 | A | full | 100 | 0 | false | 18.7 | 1 | 空 |
| A_full_2 | A | full | 100 | 0 | false | 18.6 | 1 | 空 |
| A_full_3 | A | full | 100 | 0 | false | 18.6 | 1 | 空 |
| B_full_1 | B | full | 67 | 0 | false | 18.6 | 1 | 空 |
| B_full_2 | B | full | 67 | 0 | false | 18.5 | 1 | 空 |
| B_full_3 | B | full | 67 | 0 | false | 18.6 | 1 | 空 |
| A_face_1 | A | face | 100 | 0 | false | 18.9 | 1 | 空 |
| B_face_1 | B | face | 67 | 0 | false | 18.7 | 1 | 空 |

- 8/8 全部 exit=0、shot=true、attempts=1、无重试、无超时（`shots_run.json`）。
- 诊断运行（人工核对，不属 8 次正式运行）：不加 `-unattended` 的普通运行 `A_full_1_fg`（`diag_foreground.json`）：`wall=18.8s exit=0`；启动后 5s 前台窗口 PID=13468 ≠ 游戏 PID=27672（`fg_is_game=0`，窗口不在前台，在这个非交互 shell 环境里启动时就是如此）；perf `frames=1200 avg_ms=4.16 p50=4.15 p95=4.53 p99=4.74 fps=240.1`，与正式 `A_full_1`（4.17ms）一致 → `-unattended`/窗口前台与否对帧时无可见影响。
- 垂直同步：每份日志均有 `LogConfig: Set CVar [[r.VSync:0]]`、`[[r.ScreenPercentage:100/67]]`，perf 行 `vsync=0 maxfps=0`；8 份日志 `CBJQ_UPSCALER backend=tsr requested=tsr available_dlss=0 available_fsr=0 available_opensr=1`。
- 关于 240 Hz：本机显示器/RX 9070 XT 当前模式 2560×1440@240Hz（Win32_VideoController）；A 三次 avg 都是 4.17ms（=240.0 fps，每次正好 1200 个样本）；但 B 三次 avg 3.41ms（≈293 fps，1466/1466/1461 样本）、B_face 3.33ms（≈300 fps，1502 样本）**超过 240**，且 vsync=0、maxfps=0，说明不存在全局刷新率/垂直同步钳制；A 的 4.17ms 是 TSR100 负载下的稳定 GPU 瓶颈，恰好贴近 240Hz 周期（三次复现，标注口径为游戏线程 tick 墙钟间隔，非 GPU 硬件计数器）。

## 4. 帧时（`metrics.json` → `perf`）

单次数字来自各日志 `CBJQ_MAIN perf` 行（3.00s→8.00s，5.00s 窗口）：

| 运行 | frames | avg_ms | p50_ms | p95_ms | p99_ms | min_ms | max_ms | fps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A_full_1 | 1200 | 4.17 | 4.08 | 5.52 | 6.02 | 2.00 | 6.71 | 240.0 |
| A_full_2 | 1200 | 4.17 | 4.15 | 4.55 | 4.73 | 3.55 | 5.04 | 240.0 |
| A_full_3 | 1200 | 4.17 | 4.16 | 4.49 | 4.67 | 3.06 | 5.66 | 240.0 |
| B_full_1 | 1466 | 3.41 | 3.40 | 4.33 | 5.00 | 1.04 | 5.23 | 293.2 |
| B_full_2 | 1466 | 3.41 | 3.39 | 4.09 | 4.48 | 2.32 | 4.85 | 293.3 |
| B_full_3 | 1461 | 3.42 | 3.40 | 4.17 | 4.48 | 1.98 | 4.76 | 292.1 |
| A_face_1 | 1199 | 4.17 | 4.15 | 4.50 | 4.63 | 3.18 | 5.00 | 240.0 |
| B_face_1 | 1502 | 3.33 | 3.30 | 4.05 | 4.34 | 2.21 | 4.83 | 300.2 |

汇总（3 次 mean ± stdev [min–max]）：

| 指标 | A full (TSR 100) | B full (TSR 67) | B vs A |
|---|---:|---:|---:|
| frames | 1200.0 ± 0 [1200–1200] | 1464.3 ± 2.9 [1461–1466] | — |
| avg_ms | 4.17 ± 0.00 [4.17–4.17] | 3.413 ± 0.006 [3.41–3.42] | **提速 1.222×，avg 降 18.15%** |
| p50_ms | 4.13 ± 0.044 [4.08–4.16] | 3.397 ± 0.006 [3.39–3.40] | 1.216× |
| p95_ms | 4.853 ± 0.578 [4.49–5.52] | 4.197 ± 0.122 [4.09–4.33] | 提速 1.156× |
| p99_ms | 5.14 ± 0.763 [4.67–6.02] | 4.653 ± 0.300 [4.48–5.00] | 1.104× |
| min_ms | 2.87 ± 0.792 [2.00–3.55] | 1.78 ± 0.663 [1.04–2.32] | — |
| max_ms | 5.803 ± 0.844 [5.04–6.71] | 4.947 ± 0.249 [4.76–5.23] | — |
| fps | 240.0 ± 0.0 [240.0–240.0] | 292.867 ± 0.666 [292.1–293.3] | **+22.03%** |
| 内部渲染（估算） | 1920×1080 | 1286×724 | 像素约 0.449× |

- 单次离散度：B avg 三次 3.41/3.41/3.42ms（极稳）；A 三次 avg 相同 4.17ms，但 p95 有 1 次偏高（5.52 vs 4.49/4.55，单次抖动），因此均值口径提速 1.222×、p95 口径 1.156×、中位 p95 口径 1.09×。
- face（各 1 次，仅参考）：A 4.17ms/240.0fps → B 3.33ms/300.2fps，提速 1.252×（+25.08%），p95 4.50→4.05ms。

## 5. 画质指标（`metrics.json`）

A_vs_B（A_full_1 vs B_full_1；A_face_1 vs B_face_1）：

| 预设 | 分辨率 | MAE | PSNR(dB) | changed>4 | changed>20 | luma 均值 A → B (Δ) |
|---|---|---:|---:|---:|---:|---|
| full | 1920×1080 | 0.5433 | 43.15 | 1.042% | 0.11% | 199.191 → 199.221 (+0.031) |
| face | 1920×1080 | 0.5615 | 42.65 | 1.216% | 0.141% | 199.194 → 199.223 (+0.029) |

重复性噪声（full 三次 A、三次 B 两两对比，同参数重拍）：

| 对比 | MAE | PSNR | changed>4 | changed>20 |
|---|---:|---:|---:|---:|
| A1 vs A2 | 0.3475 | 50.24 | 0.173% | 0.005% |
| A1 vs A3 | 0.1127 | 56.42 | 0.009% | 0.0% |
| A2 vs A3 | 0.3480 | 50.25 | 0.173% | 0.005% |
| B1 vs B2 | 0.1533 | 54.77 | 0.018% | 0.0% |
| B1 vs B3 | 0.2917 | 50.22 | 0.221% | 0.003% |
| B2 vs B3 | 0.2915 | 50.23 | 0.222% | 0.003% |

- A_vs_B 的 MAE 约为重复噪声的 1.6–4.8×，changed>4 约 5–100×，说明 B-A 差异大于重拍噪声，但绝对量很小（全图 MAE≈0.55/255，亮度均值几乎不变）。

视觉细节代理（灰度 luma；`grad_mean_abs`=平均 |一阶差分|，`laplacian_rms`=4 邻域拉普拉斯 RMS；B/A 比值 <1 表示 B 更软）：

| 预设 | ROI | grad B/A | lap B/A |
|---|---|---:|---:|
| full | 全图 | 0.965 | 0.933 |
| full | head 发丝/眼睛 [640,110,800,270] | 0.922 | 0.897 |
| full | outfit 边缘 [650,280,770,440] | 0.965 | 0.928 |
| full | bg_lines 细线 [900,60,1200,220] | 0.968 | 0.953 |
| full | boots 靴/地面边 [560,790,820,960] | 0.972 | 0.934 |
| face | 全图 | 0.964 | 0.931 |
| face | eye 眼/刘海边 [820,520,1040,700] | 0.942 | 0.946 |
| face | hair 发丝/刘海 [620,250,1060,600] | 0.894 | 0.878 |
| face | face_skin 面颊 [840,560,1030,740] | 0.959 | 0.962 |
| face | outfit [1020,740,1220,910] | 0.997 | 0.960 |
| face | bg_lines [700,50,1120,230] | 1.002 | 1.004 |

## 6. 日志核对（`log_check.json`，ok=true）

- 脚本 `Pipeline/check_lookdev_round06_logs.py`：`ok True`。
- full 组 6 份（A_full_1..3 + B_full_1..3）不变量逐组完全一致（0 mismatch）：`lookdev_light` 6、`lookdev_ppv` 1、`lookdev_scene` 1（归一化 screenpct/viewport 后）、`lookdev_space` 1、`lookdev_faceclip` 1、`lobby_mat` 1、`apply` 1、`state_enter` 1、`lookdev_shot` 1、`bg` 1、`bg_plane` 1、`lookdev_outfit` 2、`lookdev_hair` 1、`lookdev_skin` 2、`character_life` 1、`house_anim` 2、`realism_pilot` 1、`upscaler` 1（backend=tsr）。face 组（A_face_1 / B_face_1）同样 0 mismatch。
- SHA1 不变量：`lookdev_light=0d5f026f1c87`、`lookdev_ppv=a8a9c7310303`、`lobby_mat=b43be82776dc`（`applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak`）、`lookdev_space=1bbc2da729b9`、`lookdev_outfit=a4b974478617`、`lookdev_hair=2a012e9dbd1b`、`lookdev_skin=4f14dc39c035`、`lookdev_cam`（full=空/face 2 条）、`character_life=88ce6285145e`、`house_anim=35517c1eb46c`、`upscaler=a653bd4139fd`。
- 8/8 日志：`CBJQ_MAIN perf` 存在；`vsync=0`、`maxfps=0`、viewport=1920×1080；A `screenpct=100.00`、`render_est=1920x1080`，B `screenpct=67.00`、`render_est=1286x724`；`lookdev_scene`/`lookdev_shot` 的 screenpct 与阶段一致；所有前几轮开关关闭（weapon/leather/hair/subsurface/specular off、`fill_scale=1.000`、`contact_arg=0.000 contact_on=0`、FaceClip=dlg_stand01）。
- 错误扫描：8 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 7. 审图（`review_full_AB.jpg` 314KB / `review_face_AB.jpg` 338KB，总控已实看）

- `review_full_AB.jpg`（A | B | B−A×4 + 5× head、3× outfit、3× bg lines、3× boot/floor）：全图肉眼几乎相同，色调/明暗/构图一致；B−A×4 差异集中在角色发丝轮廓、服装硬边、靴子边缘与背景少量细线（细的彩色描边）；5× 头部裁切下 B 白发细发丝与下颌/刘海边缘**略软**，眼睛高光/虹膜结构与 A 基本相同，未见明显锯齿、重影、块状或破边；3× 服装/靴边 B 略柔；背景细线区差异近黑。
- `review_face_AB.jpg`（A | B | B−A×4 + 4× eyes、2× hair、2× outfit、2× bg lines）：4× 眼部 B 虹膜纹理/眼线边缘略柔（差异可见但轻微）；2× 发丝 B 的刘海细发束更平滑，与锐度指标 hair lap 0.878 一致；B−A×4 主要描出发丝/眼角/服装轮廓（彩色细线）；outfit 与背景细线几乎无差（bg grad 1.002）。
- 结论/观察：TSR 67% 让画面在细发丝/硬边处轻微变软（全图梯度能量 −3.5%、拉普拉斯 −6.7%；发丝区 −10.6%/−12.2%），色彩/曝光/整体亮度不变；未观察到明显锯齿、闪烁（静态冻结帧无法评运动闪烁/拖影）、鬼影、文字破损（本轮 `-CBJQMainShotNoUI` 无 UI，文字清晰度**未评**）。静态对照下属“轻微变软”，是否接受取决于用户对细发丝/边缘的敏感度。

## 8. 异常 / 未测项 / 建议

- 异常：无崩溃/超时/重试；无 Failed to compile/LogMaterial Error/Log Error；`-unattended`/前台诊断运行与正式 run 帧时一致（4.16 vs 4.17ms）。`A_full_1` 的 p95 5.52ms 略高于另两次（4.55/4.49），单次抖动；注意 A avg 恰好≈240Hz 周期（4.17ms），但 B 293fps / B_face 300fps 超过 240 且 vsync=0，排除全局刷新率钳制。
- 未测：插帧未测；其他 screenpct（50/75/85 等）未测；FSR / OpenSR / DLSS 超分对照未测（FSR 本地补丁路径有 1/3 退出崩溃风险且需进程级加载，未列为单变量）；运动画面/录屏拖影/发丝闪烁动态未测（本轮仅冻结静态帧 + 帧时）；显存峰值/VRAM 未测；UI 文字清晰度未测（NoUI）；GPU 硬件时间戳/PresentMon 未测（口径为 game tick 墙钟间隔）。
- 建议：默认保留 A（TSR 100%）；B（TSR 67%）为性能候选开关（`-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=67`，仅运行时，不改默认配置/资产），实测 full +22% fps（avg 4.17→3.41ms，1.22×；p95 1.16×），代价是发丝/硬边轻微变软（静态帧未发现结构性问题）。是否把 67% 设为默认或做 75/85 折中，由用户按画质偏好决定；下轮可补动态/录屏拖影与 VRAM。

## 9. 验收（总控）

| 项 | 结果 | 依据 |
|---|---|---|
| 编译与测试 | PASS | build_and_test_cpp.ps1 -ExpectedMinTests 50：50/50，stdout `CPP build and automation checks succeeded.` |
| 功能：唯一变量生效 | PASS | 8 份日志 `r.ScreenPercentage=100/67`、perf 行 `screenpct=100.00/67.00`、`render_est=1920x1080/1286x724`；A/B 不变量 SHA1 一致（仅 screenpct/perf 差异） |
| 帧时测量有效 | PASS（口径=game tick 墙钟间隔） | `r.VSync=0`、`maxfps=0` 日志确认；A 4.17ms≈240Hz 但 B 292–293fps / B_face 300fps >240，排除全局刷新率钳制；`-unattended` 诊断一致（4.16 vs 4.17ms）；GPU 硬件时间戳未测 |
| 资源/画面完整 | PASS | 8/8 PNG 1920×1080（2.4–2.5MB）；A_vs_B full MAE 0.5433 / face 0.5615，亮度均值 +0.03，无破图/黑屏 |
| 正常退出 | PASS | 8/8 exit=0，shot=true，attempts=1，无超时/重试 |
| 视觉改善/画质保持 | FAIL（B 有轻微变软，未达"无代价"） | 总控实看：full 几乎相同；5× 头部/2× 发丝 B 细发丝与硬边略软（hair lap 0.878、全图 lap 0.933）；无锯齿/鬼影/色偏 |
| 保留 B 为默认 | FAIL（不保留为默认） | 保留 A（TSR 100%）为默认；B 作为性能候选（+22% fps，代价轻微变软），由用户决定是否采用或做 75/85 折中 |
| 动态/插帧/VRAM/UI 文字/其他超分后端 | SKIP | 未测（见 §8） |

QUALITY 一行记录：`2026-12-31 Round06 | 1920×1080 输出（TSR 100 → 67，内部 1920×1080 → 约 1286×724） | 唯一变量 r.ScreenPercentage 100→67（-CBJQUpscaler=tsr，r.VSync=0） | A=Evidence/quality/2026-12-31-round06-perf/A_full_1..3、B=B_full_1..3（+ A/B_face_1） | 帧时 avg 4.17→3.41ms（1.222×，fps +22.03%；p95 4.85→4.20ms，1.156×；face 4.17→3.33ms） | 8/8 exit=0（50/50 测试通过） | 保留 A 默认；B 性能候选（发丝/硬边轻微变软，待用户决定）`

## 10. 文件

- 本目录：`report.md`、`review_full_AB.jpg`、`review_face_AB.jpg`、`metrics.json`、`log_check.json`、`investigation.md`。
- 本地原始证据（不入 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round06-perf\`：A/B 8 组 PNG+log、`shots_run.json`、`metrics.json`、`log_check.json`、`review_*.jpg`、`investigation.md`、`report.md`、`build_and_test.log`、`diag_foreground.json`、`A_full_1_fg` 诊断目录。
- 代码/脚本：`f05028e`（`CBJQMainMenuGameMode.h/.cpp`、`run_lookdev_round06.ps1`、`make_lookdev_round06_board.py`、`check_lookdev_round06_logs.py`）。

## 11. 安全 / 隐私

- 无密钥、token、密码、账号信息；截图仅含自制游戏场景与角色，无未授权素材；本目录仅报告、压缩 JPG（314KB/338KB）与 JSON/调查文本，未提交原始大图。
