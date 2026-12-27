#pragma once

#include "CoreMinimal.h"

/** Visual-only animation crossfade helper: component-space pose snapshot blend (no AnimBP assets). */
namespace CBJQAnimBlend
{
	constexpr float FaceBlendSeconds = 0.20f; // within 0.15-0.25s
	constexpr float BodyBlendSeconds = 0.20f;

	/** r.CBJQ.AnimBlend (default 1); -CBJQNoAnimBlend or -CBJQAnimBlend=0|off disables (legacy instant switch). */
	bool IsEnabled();

	/** Evidence-only probe: -CBJQAnimBlendProbe=<0..1> freezes an active blend at a fixed alpha; <0 when unset. */
	float GetProbeAlpha();

	/** 0 at start, 1 at/after duration; 1 when duration <= 0. */
	float EvaluateAlpha(double Now, double StartTime, float Duration);

	/** Blend from snapshot (old pose) to current component-space pose (new pose). Alpha=0 -> snapshot, 1 -> current. */
	void BlendPose(TArray<FTransform>& ComponentSpace, const TArray<FTransform>& Snapshot, float Alpha);

	/** Single transform: slerp rotation, lerp translation/scale. */
	FTransform BlendTransform(const FTransform& From, const FTransform& To, float Alpha);
}
