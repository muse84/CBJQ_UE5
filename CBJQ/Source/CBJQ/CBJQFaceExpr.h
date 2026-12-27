#pragma once

#include "CoreMinimal.h"

/** Face expression state ids (visual-only; no gameplay rules). */
enum class ECBJQFaceExprState : uint8
{
	Off,
	Preset,
	PresetForced,
	Opening,
	Idle,
	IdleLight,
	Combat,
	Boss,
	Hit,
	Victory,
	Forced
};

struct FCBJQFaceExprDecision
{
	ECBJQFaceExprState State = ECBJQFaceExprState::Off;
	FString Suffix;      // "rest_idle01" (dlg asset) or "a_stand01" (legacy asset)
	bool bLegacy = true; // a_stand01 lives in the old Animations/Face path
	bool bLoop = true;
	bool bBlinkProg = true; // procedural blink allowed on top of this clip
	bool bOneShot = false;
};

namespace CBJQFaceExpr
{
	const TCHAR* StateName(ECBJQFaceExprState State);
	FString LegacyAssetPath(const FString& GirlId);
	FString ExpressionAssetPath(const FString& GirlId, const FString& Suffix, bool bLegacy);

	/** State priority: preset, hit, victory, opening, boss, combat, light idle, idle. */
	ECBJQFaceExprState DetermineState(bool bPreset, bool bVictory, bool bBoss, bool bCombat, bool bOpening, bool bHit, bool bLightActive);

	/** Pure mapping from state/variant to clip + loop/blink flags. */
	FCBJQFaceExprDecision Decide(ECBJQFaceExprState State, int32 SlotIndex, int32 Variant);

	/** Parse -CBJQFaceExpr=<name> / show0N / a_stand01 into a decision; false if unknown. */
	bool ResolveForced(const FString& ForceName, FCBJQFaceExprDecision& OutDecision);

	bool IsEnabled();
	FString GetForcedName();
}
