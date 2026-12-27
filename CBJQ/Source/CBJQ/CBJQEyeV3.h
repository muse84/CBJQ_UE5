#pragma once

#include "CoreMinimal.h"
#include "CBJQFaceExpr.h"

struct FCBJQEyeSaccadeState
{
	float YawDeg = 0.f;
	float PitchDeg = 0.f;
	int32 Index = 0;
	float Interval = 1.f;
};

namespace CBJQEyeV3
{
	constexpr float SaccadeMinInterval = 1.0f;
	constexpr float SaccadeMaxInterval = 4.0f;
	constexpr float SaccadeMaxYawDeg = 1.6f;
	constexpr float SaccadeMaxPitchDeg = 1.2f;

	/** Deterministic interval in [1,4) seconds between micro-saccade targets. */
	float SaccadeInterval(int32 SlotIndex, int32 Index);

	/** Conjugate micro-saccade target at TimeSeconds (first interval and every 3rd interval are zero). */
	FCBJQEyeSaccadeState EvaluateSaccade(float TimeSeconds, int32 SlotIndex);

	/** CVar r.CBJQ.EyeSaccade (default 1) / -CBJQNoEyeSaccade. */
	bool IsSaccadeEnabled();

	/** Suffix-level conflict rule measured by probe_character_eye_v3: rest_idle01 no eye drive; light clips only safe ones. */
	bool IsSuffixAllowedForSaccade(const FString& GirlId, const FString& Suffix);

	/** Full rule: enabled + not preset/forced + only idle/idle-light suffix with no animated eye-bone motion. */
	bool IsSaccadeAllowedForFaceState(ECBJQFaceExprState FaceState, const FString& GirlId, const FString& Suffix, bool bPresetFrozen);
}
