#pragma once

#include "CoreMinimal.h"
#include "CBJQTypes.generated.h"

UENUM(BlueprintType)
enum class ECBJQVerification : uint8
{
	Verified,
	Inferred,
	Placeholder,
	AssumedCppDefault
};

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQProvenance
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString SourceKind = TEXT("verified_table");
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString SourcePath;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString TableRow;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) ECBJQVerification Verification = ECBJQVerification::Verified;
};

UENUM(BlueprintType)
enum class ECBJQResourceKind : uint8
{
	Health,
	CharacterEnergy,
	FightPower,
	NormalEnergy
};

UENUM(BlueprintType)
enum class ECBJQResourceScope : uint8
{
	CharacterSelf,
	TeamShared
};

UENUM(BlueprintType)
enum class ECBJQCDType : uint8
{
	Begin,
	CastSuccess,
	MarkedRunning,
	Unknown
};

UENUM(BlueprintType)
enum class ECBJQSkillSlotKind : uint8
{
	Normal,
	Burst,
	Support
};

CBJQ_API ECBJQCDType ParseCBJQCDType(const FString& RawCDType);
CBJQ_API FString CBJQCDTypeToString(ECBJQCDType Type);

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQSkillCost
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) ECBJQResourceKind ResourceKind = ECBJQResourceKind::NormalEnergy;
	// SkillInfo Value 通常为负（如 -100 表示扣 100）。负值花费=-Value，配置的正数也按正的花费解释。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Value = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bApplyTeam = false;

	float GetSpendAmount() const { return Value < 0.f ? -Value : Value; }
};

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQSkillDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 SkillId = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<double> CDTimes;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) ECBJQCDType CDType = ECBJQCDType::Unknown;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString RawCDType;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillCost SkillCost;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<float> CostValuesByLevel;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 MaxChargeTimes = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bChargeTimeChangeable = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bCanMove = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString TurnType;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString MontagePath;
	// 蒙太奇锁与 CD 分开。bCanMove=true 只用 ShortCastLockDuration，不用 CD 秒数锁移动。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) double MontageLength = 0.0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) double ShortCastLockDuration = 0.25; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite) double DefaultLongCastLockDuration = 1.0; // sandbox_placeholder，缺蒙太奇时长时用
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bIsSupportDataOnly = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString LevelProvenanceNote;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQProvenance Provenance;

	double GetCDDuration(int32 LevelOneBased = 1) const
	{
		if (CDTimes.Num() == 0) return 0.0;
		const int32 Idx = FMath::Clamp(LevelOneBased - 1, 0, CDTimes.Num() - 1);
		return CDTimes[Idx];
	}

	float GetCostValue(int32 LevelOneBased = 1) const
	{
		if (CostValuesByLevel.Num() == 0) return SkillCost.Value;
		const int32 Idx = FMath::Clamp(LevelOneBased - 1, 0, CostValuesByLevel.Num() - 1);
		return CostValuesByLevel[Idx];
	}

	double GetCastLockDuration() const
	{
		if (bCanMove) return FMath::Min(ShortCastLockDuration, 0.35);
		return MontageLength > 0.0 ? MontageLength : DefaultLongCastLockDuration;
	}
};

// 纯值语义运行时状态：ReadyWorldTime 存绝对世界秒，后台槽位无需 Tick 也不会丢 CD。
USTRUCT(BlueprintType)
struct CBJQ_API FCBJQSkillRuntimeState
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Charges = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) double ReadyWorldTime = -1.0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) double LastCastWorldTime = -1.0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) double CastLockEndWorldTime = -1.0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bMarkedRunning = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bAwaitingCastSuccess = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int64 PendingHandle = 0;

	void InitializeFromDef(const FCBJQSkillDef& Def)
	{
		Charges = FMath::Max(1, Def.MaxChargeTimes);
		ReadyWorldTime = -1.0;
		LastCastWorldTime = -1.0;
		CastLockEndWorldTime = -1.0;
		bMarkedRunning = false;
		bAwaitingCastSuccess = false;
		PendingHandle = 0;
	}
};

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQSkillCastResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) bool bSuccess = false;
	UPROPERTY(BlueprintReadOnly) bool bBlockedByMarkedRunning = false;
	UPROPERTY(BlueprintReadOnly) int64 Handle = 0;
	UPROPERTY(BlueprintReadOnly) FString Reason;
};

// 纯函数时钟全部显式传入 Now，不依赖 UWorld，可直接做无世界自动化测试。
namespace CBJQSkillRules
{
	CBJQ_API void Advance(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& State, double Now);
	CBJQ_API bool CanCast(const FCBJQSkillDef& Def, const FCBJQSkillRuntimeState& State, double Now, bool bSandboxIgnoreMarkedRunning, FString& OutReason);
	CBJQ_API void CommitCast(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& State, double Now, int64 Handle, bool bSandboxIgnoreMarkedRunning = false);
	CBJQ_API bool NotifyCastSuccess(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& State, int64 Handle, double Now, FString& OutReason);
	CBJQ_API bool NotifyCastInterrupted(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& State, int64 Handle, double Now, bool bRefundCharge = true, FString* OutReason = nullptr);
	CBJQ_API bool NotifyMarkedRunningFinished(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& State, int64 Handle, double Now, FString& OutReason);
}

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQCastOwnership
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 OperatorSlotIndex = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString CharacterId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 TeamId = 0;
	// 施法时伤害快照；投射物/领域不依赖事后隐藏的 Character Actor 指针。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float DamageSnapshot = 0.f;
};

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQWeaponSpec
{
	GENERATED_BODY()

	// 以下数值全是沙盒占位，不是原作 FireInterval / ReloadDuration / 弹匣容量。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FireInterval = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float ReloadDuration = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 MagazineSize = 24;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Damage = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Range = 10000.f;
	// 散布/后坐：当前默认值是 sandbox_placeholder，来源表未导出完整曲线，不冒充原作。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float ShotSpreadDeg = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float RecoilPitchPerShot = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString placeholder_provenance = TEXT("sandbox_placeholder");
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQProvenance Provenance;

	bool ApplyOverrideJson(const FString& JsonText, FString& OutError);
};

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQOperativePersistentState
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString CharacterId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 SlotIndex = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float HP = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float MaxHP = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FightPower = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float MaxFightPower = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float NormalEnergy = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float MaxNormalEnergy = 100.f; // sandbox_placeholder，关联 NormalEnergyMax 未证
	UPROPERTY(EditAnywhere, BlueprintReadWrite) ECBJQResourceScope HealthScope = ECBJQResourceScope::CharacterSelf; // 设计默认，待实例确认
	UPROPERTY(EditAnywhere, BlueprintReadWrite) ECBJQResourceScope FightPowerScope = ECBJQResourceScope::CharacterSelf;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) ECBJQResourceScope NormalEnergyScope = ECBJQResourceScope::CharacterSelf;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString FightPowerScopeProvenance = TEXT("unverified_cpp_default_assumed_self");
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString NormalEnergyScopeProvenance = TEXT("unverified_cpp_default_assumed_self");
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillDef NormalSkill;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillDef BurstSkill;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillDef SupportSkill;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillRuntimeState NormalRuntime;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillRuntimeState BurstRuntime;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillRuntimeState SupportRuntime;
	// Unit (形态) + outfit (时装) state resolved from r.CBJQ.Unit / r.CBJQ.Skin; drives HUD name/icons/portrait and skills.
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString UnitId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString UnitName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString OutfitId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString OutfitName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString IconEPath;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString IconQPath;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString PortraitPath;
};

USTRUCT(BlueprintType)
struct CBJQ_API FCBJQOperativeRuntimeConfig
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString CharacterId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 SlotIndex = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float InitialHP = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float MaxHP = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float InitialFightPower = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float InitialNormalEnergy = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillDef NormalSkill;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillDef BurstSkill;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FCBJQSkillDef SupportSkill;
};

// 无 UObject/世界依赖的队伍核心，Subsystem 只做委托和 Actor 表现。
USTRUCT(BlueprintType)
struct CBJQ_API FCBJQTeamStateCore
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FCBJQOperativePersistentState> Slots;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 ActiveSlot = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SharedCharacterEnergy = 0.f; // CharacterEnergy 固定 TeamShared，默认0，上限100
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SharedCharacterEnergyMax = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SharedFightPower = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SharedNormalEnergy = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 SwitchCount = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString LastSwitchReason;
	// 原规则未确认：切人是否打断当前技能，默认 false（assumption）。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bSwitchCancelsActiveCast = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bSandboxIgnoreMarkedRunning = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 TeamId = 0;
	// 已发射投射物/领域/技能的归属与伤害快照；切人只改ActiveSlot，绝不改写此数组。
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FCBJQCastOwnership> SpawnedOwnerships;

	/** bIncludeFourthSlot adds girl020 as slot index 3 (default; -CBJQNoFourthSlot disables it). */
	void InitializeDefaultTeam(bool bIncludeFourthSlot = true);
	void InitializeSlots(const TArray<FCBJQOperativeRuntimeConfig>& Configs);
	bool SwitchToSlot(int32 TargetSlot, const FString& Reason, double Now, FString& OutReason);
	float GetResource(int32 SlotIndex, ECBJQResourceKind Kind) const;
	float GetMaxResource(int32 SlotIndex, ECBJQResourceKind Kind) const;
	bool ApplyResourceDelta(int32 SlotIndex, ECBJQResourceKind Kind, float SignedDelta, FString& OutReason);
	// 资源扣除接口：Amount 为正表示扣除数量；TrySpendSkillCost 内部把 -100 转成扣 100。
	bool SpendResource(int32 SlotIndex, ECBJQResourceKind Kind, float Amount, FString& OutReason);
	bool TrySpendSkillCost(int32 SlotIndex, const FCBJQSkillCost& Cost, float SignedCostValue, FString& OutReason);
	FCBJQSkillDef* FindSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind);
	const FCBJQSkillDef* FindSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind) const;
	FCBJQSkillRuntimeState* FindRuntime(int32 SlotIndex, ECBJQSkillSlotKind Kind);
	const FCBJQSkillRuntimeState* FindRuntime(int32 SlotIndex, ECBJQSkillSlotKind Kind) const;
	FCBJQSkillCastResult CastSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind, int32 LevelOneBased, double Now, int64 Handle);
	bool NotifyCastSuccess(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, double Now, FString& OutReason);
	bool NotifyCastInterrupted(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, double Now, bool bRefundCharge, FString& OutReason);
	bool NotifyMarkedRunningFinished(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, double Now, FString& OutReason);
	bool CancelActiveCast(int32 SlotIndex, double Now, FString& OutReason);
	// BackSkill1/2/3 的索引 0/1/2（Z/X/C）与目标槽位 0/1/2 是两个概念，调用方必须显式选择语义。
	bool TryCastBackSkillAtIndex(int32 BackSkillIndex0To2, int32 TargetSlotIndex, double Now, bool bBindSupportRows, FCBJQSkillCastResult& OutResult, FString& OutReason);
	static int32 MapSwitchActionToSlot(const FString& ActionName);

	// 键盘 SupportSkillL/R 原作 PC 键 None 且 bAllowKeyboard=false，原型不提供键盘触发路径。
	static bool IsSupportKeyboardCastAllowed(const FString& ActionName) { return false; }
};

CBJQ_API TArray<FCBJQSkillDef> BuildDefaultCBJQSkillDefs();
/** Loads CBJQ/Config/unit_skills.json (10 units x 3 skills) into a map keyed by skill id string. */
CBJQ_API bool LoadCBJQUnitSkillDefsFromJson(const FString& JsonPath, TMap<FString, FCBJQSkillDef>& OutById, FString& OutError);
CBJQ_API bool LoadCBJQSkillDefsFromJson(const FString& JsonPath, TArray<FCBJQSkillDef>& OutDefs, FString& OutError);
CBJQ_API void MakeDefaultThreeOperatorConfigs(TArray<FCBJQOperativeRuntimeConfig>& OutConfigs, bool bIncludeFourthSlot = false);
/** True unless the process was started with -CBJQNoFourthSlot (falls back to the three base slots). */
CBJQ_API bool CBJQIsFourthSlotEnabled();
