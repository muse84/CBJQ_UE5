# Round 07 环境光 / SkyLight 单变量对照（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，HEAD=`d6bf364`（基线工作区干净；本轮只改 C++ 开关实现 + 新增 07 脚本/证据，未改 docs/资产/默认预设，未 commit/push）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round07-envlight\`。

## 1. 条件与唯一变量

- 唯一变量：`-CBJQMainEnvLight=1`（新增运行时开关，默认 0/缺省 = 完全关闭，不生成任何对象；clamp 0..4）。B 组启用，A/A2 不传。
- 实现：`CBJQMainMenuGameMode.h/.cpp` 新增 `EnvLightIntensity`、`ApplyLookdevEnv()`、`LogLookdevEnv()`；1.5s 在观察者位置 `(500,40,148)` 生成 Movable `ASkyLight`（`SLS_CapturedScene`、`bRealTimeCapture=false`、`bCaptureEmissiveOnly=false`、`bLowerHemisphereIsBlack=false`、`CubemapResolution=128`、`SkyDistanceThreshold=5.0`、`SetIntensity(1.0)`、`SetIndirectLightingIntensity(1.0)`、`SetLightColor(White)`、`RecaptureSky()` 一次）。详见 `investigation.md`。
- 公共拍摄参数（9 次完全一致）：`/Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<full|half|face>`；`__COMPAT_LAYER=HIGHDPIAWARE`。未传 FillScale / ContactShadow / Outfit* / Skin* / PerfLog。
- 构建 + 自动化：`powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`（passed=50，failed=0，exit=0，2026-12-31 13:33 左右；`build_and_test_summary.json`）。共构建 2 次（第一次 150000 捕获全黑 → 改 `SkyDistanceThreshold=5.0` 后重新构建，最终 9 张图全部来自最终二进制）。
- 新增脚本：`Pipeline/run_lookdev_round07.ps1`（OutDir 默认 `Evidence\quality\2026-12-31-round07-envlight`、`-EnvIntensity 1`）、`Pipeline/make_lookdev_round07_board.py`、`Pipeline/check_lookdev_round07_logs.py`（`--env 1`）。

## 2. 九次运行（`shots_run.json`，最终二进制）

| 运行 | phase | preset | exit | timeout | wall(s) | attempts | shot | retryNote |
|---|---|---|---:|---|---:|---:|---|---|
| A_full | A | full | 0 | false | 18.8 | 1 | true | "" |
| A_half | A | half | 0 | false | 18.7 | 1 | true | "" |
| A_face | A | face | 0 | false | 18.8 | 1 | true | "" |
| B_full | B | full | 0 | false | 19.0 | 1 | true | "" |
| B_half | B | half | 0 | false | 18.7 | 1 | true | "" |
| B_face | B | face | 0 | false | 19.1 | 1 | true | "" |
| A2_full | A2 | full | 0 | false | 19.0 | 1 | true | "" |
| A2_half | A2 | half | 0 | false | 18.7 | 1 | true | "" |
| A2_face | A2 | face | 0 | false | 18.8 | 1 | true | "" |

9/9 exit=0、shot=true、attempts=1（无 exit=3 重试），wall 18.7–19.1s。

## 3. 日志核对（`log_check.json` / `log_check_stdout.txt`，`ok=true`）

- 不变量组逐行一致（A=B=A2，SHA1 相同）：lookdev_light×6、lookdev_ppv×1、lookdev_scene（屏蔽 sky_lights 与 viewport 后）、lookdev_space×1、lookdev_cam（full 0 / half 2 / face 2）、lookdev_faceclip×1、lobby_mat×1、apply×1、state=enter×1、lookdev_shot（屏蔽 env_* 字段后）×1、bg×1、bg_plane×1、lookdev_outfit×2、lookdev_hair×1、lookdev_skin×2、character_life×1、house_anim×2、realism_pilot×1。
- 环境光开关核对（full/half/face 均通过）：
  - A/A2：`lookdev_env arg=0.000 target=env_skylight on=0 applied=0 phase=idle skylight=none ... scene_sky_lights=0`（1 行）；`lookdev_scene` 仅 `sky_lights=0`；`lookdev_shot ... env_arg=0.000 env_on=0 env_cubemap_valid=0`；无 `lookdev_skylight` 行。
  - B：`lookdev_env arg=1.000 ... on=1 applied=1 phase=apply skylight=SkyLight_0 source_type=0 realtime=0 intensity=1.000 cubemap_res=128 sky_distance=5.0 lower_hemi_black=0 capture_calls=1 cubemap_valid=0 irr_l0=0.00000 loc=X=500.000 Y=40.000 Z=148.000 mobility=2 visible=1 scene_sky_lights=1` → 1.5s 追加 `lookdev_scene ... sky_lights=1 ... viewport=1920x1080`（B 共 2 行：`[0, 1]`）→ 拍照前 `lookdev_env ... phase=shot ... cubemap_valid=1 irr_l0=0.11261 ...`；`lookdev_shot ... env_arg=1.000 env_on=1 env_cubemap_valid=1`。
  - 唯一不同的 scene 字段是 `sky_lights`（0→1）与第二行的 `viewport`（BeginPlay 首行 0x0 → 1.5s 1920x1080，属于记录时机，不是场景参数）；其余字段完全一致。
  - 其他实验开关均关闭：outfit（weapon/leather）`arg=0.000 ... on=0 applied=0`、hair `arg=0.000 ... on=0 applied=0`、skin Subsurface/Specular `arg=0.000 ... on=0 applied=0`，无 `applied=1`。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 4. 指标（`metrics.json`，完整输出 `board_stdout.txt`）

全图差异：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | 全图 Δluma | diff_bbox |
|---|---|---:|---:|---:|---:|---:|---|
| full | A vs B | 0.3547 | 48.85 | 0.354% | 0.011% | +0.038 | [0,0,1920,1080] |
| full | A vs A2 | 0.3281 | 50.22 | 0.176% | 0.007% | +0.010 | — |
| full | B vs A2 | 0.3671 | 49.05 | 0.341% | 0.007% | −0.028 | — |
| half | A vs B | 0.3934 | 48.24 | 0.471% | 0.007% | +0.047 | [0,0,1920,1080] |
| half | A vs A2 | 0.3309 | 50.84 | 0.161% | 0.001% | −0.005 | — |
| half | B vs A2 | 0.3949 | 48.62 | 0.373% | 0.006% | −0.051 | — |
| face | A vs B | 0.4282 | 46.91 | 0.729% | 0.023% | +0.083 | [0,0,1920,1080] |
| face | A vs A2 | 0.2882 | 51.86 | 0.098% | 0.002% | +0.003 | — |
| face | B vs A2 | 0.4336 | 46.98 | 0.731% | 0.021% | −0.081 | — |

ROI（框沿用 Round03/04/05c 同一坐标；机位相同）：

| 预设 | ROI | luma A / B / A2 | Δluma B−A | Δluma A2−A | luma_std A→B | p05 Δ / p95 Δ | MAE A−B / A−A2 / B−A2 | changed>4 A−B |
|---|---|---|---:|---:|---|---|---:|---:|
| full | face [722,215,750,238] | 225.380 / 225.430 / 225.390 | +0.050 | −0.010 | 9.66→9.58 | 0.00 / 0.00 | 0.944 / 0.633 / 0.976 | 0.3% |
| full | hair [680,120,800,214] | 207.810 / 207.980 / 207.910 | +0.174 | +0.104 | 35.58→35.19 | +0.95 / 0.00 | 0.762 / 0.700 / 0.777 | 2.7% |
| full | eye [710,216,764,242] | 215.260 / 215.460 / 215.260 | +0.192 | +0.051 | 40.55→40.13 | +7.00 / 0.00 | 1.273 / 0.779 / 1.278 | 2.9% |
| full | skin [630,620,740,760] | 218.760 / 218.980 / 218.790 | +0.227 | +0.027 | 13.59→12.88 | +1.00 / 0.00 | 0.892 / 0.547 / 0.856 | 2.4% |
| full | outfit [660,300,760,420] | 100.900 / 101.320 / 100.990 | +0.418 | +0.109 | 70.93→70.72 | +1.00 / 0.00 | 0.904 / 0.630 / 0.938 | 3.4% |
| full | metal [495,95,650,290] | 194.660 / 194.770 / 194.710 | +0.111 | +0.040 | 45.04→44.76 | 0.00 / 0.00 | 0.554 / 0.495 / 0.565 | 1.7% |
| half | face [930,310,1005,338] | 186.230 / 186.550 / 186.230 | +0.322 | −0.025 | 81.67→81.57 | 0.00 / +0.05 | 1.415 / 0.782 / 1.300 | 5.2% |
| half | hair [875,170,1060,285] | 207.620 / 207.690 / 207.650 | +0.075 | −0.033 | 37.36→37.31 | +1.00 / 0.00 | 0.688 / 0.524 / 0.571 | 2.1% |
| half | eye [905,285,1020,325] | 199.150 / 199.290 / 199.150 | +0.143 | −0.067 | 52.13→52.11 | +0.05 / 0.00 | 1.538 / 0.913 / 1.433 | 5.6% |
| half | skin [800,900,875,1060] | 216.360 / 216.600 / 216.350 | +0.244 | −0.009 | 15.63→15.11 | +2.00 / 0.00 | 1.251 / 0.753 / 1.269 | 2.7% |
| half | outfit [840,500,1000,640] | 100.640 / 100.940 / 100.580 | +0.299 | −0.042 | 78.20→78.03 | +1.00 / 0.00 | 0.705 / 0.400 / 0.656 | 2.3% |
| half | metal [640,130,840,430] | 190.330 / 190.440 / 190.330 | +0.112 | −0.011 | 51.48→51.26 | 0.00 / 0.00 | 0.511 / 0.403 / 0.472 | 1.1% |
| face | face [895,622,992,690] | 224.440 / 224.500 / 224.450 | +0.055 | +0.001 | 33.68→33.51 | +0.25 / −1.00 | 1.027 / 0.576 / 1.030 | 0.9% |
| face | hair [745,300,1195,555] | 213.120 / 213.300 / 213.100 | +0.181 | +0.017 | 32.42→31.88 | +1.00 / 0.00 | 0.607 / 0.308 / 0.602 | 1.8% |
| face | eye [870,560,1075,625] | 200.340 / 200.510 / 200.340 | +0.172 | +0.007 | 45.39→45.07 | +1.00 / 0.00 | 1.541 / 0.725 / 1.548 | 5.3% |
| face | outfit [1040,760,1200,900] | 109.770 / 110.270 / 109.770 | +0.503 | 0.000 | 80.88→80.48 | +2.00 / 0.00 | 0.894 / 0.300 / 0.918 | 4.1% |

（face 机位的 body skin 与 metal 区域未取：face 取景无干净腿部皮肤、weapon 在 face 机位被隐藏；`regions` 中为 null。）

- SkyLight 生效证据：`irr_l0=0.00000 → 0.11261`（apply → shot），`cubemap_valid 0 → 1`，`sky_lights 0 → 1`；图像 A_vs_B 的 changed>4 是 A_vs_A2 噪声的 full 2.0×、half 2.9×、face 7.4×，A_vs_B MAE 是噪声的 1.08× / 1.19× / 1.49×，且 B_vs_A2 与 A_vs_B 同量级 → **差异真实但幅度很小**。
- ROI 方向：所有 15 个非空 ROI 的 Δluma(B−A) 全为正（+0.050 ~ +0.503 / 255，约 0.02%–0.20%）；A2−A 在 −0.067 ~ +0.109 之间。幅度最大的是 face 机位 outfit（+0.503）与 full 机位 outfit（+0.418）、half 机位 face（+0.322）；脸/皮肤/头发仅 +0.05 ~ +0.32。std（局部对比度）全部略降（−0.01 ~ −0.71），p95 基本不变（≤ +0.05）——即整体极轻微提亮/压平，没有增加高光层次。
- 结论：`SLS_CapturedScene` 在 `SkyDistanceThreshold=5.0` 后捕获成功、SkyLight 确实在发光（非 BLOCKED）；但以观察者位置对背景板做 IBL、intensity=1 时，对人物的环境光贡献只有 ~0.05–0.5 / 255 量级，全图 MAE 与 A/A2 噪声同量级，未见肉眼可见的明暗层次改善（`review_{full,half,face}_AB.jpg` 的 A/B 全图与 1.5×–4× 局部几乎一致，`B−A×4` 仅见极弱轮廓/边缘差值）。是否加大强度（0..4 已支持）、改捕获位置/半球色彩、或改用指定 cubemap 属下一轮参数选择，本轮未做（只验证 `-CBJQMainEnvLight=1` 单一变量）。

## 5. 审图（`review_full_AB.jpg` 371KB / `review_half_AB.jpg` 424KB / `review_face_AB.jpg` 369KB；A | B | B−A×4 + 脸部/头发/服装/金属放大）

- 三张图 A/B 全图肉眼基本一致；`B−A×4` 面板可见极弱的角色轮廓/衣缘/发丝边线差值（宽 1–2px 的浅色轮廓带），无成片亮度变化。
- face 2.5× 脸部、half 3× 脸部与 2× 头发：B 与 A 无可辨差别；`B−A×4` 在发丝边缘、眼部轮廓、领口/肩带有细线状差值（与 ROI eye changed>4 5.3–5.6% 对应，主要是轮廓边缘），皮肤面内几乎全黑。
- half 2× 金属/武器：A/B 金属高光一致，差值面板仅轮廓细线；face 2× outfit：同上。
- 无退化（无偏色/过曝/糊化可见），也无可见收益。总控需实际看 `review_*_AB.jpg` 判定是否值得以更高强度或不同捕获方案进入下一轮。

## 6. 改动 / 新增文件 / 缺口

- 改：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（仅新增 `-CBJQMainEnvLight` 开关、`ApplyLookdevEnv`/`LogLookdevEnv`、`lookdev_shot` 三个 env 字段、`LogLookdevScene(bSceneLineOnly)` 参数；默认路径不生成本轮任何新对象）。
- 新增：`Pipeline/run_lookdev_round07.ps1`、`Pipeline/make_lookdev_round07_board.py`、`Pipeline/check_lookdev_round07_logs.py`。
- 证据：`Evidence\quality\2026-12-31-round07-envlight\`：9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`log_check_stdout.txt`、`board_stdout.txt`、`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`、`build_and_test_summary.json`、`investigation.md`、本文件。
- 缺口/未验证：① 只测了 intensity=1 与观察者位置捕获，未测 2/4 强度、其他捕获位置、`SLS_SpecifiedCubemap` 回退（无需，捕获已生效）；② `irr_l0` 是 SH 亮度常数项（非物理单位），只用于证明非零；③ 环境光对人物明暗层次的改善在本轮参数下幅度很小（≤0.5/255 ROI），视觉上不构成可辨改善；④ 未改 docs/、未改资产、未 commit/push。
