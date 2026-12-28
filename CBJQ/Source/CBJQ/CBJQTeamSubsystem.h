#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CBJQTypes.h"
#include "CBJQTeamSubsystem.generated.h"

class ACBJQOperativeCharacter;
class ASkeletalMeshActor;

DECLARE_MULTICAST_DELEGATE_TwoParams(FOnCBJQBackSkillQTE, int32 /*BackSkillIndex0To2*/, int32 /*TargetSlotIndex*/);

UCLASS()
class CBJQ_API UCBJQTeamSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// 纯状态核心可独立拷贝测试；Actor 数组只是表现层绑定。
	UPROPERTY(BlueprintReadOnly) FCBJQTeamStateCore TeamState;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TArray<TObjectPtr<ACBJQOperativeCharacter>> SlotActors;
	// 视觉 Rig：每槽身体 SkeletalMeshActor + 原生挂到 Bip001-Head 的脸 Actor。由 Python/资产层绑定，子系统负责随切人显隐。
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TArray<TObjectPtr<ASkeletalMeshActor>> SlotVisualBodies;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TArray<TObjectPtr<ASkeletalMeshActor>> SlotVisualFaces;

	// 原作未确认切人是否打断技能，默认 false（assumption）。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bSwitchCancelsActiveCast = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bSandboxIgnoreMarkedRunning = false;
	// Support技能行默认只存数据；false 时 Z/X/C 后台键只返回明确原因，不会偷放 Support。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bBindBackSkillKeysToSupportRows = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector BenchParkLocation = FVector(0.f, -800.f, 100.f);

	FOnCBJQBackSkillQTE OnBackSkillQTE;

	UFUNCTION(BlueprintCallable, Category="CBJQ|Team")
	void InitializeDefaultTeam();
	void InitializeSlots(const TArray<FCBJQOperativeRuntimeConfig>& Configs);
	bool ReloadSkillDefinitionsFromContentJson(FString& OutReason);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Team")
	bool SpawnAndBindSlotActors(TSubclassOf<ACBJQOperativeCharacter> ActorClass = nullptr);

	// TargetSlot 为内部槽位索引 0/1/2（对应 Switch_F/One, Switch_B/Two, Switch_C/Three）。
	UFUNCTION(BlueprintCallable, Category="CBJQ|Team")
	bool SwitchToSlot(int32 TargetSlot, FText& OutReason);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Team") bool SwitchToSlotByIndex(int32 TargetSlot);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Team")
	int32 GetActiveSlot() const { return TeamState.ActiveSlot; }
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug")
	FString DebugCastSkill(int32 SlotIndex, const FString& KindName, int32 LevelOneBased = 1);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug")
	void DebugGrantResources(float NormalEnergyAmount, float BurstEnergyAmount);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug")
	float DebugGetResource(int32 SlotIndex, const FString& KindName) const;
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug")
	FString DebugGetSkillState(int32 SlotIndex, const FString& KindName) const;
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug")
	FString DebugGetLastOwnership() const;

	UFUNCTION(BlueprintCallable, Category="CBJQ|Visual")
	bool BindSlotVisualRig(int32 SlotIndex, ASkeletalMeshActor* BodyActor, ASkeletalMeshActor* FaceActor);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Visual")
	ASkeletalMeshActor* GetSlotVisualBody(int32 SlotIndex) const;
	UFUNCTION(BlueprintCallable, Category="CBJQ|Visual")
	ASkeletalMeshActor* GetSlotVisualFace(int32 SlotIndex) const;

	FCBJQOperativePersistentState* GetSlotState(int32 SlotIndex);
	const FCBJQOperativePersistentState* GetSlotState(int32 SlotIndex) const;
	float GetSharedResource(ECBJQResourceKind Kind) const;
	bool SpendResource(ECBJQResourceKind Kind, float Amount, FString& OutReason);
	bool TrySpendSkillCost(int32 SlotIndex, const FCBJQSkillCost& Cost, float SignedCostValue, FString& OutReason);

	FCBJQSkillCastResult TryCastSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind, int32 LevelOneBased = 1);
	bool NotifyCastSuccess(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, FString& OutReason);
	bool NotifyCastInterrupted(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, bool bRefundCharge, FString& OutReason);
	bool NotifyMarkedRunningFinished(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, FString& OutReason);

	// 注意：BackSkillIndex0To2 是 BackSkill1/2/3（Z/X/C）的 0/1/2；TargetSlotIndex 才是角色槽位 0/1/2。
	// 首期只跑状态/CD校验（由 bBindBackSkillKeysToSupportRows 显式允许），QTE切人只发回调不擅切。
	bool TryCastBackSkillByKeyIndex(int32 BackSkillIndex0To2, FString& OutReason);
	bool TryCastBackSkillForSlot(int32 TargetSlotIndex, FString& OutReason);
	bool IsSupportSkillBoundToKeyboard() const { return false; } // SupportSkillL/R 原作 PC None 且 bAllowKeyboard=false

	void RecordCastOwnership(const FCBJQCastOwnership& Ownership) { TeamState.SpawnedOwnerships.Add(Ownership); }
	double GetNow() const;

	/** Resolve unit/outfit + skills + HUD keys for one slot from r.CBJQ.Unit / r.CBJQ.Skin; logs CBJQ_UNIT on change. */
	void RefreshSlotUnit(int32 SlotIndex, bool bForce = false);
	void RefreshAllSlotUnits(bool bForce = false);
	/** Loads CBJQ/Config/unit_skills.json into UnitSkillDefs (idempotent). */
	bool EnsureUnitSkillDefs();

private:
	int64 NextCastHandle = 1000;
	TArray<FVector> PreSwitchLocations;
	TMap<FString, FCBJQSkillDef> UnitSkillDefs;
	bool bUnitSkillDefsLoaded = false;

	void ApplySlotActorPresentation(int32 TargetSlot);
	void ApplyVisualRigPresentation(int32 ActiveSlot);
};
