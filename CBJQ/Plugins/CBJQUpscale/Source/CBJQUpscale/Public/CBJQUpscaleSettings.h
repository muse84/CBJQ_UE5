#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "CBJQUpscaleSettings.generated.h"

UENUM(BlueprintType)
enum class ECBJQUpscalePreset : uint8
{
	K = 0 UMETA(DisplayName = "K (PaddedWindow)"),
	L = 1 UMETA(DisplayName = "L (RRLite)"),
	M = 2 UMETA(DisplayName = "M (RRLite folded)")
};

UCLASS(config = Game, defaultconfig, meta = (DisplayName = "CBJQ OpenSR Upscaler"))
class CBJQUPSCALE_API UCBJQUpscaleSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UCBJQUpscaleSettings();

	/** Master opt-in. False by default so an unconfigured project keeps TSR/TAA. */
	UPROPERTY(config, EditAnywhere, BlueprintReadOnly, Category = "CBJQ Upscaler")
	bool bEnableOpenSR = false;

	/** OpenSR network preset: K, L, or M. Overridden by r.CBJQ.OpenSR.Preset when it is 0/1/2. */
	UPROPERTY(config, EditAnywhere, BlueprintReadOnly, Category = "CBJQ Upscaler")
	ECBJQUpscalePreset Preset = ECBJQUpscalePreset::K;

	/** If true, OpenSR setup/Evaluate failures trigger ensureMsgf and latch failure (no silent fallback). */
	UPROPERTY(config, EditAnywhere, BlueprintReadOnly, Category = "CBJQ Upscaler")
	bool bStrictFailure = true;

	/** Load OpenSrRuntime.dll and resolve OsrGetApi during module StartupModule (no context is created here). */
	UPROPERTY(config, EditAnywhere, BlueprintReadOnly, Category = "CBJQ Upscaler")
	bool bAutoLoadLibrary = true;

	/** nvngx_dlss.dll is never loaded by our code; OpenSR reads K/L/M weight data from this file. */
	UPROPERTY(config, EditAnywhere, BlueprintReadOnly, Category = "CBJQ Upscaler")
	FString NvngxDllPath;

	virtual FName GetCategoryName() const override { return FName(TEXT("CBJQ Upscaler")); }
};
