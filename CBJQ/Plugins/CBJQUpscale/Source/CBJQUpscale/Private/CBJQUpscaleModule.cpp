#include "CBJQUpscaleModule.h"

#include "CBJQOpenSRRuntime.h"
#include "CBJQOpenSRSceneViewExtension.h"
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
	UE_LOG(LogCBJQUpscale, Log, TEXT("CBJQ Upscale module started (bEnableOpenSR=%d, bAutoLoadLibrary=%d, extension deferred)."),
		GetDefault<UCBJQUpscaleSettings>()->bEnableOpenSR ? 1 : 0,
		GetDefault<UCBJQUpscaleSettings>()->bAutoLoadLibrary ? 1 : 0);
	// bEnableOpenSR defaults to false, so IsActiveThisFrame_Internal keeps TSR active unless explicitly enabled.
	Extension = FSceneViewExtensions::NewExtension<FCBJQOpenSRSceneViewExtension>(Runtime);
	UE_LOG(LogCBJQUpscale, Log, TEXT("CBJQ Upscale SceneViewExtension registered after OnPostEngineInit."));
}

void FCBJQUpscaleModule::ShutdownModule()
{
	if (PostEngineInitHandle.IsValid())
	{
		FCoreDelegates::OnPostEngineInit.Remove(PostEngineInitHandle);
		PostEngineInitHandle.Reset();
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
