# Round 07 环境光 / SkyLight 单变量对照（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`d6bf364`；代码+脚本提交 `ce4a01a`（本报告随后提交）。
证据目录（本地，已随本轮推送进 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round07-envlight\`（1x）与 `...\2026-12-31-round07-envlight-4x\`（4x）。

## 1. 条件与唯一变量

- 唯一变量：`-CBJQMainEnvLight=<0..4>`（新增运行时开关，默认 0/缺省 = 完全关闭，不生成任何对象；clamp 0..4）。1x 轮 B 组传 `1`，4x 补充轮 B 组传 `4`；A/A2 不传。
- 实现：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h/.cpp` 新增 `EnvLightIntensity`、`ApplyLookdevEnv()`、`LogLookdevEnv()`、`lookdev_shot` 三个 env 字段、`LogLookdevScene(bSceneLineOnly)` 参数；1.5s 在观察者位置 `(500,40,148)` 生成 Movable `ASkyLight`（`SLS_CapturedScene`、`bRealTimeCapture=false`、`bCaptureEmissiveOnly=false`、`bLowerHemisphereIsBlack=false`、`CubemapResolution=128`、`SkyDistanceThreshold=5.0`、`SetIntensity(1.0)`、`SetIndirectLightingIntensity(1.0)`、`SetLightColor(White)`、`RecaptureSky()` 一次）。详见 `investigation.md`。
- 捕获阈值修正（Verified）：首试默认 `SkyDistanceThreshold=150000` 时捕获全黑（`irr_l0=0.00000`）；引擎把 `SkyDistanceThreshold` 当作捕获视图近平面（`ReflectionEnvironmentCapture.cpp` 约 2860–2861 行），改 `5.0` 后捕获成功（`cubemap_valid=1 irr_l0=0.11261`）。共构建 2 次，最终 9 张图全部来自最终二进制。
- 公共拍摄参数（9 次完全一致）：`/Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<full|half|face>`；`__COMPAT_LAYER=HIGHDPIAWARE`。未传 FillScale / ContactShadow / Outfit* / Skin* / PerfLog。
- 构建 + 自动化：`powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`（passed=50，failed=0，exit=0；`Evidence\quality\2026-12-31-round07-envlight\build_and_test_summary.json`）。
- 新增脚本：`Pipeline/run_lookdev_round07.ps1`（OutDir 默认 `Evidence\quality\2026-12-31-round07-envlight`、`-EnvIntensity 1`）、`Pipeline/make_lookdev_round07_board.py`（`--out-dir/--b-env`）、`Pipeline/check_lookdev_round07_logs.py`（`--out-dir/--env`）；默认值保持 1x 轮不变，4x 轮通过参数复用。
- 机位（与 Round03/04/05 相同）：full loc(500,40,148) look(0,80,92) FOV38；half center(5.135,119.702,119.643) height 95.7064 frac 0.72 FOV35 dist 374.74 loc(374.455,56.179,119.643)；face center(−0.025,120.888,153.337) height 29.9266 frac 0.48 FOV35 dist 175.77 loc(173.200,91.093,153.337)（face 隐藏武器）。

## 2. 九次运行（1x，`shots_run.json`）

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

9/9 exit=0、shot=true、attempts=1（无 exit=3 重试），wall 18.7–19.1s，PNG 1920×1080（2.41–2.51MB）。

## 3. 日志核对（1x，`log_check.json` / `log_check_stdout.txt`，`ok=true`）

- 不变量组逐行一致（A=B=A2，SHA1 相同）：lookdev_light×6、lookdev_ppv×1、lookdev_scene（屏蔽 sky_lights 与 viewport 后）、lookdev_space×1、lookdev_cam（full 0 / half 2 / face 2）、lookdev_faceclip×1、lobby_mat×1、apply×1、state=enter×1、lookdev_shot（屏蔽 env_* 字段后）×1、bg×1、bg_plane×1、lookdev_outfit×2、lookdev_hair×1、lookdev_skin×2、character_life×1、house_anim×2、realism_pilot×1。
- 环境光开关核对（full/half/face 均通过）：
  - A/A2：`lookdev_env arg=0.000 target=env_skylight on=0 applied=0 phase=idle skylight=none ... scene_sky_lights=0`；`lookdev_scene` 仅 `sky_lights=0`；`lookdev_shot ... env_arg=0.000 env_on=0 env_cubemap_valid=0`；无 `lookdev_skylight` 行。
  - B：`lookdev_env arg=1.000 ... on=1 applied=1 phase=apply skylight=SkyLight_0 source_type=0 realtime=0 intensity=1.000 cubemap_res=128 sky_distance=5.0 lower_hemi_black=0 capture_calls=1 cubemap_valid=0 irr_l0=0.00000 loc=X=500.000 Y=40.000 Z=148.000 mobility=2 visible=1 scene_sky_lights=1` → 1.5s `lookdev_scene ... sky_lights=1 ... viewport=1920x1080`（B 共 2 行：`[0, 1]`）→ 拍照前 `lookdev_env ... phase=shot ... cubemap_valid=1 irr_l0=0.11261 ...`；`lookdev_shot ... env_arg=1.000 env_on=1 env_cubemap_valid=1`。
  - 唯一不同的 scene 字段是 `sky_lights`（0→1）与第二行的 `viewport`（BeginPlay 首行 0x0 → 1.5s 1920x1080，属记录时机，不是场景参数）。
  - 其他实验开关均关闭：outfit（weapon/leather）`arg=0.000 ... on=0 applied=0`、hair、skin Subsurface/Specular 同。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 4. 指标（1x，`metrics.json`，完整输出 `board_stdout.txt`）

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | 全图 Δluma |
|---|---|---:|---:|---:|---:|---:|
| full | A vs B | 0.3547 | 48.85 | 0.354% | 0.011% | +0.038 |
| full | A vs A2 | 0.3281 | 50.22 | 0.176% | 0.007% | +0.010 |
| half | A vs B | 0.3934 | 48.24 | 0.471% | 0.007% | +0.047 |
| half | A vs A2 | 0.3309 | 50.84 | 0.161% | 0.001% | −0.005 |
| face | A vs B | 0.4282 | 46.91 | 0.729% | 0.023% | +0.083 |
| face | A vs A2 | 0.2882 | 51.86 | 0.098% | 0.002% | +0.003 |

- 16 个 ROI 的 Δluma(B−A) 全为正（+0.050 ~ +0.503 / 255，约 0.02%–0.20%），最大为 face 机位 outfit（+0.503）、full 机位 outfit（+0.418）、half 机位 face（+0.322）；脸/皮肤/头发仅 +0.05 ~ +0.32；A2−A 在 −0.067 ~ +0.109。ROI std 全部略降（−0.01 ~ −0.71），p95 基本不变（≤ +0.05）。
- SkyLight 生效证据：`irr_l0=0.00000 → 0.11261`、`cubemap_valid 0 → 1`、`sky_lights 0 → 1`；A_vs_B MAE 为噪声的 1.08× / 1.19× / 1.49×，changed>4 为噪声的 2.0× / 2.9× / 7.4×，B_vs_A2 与 A_vs_B 同量级 → 差异真实但幅度很小。

## 5. 审图（1x）

- 总控实看 `review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg`（A | B | B−A×4 + 局部放大）：三张图 A/B 全图肉眼基本一致；`B−A×4` 仅见极弱角色轮廓/衣缘/发丝边线差值（宽 1–2px 浅色轮廓带），无成片亮度变化；face 2.5× 脸部、half 3× 脸部/2× 头发无可辨差别；金属/武器高光一致；无退化（无偏色/过曝/糊化），也无可见收益。
- 判定：1x 无收益 → 追加 Round07-2（强度 4，clamp 上限）同开关对照。

## 6. 补充：Round 07-2 环境光强度 4（`-CBJQMainEnvLight=4`）

### 6.1 条件与运行

- 唯一变量：`-CBJQMainEnvLight=4`（复用 Round07 开关，clamp 上限 4；A/A2 不传）。其余条件、脚本、二进制与 Round07 完全相同（未改 C++、未重建；Round07 的 50/50 测试继续适用）。
- 9 次运行 A/B/A2 × full/half/face：全部 exit=0、shot=true、attempts=1（无重试），wall A 18.9/18.6/18.8s、B 18.6/18.7/18.7s、A2 19.5/18.9/18.6s，1920×1080。
- 日志核对 `ok=true`（`log_check_4x.json`）：不变量组 A=B=A2 SHA1 一致；B 日志 `lookdev_env arg=4.000 ... intensity=4.000 ... sky_distance=5.0 ... cubemap_valid=1 irr_l0=0.11261`（apply 与 shot 均 intensity=4.000）；`sky_lights=1`；A/A2 `on=0 applied=0`；其他开关全关；错误 0。
- 强度生效说明：`irr_l0=0.11261` 与 1x 相同是预期的（SH 存捕获场景辐照度、不含 intensity 乘数，Intensity 在渲染端计算）；图像 Δluma 相对 1x 放大 2.7–6.7×（多数 3.5–4.9×），证明强度 4 生效。

### 6.2 指标（`metrics_4x.json`）

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | 全图 Δluma | 1x A_vs_B MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| full | A vs B | 0.4685 | 43.09 | 0.769% | 0.139% | +0.131 | 0.3547 |
| full | A vs A2 | 0.3710 | 49.93 | 0.190% | 0.003% | +0.010 | — |
| half | A vs B | 0.5523 | 41.00 | 1.263% | 0.235% | +0.209 | 0.3934 |
| half | A vs A2 | 0.3816 | 49.05 | 0.266% | 0.011% | +0.010 | — |
| face | A vs B | 0.6192 | 39.89 | 1.643% | 0.385% | +0.306 | 0.4282 |
| face | A vs A2 | 0.3502 | 49.47 | 0.225% | 0.010% | −0.015 | — |

- ROI Δluma(B−A)：全正 +0.051 ~ +1.813 / 255（face outfit +1.813、half face +1.587、full outfit +1.503、half skin +0.959、full skin +0.853、full eye +0.708、half eye +0.684、face eye +0.547；full face 仅 +0.051、face face +0.156）；A2−A 均 ≤ ±0.113；15/16 ROI 相对 1x 同向放大 2.7–6.7×（近似线性）。
- 对比度：所有 ROI std 略降（−0.06 ~ −2.13，如 full skin 13.58→11.45、half skin 15.69→13.91、face hair 32.19→31.04），p95 除 half outfit +1.00 外均 0 或 −0.25/−0.05 → 环境光主要是均匀提亮暗部（p05 +1~+7.7）、略压平对比，未见高光端层次增强。changed>20 全图 0.139%/0.235%/0.385%，集中在轮廓边缘与暗部衣料。

### 6.3 审图与判断（总控实看 `review_4x_*_AB.jpg`）

- 全图 A/B 仍几乎不可辨；`B−A×4` 轮廓/边缘带比 1x 更明显（角色轮廓、肩带/腰带、发缘、枪身边线、背景板与角色交界），half 3× 脸部/2× 服装/金属 B 略暖亮一点点；无过曝/偏色/糊化。
- **判断：环境光（SkyLight 捕获场景）方向连续两轮（1x、4x）无可见明暗层次收益 → 停止方向，不保留候选，保留 A 基线；开关 `-CBJQMainEnvLight` 保持默认关闭保留复用。**
- 根因（Derived，未单独验证）：捕获场景辐照度低（`irr_l0=0.11261`）+ 6 盏方向光主导（KeyWarm 4.4、RimCyan 4.2 等），环境光只均匀提亮暗部并略压平对比；要接近原版质感需 3D 大厅场景/反射捕获/材质与灯光重平衡（属美术/架构方向，需用户决定）。

## 7. 验收（PASS / FAIL / SKIP / BLOCKED 分开）

| 项 | 结果 | 说明 |
|---|---|---|
| C++ 构建 + 自动化 50 项 | PASS | 50/50，`CPP build and automation checks succeeded.` |
| 运行正常退出 | PASS | 1x 9/9、4x 9/9 exit=0，attempts=1，无重试 |
| 资源完整 | PASS | 18 张 1920×1080 PNG + 18 份日志 + shots_run/metrics/log_check/investigation/report 齐 |
| 唯一变量 | PASS | `log_check.json` / `log_check_4x.json` 均 ok=true，不变量 SHA1 一致，仅 env 开关字段不同 |
| 恢复默认（A/A2） | PASS | A/A2 `env_arg=0.000 on=0 applied=0`、`sky_lights=0`、无 SkyLight 行 |
| 开关生效 | PASS | B `cubemap_valid=1 irr_l0=0.11261`、`sky_lights 0→1`、intensity=1/4 日志一致；Δluma 随强度近似线性放大 |
| 可见明暗层次改善 | FAIL | 1x/4x 全图肉眼几乎不可辨；ROI Δluma ≤1.81/255（≤0.71%），std 略降（压平），无高光层次增强 |
| 候选保留 | FAIL（不保留） | 连续两轮无可见收益 → 停止方向，保留 A 基线 |
| 帧时影响 | SKIP | 未测（SkyLight 捕获一次，成本预期很小，未采样） |
| 其他捕获位置 / 指定 cubemap / 反射捕获 / 3D 大厅 / 灯光重平衡 | SKIP | 本轮不做，记 BACKLOG，属美术/架构方向需用户决定 |

**QUALITY 一行记录**：`d6bf364 + ce4a01a | 1920×1080 (TSR100) | 唯一变量 -CBJQMainEnvLight=1 及补充 =4（运行时 SkyLight SLS_CapturedScene 观察者位置捕获，sky_distance 5.0） | A/B/A2 原生 PNG+日志 Evidence/quality/2026-12-31-round07-envlight{,-4x}/ | 帧时未测 | 18/18 exit=0 | 不保留：1x/4x 均无可见明暗层次收益（Δluma ≤1.81/255，std 略降）→ 停止环境光方向，保留 A 基线`

## 8. 文件

- 代码/脚本（提交 `ce4a01a`）：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h/.cpp`、`Pipeline/run_lookdev_round07.ps1`、`Pipeline/make_lookdev_round07_board.py`、`Pipeline/check_lookdev_round07_logs.py`。
- 本目录（压缩审图/指标）：`report.md`、`review_{full,half,face}_AB.jpg`（1x）、`review_4x_{full,half,face}_AB.jpg`（4x）、`metrics.json`、`log_check.json`、`investigation.md`、`metrics_4x.json`、`log_check_4x.json`、`investigation_4x.md`。
- 本地原始证据（已入 Git）：`Evidence\quality\2026-12-31-round07-envlight\`、`Evidence\quality\2026-12-31-round07-envlight-4x\`：各 9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`log_check_stdout.txt`、`board_stdout.txt`、`review_*_AB.jpg`、`investigation.md`、`report.md`（1x 另有 `build_and_test_summary.json`）。
- 另：`Evidence\quality\2026-12-31-blender-look\`（Blender Cycles 渲染对照：hero_girl001_2k.png、closeup_face_2k.png、closeup_bust_2k.png、脚本/报告）随本轮一并入库。

## 9. 安全 / 隐私

- 无 API key、token、密码或个人信息；仅项目自有资产渲染与运行时日志。报告/日志/JSON 中无凭据字符串（秘密扫描仅命中本句自身）。未改默认预设、未改资产、未自动启用开关。
