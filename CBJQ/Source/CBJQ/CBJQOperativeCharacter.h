#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "CBJQTypes.h"
#include "CBJQFaceExpr.h"
#include "CBJQBodyAnim.h"
#include "CBJQOperativeCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class UAnimSequence;
class UAnimMontage;

UCLASS()
class CBJQ_API ACBJQOperativeCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ACBJQOperativeCharacter();

	virtual void Tick(float DeltaSeconds) override;
	virtual void PostInitializeComponents() override;
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Camera") TObjectPtr<USpringArmComponent> CameraBoom;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Camera") TObjectPtr<UCameraComponent> CameraComponent;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Visual") TObjectPtr<USkeletalMeshComponent> FaceMesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Visual") TObjectPtr<UStaticMeshComponent> WeaponMesh;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Visual") FString VisualMeshState;

	// 450 来源：安卡 TargetArmLength 已证。FOV 90 是引擎默认/显式配置，不宣称原作已证。
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float TargetArmLengthConfig = 450.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float BaseFOV = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float AimingFOV = 65.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float AimingArmLength = 300.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float AimInterpSpeed = 12.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float BaseMoveSpeed = 600.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float RushMoveSpeed = 900.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float DodgeImpulseSpeed = 1200.f; // 临时冲量实现 sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float DodgeFightPowerCost = 50.f; // 候选证据默认，可配置覆盖

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Weapon") FCBJQWeaponSpec WeaponSpec;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Weapon") bool bDrawDebugBallistics = false; // 开发开关：默认关闭（UE5 调试线 Thickness 是世界单位，厚度 2 会在实机里变成巨型黄色柱）
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Weapon") bool bDrawFallbackCapsule = true;

	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") int32 BoundSlotIndex = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") FString BoundCharacterId;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") int32 AmmoInMagazine = 24;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") FString LastActionMessage;

	// M3: 技能表现/规则时间轴（CastSuccess/MarkedRunning 在时间轴结束才通知）。
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Skill") bool bSkillTimelineActive = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Skill") ECBJQSkillSlotKind ActiveSkillCastKind = ECBJQSkillSlotKind::Normal;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Skill") int64 ActiveSkillCastHandle = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Skill") double SkillTimelineEndWorldTime = -1.0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Skill") double ActiveSkillTimelineDuration = 0.0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Skill") FString ActiveSkillMontagePath;

	// M3: 最近一次开火的命中快照与最小掩体状态。
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Weapon") bool bLastFireHit = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Weapon") int32 LastFireHitSlot = -1;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Weapon") FString LastFireHitCharacterId;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Weapon") TObjectPtr<AActor> LastFireHitActor = nullptr;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Weapon") FVector LastFireHitLocation = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Cover") bool bInCover = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Cover") TObjectPtr<AActor> AttachedCoverActor = nullptr;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Cover") FVector CoverAnchorLocation = FVector::ZeroVector;
	/** Visual-only base mesh offset (after capsule seating); procedural idle adds small offsets on top. */
	FVector BaseMeshRelLocation = FVector::ZeroVector;
	bool bLifePresetLogged = false;
	void UpdateCharacterLife(double Now);
	void UpdateFaceExpression(double Now);
	void UpdateBodyAnimation(double Now);
public:
	/** Hit reaction: active slot plays a short complain/doubt one-shot, then returns to its mission state. */
	void NotifyFaceHit();
	/** House/dorm dialogue override: forces face/body clip suffixes (house_dialogue_* / house_*) until cleared. */
	void SetHouseAnimOverride(const FString& FaceSuffix, const FString& BodySuffix, bool bFaceLoop = true);
	void ClearHouseAnimOverride();

	void BindOperativeSlot(int32 SlotIndex, const FString& CharacterId);
	bool LoadWeaponStatsForCharacter(const FString& CharacterId);
	void SetSlotPresentationActive(bool bActive);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Visual") bool SetOperativeMeshFromSoftPath(const FString& SoftObjectPath);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Visual") bool ApplyOperativeVisuals();
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void FireOnceForTest();
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void FireAtTargetForTest(FVector TargetLocation);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void MoveForwardForTest(float Value);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") bool DebugToggleCover();
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") bool DebugStartReload();
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void DebugSetAiming(bool bAim);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void DebugCastSkill(ECBJQSkillSlotKind Kind);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void DebugCastSkillByName(const FString& KindName);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") FString DebugGetSkillTimelineState() const;
	/** True while a skill AnimMontage is playing on the Body mesh (HUD shot trigger / diagnostics). */
	bool IsSkillAnimActive() const { return bSkillAnimActive; }

	void OverrideWeaponSpec(const FCBJQWeaponSpec& NewSpec);
	bool ImportWeaponOverrideJson(const FString& JsonText, FString& OutError);
	FCBJQCastOwnership MakeCurrentOwnership() const;

protected:
	bool bIsAiming = false;
	bool bIsRushing = false;
	bool bIsReloading = false;
	bool bSkillMoveLockApplied = false;
	double NextFireWorldTime = -1.0;
	double ReloadEndWorldTime = -1.0;
	double SkillMoveLockEndWorldTime = -1.0;

	TMap<FString, TObjectPtr<UAnimSequence>> FaceExprAnimCache;
	ECBJQFaceExprState FaceExprState = ECBJQFaceExprState::Off;
	FString FaceExprAssetPath;
	FString FaceExprSuffix;
	bool bFaceBlinkProg = true;
	bool bFaceExprLogged = false;
	bool bFaceExprInvalidLogged = false;
	double FaceExprHitUntil = 0.0;
	double FaceExprNextLightTime = -1.0;
	double FaceExprLightEnd = -1.0;
	int32 FaceExprLightVariant = -1;
	int32 FaceExprHitSerial = 0;
	FRandomStream FaceExprRng;

	TMap<FString, TObjectPtr<UAnimSequence>> BodyAnimCache;
	ECBJQBodyAnimState BodyAnimState = ECBJQBodyAnimState::Off;
	FString BodyAnimAssetPath;
	/** Outfit/skin variant currently applied by ApplyOperativeVisuals (empty = base; also holds the requested token when its assets are missing). */
	FString AppliedSkinVariant;
	bool bBodyProg = true;
	bool bBodyAnimLogged = false;
	bool bBodyAnimInvalidLogged = false;
	double BodyShootUntil = 0.0;

	bool bHouseAnimOverride = false;
	FString HouseFaceSuffixApplied;
	FString HouseBodySuffixApplied;
	FString HouseFaceAsset;
	FString HouseBodyAsset;
	bool bHouseFaceLoop = true;
	bool bHouseAnimLogged = false;
	bool bEyeSaccadeActive = false;
	bool bEyeSaccadeLogged = false;
	float EyeSaccadeYaw = 0.f;
	float EyeSaccadePitch = 0.f;

	// M6 task1: component-space pose snapshot crossfade (face/body). Snapshot = pose shown at switch; blend toward freshly evaluated pose.
	TArray<FTransform> FaceBlendSnapshot;
	TArray<FTransform> FaceLastPose;
	double FaceBlendStart = 0.0;
	float FaceBlendDuration = 0.f;
	bool bFaceBlendActive = false;
	bool bFaceProbeFromDone = false;
	TArray<FTransform> BodyBlendSnapshot;
	TArray<FTransform> BodyLastPose;
	double BodyBlendStart = 0.0;
	float BodyBlendDuration = 0.f;
	bool bBodyBlendActive = false;
	bool bBodyProbeFromDone = false;
	void ApplyAnimBlends(double Now);

	void MoveForward(float Value);
	void MoveRight(float Value);
	void OnTurn(float Value);
	void OnLookUp(float Value);
	void OnFire();
	void OnAimPressed() { bIsAiming = true; }
	void OnAimReleased() { bIsAiming = false; }
	void OnDodge();
	void OnJumpKey() { Jump(); } // LeftControl=跳跃（原作映射）
	void OnRushPressed() { bIsRushing = true; }
	void OnRushReleased() { bIsRushing = false; }
	void StartReload();
	// Kind: 0=soft glow, 1=spark, 2=smoke puff, 3=energy ring (all textured billboard sprites).
	void SpawnVFXSprite(const FVector& Location, const FLinearColor& Color, float Scale, float Lifespan, int32 Kind);

	void OnSwitchSlot0();
	void OnSwitchSlot1();
	void OnSwitchSlot2();
	void OnSwitchSlot3();
	void OnSkill2Normal();
	void OnSkill3Burst();
	void OnBackSkillKey(int32 BackSkillIndex0To2);
	void OnBackSkill1() { OnBackSkillKey(0); }
	void OnBackSkill2() { OnBackSkillKey(1); }
	void OnBackSkill3() { OnBackSkillKey(2); }
	void OnBackSuperSkill1() { LastActionMessage = TEXT("Alt+1后台大招接口预留：首期未自动绑Support/Burst伤害逻辑"); }
	void OnBackSuperSkill2() { LastActionMessage = TEXT("Alt+2后台大招接口预留"); }
	void OnBackSuperSkill3() { LastActionMessage = TEXT("Alt+3后台大招接口预留"); }
	void OnBunkerInteract();
	void OnSceneInteraction() { LastActionMessage = TEXT("SceneInteraction(F)已绑定，场景交互逻辑待实现"); }
	void OnMapAction() { LastActionMessage = TEXT("Map(G)已绑定"); }
	void OnHideAllUI();
	void OnPauseGame();

	void HandleCastRequest(ECBJQSkillSlotKind Kind);
	bool ToggleCoverInternal();
	void FinishSkillTimeline(double Now);
	void ReportMessage(const FString& Msg);

	// M6 skill AnimMontage playback (visual only; r.CBJQ.SkillAnim / -CBJQNoSkillAnim).
	UPROPERTY() TObjectPtr<UAnimMontage> SkillAnimMontage;
	UPROPERTY() TMap<FString, TObjectPtr<UAnimMontage>> SkillAnimMontageCache;
	bool bSkillAnimActive = false;
	double SkillAnimStartTime = -1.0;
	double SkillAnimDuration = 0.0;
	FString SkillAnimUnitId;
	FString ActiveSkillRole;
	FString ActiveSkillAnimPath;
	FString ActiveSkillAnimSource;
	ECBJQSkillSlotKind SkillAnimKind = ECBJQSkillSlotKind::Normal;
	bool bSkillAnimFaceToSkillAim = false;
	double SeenSkillCastTimes[3] = { -1.0, -1.0, -1.0 };
	TSet<FString> SkillAnimMissingLogged;
	TSet<FString> SkillSkeletonLogged; // variant|role -> skeleton compare logged once
	FString PresetSkillAppliedKey;
	bool bPresetSkillMissingLogged = false;
	bool CheckSkillMontageSkeleton(USkeletalMeshComponent* BodyMesh, UAnimMontage* Montage, const FString& UnitId, const FString& RoleNameStr, const FString& Variant);
	// Montage-timed cast VFX (visual only): each successful cast queues one entry that fires exactly once
	// at its trigger time (a queue so overlapping casts never drop or duplicate a VFX group).
	struct FCBJQPendingSkillVfx
	{
		double StartTime = 0.0;
		float TriggerT = 0.0f;
		float Len = 0.0f;
		ECBJQSkillSlotKind Kind = ECBJQSkillSlotKind::Normal;
		FString UnitId;
		int32 SkillId = 0;
		FString Role;
	};
	TArray<FCBJQPendingSkillVfx> SkillVfxQueue;
	bool ResolveSkillVfxTiming(ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def, const FString& UnitId, float& OutTriggerT, float& OutLen);
	void SpawnCastVfx(ECBJQSkillSlotKind Kind, const FString& UnitId, int32 SkillId, const FString& RoleStr, const TCHAR* Mode, float TriggerT, float Len);
	void StartSkillVfx(double Now, ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def, const FString& UnitId);
	void SyncSkillCastFromTeam(double Now);
	void StartSkillAnim(double Now, ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def);
	void StopSkillAnim(bool bInterrupted);
	UAnimMontage* LoadSkillMontage(const FString& MontagePath);
	bool ApplyPresetSkillDiag(const FString& RoleName, float T, USkeletalMeshComponent* BodyMesh);
};
