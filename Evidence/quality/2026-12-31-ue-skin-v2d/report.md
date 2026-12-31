# Round UE-skin-v2d：毛孔贴图频率减半（PoreTiling/FinePoreTiling ×0.5）A/B/A2

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`ec8b163`（v2c 已推送：sRGB 修正永久保留 + WarmTint 开关已入库；工作区干净开始）。未改 docs/、未改资产（5 张蒙版贴图保持永久 srgb=False）、未 commit/push。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2d\`。

## 1. 变量与推导

- 基线：sRGB 蒙版修正永久生效（RoughC_weak/OilMask/Blood 按线性采样）+ 默认 WarmTint (0.990,0.900,0.860)。
- 材质的毛孔法线接线（`Evidence/quality/2026-12-31-ue-skin-v2/skin_graph_probe.json`）：`Normal = normalize(NormalTex + PoreStrength * PoreNormalTex(UV*PoreTiling) + FinePoreStrength * FinePoreNormalTex(UV*FinePoreTiling))`；PoreNormal/FinePore 源 512×512，`PoreStrength` face 1.2 / body 1.2，`FinePoreStrength` face 0.80 / body 0.75。
- 现状频率：face `PoreTiling=12`、`FinePoreTiling=14`；body `PoreTiling=14`、`FinePoreTiling=16`（MI 实读，日志 before 值一致）。在 1080p 大厅机位脸宽约 120 px（full）/190 px（face 机位），512 px 毛孔贴图以 12–16 次/UV 平铺后纹素密度远高于 1 texel/px，三线性 mip 采样把毛孔法线平均趋平（加上基础法线被加法归一化稀释到 ~1/3、NormalStrength 缩放），因此实景看不到毛孔（v2 调查结论）。
- 本轮唯一变量：`PoreTiling` 与 `FinePoreTiling` 各乘 0.5（同一概念：毛孔 UV 频率减半）→ face 12→6 / 14→7；body 14→7 / 16→8（代码以运行时 before 值 ×0.5，若实际不同按实际；读回证实与上述一致）。只改这两个标量，其他参数/贴图/开关不变。
- 预期：UV 频率减半让毛孔特征在屏幕上放大 2×，使 mip 后仍保留部分法线细节 → 1080p 脸部/身体纹理（高频能量/梯度）可测增加、3× 脸部裁切可见毛孔；若 6/7 仍不足，则实测无可见效果（假设检验）。

## 2. 开关与实现

- 开关：`-CBJQMainSkinPoreTiling=<0..1>`（`CBJQMainMenuGameMode.cpp` `BeginPlay` 解析，`FMath::Clamp(0,1)`；0/缺省=关闭，不建 MID/不 SetMaterial）。B 组传 `1`。
- 实现：`CBJQMainMenuGameMode.h/.cpp` 新增 `OutfitSkinPoreTiling`、`UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinPoreTilingMIDs`；`ApplyLobbyMaterials()` 末尾（WarmTint 块之后）对 3 个皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`，SkinC/weak MI）按槽名规则建 MID，读 before `PoreTiling`/`FinePoreTiling` → `SetScalarParameterValue(..., before*0.5f)` → `SetMaterial` → 读 after；每槽 2 行日志 + 1 行汇总；MID 入数组防 GC。
- 日志实录（`B_face.log`，9 份一致）：
  - body：`slot=girl001_body00_inst mi=MI_UpgradePBR_girl001_body00_inst param=PoreTiling before=14.000 after=7.000 runtime=mid applied=1 ...`；`param=FinePoreTiling before=16.000 after=8.000 ...`
  - face01_inst / face01_inst_2：`param=PoreTiling before=12.000 after=6.000 ...`；`param=FinePoreTiling before=14.000 after=7.000 ...`
  - 汇总：`CBJQ_MAIN lookdev_skin arg=1.000 target=skin_poretiling on=1 applied=3 unit=girl001 outfit=skin01101`
- A/A2：仅 `arg=0.000 target=skin_poretiling on=0 applied=0`，无 MID 行、无 `param=PoreTiling/FinePoreTiling`。
- 旧开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint）全部 `on=0 applied=0`，本轮未传。

## 3. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 2026-12-31T15:16:18 / finishedAt 15:16:50，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（`build_stdout.txt`）。

## 4. 拍摄（A/B/A2 × full/half/face，9 次全 exit=0，无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2d.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2d`、`-SkinPoreTiling 1`）。公共参数与 v2c 完全一致：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`；仅 B 追加 `-CBJQMainSkinPoreTiling=1`；无其他实验开关。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 19.1 | 1 | true | — |
| A_half | 0 | false | 19.3 | 1 | true | — |
| A_face | 0 | false | 19.8 | 1 | true | — |
| B_full | 0 | false | 19.4 | 1 | true | — |
| B_half | 0 | false | 18.8 | 1 | true | — |
| B_face | 0 | false | 18.8 | 1 | true | — |
| A2_full | 0 | false | 18.8 | 1 | true | — |
| A2_half | 0 | false | 19.3 | 1 | true | — |
| A2_face | 0 | false | 18.9 | 1 | true | — |

9 张 PNG 均 1920×1080（2,432,057–2,495,709 B）；总 wall 172.2 s；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines；无 exit=3 崩溃/重试。

## 5. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2d_logs.py`，ok=true）

- 每 preset 内 A/B/A2 不变量组逐行一致、SHA1 相同：`lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4, r.SSS.*)、`cmdline`/`upscaler`（剥离输出路径与 `-CBJQMainSkinPoreTiling=1` 后逐行一致）。
- 唯一不同组：`lookdev_skin`（A/A2 6 行汇总；B 6 行汇总 + 6 行 MID = 12 行）。
- `skin_check`（full/half/face 全 True，ok=true）：A/A2 新开关 off 且无 `param=PoreTiling/FinePoreTiling`；B_summary `arg=1.000 target=skin_poretiling on=1 applied=3`；B_no_failure（7 行、无 applied=0）；动态解析 6 行 MID：3 槽 × 2 参数 before 实读与预期一致（face 12.000/14.000，body 14.000/16.000）且 `after == before*0.5`（6.000/7.000，7.000/8.000）；A/B/A2 旧皮肤开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint）与 hair/leather/weapon 全 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组命中。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 6. 指标（`metrics.json`，0–255；含皮肤 ROI Δluma/std/p05/p95/luma≥250、梯度均值/高通 std 局部对比度、24px 门控块）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.3472 | 50.26 | 0.181% | 0.003% | null |
| full | A vs A2 | 0.3348 | 50.69 | 0.162% | 0.002% | null |
| full | B vs A2 | 0.2881 | 51.70 | 0.095% | 0.002% | null |
| half | A vs B | 0.3669 | 50.26 | 0.118% | 0.003% | null |
| half | A vs A2 | 0.3573 | 49.54 | 0.235% | 0.010% | null |
| half | B vs A2 | 0.3875 | 48.70 | 0.295% | 0.014% | null |
| face | A vs B | 0.2958 | 51.35 | 0.111% | 0.003% | null |
| face | A vs A2 | 0.1220 | 56.17 | 0.007% | 0.000% | null |
| face | B vs A2 | 0.2909 | 51.45 | 0.110% | 0.003% | null |

### 6.2 皮肤 ROI 与服装控制区

局部对比度定义：`grad_mean_abs` = ROI 内中心差分 luma 梯度幅值均值；`highpass_std` = luma 减 3×3 均值滤波后的标准差。

| 预设 | ROI | 框 | A luma/std/p05/p95/≥250% / grad / hp | B−A Δluma/Δstd/Δp05/Δp95/Δ≥250% / Δgrad% / Δhp% | A2−A Δluma / Δgrad% / Δhp% | MAE A-B / A-A2 / B-A2 | ROI chg>4 / max\|gray\| |
|---|---|---|---|---:|---|---|---|
| full | face_skin | [722,215,750,238] | 225.739/9.829/200/233/0% / 3.8018 / 5.3832 | +0.110/−0.265/+0.85/0/0 / **−3.25% / −7.03%** | +0.017 / −1.98% / −4.37% | 0.792 / 0.684 / 0.574 | 0.62% / 7 |
| full | body_skin | [630,600,700,740] | 218.514/19.929/186/234/0% / 2.7332 / 4.6192 | −0.040/+0.028/−1/0/0 / **+0.11% / −0.13%** | −0.023 / −0.01% / +0.21% | 0.862 / 0.712 / 0.710 | 1.15% / 20 |
| full | outfit_control | [660,300,760,420] | 100.905/70.940/15/226/0% / 19.2901 / 18.7815 | +0.015/−0.031/+1/0/0 / −0.24% / −0.71% | +0.063 / −0.37% / −1.29% | 0.719 / 0.655 / 0.451 | 3.03% / 27 |
| half | face_skin | [930,310,1005,338] | 187.129/81.948/0/236/0% / 10.4244 / 15.2651 | +0.062/−0.037/0/0/0 / **−0.07% / +0.36%** | −0.011 / −0.73% / −1.90% | 1.092 / 1.010 / 1.234 | 1.81% / 60（TSR 边缘） |
| half | body_skin | [800,900,875,1060] | 217.512/13.280/190/231/0% / 1.5230 / 1.8992 | −0.070/+0.108/0/0/0 / **+1.17% / +5.35%** | +0.032 / −2.18% / −4.10% | 1.156 / 0.989 / 1.174 | 1.53% / 25 |
| half | outfit_control | [840,500,1000,640] | 100.596/78.247/12/225/0% / 12.3078 / 14.0756 | +0.001/+0.004/0/0/0 / −0.01% / −0.04% | +0.039 / −0.36% / −1.21% | 0.453 / 0.505 / 0.605 | 0.46% / 31 |
| face | face_skin | [895,622,992,690] | 225.008/33.622/208/236/0% / 3.7115 / 8.4634 | −0.029/−0.028/+1/0/0 / **+0.22% / +0.79%** | −0.016 / +0.05% / −0.08% | **0.732 / 0.377 / 0.745** | 0.44% / 15 |
| face | body_skin | — | 不可见（领口/手套遮住） | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.783/80.838/8/229/0% / 11.0056 / 13.5807 | +0.011/−0.002/0/0/0 / −0.00% / −0.15% | 0.000 / −0.00% / +0.04% | 0.333 / 0.062 / 0.309 | 0.75% / 24 |

- 解读：
  - **脸部毛孔可见度没有明确改善**：face 机位脸部 ROI 的 Δgrad +0.22%、Δhp +0.79%（A2 噪声 +0.05% / −0.08%）方向为正但幅度 <1%；full 脸部 grad −3.25%/hp −7.03% 与噪声（−1.98%/−4.37%）同量级且为负；half 脸部 Δhp +0.36% 在噪声 −1.90% 内。Δluma/std/p05/p95 变化 ≤0.27 luma，luma≥250 全 0%（无过曝）。
  - **身体**：full body Δgrad/hp 与噪声同量级（+0.11%/−0.13% vs −0.01%/+0.21%）；half body Δhp +5.35% 稍高于噪声 −4.10%，Δgrad +1.17% vs −2.18%，但 ROI MAE 1.156 仅略高于噪声 0.989（1.17×），3× 裁切目视无可见毛孔，更像 TSR 细噪波动，不足以判定毛孔可见。
  - 服装控制区与 A2 噪声同量级（MAE 0.72 vs 0.66、0.45 vs 0.51；face 机位 A-A2 本身极稳，outfit MAE 0.33 来自 B 轮边缘 TSR 噪声），未证明有皮肤外影响。
- **24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5）**：full **0 块（None）**、half **0 块（None）**；face 仅 **1 块** `[936,1056,960,1080]`（peak +1.219，位于画面下缘 y=1056–1080，非脸部皮肤区域；脸部 ROI 为 y 622–690）→ 皮肤区域无成片/可定位变化。`structured_bbox_thr25` 三机位均 null。

## 7. 审图板目视（已实际查看 3 张 JPG）

- `review_face_AB.jpg`：3× 脸部 A/B 完全一致——脸颊、鼻、嘴、下巴均看不到毛孔或法线微起伏；B−A×4 面板仅均匀的 TSR 细噪点与刘海边缘极细线（max 15），无皮肤区域成片结构；2× 服装控制区无差异。
- `review_half_AB.jpg`：3× 脸部、3× 大腿 A/B 看不到毛孔/皮纹变化；差值板脸部仅噪点，大腿仅极弱散点；3× 服装控制区无差异。
- `review_full_AB.jpg`：6× 脸部与 3× 大腿 A/B 相同；差值板仅轮廓/边缘弱线。
- 结论：**变量确实生效（6 行读回 12→6/14→7/14→7/16→8，三槽 MID applied=3）且只动皮肤，但 PoreTiling/FinePoreTiling 减半在 1080p 实景下没有产生可见/可测的毛孔改善（门控块 0/0/1非皮肤，ROI 高频指标 ≤噪声或 <1%）**。假设"频率减半即可见"被证伪（至少 12→6 / 14→7 这一步不够）。

## 8. 验收表

| 项 | 结果 | 依据 |
|---|---|---|
| 开关/实现：默认关闭、只改 PoreTiling/FinePoreTiling、MID 防 GC、读回 before/after | PASS | `-CBJQMainSkinPoreTiling` clamp[0,1]；B 6 行 `before/after` + 汇总 `arg=1.000 target=skin_poretiling on=1 applied=3`；A/A2 `on=0 applied=0` 无 MID |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0 |
| 9 次拍摄 exit=0（无重试） | PASS | 9/9 exit=0、attempts=1、wall 18.8–19.8 s、总 172.2 s |
| 日志不变量一致、仅 lookdev_skin 不同、错误 0、旧开关全 off | PASS | `log_check.json` ok=true；`skin_check` 全 True；错误计数全 0 |
| 9 张 1920×1080 PNG + metrics.json + log_check.json + 3 review JPG | PASS | §4/§6 |
| B 相对 A 皮肤 ROI 明确可测变化（毛孔可见） | **FAIL** | 门控块 full 0 / half 0 / face 1（画面下缘非皮肤）；脸部 grad/hp ≤0.79%（脸）/与噪声同量级；ROI MAE≈噪声（0.79 vs 0.68、1.09 vs 1.01、0.73 vs 0.38）；审图板无可见毛孔 |
| 无过曝/无服装污染 | PASS | 皮肤 ROI luma≥250 全 0%；服装控制区 MAE 与噪声同量级 |
| 资产 sRGB 修正保持永久 | PASS | 本轮未改资产（`texture_probe` 上一轮已确认 srgb=False，5 个 uasset SHA 未动） |
| 未改 docs/、未 commit | PASS | 仅工作区代码/脚本/证据（见下） |

## 9. 缺口 / 分析 / 建议下一步（交总控）

1. **为什么减半还不够**：按 512 px 毛孔贴图、face 12→6 次/UV、脸部屏幕宽 120–190 px 估算，即使减半后每屏幕像素仍对应多个毛孔纹素（mip 级别仍高），三线性平均仍把零均值法线抹平；再加上基础法线被 `normalize(Base + 1.2*Pore + 0.8*Fine)` 稀释、6 灯高调（face ROI luma 225）压扁明暗对比、TSR 抗锯齿软化，毛孔需要更大幅度的降频（如 ×0.2–0.3、tiling ~2–3）或更近机位/更高分辨率/关闭 TSR 才能显形。
2. 另一条治本路径是改母材质法线合成（拆出基础法线缩放/避免三图加法归一化稀释、用带符号/重建 Z 的合成）——属材质资产改动，需立项。
3. 本轮数据也提示：1080p 下毛孔是"低于像素/法线幅度"问题，而非贴图错误（sRGB 修正已修好粗糙度/血色/油光基础）；若继续毛孔方向，建议下一轮单变量测 `PoreTiling/FinePoreTiling ×0.25`（如 face 3/3.5、body 3.5/4）或 `PoreStrength` 提升，仍用同 A/B/A2 门控块 + 高频指标判读；也可考虑 face 机位更近裁切验证毛孔本身是否可显形。
4. 仅 L_Main / girl001 / skin01101 / 现有 PPV 下验证。

## 10. 文件清单

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`OutfitSkinPoreTiling`、`OutfitSkinPoreTilingMIDs`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinPoreTiling=`；`ApplyLobbyMaterials()` PoreTiling/FinePoreTiling ×0.5 MID 块与日志）。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2d.ps1`、`Pipeline/make_lookdev_ue_skin_v2d_board.py`、`Pipeline/check_lookdev_ue_skin_v2d_logs.py`。
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2d/`：`report.md`、`DONE.flag`、9×(png+log) `A_/B_/A2_{full,half,face}`、`shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`、`metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`、`review_{full,half,face}_AB.jpg`。
- 未改 docs/、未改资产、未 commit/push。
