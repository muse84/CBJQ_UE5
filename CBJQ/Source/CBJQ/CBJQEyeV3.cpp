#include "CBJQEyeV3.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	TAutoConsoleVariable<int32> CVarEyeSaccade(
		TEXT("r.CBJQ.EyeSaccade"), 1,
		TEXT("CBJQ visual-only eye micro-saccade during rest_idle01 (0=off, 1=on). -CBJQNoEyeSaccade disables."),
		ECVF_Default);

	int32 FECachedEnabled = -1;

	uint32 SaccadeHash(int32 SlotIndex, int32 Index)
	{
		uint32 X = 0x9E3779B9u * static_cast<uint32>(SlotIndex + 1) ^ 0x85EBCA6Bu * static_cast<uint32>(Index + 1);
		X ^= X >> 16; X *= 0x7FEB352Du; X ^= X >> 15; X *= 0x846CA68Bu; X ^= X >> 16;
		return X;
	}
}

namespace CBJQEyeV3
{
	float SaccadeInterval(int32 SlotIndex, int32 Index)
	{
		const float U = static_cast<float>(SaccadeHash(SlotIndex, Index) & 0xFFFFu) / 65535.f;
		return SaccadeMinInterval + (SaccadeMaxInterval - SaccadeMinInterval) * U;
	}

	FCBJQEyeSaccadeState EvaluateSaccade(float TimeSeconds, int32 SlotIndex)
	{
		const int32 Slot = FMath::Clamp(SlotIndex, 0, 2);
		float Start = 0.f;
		float Dur = SaccadeInterval(Slot, 0);
		int32 Index = 0;
		for (int32 i = 0; i < 10000 && TimeSeconds >= Start + Dur; ++i)
		{
			Start += Dur;
			Dur = SaccadeInterval(Slot, i + 1);
			Index = i + 1;
		}
		FCBJQEyeSaccadeState S;
		S.Index = Index;
		S.Interval = Dur;
		// First interval and every third interval are neutral (return-to-zero); others are small conjugate targets.
		if (Index == 0 || (Index % 3) == 2)
		{
			S.YawDeg = 0.f;
			S.PitchDeg = 0.f;
		}
		else
		{
			const uint32 H = SaccadeHash(Slot, Index);
			S.YawDeg = (static_cast<int32>(H % 5u) - 2) * 0.8f;   // -1.6 .. +1.6 deg
			S.PitchDeg = (static_cast<int32>((H >> 8) % 3u) - 1) * 0.6f; // -0.6 .. +0.6 deg
		}
		return S;
	}

	bool IsSaccadeEnabled()
	{
		if (FECachedEnabled >= 0) return FECachedEnabled != 0;
		FString Value;
		const bool bHasValue = FParse::Value(FCommandLine::Get(), TEXT("CBJQEyeSaccade="), Value);
		if (bHasValue) Value.TrimStartAndEndInline();
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQNoEyeSaccade"))
			|| (bHasValue && (Value == TEXT("0") || Value.Equals(TEXT("off"), ESearchCase::IgnoreCase))))
		{
			FECachedEnabled = 0;
			return false;
		}
		FECachedEnabled = 0;
		if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.EyeSaccade")))
		{
			FECachedEnabled = CVar->GetInt() != 0 ? 1 : 0;
		}
		return FECachedEnabled != 0;
	}

	bool IsSuffixAllowedForSaccade(const FString& GirlId, const FString& Suffix)
	{
		if (Suffix == TEXT("rest_idle01")) return true;
		if (GirlId.Contains(TEXT("girl001")))
		{
			return Suffix == TEXT("smile01") || Suffix == TEXT("happy01") || Suffix == TEXT("doubt01") || Suffix == TEXT("stand01");
		}
		if (GirlId.Contains(TEXT("girl002")))
		{
			return Suffix == TEXT("happy01");
		}
		// girl007: rest_idle01 only (its light clips drive eye bones up to 13.55 deg).
		return false;
	}

	bool IsSaccadeAllowedForFaceState(ECBJQFaceExprState FaceState, const FString& GirlId, const FString& Suffix, bool bPresetFrozen)
	{
		if (bPresetFrozen || !IsSaccadeEnabled()) return false;
		if (FaceState != ECBJQFaceExprState::Idle && FaceState != ECBJQFaceExprState::IdleLight) return false;
		return IsSuffixAllowedForSaccade(GirlId, Suffix);
	}
}
