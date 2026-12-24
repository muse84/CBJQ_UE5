#include "CBJQTypes.h"

#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

ECBJQCDType ParseCBJQCDType(const FString& RawCDType)
{
	FString S = RawCDType.TrimStartAndEnd();
	if (S.Contains(TEXT("::"))) S = S.RightChop(S.Find(TEXT("::")) + 2);
	// 大小写不敏感映射；未支持的 End 等类型安全落到 Unknown，拒绝盲放并给原因。
	if (S.Equals(TEXT("Begin"), ESearchCase::IgnoreCase)) return ECBJQCDType::Begin;
	if (S.Equals(TEXT("CastSuccess"), ESearchCase::IgnoreCase)) return ECBJQCDType::CastSuccess;
	if (S.Equals(TEXT("MarkedRunning"), ESearchCase::IgnoreCase)) return ECBJQCDType::MarkedRunning;
	return ECBJQCDType::Unknown;
}

FString CBJQCDTypeToString(ECBJQCDType Type)
{
	switch (Type)
	{
	case ECBJQCDType::Begin: return TEXT("Begin");
	case ECBJQCDType::CastSuccess: return TEXT("CastSuccess");
	case ECBJQCDType::MarkedRunning: return TEXT("MarkedRunning");
	default: return TEXT("Unknown");
	}
}

namespace CBJQSkillRules
{
	static void StartCooldown(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& S, double Now, int32 LevelOneBased = 1)
	{
		const double Duration = Def.GetCDDuration(LevelOneBased);
		S.ReadyWorldTime = Duration > 0.0 ? Now + Duration : -1.0;
		if (Def.MaxChargeTimes <= 1) S.Charges = 1;
	}

	void Advance(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& S, double Now)
	{
		if (S.bMarkedRunning || S.bAwaitingCastSuccess) return;
		if (Def.MaxChargeTimes <= 1)
		{
			if (S.ReadyWorldTime >= 0.0 && Now >= S.ReadyWorldTime) S.ReadyWorldTime = -1.0;
			return;
		}
		const double CD = Def.GetCDDuration(1);
		if (CD <= 0.0)
		{
			S.Charges = FMath::Max(S.Charges, Def.MaxChargeTimes);
			S.ReadyWorldTime = -1.0;
			return;
		}
		if (S.Charges < Def.MaxChargeTimes && S.ReadyWorldTime < 0.0) S.ReadyWorldTime = Now + CD;
		while (S.Charges < Def.MaxChargeTimes && S.ReadyWorldTime >= 0.0 && Now + KINDA_SMALL_NUMBER >= S.ReadyWorldTime)
		{
			++S.Charges;
			if (S.Charges < Def.MaxChargeTimes) S.ReadyWorldTime += CD;
			else S.ReadyWorldTime = -1.0;
		}
	}

	bool CanCast(const FCBJQSkillDef& Def, const FCBJQSkillRuntimeState& S, double Now, bool bSandboxIgnoreMarkedRunning, FString& OutReason)
	{
		if (Def.CDType == ECBJQCDType::Unknown)
		{
			OutReason = FString::Printf(TEXT("未知/未支持的CDType(%s)，默认禁止盲放"), *Def.RawCDType);
			return false;
		}
		if (S.bMarkedRunning && !bSandboxIgnoreMarkedRunning)
		{
			OutReason = TEXT("MarkedRunning标记运行中，未收到NotifyMarkedRunningFinished（CDTimes数值不作为CD秒数）");
			return false;
		}
		if (S.bAwaitingCastSuccess)
		{
			OutReason = TEXT("施放中：等待CastSuccess通知");
			return false;
		}
		if (Now < S.CastLockEndWorldTime)
		{
			OutReason = FString::Printf(TEXT("施放动作短锁中，剩余%.2f秒（与CD分开）"), S.CastLockEndWorldTime - Now);
			return false;
		}
		if (Def.MaxChargeTimes <= 1)
		{
			if (S.ReadyWorldTime > Now)
			{
				OutReason = FString::Printf(TEXT("冷却中，剩余%.2f秒"), S.ReadyWorldTime - Now);
				return false;
			}
		}
		else if (S.Charges <= 0)
		{
			OutReason = TEXT("充能不足：Charges=0");
			return false;
		}
		return true;
	}

	void CommitCast(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& S, double Now, int64 Handle, bool bSandboxIgnoreMarkedRunning)
	{
		const bool bWasFull = S.Charges >= Def.MaxChargeTimes;
		if (Def.MaxChargeTimes > 1) S.Charges = FMath::Max(0, S.Charges - 1);
		else S.Charges = 0;
		S.LastCastWorldTime = Now;
		S.PendingHandle = Handle;
		S.CastLockEndWorldTime = Now + Def.GetCastLockDuration();

		if (Def.CDType == ECBJQCDType::Begin)
		{
			if (Def.MaxChargeTimes <= 1) StartCooldown(Def, S, Now);
			else if (bWasFull || S.ReadyWorldTime < 0.0) S.ReadyWorldTime = Now + Def.GetCDDuration(1);
		}
		else if (Def.CDType == ECBJQCDType::CastSuccess)
		{
			S.bAwaitingCastSuccess = true;
			if (Def.MaxChargeTimes <= 1) S.ReadyWorldTime = -1.0;
		}
		else if (Def.CDType == ECBJQCDType::MarkedRunning)
		{
			// 100 是表内 CDTimes 字段值，但在 MarkedRunning 下绝不拿 100 秒计时；先进入标记态。
			S.bMarkedRunning = true;
			S.ReadyWorldTime = -1.0;
		}
	}

	bool NotifyCastSuccess(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& S, int64 Handle, double Now, FString& OutReason)
	{
		if (!S.bAwaitingCastSuccess || S.PendingHandle != Handle)
		{
			OutReason = TEXT("CastSuccess通知句柄不匹配或无待确认施放");
			return false;
		}
		S.bAwaitingCastSuccess = false;
		if (Def.MaxChargeTimes <= 1) StartCooldown(Def, S, Now);
		else if (S.Charges < Def.MaxChargeTimes && S.ReadyWorldTime < 0.0) S.ReadyWorldTime = Now + Def.GetCDDuration(1);
		OutReason = TEXT("CastSuccess已确认，CD从此刻开始");
		return true;
	}

	bool NotifyCastInterrupted(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& S, int64 Handle, double Now, bool bRefundCharge, FString* OutReason)
	{
		if (!S.bAwaitingCastSuccess || S.PendingHandle != Handle)
		{
			if (OutReason) *OutReason = TEXT("无匹配的CastSuccess待确认施放，取消未记为成功");
			return false;
		}
		S.bAwaitingCastSuccess = false;
		S.CastLockEndWorldTime = FMath::Min(S.CastLockEndWorldTime, Now);
		// 默认取消不当施放成功、不进入CastSuccess正式CD；已耗能量由上层策略决定是否退（默认不退）。
		if (bRefundCharge || Def.MaxChargeTimes <= 1) S.Charges = FMath::Min(Def.MaxChargeTimes, S.Charges + 1);
		if (S.Charges >= Def.MaxChargeTimes || Def.MaxChargeTimes <= 1) S.ReadyWorldTime = -1.0;
		if (OutReason) *OutReason = TEXT("施放已取消，未记CastSuccess正式CD");
		return true;
	}

	bool NotifyMarkedRunningFinished(const FCBJQSkillDef& Def, FCBJQSkillRuntimeState& S, int64 Handle, double Now, FString& OutReason)
	{
		if (!S.bMarkedRunning || (Handle != 0 && S.PendingHandle != Handle))
		{
			OutReason = TEXT("无匹配的MarkedRunning状态或句柄不一致");
			return false;
		}
		S.bMarkedRunning = false;
		S.CastLockEndWorldTime = FMath::Min(S.CastLockEndWorldTime, Now);
		// 标记状态结束后才按表 CDTimes 开始冷却（对1001301表值100也只在此时才用于CD）。
		StartCooldown(Def, S, Now);
		OutReason = TEXT("MarkedRunning已结束，CD从通知时刻开始");
		return true;
	}
}

bool FCBJQWeaponSpec::ApplyOverrideJson(const FString& JsonText, FString& OutError)
{
	TSharedPtr<FJsonObject> Obj;
	TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, Obj) || !Obj.IsValid())
	{
		OutError = TEXT("WeaponSpec JSON解析失败");
		return false;
	}
	// 导入外部实测/配置后清除 sandbox_placeholder 标记。
	double V = 0.0;
	if (Obj->TryGetNumberField(TEXT("FireInterval"), V) && V > 0.0) FireInterval = (float)V;
	if (Obj->TryGetNumberField(TEXT("ReloadDuration"), V) && V > 0.0) ReloadDuration = (float)V;
	if (Obj->TryGetNumberField(TEXT("MagazineSize"), V) && V >= 1.0) MagazineSize = (int32)V;
	if (Obj->TryGetNumberField(TEXT("Damage"), V) && V >= 0.0) Damage = (float)V;
	FString Prov;
	if (Obj->TryGetStringField(TEXT("provenance"), Prov) && !Prov.IsEmpty())
	{
		placeholder_provenance = Prov;
		Provenance.SourceKind = Prov;
		Provenance.Verification = ECBJQVerification::Verified;
	}
	else
	{
		placeholder_provenance = TEXT("external_override_verified_values");
	}
	return true;
}
