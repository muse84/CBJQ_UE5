# M4 OpenSR 实机接入与性能验证（1280×720 阶段）

日期：2026-12-24

## 范围与结论

- UE 5.9 工程 `CBJQ` 已通过 `CBJQUpscale` 插件把 OpenSR 0.1.4 作为 `FSceneViewExtensionBase` + `ITemporalUpscaler` 接到真实 PIE 游戏视口（不是 SceneCapture 探针）。
- 默认保持关闭：`UCBJQUpscaleSettings::bEnableOpenSR=false`；本次 PIE 由脚本显式开启；关闭时走引擎默认 TSR。失败时插件 `bStrictFailure=true` 记录 `OpenSR failure` 并锁定本 session 回退 TSR。
- 1280×720、Preset K（0）、ScreenPercentage 66.6667 的一次 TSR baseline 与一次 OpenSR 实机固定序列均通过：6 个步骤全部生成实际游戏视口截图，OpenSR 无崩溃、无 `OpenSR failure`、CSV `eval_rc` 全为 0。
- 1440p 目标、确定性动画矩阵/录屏和连续实机性能门禁尚未完成；本报告不把 1280×720 数据当 1440p 结果。

## 本轮代码改动

- `CBJQUpscale.uplugin`：LoadingPhase `Default` → `PostConfigInit`；全局 compute shader 必须在 shader 类型初始化前注册，否则启动期断言 `GAllowLateShaderRegistration || !AreShaderTypesInitialized()`。
- `CBJQUpscaleModule.cpp`：shader 目录映射 `/Plugin/CBJQUpscale` → `<Plugins>/CBJQUpscale/Shaders`；Runtime 初始化延迟到 `OnPostEngineInit` 回调（PostConfigInit 阶段 engine/UObject/Settings CDO 尚不可用）。
- `CBJQOpenSRRuntime.cpp`：深度白名单增加 `DXGI_FORMAT_R32G8X24_TYPELESS`、`DXGI_FORMAT_D32_FLOAT_S8X24_UINT`（UE SceneDepth 的 `PF_DepthStencil` 实际格式）。
- `CBJQOpenSRSceneViewExtension.cpp` + `Shaders/Private/CBJQDecodeVelocity.usf`：
  - UE 5.9 `SceneVelocity` 在本机是 `PF_A16B16G16R16`（DXGI `R16G16B16A16_UNORM`，gamma 编码 + UNORM 打包），OpenSR 只接收 `RG16F`/`RG32F`。
  - 新增 8×8 compute shader decode pass：按 UE `DecodeVelocityFromTexture` 公式解码 XY（SM5+ `VELOCITY_ENCODE_GAMMA=1`，`InvDiv=1/(0.499*0.5)`、`bias=(32767/65535)*InvDiv`；`V = V * abs(V) * 0.5`）到 `PF_G16R16F` 的 `CBJQOpenSR.DecodedVelocity`，OpenSR 的 Motion 输入改为该 decoded 纹理；MotionOffset 归零。
  - decoded motion 为 UV/screen 单位，`MvScaleX/Y = FractionScaleX/Y * RW/RH`，由 OpenSR 乘成 render pixels。
  - RDG pass flags 最终为 `ERDGPassFlags::Compute | ERDGPassFlags::NeverParallel`（不能加 `NeverMerge`；`Compute|AsyncCompute` 并存会触发 RDG flag 校验）。
  - 关键修复：RDG pass lambda 在录制期调用 D3D12RHI 的 `RHIFlushResourceBarriers`/`EvaluateOnCommandList` 会经 `FD3D12CommandContext::Get` → `GetComputeContext()` 触发 `RHICommandList.h:697` 断言（`SwitchPipeline` 的 context 赋值在 RHI 执行期才通过 `ActivatePipelines` 的 EnqueueLambda 生效）。现在把 native D3D12 调用和 `OnEvaluateComplete` 放进 `RHICmdList.EnqueueLambda([RuntimeKeepAlive, Record, Frame](FRHICommandListBase& ExecutingCmdList){ ... })`，在 RHI 执行期运行。
  - 资源访问声明：Color/Depth/Motion 用 `ERHIAccess::SRVCompute`，Output 用 `UAVCompute`；Frame 的 D3D12 状态相应为 `D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE` / `UNORDERED_ACCESS`。

## 运行方式

```powershell
# TSR baseline
Pipeline\run_pie_m4_opensr.ps1 -Mode tsr -Res 1280x720 -TimeoutSec 240
# OpenSR K
Pipeline\run_pie_m4_opensr.ps1 -Mode opensr -Res 1280x720 -TimeoutSec 240
```

- PIE 脚本：`Pipeline\ue\m4_opensr_verify.py`；每步执行 `HighResShot 1280x720` 并从 `CBJQ\Saved\Screenshots\WindowsEditor` 取新文件复制到 `shots\m4_<mode>_<step>.png`。
- runner 在 OpenSR 模式把最新 `CBJQ\Saved\Profiling\CBJQOpenSR_*.csv` 复制为 `opensr_timing.csv`，并扫描 `pie.log` 中 `OpenSR failure|Assertion failed|Fatal error|ComputeContext|appError called`，命中则 `run.json.ok=false` 且退出码 1。

## 证据与结果

| 项目 | TSR baseline | OpenSR K |
|---|---|---|
| report | `tsr\report.json` ok=true | `opensr\report.json` ok=true, errors=0, warnings=0 |
| run.json | ok=true | ok=true, processExit=0, logFailures=[] |
| 截图 | 6 步 6 张 | 6 步 6 张 |
| 连通性 | 游戏视口 TSR | `OpenSR context READY preset=0`；CSV `eval_rc` 全 0；无失败日志 |

截图对（均为 1280×720 实际游戏视口）：

- `tsr\shots\m4_tsr_{lineup_static,closeup_girl001,pan_right,switch_slot0,switch_slot1,switch_slot2}.png`
- `opensr\shots\m4_opensr_{lineup_static,closeup_girl001,pan_right,switch_slot0,switch_slot1,switch_slot2}.png`

像素对比（`Evidence\m4_opensr\analysis.json`，同步骤 TSR vs OpenSR）：

| step | MAE | PSNR | frac>8 | frac>32 |
|---|---:|---:|---:|---:|
| lineup_static | 2.739 | 28.887 | 0.0738 | 0.0203 |
| closeup_girl001 | 4.091 | 25.172 | 0.0957 | 0.0485 |
| pan_right | 2.956 | 28.778 | 0.0881 | 0.0244 |
| switch_slot0 | 1.248 | 35.330 | 0.0270 | 0.0059 |
| switch_slot1 | 1.368 | 36.419 | 0.0308 | 0.0041 |
| switch_slot2 | 2.695 | 27.596 | 0.0609 | 0.0221 |

人工真看图（TSR/OpenSR lineup、closeup、pan_right、部分 switch）：

- lineup / pan_right：构图、三名角色、颜色和背景一致；OpenSR 比 TSR 略软/平滑、TSR 略锐带颗粒；无黑屏、花屏、明显鬼影。pan_right 运动段未见明显拖影。
- closeup_girl001：两张都只拍到躯干/手/刀（构图偏低未到脸）；且两张的手臂/刀姿态不同，说明 HighResShot 时刻动画相位不一致，不能把该对比完全归因于超分算法。后续需固定动画时间/站姿并把相机抬到脸部。

## CSV 统计（1280×720 开启 OpenSR K）

`opensr_timing.csv`：662 行；列 `frame,preset,eval_rc,gpu_ms_last,gpu_ms_avg,render_w,render_h,output_w,output_h`；`eval_rc` 全为 0。

按 `render->output` 分组：

| 分组 | 行数 | 非零 gpu_ms_last | mean | p50 | p95 | max |
|---|---:|---:|---:|---:|---:|---:|
| 653x367 → 978x550 | 636 | 587 | 0.3552 ms | 0.3332 ms | 0.4348 ms | 1.0547 ms |
| 1014x550 → 1014x550 | 2 | 0 | - | - | - | - |
| 854x481 → 1280x720 | 24 | 0 | - | - | - | - |

注意：
- PIE 当前同时存在多个视口/上下文（编辑器视口和游戏视口），CSV 把不同分辨率上下文混在同一文件；主要统计来自 `653x367→978x550`。`854x481→1280x720` 只有 24 帧且 `gpu_ms_last=0`，不能拿来声称 1280×720 性能。
- 实测的是 OpenSR 的 `gpu_ms_last`（复制+输入+网络+输出）做统计，不是整帧 GPU 时间/帧率；1440p Quality 目标（超分<1.5 ms、平均 90 FPS/1% Low≥60）尚未验证。

## 已知限制/待办

1. 1440p（2560×1440）OpenSR K/L 对照与整帧 GPU/FPS 门禁未做；当前只验证 1280×720 通过。
2. 截图矩阵的确定性：动画时间未冻结；closeup 相机瞄准偏低；需要改为固定动画位置/静态站姿、正脸取景，并在同一步只保留一张 shot（报告里的 `shots` 有重复 pan 条目）。
3. CSV 需要按游戏视口上下文过滤后再做性能表；当前混采多视口。
4. 录屏/快速转身/侧移头发/爆发特效/连续切人鬼影专项未形成验收矩阵；仅 lineup/pan/switch 静帧对比。
5. OpenSR runtime 权重与 runtime 不随包分发；商用/分发需按附录许可条款处理。

## 2026-12-24 补完记录（确定性站姿 / 正脸 closeup / 2560×1440 截图）

- 确定性对照：三槽 Rig 改用中性站姿动画（girl001 `girl001_ui_stand01` + `FA_ui_stand01`；girl002 `girl002_ui_stand01` + `girl002_a_stand01`；girl007 `girl007_ui_stand01` + `girl007_a_stand01`），在 `prep_anim` 里 `set_play_rate(0.0)` 并 `set_position(0.2)` 冻结姿态；TSR 与 OpenSR 重跑均 `ok=true`、`errors=[]`、`warnings=[]`、6 步 6 图。
- closeup_girl001 相机改为 `cam=(-120,-270,128) -> target=(-120,0,126)`、FOV 24；已用 `read` 真看 1280 closeup TSR/OpenSR 两张：girl001 正脸入镜（灰白短发、黄色发卡、琥珀眼、紫黑服装），两张姿态/刘海/服装一致；OpenSR 相对 TSR 略软/平滑，但五官与发丝清晰，无鬼影/错位。
- 1280 证据：`tsr_1280x720/`、`opensr_1280x720/`（含 `report.json`、`run.json`、`pie.log`、6 张 1280×720 截图与 `opensr_timing.csv`）。此前 1280 阶段实时性能口径仍是 PIE 注入视口 `653x367->978x550` 的 587 个非零样本：mean 0.3552 ms / P50 0.3332 / P95 0.4348 / max 1.0547 ms。
- 2560 截图：canonical `tsr/`、`opensr/` 已重跑为 2560×1440 输出（6 张/目录；`report.json` `ok=true`，`run.json` `ok=true`、`logFailures=[]`）。6 对像素对比保存在 `analysis_2560_screens.json`（脚本 `compare_2560.py`）：
  - lineup_static: MAE 1.653, PSNR 37.437, gt8 2.90%, gt32 0.12%
  - closeup_girl001: MAE 0.918, PSNR 40.256, gt8 1.12%, gt32 0.09%
  - pan_right: MAE 1.769, PSNR 35.585, gt8 3.98%, gt32 0.27%
  - switch_slot0: MAE 1.250, PSNR 38.719, gt8 1.99%, gt32 0.10%
  - switch_slot1: MAE 1.323, PSNR 38.989, gt8 2.18%, gt32 0.05%
  - switch_slot2: MAE 1.340, PSNR 38.264, gt8 2.52%, gt32 0.10%
  - 6 对均 `identical=false`，说明 2560 HighResShot 路径 TSR 与 OpenSR 输出不同；图面差异很小（gt32 ≤0.23%）。
- **仍未测到真实 2560×1440 实时 OpenSR 性能**：`run_pie_m4_opensr.ps1 -Res 2560x1440` 通过，但 PIE 实时视口始终是 `653x367->978x550`（`pie.log` 14 条 READY 在 978x550 与 1707x961->2560x1440 之间交替）；CSV 中 `1707x961->2560x1440` 只有 24 帧（每次 HighResShot 前后 4 帧）且 `gpu_ms_last=0.0000`，非零样本全部来自 `653x367->978x550`（最近一次 676 行/627 非零：mean 0.3587 / P50 0.3381 / P95 0.4226 / max 1.0734 ms）。尝试过 `r.SetRes 2560x1440w`、`EditorPerProjectUserSettings.ini` 的 `LastExecutedPlayModeType=PlayMode_InEditorFloating` + `NewWindowWidth/Height` 2560×1440 与 1707×960，均未改变 `editor_request_begin_play()` 启动的嵌入式 PIE 视口。
- 因此 M4 的 1440p 实时性能门禁（1440p K 档 <1.5ms、平均 90 FPS / 1% Low≥60）**仍无有效实机数据**；需后续改用 New Editor Window 的 UI 入口、standalone `-game` 自动场景或自定义 RGDCapture 采集，不能拿 HighResShot 的 24 个零样本冒充。
- （上面“1440p 实时未测”的结论在本轮独立 PIE 新窗口试验后更新如下：已获得 live 新窗口 1554×874 的 OpenSR K 实测，但 live 2560×1440 仍受桌面 150% DPI/工作区窗口上限限制。）

## 2026-12-24 三次补完：独立 PIE 新窗口与 live 1554×874 实测

- 真正让 PIE 进入独立窗口的修复：`UCBJQPythonBridge::EditorRequestPlayInNewWindow(Width, Height)`（editor-only；`CBJQ.Build.cs` 在 `Target.bBuildEditor` 下加 `UnrealEd`）。它 `GetMutableDefault<ULevelEditorPlaySettings>()` 设 `LastExecutedPlayModeType=PlayMode_InEditorFloating`、`NewWindowWidth/Height=Width/Height`，`SaveConfig()`，然后用 `FRequestPlaySessionParams{WorldType=PlayInEditor, EditorPlaySettings=Settings}` **不设置 `DestinationSlateViewport`** 调 `GUnrealEd->RequestPlaySession`。关键根因：`ULevelEditorSubsystem::EditorRequestBeginPlayWithSettings` 无条件把 `DestinationSlateViewport` 设为当前 viewport，所以永远嵌入；`LevelEditorActions.cpp` 的 `bSpawnNewWindow = LastExecutedPlayModeType != PlayMode_InViewPort` 证明只有不设 destination 才会新窗口。
- `m4_opensr_verify.py::request_pie()` 优先调用该 helper（`report['pieRequestApi']='CBJQ.EditorRequestPlayInNewWindow'`，记录 `newWindowRequest`）；失败才回退 `LevelEditorSubsystem`/旧 API。
- **live 新窗口生效但分辨率只有 1554×874**：`-Mode opensr -Res 2560x1440` 通过（report `ok=true`, 6 steps, 6 shots, warnings/errors 空；run `ok=true`, exit 0, `logFailures=[]`）。`pie.log` 14 条 READY 在 `1037x583->1554x874`（live 新窗口，SP 66.67%）与 `1707x961->2560x1440`（HighResShot 临时，24 帧 `gpu_ms_last=0`）之间交替。最终一次 `-nohighdpi` + `CBJQ_NEWWIN_COMP=1.0` 的 `opensr_timing.csv` 699 行：live 新窗口组 `1037x583->1554x874` 672 行 / **623 非零**：mean **0.9176 ms**，P50 **1.0052**，P95 **1.1404**，max **1.5814 ms**，eval_rc 非零 0。另一轮未加 `-nohighdpi` 的 live 组 619 非零 mean 0.8922 / P50 0.9760 / P95 1.1503 / max 1.9377 ms。该 1554×874 输出是首次真实的独立 PIE 新窗口 OpenSR K 实测，但**不是 2560×1440 性能门禁**。
- 为什么不是 1440p：本机桌面 `Screen.Bounds=1707x960`（`AppliedDPI=144`，150%，物理 2560×1440），独立窗口 client 被限制为 1554×874。将 helper 请求放大 1.647 倍（`newWindowRequest=[4216,2372]`）仍得到 1554×874；对脚本加 `-nohighdpi` + `comp=1.0` 也仍 1554×874。故 live 2560×1440 需后续换 100% DPI/全屏/standalone `-game` bench 等环境才能测；不能把 HighResShot 的 24 个零样本当作实时 1440p 数据。
- 2560×1440 HighResShot 截图仍是有效画质对照（非实时性能）：重新 `compare_2560.py` 后 6 对均 2560×1440、`identical=false`；MAE/PSNR/gt32 见上文已更新数值（lineup 1.653/37.437/0.12%；closeup 0.918/40.256/0.09%；pan 1.769/35.585/0.27%；switch0 1.250/38.719/0.10%；switch1 1.323/38.989/0.05%；switch2 1.340/38.264/0.10%）。
- 证据更新：`analysis_2560_screens.json` 已用最新一轮截图刷新；`tsr_1280x720/`、`opensr_1280x720/` 保留 1280 备份；canonical `tsr/`、`opensr/` 为 2560 截图 run。`m4_opensr_verify.py` 默认 `CBJQ_NEWWIN_COMP=1.0`，runner 保留 `-nohighdpi` 开关记录尝试。
- 仍未满足：2560×1440 实时 K 档 <1.5ms、整帧 90 FPS / 1% Low≥60 的真实 live 数据；爆发特效/头发运动录屏矩阵。默认 `bEnableOpenSR=false`、失败回退 TSR 不变。
