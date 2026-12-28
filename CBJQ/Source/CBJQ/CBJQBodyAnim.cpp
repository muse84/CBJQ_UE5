#include "CBJQBodyAnim.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	TAutoConsoleVariable<int32> CVarBodyAnim(
		TEXT("r.CBJQ.BodyAnim"), 1,
		TEXT("CBJQ visual-only body animation state machine (0=off, 1=on). -CBJQBodyAnim=<name> forces one, -CBJQNoBodyAnim disables."),
		ECVF_Default);

	int32 BodyAnimCachedEnabled = -1;
	FString BodyAnimCachedForced;

	void BodyAnimParseOnce()
	{
		if (BodyAnimCachedEnabled >= 0) return;
		FString Value;
		const bool bHasForced = FParse::Value(FCommandLine::Get(), TEXT("CBJQBodyAnim="), Value);
		if (bHasForced) Value.TrimStartAndEndInline();
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQNoBodyAnim"))
			|| (bHasForced && (Value == TEXT("0") || Value.Equals(TEXT("off"), ESearchCase::IgnoreCase) || Value.Equals(TEXT("none"), ESearchCase::IgnoreCase))))
		{
			BodyAnimCachedEnabled = 0;
			BodyAnimCachedForced.Reset();
			return;
		}
		BodyAnimCachedEnabled = 0;
		if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.BodyAnim")))
		{
			BodyAnimCachedEnabled = CVar->GetInt() != 0 ? 1 : 0;
		}
		BodyAnimCachedForced = bHasForced ? Value.ToLower() : FString();
	}
}

namespace CBJQBodyAnim
{
	const TCHAR* StateName(ECBJQBodyAnimState State)
	{
		switch (State)
		{
		case ECBJQBodyAnimState::Off: return TEXT("off");
		case ECBJQBodyAnimState::Preset: return TEXT("preset");
		case ECBJQBodyAnimState::PresetForced: return TEXT("preset_forced");
		case ECBJQBodyAnimState::Opening: return TEXT("opening");
		case ECBJQBodyAnimState::Idle: return TEXT("idle");
		case ECBJQBodyAnimState::Combat: return TEXT("combat");
		case ECBJQBodyAnimState::Boss: return TEXT("boss");
		case ECBJQBodyAnimState::Shoot: return TEXT("shoot");
		case ECBJQBodyAnimState::Reload: return TEXT("reload");
		case ECBJQBodyAnimState::Victory: return TEXT("victory");
		case ECBJQBodyAnimState::Forced: return TEXT("forced");
		default: return TEXT("unknown");
		}
	}

	FString LegacyAssetPath(const FString& GirlId)
	{
		if (GirlId.Contains(TEXT("girl001")))
		{
			return TEXT("/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_wp04a_aim_stand");
		}
		return FString::Printf(TEXT("/Game/CBJQ/Operators/%s/Animations/Body/%s_wp01a_aim_stand"), *GirlId, *GirlId);
	}

	FString BodyAssetPath(const FString& GirlId, const FString& Suffix, bool bLegacy)
	{
		if (bLegacy) return LegacyAssetPath(GirlId);
		return FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Anims/Body/%s_%s"), *GirlId, *GirlId, *Suffix);
	}

	ECBJQBodyAnimState DetermineState(bool bPreset, bool bReload, bool bShoot, bool bVictory, bool bOpening, bool bBoss, bool bCombat)
	{
		if (bPreset) return ECBJQBodyAnimState::Preset;
		if (bReload) return ECBJQBodyAnimState::Reload;
		if (bShoot) return ECBJQBodyAnimState::Shoot;
		if (bVictory) return ECBJQBodyAnimState::Victory;
		if (bOpening) return ECBJQBodyAnimState::Opening;
		if (bBoss) return ECBJQBodyAnimState::Boss;
		if (bCombat) return ECBJQBodyAnimState::Combat;
		return ECBJQBodyAnimState::Idle;
	}

	FCBJQBodyAnimDecision Decide(ECBJQBodyAnimState State, int32 SlotIndex, int32 Variant)
	{
		FCBJQBodyAnimDecision D;
		D.State = State;
		switch (State)
		{
		case ECBJQBodyAnimState::Off:
			D.Suffix = TEXT("aim_stand"); D.bLegacy = true; D.bLoop = true; D.bBodyProg = true; break;
		case ECBJQBodyAnimState::Preset:
			D.Suffix = TEXT("aim_stand"); D.bLegacy = true; D.bLoop = true; D.bBodyProg = false; break;
		case ECBJQBodyAnimState::Opening:
			D.Suffix = TEXT("aim_stand"); D.bLegacy = true; D.bLoop = true; D.bBodyProg = true; break;
		case ECBJQBodyAnimState::Idle:
			D.Suffix = ((Variant + SlotIndex) % 2 == 0) ? TEXT("base_idle01") : TEXT("base_idle02");
			D.bLegacy = false; D.bLoop = true; D.bBodyProg = false; break;
		case ECBJQBodyAnimState::Combat:
		case ECBJQBodyAnimState::Boss:
			D.Suffix = TEXT("aim_stand"); D.bLegacy = false; D.bLoop = true; D.bBodyProg = true; break;
		case ECBJQBodyAnimState::Shoot:
			D.Suffix = TEXT("shoot_stand"); D.bLegacy = false; D.bLoop = true; D.bBodyProg = false; break;
		case ECBJQBodyAnimState::Reload:
			D.Suffix = TEXT("reloadstand"); D.bLegacy = false; D.bLoop = true; D.bBodyProg = false; break;
		case ECBJQBodyAnimState::Victory:
			D.Suffix = TEXT("show_victory_stand"); D.bLegacy = false; D.bLoop = true; D.bBodyProg = false; break;
		case ECBJQBodyAnimState::PresetForced:
		case ECBJQBodyAnimState::Forced:
			D.Suffix = TEXT("aim_stand"); D.bLegacy = true; D.bLoop = true; D.bBodyProg = false; break;
		default:
			D.Suffix = TEXT("aim_stand"); D.bLegacy = true; D.bLoop = true; D.bBodyProg = true; break;
		}
		return D;
	}

	bool ResolveForced(const FString& ForceName, FCBJQBodyAnimDecision& OutDecision)
	{
		FString N = ForceName;
		N.TrimStartAndEndInline();
		N.ToLowerInline();
		OutDecision = FCBJQBodyAnimDecision();
		if (N.IsEmpty()) return false;
		static const TCHAR* Allowed[] = {
			TEXT("base_idle01"), TEXT("base_idle02"), TEXT("aim_stand"), TEXT("shoot_stand"), TEXT("reloadstand"),
			TEXT("bunker_shoot_stand_l"), TEXT("bunker_shoot_stand_r"), TEXT("base_run_pose_b_add"),
			TEXT("show_idle01"), TEXT("show_stand01"), TEXT("show_victory_stand"), TEXT("ui_shy01")
		};
		for (const TCHAR* A : Allowed)
		{
			if (N == A)
			{
				OutDecision.Suffix = A; OutDecision.bLegacy = false; OutDecision.bLoop = true; OutDecision.bBodyProg = false;
				return true;
			}
		}
		return false;
	}

	bool IsEnabled()
	{
		BodyAnimParseOnce();
		return BodyAnimCachedEnabled != 0;
	}

	FString GetForcedName()
	{
		BodyAnimParseOnce();
		return BodyAnimCachedForced;
	}
}
