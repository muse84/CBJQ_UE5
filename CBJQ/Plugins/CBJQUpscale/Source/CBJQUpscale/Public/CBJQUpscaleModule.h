#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Modules/ModuleManager.h"

class FCBJQOpenSRRuntime;
class FCBJQOpenSRSceneViewExtension;

class FCBJQUpscaleModule : public IModuleInterface
{
public:
	virtual void StartupModule() override;
	virtual void ShutdownModule() override;

private:
	void CreateExtensionDeferred();
	bool ApplyUpscalerArbiter(float DeltaTime);

	TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> Runtime;
	TSharedPtr<FCBJQOpenSRSceneViewExtension, ESPMode::ThreadSafe> Extension;
	FDelegateHandle PostEngineInitHandle;
	FTSTicker::FDelegateHandle ArbiterTickerHandle;
};
