#include "CBJQCharacterLife.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ReferenceSkeleton.h"

DEFINE_LOG_CATEGORY_STATIC(LogCBJQCharacterLife, Log, All);

namespace
{
	TAutoConsoleVariable<int32> CVarCharacterIdle(
		TEXT("r.CBJQ.CharacterIdle"), 1,
		TEXT("CBJQ visual-only operative procedural idle (breathing/sway); 1=on, 0=off."),
		ECVF_Default);
	TAutoConsoleVariable<int32> CVarCharacterBlink(
		TEXT("r.CBJQ.CharacterBlink"), 1,
		TEXT("CBJQ visual-only procedural blink via eyelid bones; 1=on, 0=off."),
		ECVF_Default);

	int32 CachedIdle = -1;
	int32 CachedBlink = -1;
	int32 CachedBlinkHold = -1;
	int32 CachedFrozenTimeInitialized = 0;
	float CachedFrozenTime = 0.f;

	bool ParseFlagOrCVar(const TCHAR* CVarCmd, const TCHAR* NoFlag, int32& Cached, const TCHAR* CVarName)
	{
		if (Cached >= 0) return Cached != 0;
		FString Value;
		if (FParse::Value(FCommandLine::Get(), CVarCmd, Value))
		{
			Cached = (Value == TEXT("0") || Value.Equals(TEXT("false"), ESearchCase::IgnoreCase)) ? 0 : 1;
		}
		else if (FParse::Param(FCommandLine::Get(), NoFlag))
		{
			Cached = 0;
		}
		else
		{
			Cached = 0;
			if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(CVarName))
			{
				Cached = CVar->GetInt() != 0 ? 1 : 0;
			}
		}
		return Cached != 0;
	}

	const FReferenceSkeleton* GetRefSkeleton(const USkeletalMeshComponent* Mesh)
	{
		if (!Mesh) return nullptr;
		if (const USkeletalMesh* Asset = Mesh->GetSkeletalMeshAsset())
		{
			return &Asset->GetRefSkeleton();
		}
		return nullptr;
	}

	bool IsInSubtree(const FReferenceSkeleton& Ref, int32 Node, int32 Root)
	{
		while (Node != INDEX_NONE)
		{
			if (Node == Root) return true;
			Node = Ref.GetParentIndex(Node);
		}
		return false;
	}

	/** Rotate a bone and all of its descendants rigidly around the bone's component-space pivot. */
	void RotateSubtree(TArray<FTransform>& CS, const FReferenceSkeleton& Ref, int32 Root, const FQuat& Delta)
	{
		if (!CS.IsValidIndex(Root) || Delta.SizeSquared() < 1e-12) return;
		const FVector Pivot = CS[Root].GetLocation();
		for (int32 i = 0; i < CS.Num(); ++i)
		{
			if (!IsInSubtree(Ref, i, Root)) continue;
			const FVector Local = CS[i].GetLocation() - Pivot;
			CS[i].SetLocation(Pivot + Delta.RotateVector(Local));
			CS[i].SetRotation((Delta * CS[i].GetRotation()).GetNormalized());
		}
	}

	void RotateBone(TArray<FTransform>& CS, const FReferenceSkeleton& Ref, const TCHAR* BoneName, const FQuat& Delta)
	{
		const int32 Index = Ref.FindBoneIndex(FName(BoneName));
		if (Index != INDEX_NONE) RotateSubtree(CS, Ref, Index, Delta);
	}

	uint32 BlinkHash(int32 SlotIndex, int32 BlinkIndex)
	{
		uint32 X = 0x9E3779B9u * static_cast<uint32>(SlotIndex + 1) ^ 0x85EBCA6Bu * static_cast<uint32>(BlinkIndex + 1);
		X ^= X >> 16;
		X *= 0x7FEB352Du;
		X ^= X >> 15;
		X *= 0x846CA68Bu;
		X ^= X >> 16;
		return X;
	}
}

namespace CBJQCharacterLife
{
	float BlinkInterval(int32 SlotIndex, int32 BlinkIndex)
	{
		const float U = static_cast<float>(BlinkHash(SlotIndex, BlinkIndex) & 0xFFFFu) / 65535.f;
		return BlinkMinInterval + (BlinkMaxInterval - BlinkMinInterval) * U;
	}

	FIdlePose EvaluateIdle(float TimeSeconds, int32 SlotIndex)
	{
		static const float BreathPeriods[3] = { 3.4f, 3.7f, 4.0f };
		static const float SwayPeriods[3] = { 5.6f, 6.0f, 6.4f };
		const int32 Slot = FMath::Clamp(SlotIndex, 0, 2);
		const float Breath = FMath::Sin(2.f * PI * TimeSeconds / BreathPeriods[Slot]);
		const float Sway = FMath::Sin(2.f * PI * TimeSeconds / SwayPeriods[Slot]);
		FIdlePose P;
		P.Breath = Breath;
		P.Sway = Sway;
		P.SpinePitchDeg = Breath * 0.55f;
		P.ChestPitchDeg = Breath * 0.35f;
		P.HeadPitchDeg = Breath * 0.25f + Sway * 0.10f;
		P.HeadYawDeg = Sway * 0.70f;
		P.SwayCm = Sway * 0.65f;
		P.BreathCm = Breath * 0.15f;
		return P;
	}

	FBlinkState EvaluateBlink(float TimeSeconds, int32 SlotIndex)
	{
		const int32 Slot = FMath::Clamp(SlotIndex, 0, 2);
		float Start = BlinkInterval(Slot, 0);
		int32 Index = 0;
		// Advance deterministically to the blink window containing TimeSeconds.
		for (int32 i = 0; i < 10000 && TimeSeconds >= Start + BlinkDuration; ++i)
		{
			Start += BlinkInterval(Slot, i + 1);
			Index = i + 1;
		}
		if (TimeSeconds >= Start && TimeSeconds < Start + BlinkDuration)
		{
			const float Phase = (TimeSeconds - Start) / BlinkDuration;
			const float Close = Phase < 0.5f ? Phase * 2.f : (1.f - Phase) * 2.f;
			FBlinkState S;
			S.Close = FMath::Clamp(Close, 0.f, 1.f);
			S.BlinkStart = Start;
			S.Index = Index;
			return S;
		}
		FBlinkState S;
		S.BlinkStart = Start;
		S.Index = -1;
		return S;
	}

	bool IsIdleEnabled()
	{
		return ParseFlagOrCVar(TEXT("CBJQCharacterIdle="), TEXT("CBJQNoCharacterIdle"), CachedIdle, TEXT("r.CBJQ.CharacterIdle"));
	}

	bool IsBlinkEnabled()
	{
		return ParseFlagOrCVar(TEXT("CBJQCharacterBlink="), TEXT("CBJQNoCharacterBlink"), CachedBlink, TEXT("r.CBJQ.CharacterBlink"));
	}

	bool IsBlinkHoldForDebug()
	{
		if (CachedBlinkHold >= 0) return CachedBlinkHold != 0;
		FString Value;
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQCharacterBlinkHold")))
		{
			CachedBlinkHold = 1;
		}
		else if (FParse::Value(FCommandLine::Get(), TEXT("CBJQCharacterBlinkHold="), Value))
		{
			CachedBlinkHold = (Value == TEXT("0") || Value.Equals(TEXT("false"), ESearchCase::IgnoreCase)) ? 0 : 1;
		}
		else
		{
			CachedBlinkHold = 0;
		}
		return CachedBlinkHold != 0;
	}

	float GetFrozenIdleTime()
	{
		if (!CachedFrozenTimeInitialized)
		{
			CachedFrozenTimeInitialized = 1;
			FString Value;
			if (FParse::Value(FCommandLine::Get(), TEXT("CBJQCharacterIdleTime="), Value))
			{
				CachedFrozenTime = FCString::Atof(*Value);
			}
		}
		return CachedFrozenTime;
	}

	void ApplyToCharacter(USkeletalMeshComponent* BodyMesh, USkeletalMeshComponent* FaceMesh, int32 SlotIndex,
		float TimeSeconds, bool bPresetFrozen, bool bBlinkHold, bool bAllowProceduralBlink, bool bAllowBodyProcedural,
		bool bAllowEyeSaccade, float EyeYawDeg, float EyePitchDeg,
		const FVector& BaseMeshRelLoc, const FVector& RightAxisWorld, const FVector& UpAxisWorld)
	{
		const bool bIdle = bAllowBodyProcedural && IsIdleEnabled();
		FIdlePose Pose;
		if (bIdle)
		{
			Pose = EvaluateIdle(TimeSeconds, SlotIndex);
		}

		if (BodyMesh)
		{
			if (bIdle)
			{
				BodyMesh->SetRelativeLocation(BaseMeshRelLoc + FVector(0.f, Pose.SwayCm, Pose.BreathCm));
				// Never edit a frozen pose repeatedly: close-up pauses the body animation at 0.8s,
				// so accumulating offsets on a non-evaluated editable buffer would drift.
				if (!BodyMesh->bPauseAnims)
				if (const FReferenceSkeleton* Ref = GetRefSkeleton(BodyMesh))
				{
					// Animation evaluation/finalization already ran in this component's tick (tick prerequisite).
					// Edit the finalized read buffer in place and refresh socket children (FaceMesh/WeaponMesh).
					TArray<FTransform>& CS = const_cast<TArray<FTransform>&>(BodyMesh->GetComponentSpaceTransforms());
					if (CS.Num() > 0)
					{
						const FTransform& CT = BodyMesh->GetComponentTransform();
						const FVector RightCS = CT.InverseTransformVectorNoScale(RightAxisWorld).GetSafeNormal();
						const FVector UpCS = CT.InverseTransformVectorNoScale(UpAxisWorld).GetSafeNormal();
						if (!RightCS.IsNearlyZero() && !UpCS.IsNearlyZero())
						{
							RotateBone(CS, *Ref, TEXT("Bip001-Spine2"), FQuat(RightCS, FMath::DegreesToRadians(Pose.SpinePitchDeg)));
							RotateBone(CS, *Ref, TEXT("Bip001-Spine3"), FQuat(RightCS, FMath::DegreesToRadians(Pose.ChestPitchDeg)));
							RotateBone(CS, *Ref, TEXT("Bip001-Neck"), FQuat(RightCS, FMath::DegreesToRadians(Pose.HeadPitchDeg * 0.35f)));
							const FQuat HeadDelta = FQuat(UpCS, FMath::DegreesToRadians(Pose.HeadYawDeg))
								* FQuat(RightCS, FMath::DegreesToRadians(Pose.HeadPitchDeg));
							RotateBone(CS, *Ref, TEXT("Bip001-Head"), HeadDelta);
							BodyMesh->UpdateChildTransforms(EUpdateTransformFlags::OnlyUpdateIfUsingSocket);
						}
					}
				}
			}
			else
			{
				BodyMesh->SetRelativeLocation(BaseMeshRelLoc);
			}
		}

		const bool bBlink = bAllowProceduralBlink && IsBlinkEnabled();
		const bool bSaccade = bAllowEyeSaccade && (FMath::Abs(EyeYawDeg) > 1e-4f || FMath::Abs(EyePitchDeg) > 1e-4f);
		if (FaceMesh && (bBlink || bBlinkHold || bSaccade))
		{
			float Close = 0.f;
			if (bBlinkHold)
			{
				Close = 1.f;
			}
			else if (bBlink && !bPresetFrozen)
			{
				Close = EvaluateBlink(TimeSeconds, SlotIndex).Close;
			}
			if (const FReferenceSkeleton* FRef = GetRefSkeleton(FaceMesh))
			{
				TArray<FTransform>& FCS = const_cast<TArray<FTransform>&>(FaceMesh->GetComponentSpaceTransforms());
				if (FCS.Num() > 0)
				{
					bool bModified = false;
					if (Close > 0.f)
					{
						const FVector LidAxisCS = FaceMesh->GetComponentTransform().InverseTransformVectorNoScale(RightAxisWorld).GetSafeNormal();
						if (!LidAxisCS.IsNearlyZero())
						{
							const float AngleDeg = Close * 42.f;
							for (int32 i = 0; i < FRef->GetRawBoneNum(); ++i)
							{
								const FString Name = FRef->GetBoneName(i).ToString();
								// girl001/002/007 use upperLidMain*/lowerLidMain*; girl020 (Bone_face020) uses Eye_uppereyelid*/Eye_lowereyelid*.
								if (Name.StartsWith(TEXT("upperLidMain")) || Name.StartsWith(TEXT("Eye_uppereyelid")))
								{
									RotateSubtree(FCS, *FRef, i, FQuat(LidAxisCS, FMath::DegreesToRadians(-AngleDeg)));
									bModified = true;
								}
								else if (Name.StartsWith(TEXT("lowerLidMain")) || Name.StartsWith(TEXT("Eye_lowereyelid")))
								{
									RotateSubtree(FCS, *FRef, i, FQuat(LidAxisCS, FMath::DegreesToRadians(AngleDeg)));
									bModified = true;
								}
							}
						}
					}
					if (bSaccade)
					{
						const FTransform& CT = FaceMesh->GetComponentTransform();
						const FVector RightCS = CT.InverseTransformVectorNoScale(RightAxisWorld).GetSafeNormal();
						const FVector UpCS = CT.InverseTransformVectorNoScale(UpAxisWorld).GetSafeNormal();
						if (!RightCS.IsNearlyZero() && !UpCS.IsNearlyZero())
						{
							// Conjugate gaze: both EyeJoint subtrees get the same yaw/pitch delta; iris/pupil follow as children.
							const FQuat Delta = FQuat(UpCS, FMath::DegreesToRadians(EyeYawDeg))
								* FQuat(RightCS, FMath::DegreesToRadians(EyePitchDeg));
							RotateBone(FCS, *FRef, TEXT("EyeJoint_L"), Delta);
							RotateBone(FCS, *FRef, TEXT("EyeJoint_R"), Delta);
							bModified = true;
						}
					}
					if (bModified) FaceMesh->MarkRenderDynamicDataDirty();
				}
			}
		}
	}
}
