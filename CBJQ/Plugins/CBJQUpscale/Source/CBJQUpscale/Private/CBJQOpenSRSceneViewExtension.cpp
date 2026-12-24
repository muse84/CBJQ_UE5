#include "CBJQOpenSRSceneViewExtension.h"

#include "CBJQUpscaleSettings.h"
#include "LegacyScreenPercentageDriver.h"
#include "PixelFormat.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHI.h"
#include "ScreenPass.h"
#include "SceneView.h"
#include "ShaderParameterMacros.h"

#if PLATFORM_WINDOWS
#include "ID3D12DynamicRHI.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogCBJQOpenSRView, Log, All);

static TAutoConsoleVariable<float> CVarOpenSRMvScaleX(
	TEXT("r.CBJQ.OpenSR.MvScaleX"), 1.0f,
	TEXT("Scale applied to OpenSR motion vectors on X (try 1 or -1; multiplied by render-scale convention as verified on hardware)."));
static TAutoConsoleVariable<float> CVarOpenSRMvScaleY(
	TEXT("r.CBJQ.OpenSR.MvScaleY"), 1.0f,
	TEXT("Scale applied to OpenSR motion vectors on Y (try 1 or -1)."));
static TAutoConsoleVariable<int32> CVarOpenSRMvFlipX(
	TEXT("r.CBJQ.OpenSR.MvFlipX"), 0,
	TEXT("1 negates the effective X motion-vector scale (UV/pixel sign convention correction)."));
static TAutoConsoleVariable<int32> CVarOpenSRMvFlipY(
	TEXT("r.CBJQ.OpenSR.MvFlipY"), 0,
	TEXT("1 negates the effective Y motion-vector scale (UV/pixel sign convention correction)."));
static TAutoConsoleVariable<int32> CVarOpenSRForceReset(
	TEXT("r.CBJQ.OpenSR.Reset"), 0,
	TEXT("Set to 1 to set OSR_FRAME_RESET on the next OpenSR evaluation (auto-resets to 0)."));

namespace
{
	const TCHAR GOpenSRHistoryDebugName[] = TEXT("CBJQOpenSR");

	class FCBJQOpenSRHistory final
		: public UE::Renderer::Private::ITemporalUpscaler::IHistory
		, public TRefCountingMixin<FCBJQOpenSRHistory>
	{
	public:
		virtual const TCHAR* GetDebugName() const override { return GOpenSRHistoryDebugName; }
		virtual uint64 GetGPUSizeBytes() const override { return 0; } // History lives inside the OpenSR context.
		virtual void AddRef() const override { TRefCountingMixin<FCBJQOpenSRHistory>::AddRef(); }
		virtual FReturnedRefCountValue Release() const override { return TRefCountingMixin<FCBJQOpenSRHistory>::Release(); }
		virtual FReturnedRefCountValue GetRefCount() const override { return TRefCountingMixin<FCBJQOpenSRHistory>::GetRefCount(); }
	};

	BEGIN_SHADER_PARAMETER_STRUCT(FCBJQOpenSRPassParameters, )
		RDG_TEXTURE_ACCESS(Color, ERHIAccess::CopySrc)
		RDG_TEXTURE_ACCESS(Depth, ERHIAccess::CopySrc)
		RDG_TEXTURE_ACCESS(Motion, ERHIAccess::CopySrc)
		RDG_TEXTURE_ACCESS(Output, ERHIAccess::UAVCompute)
	END_SHADER_PARAMETER_STRUCT()
}

FCBJQOpenSRSceneViewExtension::FCBJQOpenSRSceneViewExtension(
	const FAutoRegister& AutoRegister,
	TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> InRuntime)
	: FSceneViewExtensionBase(AutoRegister)
	, Runtime(MoveTemp(InRuntime))
{
}

bool FCBJQOpenSRSceneViewExtension::IsActiveThisFrame_Internal(const FSceneViewExtensionContext& Context) const
{
	return !bShutdown.load() && Runtime.IsValid() && Runtime->IsFeatureEnabled();
}

void FCBJQOpenSRSceneViewExtension::SetupView(FSceneViewFamily& InViewFamily, FSceneView& InView)
{
	if (bShutdown.load() || !Runtime.IsValid() || !Runtime->IsFeatureEnabled())
	{
		return;
	}

	// Follows AccumulationDOFSceneViewExtension.cpp:80-82 (engine 5.9) and SceneView.cpp:1197-1200:
	// TemporalUpscale requires a temporal accumulation AA method; TemporalAA selects EMainTAAPassConfig::ThirdParty
	// when Family->GetTemporalUpscalerInterface() is non-null (TemporalAA.cpp:1338-1358).
	InView.AntiAliasingMethod = EAntiAliasingMethod::AAM_TemporalAA;
	InView.PrimaryScreenPercentageMethod = EPrimaryScreenPercentageMethod::TemporalUpscale;
}

void FCBJQOpenSRSceneViewExtension::BeginRenderViewFamily(FSceneViewFamily& InViewFamily)
{
	if (bShutdown.load() || !Runtime.IsValid() || !Runtime->IsFeatureEnabled())
	{
		return;
	}

	if (InViewFamily.GetTemporalUpscalerInterface() == nullptr)
	{
		InViewFamily.SetTemporalUpscalerInterface(new FCBJQOpenSRTemporalUpscaler(Runtime));
	}
	else
	{
		static bool bWarnedExistingUpscaler = false;
		if (!bWarnedExistingUpscaler)
		{
			bWarnedExistingUpscaler = true;
			UE_LOG(LogCBJQOpenSRView, Warning, TEXT("View family already has a temporal upscaler; CBJQ OpenSR will not overwrite it."));
		}
		return;
	}

	// BeginRenderViewFamily is the documented place to set IScreenPercentageDriver (SceneView.h:2636-2650).
	// Fraction 1.0 keeps native rendering (DLAA-like); default CVar is 66.6667% render -> 100% output.
	if (InViewFamily.GetScreenPercentageInterface() == nullptr)
	{
		const float Fraction = Runtime->GetScreenPercentageFraction();
		if (Fraction != 1.0f)
		{
			// FLegacyScreenPercentageDriver ctor checks EngineShowFlags.ScreenPercentage when fraction != 1
			// (LegacyScreenPercentageDriver.cpp:128-131); editor viewports default this show flag to false
			// (ShowFlags.h:518).
			InViewFamily.EngineShowFlags.SetScreenPercentage(true);
		}
		InViewFamily.SetScreenPercentageInterface(new FLegacyScreenPercentageDriver(InViewFamily, Fraction));
	}
}

const TCHAR* FCBJQOpenSRTemporalUpscaler::GetDebugName() const
{
	return GOpenSRHistoryDebugName;
}

UE::Renderer::Private::ITemporalUpscaler* FCBJQOpenSRTemporalUpscaler::Fork_GameThread(const FSceneViewFamily& ViewFamily) const
{
	return new FCBJQOpenSRTemporalUpscaler(Runtime);
}

UE::Renderer::Private::ITemporalUpscaler::FOutputs FCBJQOpenSRTemporalUpscaler::AddPasses(
	FRDGBuilder& GraphBuilder,
	const FSceneView& View,
	const FInputs& Inputs) const
{
	FOutputs Outputs;
	const FIntRect OutputViewRect = Inputs.OutputViewRect;
	const FIntPoint OutputViewSize = OutputViewRect.Size();
	const FIntPoint InputViewSize = Inputs.SceneColor.ViewRect.Size();

	auto MakeFallback = [&](const TCHAR* Reason) -> FOutputs
	{
		UE_LOG(LogCBJQOpenSRView, Warning, TEXT("OpenSR fallback (bilinear draw): %s"), Reason);
		FOutputs Fallback;
		const FIntPoint OutputExtent(OutputViewRect.Max.X, OutputViewRect.Max.Y);
		const EPixelFormat OutputFormat = Inputs.SceneColor.IsValid() && Inputs.SceneColor.Texture
			? Inputs.SceneColor.Texture->Desc.Format : PF_FloatRGBA;
		FRDGTextureDesc Desc = FRDGTextureDesc::Create2D(
			OutputExtent, OutputFormat, FClearValueBinding::Black,
			TexCreate_RenderTargetable | TexCreate_ShaderResource | TexCreate_UAV);
		FRDGTextureRef OutputTexture = GraphBuilder.CreateTexture(Desc, TEXT("CBJQOpenSR.FallbackFullRes"));
		if (Inputs.SceneColor.IsValid() && Inputs.SceneColor.Texture && OutputViewSize.X > 0 && OutputViewSize.Y > 0)
		{
			AddDrawTexturePass(
				GraphBuilder, FScreenPassViewInfo(View),
				Inputs.SceneColor.Texture, OutputTexture,
				Inputs.SceneColor.ViewRect.Min, InputViewSize,
				FIntPoint::ZeroValue, OutputViewSize);
		}
		Fallback.FullRes = FScreenPassTexture(OutputTexture, OutputViewRect);
		Fallback.NewHistory = MakeRefCount<FCBJQOpenSRHistory>();
		return Fallback;
	};

	if (!Runtime.IsValid() || !Runtime->IsFeatureEnabled() || !Inputs.SceneColor.IsValid() || !Inputs.SceneColor.Texture ||
		!Inputs.SceneDepth.IsValid() || !Inputs.SceneDepth.Texture || !Inputs.SceneVelocity.IsValid() || !Inputs.SceneVelocity.Texture ||
		InputViewSize.X <= 0 || InputViewSize.Y <= 0 || OutputViewSize.X <= 0 || OutputViewSize.Y <= 0)
	{
		return MakeFallback(TEXT("disabled, invalid inputs, or empty view rect"));
	}

#if PLATFORM_WINDOWS
	if (!IsRHID3D12())
	{
		return MakeFallback(TEXT("RHI is not D3D12"));
	}

	const uint32 ColorFmt = static_cast<uint32>(GPixelFormats[Inputs.SceneColor.Texture->Desc.Format].PlatformFormat);
	const uint32 DepthFmt = static_cast<uint32>(GPixelFormats[Inputs.SceneDepth.Texture->Desc.Format].PlatformFormat);
	const uint32 MotionFmt = static_cast<uint32>(GPixelFormats[Inputs.SceneVelocity.Texture->Desc.Format].PlatformFormat);
	const uint32 OutFmt = static_cast<uint32>(GPixelFormats[PF_FloatRGBA].PlatformFormat);
	FString FormatReason;
	if (!Runtime->AreFormatsSupported(ColorFmt, DepthFmt, MotionFmt, OutFmt, FormatReason))
	{
		Runtime->ReportFailure(FString::Printf(TEXT("Unsupported OpenSR texture format: %s"), *FormatReason));
		return MakeFallback(*FormatReason);
	}

	const uint64 ViewKey = reinterpret_cast<uint64>(View.State ? static_cast<const void*>(View.State) : static_cast<const void*>(&View));
	FOpenSRContextRecord* Record = Runtime->GetOrCreateContext(
		ViewKey, static_cast<uint32>(InputViewSize.X), static_cast<uint32>(InputViewSize.Y),
		static_cast<uint32>(OutputViewSize.X), static_cast<uint32>(OutputViewSize.Y),
		Runtime->GetEffectivePreset(), static_cast<const void*>(View.Family->Scene));
	if (!Record || !Record->Handle)
	{
		return MakeFallback(TEXT("OpenSR context creation failed"));
	}

	const float FractionScaleX = CVarOpenSRMvScaleX.GetValueOnRenderThread() * (CVarOpenSRMvFlipX.GetValueOnRenderThread() != 0 ? -1.0f : 1.0f);
	const float FractionScaleY = CVarOpenSRMvScaleY.GetValueOnRenderThread() * (CVarOpenSRMvFlipY.GetValueOnRenderThread() != 0 ? -1.0f : 1.0f);
	bool bReset = Record->bResetHistory.exchange(false);
	if (CVarOpenSRForceReset.GetValueOnRenderThread() != 0)
	{
		bReset = true;
		if (IConsoleVariable* ResetVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.OpenSR.Reset")))
		{
			ResetVar->Set(0, ECVF_SetByConsole);
		}
	}
	if (Record->LastScenePtr != static_cast<const void*>(View.Family->Scene))
	{
		Record->LastScenePtr = static_cast<const void*>(View.Family->Scene);
		bReset = true;
	}

	FRDGTextureDesc OutDesc = FRDGTextureDesc::Create2D(
		FIntPoint(OutputViewRect.Max.X, OutputViewRect.Max.Y),
		PF_FloatRGBA, FClearValueBinding::Black,
		TexCreate_RenderTargetable | TexCreate_ShaderResource | TexCreate_UAV);
	FRDGTextureRef OutputTexture = GraphBuilder.CreateTexture(OutDesc, TEXT("CBJQOpenSR.FullResOutput"));

	FCBJQOpenSRPassParameters* PassParameters = GraphBuilder.AllocParameters<FCBJQOpenSRPassParameters>();
	PassParameters->Color = Inputs.SceneColor.Texture;
	PassParameters->Depth = Inputs.SceneDepth.Texture;
	PassParameters->Motion = Inputs.SceneVelocity.Texture;
	PassParameters->Output = OutputTexture;

	const uint32 RW = static_cast<uint32>(InputViewSize.X);
	const uint32 RH = static_cast<uint32>(InputViewSize.Y);
	const uint32 OW = static_cast<uint32>(OutputViewSize.X);
	const uint32 OH = static_cast<uint32>(OutputViewSize.Y);
	const int32 Preset = Record->Preset;
	const FVector2D ColorOffset(Inputs.SceneColor.ViewRect.Min.X, Inputs.SceneColor.ViewRect.Min.Y);
	const FVector2D DepthOffset(Inputs.SceneDepth.ViewRect.Min.X, Inputs.SceneDepth.ViewRect.Min.Y);
	const FVector2D MotionOffset(Inputs.SceneVelocity.ViewRect.Min.X, Inputs.SceneVelocity.ViewRect.Min.Y);
	const FVector2D OutputOffset(OutputViewRect.Min.X, OutputViewRect.Min.Y);
	const float JitterX = Inputs.TemporalJitterPixels.X;
	const float JitterY = Inputs.TemporalJitterPixels.Y;
	const float PreExposure = Inputs.PreExposure > 0.0f ? Inputs.PreExposure : 0.0f;
	const float MvScaleX = FractionScaleX;
	const float MvScaleY = FractionScaleY;
	TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> RuntimeKeepAlive = Runtime;

	GraphBuilder.AddPass(
		FRDGEventName(TEXT("CBJQ.OpenSR %s %ux%u->%ux%u"), Preset == 0 ? TEXT("K") : (Preset == 1 ? TEXT("L") : TEXT("M")), RW, RH, OW, OH),
		PassParameters,
		ERDGPassFlags::Compute | ERDGPassFlags::NeverParallel | ERDGPassFlags::NeverMerge,
		[RuntimeKeepAlive, Record, PassParameters, RW, RH, OW, OH, ColorOffset, DepthOffset, MotionOffset, OutputOffset, JitterX, JitterY, PreExposure, MvScaleX, MvScaleY, bReset]
		(FRHIComputeCommandList& RHICmdList)
		{
			void* ColorRes = PassParameters->Color ? GetID3D12DynamicRHI()->RHIGetResource(PassParameters->Color->GetRHI()) : nullptr;
			void* DepthRes = PassParameters->Depth ? GetID3D12DynamicRHI()->RHIGetResource(PassParameters->Depth->GetRHI()) : nullptr;
			void* MotionRes = PassParameters->Motion ? GetID3D12DynamicRHI()->RHIGetResource(PassParameters->Motion->GetRHI()) : nullptr;
			void* OutputRes = PassParameters->Output ? GetID3D12DynamicRHI()->RHIGetResource(PassParameters->Output->GetRHI()) : nullptr;
			if (!ColorRes || !DepthRes || !MotionRes || !OutputRes)
			{
				RuntimeKeepAlive->ReportFailure(TEXT("RHIGetResource returned null native D3D12 resource"));
				return;
			}

			// RDG prologue transitions resources to the declared ERHIAccess states; push queued barriers onto this list now.
			GetID3D12DynamicRHI()->RHIFlushResourceBarriers(RHICmdList, 0);

			OsrFrame Frame{};
			Frame.size = sizeof(OsrFrame);
			Frame.flags = bReset ? OSR_FRAME_RESET : 0u;
			Frame.render_width = RW;
			Frame.render_height = RH;
			Frame.jitter_x = JitterX;
			Frame.jitter_y = JitterY;
			Frame.mv_scale_x = MvScaleX;
			Frame.mv_scale_y = MvScaleY;
			Frame.pre_exposure = PreExposure;
			Frame.exposure_scale = 0.0f; // 0 == 1 in OsrFrame; L/M compute exposure internally.
			// States below must equal the exact D3D12 states produced by the RDG_TEXTURE_ACCESS declarations above.
			Frame.color = OsrTexture{ ColorRes, static_cast<uint32>(D3D12_RESOURCE_STATE_COPY_SOURCE), static_cast<uint32>(ColorOffset.X), static_cast<uint32>(ColorOffset.Y) };
			Frame.depth = OsrTexture{ DepthRes, static_cast<uint32>(D3D12_RESOURCE_STATE_COPY_SOURCE), static_cast<uint32>(DepthOffset.X), static_cast<uint32>(DepthOffset.Y) };
			Frame.motion = OsrTexture{ MotionRes, static_cast<uint32>(D3D12_RESOURCE_STATE_COPY_SOURCE), static_cast<uint32>(MotionOffset.X), static_cast<uint32>(MotionOffset.Y) };
			Frame.exposure = OsrTexture{ nullptr, 0u, 0u, 0u };
			Frame.output = OsrTexture{ OutputRes, static_cast<uint32>(D3D12_RESOURCE_STATE_UNORDERED_ACCESS), static_cast<uint32>(OutputOffset.X), static_cast<uint32>(OutputOffset.Y) };

			const int32 EvalRc = RuntimeKeepAlive->EvaluateOnCommandList(Record->Handle, Frame, RHICmdList);
			RuntimeKeepAlive->OnEvaluateComplete(Record, EvalRc);
		});

	Outputs.FullRes = FScreenPassTexture(OutputTexture, OutputViewRect);
	Outputs.NewHistory = MakeRefCount<FCBJQOpenSRHistory>();
	return Outputs;
#else
	return MakeFallback(TEXT("non-Windows platform"));
#endif
}
