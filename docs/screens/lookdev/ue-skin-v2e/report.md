# Round UE-skin-v2e：PPV AutoExposureBias 0.25 → −0.25（−0.5 EV）单变量 A/B/A2

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`58477f3`（v2d 已推送；工作区开始时干净，另有 Blender worker 的未跟踪文件 `Evidence/quality/2026-12-31-blender-ai-upscale`、`Pipeline/blender/*` 等，本轮未触碰）。未改 docs/、未改资产（5 张蒙版贴图保持永久 srgb=False）、未 commit/push。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2e\`。

## 1. 变量与推导

- 基线现状（v2c/v2d 后）：sRGB 蒙版修正永久生效 + WarmTint 默认；最大后处理体积 `PostProcessVolume_1`（unbound，priority 0）`Settings.AutoExposureBias=0.250`、`AutoExposureMinBrightness=AutoExposureMaxBrightness=1.0`（即无自动测光补偿，bias 就是纯曝光偏置）、`ColorSaturation.X=1.12`、`ColorContrast.X=1.29`、`WhiteTemp=6000`、`Bloom=0.1`、`Vignette=0.3`、`IndirectLighting=0.8`；6 盏 Movable 方向光合计 intensity 16.3。
- 问题：face ROI luma mean ≈225/255（RGB 约 245/219/199）、p05–p95 仅约 209–236，高调低对比把皮肤纹理/血色/高光层次压扁；Blender v2 参考 face ROI luma 181.5。6 灯 + 高 bias 是环境侧主要偏差。
- 本轮唯一变量：PPV `AutoExposureBias` 0.250 → **−0.25**（降 0.5 EV；线性场景亮度 ×2^−0.5=0.707；在 UE 电影化 tonemap + sRGB 下预计屏幕 luma 降约 15–25/255，且暗部降幅大于亮部、饱和/对比升高）。只改这一个 PPV 字段（+ 对应 `bOverride_AutoExposureBias=true`），不动 min/max brightness、灯光、材质或其他后处理参数。
- 预期：整体曝光下降、皮肤从高调偏白回落，脸/身体色调层次与饱和度上升、高光峰值下降、局部梯度/对比度增加；同时背景与服装也会一起变暗（PPV 是全局的，属预期副作用）。

## 2. 开关与实现

- 开关：`-CBJQMainPpvExposureBias=<float>`（缺省=不传/关闭；传入 clamp 到 [−4, 4]；B 组传 `-0.25`）。与既有皮肤标量/向量开关不同，这是 PPV 曝光开关。
- 实现（`CBJQMainMenuGameMode.h/.cpp`）：
  - `.h`：`float PpvExposureBiasOverride = 0.f; bool bPpvExposureBiasSet = false; bool bLookdevPpvOverrideApplied = false; int32 LookdevPpvOverrideApplied = 0; void ApplyLookdevPpvExposure();`
  - `BeginPlay`：`if (FParse::Value(FCommandLine::Get(), TEXT("CBJQMainPpvExposureBias="), PpvExposureBiasOverride)) { PpvExposureBiasOverride = FMath::Clamp(..., -4.f, 4.f); bPpvExposureBiasSet = true; }`（未传则不改任何 PPV）。
  - `Tick`：在 1.5s 时机（与 `ApplyLookdevSpace`/`ApplyLookdevEnv` 同一时间槽，确保 PPV 已加载）只执行一次：若 `bPpvExposureBiasSet` 调用 `ApplyLookdevPpvExposure()`；否则打印关闭汇总行 `lookdev_ppv_override arg=0.000 target=ppv_exposure_bias on=0 applied=0`。
  - `ApplyLookdevPpvExposure()`：`TActorIterator<APostProcessVolume>` 遍历全部 PPV；记录 `before_bias`/`override_before`；设置 `P->Settings.bOverride_AutoExposureBias = true; P->Settings.AutoExposureBias = PpvExposureBiasOverride;`（unbound PPV 的 Settings 每帧由渲染器读取，直接改字段即生效；没有额外资产/缓存需要更新）；读回 after 并逐 PPV 日志 + 汇总 `arg=... target=ppv_exposure_bias on=1 applied=<n>`。
  - 拍照前（`bShotNoUI` 截图同一帧、`lookdev_shot` 之前）：若开关启用，遍历 PPV 打印 `lookdev_ppv_after name=... exp_bias=... override=... arg=...`，确认拍照时实际生效值（A/A2 不打此行）。
  - 未改 `LogLookdevScene` 的初始 `lookdev_ppv` 行（BeginPlay 时点仍是 0.250，作为 A/B/A2 不变量保留）；覆盖后的值由 `lookdev_ppv_override`/`lookdev_ppv_after` 记录。
- 日志实录（`B_face.log`，其余 8 份同；A/A2 仅汇总 on=0）：
  - `CBJQ_MAIN lookdev_ppv_override name=PostProcessVolume_1 before_bias=0.250 override_before=1 after_bias=-0.250 override_after=1 applied=1`
  - `CBJQ_MAIN lookdev_ppv_override arg=-0.250 target=ppv_exposure_bias on=1 applied=1 unit=girl001 outfit=skin01101`
  - `CBJQ_MAIN lookdev_ppv_after name=PostProcessVolume_1 exp_bias=-0.250 override=1 arg=-0.250`
  - A/A2：`CBJQ_MAIN lookdev_ppv_override arg=0.000 target=ppv_exposure_bias on=0 applied=0 unit=girl001 outfit=skin01101`，无 `name=` 行、无 `lookdev_ppv_after`。
- 旧开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint/PoreTiling）全部默认关闭且本轮未传。

## 3. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 2026-12-31T15:27:00 / finishedAt 15:27:27，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（`build_stdout.txt`）。

## 4. 拍摄（A/B/A2 × full/half/face，9 次全 exit=0、无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2e.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2e`、`-PpvExposureBias '-0.25'`）。公共参数与 v2d 完全一致：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`；仅 B 追加 `-CBJQMainPpvExposureBias=-0.25`，无其他实验开关。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 18.8 | 1 | true | — |
| A_half | 0 | false | 18.8 | 1 | true | — |
| A_face | 0 | false | 19.0 | 1 | true | — |
| B_full | 0 | false | 18.9 | 1 | true | — |
| B_half | 0 | false | 18.8 | 1 | true | — |
| B_face | 0 | false | 18.9 | 1 | true | — |
| A2_full | 0 | false | 19.3 | 1 | true | — |
| A2_half | 0 | false | 19.5 | 1 | true | — |
| A2_face | 0 | false | 19.0 | 1 | true | — |

9 张 PNG 均 1920×1080（2,444,595–2,629,277 B；B 组 2.56–2.63 MB 大于 A 组 2.44–2.50 MB，符合对比/细节增加）；总 wall 171.0 s；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines；无 exit=3 崩溃/重试。

## 5. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2e_logs.py`，ok=true）

- 不变量组（A/B/A2 逐行一致、SHA1 相同）：`lookdev_light`(6)、初始 `lookdev_ppv`(1，BeginPlay 0.250)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`lookdev_skin`(6，旧开关全 off 且 A/B/A2 完全相同)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4, r.SSS.*)、`cmdline`/`upscaler`（剥离输出路径与 `-CBJQMainPpvExposureBias=-0.25` 后逐行一致）。
- 唯一不同组：`lookdev_ppv_override`、`lookdev_ppv_after`（符合预期）。
- `ppv_check`（full/half/face 全 True，ok=true）：A/A2 汇总 on=0、无 name= 行、无 lookdev_ppv_after；B_summary `arg=-0.250 target=ppv_exposure_bias on=1 applied=1`；B 逐 PPV 行解析 before_bias=0.250、override_before=1、after_bias=−0.250、override_after=1、applied=1；B `lookdev_ppv_after` 在拍照帧读到 `exp_bias=-0.250 override=1`；A/B/A2 全部旧皮肤开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint/PoreTiling）`on=0 applied=0` 且无 MID 行；hair/leather/weapon off；`lobby_mat applied=3 ... source=SkinC/weak` 三组命中；`lookdev_skin` A/B/A2 完全一致。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 6. 指标（`metrics.json`，0–255；含全图与 ROI 的 luma/std/p05/p95/p99/max、luma≥250、Δ(R−G)、饱和度、梯度/高通局部对比度、背景 ROI、门控块）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 20.4108 | 21.36 | 99.621% | 48.173% | [0,0,1920,1080] |
| full | A vs A2 | 0.2889 | 51.97 | 0.077% | 0.000% | null |
| half | A vs B | 20.0425 | 21.50 | 99.423% | 47.020% | [0,0,1920,1080] |
| half | A vs A2 | 0.3952 | 48.80 | 0.289% | 0.012% | null |
| face | A vs B | 19.6599 | 21.62 | 99.010% | 49.321% | [0,0,1920,1080] |
| face | A vs A2 | 0.3470 | 50.59 | 0.151% | 0.003% | null |

全图 luma / std / p05 / p95 / p99 / max / ≥250% / sat / R−G：

| 预设 | A luma/std/p05/p95/p99/max/≥250%/sat | B−A Δluma/Δstd/Δp05/Δp95/Δp99/Δmax/Δ≥250%/Δsat | A2−A Δluma/Δsat |
|---|---|---|---:|
| full | 199.203/46.767/76/237/238/249/0%/0.1208 | **−20.846**/+2.472/−23/−11/−10/−5/0/**+0.0376** | +0.011/0.0000 |
| half | 198.574/49.143/79/237/238/249/0%/0.1198 | **−20.487**/+2.271/−25/−11/−11/−5/0/**+0.0373** | +0.007/0.0000 |
| face | 199.195/50.183/64/237/238/255/0%/0.1053 | **−20.153**/+1.338/−21/−12/−11/0/0/**+0.0348** | −0.002/0.0000 |

全图像素差异 MAE ≈19.7–20.4、99%+ 像素 changed>4（PPV 曝光作用于整帧，符合预期）；A/A2 噪声 MAE 0.29–0.40。门控块（24px，|B−A|≥1.0 且 |A2−A|<0.5）：三机位 3597–3600/3600 块全部合格（整帧），bbox `[0,0,1920,1080]`，peak signed diff ≈−39.5（亮度下降方向）——不是局部皮肤变量而是全局曝光变量。

### 6.2 ROI（皮肤/服装/背景）

| 预设 | ROI | 框 | A luma/std/p05/p95/p99/max/≥250% / grad / hp / sat / R−G | B−A Δluma/Δstd/Δp05/Δp95/Δp99/Δmax/Δ≥250% / Δgrad% / Δhp% / Δsat / Δ(R−G) | A2−A Δluma / Δsat |
|---|---|---|---|---|
| full | face_skin | [722,215,750,238] | 225.806/9.629/201/232/234/235/0% / 3.727 / 5.168 / 0.178 / 26.39 | **−16.14**/+3.546/−25.15/−13/−13/−11/0 / **+36.94%** / +32.49% / **+0.0753** / **+9.91** | +0.011 / 0.0000 |
| full | body_skin | [630,600,700,740] | 218.482/20.020/185/234/238/239/0% / 2.761 / 4.671 / 0.220 / 30.82 | **−18.20**/+2.959/−28/−12/−10/−10/0 / **+21.19%** / +5.09% / **+0.0736** / **+9.73** | +0.036 / −0.0003 |
| full | outfit_control | [660,300,760,420] | 100.901/70.937/15/226/240/247/0% / 19.283 / 18.810 / 0.263 / 4.12 | −19.44/−1.973/−7/−11/−10/−6/0 / −5.33% / −3.27% / +0.0345 / −0.10 | +0.054 / 0.0000 |
| full | background | [120,120,420,360] | 211.590/17.550/180/236/236/237/0% / 2.728 / 4.836 / 0.082 / −10.66 | **−21.41**/+5.119/−33/−12/−11/−11/0 / +23.39% / +7.22% / +0.0379 / −3.03 | +0.010 / −0.0001 |
| half | face_skin | [930,310,1005,338] | 187.073/81.959/0/236/239/240/0% / 10.447 / 15.303 / 0.230 / 26.45 | **−14.19**/−3.966/0/−12/−11/−10/0 / −5.60% / −12.91% / **+0.0578** / **+8.59** | −0.029 / +0.0010 |
| half | body_skin | [800,900,875,1060] | 217.523/13.276/190/231/232/238/0% / 1.524 / 1.899 / 0.270 / 40.47 | **−19.15**/+4.201/−27/−13/−13/−11/0 / **+27.10%** / **+21.46%** / **+0.0899** / **+13.04** | +0.008 / −0.0003 |
| half | outfit_control | [840,500,1000,640] | 100.586/78.260/12/225/240/246/0% / 12.321 / 14.166 / 0.289 / 4.62 | −18.00/−3.129/−6/−15/−10/−7/0 / −7.78% / −6.06% / +0.0440 / +1.17 | +0.052 / 0.0000 |
| half | background | [120,120,420,360] | 201.310/14.179/185/212/214/237/0% / 1.911 / 3.563 / 0.082 / −7.21 | **−25.35**/+1.588/−31/−22/−21/−11/0 / +11.56% / −6.12% / +0.0411 / −2.31 | +0.001 / 0.0000 |
| face | face_skin | [895,622,992,690] | 225.025/33.613/209/236/239/242/0% / 3.713 / 8.601 / 0.181 / 25.56 | **−14.04**/−0.088/−22.25/−11/−9/−10/0 / **+9.99%** / −3.48% / **+0.0732** / **+9.44** | −0.024 / +0.0003 |
| face | outfit_control | [1040,760,1200,900] | 109.763/80.873/8/229/237/248/0% / 11.035 / 13.743 / 0.225 / 2.22 | −17.56/−0.478/−4/−11/−9/−6/0 / −8.88% / −5.49% / +0.0233 / −0.68 | −0.002 / −0.0001 |
| face | background | [120,120,420,360] | 201.388/12.460/193/211/213/224/0% / 0.993 / 1.114 / 0.082 / −7.28 | **−25.45**/+1.510/−29/−22/−22/−18/0 / +8.55% / −3.28% / +0.0420 / −2.40 | +0.004 / 0.0000 |

- **曝光/高光层次（本轮主目标，符合预期）**：全图 luma 降 **−20.15~−20.85**（约 −10.4%），face 机位脸部 ROI 225.0→**211.0**（Δ−14.04）、p05 209→186.8（−22.25）、p95 −11、p99 −9、max 242→232（−10）；full 脸部 luma 225.8→209.7（−16.14）、p05 −25.15、p95/p99 −13、max −11；身体 half 217.5→198.4（−19.15）、p05 −27、p95/p99 −13、std +4.20；三机位 luma≥250 均 0%（A 皮肤本就未触白，B 峰值进一步下降）。
- **饱和度/血色/对比度**：皮肤 ROI 饱和度升 **+0.0578~+0.0899**（face 机位脸部 0.181→0.254；A2 噪声 ±0.001），Δ(R−G) 升 **+8.59~+13.04**（降曝光后 G/B 通道下降多于 R，肤色更浓/更红润，不再被高调冲白）；局部梯度 face 机位脸部 +9.99%、身体 +21.19%/+27.10%、full 脸部 +36.94%、背景 +23.39%/+11.56%/+8.55%；高通 std 身体 +5.1%/+21.5%，但 half 脸部 −12.91%（脸部含大量发丝/暗区，降曝光后暗部噪声下降），脸部 paint 层更"实"。
- **背景/服装（PPV 全局影响，预期副作用）**：背景 ROI luma −21.41/−25.35/−25.45（暗部 p05 降幅 29–33）；服装控制区 luma −17.56~−19.44、grad −5%~−9%、饱和度 +0.023~+0.044；整帧同时变暗（符合"PPV 全局曝光"而非皮肤专属变量）。
- A2 恢复后：全图 MAE 0.29–0.40、ROI Δluma ≤0.054、Δsat ≤0.001，B 的差异完全消失（B−A2 与 B−A 同值），无残留。

## 7. 审图板目视（已实际查看 3 张 JPG）

- `review_face_AB.jpg`：B 整帧明显更暗更沉（背景墙从亮白变中灰、蓝带更饱和）；3× 脸部 A 为高调浅桃白、B 为更浓的暖桃肤色，脸颊/唇周血色更实、下巴白高光不再被冲淡（有层次），脸部不再是"瓷白"；B−A×4 整幅都是彩色差异（全局曝光）；2× 服装控制区同步变暗但形态一致。
- `review_half_AB.jpg`：B 全身/背景更暗、饱和度更高；3× 脸部与 3× 大腿 B 肤色更红润/饱和、暗部层次更多，大腿不再过亮；3× 服装控制区更暗、布料颜色更饱和；差值板整幅（含背景）显示曝光变化。
- `review_full_AB.jpg`：B 整帧从高调变中调（背景墙/地板降亮、地板反光更沉），角色与背景分离度更好；6× 脸部 B 更浓更暖；3× 大腿 B 更红润；服装控制区同样变暗；B−A×4 全帧有效（3600/3600 块）。
- 综合：**PPV 曝光偏置 −0.5 EV 生效且显著：皮肤由高调冲白回落，脸部/身体饱和度与对比度明确提升、峰值下降，脸部 mean luma 225→211（向 Blender v2 的 181.5 靠近 14 luma），血色观感更浓；代价是整帧（背景/服装/头发）一起降亮约 20 luma，场景由高调变为中调。**

## 8. 验收表

| 项 | 结果 | 依据 |
|---|---|---|
| 开关实现：缺省不修改 PPV；传入 clamp[−4,4]；只改 AutoExposureBias(+override)；1.5s 应用；拍照前日志可读 after | PASS | 代码 `ApplyLookdevPpvExposure`；B 日志 `before_bias=0.250 override_before=1 after_bias=-0.250 override_after=1 applied=1` + `lookdev_ppv_after exp_bias=-0.250 override=1`；A/A2 汇总 `on=0 applied=0` 无 name=/after 行 |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0（15:27:00–15:27:27） |
| 9 次拍摄 exit=0（无重试） | PASS | 9/9 exit=0、attempts=1、wall 18.8–19.5 s、总 171.0 s |
| 日志不变量一致、仅新开关行不同、错误 0、旧开关全 off | PASS | `log_check.json` ok=true；mismatch_groups 仅 `lookdev_ppv_override`/`lookdev_ppv_after`；`lookdev_skin` A/B/A2 一致；错误计数全 0 |
| 9 张 1920×1080 PNG + metrics.json + log_check.json + 3 review JPG | PASS | §4/§6/§9 |
| B 相对 A 明确可测变化：曝光/高光层次/饱和度/对比度 | PASS | 全图 luma −20.15~−20.85；face 机位脸部 luma 225.0→211.0、p05 −22.25、p95 −11、max −10；皮肤饱和度 +0.058~+0.090、Δ(R−G) +8.6~+13.0；梯度 +10%~+37%（身体 +21~27%）；背景 luma −21~−25（全局效应）；luma≥250 全 0% |
| A2 恢复后与 A 一致 | PASS | A-A2 全图 MAE 0.29–0.40；ROI Δluma ≤0.054、Δsat ≤0.001；B−A2 保持全部差异 |
| 未改资产（sRGB 修正保持）/未改 docs/未 commit/未动 Blender worker 文件 | PASS | 仅工作区 C++/脚本/证据（见 §9），未触碰 `Evidence/quality/2026-12-31-blender-ai-upscale`、`Pipeline/blender/*` |
| 观感取舍（整帧变暗是否可接受；脸部仍比 Blender 181.5 亮 ~30 luma） | 交总控审图 | 见 §7/§8-gap |

## 9. 文件清单

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`PpvExposureBiasOverride`、`bPpvExposureBiasSet`、`bLookdevPpvOverrideApplied`、`LookdevPpvOverrideApplied`、`ApplyLookdevPpvExposure`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（`BeginPlay` 解析 `-CBJQMainPpvExposureBias=`；`Tick` 1.5s 应用/关闭汇总；`ApplyLookdevPpvExposure()`；拍照前 `lookdev_ppv_after`）。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2e.ps1`、`Pipeline/make_lookdev_ue_skin_v2e_board.py`、`Pipeline/check_lookdev_ue_skin_v2e_logs.py`。
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2e/`：`report.md`、`DONE.flag`、9×(png+log) `A_/B_/A2_{full,half,face}`、`shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`、`metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`、`review_{full,half,face}_AB.jpg`。
- 未改 docs/、未改资产、未 commit/push。

## 10. 缺口 / Unknown

1. **整帧变暗**：−0.5 EV 是全局 PPV 改动，背景 ROI −21~−25 luma、服装 −18~−19 luma（饱和度也 +0.02~+0.04）；场景整体从高调变中调。是否接受或需要更低幅度（−0.1/-0.15 EV）需总控审图决定。
2. 脸部 mean luma 现 211（face preset）/209.7（full face ROI），仍高于 Blender v2 的 181.5；p05 186.8 已接近 Blender p05 ~108 的方向但仍有距离；如需进一步接近需再降曝光或配合灯光调整（本轮只改 PPV bias，未改 6 灯 intensity/颜色、未改 saturation/contrast/tonemapper）。
3. 降曝光放大了既有贴图/法线细节的对比（grad），但不会新增毛孔/SSS（sRGB 修正/WarmTint 已生效的基础之上）；毛孔在 1080p 仍不可见（v2d 结论）。
4. 仅 L_Main / girl001 / skin01101 / 现有 PPV（AutoExposureMin=Max=1.0）下验证；其他地图/角色/机位/后处理未测。`AutoExposureBias` 直接改 Settings 在 unbound PPV 上每帧生效已由 B 组实测证明（非只读日志）。
5. 未验证 `AutoExposureBias` 与 UI/截图外推（UI 已隐藏，仅 3D 画面）。

## 11. 总控审图与判定（2026-12-31）

- 总控实际查看了 `review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`：B 整帧明显变暗（背景墙由亮白变中灰、蓝带更饱和），3× 脸部 B 肤色更浓更红润、下巴高光不再触白、脸颊/唇周层次略好；大腿更红润；服装/背景同步变暗约 18–25 luma；A2 与 A 一致。
- 判定：**PPV 曝光偏置 −0.5 EV 生效且显著，但它作用于整帧**——背景/服装/头发一起降亮，场景从原版的高调亮白大厅变成中调灰，偏离原版观感；皮肤收益主要来自全局曝光而非皮肤专属机制 → **不保留候选，保留 A 默认**（开关 `-CBJQMainPpvExposureBias` 默认关闭保留）。
- Derived 结论：2D 背景板是 Unlit 材质、不受 6 盏方向光影响，因此若只想压角色高光而不灰化背景，应改**灯光强度**（角色专属），而不是 PPV 曝光（全局）。下一轮候选：全部方向光统一缩放（如 ×0.7）或主光/顶部光重平衡，验证能否在背景不变的前提下复现脸部 225→~211 的收益；这属灯光/美术方向，结果交用户决定是否接受。
- 未测/缺口：未试更小幅度（−0.1/−0.15 EV）；未改灯光/饱和/对比/tonemapper；face luma 211 仍高于 Blender v2 的 181.5；毛孔/SSS 不因曝光新增；仅 L_Main/girl001/skin01101；未验证 UI 画面外推。

### QUALITY 一行记录

`UE skin v2e PPV AutoExposureBias 0.25→−0.25 | 1920×1080 TSR100 noUI freeze0.8 | 唯一变量 PPV AutoExposureBias | A/B/A2: Evidence/quality/2026-12-31-ue-skin-v2e/ | 9/9 exit 0（18.8–19.5s） | 全图 luma −20.2~−20.8，face ROI 225.0→211.0（Δ−14.04）、sat +0.073、Δ(R−G)+9.44、grad +9.99%，背景 −21~−25、服装 −18~−19；总控审图：皮肤更红润但整帧变灰，不保留候选，保留 A 默认；下一步改灯光强度（角色专属）验证`
