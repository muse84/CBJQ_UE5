#include "CBJQUpscaleModule.h"

#include "CBJQOpenSRRuntime.h"
#include "CBJQOpenSRSceneViewExtension.h"
#include "CBJQUpscaleArbiter.h"
#include "CBJQUpscaleSettings.h"
#include "Engine/Engine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "SceneViewExtension.h"
#include "ShaderCore.h"

DEFINE_LOG_CATEGORY_STATIC(LogCBJQUpscale, Log, All);

void FCBJQUpscaleModule::StartupModule()
{
	// Map our plugin shaders before any FGlobalShader can be looked up.
	AddShaderSourceDirectoryMapping(TEXT("/Plugin/CBJQUpscale"), FPaths::Combine(FPaths::ProjectPluginsDir(), TEXT("CBJQUpscale/Shaders")));

	Runtime = MakeShared<FCBJQOpenSRRuntime, ESPMode::ThreadSafe>();

	// GEngine/UObject CDO config are not available at PostConfigInit (needed for the global shader).
	// Defer runtime initialization and extension registration until after engine init.
	PostEngineInitHandle = FCoreDelegates::OnPostEngineInit.AddRaw(this, &FCBJQUpscaleModule::CreateExtensionDeferred);
}

void FCBJQUpscaleModule::CreateExtensionDeferred()
{
	if (Extension.IsValid() || !Runtime.IsValid())
	{
		return;
	}
	Runtime->Initialize();
	// DefaultGame.ini pre-enables OpenSR, but the backend arbiter owns the final selection on the first tick.
	// Keep every external upscaler off in the gap so no two temporal upscalers ever render together.
	CBJQUpscaleArbiter::HoldAllBackendsDisabled();
	UE_LOG(LogCBJQUpscale, Log, TEXT("CBJQ Upscale module started (bEnableOpenSR=%d, bAutoLoadLibrary=%d, extension deferred)."),
		GetDefault<UCBJQUpscaleSettings>()->bEnableOpenSR ? 1 : 0,
		GetDefault<UCBJQUpscaleSettings>()->bAutoLoadLibrary ? 1 : 0);
	// bEnableOpenSR defaults to false, so IsActiveThisFrame_Internal keeps TSR active unless explicitly enabled.
	Extension = FSceneViewExtensions::NewExtension<FCBJQOpenSRSceneViewExtension>(Runtime);
	UE_LOG(LogCBJQUpscale, Log, TEXT("CBJQ Upscale SceneViewExtension registered after OnPostEngineInit."));

	// OnPostEngineInit runs before PostEngineInit-phase plugin modules (vendor upscalers) register their CVars.
	// Defer the backend decision to the first core tick so availability checks see the fully loaded module set.
	ArbiterTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateRaw(this, &FCBJQUpscaleModule::ApplyUpscalerArbiter), 0.0f);
}

bool FCBJQUpscaleModule::ApplyUpscalerArbiter(float DeltaTime)
{
	ArbiterTickerHandle.Reset();
	CBJQUpscaleArbiter::ApplyOnFirstFrame(Runtime.Get());
	return false;
}

void FCBJQUpscaleModule::ShutdownModule()
{
	if (PostEngineInitHandle.IsValid())
	{
		FCoreDelegates::OnPostEngineInit.Remove(PostEngineInitHandle);
		PostEngineInitHandle.Reset();
	}
	if (ArbiterTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(ArbiterTickerHandle);
		ArbiterTickerHandle.Reset();
	}
	// 1. Stop future frames from running callbacks or attaching the upscaler to new view families.
	if (Extension.IsValid())
	{
		Extension->SetShutdown(true);
	}
	// 2. Drop our reference; FSceneViewExtensions holds weak refs and keeps in-flight frame refs alive safely.
	Extension.Reset();

	// 3. Drain render-thread work, then Runtime::Shutdown destroys OpenSR contexts before FreeLibrary.
	if (Runtime.IsValid())
	{
		Runtime->Shutdown();
		Runtime.Reset();
	}
}

IMPLEMENT_MODULE(FCBJQUpscaleModule, CBJQUpscale)
