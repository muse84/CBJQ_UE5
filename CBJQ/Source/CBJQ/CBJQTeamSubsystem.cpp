#include "CBJQTeamSubsystem.h"

#include "CBJQCharacterUnit.h"
#include "CBJQOperativeCharacter.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/Paths.h"

void UCBJQTeamSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	InitializeDefaultTeam();
}

void UCBJQTeamSubsystem::Deinitialize()
{
	SlotActors.Reset();
	SlotVisualBodies.Reset();
	SlotVisualFaces.Reset();
	Super::Deinitialize();
}

void UCBJQTeamSubsystem::InitializeDefaultTeam()
{
	TeamState.bSwitchCancelsActiveCast = bSwitchCancelsActiveCast;
	TeamState.bSandboxIgnoreMarkedRunning = bSandboxIgnoreMarkedRunning;
	TeamState.InitializeDefaultTeam(CBJQIsFourthSlotEnabled());
	FString InitJsonReason;
	ReloadSkillDefinitionsFromContentJson(InitJsonReason);
	RefreshAllSlotUnits(true);
}

void UCBJQTeamSubsystem::InitializeSlots(const TArray<FCBJQOperativeRuntimeConfig>& Configs)
{
	TeamState.bSwitchCancelsActiveCast = bSwitchCancelsActiveCast;
	TeamState.bSandboxIgnoreMarkedRunning = bSandboxIgnoreMarkedRunning;
	TeamState.InitializeSlots(Configs);
	RefreshAllSlotUnits(true);
}

bool UCBJQTeamSubsystem::EnsureUnitSkillDefs()
{
	if (bUnitSkillDefsLoaded) return UnitSkillDefs.Num() > 0;
	bUnitSkillDefsLoaded = true;
	const FString Path = FPaths::ProjectContentDir() / TEXT("CBJQ/Config/unit_skills.json");
	FString Error;
	if (!LoadCBJQUnitSkillDefsFromJson(Path, UnitSkillDefs, Error))
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_UNIT_SKILLS_LOAD_FAILED %s"), *Error);
		return false;
	}
	return true;
}

void UCBJQTeamSubsystem::RefreshSlotUnit(int32 SlotIndex, bool bForce)
{
	if (!TeamState.Slots.IsValidIndex(SlotIndex)) return;
	FCBJQOperativePersistentState& Slot = TeamState.Slots[SlotIndex];
	const FCBJQCharacterUnit::FResolved R = FCBJQCharacterUnit::GetActiveForGirl(Slot.CharacterId);
	if (!R.Unit || !R.Outfit) return;
	const FString UnitId = R.Unit->UnitId;
	const FString OutfitId = R.Outfit->SkinId;
	const bool bChanged = bForce || Slot.UnitId != UnitId || Slot.OutfitId != OutfitId;
	Slot.UnitId = UnitId;
	Slot.UnitName = R.Unit->DisplayNameZh;
	Slot.OutfitId = OutfitId;
	Slot.OutfitName = R.Outfit->NameZh;
	Slot.IconEPath = FCBJQCharacterUnit::IconEPath(*R.Unit);
	Slot.IconQPath = FCBJQCharacterUnit::IconQPath(*R.Unit);
	Slot.PortraitPath = FCBJQCharacterUnit::PortraitPath(*R.Unit);
	if (bChanged)
	{
		if (EnsureUnitSkillDefs())
		{
			const FCBJQSkillDef* N = UnitSkillDefs.Find(R.Unit->NormalSkillId);
			const FCBJQSkillDef* B = UnitSkillDefs.Find(R.Unit->BurstSkillId);
			const FCBJQSkillDef* S = UnitSkillDefs.Find(R.Unit->SupportSkillId);
			if (N && B && S)
			{
				Slot.NormalSkill = *N;
				Slot.BurstSkill = *B;
				Slot.SupportSkill = *S;
				Slot.NormalRuntime.InitializeFromDef(Slot.NormalSkill);
				Slot.BurstRuntime.InitializeFromDef(Slot.BurstSkill);
				Slot.SupportRuntime.InitializeFromDef(Slot.SupportSkill);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_UNIT_SKILLS_MISSING slot=%d unit=%s ids=%s/%s/%s"), SlotIndex, *UnitId, R.Unit->NormalSkillId, R.Unit->BurstSkillId, R.Unit->SupportSkillId);
			}
		}
		UE_LOG(LogTemp, Display, TEXT("CBJQ_UNIT slot=%d id=%s unit=%s unit_name=%s outfit=%s outfit_name=%s variant=%s skills=%s/%s/%s"),
			SlotIndex, *Slot.CharacterId, *UnitId, R.Unit->DisplayNameZh, *OutfitId, R.Outfit->NameZh, R.Outfit->Variant,
			R.Unit->NormalSkillId, R.Unit->BurstSkillId, R.Unit->SupportSkillId);
	}
}

void UCBJQTeamSubsystem::RefreshAllSlotUnits(bool bForce)
{
	for (int32 i = 0; i < TeamState.Slots.Num(); ++i) RefreshSlotUnit(i, bForce);
}

bool UCBJQTeamSubsystem::ReloadSkillDefinitionsFromContentJson(FString& OutReason)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("CBJQ/Config/three_operator_skills.json");
	TArray<FCBJQSkillDef> Defs;
	FString Error;
	if (!LoadCBJQSkillDefsFromJson(Path, Defs, Error))
	{
		OutReason = TEXT("保留硬编码保底（与JSON同源）：") + Error;
		return false;
	}
	for (int32 Slot = 0; Slot < TeamState.Slots.Num() && Slot < 3; ++Slot)
	{
		TeamState.Slots[Slot].NormalSkill = Defs[Slot * 3];
		TeamState.Slots[Slot].BurstSkill = Defs[Slot * 3 + 1];
		TeamState.Slots[Slot].SupportSkill = Defs[Slot * 3 + 2];
		TeamState.Slots[Slot].NormalRuntime.InitializeFromDef(Defs[Slot * 3]);
		TeamState.Slots[Slot].BurstRuntime.InitializeFromDef(Defs[Slot * 3 + 1]);
		TeamState.Slots[Slot].SupportRuntime.InitializeFromDef(Defs[Slot * 3 + 2]);
	}
	OutReason = TEXT("已从Content/CBJQ/Config/three_operator_skills.json加载9行技能数据");
	return true;
}

bool UCBJQTeamSubsystem::SpawnAndBindSlotActors(TSubclassOf<ACBJQOperativeCharacter> ActorClass)
{
	UWorld* W = GetWorld();
	if (!W) return false;
	if (!ActorClass) ActorClass = ACBJQOperativeCharacter::StaticClass();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SlotActors.Reset();
	PreSwitchLocations.Reset();
	for (int32 i = 0; i < TeamState.Slots.Num(); ++i)
	{
		const FVector Loc = BenchParkLocation + FVector(i * 120.f, 0.f, 0.f);
		ACBJQOperativeCharacter* Ch = W->SpawnActor<ACBJQOperativeCharacter>(ActorClass, FTransform(FRotator::ZeroRotator, Loc), Params);
		if (Ch)
		{
			Ch->BindOperativeSlot(i, TeamState.Slots[i].CharacterId);
			PreSwitchLocations.Add(Loc);
		}
		SlotActors.Add(Ch);
	}
	ApplySlotActorPresentation(TeamState.ActiveSlot);
	return SlotActors.Num() == TeamState.Slots.Num();
}

void UCBJQTeamSubsystem::ApplySlotActorPresentation(int32 TargetSlot)
{
	for (int32 i = 0; i < SlotActors.Num(); ++i)
	{
		if (SlotActors[i]) SlotActors[i]->SetSlotPresentationActive(i == TargetSlot);
	}
	ApplyVisualRigPresentation(TargetSlot);
}

void UCBJQTeamSubsystem::ApplyVisualRigPresentation(int32 ActiveSlot)
{
	for (int32 i = 0; i < SlotVisualBodies.Num(); ++i)
	{
		const bool bActive = (i == ActiveSlot);
		if (SlotVisualBodies[i])
		{
			SlotVisualBodies[i]->SetActorHiddenInGame(!bActive);
			if (USkeletalMeshComponent* BodyComp = SlotVisualBodies[i]->GetSkeletalMeshComponent())
			{
				BodyComp->SetVisibility(bActive, true);
			}
		}
		if (SlotVisualFaces.IsValidIndex(i) && SlotVisualFaces[i])
		{
			SlotVisualFaces[i]->SetActorHiddenInGame(!bActive);
			if (USkeletalMeshComponent* FaceComp = SlotVisualFaces[i]->GetSkeletalMeshComponent())
			{
				FaceComp->SetVisibility(bActive, true);
			}
		}
	}
}

bool UCBJQTeamSubsystem::BindSlotVisualRig(int32 SlotIndex, ASkeletalMeshActor* BodyActor, ASkeletalMeshActor* FaceActor)
{
	if (!TeamState.Slots.IsValidIndex(SlotIndex)) return false;
	const int32 NumSlots = TeamState.Slots.Num();
	if (SlotVisualBodies.Num() < NumSlots) SlotVisualBodies.SetNum(NumSlots);
	if (SlotVisualFaces.Num() < NumSlots) SlotVisualFaces.SetNum(NumSlots);
	SlotVisualBodies[SlotIndex] = BodyActor;
	SlotVisualFaces[SlotIndex] = FaceActor;
	if (BodyActor)
	{
		BodyActor->SetActorEnableCollision(false);
		// 显隐由 ApplyVisualRigPresentation 控制，避免跟随隐藏的 Character Actor 被继承隐藏。
		BodyActor->SetActorHiddenInGame(false);
	}
	if (FaceActor)
	{
		FaceActor->SetActorEnableCollision(false);
		FaceActor->SetActorHiddenInGame(false);
	}
	ApplyVisualRigPresentation(TeamState.ActiveSlot);
	return BodyActor != nullptr;
}

ASkeletalMeshActor* UCBJQTeamSubsystem::GetSlotVisualBody(int32 SlotIndex) const
{
	return SlotVisualBodies.IsValidIndex(SlotIndex) ? SlotVisualBodies[SlotIndex] : nullptr;
}

ASkeletalMeshActor* UCBJQTeamSubsystem::GetSlotVisualFace(int32 SlotIndex) const
{
	return SlotVisualFaces.IsValidIndex(SlotIndex) ? SlotVisualFaces[SlotIndex] : nullptr;
}

bool UCBJQTeamSubsystem::SwitchToSlot(int32 TargetSlot, FText& OutReason)
{
	if (!SlotActors.IsValidIndex(TargetSlot) || !SlotActors[TargetSlot]) SpawnAndBindSlotActors();
	FString Reason;
	const int32 OldSlot = TeamState.ActiveSlot;
	const double Now = GetNow();
	TeamState.bSwitchCancelsActiveCast = bSwitchCancelsActiveCast;
	TeamState.bSandboxIgnoreMarkedRunning = bSandboxIgnoreMarkedRunning;
	if (!TeamState.SwitchToSlot(TargetSlot, TEXT("数字键1/2/3/4切人"), Now, Reason))
	{
		OutReason = FText::FromString(Reason);
		return false;
	}

	// 保存离场位置并同步到入场上场点；HP/能量在TeamState槽状态里，不从Actor重置。
	if (SlotActors.IsValidIndex(OldSlot) && SlotActors[OldSlot])
	{
		if (!PreSwitchLocations.IsValidIndex(OldSlot)) PreSwitchLocations.SetNum(SlotActors.Num());
		PreSwitchLocations[OldSlot] = SlotActors[OldSlot]->GetActorLocation();
		if (PreSwitchLocations.IsValidIndex(TargetSlot) && SlotActors.IsValidIndex(TargetSlot) && SlotActors[TargetSlot])
		{
			SlotActors[TargetSlot]->SetActorLocation(PreSwitchLocations[OldSlot], false, nullptr, ETeleportType::TeleportPhysics);
			PreSwitchLocations[TargetSlot] = SlotActors[TargetSlot]->GetActorLocation();
		}
	}
	ApplySlotActorPresentation(TargetSlot);

	if (UWorld* W = GetWorld())
	{
		if (APlayerController* PC = W->GetFirstPlayerController())
		{
			if (SlotActors.IsValidIndex(TargetSlot) && SlotActors[TargetSlot])
			{
				PC->Possess(SlotActors[TargetSlot]);
				SlotActors[TargetSlot]->EnableInput(PC);
			}
		}
	}
	OutReason = FText::FromString(Reason);
	return true;
}

FCBJQOperativePersistentState* UCBJQTeamSubsystem::GetSlotState(int32 SlotIndex) { return TeamState.Slots.IsValidIndex(SlotIndex) ? &TeamState.Slots[SlotIndex] : nullptr; }
const FCBJQOperativePersistentState* UCBJQTeamSubsystem::GetSlotState(int32 SlotIndex) const { return TeamState.Slots.IsValidIndex(SlotIndex) ? &TeamState.Slots[SlotIndex] : nullptr; }
float UCBJQTeamSubsystem::GetSharedResource(ECBJQResourceKind Kind) const { return TeamState.GetResource(TeamState.ActiveSlot, Kind); }

FString UCBJQTeamSubsystem::DebugCastSkill(int32 SlotIndex, const FString& KindName, int32 LevelOneBased)
{
	const ECBJQSkillSlotKind Kind = KindName.Equals(TEXT("Burst"), ESearchCase::IgnoreCase) ? ECBJQSkillSlotKind::Burst : ECBJQSkillSlotKind::Normal;
	const FCBJQSkillCastResult R = TryCastSkill(SlotIndex, Kind, LevelOneBased);
	return FString::Printf(TEXT("Success=%d;Marked=%d;Handle=%lld;Reason=%s"), R.bSuccess ? 1 : 0, R.bBlockedByMarkedRunning ? 1 : 0, R.Handle, *R.Reason);
}

void UCBJQTeamSubsystem::DebugGrantResources(float NormalEnergyAmount, float BurstEnergyAmount)
{
	if (TeamState.Slots.IsValidIndex(TeamState.ActiveSlot))
	{
		TeamState.Slots[TeamState.ActiveSlot].NormalEnergy = FMath::Clamp(TeamState.Slots[TeamState.ActiveSlot].NormalEnergy + NormalEnergyAmount, 0.f, 999.f);
	}
	TeamState.SharedCharacterEnergy = FMath::Clamp(TeamState.SharedCharacterEnergy + BurstEnergyAmount, 0.f, TeamState.SharedCharacterEnergyMax);
}

float UCBJQTeamSubsystem::DebugGetResource(int32 SlotIndex, const FString& KindName) const
{
	ECBJQResourceKind K = ECBJQResourceKind::NormalEnergy;
	if (KindName.Equals(TEXT("CharacterEnergy"), ESearchCase::IgnoreCase)) K = ECBJQResourceKind::CharacterEnergy;
	else if (KindName.Equals(TEXT("FightPower"), ESearchCase::IgnoreCase)) K = ECBJQResourceKind::FightPower;
	else if (KindName.Equals(TEXT("Health"), ESearchCase::IgnoreCase)) K = ECBJQResourceKind::Health;
	return TeamState.GetResource(SlotIndex, K);
}
FString UCBJQTeamSubsystem::DebugGetSkillState(int32 SlotIndex, const FString& KindName) const
{
	if (!TeamState.Slots.IsValidIndex(SlotIndex)) return TEXT("InvalidSlot");
	const ECBJQSkillSlotKind Kind = KindName.Equals(TEXT("Burst"), ESearchCase::IgnoreCase) ? ECBJQSkillSlotKind::Burst
		: KindName.Equals(TEXT("Support"), ESearchCase::IgnoreCase) ? ECBJQSkillSlotKind::Support : ECBJQSkillSlotKind::Normal;
	const FCBJQSkillDef* Def = nullptr;
	const FCBJQSkillRuntimeState* Rt = nullptr;
	const FCBJQOperativePersistentState& Slot = TeamState.Slots[SlotIndex];
	if (Kind == ECBJQSkillSlotKind::Burst) { Def = &Slot.BurstSkill; Rt = &Slot.BurstRuntime; }
	else if (Kind == ECBJQSkillSlotKind::Support) { Def = &Slot.SupportSkill; Rt = &Slot.SupportRuntime; }
	else { Def = &Slot.NormalSkill; Rt = &Slot.NormalRuntime; }
	const double Now = GetNow();
	return FString::Printf(TEXT("Charges=%d;ReadyRemain=%.3f;Marked=%d;Awaiting=%d;PendingHandle=%lld;CDType=%s;CD=%.2f;Now=%.3f"),
		Rt->Charges, FMath::Max(0.0, Rt->ReadyWorldTime - Now), Rt->bMarkedRunning ? 1 : 0, Rt->bAwaitingCastSuccess ? 1 : 0,
		Rt->PendingHandle, *CBJQCDTypeToString(Def->CDType), Def->GetCDDuration(1), Now);
}

FString UCBJQTeamSubsystem::DebugGetLastOwnership() const
{
	if (TeamState.SpawnedOwnerships.Num() == 0) return TEXT("None");
	const FCBJQCastOwnership& Own = TeamState.SpawnedOwnerships.Last();
	return FString::Printf(TEXT("Slot=%d;Character=%s;Damage=%.2f;Count=%d"), Own.OperatorSlotIndex, *Own.CharacterId, Own.DamageSnapshot, TeamState.SpawnedOwnerships.Num());
}

bool UCBJQTeamSubsystem::SpendResource(ECBJQResourceKind Kind, float Amount, FString& OutReason) { return TeamState.SpendResource(TeamState.ActiveSlot, Kind, Amount, OutReason); }
bool UCBJQTeamSubsystem::TrySpendSkillCost(int32 SlotIndex, const FCBJQSkillCost& Cost, float SignedCostValue, FString& OutReason) { return TeamState.TrySpendSkillCost(SlotIndex, Cost, SignedCostValue, OutReason); }

FCBJQSkillCastResult UCBJQTeamSubsystem::TryCastSkill(int32 SlotIndex, ECBJQSkillSlotKind Kind, int32 LevelOneBased)
{
	TeamState.bSandboxIgnoreMarkedRunning = bSandboxIgnoreMarkedRunning;
	const int64 Handle = ++NextCastHandle;
	FCBJQSkillCastResult R = TeamState.CastSkill(SlotIndex, Kind, LevelOneBased, GetNow(), Handle);
	if (R.bSuccess)
	{
		FCBJQCastOwnership Own;
		Own.OperatorSlotIndex = SlotIndex;
		Own.CharacterId = TeamState.Slots[SlotIndex].CharacterId;
		Own.TeamId = TeamState.TeamId;
		Own.DamageSnapshot = 100.f; // sandbox_placeholder 原型技能伤害快照，不读隐藏Actor
		RecordCastOwnership(Own);
	}
	return R;
}

bool UCBJQTeamSubsystem::NotifyCastSuccess(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, FString& OutReason) { return TeamState.NotifyCastSuccess(SlotIndex, Kind, Handle, GetNow(), OutReason); }
bool UCBJQTeamSubsystem::NotifyCastInterrupted(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, bool bRefundCharge, FString& OutReason) { return TeamState.NotifyCastInterrupted(SlotIndex, Kind, Handle, GetNow(), bRefundCharge, OutReason); }
bool UCBJQTeamSubsystem::NotifyMarkedRunningFinished(int32 SlotIndex, ECBJQSkillSlotKind Kind, int64 Handle, FString& OutReason) { return TeamState.NotifyMarkedRunningFinished(SlotIndex, Kind, Handle, GetNow(), OutReason); }

bool UCBJQTeamSubsystem::TryCastBackSkillByKeyIndex(int32 BackSkillIndex0To2, FString& OutReason)
{
	FCBJQSkillCastResult R;
	// 原型明确按 BackSkill1->槽0 / BackSkill2->槽1 / BackSkill3->槽2 传 TargetSlotIndex，二者变量分开。
	const bool bOk = TeamState.TryCastBackSkillAtIndex(BackSkillIndex0To2, BackSkillIndex0To2, GetNow(), bBindBackSkillKeysToSupportRows, R, OutReason);
	if (bOk) OnBackSkillQTE.Broadcast(BackSkillIndex0To2, BackSkillIndex0To2); // QTE切人交外部回调，不在此硬切
	return bOk;
}

bool UCBJQTeamSubsystem::TryCastBackSkillForSlot(int32 TargetSlotIndex, FString& OutReason)
{
	FCBJQSkillCastResult R;
	const bool bOk = TeamState.TryCastBackSkillAtIndex(TargetSlotIndex, TargetSlotIndex, GetNow(), bBindBackSkillKeysToSupportRows, R, OutReason);
	if (bOk) OnBackSkillQTE.Broadcast(TargetSlotIndex, TargetSlotIndex);
	return bOk;
}

double UCBJQTeamSubsystem::GetNow() const { return GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0; }

bool UCBJQTeamSubsystem::SwitchToSlotByIndex(int32 TargetSlot)
{
	FText OutReason;
	return SwitchToSlot(TargetSlot, OutReason);
}
