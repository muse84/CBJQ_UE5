#include "CBJQTypes.h"
#include <initializer_list>

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

static FCBJQSkillDef MakeSkillDef(int32 Id, const TCHAR* Name, std::initializer_list<double> CDs, const TCHAR* RawCD, ECBJQResourceKind CostKind, std::initializer_list<float> Costs, bool bApplyTeam, int32 MaxCharges, bool bChargeChange, bool bCanMove, const TCHAR* Turn, const TCHAR* Montage, bool bSupport, bool bLevel1Only, double MontageLen = 0.0)
{
	FCBJQSkillDef D;
	D.SkillId = Id;
	D.DisplayName = Name;
	D.CDTimes = TArray<double>(CDs);
	D.RawCDType = RawCD;
	D.CDType = ParseCBJQCDType(RawCD);
	D.SkillCost.ResourceKind = CostKind;
	D.SkillCost.Value = Costs.size() ? *Costs.begin() : 0.f;
	D.SkillCost.bApplyTeam = bApplyTeam;
	D.CostValuesByLevel = TArray<float>(Costs);
	D.MaxChargeTimes = MaxCharges;
	D.bChargeTimeChangeable = bChargeChange;
	D.bCanMove = bCanMove;
	D.TurnType = Turn;
	D.MontagePath = Montage;
	D.MontageLength = MontageLen;
	D.bIsSupportDataOnly = bSupport;
	D.LevelProvenanceNote = bLevel1Only ? TEXT("level1_verified_only") : TEXT("full_table_array");
	D.Provenance.SourceKind = TEXT("SkillInfo.RowMap");
	D.Provenance.SourcePath = TEXT("Game_Content_Blueprints_Ability_SkillInfo.json exports[0].extra.Value");
	D.Provenance.TableRow = FString::FromInt(Id);
	D.Provenance.Verification = ECBJQVerification::Verified;
	return D;
}

TArray<FCBJQSkillDef> BuildDefaultCBJQSkillDefs()
{
	// 9 行均核对自 SkillInfo RowMap；girl002 1002201/1002301 在原JSON中也只有首级数组值 [25]/[30]，标 level1_verified_only。
	// 1007401 原 CDType=ECDType::End（不在首期三种已证计时语义内），映射 Unknown 安全拒绝，绝不拿 25 秒盲放。
	return {
		MakeSkillDef(1001101, TEXT("轮回剃刀"), {4,3.8,3.6,3.4,3.2,3.0}, TEXT("ECDType::CastSuccess"), ECBJQResourceKind::NormalEnergy, {-4,-3.8f,-3.6f,-3.4f,-3.2f,-3.0f}, false, 3, true, true, TEXT("ESkillTurn::FaceToSkillAim"), TEXT("/Game/Blueprints/Character/Hero/girl001/Montage/AM_girl001_skill01.AM_girl001_skill01"), false, false),
		MakeSkillDef(1001301, TEXT("月夜观众生"), {100}, TEXT("ECDType::MarkedRunning"), ECBJQResourceKind::CharacterEnergy, {-100}, true, 1, false, false, TEXT("ESkillTurn::FaceToAim"), TEXT("/Game/Blueprints/Character/Hero/girl001/Montage/AM_girl001_skill03.AM_girl001_skill03"), false, false, 4.2333),
		MakeSkillDef(1001401, TEXT("支援1001401"), {25}, TEXT("ECDType::Begin"), ECBJQResourceKind::NormalEnergy, {-25}, false, 1, false, false, TEXT("ESkillTurn::FaceToSkillAim"), TEXT("/Game/Blueprints/Character/Hero/girl001/Montage/AM_girl001_skill04.AM_girl001_skill04"), true, false),
		MakeSkillDef(1002201, TEXT("渡鸦指令"), {25}, TEXT("ECDType::Begin"), ECBJQResourceKind::NormalEnergy, {-30}, false, 1, false, true, TEXT("ESkillTurn::FaceToAim"), TEXT("/Game/Blueprints/Character/Hero/girl002/Montage/AM_girl002_skill02.AM_girl002_skill02"), false, true),
		MakeSkillDef(1002301, TEXT("于九夜狂风倒悬"), {30}, TEXT("ECDType::MarkedRunning"), ECBJQResourceKind::CharacterEnergy, {-60}, true, 1, false, false, TEXT("ESkillTurn::FaceToAim"), TEXT("/Game/Blueprints/Character/Hero/girl002/Montage/AM_girl002_skill03.AM_girl002_skill03"), false, true),
		MakeSkillDef(1002401, TEXT("永恒之枪"), {30,27,24,22,20}, TEXT("ECDType::Begin"), ECBJQResourceKind::NormalEnergy, {-35}, false, 1, false, false, TEXT("ESkillTurn::FaceToSkillAim"), TEXT("/Game/Blueprints/Character/Hero/girl002/Montage/AM_girl002_skill04.AM_girl002_skill04"), true, false),
		MakeSkillDef(1007201, TEXT("防御心理"), {15}, TEXT("ECDType::CastSuccess"), ECBJQResourceKind::NormalEnergy, {-20}, false, 1, false, true, TEXT("ESkillTurn::FaceToCamera"), TEXT("/Game/Blueprints/Character/Hero/girl007/Montage/AM_girl007_skill02.AM_girl007_skill02"), false, true),
		MakeSkillDef(1007301, TEXT("整齐又空虚的白昼"), {10}, TEXT("ECDType::MarkedRunning"), ECBJQResourceKind::CharacterEnergy, {-80}, true, 1, false, false, TEXT("ESkillTurn::FaceToCamera"), TEXT("/Game/Blueprints/Character/Hero/girl007/Montage/AM_girl007_skill03r.AM_girl007_skill03r"), false, true),
		MakeSkillDef(1007401, TEXT("黑暗蔓延"), {25}, TEXT("ECDType::End"), ECBJQResourceKind::NormalEnergy, {-30}, false, 1, false, false, TEXT("ESkillTurn::None"), TEXT("/Game/Blueprints/Character/Hero/girl007/Montage/AM_girl007_base_dodge_f.AM_girl007_base_dodge_f"), true, false)
	};
}

bool CBJQIsFourthSlotEnabled()
{
	static int32 Cached = -1;
	if (Cached < 0)
	{
		Cached = FParse::Param(FCommandLine::Get(), TEXT("CBJQNoFourthSlot")) ? 0 : 1;
	}
	return Cached != 0;
}

void MakeDefaultThreeOperatorConfigs(TArray<FCBJQOperativeRuntimeConfig>& OutConfigs, bool bIncludeFourthSlot)
{
	OutConfigs.Reset();
	const TArray<FCBJQSkillDef> All = BuildDefaultCBJQSkillDefs();
	const TCHAR* Ids[3] = {TEXT("girl001"), TEXT("girl002"), TEXT("girl007")};
	for (int32 i = 0; i < 3; ++i)
	{
		FCBJQOperativeRuntimeConfig C;
		C.CharacterId = Ids[i];
		C.SlotIndex = i;
		C.NormalSkill = All[i * 3];
		C.BurstSkill = All[i * 3 + 1];
		C.SupportSkill = All[i * 3 + 2]; // 仅存数据，不自动绑键盘
		OutConfigs.Add(C);
	}
	if (bIncludeFourthSlot)
	{
		// 第 4 槽 girl020（卜卜-小天师）：技能来自 SkillInfo RowMap（1020108 / 1020301 / 1020401，经 unit_skills.json 落地）。
		FCBJQOperativeRuntimeConfig C;
		C.CharacterId = TEXT("girl020");
		C.SlotIndex = 3;
		C.NormalSkill = MakeSkillDef(1020108, TEXT("签香三段"), {3.0}, TEXT("ECDType::CastSuccess"), ECBJQResourceKind::NormalEnergy, {0.0f}, false, 1, false, true, TEXT("ESkillTurn::FaceToAim"), TEXT("/Game/Blueprints/Character/Hero/girl020/Montage/AM_girl020_skill01a.AM_girl020_skill01a"), false, false);
		C.BurstSkill = MakeSkillDef(1020301, TEXT("印承三宝"), {0.0}, TEXT("ECDType::Begin"), ECBJQResourceKind::NormalEnergy, {0.0f}, false, 1, false, false, TEXT("ESkillTurn::FaceToAim"), TEXT("/Game/Blueprints/Character/Hero/girl020/Montage/AM_girl020_skill03.AM_girl020_skill03"), false, false, 2.5);
		C.SupportSkill = MakeSkillDef(1020401, TEXT("蓬尺十寸"), {20.0}, TEXT("ECDType::Begin"), ECBJQResourceKind::NormalEnergy, {-20.0f}, false, 1, false, false, TEXT("ESkillTurn::FaceToAim"), TEXT("/Game/Blueprints/Character/Hero/girl020/Montage/AM_girl020_skill04.AM_girl020_skill04"), true, false);
		FCBJQSkillDef* Defs[3] = { &C.NormalSkill, &C.BurstSkill, &C.SupportSkill };
		for (FCBJQSkillDef* D : Defs)
		{
			D->Provenance.SourceKind = TEXT("SkillInfo.RowMap");
			D->Provenance.TableRow = FString::FromInt(D->SkillId);
			D->LevelProvenanceNote = TEXT("level1_verified_only");
		}
		OutConfigs.Add(C);
	}
}

bool LoadCBJQSkillDefsFromJson(const FString& JsonPath, TArray<FCBJQSkillDef>& OutDefs, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *JsonPath))
	{
		OutError = TEXT("无法读取技能JSON：") + JsonPath;
		return false;
	}
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		OutError = TEXT("技能JSON根对象解析失败");
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (!Root->TryGetArrayField(TEXT("skills"), Arr) || !Arr)
	{
		OutError = TEXT("技能JSON缺少 skills 数组");
		return false;
	}
	TArray<FCBJQSkillDef> Result;
	for (const TSharedPtr<FJsonValue>& V : *Arr)
	{
		TSharedPtr<FJsonObject> O = V->AsObject();
		if (!O.IsValid()) continue;
		FCBJQSkillDef D;
		double Num = 0.0;
		O->TryGetNumberField(TEXT("id"), Num); D.SkillId = (int32)Num;
		O->TryGetStringField(TEXT("name"), D.DisplayName);
		O->TryGetStringField(TEXT("cdTypeRaw"), D.RawCDType);
		D.CDType = ParseCBJQCDType(D.RawCDType);
		const TArray<TSharedPtr<FJsonValue>>* CDArray = nullptr;
		if (O->TryGetArrayField(TEXT("cdTimes"), CDArray) && CDArray) for (const auto& X : *CDArray) D.CDTimes.Add(X->AsNumber());
		FString CostKind;
		O->TryGetStringField(TEXT("costKind"), CostKind);
		D.SkillCost.ResourceKind = CostKind == TEXT("CharacterEnergy") ? ECBJQResourceKind::CharacterEnergy : CostKind == TEXT("FightPower") ? ECBJQResourceKind::FightPower : CostKind == TEXT("Health") ? ECBJQResourceKind::Health : ECBJQResourceKind::NormalEnergy;
		O->TryGetBoolField(TEXT("bApplyTeam"), D.SkillCost.bApplyTeam);
		const TArray<TSharedPtr<FJsonValue>>* CostArray = nullptr;
		if (O->TryGetArrayField(TEXT("costValues"), CostArray) && CostArray) for (const auto& X : *CostArray) D.CostValuesByLevel.Add((float)X->AsNumber());
		D.SkillCost.Value = D.CostValuesByLevel.Num() ? D.CostValuesByLevel[0] : 0.f;
		double MaxChargesNum = 1.0;
		if (O->TryGetNumberField(TEXT("maxCharges"), MaxChargesNum)) D.MaxChargeTimes = FMath::Max(1, (int32)MaxChargesNum);
		else D.MaxChargeTimes = 1;
		O->TryGetBoolField(TEXT("bChargeTimeChangeable"), D.bChargeTimeChangeable);
		O->TryGetBoolField(TEXT("bCanMove"), D.bCanMove);
		O->TryGetStringField(TEXT("turnType"), D.TurnType);
		O->TryGetStringField(TEXT("montage"), D.MontagePath);
		O->TryGetNumberField(TEXT("montageLength"), D.MontageLength);
		D.bIsSupportDataOnly = (D.SkillId % 10 == 1 && (D.SkillId == 1001401 || D.SkillId == 1002401 || D.SkillId == 1007401));
		O->TryGetStringField(TEXT("levelProvenanceNote"), D.LevelProvenanceNote);
		D.Provenance.SourceKind = TEXT("SkillInfo_JSON_override");
		D.Provenance.SourcePath = JsonPath;
		D.Provenance.TableRow = FString::FromInt(D.SkillId);
		D.Provenance.Verification = ECBJQVerification::Verified;
		Result.Add(D);
	}
	if (Result.Num() != 9)
	{
		OutError = FString::Printf(TEXT("技能JSON应有9行，实际%d行"), Result.Num());
		return false;
	}
	OutDefs = Result;
	return true;
}

bool LoadCBJQUnitSkillDefsFromJson(const FString& JsonPath, TMap<FString, FCBJQSkillDef>& OutById, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *JsonPath))
	{
		OutError = TEXT("无法读取 unit_skills.json：") + JsonPath;
		return false;
	}
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		OutError = TEXT("unit_skills.json 解析失败");
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (!Root->TryGetArrayField(TEXT("skills"), Arr) || !Arr)
	{
		OutError = TEXT("unit_skills.json 缺少 skills 数组");
		return false;
	}
	for (const TSharedPtr<FJsonValue>& V : *Arr)
	{
		TSharedPtr<FJsonObject> O = V->AsObject();
		if (!O.IsValid()) continue;
		FCBJQSkillDef D;
		FString IdStr, Role;
		O->TryGetStringField(TEXT("id"), IdStr);
		O->TryGetStringField(TEXT("name"), D.DisplayName);
		O->TryGetStringField(TEXT("role"), Role);
		O->TryGetStringField(TEXT("cdTypeRaw"), D.RawCDType);
		D.CDType = ParseCBJQCDType(D.RawCDType);
		const TArray<TSharedPtr<FJsonValue>>* CDArray = nullptr;
		if (O->TryGetArrayField(TEXT("cdTimes"), CDArray) && CDArray) for (const auto& X : *CDArray) D.CDTimes.Add(X->AsNumber());
		FString CostKind;
		O->TryGetStringField(TEXT("costKind"), CostKind);
		D.SkillCost.ResourceKind = CostKind == TEXT("CharacterEnergy") ? ECBJQResourceKind::CharacterEnergy : CostKind == TEXT("FightPower") ? ECBJQResourceKind::FightPower : CostKind == TEXT("Health") ? ECBJQResourceKind::Health : ECBJQResourceKind::NormalEnergy;
		O->TryGetBoolField(TEXT("bApplyTeam"), D.SkillCost.bApplyTeam);
		const TArray<TSharedPtr<FJsonValue>>* CostArray = nullptr;
		if (O->TryGetArrayField(TEXT("costValues"), CostArray) && CostArray) for (const auto& X : *CostArray) D.CostValuesByLevel.Add((float)X->AsNumber());
		D.SkillCost.Value = D.CostValuesByLevel.Num() ? D.CostValuesByLevel[0] : 0.f;
		double Num = 1.0;
		if (O->TryGetNumberField(TEXT("maxCharges"), Num)) D.MaxChargeTimes = FMath::Max(1, (int32)Num);
		O->TryGetBoolField(TEXT("bChargeTimeChangeable"), D.bChargeTimeChangeable);
		O->TryGetBoolField(TEXT("bCanMove"), D.bCanMove);
		O->TryGetStringField(TEXT("turnType"), D.TurnType);
		O->TryGetStringField(TEXT("montage"), D.MontagePath);
		O->TryGetNumberField(TEXT("montageLength"), D.MontageLength);
		O->TryGetStringField(TEXT("levelProvenanceNote"), D.LevelProvenanceNote);
		D.bIsSupportDataOnly = Role.Equals(TEXT("Support"), ESearchCase::IgnoreCase);
		D.SkillId = FCString::Atoi(*IdStr);
		D.Provenance.SourceKind = TEXT("SkillInfo.RowMap");
		D.Provenance.SourcePath = JsonPath;
		D.Provenance.TableRow = IdStr;
		D.Provenance.Verification = ECBJQVerification::Verified;
		const TSharedPtr<FJsonObject>* Prov = nullptr;
		if (O->TryGetObjectField(TEXT("provenance"), Prov) && Prov && Prov->IsValid())
		{
			FString Str;
			if ((*Prov)->TryGetStringField(TEXT("sourceKind"), Str)) D.Provenance.SourceKind = Str;
			if ((*Prov)->TryGetStringField(TEXT("sourcePath"), Str)) D.Provenance.SourcePath = Str;
			if ((*Prov)->TryGetStringField(TEXT("tableRow"), Str)) D.Provenance.TableRow = Str;
			if ((*Prov)->TryGetStringField(TEXT("verification"), Str))
			{
				D.Provenance.Verification = Str.Equals(TEXT("Verified"), ESearchCase::IgnoreCase) ? ECBJQVerification::Verified
					: Str.Equals(TEXT("Inferred"), ESearchCase::IgnoreCase) ? ECBJQVerification::Inferred : ECBJQVerification::Placeholder;
			}
		}
		OutById.Add(IdStr, D);
	}
	if (OutById.Num() == 0)
	{
		OutError = TEXT("unit_skills.json 无有效技能行");
		return false;
	}
	return true;
}

void FCBJQTeamStateCore::InitializeDefaultTeam(bool bIncludeFourthSlot)
{
	TArray<FCBJQOperativeRuntimeConfig> Configs;
	MakeDefaultThreeOperatorConfigs(Configs, bIncludeFourthSlot);
	InitializeSlots(Configs);
}

void FCBJQTeamStateCore::InitializeSlots(const TArray<FCBJQOperativeRuntimeConfig>& Configs)
{
	Slots.Reset();
	for (const FCBJQOperativeRuntimeConfig& C : Configs)
	{
		FCBJQOperativePersistentState S;
		S.CharacterId = C.CharacterId;
		S.SlotIndex = C.SlotIndex;
		S.MaxHP = C.MaxHP; S.HP = FMath::Clamp(C.InitialHP, 0.f, C.MaxHP);
		S.MaxFightPower = 100.f; S.FightPower = C.InitialFightPower;
		S.NormalEnergy = C.InitialNormalEnergy;
		S.NormalSkill = C.NormalSkill; S.BurstSkill = C.BurstSkill; S.SupportSkill = C.SupportSkill;
		S.NormalRuntime.InitializeFromDef(S.NormalSkill);
		S.BurstRuntime.InitializeFromDef(S.BurstSkill);
		S.SupportRuntime.InitializeFromDef(S.SupportSkill);
		Slots.Add(S);
	}
	ActiveSlot = Slots.Num() ? 0 : -1;
	SharedCharacterEnergy = 0.f;
	SwitchCount = 0;
	LastSwitchReason = FString::Printf(TEXT("初始化%d槽"), Slots.Num());
}

bool FCBJQTeamStateCore::SwitchToSlot(int32 TargetSlot, const FString& Reason, double Now, FString& OutReason)
{
	if (!Slots.IsValidIndex(TargetSlot)) { OutReason = FString::Printf(TEXT("切槽失败：槽索引必须在0..%d"), Slots.Num() - 1); return false; }
	if (Slots[TargetSlot].HP <= 0.f) { OutReason = TEXT("切槽失败：目标槽位角色HP<=0（死亡/不可用）"); return false; }
	const int32 Previous = ActiveSlot;
	if (Previous != TargetSlot && Slots.IsValidIndex(Previous) && bSwitchCancelsActiveCast)
	{
		FString CancelReason;
		CancelActiveCast(Previous, Now, CancelReason);
	}
	ActiveSlot = TargetSlot; // HP/能量/运行时CD都保存在槽位状态，不在这里重置
	++SwitchCount;
	LastSwitchReason = Reason;
	OutReason = FString::Printf(TEXT("已从槽%d切到槽%d：%s"), Previous, TargetSlot, *Reason);
	return true;
}

float FCBJQTeamStateCore::GetResource(int32 SlotIndex, ECBJQResourceKind Kind) const
{
	if (Kind == ECBJQResourceKind::CharacterEnergy) return SharedCharacterEnergy;
	if (!Slots.IsValidIndex(SlotIndex)) return 0.f;
	const FCBJQOperativePersistentState& S = Slots[SlotIndex];
	if (Kind == ECBJQResourceKind::Health) return S.HealthScope == ECBJQResourceScope::TeamShared ? S.HP : S.HP; // Health默认Self；队伍共享血不在原型扩展
	if (Kind == ECBJQResourceKind::FightPower) return S.FightPowerScope == ECBJQResourceScope::TeamShared ? SharedFightPower : S.FightPower;
	return S.NormalEnergyScope == ECBJQResourceScope::TeamShared ? SharedNormalEnergy : S.NormalEnergy;
}

float FCBJQTeamStateCore::GetMaxResource(int32 SlotIndex, ECBJQResourceKind Kind) const
{
	if (Kind == ECBJQResourceKind::CharacterEnergy) return SharedCharacterEnergyMax;
	if (!Slots.IsValidIndex(SlotIndex)) return 0.f;
	const FCBJQOperativePersistentState& S = Slots[SlotIndex];
	if (Kind == ECBJQResourceKind::Health) return S.MaxHP;
	if (Kind == ECBJQResourceKind::FightPower) return S.MaxFightPower;
	return S.MaxNormalEnergy;
}

bool FCBJQTeamStateCore::ApplyResourceDelta(int32 SlotIndex, ECBJQResourceKind Kind, float SignedDelta, FString& OutReason)
{
	if (Kind != ECBJQResourceKind::CharacterEnergy && !Slots.IsValidIndex(SlotIndex)) { OutReason = TEXT("无效槽位"); return false; }
	float* Target = nullptr;
	if (Kind == ECBJQResourceKind::CharacterEnergy) Target = &SharedCharacterEnergy;
	else if (Kind == ECBJQResourceKind::Health) Target = &Slots[SlotIndex].HP;
	else if (Kind == ECBJQResourceKind::FightPower)
	{
		Target = Slots[SlotIndex].FightPowerScope == ECBJQResourceScope::TeamShared ? &SharedFightPower : &Slots[SlotIndex].FightPower;
	}
	else
	{
		Target = Slots[SlotIndex].NormalEnergyScope == ECBJQResourceScope::TeamShared ? &SharedNormalEnergy : &Slots[SlotIndex].NormalEnergy;
	}
	*Target = FMath::Clamp(*Target + SignedDelta, 0.f, GetMaxResource(SlotIndex, Kind));
	OutReason.Reset();
	return true;
}

bool FCBJQTeamStateCore::SpendResource(int32 SlotIndex, ECBJQResourceKind Kind, float Amount, FString& OutReason)
{
	if (Amount < 0.f) { OutReason = TEXT("SpendResource只接受非负扣除量"); return false; }
	const float Cur = GetResource(SlotIndex, Kind);
	if (Cur + KINDA_SMALL_NUMBER < Amount) { OutReason = FString::Printf(TEXT("能量/资源不足：当前%.1f，需要%.1f"), Cur, Amount); return false; }
	return ApplyResourceDelta(SlotIndex, Kind, -Amount, OutReason);
}

bool FCBJQTeamStateCore::TrySpendSkillCost(int32 SlotIndex, const FCBJQSkillCost& Cost, float SignedCostValue, FString& OutReason)
{
	// 关键防“负负得正”：SkillInfo Value=-100 -> SpendAmount=100 -> ApplyDelta(-100)。
	const float EffectiveValue = SignedCostValue;
	const float Spend = EffectiveValue < 0.f ? -EffectiveValue : EffectiveValue;
	return SpendResource(SlotIndex, Cost.ResourceKind, Spend, OutReason);
}

FCBJQSkillDef* FCBJQTeamStateCore::FindSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind)
{
	if (!Slots.IsValidIndex(SlotIndex)) return nullptr;
	return Kind == ECBJQSkillSlotKind::Normal ? &Slots[SlotIndex].NormalSkill : Kind == ECBJQSkillSlotKind::Burst ? &Slots[SlotIndex].BurstSkill : &Slots[SlotIndex].SupportSkill;
}
const FCBJQSkillDef* FCBJQTeamStateCore::FindSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind) const { return const_cast<FCBJQTeamStateCore*>(this)->FindSkill(SlotIndex, Kind); }
FCBJQSkillRuntimeState* FCBJQTeamStateCore::FindRuntime(int32 SlotIndex, ECBJQSkillSlotKind Kind)
{
	if (!Slots.IsValidIndex(SlotIndex)) return nullptr;
	return Kind == ECBJQSkillSlotKind::Normal ? &Slots[SlotIndex].NormalRuntime : Kind == ECBJQSkillSlotKind::Burst ? &Slots[SlotIndex].BurstRuntime : &Slots[SlotIndex].SupportRuntime;
}
const FCBJQSkillRuntimeState* FCBJQTeamStateCore::FindRuntime(int32 SlotIndex, ECBJQSkillSlotKind Kind) const { return const_cast<FCBJQTeamStateCore*>(this)->FindRuntime(SlotIndex, Kind); }

FCBJQSkillCastResult FCBJQTeamStateCore::CastSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind, int32 LevelOneBased, double Now, int64 Handle)
{
	FCBJQSkillCastResult R;
	FCBJQSkillDef* Def = FindSkill(SlotIndex, Kind);
	FCBJQSkillRuntimeState* Runtime = FindRuntime(SlotIndex, Kind);
	if (!Def || !Runtime) { R.Reason = TEXT("无效技能槽位或技能类型"); return R; }
	if (Slots[SlotIndex].HP <= 0.f) { R.Reason = TEXT("角色HP<=0不可施放"); return R; }
	CBJQSkillRules::Advance(*Def, *Runtime, Now);
	FString Reason;
	if (!CBJQSkillRules::CanCast(*Def, *Runtime, Now, bSandboxIgnoreMarkedRunning, Reason))
	{
		R.Reason = Reason;
		R.bBlockedByMarkedRunning = (Runtime->bMarkedRunning && !bSandboxIgnoreMarkedRunning);
		return R;
	}
	FCBJQSkillCost Cost = Def->SkillCost;
	const float CostValue = Def->GetCostValue(LevelOneBased);
	if (!TrySpendSkillCost(SlotIndex, Cost, CostValue, R.Reason)) return R;
	CBJQSkillRules::CommitCast(*Def, *Runtime, Now, Handle, bSandboxIgnoreMarkedRunning);
	R.bSuccess = true; R.Handle = Handle; R.Reason = TEXT("施放已接受");
	return R;
}

bool FCBJQTeamStateCore::NotifyCastSuccess(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, double Now, FString& OutReason)
{
	auto* D = FindSkill(SlotIndex, Kind); auto* S = FindRuntime(SlotIndex, Kind);
	if (!D || !S) { OutReason = TEXT("无效技能"); return false; }
	return CBJQSkillRules::NotifyCastSuccess(*D, *S, Handle, Now, OutReason);
}
bool FCBJQTeamStateCore::NotifyCastInterrupted(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, double Now, bool bRefundCharge, FString& OutReason)
{
	auto* D = FindSkill(SlotIndex, Kind); auto* S = FindRuntime(SlotIndex, Kind);
	if (!D || !S) { OutReason = TEXT("无效技能"); return false; }
	return CBJQSkillRules::NotifyCastInterrupted(*D, *S, Handle, Now, bRefundCharge, &OutReason);
}
bool FCBJQTeamStateCore::NotifyMarkedRunningFinished(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, double Now, FString& OutReason)
{
	auto* D = FindSkill(SlotIndex, Kind); auto* S = FindRuntime(SlotIndex, Kind);
	if (!D || !S) { OutReason = TEXT("无效技能"); return false; }
	return CBJQSkillRules::NotifyMarkedRunningFinished(*D, *S, Handle, Now, OutReason);
}

bool FCBJQTeamStateCore::CancelActiveCast(int32 SlotIndex, double Now, FString& OutReason)
{
	for (ECBJQSkillSlotKind Kind : {ECBJQSkillSlotKind::Normal, ECBJQSkillSlotKind::Burst})
	{
		auto* S = FindRuntime(SlotIndex, Kind);
		if (!S) continue;
		if (S->bAwaitingCastSuccess) NotifyCastInterrupted(SlotIndex, Kind, S->PendingHandle, Now, false, OutReason);
		else if (S->bMarkedRunning) NotifyMarkedRunningFinished(SlotIndex, Kind, 0, Now, OutReason);
	}
	// 不退已耗能量；Begin 已进入CD的保持CD，CastSuccess取消不进入正式CD。
	OutReason = TEXT("CancelActiveCast已执行：未退已耗能量，CD按CDType记录");
	return true;
}

bool FCBJQTeamStateCore::TryCastBackSkillAtIndex(int32 BackSkillIndex0To2, int32 TargetSlotIndex, double Now, bool bBindSupportRows, FCBJQSkillCastResult& OutResult, FString& OutReason)
{
	if (BackSkillIndex0To2 < 0 || BackSkillIndex0To2 > 2) { OutReason = TEXT("BackSkillIndex必须在0..2（分别对应BackSkill1/2/3、Z/X/C），不是任意槽位值"); return false; }
	if (TargetSlotIndex < 0) TargetSlotIndex = BackSkillIndex0To2;
	if (!Slots.IsValidIndex(TargetSlotIndex)) { OutReason = TEXT("TargetSlotIndex必须在0..2"); return false; }
	if (!bBindSupportRows)
	{
		OutReason = TEXT("后台键状态校验入口可达，但bBindBackSkillKeysToSupportRows=false：Support技能行未自动绑键盘");
		return false;
	}
	OutResult = CastSkill(TargetSlotIndex, ECBJQSkillSlotKind::Support, 1, Now, 900000 + BackSkillIndex0To2);
	OutReason = OutResult.Reason;
	return OutResult.bSuccess;
}

int32 FCBJQTeamStateCore::MapSwitchActionToSlot(const FString& ActionName)
{
	if (ActionName == TEXT("Switch_F")) return 0; // One -> 切换1号位 -> 内部0
	if (ActionName == TEXT("Switch_B")) return 1; // Two -> 切换2号位 -> 内部1
	if (ActionName == TEXT("Switch_C")) return 2; // Three -> 切换3号位 -> 内部2
	if (ActionName == TEXT("Switch_D")) return 3; // Four -> 切换4号位（girl020 卜卜）-> 内部3
	return INDEX_NONE;
}
