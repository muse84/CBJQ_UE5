# CBJQUpscale 静态 API 预检报告（UE 5.9）

预检环境：本机引擎 `D:\Epic Games\UE_5.9\UE_5.9`（下文路径均以 `Engine\Source\` 为相对根，除非特别注明）。
本次只做头文件/源码级静态核对与最小修正；**未启动 UE、未运行 UBT/Build.bat、未改动 `.uplugin`、`uproject` 或 `Source/CBJQ`**，`.uplugin` 保持 `EnabledByDefault: false`。
离线检查：`python Tests/test_source_structure.py` → `PASS: CBJQOpenSR offline source structure checks (5 groups).`

## 一、本次直接修正的问题

| # | 位置 | 原代码问题 | 修正 | 证据 |
|---|------|------------|------|------|
| 1 | `Private/CBJQOpenSRSceneViewExtension.cpp`：`FCBJQOpenSRHistory` | 只继承 `IHistory`（其基类 `IRefCountedObject` 的 `AddRef/Release/GetRefCount` 为纯虚），原类仍是抽象类，`MakeRefCount<FCBJQOpenSRHistory>()` 触发 `new T` 编译失败 | 照引擎官方例子同时继承 `TRefCountingMixin<FCBJQOpenSRHistory>` 并实现三个 `override` | `Runtime/Core/Public/Templates/RefCounting.h:105-114`；官方例子 `Engine/Plugins/VirtualProduction/AccumulationDOF/Source/AccumulationDOF/Private/Rendering/AccumulationDOFTemporalUpscaler.h:34-56` |
| 2 | `Private/CBJQOpenSRRuntime.cpp`：`GetOwnModuleDirectory()` | `FString Path(Buffer, Length)` 命中的是已废弃构造 `FString(const WIDECHAR* Str, int32 ExtraSlack)`（第二参数是“额外容量”而非长度，且触发 5.4 弃用告警；UBT 开启弃用告警即错误时直接编不过） | 改为 `FString Path = FString::ConstructFromPtrSize(Buffer, Length)` | `Runtime/Core/Public/Containers/UnrealString.h.inl:128`（废弃 ExtraSlack 构造）、`:141`（`ConstructFromPtrSize(const WIDECHAR*, int32)`） |
| 3 | `Private/CBJQOpenSRSceneViewExtension.cpp`：`BeginRenderViewFamily` | 当 `Fraction != 1.0f`（默认 0.6667）且编辑器视口 `EngineShowFlags.ScreenPercentage == false`（编辑器默认 false）时，`new FLegacyScreenPercentageDriver` 内 `check(ViewFamily.EngineShowFlags.ScreenPercentage)` 必崩 | 构造 driver 前若 `Fraction != 1.0f` 调用 `InViewFamily.EngineShowFlags.SetScreenPercentage(true)` | `Runtime/Engine/Private/LegacyScreenPercentageDriver.cpp:128-131`；`Runtime/Engine/Public/ShowFlags.h:518` |

## 二、逐项签名核对结论（未改但已核实正确的部分）

### 1. `ITemporalUpscaler`
- 头文件：`Runtime/Renderer/Public/TemporalUpscaler.h`，命名空间 `UE::Renderer::Private`，类声明在 `:13`，直接基类 `ISceneViewFamilyExtention`（无额外纯虚，析构虚默认实现见 `Runtime/Engine/Public/SceneView.h:2249-2259`）。
- `ITemporalUpscaler` 纯虚共 **5 个**，本插件**一个不漏、签名完全一致**（插件 `.h` 第 43-50 行附近）：
  1. `virtual const TCHAR* GetDebugName() const = 0;`（`TemporalUpscaler.h:72`）
  2. `virtual FOutputs AddPasses(FRDGBuilder& GraphBuilder, const FSceneView& View, const FInputs& Inputs) const = 0;`（`TemporalUpscaler.h:75-78`）。5.9 **没有** `FInputColor` 多参数版本；`FInputs` 是内嵌 struct（`:33-58`），含 `OutputViewRect`、`TemporalJitterPixels`（`FVector2f`）、`PreExposure`、`SceneColor/SceneDepth/SceneVelocity`（`FScreenPassTexture`）、`EyeAdaptationTexture`、`PrevHistory`。
  3. `GetMinUpsampleResolutionFraction() const` / 4. `GetMaxUpsampleResolutionFraction() const`（`:81-82`）——插件返回 `0.5f` / `1.0f`。
  5. `virtual ITemporalUpscaler* Fork_GameThread(const FSceneViewFamily&) const = 0`（`:84`）——插件实现匹配。
- `IHistory`（`:20-31`）要求 `GetDebugName()`、`GetGPUSizeBytes()` + `IRefCountedObject` 三方法（修正 #1 后齐全）。
- 引擎侧输出约束（`Runtime/Renderer/Private/PostProcess/PostProcessing.cpp:318-376`）：
  - `Outputs.FullRes.ViewRect == Inputs.OutputViewRect`，`FullRes.ViewRect.Max <= Texture->Desc.Extent`（`:353-354`）——插件 `FScreenPassTexture(OutputTexture, OutputViewRect)` 且纹理 Extent 取 `(OutputViewRect.Max.X, OutputViewRect.Max.Y)`，满足。
  - `NewHistory` 非空且 `NewHistory->GetDebugName() == Upscaler->GetDebugName()`（比较指针）：插件两者统一返回同一静态数组 `GOpenSRHistoryDebugName`，指针相同。
- 历史复用比较 `PrevViewInfo.ThirdPartyTemporalUpscalerHistory->GetDebugName() == UpscalerName`（`PostProcessing.cpp:334`）也是指针比较，当前共用同一字符串字面量地址安全。

### 2. `ISceneViewExtension` / `FSceneViewExtensionBase` 与注册路径
- `SetupView`、`BeginRenderViewFamily`、`GetPriority`、`IsActiveThisFrame_Internal` 在 5.9 **都有非纯虚默认实现**（`Runtime/Engine/Public/SceneViewExtension.h:151,166,243,267`），因此无遗漏纯虚；`GetTypeHash` 不是该类要求项。`IsActiveThisFrame_Internal` 在基类为 `protected`，插件同样声明在 `protected` 下，合法。
- 构造函数 `FSceneViewExtensionBase(const FAutoRegister&)`（`:287`）与 `FSceneViewExtensions::NewExtension<T>(Args...)`（`:335-340`）匹配；模块里 `Extension` 持有 `TSharedPtr` 保活，符合 `:50-62` 注释要求。
- `BeginRenderViewFamily` 中调用 `InViewFamily.SetTemporalUpscalerInterface(new FCBJQOpenSRTemporalUpscaler(Runtime))` 是正确且唯一合规时机：
  - `SceneView.h:2694-2704` 提供 setter/getter，setter 内部 `checkf(TemporalUpscalerInterface == nullptr)`，插件已先判空。
  - `SceneRendering.cpp:5487-5493` 强制 upscaler 不得早于 `BeginRenderViewFamily` 设置。
  - `SceneView.cpp:1247` 在 View 构造早期 `checkf(Family->GetTemporalUpscalerInterface() == nullptr)`，插件放在 `BeginRenderViewFamily` 无冲突。
- `FLegacyScreenPercentageDriver`：
  - 头文件 `Engine/Public/LegacyScreenPercentageDriver.h`，**全局命名空间**（无 namespace 包裹），继承 `ISceneViewFamilyScreenPercentage`。
  - 构造函数 `(const FSceneViewFamily&, float InGlobalResolutionFraction)`（`:16-18`）与三参版本（`:20-22`），插件用两参版正确。
  - 它**不会自动把自己注册到 ViewFamily**：引擎惯例是 `ViewFamily.SetScreenPercentageInterface(new FLegacyScreenPercentageDriver(...))`（如 `ApertureSamplingRenderer.cpp:277`）。插件已判 `GetScreenPercentageInterface() == nullptr` 后设置一次，没有重复注册；若已有接口则保留原 driver（此时分辨比例由已有 driver 决定）。
  - 生命周期：`SetScreenPercentageInterface` 持有裸指针，渲染线程副本通过 `Fork_GameThread` 克隆（`SceneRendering.cpp:3055-3058`，对应 `LegacyScreenPercentageDriver.cpp:168-176`），driver 析构由 `FSceneViewFamily` 负责。`SetScreenPercentageInterface` 自身有防重复 `checkf`（`SceneView.h:2645-2650`）。
  - 注意 `driver` 不会自动按 `CVarOpenSRScreenPercentage` 每帧刷新（构造时取一次 float，且 `Fork_GameThread` 复制该值）；改 CVar 后要重建 ViewFamily 或换 driver 才生效（非编译问题，实机注意）。

### 3. 最接近的真实参考类
- 全 `Engine/Plugins` 只有一处 `: public ITemporalUpscaler` 实现：`Engine/Plugins/VirtualProduction/AccumulationDOF/.../AccumulationDOFTemporalUpscaler.h:21` 与 `.cpp`；配套扩展在 `AccumulationDOFSceneViewExtension.cpp`：
  - `SetupView` 设 `AntiAliasingMethod = AAM_TemporalAA` 与 `PrimaryScreenPercentageMethod = EPrimaryScreenPercentageMethod::TemporalUpscale`（`:80-82`）——本插件 `SetupView` 完全一致；`EPrimaryScreenPercentageMethod::TemporalUpscale` 枚举值见 `SceneView.h:142`。
  - `BeginRenderViewFamily` 内 `new` upscaler 后 `SetTemporalUpscalerInterface`（`:138-145`）——与本插件模式一致。
  - `FHistory` 用 `IHistory + TRefCountingMixin` 实现引用计数——本次修正 #1 即照此改。
- 核心 TAA 分支：`TemporalAA.cpp:1350-1353` 仅当 `View.Family->GetTemporalUpscalerInterface() && CustomUpscalerMode != 0`（`r.TemporalAA.Upscaler` 默认非 0）时返回 `EMainTAAPassConfig::ThirdParty`；`PostProcessing.cpp:3578-3588` 调用 `AddThirdPartyTemporalUpscalerPasses`。`r.TemporalAA.Upscaler=0` 会绕过本 upscaler，实机验证时需确认。

### 4. RenderGraph / D3D12 类型与资源状态
- `GraphBuilder.AddPass(..., lambda(FRHIComputeCommandList& RHICmdList))`：
  - `RenderGraphPass.h:675` `ExecuteLambdaFunc(FRHIComputeCommandList&)`，`:701,708` 转 `ExecuteLambdaTraits::TRHICommandList&`；lambda 参数直接写 `FRHIComputeCommandList&` 合法（`TRHICommandList` 推导就是它自身，不发生基类到派生的 `static_cast`）。
  - `FRHIComputeCommandList : public FRHICommandListBase`（`Runtime/RHI/Public/RHICommandList.h:2473`）；而 `FRHICommandList : public FRHIComputeCommandList`（`:3609`）。因此 lambda 参数**不能**写更派生的 `FRHICommandList&` 或 `FRHICommandListImmediate&`。
- 传参给 D3D12 扩展接口（`Runtime/D3D12RHI/Public/ID3D12DynamicRHI.h`）：
  - `RHIGetResource(FRHITexture*)`（`:36` 附近）：`FRDGTexture::GetRHI()` 返回 `FRHITexture*`（`RenderGraphResources.h:583-586`），匹配。`PassParameters->Color` 类型是 `TRDGTextureAccess<Access>`，其基类 `FRDGTextureAccess` 有 `operator bool`、`operator->()`（返回 `FRDGTexture*`）和 `operator FRDGTexture*`（`ShaderParameterMacros.h:367-401,431`），所以原代码的判空、`->GetRHI()` 与赋值都能编译。
  - `RHIFlushResourceBarriers(FRHICommandListBase&, uint32)`（`ID3D12DynamicRHI.h:65`）与 `RHIFinishExternalComputeWork(FRHICommandListBase&, uint32, ID3D12GraphicsCommandList*)`（`:53`）均接收 `FRHICommandListBase&`，由 `FRHIComputeCommandList&` 隐式向上转换，**不需要** `FRHICommandListImmediate&`，当前调用类型匹配。
  - `RHIGetGraphicsCommandList` 内部用 `FD3D12CommandContext::Get(ExecutingCmdList, ...)` 并返回 `Context.GraphicsCommandList()`（`D3D12RHI.cpp:665-669`）；`RHIFinishExternalComputeWork` 校验 `InCommandList == Context.GraphicsCommandList()` 并恢复 Compute Root Signature 与 Descriptor Heaps（`D3D12RHI.cpp:738-756`）。`Api.Evaluate` 与 `RHIFinishExternalComputeWork` 紧邻调用，正确。
  - `Compute | NeverParallel | NeverMerge` 下不会走并行异步 translate，未使用 `SkipRenderPass`（合法）。lambda 捕获体量远小于 `kMaximumLambdaCaptureSize = 1024`（`RenderGraphPass.h:579-580`）。
- 状态一致性：
  - `RDG_TEXTURE_ACCESS` 定义在 `Runtime/RenderCore/Public/ShaderParameterMacros.h:1897-1898`（`ShaderParameterMacros.h` 已被插件 include）。
  - `CopySrc` 在 D3D12 legacy barrier 映射为 `D3D12_RESOURCE_STATE_COPY_SOURCE`（`D3D12LegacyBarriers.cpp:305-307`），`UAVCompute` 映射为 `D3D12_RESOURCE_STATE_UNORDERED_ACCESS`（`:241-243`）。lambda 开头 `RHIFlushResourceBarriers(RHICmdList, 0)` 将 RDG 排队的 prologue barrier 落到当前 list，再填相同的 `OsrTexture.state`——匹配。
  - 本机 `ThirdParty/OpenSR/includes/opensr_api.h:68-71` 注释明确：D3D12 下 `state` 传“录制时的 D3D12_RESOURCE_STATES”，OpenSR **left as is**（内部转去 COPY_SOURCE / COPY_DEST 后转回传入 state）。因此输入保持 `COPY_SOURCE`、输出保持 `UNORDERED_ACCESS` 返回给 RDG，与 RDG epilogue 账本一致；后续 Bloom/Tonemap 的全屏 copy/SRV 转换由 RDG 按下一 pass 声明接管，不冲突。

### 5. Runtime / 线程 / CVar / UCLASS / 配置
- `LoadLibraryW`、`GetProcAddress` → `reinterpret_cast<PFN_OsrGetApi>`：MSVC 下函数指针间 `reinterpret_cast` 合法，`PFN_OsrGetApi` 在 `opensr_api.h:171` 定义为返回 `int32_t(uint32_t, OsrApi*)`，调用处实参匹配。
- `FOpenSRCreateWorker : FRunnable` 实现 `uint32 Run() override`，`FRunnableThread::Create` / `WaitForCompletion()` / `delete` 配对，`FPlatformProcess::GetSynchEventFromPool` / `ReturnSynchEventToPool` 配对；`DoneEvent->Trigger()`/`Wait()` 接口存在。
- `FlushRenderingCommands()` 声明在 `Runtime/RenderCore/Public/RenderingThread.h`，模块依赖已有 `RenderCore`；`Shutdown()` 先 `bShuttingDown=true`、在 game thread 上 `FlushRenderingCommands()` 再拿 `ContextsMutex` 销毁 context，不会与持有锁等待 worker 的渲染线程死锁。`FCriticalSection`/`FScopeLock` 来自 Core，正确。
- CVar 全部文件级 `static TAutoConsoleVariable<...>`，无每次 Tick 重复创建；`GetValueOnAnyThread()`/`GetValueOnRenderThread()` 均返回 `T`（`IConsoleManager.h:1932,1921`），`TAutoConsoleVariable<FString>` 返回 `FString`，无类型/enum 转换错误；`FindConsoleVariable(...)->Set(0, ECVF_SetByConsole)` 签名合法。
- `UCBJQUpscaleSettings`：`UCLASS(config = Game, defaultconfig, ...)` 继承 `UDeveloperSettings`，`.generated.h` 是 `.h` 中最后一个 `#include`，`GENERATED_BODY()` 正确；`GetCategoryName()` 返回 `FName` 匹配基类虚函数。`NvngxDllPath` 默认路径在构造函数赋值，UPROPERTY `config` 会被 ini 覆盖。
- `Build.cs`：`OpenSRIncludeDir` = `ModuleDirectory/../../ThirdParty/OpenSR/includes`（`ModuleDirectory` 为 `Plugins/CBJQUpscale/Source/CBJQUpscale`），解析后正是插件内 `ThirdParty/OpenSR/includes`，正确；Win64 下私有依赖 `D3D12RHI` 足够提供 `ID3D12DynamicRHI.h` 的链接符号（该接口全为纯虚虚函数表调用）。
- `.uplugin` 的 `EnabledByDefault: false` **不影响**开发期手动启用后编译/运行（只影响默认启用状态），按要求保留 `false`。

## 三、仍需实机验证项（未在本次静态预检中证明）

1. **UBT/UHT 首次实编**：本次未跑编译器，模板实例化（`MakeRefCount` 对 `TRefCountingMixin` 与 `IRefCountedObject` 的多继承转换、`TRDGTextureAccess` 赋 `FRDGTexture*`）虽已按引擎官方写法核对，仍须主会话在 UE 空闲时编译确认。
2. **TAAU 生效条件**：确认 `r.TemporalAA.Upscaler != 0`，`EngineShowFlags.TemporalAA`/`AntiAliasing` 为 true，`View.State != nullptr`（`SceneView.cpp:1250` 无 `State` 会把时域方法降级为 `AAM_None`）。
3. **屏幕比例与分辨率**：`BeginRenderViewFamily` 若遇到其它扩展/动态分辨率已先设置 `ScreenPercentageInterface`（`GameViewportClient.cpp:1716-1731`），插件不会再覆盖 driver，实际输入分辨率比例可能与 `r.CBJQ.OpenSR.ScreenPercentage` 不同；另外修改该 CVar 不会动态更新已创建的 `FLegacyScreenPercentageDriver`。
4. **D3D12 命令列表上下文**：确认 `Compute|NeverParallel` pass 实际执行线程的 `FRHIComputeCommandList` 对应 Direct queue 的 `FRHICommandList` context（`RHIGetGraphicsCommandList` 与 `RHIFinishExternalComputeWork` 的 `Context.GraphicsCommandList()` 一致性 `check`），以及 OpenSR 录制期间未留下额外 pipeline state / barrier 冲突（开 D3D12 Debug Layer + GPU Validation 验证）。
5. **画质与输入参数约定**：`jitter_x/y` 符号（UE `TemporalJitterPixels` 约定 vs NGX）、motion vector 缩放（`MvScaleX/Y`、Flip 开关，OpenSR 期望 `mv_scale` 把速度向量乘进 render pixels）、`PreExposure`（L/M 自算曝光，K 关闭 `AUTO_EXPOSURE`）、reversed-Z（`OSR_CREATE_DEPTH_INVERTED`）、深度/速度非全屏 `ViewRect.Min` 偏移下 OpenSR copy subrect 行为，以及 OpenSR `DataDirectory`（`opensr/shaders/*.spv`）路径是否齐全。
6. **运行时上下文重建卡顿**：`GetOrCreateContext` 在渲染线程持锁并阻塞等 worker 完成 `OsrApi::Create`，首次创建或改分辨率/preset 时会有单帧卡顿（设计取舍，非编译错误）。
