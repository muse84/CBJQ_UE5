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
