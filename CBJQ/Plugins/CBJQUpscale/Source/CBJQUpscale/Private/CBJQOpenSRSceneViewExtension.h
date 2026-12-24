#pragma once

#include "CoreMinimal.h"
#include "SceneViewExtension.h"
#include "TemporalUpscaler.h"
#include "CBJQOpenSRRuntime.h"
#include <atomic>

class FCBJQOpenSRSceneViewExtension : public FSceneViewExtensionBase
{
public:
	FCBJQOpenSRSceneViewExtension(const FAutoRegister& AutoRegister, TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> InRuntime);

	void SetShutdown(bool bInShutdown) { bShutdown.store(bInShutdown); }

	virtual void SetupView(FSceneViewFamily& InViewFamily, FSceneView& InView) override;
	virtual void BeginRenderViewFamily(FSceneViewFamily& InViewFamily) override;
	virtual int32 GetPriority() const override { return 10; }

protected:
	virtual bool IsActiveThisFrame_Internal(const FSceneViewExtensionContext& Context) const override;

private:
	TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> Runtime;
	std::atomic<bool> bShutdown{ false };
};

/** Forked per FSceneViewFamily by UE; owns no raw D3D12 context directly (contexts are keyed by view state in Runtime). */
class FCBJQOpenSRTemporalUpscaler : public UE::Renderer::Private::ITemporalUpscaler
{
public:
	explicit FCBJQOpenSRTemporalUpscaler(TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> InRuntime)
		: Runtime(MoveTemp(InRuntime))
	{
	}

	virtual const TCHAR* GetDebugName() const override;
	virtual FOutputs AddPasses(FRDGBuilder& GraphBuilder, const FSceneView& View, const FInputs& Inputs) const override;
	virtual float GetMinUpsampleResolutionFraction() const override { return 0.5f; }
	virtual float GetMaxUpsampleResolutionFraction() const override { return 1.0f; }
	virtual ITemporalUpscaler* Fork_GameThread(const FSceneViewFamily& ViewFamily) const override;

private:
	TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> Runtime;
};
