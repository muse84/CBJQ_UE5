#pragma once

#include "CoreMinimal.h"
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

	TSharedPtr<FCBJQOpenSRRuntime, ESPMode::ThreadSafe> Runtime;
	TSharedPtr<FCBJQOpenSRSceneViewExtension, ESPMode::ThreadSafe> Extension;
	FDelegateHandle PostEngineInitHandle;
};
