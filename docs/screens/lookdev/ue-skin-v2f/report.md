# Round UE-skin-v2f：方向光强度 ×0.7（角色专属压光）单变量 A/B/A2

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`75ba020`（v2e 已提交）；代码/脚本提交 `9800d71`；本报告、审图 JPG 与证据随文档提交入库。未改资产（5 张蒙版贴图保持永久 srgb=False）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2f\`。

## 1. 变量与推导

- v2e 结论：PPV `AutoExposureBias 0.25→−0.25` 能压低脸部高光/提升饱和度与血色（face ROI luma 225→211、sat +0.073、Δ(R−G)+9.44、grad +10%），但整帧一起变暗（背景 −21~−25、服装 −18~−19），总控判定不保留。
- 本轮思路：只降**照亮角色的 6 盏 Movable 方向光**强度（×0.7），不改 PPV/曝光/后处理/材质/背景平面。背景 `MainBGPlane` 是 Unlit 自发光平面（`M_MainBG` 贴图，不受方向光影响）→ 预期背景 ROI 像素不变（Δ≈0）；角色皮肤与服装/头发（受同一组方向光照明）会一起变暗、饱和度与对比升高——暗部降幅大于亮部、脸部高光回落、肤色层次提升。
- 实测基线（A 日志 `lookdev_light`）：6 盏方向光 `DirectionalLight_3` intensity **4.4**、`_4` 1.9、`_5` 1.5、`_6` 4.2、`_9` 2.8、`_10` 1.5（合计 **16.3**，颜色分别为暖/冷/暖/青/橙/冷，Movable，casts_shadow=1）。×0.7 后合计 11.41（−30%，全受光表面等效约 −0.51 EV）；PPV 保持 `exp_bias=0.25, min=max=1.0, sat=1.12, contrast=1.29, white_temp=6000`；FillScale 默认 1（`ApplyLookdevFill` 不调用），无冲突。
- 预期对比 v2e：皮肤收益接近（脸 luma −14 左右、sat +0.075、Δ(R−G) +9~10），背景保持（Δ≈0），但服装/头发同样变暗（它们也被这 6 盏灯照亮，不是皮肤专属效果；除非未来做材质/通道级 mask 提亮）。

## 2. 开关与实现

- 开关：`-CBJQMainLightScale=<float>`（缺省不传=关闭，不改任何灯；传入 clamp [0.05, 4]；B 组传 `0.7`）。
- 实现（`CBJQMainMenuGameMode.h/.cpp`）：
  - `.h`：`float LightScale = 1.f; bool bLightScaleSet = false; bool bLookdevLightScaleApplied = false; int32 LookdevLightScaleApplied = 0; void ApplyLookdevLightScale();`
  - `BeginPlay`：`if (FParse::Value(..., TEXT("CBJQMainLightScale="), LightScale)) { LightScale = FMath::Clamp(LightScale, 0.05f, 4.f); bLightScaleSet = true; }`
  - `Tick`：在 1.5s 时机（与 `ApplyLookdevSpace`/`ApplyLookdevEnv`/`ApplyLookdevPpvExposure` 同一时间槽，确保灯已加载）只执行一次：`bLightScaleSet` 时调用 `ApplyLookdevLightScale()`；否则打印汇总 `CBJQ_MAIN lookdev_lightscale_summary arg=0.000 target=light_scale on=0 applied=0 unit=... outfit=...`（无逐灯行）。
  - `ApplyLookdevLightScale()`：`TActorIterator<ADirectionalLight>` 遍历全部方向光；`Cast<UDirectionalLightComponent>(L->GetLightComponent())`；读 `before = C->Intensity`；`C->SetIntensity(before * LightScale); C->MarkRenderStateDirty();` 读回 `after = C->Intensity`；逐灯日志 `CBJQ_MAIN lookdev_lightscale name=%s before=%.4f scale=%.3f after=%.4f runtime=%.4f` ×6 + 汇总 `CBJQ_MAIN lookdev_lightscale_summary arg=0.700 target=light_scale on=1 applied=6 unit=girl001 outfit=skin01101`。
  - 拍照前（`lookdev_shot` 之前）：若开关启用，再次遍历方向光打印 `CBJQ_MAIN lookdev_light_after name=%s intensity=%.4f scale=%.3f target=%.4f` ×6（确认拍照帧的实际强度）；A/A2 不打此行。
  - 未改 `LogLookdevScene` 的初始 `lookdev_light`（BeginPlay 基线强度，A/B/A2 不变量）；未改 PPV/材质/背景/其他参数。
- 日志实录（`B_face.log`，其余 8 份同）：
  - `lookdev_lightscale name=DirectionalLight_3 before=4.4000 scale=0.700 after=3.0800 runtime=3.0800`；`_4 1.9000→1.3300`；`_5 1.5000→1.0500`；`_6 4.2000→2.9400`；`_9 2.8000→1.9600`；`_10 1.5000→1.0500`
  - `lookdev_lightscale_summary arg=0.700 target=light_scale on=1 applied=6 unit=girl001 outfit=skin01101`
  - 拍照前：`lookdev_light_after name=DirectionalLight_3 intensity=3.0800 scale=0.700 target=3.0800` 等 6 行（与 after 完全一致）
  - A/A2：仅 `lookdev_lightscale_summary arg=0.000 target=light_scale on=0 applied=0 ...`，无逐灯行、无 `lookdev_light_after`。
- 既有开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint/PoreTiling/PpvExposureBias）全部默认关闭且本轮未传（日志全部 on=0 applied=0）。

## 3. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 2026-12-31T15:36:26 / finishedAt 15:36:54，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（`build_stdout.txt`）。

## 4. 拍摄（A/B/A2 × full/half/face，9 次全 exit=0、无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2f.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2f`、`-LightScale 0.7`）。公共参数与 v2e 完全一致：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`；仅 B 追加 `-CBJQMainLightScale=0.7`，无其他实验开关。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 19.1 | 1 | true | — |
| A_half | 0 | false | 19.2 | 1 | true | — |
| A_face | 0 | false | 19.9 | 1 | true | — |
| B_full | 0 | false | 20.4 | 1 | true | — |
| B_half | 0 | false | 18.9 | 1 | true | — |
| B_face | 0 | false | 19.0 | 1 | true | — |
| A2_full | 0 | false | 21.7 | 1 | true | — |
| A2_half | 0 | false | 22.9 | 1 | true | — |
| A2_face | 0 | false | 22.0 | 1 | true | — |

9 张 PNG 均 1920×1080（2,443,051–2,508,890 B）；总 wall 183.1 s；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines；无 exit=3 崩溃/重试。

## 5. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2f_logs.py`，ok=true）

- 不变量组（A/B/A2 逐行一致、SHA1 相同）：`lookdev_light`(6，BeginPlay 基线强度)、`lookdev_ppv`(1)、`lookdev_ppv_override`(1，关闭汇总)、`lookdev_scene`(1)、`lookdev_space`(1，归一化后见下)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`lookdev_skin`(6，旧开关全 off 且 A/B/A2 相同)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4)、`cmdline`/`upscaler`（剥离输出路径与 `-CBJQMainLightScale=0.7` 后逐行一致）。
- 唯一不同组：`lookdev_lightscale`、`lookdev_lightscale_summary`、`lookdev_light_after`（符合预期）。
- 说明：首次核对发现 full preset 的 `lookdev_space` 在 A/A2 间 `body_origin/body_extent/foot_z/foot_xy` 有呼吸相位差（`ApplyLookdevSpace` 在 1.5s 采样角色包围盒，idle 呼吸 sin 相位随启动时刻变化，与开关无关；bg_plane/contact 字段一致）。log_check 的 `norm('lookdev_space')` 仅把呼吸相关的 4 个字段归一化为 `body_pose=<breath_phase>`，其余字段（bg_plane、contact、other_static_mesh）仍逐行比对；归一化后不变量组全部 SHA1 一致。
- `light_check`（full/half/face 全 True，ok=true）：A/A2 仅 on=0 汇总、无逐灯/after 行；B_summary `arg=0.700 target=light_scale on=1 applied=6`；B 6 行 before 实读与基线 `[1.5,1.5,1.9,2.8,4.2,4.4]` 完全一致、scale=0.700、after=before×0.7（runtime 回读同值）；B `lookdev_light_after` 6 行 intensity=target=after 一致；PPV 开关 A/B/A2 全 off；旧皮肤/毛发/皮革/武器开关全 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组命中；`lookdev_skin` A/B/A2 相同。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 6. 指标（`metrics.json`，0–255；全图 + 4 ROI：luma/std/p05/p95/p99/max、luma≥250、饱和度、Δ(R−G)、梯度/高通、门控块）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 1.5672 | 32.78 | 5.965% | 2.692% | [539,125,892,1004]（角色轮廓，背景外） |
| full | A vs A2 | 0.3585 | 50.56 | 0.139% | 0.002% | null |
| half | A vs B | 2.4466 | 30.37 | 10.513% | 5.171% | [676,162,1187,1080] |
| half | A vs A2 | 0.3446 | 50.00 | 0.210% | 0.006% | null |
| face | A vs B | 3.5875 | 28.74 | 15.899% | 7.799% | [412,272,1226,1080] |
| face | A vs A2 | 0.3069 | 50.88 | 0.163% | 0.003% | null |

全图 luma / std / p05 / p95 / p99 / max / ≥250% / sat / R−G：

| 预设 | A luma/std/p05/p95/p99/max/≥250%/sat | B−A Δluma/Δstd/Δp05/Δp95/Δp99/Δmax/Δ≥250%/Δsat | A2−A Δluma/Δsat |
|---|---|---|---:|
| full | 199.213/46.738/77/237/238/249/0%/0.1207 | −1.234/+1.871/−7/0/0/−5/0/+0.0037 | +0.001/+0.0001 |
| half | 198.579/49.126/79/237/238/249/0%/0.1198 | −2.258/+3.185/−14/0/0/−5/0/+0.0062 | −0.007/0.0000 |
| face | 199.207/50.161/64/237/238/255/0%/0.1053 | −3.329/+4.666/−21/0/0/0/0/+0.0074 | −0.005/0.0000 |

全图变化被大面积 Unlit 背景稀释（只有角色像素变暗）；A/A2 噪声 MAE 0.31–0.36。

### 6.2 ROI（皮肤/服装/背景）——重点

| 预设 | ROI | 框 | A luma/std/p05/p95/p99/max/≥250% / grad / hp / sat / R−G | B−A Δluma/Δstd/Δp05/Δp95/Δp99/Δmax/Δ≥250% / Δgrad% / Δhp% / Δsat / Δ(R−G) | A2−A Δluma / Δsat | MAE A-B / A-A2 / B-A2 |
|---|---|---|---|---:|---|---|---|
| full | face_skin | [722,215,750,238] | 225.818/9.540/201/232/234/236/0% / 3.662 / 5.059 / 0.178 / 26.34 | **−16.67**/+3.897/−27/−13/−13/−11/0 / **+42.58% / +38.94%** / **+0.0780** / **+10.28** | +0.010 / −0.0002 | 17.82 / 0.86 / 17.83 |
| full | body_skin | [630,600,700,740] | 218.512/19.914/185/234/238/239/0% / 2.727 / 4.559 / 0.220 / 30.79 | **−14.29**/+4.845/−29/−0.95/0/0/0 / **+33.47% / +18.75%** / **+0.0697** / **+10.27** | +0.005 / +0.0001 | 15.00 / 0.94 / 14.99 |
| full | outfit_control | [660,300,760,420] | 101.014/70.855/16/226/240/247/0% / 19.165 / 18.371 / 0.263 / 4.13 | **−19.38**/−0.814/−8/−1/−10/−7/0 / −4.64% / −1.10% / +0.0350 / −0.06 | −0.063 / +0.0002 | 19.50 / 0.67 / 19.44 |
| full | background | [120,120,420,360] | 211.601/17.499/180/236/236/237/0% / 2.704 / 4.761 / 0.082 / −10.63 | **−0.007**/+0.033/0/0/0/0/0 / +0.44% / +0.93% / 0.0000 / −0.008 | 0.000 / 0.0000 | **0.338 / 0.343 / 0.339** |
| half | face_skin | [930,310,1005,338] | 187.137/81.937/0/236/239/240/0% / 10.364 / 15.160 / 0.231 / 26.48 | **−14.57**/−4.246/0/−12/−12/−10/0 / −4.01% / −9.40% / **+0.0623** / **+8.78** | −0.035 / −0.0048 | 15.53 / 1.15 / 15.47 |
| half | body_skin | [800,900,875,1060] | 217.499/13.290/190/231/232/238/0% / 1.510 / 1.881 / 0.270 / 40.49 | **−18.33**/+4.987/−28/−13/−12/0/0 / **+50.19% / +60.53%** / **+0.0902** / **+13.47** | +0.005 / 0.0000 | 19.17 / 1.10 / 19.18 |
| half | outfit_control | [840,500,1000,640] | 100.624/78.237/12/225/240/246/0% / 12.295 / 13.993 / 0.289 / 4.62 | **−18.48**/−3.251/−6/−16/−10/−7/0 / −7.75% / −5.23% / +0.0451 / +1.21 | −0.053 / −0.0002 | 18.17 / 0.41 / 18.12 |
| half | background | [120,120,420,360] | 201.306/14.180/185/212/214/237/0% / 1.908 / 3.567 / 0.082 / −7.21 | **+0.004**/−0.042/0/0/0/0/0 / −0.39% / −1.41% / −0.0001 / −0.002 | +0.002 / 0.0000 | **0.236 / 0.336 / 0.372** |
| face | face_skin | [895,622,992,690] | 225.026/33.537/209/236/239/241/0% / 3.678 / 8.330 / 0.181 / 25.59 | **−14.39**/−0.223/−22/−12/−10/−9/0 / **+13.54% / +3.83%** / **+0.0753** / **+9.75** | −0.026 / +0.0001 | 15.67 / 0.89 / 15.63 |
| face | outfit_control | [1040,760,1200,900] | 109.818/80.811/8/229/237/248/0% / 10.978 / 13.404 / 0.225 / 2.21 | **−15.20**/+3.688/−4/−2/−9/−6/0 / −6.98% / −0.77% / +0.0204 / −0.49 | −0.010 / −0.0002 | 15.53 / 0.35 / 15.52 |
| face | background | [120,120,420,360] | 201.391/12.449/193/211/213/224/0% / 0.991 / 1.104 / 0.082 / −7.28 | **+0.001**/+0.006/0/0/0/0/0 / +0.78% / +0.83% / 0.0000 / −0.001 | −0.001 / 0.0000 | **0.358 / 0.326 / 0.373** |

- **皮肤（主目标，符合预期）**：三机位脸部 ROI luma 降 **14.4–16.7**（face 机位 225.0→210.6；full 225.8→209.1；half 187.1→172.6），p05 降 22–27、p95/p99 降 10–13、max 降 9–11；饱和度 +0.0623~+0.0780、Δ(R−G) +8.78~+10.28；梯度 face 机位 +13.54%、full 脸部 +42.58%、身体 +33.47%/+50.19%，高通 std +3.8%~+60.5%（half 脸部因暗部/发丝噪声略降 −9.4%）；luma≥250 全 0%（A 本已 0%，B 峰值进一步下降）。与 v2e 相比皮肤收益相当甚至略高（face 机位 luma −14.39 vs −14.04、sat +0.0753 vs +0.0732、Δ(R−G) +9.75 vs +9.44、grad +13.54% vs +9.99%）。
- **背景 ROI 保持（关键差异，符合预期）**：三机位 Δluma = −0.007 / +0.004 / +0.001（≤0.01 luma），Δsat = 0.0000，Δ(R−G) ≤0.008，MAE 0.236–0.358 与 A/A2 噪声（0.326–0.343）同量级，changed>4 仅 0.000–0.007%，max|gray| 2–8（TSR 边缘噪声）→ `MainBGPlane` 为 Unlit，不受方向光缩放影响，**背景画面保持不变**（对比 v2e PPV 的 −21~−25）。
- **服装/头发（受同一组方向光照明，预期副作用）**：outfit_control luma 降 **−19.38 / −18.48 / −15.20**（MAE 19.5/18.2/15.5，chg>4 78–97%），饱和度 +0.0204~+0.0451，梯度 −5%~−9%（高光变柔）；即灯光缩放不是"皮肤专属"，除 Unlit 背景外，角色所有受光部件（皮肤/服装/头发/眼睛）一起变暗，幅度与 v2e PPV 的服装变化（−17.6~−19.4）基本相同。
- **24px 门控块**：full 296 块、bbox `[528,96,912,1008]` peak −36.10 @(720,264)；half 474 块、bbox `[672,144,1200,1080]` peak −36.93 @(1080,552)；face 672 块、bbox `[408,264,1248,1080]` peak −39.21 @(912,792)。门控块全部落在角色轮廓内（皮肤+服装+头发），背景区域在 bbox 外不变；signed gray diff 为负（变暗）。
- A2 恢复后：全图 MAE 0.31–0.36≈噪声，ROI Δluma |≤0.063|、Δsat |≤0.0048|，B 差异完全消失（B−A2 与 B−A 同值）。

## 7. 审图板目视（已实际查看 3 张 JPG）

- `review_face_AB.jpg`：**背景墙/面板/蓝带与 A 完全一致（亮白高调不变）**；只有角色变暗——3× 脸部 B 肤色由浅桃白变为更浓的暖桃色，脸颊/唇周血色更实，下巴白高光变柔不再被冲淡；2× 服装控制区 B 明显变暗（黄条/护甲亮度下降）、饱和度略升；B−A×4 差值板只有角色轮廓内彩色差异，背景全黑（Δ≈0）。
- `review_half_AB.jpg`：背景墙面与地面反光不变；3× 脸部/3× 大腿 B 更暗更红润（大腿 grad +50%、sat +0.090、Δ(R−G)+13.47）；3× 服装控制区变暗、布料颜色略浓；diff 板只有角色剪影。
- `review_full_AB.jpg`：整幅背景不动（对比 v2e 背景明显变灰），角色整体变暗、肤色更浓，全身 A/B 明暗分离更明显；6× 脸部 B 更暖更实；3× 大腿、服装均变暗；diff 板仅角色剪影（背景黑）。
- 综合：**灯光 ×0.7 生效，达成"背景不变的前提下压低脸部高光/提升肤色层次"：脸部 luma 225→210.6、sat +0.075、Δ(R−G) +9.75、grad +13.5%，背景 ROI Δluma ≤0.01；代价是角色服装/头发同样变暗 −15~−19 luma（被同组方向光照明的必然结果）。**

## 8. 验收表

| 项 | 结果 | 依据 |
|---|---|---|
| 开关实现：缺省不改灯；clamp[0.05,4]；1.5s 一次逐灯 SetIntensity(before×scale)+MarkRenderStateDirty；逐灯 6 行+汇总+拍照前 after 行；A/A2 on=0 无逐灯行 | PASS | 代码 `ApplyLookdevLightScale`；B 日志 6 行 before=4.4/1.9/1.5/4.2/2.8/1.5 → after=3.08/1.33/1.05/2.94/1.96/1.05、`applied=6`；`lookdev_light_after` 6 行 intensity=target；A/A2 仅 `arg=0.000 ... on=0 applied=0` |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0（15:36:26–15:36:54） |
| 9 次拍摄 exit=0（无重试） | PASS | 9/9 exit=0、attempts=1、wall 18.9–22.9 s、总 183.1 s |
| 日志不变量一致、唯一不同 lightscale 组、旧开关全 off、错误 0 | PASS | `log_check.json` ok=true；mismatch_groups 仅 `lookdev_lightscale`/`lookdev_lightscale_summary`/`lookdev_light_after`；旧皮肤/PPV/hair/leather/weapon 全 off；错误计数全 0（`lookdev_space` 呼吸相位字段归一化见 §5） |
| 9 张 1920×1080 PNG + metrics.json + log_check.json + 3 review JPG | PASS | §4/§6/§9 |
| 皮肤 ROI 改善（luma 降、饱和度/Δ(R−G)/grad 升） | PASS | face 机位脸部 luma 225.0→210.6（−14.39）、p05 −22、p95 −12、max −9、sat +0.0753、Δ(R−G)+9.75、grad +13.54%；full 脸部 luma −16.67、grad +42.58%、grad +42.58%、sat +0.0780；身体 half luma −18.33、grad +50.19%、hp +60.53%、sat +0.0902、Δ(R−G)+13.47 |
| 背景 ROI 保持（预期 Δ≈0） | PASS | 三机位 Δluma −0.007/+0.004/+0.001、Δsat 0.0000、MAE 0.24–0.36≈噪声、max\|gray\| 2–8 |
| A2 恢复后与 A 一致 | PASS | A-A2 全图 MAE 0.31–0.36；ROI Δluma ≤0.063、Δsat ≤0.0048；B−A2 保持全部差异 |
| 服装 ROI 变化记录 | PASS（副作用） | outfit_control luma −19.38/−18.48/−15.20、MAE 19.5/18.2/15.5、sat +0.02~+0.045；受同组方向光照明的必然结果，非皮肤专属 |
| 未改 docs/资产、未 commit、未触碰 Blender worker 文件 | PASS | git 仅工作区 C++/脚本/证据（见 §9） |

## 9. 文件清单

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`LightScale`、`bLightScaleSet`、`bLookdevLightScaleApplied`、`LookdevLightScaleApplied`、`ApplyLookdevLightScale`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（`BeginPlay` 解析 `-CBJQMainLightScale=`；`Tick` 1.5s 应用/关闭汇总；`ApplyLookdevLightScale()`；拍照前 `lookdev_light_after`）。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2f.ps1`、`Pipeline/make_lookdev_ue_skin_v2f_board.py`、`Pipeline/check_lookdev_ue_skin_v2f_logs.py`。
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2f/`：`report.md`、`DONE.flag`、9×(png+log) `A_/B_/A2_{full,half,face}`、`shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`、`metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`、`review_{full,half,face}_AB.jpg`。
- 未改 docs/、未改资产、未 commit/push。

## 10. 缺口 / Unknown

1. **服装/头发/眼睛也一起变暗**：×0.7 作用于全部 6 盏方向光，角色所有受光材质（皮肤、服装、头发、眼睛、武器）同步变暗 −15~−19 luma（与 v2e PPV 的服装降幅 −17.6~−19.4 接近）；只有 Unlit 背景保持不变。若总控希望"皮肤变而服装不变"，需要下一步做按材质/槽位区分的照明或补光/材质 emissive 补偿（材质或灯层改动），不是单一全局灯光标量能做到的。
2. 整体观感：角色变暗、背景不变 → 角色与背景的对比关系改变（B 角色更暗更浓，背景更亮）；是否接受需总控审图；如需折中可试更低幅度（如 0.8/0.85）或只降正面主光（DirectionalLight_3/6）而非全部 6 灯（需按名字/位置选择性缩放，未测）。
3. 脸部 luma 210.6 仍高于 Blender v2 的 181.5（与 v2e 211 相同），毛孔/SSS 不会因灯光缩放而新增；faces half 的 grad −4.0%（暗部/发丝噪声影响），full/half 脸部与身体整体仍受益。
4. 仅 L_Main / girl001 / skin01101 / 现有 PPV（exp_bias 0.25）与 6 灯基线（4.4/1.9/1.5/4.2/2.8/1.5）下验证；其他角色/灯光/机位未测。
5. `lookdev_space` 中 body bounds/foot 字段含 idle 呼吸相位（非确定性），log_check 已明确归一化并在 §5 说明；未改该日志实现。

## 11. 总控审图与判定（2026-12-31）

- **实看审图板**（`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`）：
  - 三机位背景墙/面板/蓝带/地面反光与 A 完全一致，B−A×4 差值板背景全黑（仅角色剪影内有彩色差异）。
  - 角色整体变暗：3× 脸部 B 肤色由浅桃白变为更浓的暖桃色、脸颊/唇周血色更实、下巴白高光变柔不再被冲淡；2×/3× 服装与头发同步变暗（黄条/护甲亮度下降）；全身 A/B 明暗分离更明显。
  - 无偏色、无过曝、无破图；6× 脸部可见梯度 +42.58%、饱和度 +0.078、Δ(R−G) +10.28。
- **判定：达成主目标，保留 B 为候选**（`-CBJQMainLightScale=0.7`，默认关闭、仅运行时；不改默认预设/资产）。**灯光缩放方向本轮收尾**：不再追加 0.8/0.85 或主光单灯调参（除非用户要更轻档位）。
- **副作用（需用户知情）**：6 盏方向光同时照亮服装/头发/眼睛，它们随皮肤同步降亮 −15~−19 luma（仅 Unlit 背景保持）。这是全局灯光缩放的必然结果；若要"皮肤变而服装不变"需按材质/槽位补光或材质 emissive 补偿（未做）。**是否把 `-CBJQMainLightScale=0.7` 设为大厅默认属灯光/美术决策，交用户决定。**
- **剩余缺口**：脸部 luma 210.6 仍高于 Blender v2 的 181.5；毛孔/SSS 不因灯光缩放新增；仅 girl001/skin01101/L_Main 单场景验证。
- **验收（总控）**：功能 PASS（50/50 测试，`-CBJQMainLightScale` 读回 applied=6）；资源 PASS（9 张 1920×1080 PNG + metrics/log_check/review）；退出 PASS（9/9 exit=0，无重试）；唯一变量 PASS（日志唯一不同 `lookdev_lightscale*` 组，旧开关全 off）；背景保持 PASS（ROI Δluma ≤0.01、MAE≈噪声）；皮肤收益 PASS（face 脸部 luma 225.0→210.6、sat +0.075、Δ(R−G)+9.75、grad +13.5%）；A2 恢复 PASS；总控审图可见改善 PASS；副作用记录 PASS；默认预设未改 PASS。
- **QUALITY 一行记录**：2026-12-31 / UE 5.9 L_Main girl001 skin01101 1920×1080 TSR100 / 唯一变量 6 盏方向光强度 ×0.7（合计 16.3→11.41）/ A `Evidence/quality/2026-12-31-ue-skin-v2f/A_{full,half,face}.png`，B `.../B_{full,half,face}.png` / 9 次 exit=0（18.9–22.9s，无重试）/ 保留 B 候选（默认关闭；背景不变、皮肤高光压低/血色提升，服装头发同步变暗 −15~−19 luma；是否默认待用户决定）。
