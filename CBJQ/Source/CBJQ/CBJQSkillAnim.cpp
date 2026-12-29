#include "CBJQSkillAnim.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/Package.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimCompositeBase.h"
#include "Animation/AnimSequence.h"

namespace
{
	TAutoConsoleVariable<int32> CVarSkillAnim(
		TEXT("r.CBJQ.SkillAnim"), 1,
		TEXT("CBJQ skill AnimMontage playback on skill cast (0=off, 1=on). -CBJQNoSkillAnim disables; -CBJQPresetSkill=<Normal|Burst|Support> -CBJQPresetSkillTime=<t> freeze skill pose in preset shot mode."),
		ECVF_Default);

	int32 SkillAnimCachedEnabled = -1;
	FString SkillAnimCachedPresetRole;
	float SkillAnimCachedPresetTime = -1.f;

	void SkillAnimParseOnce()
	{
		if (SkillAnimCachedEnabled >= 0) return;
		FString Value;
		const bool bHasValue = FParse::Value(FCommandLine::Get(), TEXT("CBJQSkillAnim="), Value);
		if (bHasValue) Value.TrimStartAndEndInline();
		bool bEnabled = true;
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQNoSkillAnim"))
			|| (bHasValue && (Value == TEXT("0") || Value.Equals(TEXT("off"), ESearchCase::IgnoreCase) || Value.Equals(TEXT("none"), ESearchCase::IgnoreCase))))
		{
			bEnabled = false;
		}
		else if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.SkillAnim")))
		{
			bEnabled = CVar->GetInt() != 0;
		}
		SkillAnimCachedEnabled = bEnabled ? 1 : 0;

		FString Role;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQPresetSkill="), Role))
		{
			Role.TrimStartAndEndInline();
			if (Role.Equals(TEXT("normal"), ESearchCase::IgnoreCase)) Role = TEXT("Normal");
			else if (Role.Equals(TEXT("burst"), ESearchCase::IgnoreCase)) Role = TEXT("Burst");
			else if (Role.Equals(TEXT("support"), ESearchCase::IgnoreCase)) Role = TEXT("Support");
			else Role.Reset();
		}
		SkillAnimCachedPresetRole = Role;
		float T = 0.f;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQPresetSkillTime="), T))
		{
			SkillAnimCachedPresetTime = T;
		}
		else
		{
			SkillAnimCachedPresetTime = 0.f;
		}
	}
}

namespace CBJQSkillAnim
{
	FCBJQBoneCompareResult CompareBones(const TArray<FName>& MeshBones, const TArray<FName>& AnimBones)
	{
		FCBJQBoneCompareResult R;
		R.MeshTotal = MeshBones.Num();
		R.AnimTotal = AnimBones.Num();
		TSet<FName> AnimSet;
		AnimSet.Reserve(AnimBones.Num());
		for (const FName& N : AnimBones) AnimSet.Add(N);
		for (const FName& N : MeshBones)
		{
			if (AnimSet.Contains(N)) ++R.Matched;
		}
		bool bOrder = R.MeshTotal == R.AnimTotal;
		if (bOrder)
		{
			for (int32 i = 0; i < MeshBones.Num(); ++i)
			{
				if (MeshBones[i] != AnimBones[i]) { bOrder = false; break; }
			}
		}
		R.bSameOrder = bOrder;
		R.bSameSet = (R.MeshTotal == R.AnimTotal) && (R.Matched == R.MeshTotal);
		return R;
	}

	const TCHAR* RoleName(ECBJQSkillSlotKind Kind)
	{
		switch (Kind)
		{
		case ECBJQSkillSlotKind::Normal: return TEXT("Normal");
		case ECBJQSkillSlotKind::Burst: return TEXT("Burst");
		case ECBJQSkillSlotKind::Support: return TEXT("Support");
		default: return TEXT("Normal");
		}
	}

	FString GirlFolder(const FString& UnitId)
	{
		FString U = UnitId;
		U.TrimStartAndEndInline();
		if (U.IsEmpty()) return FString();
		// unit ids are girl001/girl001a/girl001b/girl002/girl002a/b/girl007/girl007a/girl020/girl020a
		if (U.Len() >= 7 && U.StartsWith(TEXT("girl"), ESearchCase::IgnoreCase))
		{
			return U.Left(7).ToLower();
		}
		return U.ToLower();
	}

	FString MontageAssetPath(const FString& UnitId, ECBJQSkillSlotKind Kind)
	{
		FString U = UnitId;
		U.TrimStartAndEndInline();
		const FString Girl = GirlFolder(U);
		if (Girl.IsEmpty()) return FString();
		return FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Montages/AM_%s_%s"), *Girl, *U, RoleName(Kind));
	}

	FString SequenceAssetPath(const FString& UnitId, ECBJQSkillSlotKind Kind, const FString& Src)
	{
		FString U = UnitId;
		U.TrimStartAndEndInline();
		const FString Girl = GirlFolder(U);
		if (Girl.IsEmpty() || Src.IsEmpty()) return FString();
		return FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Anims/Skill/%s_%s_%s"), *Girl, *U, RoleName(Kind), *Src);
	}

	bool ShouldTurnToSkillAim(const FString& TurnType)
	{
		return TurnType.Contains(TEXT("FaceToSkillAim")) || TurnType.Contains(TEXT("FaceToAim"));
	}

	FCBJQSkillAnimDecision Decide(const FString& UnitId, ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def, bool bAnimEnabled, bool bMontageExists)
	{
		FCBJQSkillAnimDecision D;
		D.UnitId = UnitId;
		D.RoleName = RoleName(Kind);
		D.bLockMove = !Def.bCanMove;
		D.bFaceToSkillAim = ShouldTurnToSkillAim(Def.TurnType);
		if (bAnimEnabled && bMontageExists)
		{
			D.MontagePath = MontageAssetPath(UnitId, Kind);
			D.bPlay = !D.MontagePath.IsEmpty();
		}
		return D;
	}

	bool ShouldInterruptOnEvent(bool bHit, bool bSlotSwitch, bool bDeath, bool bMontageFinished)
	{
		return bHit || bSlotSwitch || bDeath || bMontageFinished;
	}

	float StepYawTowardSkill(float CurrentYaw, float TargetYaw, float DeltaSeconds, float SpeedDegPerSec)
	{
		if (DeltaSeconds <= 0.f) return CurrentYaw;
		return FMath::FixedTurn(CurrentYaw, TargetYaw, SpeedDegPerSec * DeltaSeconds);
	}

	float ComputeVfxTriggerTime(bool bMultiSegment, float LastSegmentStart, float EffectiveLength)
	{
		const float Len = FMath::Max(0.f, EffectiveLength);
		const float Raw = bMultiSegment ? LastSegmentStart : Len * 0.5f;
		const float Lo = 0.05f;
		const float Hi = FMath::Max(Lo, Len - 0.05f);
		return FMath::Clamp(Raw, Lo, Hi);
	}

	bool IsEnabled()
	{
		SkillAnimParseOnce();
		return SkillAnimCachedEnabled > 0;
	}

	FString GetPresetSkillRole()
	{
		SkillAnimParseOnce();
		return SkillAnimCachedPresetRole;
	}

	float GetPresetSkillTime()
	{
		SkillAnimParseOnce();
		return SkillAnimCachedPresetTime < 0.f ? 0.f : SkillAnimCachedPresetTime;
	}
}

bool UCBJQSkillAnimRepairLibrary::LinkMeshSkeleton(USkeletalMesh* Mesh, USkeleton* Skeleton)
{
	if (!Mesh || !Skeleton) return false;
	Mesh->Modify();
	Mesh->SetSkeleton(Skeleton);
	Mesh->MarkPackageDirty();
	return Mesh->GetSkeleton() == Skeleton;
}

bool UCBJQSkillAnimRepairLibrary::SetMontageSegments(UAnimMontage* Montage, const TArray<UAnimSequence*>& Sequences, float RateScale)
{
	if (!Montage || Sequences.Num() == 0) return false;
	Montage->Modify();
	if (Montage->SlotAnimTracks.Num() == 0)
	{
		FSlotAnimationTrack Track;
		Track.SlotName = FName(TEXT("DefaultSlot"));
		Montage->SlotAnimTracks.Add(Track);
	}
	FAnimTrack& Track = Montage->SlotAnimTracks[0].AnimTrack;
	Track.AnimSegments.Reset();
	float Running = 0.f;
	for (UAnimSequence* Seq : Sequences)
	{
		if (!Seq) continue;
		FAnimSegment Seg;
		Seg.SetAnimReference(Seq, true);
		Seg.AnimPlayRate = 1.f;
		Seg.LoopingCount = 1;
		Seg.StartPos = Running;
		Running += Seg.GetLength();
		Track.AnimSegments.Add(Seg);
	}
	Montage->RateScale = RateScale > 0.f ? RateScale : 1.f;
	Montage->SetCompositeLength(Running);
	Montage->MarkPackageDirty();
	return Track.AnimSegments.Num() > 0;
}
