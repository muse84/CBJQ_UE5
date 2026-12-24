#include "CBJQOperativeCharacter.h"

#include "CBJQTeamSubsystem.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerController.h"
#include "Components/InputComponent.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/SoftObjectPtr.h"
#include "UObject/UObjectGlobals.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/HitResult.h"
#include "DrawDebugHelpers.h"

ACBJQOperativeCharacter::ACBJQOperativeCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(GetRootComponent());
	CameraBoom->TargetArmLength = TargetArmLengthConfig; // 450 已证来源见字段注释
	CameraBoom->bUsePawnControlRotation = true;

	CameraComponent = CreateDefaultSubobject<UCameraComponent>(TEXT("CameraComponent"));
	CameraComponent->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	CameraComponent->bUsePawnControlRotation = false;
	CameraComponent->SetFieldOfView(BaseFOV);

	GetCharacterMovement()->MaxWalkSpeed = BaseMoveSpeed;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	bUseControllerRotationYaw = false;
	AmmoInMagazine = WeaponSpec.MagazineSize;
	WeaponSpec.Provenance.SourceKind = TEXT("sandbox_placeholder");
	WeaponSpec.Provenance.Verification = ECBJQVerification::Placeholder;
	WeaponSpec.Provenance.SourcePath = TEXT("DefaultGame.ini仅有ScatterSigma/AutoReloadDelay/PreFireTime，FireInterval/ReloadDuration/弹匣未证");
}

void ACBJQOperativeCharacter::BindOperativeSlot(int32 SlotIndex, const FString& CharacterId)
{
	BoundSlotIndex = SlotIndex;
	BoundCharacterId = CharacterId;
}

void ACBJQOperativeCharacter::SetSlotPresentationActive(bool bActive)
{
	SetActorHiddenInGame(!bActive);
	SetActorEnableCollision(bActive);
	GetMesh()->SetVisibility(bActive, true);
	if (bActive)
	{
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	else
	{
		DisableInput(nullptr);
		GetCharacterMovement()->DisableMovement();
	}
}

bool ACBJQOperativeCharacter::SetOperativeMeshFromSoftPath(const FString& SoftObjectPath)
{
	// 不硬编码三名角色的模型路径；未加载到模型时保持无网格安全状态，不崩。
	USkeletalMesh* Loaded = LoadObject<USkeletalMesh>(nullptr, *SoftObjectPath);
	if (!Loaded)
	{
		LastActionMessage = TEXT("模型路径未加载成功，保留无网格安全回退：") + SoftObjectPath;
		return false;
	}
	GetMesh()->SetSkeletalMeshAsset(Loaded);
	GetMesh()->SetVisibility(!IsHidden(), true);
	return true;
}

void ACBJQOperativeCharacter::OverrideWeaponSpec(const FCBJQWeaponSpec& NewSpec)
{
	WeaponSpec = NewSpec;
	AmmoInMagazine = FMath::Min(AmmoInMagazine, WeaponSpec.MagazineSize);
}

bool ACBJQOperativeCharacter::ImportWeaponOverrideJson(const FString& JsonText, FString& OutError)
{
	const bool bOk = WeaponSpec.ApplyOverrideJson(JsonText, OutError);
	if (bOk) AmmoInMagazine = WeaponSpec.MagazineSize;
	return bOk;
}

FCBJQCastOwnership ACBJQOperativeCharacter::MakeCurrentOwnership() const
{
	FCBJQCastOwnership Own;
	Own.OperatorSlotIndex = BoundSlotIndex;
	Own.CharacterId = BoundCharacterId;
	Own.DamageSnapshot = WeaponSpec.Damage; // 开火瞬间快照，不随后续切人/隐藏改变
	if (const UWorld* W = GetWorld())
	{
		if (const UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>()) Own.TeamId = Team->TeamState.TeamId;
	}
	return Own;
}

void ACBJQOperativeCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	const float TargetFOV = bIsAiming ? AimingFOV : BaseFOV;
	const float TargetArm = bIsAiming ? AimingArmLength : TargetArmLengthConfig;
	CameraComponent->SetFieldOfView(FMath::FInterpTo(CameraComponent->FieldOfView, TargetFOV, DeltaSeconds, AimInterpSpeed));
	CameraBoom->TargetArmLength = FMath::FInterpTo(CameraBoom->TargetArmLength, TargetArm, DeltaSeconds, AimInterpSpeed);
	GetCharacterMovement()->MaxWalkSpeed = bIsRushing ? RushMoveSpeed : BaseMoveSpeed;

	if (bIsReloading && Now >= ReloadEndWorldTime)
	{
		bIsReloading = false;
		AmmoInMagazine = WeaponSpec.MagazineSize;
	}

	if (bSkillMoveLockApplied && Now >= SkillMoveLockEndWorldTime)
	{
		bSkillMoveLockApplied = false;
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}

	if (bDrawFallbackCapsule && !GetMesh()->GetSkeletalMeshAsset() && !IsHidden())
	{
		DrawDebugCapsule(GetWorld(), GetActorLocation(), GetCapsuleComponent()->GetScaledCapsuleHalfHeight(), GetCapsuleComponent()->GetScaledCapsuleRadius(), FQuat::Identity, FColor::Cyan, false, -1.f, 0, 1.5f);
	}
}

void ACBJQOperativeCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	PlayerInputComponent->BindAxis(TEXT("MoveForward"), this, &ACBJQOperativeCharacter::MoveForward);
	PlayerInputComponent->BindAxis(TEXT("MoveRight"), this, &ACBJQOperativeCharacter::MoveRight);
	PlayerInputComponent->BindAxis(TEXT("Turn"), this, &ACBJQOperativeCharacter::OnTurn);
	PlayerInputComponent->BindAxis(TEXT("LookUp"), this, &ACBJQOperativeCharacter::OnLookUp);

	PlayerInputComponent->BindAction(TEXT("Fire"), IE_Pressed, this, &ACBJQOperativeCharacter::OnFire);
	PlayerInputComponent->BindAction(TEXT("Aim"), IE_Pressed, this, &ACBJQOperativeCharacter::OnAimPressed);
	PlayerInputComponent->BindAction(TEXT("Aim"), IE_Released, this, &ACBJQOperativeCharacter::OnAimReleased);
	PlayerInputComponent->BindAction(TEXT("Dodge"), IE_Pressed, this, &ACBJQOperativeCharacter::OnDodge);
	PlayerInputComponent->BindAction(TEXT("Jump"), IE_Pressed, this, &ACBJQOperativeCharacter::OnJumpKey); // LeftControl
	PlayerInputComponent->BindAction(TEXT("Rush"), IE_Pressed, this, &ACBJQOperativeCharacter::OnRushPressed);
	PlayerInputComponent->BindAction(TEXT("Rush"), IE_Released, this, &ACBJQOperativeCharacter::OnRushReleased);
	PlayerInputComponent->BindAction(TEXT("Reload"), IE_Pressed, this, &ACBJQOperativeCharacter::StartReload);
	PlayerInputComponent->BindAction(TEXT("Skill2"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSkill2Normal); // E
	PlayerInputComponent->BindAction(TEXT("Skill3"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSkill3Burst); // Q -> SupperSkill
	PlayerInputComponent->BindAction(TEXT("Switch_F"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot0);
	PlayerInputComponent->BindAction(TEXT("Switch_B"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot1);
	PlayerInputComponent->BindAction(TEXT("Switch_C"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot2);
	PlayerInputComponent->BindAction(TEXT("BackSkill1"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSkill1);
	PlayerInputComponent->BindAction(TEXT("BackSkill2"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSkill2);
	PlayerInputComponent->BindAction(TEXT("BackSkill3"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSkill3);
	PlayerInputComponent->BindAction(TEXT("BackSuperSkill1"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSuperSkill1);
	PlayerInputComponent->BindAction(TEXT("BackSuperSkill2"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSuperSkill2);
	PlayerInputComponent->BindAction(TEXT("BackSuperSkill3"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSuperSkill3);
	PlayerInputComponent->BindAction(TEXT("BunkerInteract"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBunkerInteract);
	PlayerInputComponent->BindAction(TEXT("SceneInteraction"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSceneInteraction);
	PlayerInputComponent->BindAction(TEXT("Map"), IE_Pressed, this, &ACBJQOperativeCharacter::OnMapAction);
	PlayerInputComponent->BindAction(TEXT("HideAllUI"), IE_Pressed, this, &ACBJQOperativeCharacter::OnHideAllUI);
	PlayerInputComponent->BindAction(TEXT("PauseGame"), IE_Pressed, this, &ACBJQOperativeCharacter::OnPauseGame);
	// 故意不绑定 SupportSkillL / SupportSkillR：原作 PC 键 None 且 bAllowKeyboard=false。
}

void ACBJQOperativeCharacter::MoveForward(float Value) { AddMovementInput(GetActorForwardVector(), Value); }
void ACBJQOperativeCharacter::FireOnceForTest() { OnFire(); }
void ACBJQOperativeCharacter::MoveForwardForTest(float Value) { MoveForward(Value); }
void ACBJQOperativeCharacter::MoveRight(float Value) { AddMovementInput(GetActorRightVector(), Value); }
void ACBJQOperativeCharacter::OnTurn(float Value) { AddControllerYawInput(Value); }
void ACBJQOperativeCharacter::OnLookUp(float Value) { AddControllerPitchInput(Value); }

void ACBJQOperativeCharacter::OnFire()
{
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (Now < NextFireWorldTime) { LastActionMessage = TEXT("射击间隔未到（sandbox FireInterval）"); return; }
	if (bIsReloading) { LastActionMessage = TEXT("换弹中"); return; }
	if (AmmoInMagazine <= 0) { StartReload(); return; }

	UWorld* W = GetWorld();
	if (!W) return;
	--AmmoInMagazine;
	NextFireWorldTime = Now + WeaponSpec.FireInterval; // PreFireTime=0.04 不冒充射速间隔

	const FVector Start = CameraComponent->GetComponentLocation();
	const FVector End = Start + CameraComponent->GetForwardVector() * WeaponSpec.Range;
	TArray<FHitResult> Hits;
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(CBJQ3DLineTrace), false, this);
	W->LineTraceMultiByChannel(Hits, Start, End, ECC_Visibility, QueryParams); // 真实3D世界+角色遮挡

	FVector ImpactPoint = End;
	for (const FHitResult& Hit : Hits)
	{
		AActor* HitActor = Hit.GetActor();
		if (!HitActor || HitActor == this) continue;
		if (ImpactPoint.Equals(End)) ImpactPoint = Hit.ImpactPoint;
		UGameplayStatics::ApplyDamage(HitActor, WeaponSpec.Damage, GetController(), this, UDamageType::StaticClass());
		break; // 取首个遮挡命中；穿透规则不在本期原型内
	}
	if (bDrawDebugBallistics)
	{
		DrawDebugLine(W, Start, ImpactPoint, FColor::Yellow, false, 1.5f, 0, 2.f);
		DrawDebugPoint(W, ImpactPoint, 10.f, FColor::Red, false, 2.f);
	}
	// 记录本次弹道所有权快照，外部投射物/持续效果可复用同一结构。
	FCBJQCastOwnership Own = MakeCurrentOwnership();
	if (UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>()) Team->RecordCastOwnership(Own);
	LastActionMessage = FString::Printf(TEXT("开火命中点(%.0f,%.0f,%.0f)，余弹%d"), ImpactPoint.X, ImpactPoint.Y, ImpactPoint.Z, AmmoInMagazine);
}

void ACBJQOperativeCharacter::StartReload()
{
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (bIsReloading || AmmoInMagazine >= WeaponSpec.MagazineSize) return;
	bIsReloading = true;
	ReloadEndWorldTime = Now + WeaponSpec.ReloadDuration; // 不用 AutoReloadDelayTime 冒充总换弹时长
	ReportMessage(FString::Printf(TEXT("开始换弹，时长%.2fs(sandbox_placeholder)"), WeaponSpec.ReloadDuration));
}

void ACBJQOperativeCharacter::OnDodge()
{
	// SpaceBar=闪避。临时用冲量实现（非原作翻滚技能链），FightPower -50 为候选证据默认可配置。
	if (UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr)
	{
		FString Reason;
		const int32 Slot = Team->GetActiveSlot();
		if (!Team->TeamState.SpendResource(Slot, ECBJQResourceKind::FightPower, DodgeFightPowerCost, Reason))
		{
			ReportMessage(TEXT("闪避拒绝：") + Reason);
			return;
		}
	}
	FVector Dir = GetLastMovementInputVector();
	if (Dir.SizeSquared() < 0.01f) Dir = GetActorForwardVector();
	LaunchCharacter(Dir.GetSafeNormal() * DodgeImpulseSpeed, true, false);
	ReportMessage(TEXT("临时闪避冲量已触发，扣除FightPower"));
}

void ACBJQOperativeCharacter::OnSwitchSlot0() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(0, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSwitchSlot1() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(1, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSwitchSlot2() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(2, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSkill2Normal() { HandleCastRequest(ECBJQSkillSlotKind::Normal); }
void ACBJQOperativeCharacter::OnSkill3Burst() { HandleCastRequest(ECBJQSkillSlotKind::Burst); }

void ACBJQOperativeCharacter::HandleCastRequest(ECBJQSkillSlotKind Kind)
{
	UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	if (!Team) return;
	const int32 Slot = Team->GetActiveSlot();
	FCBJQSkillCastResult R = Team->TryCastSkill(Slot, Kind, 1);
	if (R.bSuccess)
	{
		if (Kind == ECBJQSkillSlotKind::Normal || Kind == ECBJQSkillSlotKind::Burst)
		{
			const FCBJQSkillDef& Def = Kind == ECBJQSkillSlotKind::Normal ? Team->TeamState.Slots[Slot].NormalSkill : Team->TeamState.Slots[Slot].BurstSkill;
			// 原型未加载原作蒙太奇资产，提交后在此显式推进动作完成通知；bCanMove=false 的移动锁按动作时长而非CD。
			if (Def.CDType == ECBJQCDType::CastSuccess)
			{
				FString NotifyReason;
				Team->NotifyCastSuccess(Slot, Kind, R.Handle, NotifyReason);
			}
			if (!Def.bCanMove)
			{
				SkillMoveLockEndWorldTime = Team->GetNow() + Def.GetCastLockDuration();
				bSkillMoveLockApplied = true;
				GetCharacterMovement()->DisableMovement();
			}
		}
	}
	ReportMessage(R.Reason);
}

void ACBJQOperativeCharacter::OnBackSkillKey(int32 BackSkillIndex0To2)
{
	if (UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr)
	{
		FString Reason;
		Team->TryCastBackSkillByKeyIndex(BackSkillIndex0To2, Reason);
		ReportMessage(Reason);
	}
}

void ACBJQOperativeCharacter::OnPauseGame()
{
	if (Cast<APlayerController>(GetController())) UGameplayStatics::SetGamePaused(this, !UGameplayStatics::IsGamePaused(this));
}

void ACBJQOperativeCharacter::ReportMessage(const FString& Msg)
{
	LastActionMessage = Msg;
	UE_LOG(LogTemp, Display, TEXT("[CBJQ] Slot%d(%s): %s"), BoundSlotIndex, *BoundCharacterId, *Msg);
}
