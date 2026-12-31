# Lookdev Round 04 — 头发与眼睛：头发 Roughness 0.36→0.52

- 日期：2026-12-31
- 代码版本：`255aa86` + 本轮提交（大厅运行时开关与对照脚本；不改地图/默认资产）
- 方向：`docs/LOOKDEV.md` 后续顺序第 3 步「头发与眼睛」
- 问题：`girl001/skin01101` 头发为 Masked/Lit（`M_Char_Hair_V2`，Roughness 0.36 / Specular 0.6 / Anisotropy 0.7 / BacklightStrength 0.06 / HairFineStrength 0.45）；把头发 Roughness 提到 0.52，能否让白发亮部出现更清楚的发束层次？
- **结论：可测但不可见的弱正向，暂不保留。** 三个头发槽 `Roughness 0.360→0.520` 运行时生效（日志回读一致，applied=3），头发 ROI 亮度 B−A +0.62/+0.40/+0.32（约为 A/A2 噪声的 6–11 倍），但幅度 <0.3%；全图 MAE 与 A/A2 噪声同量级；总控审图正常距离及 2× 放大 A/B 肉眼几乎一致，无过亮/塑料感，也无可见层次提升。有新证据（头发参数真实有效、变化集中在头部受光右侧），按计划再做一次同开关更强值（Roughness 0.20）单变量对照；若仍无可见层次则停止头发粗糙度方向，转 Round 05「皮肤」。

## 基线调查（Verified，详见 `investigation.md`）

- **眼睛已是大厅默认 V4 试点**：`r.CBJQ.PilotEye` 默认值 1，`ApplyOperativeVisuals` 把 `girl001_eye01_inst` 槽替换为 `/Game/CBJQ/RealismPilot/Eye/MI_girl001_eye01_V4_inst`（ClearCoat；V4 相对 V3 已调 10 个标量：Parallax 1.67 / Detail 0.75 / Wet 0.42 / ClearCoat 0.65 / CCRough 0.045 / Catchlight 0 等，已有 `default_v4` 对比证据）。本轮 9 份日志均有 `CBJQ_REALISM_PILOT eye=1 slot=0 id=girl001 slot_name=girl001_eye01_inst mi=.../MI_girl001_eye01_V4_inst`；因此本轮不新增眼睛开关，眼睛作对照（未被覆盖）。
- **头发 3 槽**：`girl001_hair01_inst`、`girl001_hair01_inst_2`、`girl001_hair01_shadow_inst` → MI `MI_UpgradePBR_girl001_hair01_inst` / `_inst_2` / `_shadow_inst`，父 `M_Char_Hair_V2`（MSM_DEFAULT_LIT / BLEND_MASKED / two-sided，**不是 Unlit，标量有效**）；当前 Roughness 0.36、Specular 0.6、Anisotropy 0.7、BacklightStrength 0.06、HairFineStrength 0.45。`hair01_shadow` 槽对应画面具体部位：Unknown（已一并覆盖并单独记日志）。

## 固定条件（Verified，来自本轮运行日志与 `log_check.json`）

| 项 | 值 |
|---|---|
| 关卡 / 样本 | `L_Main` 大厅，`girl001` / `skin01101`，背景 `bg=001` |
| 实际材质 | `lobby_mat applied=3 source=SkinC/weak`；眼睛 `PilotEye=1` → `MI_girl001_eye01_V4_inst` |
| 输出 / 内部尺寸 | 1920×1080 原生 PNG；`r.ScreenPercentage=100`；`-CBJQUpscaler=tsr` |
| UI | 隐藏（`-CBJQMainShotNoUI`） |
| 姿势 | 冻结 t=0.8s：body `girl001_show_stand01`；face 用 `-CBJQMainFaceClip=dlg_stand01`（睁眼，`lookdev_faceclip=dlg_stand01 source=begin_play`）；`preset_frozen=1 frozen_t=0.800` |
| 曝光 / 后处理 | PPV unbound：bloom 0.10/阈值 0.75，vignette 0.30，exposure bias 0.25，min=max 1.0，saturation 1.12，contrast 1.29，white temp 6000，indirect 0.8；0 个 SkyLight |
| 灯光（6 盏 Movable 方向光） | MainKeyWarm 4.4 @(420,−40,260) p3；MainFillCool 1.9 @(360,260,180) p0；MainFillWarm 1.5 @(380,−320,160) p1；MainRimCyan 4.2 @(−340,180,250) p2；MainRimWarm 2.8 @(−300,−220,230) p4；MainTop 1.5 @(0,0,400) p5 |
| 其他开关 | 未传 FillScale / ContactShadow / OutfitWeaponMetallic / OutfitLeatherRoughness（均保持默认关闭） |

机位（A/B/A2 三组日志一致）：

| 机位 | 相机 | 参数 |
|---|---|---|
| full（默认机位） | loc (500, 40, 148)，rot P=−6.370 Y=175.426，FOV 38 | 与主界面大厅默认相机一致 |
| half（半身） | center (5.135,119.702,119.643)，height 95.7064，frac 0.72，FOV 35，dist 374.74 | loc (374.455, 56.179, 119.643)，rot Y=170.241 |
| face（正脸，隐藏武器） | center (−0.025,120.888,153.337)，height 29.9266，frac 0.48，FOV 35，dist 175.77 | loc (173.200, 91.093, 153.337)，rot Y=170.241 |

## 唯一变量（Verified，B 组日志）

`-CBJQMainOutfitHairRoughness=0.52` 运行时覆盖（仅场景实例，不写回资产）：

- `ApplyLobbyMaterials()` 末尾遍历 Body 网格材质，按名称含 `hair01` 匹配 3 个头发槽，读 `Roughness` before=0.360 → `UMaterialInstanceDynamic::Create` → 只 `SetScalarParameterValue("Roughness", 0.52)` → `SetMaterial` → 回读 after=0.520；MID 存 `UPROPERTY` 数组 `OutfitHairMIDs` 防 GC；眼睛/皮肤/服装/武器/灯光/相机均未动。
- 日志（每个机位 3 行 + 汇总）：
  - `lookdev_hair slot=girl001_hair01_inst mi=MI_UpgradePBR_girl001_hair01_inst param=Roughness before=0.360 after=0.520 runtime=mid applied=1`
  - `lookdev_hair slot=girl001_hair01_inst_2 mi=MI_UpgradePBR_girl001_hair01_inst_2 ... before=0.360 after=0.520 ...`
  - `lookdev_hair slot=girl001_hair01_shadow_inst mi=MI_UpgradePBR_girl001_hair01_shadow_inst ... before=0.360 after=0.520 ...`
  - 汇总：`arg=0.520 target=hair_param_roughness on=1 applied=3`；A/A2：`arg=0.000 ... on=0 applied=0`，无 MID 行。
- 不变量核对（`log_check.json`，`ok=true`）：full/half/face 各自 A/B/A2 的 `lookdev_light`×6、`lookdev_ppv`、`lookdev_scene`、`lookdev_space`、`lookdev_cam`、`lookdev_faceclip`、`lobby_mat`、`apply`、`state=enter`、`lookdev_shot`、`bg`、`bg_plane`、`lookdev_outfit`（2 行全 0）、`CBJQ_CHARACTER_LIFE`、`CBJQ_HOUSE_ANIM`、`CBJQ_REALISM_PILOT` 归一化逐行一致（SHA1 相同）；唯一不同组为 `lookdev_hair`。9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 客观结果

全图差异（MAE 0–255；A2 = 关闭开关后同条件重拍，作为噪声下限）：

| 机位 | A vs B MAE | A vs A2 MAE | A vs B PSNR | A vs B changed>4 | A vs B changed>20 |
|---|---|---|---|---|---|
| full | 0.3646 | 0.3522 | 49.14 dB | 0.284% | 0.009% |
| half | 0.3438 | 0.3642 | 49.72 dB | 0.258% | 0.008% |
| face | 0.3931 | 0.3439 | 47.42 dB | 0.576% | 0.026% |

- 严格强差异框（|gray|≥25）：三个机位均为空（变化为发丝级弥散光泽）。24px 噪声门控块差异框落在头部受光右侧：full `[744,192,816,264]`、half `[960,240,1080,360]`、face `[960,504,1224,720]`。
- ROI 亮度（A→B，ΔB−A 与 A2 噪声）：
  - full hair `[680,120,800,214]`：207.804→208.423，**+0.619**（噪声 +0.103）；MAE A−B 1.071 vs A−A2 0.741
  - half hair `[875,170,1060,285]`：207.606→208.008，**+0.402**（噪声 +0.037）；MAE 0.912 vs 0.656
  - face hair `[745,300,1195,555]`：213.187→213.504，**+0.317**（噪声 −0.024）；MAE 0.690 vs 0.433
  - 眼睛 ROI（未被覆盖，含刘海抖动）：full `[710,216,764,242]` +0.201（噪声 +0.018）；half `[905,285,1020,325]` +0.663（+0.041）；face `[870,560,1075,625]` +0.617（−0.037）
  - 皮肤控制区：full +0.029（+0.036）；half −0.016（+0.015）；face +0.253（−0.002，MAE 0.881 vs 0.717）
- 运行：9/9 exit=0、attempts=1、无重试、单次 18.8–19.5 s；9 张 1920×1080 PNG。

## 主观评价（总控实际看图）

审图文件：`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`（A | B | B−A×4 + 头发 2×、眼睛 2×/4×、皮肤控制 2×）。

- **全身距离**：A/B 正常观看无差别；差异面板仅角色轮廓与头发边缘极弱信号；背景/服装/武器无变化。
- **半身距离**：同样无差别；2× 头发裁切 A/B 几乎一致，仅受光侧右缘发丝有极细差异。
- **正脸距离**：睁眼可见（`dlg_stand01`）；2× 头发 A/B 几乎一致，发束高光仍近白场，无成片高光收缩/扩张；眼睛（V4 默认）与皮肤对照 A/B 相同；无过亮、无塑料感、无不自然。
- **整体**：Roughness 提高 0.16 只带来极轻微的整体提亮（<0.3%），没有形成可见的发束层次；幅度不足以判断「粗糙度提高」方向是否有效。

## 判断（按 docs/LOOKDEV.md 判据）

- 头发层次：B 有可测的弱正向变化，但**未达到可见改善** → **暂不保留为最终候选**（开关保持默认关闭）。
- 有新证据（头发参数真实有效、变化在头部受光右侧、方向可测），允许同开关做一次更强值对照：`-CBJQMainOutfitHairRoughness=0.2`（Roughness 0.36→0.20，其余不变）。若仍无可见层次或出现塑料感/过亮，则停止头发粗糙度方向，转 Round 05「皮肤」。
- 未测 / 局限：`hair01_shadow` 槽对应部位 Unknown；头发 Specular/Anisotropy/BacklightStrength、眼睛参数未测；只测 1 个角色/时装/场景；帧时未测。

## 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译 + 50 C++ 测试） | PASS | `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 50` 输出 `CPP build and automation checks succeeded.`，50/50 |
| 资源完整 | PASS | 9/9 PNG 1920×1080（A/B/A2 × full/half/face） |
| 正常退出 | PASS | 9/9 exit=0，attempts=1，无重试，18.8–19.5 s |
| 唯一变量 | PASS | 仅 B 组 `-CBJQMainOutfitHairRoughness=0.52`（3 头发槽 MID 仅 Roughness）；日志不变量 SHA1 三组一致 |
| 恢复默认 | PASS | A2 `on=0 applied=0`，无 MID；A vs A2 MAE 0.3522/0.3642/0.3439 |
| 眼睛/皮肤对照不变 | PASS | 眼睛槽未被覆盖（`PilotEye=1` V4 三组一致）；皮肤控制区在噪声内 |
| 强差异框定位（|gray|≥25） | FAIL | 三机位均为空，变化为发丝级弥散光泽，改用噪声门控块定位 |
| 头发可见层次改善 | FAIL（弱正向） | ROI 亮度 +0.62/+0.40/+0.32（<0.3%），正常距离及 2× 无可见层次 → 暂不保留，追加 0.20 对照 |
| 换样本复查 | SKIP | 待强度确定后再做 |
| BLOCKED / Unknown | — | `hair01_shadow` 槽部位未知；帧时未测；仅 1 个角色/时装/场景 |

## QUALITY.md 一行记录

2026-12-31 / 255aa86+本轮 / 1920×1080 原生 TSR 100% / 唯一变量：运行时 3 头发槽 `MI_UpgradePBR_girl001_hair01_inst`、`_inst_2`、`_shadow_inst` Roughness 0.36→0.52（`-CBJQMainOutfitHairRoughness=0.52`） / A、B 原始图 `Evidence/quality/2026-12-31-round04-hair-eye/`（本地），对比图 `docs/screens/lookdev/round04/` / 帧时未测 / 退出 9/9 exit=0 / 弱正向不可见，暂不保留，追加 0.20 单变量对照。

## 文件

- 本目录：`report.md`、`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`、`metrics.json`、`log_check.json`、`investigation.md`
- 本地原始（不入 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round04-hair-eye\`（A/B/A2 × full/half/face 的 PNG + `.log`、`shots_run.json`、`metrics.json`、`log_check.json`、`hair_eye_probe.json`、`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`）
- 脚本：`Pipeline/run_lookdev_round04.ps1`、`Pipeline/make_lookdev_round04_board.py`、`Pipeline/check_lookdev_round04_logs.py`、`Pipeline/ue/probe_round04_hair_eye.py`

## 安全 / 隐私

仅使用项目既有素材（角色与现有材质实例；MID 仅运行时生成，不落盘）；无新增外部素材；无密钥、token、密码或个人信息；未改地图/默认预设。

## 补充：Roughness 0.20 对照（Round 04-2）

同一开关 `-CBJQMainOutfitHairRoughness=0.2`（Roughness 0.360→0.200，3 头发槽回读一致 applied=3），其余条件与首轮完全一致（1920×1080、TSR 100%、无 UI、freeze 0.8、`-CBJQMainFaceClip=dlg_stand01`、A/B/A2 × full/half/face）。

- 运行与日志：9/9 exit=0，attempts=1，无重试，18.5–19.5 s；`log_check_020.json` ok=true（A/A2 `on=0 applied=0` 无 MID；B 3 槽 `before=0.360 after=0.200 runtime=mid applied=1`，汇总 `arg=0.200 target=hair_param_roughness on=1 applied=3`；除 `lookdev_hair` 外不变量 SHA1 三组一致；`Failed to compile`=0、`LogMaterial: Error`=0）。
- 全图差异：A vs B MAE full 0.3497 / half 0.3837 / face 0.1874（A vs A2 噪声 0.2394 / 0.3488 / 0.3570）；changed>4 0.222% / 0.276% / 0.029%，changed>20 0.009% / 0.009% / 0.003%；严格强差异框（|gray|≥25）三个机位均为空。24px 噪声门控块：full `[720,192,816,240]`、half `[888,264,912,360]`、face `[1056,552,1224,720]`。
- 头发 ROI（与首轮同框）：Δluma B−A full −0.180 / half −0.196 / face −0.161（首轮 0.52 为 +0.619 / +0.402 / +0.317，方向相反，幅度均 <0.3%）；头发 ROI MAE A−B 0.951 / 0.958 / 0.431 vs A−A2 0.575 / 0.561 / 0.450（full/half 约 1.7× 噪声，face 在噪声内）。眼睛/皮肤控制 ROI 与 A−A2 同量级。
- 审图（`review_020_full_AB.jpg`、`review_020_half_AB.jpg`、`review_020_face_AB.jpg`）：full/half 正常距离不可辨；face 2× 头发 A/B 肉眼一致，仅 B−A×4 面板出现比 0.52 稍多但仍属边缘级的发丝细线，无成片高光/层次变化；无过亮、无塑料感；睁眼眼睛（V4 默认）与皮肤不变。
- 判断：Roughness 0.52 与 0.20 两端均属可测不可见的弱变化，**头发 Roughness 方向连续两轮无可见收益 → 停止，不保留候选**（开关默认关闭保留）；下一步 Round 05「皮肤」。

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译 + 50 C++ 测试） | PASS（沿用首轮） | 本轮无代码改动，复用首轮构建结果 50/50 |
| 资源完整 | PASS | 9/9 PNG 1920×1080 |
| 正常退出 | PASS | 9/9 exit=0，无重试，18.5–19.5 s |
| 唯一变量 | PASS | 仅 B 组 HairRoughness=0.2；不变量 SHA1 一致 |
| 恢复默认 | PASS | A2 on=0 applied=0 无 MID |
| 强差异框定位（|gray|≥25） | FAIL | 三机位均为空 |
| 头发可见层次改善 | FAIL（弱正向不可见） | 头发 ROI Δ −0.16～−0.20（<0.3%），2× 无可见层次 → 停止方向 |
| 换样本复查 | SKIP | 方向已停止 |

QUALITY 一行记录（Round 04-2）：

2026-12-31 / 2bbba25+本轮 / 1920×1080 原生 TSR 100% / 唯一变量：运行时 3 头发槽 Roughness 0.36→0.20（`-CBJQMainOutfitHairRoughness=0.2`） / A、B 原始图 `Evidence/quality/2026-12-31-round04-hair-eye-020/`（本地），对比图 `docs/screens/lookdev/round04/` / 帧时未测 / 退出 9/9 exit=0 / 弱正向不可见，头发 Roughness 方向停止。

补充文件：`review_020_full_AB.jpg`、`review_020_half_AB.jpg`、`review_020_face_AB.jpg`、`metrics_020.json`、`log_check_020.json`；本地原始 `Evidence/quality/2026-12-31-round04-hair-eye-020/`（9 PNG + `.log`、`shots_run.json`、`metrics.json`、`log_check.json`、`investigation.md`、审图 JPG）。脚本复用首轮（已参数化 `-HairRoughness`/`--out-dir`/`--roughness`，默认 0.52 行为不变）。
