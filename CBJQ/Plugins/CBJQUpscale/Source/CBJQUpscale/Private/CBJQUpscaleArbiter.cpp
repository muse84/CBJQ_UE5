#include "CBJQUpscaleArbiter.h"

#include "CBJQOpenSRRuntime.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

DEFINE_LOG_CATEGORY_STATIC(LogCBJQUpscaleArbiter, Log, All);

namespace
{
	const TCHAR* OpenSREnableCVar = TEXT("r.CBJQ.OpenSR.Enabled");
	const TCHAR* FsrEnableCVar = TEXT("r.FidelityFX.FSR.Enabled");
	const TCHAR* Fsr3EnableCVar = TEXT("r.FidelityFX.FSR3.Enabled");
	const TCHAR* DlssEnableCVar = TEXT("r.NGX.DLSS.Enable");
	const TCHAR* UpscalerSelectorCVar = TEXT("r.CBJQ.Upscaler");

	IConsoleVariable* FindCVar(const TCHAR* Name)
	{
		return IConsoleManager::Get().FindConsoleVariable(Name);
	}

	bool HasCVar(const TCHAR* Name)
	{
		return FindCVar(Name) != nullptr;
	}

	void SetIntCVar(const TCHAR* Name, int32 Value)
	{
		if (IConsoleVariable* CVar = FindCVar(Name))
		{
			CVar->Set(Value, ECVF_SetByCode);
		}
	}

	/** FSR 4.x uses r.FidelityFX.FSR.*; FSR 3.x used r.FidelityFX.FSR3.* with no aliases. */
	const TCHAR* ResolveFsrPrefix()
	{
		if (HasCVar(FsrEnableCVar))
		{
			return TEXT("r.FidelityFX.FSR.");
		}
		if (HasCVar(Fsr3EnableCVar))
		{
			return TEXT("r.FidelityFX.FSR3.");
		}
		return nullptr;
	}

	void DisableAllBackends()
	{
		// Always disable every backend first so no two external temporal upscalers are active together.
		SetIntCVar(OpenSREnableCVar, 0);
		SetIntCVar(DlssEnableCVar, 0);
		SetIntCVar(FsrEnableCVar, 0);
		SetIntCVar(Fsr3EnableCVar, 0);
	}
}

void CBJQUpscaleArbiter::HoldAllBackendsDisabled()
{
	DisableAllBackends();
}

void CBJQUpscaleArbiter::ApplyOnFirstFrame(FCBJQOpenSRRuntime* Runtime)
{
	const TCHAR* FsrPrefix = ResolveFsrPrefix();
	const bool bFsrAvailable = FsrPrefix != nullptr;
	const bool bDlssAvailable = HasCVar(DlssEnableCVar);
	const bool bOpenSRAvailable = (Runtime != nullptr) && Runtime->IsRuntimeAvailable();

	FString Requested = TEXT("opensr");
	if (IConsoleVariable* Selector = FindCVar(UpscalerSelectorCVar))
	{
		Requested = Selector->GetString();
	}
	// The CVar is registered at PostConfigInit, after startup config overrides are applied; expose the same
	// selector on the command line so per-process tests do not need to edit project ini files.
	FString CommandLineRequested;
	if (FParse::Value(FCommandLine::Get(), TEXT("CBJQUpscaler="), CommandLineRequested) && !CommandLineRequested.IsEmpty())
	{
		Requested = CommandLineRequested;
	}
	Requested.TrimStartAndEndInline();
	Requested.ToLowerInline();
	if (Requested.IsEmpty())
	{
		Requested = TEXT("opensr");
	}

	FString Target;
	if (Requested == TEXT("auto"))
	{
		if (bDlssAvailable)
		{
			Target = TEXT("dlss");
		}
		else if (bFsrAvailable)
		{
			Target = TEXT("fsr");
		}
		else if (bOpenSRAvailable)
		{
			Target = TEXT("opensr");
		}
		else
		{
			Target = TEXT("tsr");
		}
	}
	else if (Requested == TEXT("dlss"))
	{
		Target = bDlssAvailable ? TEXT("dlss") : TEXT("tsr");
	}
	else if (Requested == TEXT("fsr"))
	{
		Target = bFsrAvailable ? TEXT("fsr") : TEXT("tsr");
	}
	else if (Requested == TEXT("opensr"))
	{
		Target = bOpenSRAvailable ? TEXT("opensr") : TEXT("tsr");
	}
	else if (Requested == TEXT("tsr"))
	{
		Target = TEXT("tsr");
	}
	else
	{
		UE_LOG(LogCBJQUpscaleArbiter, Warning, TEXT("CBJQ_UPSCALER unknown requested=%s, using tsr"), *Requested);
		Target = TEXT("tsr");
	}

	const bool bKnownRequest = Requested == TEXT("auto") || Requested == TEXT("tsr") || Requested == TEXT("opensr")
		|| Requested == TEXT("fsr") || Requested == TEXT("dlss");
	if (bKnownRequest && Requested != TEXT("auto") && Requested != Target)
	{
		UE_LOG(LogCBJQUpscaleArbiter, Warning, TEXT("CBJQ_UPSCALER requested=%s unavailable, falling back to %s"),
			*Requested, *Target);
	}

	DisableAllBackends();

	if (Target == TEXT("dlss"))
	{
		SetIntCVar(TEXT("r.TemporalAA.Upsampling"), 1);
		SetIntCVar(TEXT("r.AntiAliasingMethod"), 4);
		SetIntCVar(DlssEnableCVar, 1);
	}
	else if (Target == TEXT("fsr"))
	{
		if (FsrPrefix != nullptr)
		{
			SetIntCVar(TEXT("r.TemporalAA.Upsampling"), 1);
			SetIntCVar(TEXT("r.AntiAliasingMethod"), 4);
			SetIntCVar(*(FString(FsrPrefix) + TEXT("Enabled")), 1);
		}
	}
	else if (Target == TEXT("opensr"))
	{
		SetIntCVar(OpenSREnableCVar, 1);
	}
	// tsr: every external backend stays disabled; UE's built-in TSR remains the fallback.

	UE_LOG(LogCBJQUpscaleArbiter, Display,
		TEXT("CBJQ_UPSCALER backend=%s requested=%s available_dlss=%d available_fsr=%d available_opensr=%d"),
		*Target, *Requested, bDlssAvailable ? 1 : 0, bFsrAvailable ? 1 : 0, bOpenSRAvailable ? 1 : 0);
}
