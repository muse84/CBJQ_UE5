# CBJQUpscale (UE 5.9 D3D12 / OpenSR v0.1.4)

面向 UE 5.9 的 D3D12 自定义时域超分插件源码。通过引擎正式的第三方时域超分接口 `UE::Renderer::Private::ITemporalUpscaler` 替换 TAA/TSR 的低分辨率输入 → 全分辨率输出路径，而不是对已经放大好的 SceneColor 再超分一次。

**当前状态（2026-12-27）：已编译并在 UE 5.9 / RX 9070 XT 实机跑通。** OpenSR 为默认时域超分（预设 K），`Tests/test_source_structure.py` 与项目 C++ 自动化 21/21 通过；`run_m6_gate.ps1` 回归 `Evidence/m6/area01_ups/` 通过。另新增 `r.CBJQ.Upscaler` 后端仲裁层，见第 9 节。

## 1. 许可证与本地私用

- 插件胶水源码为项目自有（可按 MIT 使用）。
- **OpenSR 运行库 `OpenSrRuntime.dll` / `opensr_api.h` 是 GPL-3.0-or-later**（见头文件首行 SPDX）。当前仅限本地私用；不要把 OpenSR DLL、权重缓存或数据文件提交进 git 或对外打包发行。若未来需要对外发行，应把后端替换成许可证兼容的实现，并保持动态加载边界或重新审查整体许可义务。
- 插件不在 Build.cs 里链接 OpenSR import/static lib，只用 `LoadLibraryW` + `GetProcAddress("OsrGetApi")` 动态取得 `OsrApi`。

## 2. 部署依赖文件（编译通过后）

目录结构（`ThirdParty` 里只有头文件可以进 git；二进制不要进 git）：

```
Plugins/CBJQUpscale/
  ThirdParty/OpenSR/includes/opensr_api.h      # 已拷入插件
CBJQ/Binaries/ThirdParty/OpenSR/Win64/         # 运行时手工创建，勿提交 git
  OpenSrRuntime.dll                            # 来自 upstream v0.1.4 extracted/
  opensr/                                      # 整个上游 opensr 目录（含 shaders/*.spv）
  opensr/...                                   # 数据目录必须指向这个 opensr 子目录
```

`OpenSrRuntime.dll` 的搜索顺序（找到第一个存在的目录）：

1. 环境变量 `CBJQ_OPENSR_DIR`（指向包含 `OpenSrRuntime.dll` 的目录）。
2. 项目 `Binaries/ThirdParty/OpenSR/Win64`。
3. 本插件已加载模块 DLL 所在目录。

找到后 `data_dir` 固定设为同目录下的 `opensr`（测试台验证过的含 shaders/spv 目录），`cache_dir` 为 `Saved/OpenSR/Cache`，库自身日志写到 `Saved/Logs/OpenSR_P*.log`。

`nvngx_dlss.dll` 不会被本插件加载，OpenSR 只从该文件读取权重。默认路径取本机已跑通 probe 的位置：

`D:\cbjq\game\Game\snowbreak\game\Game\Binaries\Win64\nvngx_dlss.dll`

可在 Project Settings → **CBJQ Upscaler** 的 `NvngxDllPath` 修改，或用 `r.CBJQ.OpenSR.DlssPath` 覆盖；若该路径不存在，还会尝试 `<项目>/Binaries/Win64/nvngx_dlss.dll`。换机器后必须确认该路径。

## 3. 启用与控制台变量

未来编译通过后，在 `.uproject` 的 `Plugins` 里启用 `CBJQUpscale`（或 `EnabledByDefault` 保持 false 时显式添加启用项），确认以下任一开关开启：

- 配置：`DefaultGame.ini` 的 `[/Script/CBJQUpscale.CBJQUpscaleSettings]` 下 `bEnableOpenSR=True`；
- 控制台：`r.CBJQ.OpenSR.Enabled 1`。

| CVar | 默认值 | 说明 |
|---|---:|---|
| `r.CBJQ.OpenSR.Enabled` | `-1` | `-1` 跟随 `bEnableOpenSR`；`0` 强制关（回默认 TSR/TAA）；`1` 强制开 |
| `r.CBJQ.OpenSR.Preset` | `-1` | `-1` 跟随 Settings `Preset`（默认 K）；`0=K`、`1=L`、`2=M` |
| `r.CBJQ.OpenSR.ScreenPercentage` | `66.6667` | 主分辨率渲染百分比（渲染宽/高 = 输出宽/高 × 百分比）；设 `100` 可做同尺寸时域路径测试 |
| `r.CBJQ.OpenSR.DlssPath` | 空 | 非空时覆盖 Settings `NvngxDllPath` |
| `r.CBJQ.OpenSR.MvScaleX` / `MvScaleY` | `1.0` / `1.0` | 乘到 `OsrFrame.mv_scale_*` 上；实机排查方向/单位时可试 `-1` |
| `r.CBJQ.OpenSR.MvFlipX` / `MvFlipY` | `0` | 设为 `1` 时把对应轴有效 MV scale 取反（UV/像素符号翻转开关） |
| `r.CBJQ.OpenSR.Reset` | `0` | 设为 `1` 后下一帧置 `OSR_FRAME_RESET` 并自动归零 |
| `r.CBJQ.OpenSR.LogCsv` | `0` | `1` 时在内存缓冲 `GetInfo` 计时，模块关闭时一次性写 `Saved/Profiling/CBJQOpenSR_*.csv`（渲染线程不做每帧磁盘写） |

其他要求/行为：

- 引擎要求 `r.TemporalAA.Upscaler` 不为 `0`（默认 `1`）才会走 `ITemporalUpscaler`，见 `TemporalAA.cpp:69-74, 1349-1354`。
- `GetMainTAAPassConfig` 只有在使用时域积累类 AA（插件设为 `AAM_TemporalAA`）且开启 PostProcess 时走 `ThirdParty`。
- `FLegacyScreenPercentageDriver` 在分数不为 `1.0` 时 `check(EngineShowFlags.ScreenPercentage)`（`LegacyScreenPercentageDriver.cpp:128-131`）；保持默认 ScreenPercentage showflag 开启。
- 失败的策略：`bStrictFailure=true`（默认）时，Create/Check/格式/Evaluate 失败会 `ensureMsgf` 报错并锁定本 session 的 OpenSR；之后帧回退默认 TSR，**不会每帧反复 Create**。`bStrictFailure=false` 时只记 Error/Warning 并回退，同样不在失败状态下每帧重试。

## 4. 挂载点选择（UE 5.9 源码证据）

选 **`ISceneViewExtension` + `ITemporalUpscaler`**，不选 `SubscribeToPostProcessingPass`。完整证据报告另存于 `G:\CBJQ_UE5\Evidence\opensr_plugin\mount_point_and_design_report.md`。

- `Engine/Source/Runtime/Renderer/Public/TemporalUpscaler.h:13-88` 定义正式第三方时域超分接口 `ITemporalUpscaler`：`FInputs`（:33）已给出 `OutputViewRect`、`TemporalJitterPixels`、`PreExposure`、低分辨率 `SceneColor`、`SceneDepth`、`SceneVelocity`、`PrevHistory`；`AddPasses(FRDGBuilder&, const FSceneView&, const FInputs&)`（:76）返回 `FOutputs`（:61），含 `FullRes` 与 `NewHistory`。
- `Engine/Source/Runtime/Engine/Private/SceneView.cpp:1247` 明确要求 `ITemporalUpscaler` 在 `FSceneViewExtensionBase::BeginRenderViewFamily()` 中设置；本插件照此实现，并在 `SetupView` 里按引擎自带插件 AccumulationDOF 的写法（`Plugins/VirtualProduction/AccumulationDOF/.../AccumulationDOFSceneViewExtension.cpp:77-83,124-143`）设置 `AAM_TemporalAA` 和 `EPrimaryScreenPercentageMethod::TemporalUpscale`。
- 引擎接入链路：`TemporalAA.cpp:1338-1363` 在 `View.Family->GetTemporalUpscalerInterface()` 非空时返回 `EMainTAAPassConfig::ThirdParty`；`PostProcessing.cpp:3569-3592` 把低分辨率 `View.ViewRect` 的 `SceneColor/SceneDepth/Velocity` 传给 `AddThirdPartyTemporalUpscalerPasses`，然后用返回的 `Outputs.FullRes` **替换 `SceneColor`**，后续 Bloom / Tonemap / 后处理材质链直接消费这张全分辨率结果（无需手动改 `PassInputs->Overrides` 或处理 `OverrideOutput` 背缓冲语义）。
- `PostProcessing.cpp:311-381` 的适配层要求 `FullRes.ViewRect == Inputs.OutputViewRect`、尺寸不越界、`NewHistory` 非空且 `GetDebugName()` 指针一致；本插件全部满足。`SceneViewFamily` 在析构时释放接口对象（`SceneView.cpp:3211-3214`），渲染 fork 通过 `Fork_GameThread`（`SceneRendering.cpp:3060-3063`）产生，生命周期与引擎契约一致。
- `SubscribeToPostProcessingPass` 的 5.9 签名是 `SceneViewExtension.h:228`：`(EPostProcessingPass, const FSceneView&, FPostProcessingPassDelegateArray&, bool bIsPassEnabled)`；delegate 为 `FRDGBuilder&, const FSceneView&, const FPostProcessMaterialInputs& -> FScreenPassTexture`（:101），`bIsPassEnabled` 只是告知 pass 当前是否启用，**不是禁用被替换 pass 的开关**。可选枚举 `EPostProcessingPass` 也没有 TemporalAA/TSR 项（TemporalAA 由独立的 `MainTAAPass` 路径处理）。若在 `AfterDOF` 或 `MotionBlur` 插入 OpenSR，拿到的是已叠加时域抗锯齿或错误分辨率的 SceneColor，不适合“替换 TAA/TSR 超分”的目标。
- 更上层的 `IUpscalerModularFeature`（`VirtualProduction/Public/IUpscalerModularFeature.h`）只是设置项和 ViewFamily 配置的中转框架，最终仍要靠 `SetTemporalUpscalerInterface` 干活，且额外引入 VirtualProduction 模块依赖，故不选。

## 5. RDG / D3D12 录制要点

- Pass flags：`ERDGPassFlags::Compute | ERDGPassFlags::NeverParallel | ERDGPassFlags::NeverMerge`，绝不使用 `SkipRenderPass`（它只对 Raster 合法，`RenderGraphDefinitions.h:150-157`）。
- 参数 struct 用 `RDG_TEXTURE_ACCESS`：Color/Depth/Motion 声明 `ERHIAccess::CopySrc`，Output 声明 `ERHIAccess::UAVCompute` 并带 `TexCreate_UAV`。
  - 因此 lambda 执行前 RDG 已把输入转到 `COPY_SOURCE`、输出转到 `UNORDERED_ACCESS`；lambda 开头先 `RHIFlushResourceBarriers(RHICmdList, 0)` 把排队的 barrier 推到当前 list。
  - `OsrTexture.state` 精确填上述实际 D3D12 state；OpenSR 内部临时转去 copy 后恢复原 state，返回后 RDG epilogue 再按声明接管到下游 SRV 状态。这样也满足输出 UAV 写入与后续 Bloom/Tonemap SRV 读取。
- Lambda 参数类型：5.9 `TRDGLambdaPass` 内部 `ExecuteLambdaFunc(FRHIComputeCommandList& RHICmdList)`（`RenderGraphPass.h:675,701,708`）用 `static_cast<TRHICommandList&>(RHICmdList)` 调 lambda，所以参数必须写 **`FRHIComputeCommandList&`**（`FRHICommandList&` 是子类，static_cast 编译不过；`FRHICommandListImmediate&` 会把 pass 变成 Inline 模式）。`FRHIComputeCommandList` 继承自 `FRHICommandListBase`（`RHICommandList.h:2473`），可直接传给 D3D12 RHI 扩展接口。
- 原生 list 获取：`GetID3D12DynamicRHI()->RHIGetGraphicsCommandList(RHICmdListBase, 0)`，在返回的 UE Context 原生 `ID3D12GraphicsCommandList*` 上直接 `Api.Evaluate`，下一条紧邻语句调用 `D3D12RHI->RHIFinishExternalComputeWork(RHICmdListBase, 0, CommandList)`。
  - 证据：`D3D12RHI.cpp:738-755` 检查 `InCommandList == Context.GraphicsCommandList()`，并强制重置 Compute RootSignature 与 descriptor heaps（含 bindless）。绝不使用自建 command list。

## 6. 生命周期与帧参数

- `OsrApi::Create` 由 `FOpenSRCreateWorker : FRunnable` 在 worker 线程执行（头文件 `OSR_STATE_BUILDING` 注释要求），宿主在首次创建/尺寸或 preset 变更时阻塞等 `DoneEvent` 直到 `GetInfo.state == OSR_STATE_READY`。普通稳定帧不调用 Create。尺寸（render 或 output）或 preset 变化时先对旧 context 做图形队列 fence idle 等待并 `Destroy`、移除，再创建新 context。
- `CreateInfo`：`flags = OSR_CREATE_HDR | OSR_CREATE_MV_LOW_RES | OSR_CREATE_DEPTH_INVERTED`（UE reversed-Z；不加 K 未移植自动曝光的 `OSR_CREATE_AUTO_EXPOSURE`，也不加未验证的 `OSR_CREATE_MV_JITTERED`），`options=0`。
- `OsrFrame`：jitter 用 `Inputs.TemporalJitterPixels`（render pixel）；`pre_exposure = Inputs.PreExposure`（>0 时），`exposure_scale = 0`（头注释定义 0=1）；`OSR_FRAME_RESET` 在新 context 首帧、场景指针变化（切关卡）或 `r.CBJQ.OpenSR.Reset 1` 时置位。
- 输入/输出 `OsrTexture.x/y` 使用各 `ViewRect.Min`，宽高使用对应 view rect 尺寸；color/depth/motion 必须落在纹理支持列表（RGBA16F 等、R32F/D32/D24S8/R16 等、RG16F/RG32F），output 固定创建 `PF_FloatRGBA`（RGBA16F，带 UAV）。不支持时拒绝该帧并给出清晰错误。
- 透明/HUD/UMG：插件只处理传给时域超分器的 SceneColor 输入；UE 屏幕空间 HUD/UMG 在后续屏幕空间阶段绘制，不经过 OpenSR。头发/半透明与 separate translucency 的合成位置需要实机画面检查。
- 计时：`GetInfo` 的 `gpu_ms_last` / `gpu_ms_average` 写入 `stat CBJQOpenSR`（Stats 分组 `CBJQ OpenSR`）及可选 CSV。

## 7. 离线测试

```
python Plugins/CBJQUpscale/Tests/test_source_structure.py
```

检查：Compute 与 `SkipRenderPass` 不混用、`Evaluate` 与 `RHIFinishExternalComputeWork` 紧邻、源码与 Build.cs 无 `G:` 硬编码路径、不静态链接 OpenSR、ThirdParty 头与 worker Create 存在。

## 8. 已知未验证点（实机验证清单）

> 编译/实机接入已通过；以下保留仍需逐项调参/验收的渲染细节。

1. **MV 方向与单位**：`opensr_api.h` 要求 `motion` 为 current → previous，`mv_scale_*` 把运动矢量换算到 render pixels；UE `SceneVelocity` 在 RG16F 里的精确尺度/符号未经本机画面序列验证。用 `r.CBJQ.OpenSR.MvScaleX/Y = ±1` 和 `MvFlipX/Y` 在横移镜头、接近/远离镜头上验证残影方向。
3. **Jitter 符号**：当前直接传 `TemporalJitterPixels.X/Y`；若画面锐度异常或抖动，核对 NGX/OpenSR jitter 与 UE Y 轴约定。
4. **`pre_exposure` 语义**：头文件注释本身标注了 wiring 未读（“colour is divided by it (suposto...)”）。本实现按接口约定传 `Inputs.PreExposure` 且不开 K 的 AUTO_EXPOSURE；L/M 内部自行计算曝光。若 HDR 亮度漂移，对比 `0`（=1）与显式 `PreExposure` 的结果。
5. **Depth/Velocity 子矩形与格式**：依赖 `Inputs.SceneDepth/SceneVelocity.ViewRect` 与 color 对齐；非零 `ViewRect.Min`、D24S8/R16_TYPELESS 深度在 OpenSR 内部 copy 路径上的行为需实机覆盖（特别是非全屏 viewport / PIE 多视口）。
6. **Context 切换/阻塞**：初次 Create 或频繁改分辨率时，渲染线程会阻塞等 worker 的 `Create` 完成。动态分辨率若频繁改变 render 尺寸会触发重建，测试期建议固定 `r.CBJQ.OpenSR.ScreenPercentage` 并关动态分辨率。

## 9. 超分后端仲裁层（Stage A）

- CVar：`r.CBJQ.Upscaler` = `auto|tsr|opensr|fsr|dlss`，默认 `opensr`；也可用命令行 `-CBJQUpscaler=<值>` 覆盖（进程级测试，不改 ini）。
- 仲裁时机：`OnPostEngineInit` 先禁用全部外部后端并注册 `SceneViewExtension`，首帧 core tick 执行选择；`CreateExtensionDeferred` 之后的 OpenSR context 不会抢跑。
- 可用性探测：DLSS=`r.NGX.DLSS.Enable` 存在；FSR=`r.FidelityFX.FSR.Enabled` 或 `r.FidelityFX.FSR3.Enabled` 存在；OpenSR=`IsRuntimeAvailable()`；DLSS 未安装时 `auto` 会选 FSR（已安装）或 OpenSR。
- 切换顺序：先 `r.CBJQ.OpenSR.Enabled=0`、`r.FidelityFX.FSR.Enabled=0`、`r.FidelityFX.FSR3.Enabled=0`、`r.NGX.DLSS.Enable=0`，再启用目标；FSR/DLSS 目标同时设 `r.TemporalAA.Upsampling=1`、`r.AntiAliasingMethod=4`。
- 日志：`CBJQ_UPSCALER backend=<...> requested=<...> available_dlss=<> available_fsr=<> available_opensr=<>`；显式请求不可用时 warning 并回退 TSR。
- FSR 4.1.2 需本机源码重编 + 5.9 版本头补丁（详见 `Evidence/m6/upscale_backends/README.md`）；引擎 Marketplace 插件不进 Git，`CBJQ.uproject` 不启用 FSR，测试用 `-EnablePlugins=FSR` 进程级加载。
- 限制：首帧一次性仲裁，运行中改 CVar 不保证完整热切换；DLSS 未安装未实测；TSR 为最终回退。
