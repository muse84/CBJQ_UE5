# Round 07 调查 — 环境光（SkyLight）能否改善大厅人物明暗层次

日期：2026-12-31。仓库 `G:\CBJQ_UE5`。证据目录：`Evidence\quality\2026-12-31-round07-envlight\`（本地，不入 git）。

## 1. 现状（已核实）

- `L_Main`（`Pipeline/ue/build_main_level.py`）：6 盏 Movable 方向光（MainKeyWarm 4.4 / MainFillCool 1.9 / MainFillWarm 1.5 / MainRimCyan 4.2 / MainRimWarm 2.8 / MainTop 1.5）+ 1 个 unbound PPV + 2D 背景板 `MainBGPlane`（`/Game/CBJQ/MainUI/M_MainBG` Unlit，位于角色后方 x≈-262）+ PlayerStart。
- 无 SkyLight、无点光/聚光/矩形光、无 ReflectionCapture、无地面。A 组日志 `lookdev_scene dir_lights=6 sky_lights=0 point=0 spot=0 rect=0 ppv=1`；`lookdev_env on=0 applied=0 skylight=none scene_sky_lights=0`。
- 角色 `girl001/skin01101`，face clip `dlg_stand01`（睁眼），freeze 0.8，机位 full/half/face 与 Round04/05 相同（`lookdev_cam`/`lookdev_shot` 坐标一致）。
- 现有 lookdev 开关写法（`CBJQMainMenuGameMode.cpp` BeginPlay 解析 + Tick Now>=1.5s 延迟应用 + CLI 默认 0/缺省关闭 + `CBJQ_MAIN lookdev_*` 日志）直接沿用。

## 2. 本轮实现（运行时、默认关闭）

- 新开关 `-CBJQMainEnvLight=<0..4>`（默认 0，clamp 0..4；缺省/0 时 `ApplyLookdevEnv()` 永不被调用，不生成任何对象，只多打一行 `lookdev_env ... on=0 applied=0 phase=idle`）。
- `CBJQMainMenuGameMode.h/.cpp` 新增：
  - 成员 `EnvLightIntensity`（默认 0）、`bLookdevEnvApplied`、`UPROPERTY() TObjectPtr<ASkyLight> LookdevSkyLight`；
  - `ApplyLookdevEnv()`：`Now >= 1.5` 时在 `GMainCamLoc (500,40,148)`（观察者位置）`SpawnActor<ASkyLight>`，`USkyLightComponent::SetMobility(EComponentMobility::Movable)`，`SourceType = SLS_CapturedScene`，`bRealTimeCapture=false`，`bCaptureEmissiveOnly=false`，`bLowerHemisphereIsBlack=false`，`CubemapResolution=128`，`SkyDistanceThreshold=5.0`（见 §3 尝试 1），`SetIntensity(arg)`，`SetIndirectLightingIntensity(1)`，`SetLightColor(White)`，`RecaptureSky()` 一次，`MarkRenderStateDirty()`；然后打 `lookdev_env phase=apply` + 追加一行仅含 scene 字段的 `lookdev_scene`（`LogLookdevScene(true)`，不重复 light/ppv 行）。
  - `LogLookdevEnv(Phase)`：统一格式一行（arg / on / applied / phase / skylight 名 / source_type / realtime / intensity / cubemap_res / sky_distance / lower_hemi_black / capture_calls / cubemap_valid=GetProcessedSkyTexture()!=nullptr / irr_l0=GetIrradianceEnvironmentMap().GetLuminance().V[0] / loc / mobility / visible / scene_sky_lights）。A/A2 在 BeginPlay 打 `phase=idle on=0`；B 在 1.5s 打 `phase=apply`、在 8s 拍照前打 `phase=shot`。
  - `lookdev_shot` 追加 `env_arg=%.3f env_on=%d env_cubemap_valid=%d` 三个 env 字段（其余字段与之前完全一致）。
- 未改 `build_main_level.py`、任何资产、PPV、方向光、材质、相机、默认预设、`docs/`；未 commit/push；其他实验开关全部默认关闭（日志验证 outfit/hair/skin 均 `arg=0.000 ... on=0 applied=0`）。

## 3. 尝试与证据

### 尝试 1（失败）：默认捕获近平面（SkyDistanceThreshold=150000）

- 第一次构建（50/50 测试通过）后跑 9 次：全部 exit=0/shot=true（18.6–19.1s）。
- 日志：`lookdev_env phase=apply ... skylight=SkyLight_0 source_type=0 ... cubemap_valid=0 irr_l0=0.00000 ... scene_sky_lights=1`；`phase=shot ... cubemap_valid=1 irr_l0=0.00000`。`lookdev_scene` 第二行 `sky_lights=1`。
- 指标：A_vs_B MAE 0.3452/0.3740/0.3760（full/half/face）≈ A_vs_A2 噪声 0.3206/0.3516/0.3286；B 图与 A 无可测差异 → **SkyLight 存在但不发光（捕获全黑）**。
- 根因（Derived，附引擎源码）：`Engine/Source/Runtime/Renderer/Private/ReflectionEnvironmentCapture.cpp` 的 `FScene::UpdateSkyCaptureContents()` 对 `SLS_CapturedScene` 传入 `SkyLightNearPlane = FMath::Max(CaptureComponent->SkyDistanceThreshold, 5.0f)`（约 2860–2861 行），`CaptureSceneIntoScratchCubemap()`（2314 行起）把它当作捕获视图 **NearPlane**（`NearPlane = bCapturingForSkyLight ? SkyLightNearPlane : GReflectionCaptureNearPlane`）。默认 `SkyDistanceThreshold=150000` 把 150000uu 以内的全部场景（背景板距相机约 760uu、角色约 500uu）裁掉 → 捕获全黑、辐照度 SH 为 0。这对应头文件注释「距离天空光超过 SkyDistanceThreshold 的几何才会被纳入天空」。

### 尝试 2（成功）：SkyDistanceThreshold=5.0

- 只改一行 `C->SkyDistanceThreshold = 5.f`（捕获视图近平面最小值；不是改变量、不是调光照），重新 `build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`（50 passed / 0 failed，`Evidence\cpp_tests_summary.json`）。
- 重跑全部 9 次（覆盖旧图）：全部 exit=0、timedOut=false、attempts=1、shot=true，wall 18.7–19.1s。
- 日志（三个机位一致）：`phase=apply ... sky_distance=5.0 lower_hemi_black=0 capture_calls=1 cubemap_valid=0 irr_l0=0.00000 loc=X=500.000 Y=40.000 Z=148.000 mobility=2 visible=1 scene_sky_lights=1`（apply 时刻捕获尚未在渲染线程完成）；`phase=shot ... cubemap_valid=1 irr_l0=0.11261 ...`（6.5s 后 cubemap 有效、SH 亮度常数项非零）；`lookdev_scene` 第二行 `dir_lights=6 sky_lights=1 ...`；`lookdev_shot ... env_arg=1.000 env_on=1 env_cubemap_valid=1`。
- 结论：`SLS_CapturedScene` 捕获生效（无需回退到 `SLS_SpecifiedCubemap` + 引擎 cubemap），SkyLight 真的存在并产生非零环境辐照（`irr_l0=0.11261`）。

## 4. 最终 SkyLight 方案（B 组 `-CBJQMainEnvLight=1`）

| 项 | 值 |
|---|---|
| Actor | `ASkyLight`，运行时 `SpawnActor`，命名 `SkyLight_0`，仅 B 存在（A/A2 `sky_lights=0`） |
| 位置 | `X=500.000 Y=40.000 Z=148.000`（= `GMainCamLoc`，观察者位置；对角色前方背景板取景） |
| Mobility | `Movable`（mobility=2） |
| SourceType | `SLS_CapturedScene`（source_type=0），`bRealTimeCapture=false` |
| 捕获参数 | `bCaptureEmissiveOnly=false`，`bLowerHemisphereIsBlack=false`（背景板在水平面以下占大部分，关掉下半球涂黑避免丢弃），`CubemapResolution=128`，`SkyDistanceThreshold=5.0` |
| 强度/颜色 | `SetIntensity(1.0)`，`SetIndirectLightingIntensity(1.0)`，`SetLightColor(White)` |
| 捕获调用 | `RecaptureSky()` 1 次（1.5s 应用时）；8s 拍照前 `cubemap_valid=1`、`irr_l0=0.11261`（full/half/face 三份 B 日志完全一致） |
| 不改 | 地图 umap、资产、PPV、6 盏方向光、材质、相机、默认预设 |

## 5. 证据索引

- `A_*.png/log`、`B_*.png/log`、`A2_*.png/log`（9 组，最终二进制）；`shots_run.json`；`metrics.json`；`log_check.json`；`log_check_stdout.txt`；`board_stdout.txt`；`review_full_AB.jpg`（371KB）、`review_half_AB.jpg`（424KB）、`review_face_AB.jpg`（369KB）；`build_and_test_summary.json`。
- 关键日志（B_full.log）：`CBJQ_MAIN lookdev_env ... phase=apply ... skylight=SkyLight_0 source_type=0 ... intensity=1.000 ... sky_distance=5.0 lower_hemi_black=0 capture_calls=1 ... mobility=2 visible=1 scene_sky_lights=1`；`... phase=shot ... cubemap_valid=1 irr_l0=0.11261 ...`。
- 失败尝试 1 的原始图/日志已被尝试 2 覆盖（同一路径）；数据保留在本文件 §3。
- `log_check.json`：`ok=true`，三个 preset 的 `env_check.ok=true`、`scene_sky_lights_ok=true`，9 份日志 `Failed to compile`=0 / `LogMaterial: Error`=0 / `Log\w+: Error:`=0；不变量组 SHA1 A=B=A2（lookdev_scene 在屏蔽 `sky_lights` 与 `viewport` 后一致；viewport 差异仅因 B 第二行 scene 在 1.5s 视口已就绪 1920x1080，而 BeginPlay 首行 0x0）。
