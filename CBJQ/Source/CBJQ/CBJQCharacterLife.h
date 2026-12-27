#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;

/** Pure procedural idle/blink math for the three operatives (visual only, no gameplay state). */
namespace CBJQCharacterLife
{
	struct FIdlePose
	{
		float Breath = 0.f;       // -1..1
		float Sway = 0.f;         // -1..1
		float SpinePitchDeg = 0.f;
		float ChestPitchDeg = 0.f;
		float HeadPitchDeg = 0.f;
		float HeadYawDeg = 0.f;
		float SwayCm = 0.f;
		float BreathCm = 0.f;

		bool IsNearlyZero() const
		{
			return FMath::Abs(Breath) < 1e-5f && FMath::Abs(Sway) < 1e-5f
				&& FMath::Abs(SpinePitchDeg) < 1e-4f && FMath::Abs(ChestPitchDeg) < 1e-4f
				&& FMath::Abs(HeadPitchDeg) < 1e-4f && FMath::Abs(HeadYawDeg) < 1e-4f
				&& FMath::Abs(SwayCm) < 1e-4f && FMath::Abs(BreathCm) < 1e-4f;
		}
	};

	struct FBlinkState
	{
		float Close = 0.f;        // 0 open .. 1 closed
		float BlinkStart = 0.f;
		int32 Index = -1;         // -1 = no active blink

		bool IsClosed() const { return Close > 0.5f; }
	};

	/** Closed-eye duration (seconds); the full blink interval is still 3–6 s between starts. */
	constexpr float BlinkDuration = 0.09f;
	constexpr float BlinkMinInterval = 3.0f;
	constexpr float BlinkMaxInterval = 6.0f;

	/** Deterministic interval between blink starts for a slot/index, in [3, 6) seconds. */
	float BlinkInterval(int32 SlotIndex, int32 BlinkIndex);

	/** Pure idle pose. At TimeSeconds == 0 all three slots return zero so preset before/after match. */
	FIdlePose EvaluateIdle(float TimeSeconds, int32 SlotIndex);

	/** Pure deterministic blink schedule. Returns Close in [0,1] and active blink index. */
	FBlinkState EvaluateBlink(float TimeSeconds, int32 SlotIndex);

	/** Runtime helpers (CVar/command-line switches; default idle+blink on, amplitudes small). */
	bool IsIdleEnabled();
	bool IsBlinkEnabled();
	bool IsBlinkHoldForDebug();
	float GetFrozenIdleTime();

	/**
	 * Apply the idle + blink offsets to the body/face component-space poses. Call after the
	 * skeletal mesh components have evaluated animation this frame (tick prerequisite), then
	 * FinalizeBoneTransform() is called by this helper. Preset mode uses a fixed time and never
	 * applies procedural eyelid closure (except the debug blink-hold flag).
	 */
	void ApplyToCharacter(USkeletalMeshComponent* BodyMesh, USkeletalMeshComponent* FaceMesh, int32 SlotIndex,
		float TimeSeconds, bool bPresetFrozen, bool bBlinkHold, bool bAllowProceduralBlink, bool bAllowBodyProcedural,
		bool bAllowEyeSaccade, float EyeYawDeg, float EyePitchDeg,
		const FVector& BaseMeshRelLoc, const FVector& RightAxisWorld, const FVector& UpAxisWorld);
}
