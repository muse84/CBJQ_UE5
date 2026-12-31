# Lookdev Round 01 — 正面补光 ×0.5 对照

- 日期：2026-12-31
- 代码版本：`c9ccb29` + `25e3c00`（大厅运行时开关与拍摄脚本；不改地图/默认资产）
- 问题：当前补光是否压平人物明暗？
- **结论：保留 A（基线），B 不保留。** 正面补光组 ×0.5 只让画面轻微整体变暗（角色区域平均亮度 −1.7%～−2.7%，暗色胸甲 −7.8%），未观察到发束分层、脸颊/下颌明暗或眼窝层次的可辨改善；暗衣结构仍清楚；脚底接触感无变化。睁眼正脸补充复查（见下文）结论一致：补光线关闭，保留 A。

## 固定条件（Verified，来自本轮运行日志）

| 项 | 值 |
|---|---|
| 关卡 / 样本 | `L_Main` 大厅，`girl001` / 默认服装 `skin01101`，背景 `bg=001`（2D 背景平面） |
| 实际材质 | `lobby_mat applied=3 source=SkinC/weak`（3 个槽位，默认试点） |
| 输出 / 内部尺寸 | 1920×1080 原生 PNG；viewport `1920x1080`；`r.ScreenPercentage=100`；`-CBJQUpscaler=tsr` |
| UI | 隐藏（`-CBJQMainShotNoUI`） |
| 姿势 | 冻结在 t=0.8s：body `girl001_show_stand01`，face `girl001_dlg_rest_idle01`；程序化 idle 时间=0.8，blink/saccade 关闭（`preset_frozen=1 frozen_t=0.800`） |
| 曝光 / 后处理 | PPV unbound：bloom 0.10/阈值 0.75，vignette 0.30，exposure bias 0.25，min=max 1.0，saturation 1.12，contrast 1.29，white temp 6000，indirect 0.8；**0 个 SkyLight** |
| 灯光（运行时 6 盏 Movable 方向光） | MainKeyWarm 4.4 @(420,−40,260) p3；**MainFillCool 1.9 @(360,260,180) p0**；**MainFillWarm 1.5 @(380,−320,160) p1**；MainRimCyan 4.2 @(−340,180,250) p2；MainRimWarm 2.8 @(−300,−220,230) p4；MainTop 1.5 @(0,0,400) p5。运行时 actor 名 `DirectionalLight_3/4/5/6/9/10`，按构建坐标匹配，不依赖名字 |

机位（A/B/A2 三组日志逐位一致）：

| 机位 | 相机 | 参数 |
|---|---|---|
| full（默认机位） | loc (500, 40, 148)，rot P=−6.370 Y=175.426，FOV 38 | 与主界面大厅默认相机一致 |
| half（半身） | loc (374.368, 55.678, 120.611)，rot P=0 Y=170.241，FOV 35 | center (5.049,119.201,120.611)，height 95.7064，frac 0.72，dist 374.74 |
| face（正脸） | loc (173.200, 91.093, 153.337)，rot P=0 Y=170.241，FOV 35 | center (−0.025,120.888,153.337)，height 29.9266，frac 0.48，dist 175.77；隐藏 WeaponMesh（数值已按 round01 A/B/A2_face.log 实查更正） |

## 唯一变量（Verified，B 组日志）

`-CBJQMainFillScale=0.5` 运行时覆盖（仅作用于场景实例，不写回资产）：

- `DirectionalLight_4`（MainFillCool @360,260,180）：**1.9000 → 0.9500**（mobility=Movable，runtime 回读 0.9500）
- `DirectionalLight_5`（MainFillWarm @380,−320,160）：**1.5000 → 0.7500**（runtime 回读 0.7500）
- `lookdev_fill_summary scale=0.500 matched=2`；主光、轮廓光、顶部灯、环境、相机、后处理、材质均未变。
- 恢复核对：A2 新进程日志 `lookdev_light` 显示 1.9000 / 1.5000（默认值恢复）。

## 客观结果

全图差异（MAE 0–255；A2 = 恢复后与 A 同条件重拍，作为噪声下限）：

| 机位 | A vs B MAE | A vs A2 MAE | A vs B changed>4 | A vs B changed>20 | A vs A2 changed>4 |
|---|---|---|---|---|---|
| full | 0.8492 | 0.2812 | 4.556% | 0.200% | 0.060% |
| half | 1.1607 | 0.3616 | 8.194% | 0.324% | 0.215% |
| face | 1.6813 | 0.3447 | 12.517% | 0.617% | 0.190% |

B 与 A 的差异是重复噪声的 2.5～4.9 倍 → 灯光覆盖确实生效；A2 与 A 亮度差 ≤0.02。

区域平均亮度（L，0–255；固定裁切框见 `region_stats.json`）：

| 区域 | A | B | A2 | B−A |
|---|---|---|---|---|
| 全身角色框 (full) | 182.05 | 178.85 | 182.05 | −1.76% |
| 半身角色框 (half) | 186.71 | 183.49 | 186.70 | −1.72% |
| 面部皮肤+头发 (face) | 195.97 | 190.69 | 195.94 | −2.69%（std 63.19→63.08；p5/p50/p95 5/222/239→4/218/235） |
| 暗色胸甲区 (face) | 114.46 | 105.49 | 114.42 | −7.84%（p50 94→80；p5 11→8；p95 232→228） |

## 主观评价（总控实际看图）

审图文件：`board_AB.jpg`、`full_AB.jpg`、`half_AB.jpg`、`face_AB.jpg`、`detail_full.jpg`、`detail_half_upper.jpg`、`detail_half_lower.jpg`、`detail_face.jpg`（含 B−A ×4 差值面板）。

- **全身**：A/B 肉眼几乎一致，B 整体略暗。白发高光仍接近白场，发束分层无可辨变化；深色服装（黑/紫/黄）结构 A/B 都清楚；**脚底接触感无变化**（背景为 2D 平面、无真实地面投影；本轮未动地面）。
- **半身**：同上；皮肤、服装层次无可辨改善，B 略暗。
- **面部**：脸颊腮红、下颌与颈部阴影 A/B 很接近；B 略暗（皮肤+头发区 −2.7%），阴影未显著加深（std 不变），亮部仍偏平。**眼窝**：默认待机面部动画 `girl001_dlg_rest_idle01` 为闭眼，本组无法判断（Unknown）；已用睁眼 clip 补充复查，见下节。
- **暗衣**：B 胸甲/绑带等暗部更深（−7.8%），结构仍清楚，未丢细节。

## 补充：睁眼正脸复查（补光收尾，2026-12-31）

- 目的：补上首轮唯一未决项「眼窝层次」。新增默认关闭的运行时开关 `-CBJQMainFaceClip=<suffix>`（只覆盖脸部动画，身体保持原逻辑，默认行为不变）。
- 脸部 clip：`girl001_dlg_stand01`（探针图确认双眼睁开、眼睑/眼窝可见；仅试此 1 个 clip）。
- 条件与首轮 face 机位相同：`L_Main`、`girl001`/`skin01101`、`SkinC/weak`、1920×1080 原生 TSR 100%、无 UI、姿势冻结 0.8s、`preset_frozen=1 frozen_t=0.800`；相机日志三组逐位一致：center (−0.025,120.888,153.337)，height 29.9266，frac 0.48，dist 175.77，loc (173.200,91.093,153.337)，rot Y=170.241，FOV 35（与 round01 face 实际日志一致）。
- 唯一变量：B 组 `-CBJQMainFillScale=0.5`，日志回读 `DirectionalLight_4 1.9000→0.9500`、`DirectionalLight_5 1.5000→0.7500`，`matched=2`；A/A2 为 1.9000/1.5000。
- 运行：A/B/A2 三张 1920×1080 PNG，均 exit=0（20.3 / 18.8 / 18.9 s，无重试）。
- 指标（`openeye_metrics.json`）：A vs B MAE 1.8556 / PSNR 34.35 dB / changed>4 12.519% / changed>20 0.683%；A vs A2 MAE 0.3644 / PSNR 50.07 dB / changed>4 0.175% / changed>20 0.004%；B vs A2 MAE 1.8402。B 与 A 差异约为重复噪声的 5.1 倍，灯光覆盖生效。
- 总控审图（`openeye_face_AB.jpg`：A | B | B−A×4）：双眼睁开、可见眼窝/眼睑；A/B 肉眼接近，B 仅整体略暗；眼窝与眼睑明暗层次无可见改善，脸颊/下颌同样无改善。
- 结论：眼窝项由 Unknown 补测为「B 无改善」；**补光线关闭，保留 A**。剩余未测：帧时；睁眼 clip 只测 1 个。

## 判断（按 docs/LOOKDEV.md 判据）

- "B 在全身距离已有改善"不成立：无可见改善，只是轻微变暗 → **保留 A**。
- 已排除"灯没改/没生效"：运行时灯值回读一致、A/B 差异显著高于 A/A2 噪声、材质 `SkinC/weak` 3 槽生效。
- 观察（Derived，未验证）：高调白背景 + 主光 4.4 / 轮廓光 4.2 / 顶部 1.5 + 曝光偏置 0.25 可能是整体偏亮、白发高光平的主因；补光 ×0.5 不足以改变。下一轮若继续光照方向，可由用户决定是否测试主光/顶部/曝光（本轮不做）。

## 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译 + 50 C++ 测试） | PASS | `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 50` 成功 |
| 资源完整 | PASS | 9/9 PNG 1920×1080（2.3–2.5 MB） |
| 正常退出 | PASS（含 1 次重试） | 最终 9/9 exit=0；首轮 `A2_full` exit=3（D3D12 RHI crash：BackBuffer0 拷贝 8×8→1920×1080），同参数重试 1 次 exit=0，见 `shots_run.json` 的 `retryNote` |
| 唯一变量 | PASS | 仅两盏补光强度 ×0.5，日志 before/after/runtime 一致 |
| 恢复默认 | PASS | A2 日志 1.9/1.5；A vs A2 MAE 0.28–0.36，亮度差 ≤0.02 |
| 近景机位 | PASS（重拍后） | 首次拍摄在拍摄帧才切相机，被 TSR/运动模糊拖成糊图；改为开拍前 1.5s 定位并重拍，最终图清晰、机位日志三组一致 |
| SKIP | — | 其他发色/服装复查、材质实验、AI 皮肤重绘、DLSS 5 NR、大规模资产修改（按本轮范围不做） |
| 睁眼补测 | PASS（补测完成，B 无改善） | 3/3 exit=0；唯一变量与相机一致；眼窝层次 B 无可见改善 → 保留 A |
| BLOCKED / Unknown | — | 帧时（未测）；睁眼 clip 仅测 1 个（`dlg_stand01`） |

## QUALITY.md 一行记录

2026-12-31 / c9ccb29+25e3c00 / 1920×1080 原生 TSR 100% / 唯一变量：正面补光组 MainFillCool 1.9→0.95 + MainFillWarm 1.5→0.75（×0.5 运行时） / A、B 原始图 `Evidence/quality/2026-12-31-round01/`（本地），对比图 `docs/screens/lookdev/round01/` / 帧时未测 / 退出 9/9 exit=0（含 1 次重试） / 保留 A（B 只轻微变暗，无可见改善）。
补充（睁眼脸 `dlg_stand01`）：A/B/A2 3/3 exit=0，A vs B MAE 1.8556、A vs A2 0.3644；眼窝无可见改善；原始图 `Evidence/quality/2026-12-31-round01-openeye/`，对比图 `openeye_face_AB.jpg`；保留 A。

## 文件

- 本目录：`report.md`、`board_AB.jpg`、`full_AB.jpg`、`half_AB.jpg`、`face_AB.jpg`、`detail_full.jpg`、`detail_half_upper.jpg`、`detail_half_lower.jpg`、`detail_face.jpg`、`metrics.json`、`region_stats.json`、`openeye_face_AB.jpg`、`openeye_metrics.json`
- 本地原始（不入 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round01\`（A/B/A2 × full/half/face 的 PNG + `.log` + `shots_run.json`）；`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round01-openeye\`（A/B/A2 face 睁眼 PNG + `.log` + `shots_run.json` + `probe\`）

## 安全 / 隐私

仅使用项目自制/原有素材（游戏内角色、场景与 UI 资源），无新增外部素材；无密钥、token、密码或个人信息；未改默认预设或地图资产。外部审图完成后等待下一轮方向决定，本轮不自动开始下一轮。
