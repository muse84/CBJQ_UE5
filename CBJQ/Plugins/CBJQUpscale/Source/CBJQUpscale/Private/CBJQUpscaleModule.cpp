#include "CBJQUpscaleModule.h"

#include "CBJQOpenSRRuntime.h"
#include "CBJQOpenSRSceneViewExtension.h"
#include "CBJQUpscaleSettings.h"
#include "Engine/Engine.h"
#include "Misc/CoreDelegates.h"
#include "RenderingThread.h"
#include "SceneViewExtension.h"

DEFINE_LOG_CATEGORY_STATIC(LogCBJQUpscale, Log, All);

void FCBJQUpscaleModule::StartupModule()
{
	Runtime = MakeShared<FCBJQOpenSRRuntime, ESPMode::ThreadSafe>();
	Runtime->Initialize();

	// GEngine is not constructed yet during module StartupModule in editor-command runs.
	// Register the SceneViewExtension after engine initialization instead of tripping FSceneViewExtensions' GEngine ensure.
	PostEngineInitHandle = FCoreDelegates::OnPostEngineInit.AddRaw(this, &FCBJQUpscaleModule::CreateExtensionDeferred);

	UE_LOG(LogCBJQUpscale, Log, TEXT("CBJQ Upscale module started (bEnableOpenSR=%d, bAutoLoadLibrary=%d, extension deferred)."),
		GetDefault<UCBJQUpscaleSettings>()->bEnableOpenSR ? 1 : 0,
		GetDefault<UCBJQUpscaleSettings>()->bAutoLoadLibrary ? 1 : 0);
}

void FCBJQUpscaleModule::CreateExtensionDeferred()
{
	if (Extension.IsValid() || !Runtime.IsValid())
	{
		return;
	}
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
