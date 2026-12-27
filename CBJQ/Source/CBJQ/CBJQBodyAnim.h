#pragma once

#include "CoreMinimal.h"

/** Visual-only body animation states. */
enum class ECBJQBodyAnimState : uint8
{
	Off,
	Preset,
	PresetForced,
	Opening,
	Idle,
	Combat,
	Boss,
	Shoot,
	Reload,
	Victory,
	Forced
};

struct FCBJQBodyAnimDecision
{
	ECBJQBodyAnimState State = ECBJQBodyAnimState::Off;
	FString Suffix;      // asset suffix (base_idle01, aim_stand, ...)
	bool bLegacy = false; // old aim_stand path under Library/Operators
	bool bLoop = true;
	bool bBodyProg = true; // allow CBJQCharacterLife procedural body breathing/sway
};

namespace CBJQBodyAnim
{
	const TCHAR* StateName(ECBJQBodyAnimState State);
	FString LegacyAssetPath(const FString& GirlId);
	FString BodyAssetPath(const FString& GirlId, const FString& Suffix, bool bLegacy);

	/** Priority: preset > reload > shoot > victory > opening > boss > combat > idle. */
	ECBJQBodyAnimState DetermineState(bool bPreset, bool bReload, bool bShoot, bool bVictory, bool bOpening, bool bBoss, bool bCombat);

	/** Pure state/variant → clip + loop + bodyProg mapping. Variant selects base_idle01/02. */
	FCBJQBodyAnimDecision Decide(ECBJQBodyAnimState State, int32 SlotIndex, int32 Variant);

	/** Parse -CBJQBodyAnim=<name> into a decision; false if unknown. */
	bool ResolveForced(const FString& ForceName, FCBJQBodyAnimDecision& OutDecision);

	bool IsEnabled();
	FString GetForcedName();
}
