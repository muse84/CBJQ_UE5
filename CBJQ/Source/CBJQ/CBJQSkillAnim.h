#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CBJQTypes.h"
#include "CBJQSkillAnim.generated.h"

class USkeletalMesh;
class USkeleton;
class UAnimMontage;
class UAnimSequence;

/** Pure skill-animation decision (visual only; no gameplay values changed). */
struct FCBJQSkillAnimDecision
{
	bool bPlay = false;           // montage asset resolved and animation enabled
	bool bLockMove = false;       // !Def.bCanMove
	bool bFaceToSkillAim = false; // turnType FaceToSkillAim / FaceToAim
	FString UnitId;
	FString RoleName;
	FString MontagePath;          // /Game/.../AM_<unit>_<role>, empty when not playable
};

/** Order-sensitive skeleton bone-list comparison (mesh skeleton vs montage skeleton). */
struct FCBJQBoneCompareResult
{
	bool bSameOrder = false; // same length and every index has the same bone name
	bool bSameSet = false;   // same length and same set of bone names
	int32 Matched = 0;       // mesh bones whose name exists in the anim bone list
	int32 MeshTotal = 0;
	int32 AnimTotal = 0;
};

namespace CBJQSkillAnim
{
	/** Compare mesh skeleton bone names with the animation skeleton bone names (order-sensitive). */
	FCBJQBoneCompareResult CompareBones(const TArray<FName>& MeshBones, const TArray<FName>& AnimBones);

	/** "Normal" / "Burst" / "Support". */
	const TCHAR* RoleName(ECBJQSkillSlotKind Kind);

	/** First "girlNNN" prefix of a unit id (girl001a -> girl001). */
	FString GirlFolder(const FString& UnitId);

	/** /Game/CBJQ/Characters/<girl>/Montages/AM_<unit>_<role> */
	FString MontageAssetPath(const FString& UnitId, ECBJQSkillSlotKind Kind);

	/** /Game/CBJQ/Characters/<girl>/Anims/Skill/<unit>_<role>_<src> */
	FString SequenceAssetPath(const FString& UnitId, ECBJQSkillSlotKind Kind, const FString& Src);

	/** Resolve decision; missing montage or disabled animation -> bPlay=false, empty path (existing timeline fallback). */
	FCBJQSkillAnimDecision Decide(const FString& UnitId, ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def, bool bAnimEnabled, bool bMontageExists);

	/** true for ESkillTurn::FaceToSkillAim (and FaceToAim): face the skill aim direction during the montage. */
	bool ShouldTurnToSkillAim(const FString& TurnType);

	/** Interrupt montage on hit / slot switch / death / montage finished. */
	bool ShouldInterruptOnEvent(bool bHit, bool bSlotSwitch, bool bDeath, bool bMontageFinished);

	/** FixedTurn step toward target yaw (degrees). */
	float StepYawTowardSkill(float CurrentYaw, float TargetYaw, float DeltaSeconds, float SpeedDegPerSec = 540.f);

	/**
	 * Cast VFX trigger time inside the montage (seconds, real playback time):
	 * multi-segment = start of the last segment; single segment = 50% of the length; clamp [0.05, len-0.05].
	 */
	float ComputeVfxTriggerTime(bool bMultiSegment, float LastSegmentStart, float EffectiveLength);

	/** r.CBJQ.SkillAnim (default 1); -CBJQNoSkillAnim or -CBJQSkillAnim=0/off disables. */
	bool IsEnabled();

	/** -CBJQPresetSkill=<Normal|Burst|Support> (empty when not requested). */
	FString GetPresetSkillRole();

	/** -CBJQPresetSkillTime=<t> frozen montage time in seconds (default 0). */
	float GetPresetSkillTime();
}

/** Editor-only repair helper: link an existing USkeleton to an existing USkeletalMesh (no re-import). */
UCLASS()
class CBJQ_API UCBJQSkillAnimRepairLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	UFUNCTION(BlueprintCallable, Category = "CBJQ")
	static bool LinkMeshSkeleton(USkeletalMesh* Mesh, USkeleton* Skeleton);

	/** Rebuild a montage's single DefaultSlot track as back-to-back segments of the given sequences (in order). */
	UFUNCTION(BlueprintCallable, Category = "CBJQ")
	static bool SetMontageSegments(UAnimMontage* Montage, const TArray<UAnimSequence*>& Sequences, float RateScale);
};
