#include "CBJQAnimBlend.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	TAutoConsoleVariable<int32> CVarAnimBlend(
		TEXT("r.CBJQ.AnimBlend"), 1,
		TEXT("CBJQ visual-only face/body animation crossfade (0=off legacy instant switch, 1=on). -CBJQNoAnimBlend disables."),
		ECVF_Default);

	int32 ABCachedEnabled = -1;
	int32 CachedProbeInit = 0;
	float CachedProbeAlpha = -1.f;
}

namespace CBJQAnimBlend
{
	bool IsEnabled()
	{
		if (ABCachedEnabled >= 0) return ABCachedEnabled != 0;
		FString Value;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQAnimBlend="), Value))
		{
			Value.TrimStartAndEndInline();
			ABCachedEnabled = (Value == TEXT("0") || Value.Equals(TEXT("off"), ESearchCase::IgnoreCase) || Value.Equals(TEXT("false"), ESearchCase::IgnoreCase)) ? 0 : 1;
			return ABCachedEnabled != 0;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQNoAnimBlend")))
		{
			ABCachedEnabled = 0;
			return false;
		}
		ABCachedEnabled = 0;
		if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.AnimBlend")))
		{
			ABCachedEnabled = CVar->GetInt() != 0 ? 1 : 0;
		}
		return ABCachedEnabled != 0;
	}

	float GetProbeAlpha()
	{
		if (!CachedProbeInit)
		{
			CachedProbeInit = 1;
			FString Value;
			if (FParse::Value(FCommandLine::Get(), TEXT("CBJQAnimBlendProbe="), Value))
			{
				CachedProbeAlpha = FMath::Clamp(FCString::Atof(*Value), 0.f, 1.f);
			}
		}
		return CachedProbeAlpha;
	}

	float EvaluateAlpha(double Now, double StartTime, float Duration)
	{
		if (Duration <= 0.f) return 1.f;
		const double Elapsed = Now - StartTime;
		return static_cast<float>(FMath::Clamp(Elapsed / Duration, 0.0, 1.0));
	}

	FTransform BlendTransform(const FTransform& From, const FTransform& To, float Alpha)
	{
		const float T = FMath::Clamp(Alpha, 0.f, 1.f);
		FQuat Rot = FQuat::Slerp(From.GetRotation(), To.GetRotation(), T);
		if (Rot.ContainsNaN()) Rot = To.GetRotation();
		Rot.Normalize();
		const FVector Trans = FMath::Lerp(From.GetTranslation(), To.GetTranslation(), T);
		const FVector Scale = FMath::Lerp(From.GetScale3D(), To.GetScale3D(), T);
		return FTransform(Rot, Trans, Scale);
	}

	void BlendPose(TArray<FTransform>& ComponentSpace, const TArray<FTransform>& Snapshot, float Alpha)
	{
		if (ComponentSpace.Num() == 0 || ComponentSpace.Num() != Snapshot.Num()) return;
		const float T = FMath::Clamp(Alpha, 0.f, 1.f);
		if (T <= 0.f)
		{
			ComponentSpace = Snapshot;
			return;
		}
		if (T >= 1.f) return;
		for (int32 i = 0; i < ComponentSpace.Num(); ++i)
		{
			ComponentSpace[i] = BlendTransform(Snapshot[i], ComponentSpace[i], T);
		}
	}
}
