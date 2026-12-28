#include "CBJQFaceExpr.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	TAutoConsoleVariable<int32> CVarFaceExpr(
		TEXT("r.CBJQ.FaceExpr"), 1,
		TEXT("CBJQ visual-only face expression state machine (0=off, 1=on). -CBJQFaceExpr=<name> forces one, -CBJQNoFaceExpr disables."),
		ECVF_Default);

	int32 FECachedEnabled = -1;
	bool bFECachedForcedParsed = false;
	FString FECachedForced;

	void FEParseOnce()
	{
		if (FECachedEnabled >= 0) return;
		FString Value;
		bool bHasForced = FParse::Value(FCommandLine::Get(), TEXT("CBJQFaceExpr="), Value);
		if (bHasForced) Value.TrimStartAndEndInline();
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQNoFaceExpr")) || (bHasForced && (Value == TEXT("0") || Value.Equals(TEXT("off"), ESearchCase::IgnoreCase) || Value.Equals(TEXT("none"), ESearchCase::IgnoreCase))))
		{
			FECachedEnabled = 0;
			FECachedForced.Reset();
			bFECachedForcedParsed = true;
			return;
		}
		FECachedEnabled = 0;
		if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.FaceExpr")))
		{
			FECachedEnabled = CVar->GetInt() != 0 ? 1 : 0;
		}
		FECachedForced = bHasForced ? Value.ToLower() : FString();
		bFECachedForcedParsed = true;
	}
}

namespace CBJQFaceExpr
{
	const TCHAR* StateName(ECBJQFaceExprState State)
	{
		switch (State)
		{
		case ECBJQFaceExprState::Off: return TEXT("off");
		case ECBJQFaceExprState::Preset: return TEXT("preset");
		case ECBJQFaceExprState::PresetForced: return TEXT("preset_forced");
		case ECBJQFaceExprState::Opening: return TEXT("opening");
		case ECBJQFaceExprState::Idle: return TEXT("idle");
		case ECBJQFaceExprState::IdleLight: return TEXT("idle_light");
		case ECBJQFaceExprState::Combat: return TEXT("combat");
		case ECBJQFaceExprState::Boss: return TEXT("boss");
		case ECBJQFaceExprState::Hit: return TEXT("hit");
		case ECBJQFaceExprState::Victory: return TEXT("victory");
		case ECBJQFaceExprState::Forced: return TEXT("forced");
		default: return TEXT("unknown");
		}
	}

	FString LegacyAssetPath(const FString& GirlId)
	{
		if (GirlId.Contains(TEXT("girl001")))
		{
			return TEXT("/Game/Girl001/Upgrade/Face/Animations/FA_a_stand01");
		}
		return FString::Printf(TEXT("/Game/CBJQ/Operators/%s/Animations/Face/%s_a_stand01"), *GirlId, *GirlId);
	}

	FString ExpressionAssetPath(const FString& GirlId, const FString& Suffix, bool bLegacy)
	{
		if (bLegacy) return LegacyAssetPath(GirlId);
		if (Suffix.StartsWith(TEXT("gacha_")))
		{
			return FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Anims/Face/%s_%s"), *GirlId, *GirlId, *Suffix);
		}
		return FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Anims/Face/%s_dlg_%s"), *GirlId, *GirlId, *Suffix);
	}

	ECBJQFaceExprState DetermineState(bool bPreset, bool bVictory, bool bBoss, bool bCombat, bool bOpening, bool bHit, bool bLightActive)
	{
		if (bPreset) return ECBJQFaceExprState::Preset;
		if (bHit) return ECBJQFaceExprState::Hit;
		if (bVictory) return ECBJQFaceExprState::Victory;
		if (bOpening) return ECBJQFaceExprState::Opening;
		if (bBoss) return ECBJQFaceExprState::Boss;
		if (bCombat) return ECBJQFaceExprState::Combat;
		if (bLightActive) return ECBJQFaceExprState::IdleLight;
		return ECBJQFaceExprState::Idle;
	}

	FCBJQFaceExprDecision Decide(ECBJQFaceExprState State, int32 SlotIndex, int32 Variant)
	{
		FCBJQFaceExprDecision D;
		D.State = State;
		const int32 V = FMath::Max(0, Variant);
		switch (State)
		{
		case ECBJQFaceExprState::Off:
		case ECBJQFaceExprState::Preset:
		case ECBJQFaceExprState::Opening:
			D.Suffix = TEXT("a_stand01"); D.bLegacy = true; D.bLoop = true; D.bBlinkProg = (State == ECBJQFaceExprState::Off); D.bOneShot = false;
			break;
		case ECBJQFaceExprState::Idle:
			D.Suffix = TEXT("rest_idle01"); D.bLegacy = false; D.bLoop = true; D.bBlinkProg = true; D.bOneShot = false;
			break;
		case ECBJQFaceExprState::IdleLight:
		{
			static const TCHAR* LightSuffixes[4] = { TEXT("smile01"), TEXT("happy01"), TEXT("doubt01"), TEXT("stand01") };
			D.Suffix = LightSuffixes[V % 4]; D.bLegacy = false; D.bLoop = true; D.bBlinkProg = false; D.bOneShot = false;
			break;
		}
		case ECBJQFaceExprState::Combat:
			D.Suffix = TEXT("serious01"); D.bLegacy = false; D.bLoop = true; D.bBlinkProg = false; D.bOneShot = false;
			break;
		case ECBJQFaceExprState::Boss:
			D.Suffix = TEXT("angry01"); D.bLegacy = false; D.bLoop = true; D.bBlinkProg = false; D.bOneShot = false;
			break;
		case ECBJQFaceExprState::Hit:
			D.Suffix = (V % 2 == 0) ? TEXT("complain01") : TEXT("doubt01"); D.bLegacy = false; D.bLoop = false; D.bBlinkProg = false; D.bOneShot = true;
			break;
		case ECBJQFaceExprState::Victory:
			D.Suffix = (V % 2 == 0) ? TEXT("happy01") : TEXT("smile01"); D.bLegacy = false; D.bLoop = true; D.bBlinkProg = false; D.bOneShot = false;
			break;
		case ECBJQFaceExprState::Forced:
		case ECBJQFaceExprState::PresetForced:
			D.Suffix = TEXT("a_stand01"); D.bLegacy = true; D.bLoop = true; D.bBlinkProg = false; D.bOneShot = false;
			break;
		default:
			D.Suffix = TEXT("rest_idle01"); D.bLegacy = false; D.bLoop = true; D.bBlinkProg = true; D.bOneShot = false;
			break;
		}
		return D;
	}

	bool ResolveForced(const FString& ForceName, FCBJQFaceExprDecision& OutDecision)
	{
		FString N = ForceName;
		N.TrimStartAndEndInline();
		N.ToLowerInline();
		OutDecision = FCBJQFaceExprDecision();
		if (N.IsEmpty()) return false;
		if (N == TEXT("a_stand01") || N == TEXT("a"))
		{
			OutDecision.Suffix = TEXT("a_stand01"); OutDecision.bLegacy = true; OutDecision.bLoop = true; OutDecision.bBlinkProg = false; OutDecision.bOneShot = false;
			return true;
		}
		// gacha_show01 / show01 / show02 / show03 map to the imported <girl>_gacha_show0N assets.
		if (N == TEXT("gacha") || N.StartsWith(TEXT("gacha_show")) || N == TEXT("show01") || N == TEXT("show02") || N == TEXT("show03"))
		{
			FString Num = N;
			if (N == TEXT("gacha"))
			{
				Num = TEXT("show01");
			}
			else if (N == TEXT("show01") || N == TEXT("show02") || N == TEXT("show03"))
			{
				Num = N;
			}
			else
			{
				Num = N.RightChop(6); // after "gacha_"
			}
			OutDecision.Suffix = TEXT("gacha_") + Num; OutDecision.bLegacy = false; OutDecision.bLoop = true; OutDecision.bBlinkProg = false; OutDecision.bOneShot = false;
			return true;
		}
		static const TCHAR* Allowed[] = {
			TEXT("stand01"), TEXT("smile01"), TEXT("happy01"), TEXT("angry01"), TEXT("complain01"), TEXT("doubt01"),
			TEXT("serious01"), TEXT("talk01"), TEXT("rest_idle01"), TEXT("amaze"), TEXT("sluggish_idle01"), TEXT("satisfy"),
			TEXT("snacks_idle01"), TEXT("b_stand01"), TEXT("c_stand01")
		};
		for (const TCHAR* A : Allowed)
		{
			if (N == A)
			{
				OutDecision.Suffix = A; OutDecision.bLegacy = false; OutDecision.bLoop = true; OutDecision.bBlinkProg = false; OutDecision.bOneShot = false;
				return true;
			}
		}
		return false;
	}

	bool IsEnabled()
	{
		FEParseOnce();
		return FECachedEnabled != 0;
	}

	FString GetForcedName()
	{
		FEParseOnce();
		return FECachedForced;
	}
}
