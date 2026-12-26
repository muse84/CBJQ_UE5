#include "CBJQEnemy.h"
#include "CBJQOperativeCharacter.h"
#include "CBJQMissionGameMode.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "UObject/ConstructorHelpers.h"
#include "Materials/MaterialInterface.h"

ACBJQEnemy::ACBJQEnemy()
{
	PrimaryActorTick.bCanEverTick = true;
	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	RootComponent = Capsule;
	Capsule->InitCapsuleSize(42.f, 92.f);
	Capsule->SetCollisionProfileName(TEXT("Pawn"));
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Capsule->SetGenerateOverlapEvents(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	VisualComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VisualComp"));
	VisualComp->SetupAttachment(Capsule);
	VisualComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	VisualComp->SetRelativeLocation(FVector(0.f, 0.f, 0.f));
	if (Cube.Succeeded()) VisualComp->SetStaticMesh(Cube.Object);

	HeadComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeadComp"));
	HeadComp->SetupAttachment(Capsule);
	HeadComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Sphere.Succeeded()) HeadComp->SetStaticMesh(Sphere.Object);

	LegsComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LegsComp"));
	LegsComp->SetupAttachment(Capsule);
	LegsComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Cube.Succeeded()) LegsComp->SetStaticMesh(Cube.Object);

	WeaponComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WeaponComp"));
	WeaponComp->SetupAttachment(Capsule);
	WeaponComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Cube.Succeeded()) WeaponComp->SetStaticMesh(Cube.Object);

	ShieldComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShieldComp"));
	ShieldComp->SetupAttachment(Capsule);
	ShieldComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Cube.Succeeded()) ShieldComp->SetStaticMesh(Cube.Object);

	AccentComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AccentComp"));
	AccentComp->SetupAttachment(Capsule);
	AccentComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Cube.Succeeded()) AccentComp->SetStaticMesh(Cube.Object);

	MonsterMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("MonsterMesh"));
	MonsterMesh->SetupAttachment(Capsule);
	MonsterMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MonsterMesh->SetVisibility(false);
	MonsterMesh->SetRelativeLocation(FVector(0.f, 0.f, -92.f));
}

void ACBJQEnemy::InitEnemy(ECBJQEnemyType InType, bool bInBoss)
{
	EnemyType = InType;
	bBoss = bInBoss;
	Rules = FCBJQEnemyRules::Get(InType);
	MaxHealth = Rules.MaxHealth * (bBoss ? 1.6f : 1.f);
	Health = MaxHealth;
	MaxShield = Rules.MaxShield * (bBoss ? 1.5f : 1.f);
	Shield = MaxShield;
	const float B = bBoss ? 1.35f : 1.f;
	auto Part = [B](UStaticMeshComponent* C, const FVector& S, const FVector& L, const FRotator& R = FRotator::ZeroRotator)
	{
		if (!C) return;
		C->SetRelativeScale3D(S * B);
		C->SetRelativeLocation(L * B);
		C->SetRelativeRotation(R);
	};
	Part(VisualComp, FVector(0.72f, 0.42f, 0.92f), FVector(0.f, 0.f, 0.f));
	Part(HeadComp, FVector(0.30f, 0.30f, 0.34f), FVector(0.f, 0.f, 62.f));
	Part(LegsComp, FVector(0.46f, 0.30f, 0.52f), FVector(0.f, 0.f, -56.f));
	Part(AccentComp, FVector(0.26f, 0.30f, 0.05f), FVector(10.f, 0.f, 64.f));
	if (InType == ECBJQEnemyType::Melee)
	{
		Part(WeaponComp, FVector(0.08f, 0.08f, 0.90f), FVector(34.f, 20.f, 22.f), FRotator(18.f, 0.f, 22.f));
		Part(ShieldComp, FVector(0.24f, 0.34f, 0.45f), FVector(-28.f, 0.f, 18.f));
	}
	else if (InType == ECBJQEnemyType::ShieldElite)
	{
		Part(WeaponComp, FVector(0.58f, 0.08f, 0.12f), FVector(42.f, 18.f, 12.f));
		Part(ShieldComp, FVector(0.06f, 0.62f, 0.95f), FVector(48.f, 0.f, 0.f));
	}
	else
	{
		Part(WeaponComp, FVector(0.80f, 0.08f, 0.10f), FVector(42.f, 18.f, 12.f));
		Part(ShieldComp, FVector(0.24f, 0.34f, 0.45f), FVector(-28.f, 0.f, 18.f));
	}

	const TCHAR* BodyPath = InType == ECBJQEnemyType::Melee ? TEXT("/Game/CBJQ/Enemies/M_Enemy_Melee.M_Enemy_Melee")
		: InType == ECBJQEnemyType::ShieldElite ? TEXT("/Game/CBJQ/Enemies/M_Enemy_Shield.M_Enemy_Shield")
		: TEXT("/Game/CBJQ/Enemies/M_Enemy_Ranged.M_Enemy_Ranged");
	UMaterialInterface* BodyMat = LoadObject<UMaterialInterface>(nullptr, BodyPath);
	UMaterialInterface* AccentMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/CBJQ/Enemies/M_Enemy_Accent.M_Enemy_Accent"));
	if (BodyMat)
	{
		if (VisualComp) VisualComp->SetMaterial(0, BodyMat);
		if (HeadComp) HeadComp->SetMaterial(0, BodyMat);
		if (LegsComp) LegsComp->SetMaterial(0, BodyMat);
	}
	if (AccentMat)
	{
		if (WeaponComp) WeaponComp->SetMaterial(0, AccentMat);
		if (AccentComp) AccentComp->SetMaterial(0, AccentMat);
		if (ShieldComp) ShieldComp->SetMaterial(0, InType == ECBJQEnemyType::ShieldElite ? AccentMat : (BodyMat ? BodyMat : AccentMat));
	}
	VisualVariant = FString::Printf(TEXT("%s%s"),
		InType == ECBJQEnemyType::Melee ? TEXT("Melee") : InType == ECBJQEnemyType::ShieldElite ? TEXT("ShieldElite") : TEXT("Ranged"),
		bBoss ? TEXT("_Boss") : TEXT(""));

	// Each archetype prefers a real skeleton exported from the read-only pack; primitives remain the fallback.
	const bool bUseMon005 = InType == ECBJQEnemyType::Ranged;
	const bool bUseMon001 = InType == ECBJQEnemyType::Melee;
	const TCHAR* ModelPath = bUseMon001
		? TEXT("/Game/CBJQ/Enemies/mon001/mon001_body01_skm/SkeletalMeshes/mon001_body01_skm.mon001_body01_skm")
		: (InType == ECBJQEnemyType::ShieldElite
			? TEXT("/Game/CBJQ/Enemies/boss002/boss002_body01_skm/SkeletalMeshes/boss002_body01_skm.boss002_body01_skm")
			: TEXT("/Game/CBJQ/Enemies/mon005/mon005_skm/SkeletalMeshes/mon005_skm.mon005_skm"));
	if (MonsterMesh)
	{
		if (USkeletalMesh* MonsterAsset = LoadObject<USkeletalMesh>(nullptr, ModelPath))
		{
			MonsterMesh->SetSkeletalMeshAsset(MonsterAsset);
			// boss002 is authored as a giant (~7.3m wide, 4.8m tall); mon001 ~2.0m, mon005 ~1.7m.
			// Normalise every prototype to a human-scale enemy (Boss keeps a slightly larger frame).
			const bool bUseBoss002 = InType == ECBJQEnemyType::ShieldElite;
			const float ModelScale = bUseBoss002 ? (bBoss ? 0.55f : 0.36f) : (bUseMon001 ? 0.85f : 0.95f);
			MonsterMesh->SetRelativeScale3D(FVector(ModelScale));
			MonsterMesh->SetRelativeLocation(FVector(0.f, 0.f, bBoss ? -100.f : (bUseBoss002 ? -89.f : -92.f)));
			MonsterBaseRelLoc = MonsterMesh->GetRelativeLocation();
			MonsterBaseRelRot = FRotator::ZeroRotator;
			MonsterBaseScale = ModelScale;
			WalkPhase = 0.f;
			HitReactUntil = 0.0;
			MonsterMesh->SetVisibility(true);
			for (UStaticMeshComponent* PartComp : { VisualComp.Get(), HeadComp.Get(), LegsComp.Get(), WeaponComp.Get(), ShieldComp.Get(), AccentComp.Get() })
			{
				if (PartComp) PartComp->SetVisibility(false);
			}
			// Imported MICs are reparented to M_Enemy_Textured by m5_build_assets.py (real _d/_n/_r/_a maps).
			// Keep those textured materials; only fill null/default engine slots with the archetype palette.
			const int32 NumMonsterSlots = MonsterMesh->GetNumMaterials();
			for (int32 SlotIdx = 0; SlotIdx < NumMonsterSlots; ++SlotIdx)
			{
				UMaterialInterface* Existing = MonsterMesh->GetMaterial(SlotIdx);
				bool bNeedsFallback = (Existing == nullptr);
				if (Existing)
				{
					const FString MatName = Existing->GetName();
					bNeedsFallback = MatName.Contains(TEXT("WorldGridMaterial"))
						|| MatName.Contains(TEXT("DefaultMaterial"))
						|| MatName.Contains(TEXT("MI_Fallback"));
				}
				if (bNeedsFallback)
				{
					UMaterialInterface* SlotMat = (SlotIdx == 0) ? BodyMat : AccentMat;
					if (!SlotMat) SlotMat = BodyMat ? BodyMat : AccentMat;
					if (SlotMat) MonsterMesh->SetMaterial(SlotIdx, SlotMat);
				}
			}
			FString SlotMatLog;
			for (int32 SlotIdx = 0; SlotIdx < NumMonsterSlots; ++SlotIdx)
			{
				UMaterialInterface* M = MonsterMesh->GetMaterial(SlotIdx);
				SlotMatLog += FString::Printf(TEXT("%d:%s "), SlotIdx, M ? *M->GetName() : TEXT("<null>"));
			}
			UE_LOG(LogTemp, Display, TEXT("CBJQ_ENEMY_MATS variant=%s slots=%d mats=%s"), *VisualVariant, NumMonsterSlots, *SlotMatLog);
			const TCHAR* ModelTag = bUseMon001 ? TEXT("mon001") : (InType == ECBJQEnemyType::ShieldElite ? TEXT("boss002") : TEXT("mon005"));
			VisualVariant = FString::Printf(TEXT("%s%s_%s"),
				InType == ECBJQEnemyType::Melee ? TEXT("Melee") : InType == ECBJQEnemyType::ShieldElite ? TEXT("ShieldElite") : TEXT("Ranged"),
				bBoss ? TEXT("_Boss") : TEXT(""), ModelTag);
		}
	}
	NextNavTime = 0.0;
}

float ACBJQEnemy::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (bDead || DamageAmount <= 0.f) return 0.f;
	const float Applied = FCBJQEnemyRules::ApplyDamage(Health, Shield, DamageAmount);
	HitCount++;
	if (Health > 0.f && GetWorld()) HitReactUntil = GetWorld()->GetTimeSeconds() + 0.22;
	if (const ACBJQOperativeCharacter* Ch = Cast<ACBJQOperativeCharacter>(DamageCauser)) LastHitSlot = Ch->BoundSlotIndex;
	if (ACBJQMissionGameMode* GM = GetWorld() ? Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()) : nullptr)
	{
		GM->NotifyEnemyDamaged(this, DamageAmount, Applied);
	}
	if (Health <= 0.f)
	{
		bDead = true;
		Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (ACBJQMissionGameMode* GM = GetWorld() ? Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()) : nullptr) GM->NotifyEnemyKilled(this);
		SetActorHiddenInGame(true);
		SetActorTickEnabled(false);
		// Keep the actor allocated (hidden) for the rest of the session: avoids dangling pointers in
		// GameMode/HUD arrays and GC churn while background workers are still finishing tasks.
	}
	return Applied;
}

void ACBJQEnemy::BuildPath(const FVector& Goal, double Now)
{
	NextNavTime = Now + 0.5;
	PathPoints.Reset();
	PathIndex = 0;
	UNavigationSystemV1* Nav = UNavigationSystemV1::GetCurrent(GetWorld());
	if (!Nav) return;
	FNavLocation Projected;
	bNavProjected = Nav->ProjectPointToNavigation(GetActorLocation(), Projected, FVector(300.f, 300.f, 300.f));
	if (!bNavProjected) return;
	ANavigationData* NavData = Nav->GetDefaultNavDataInstance(FNavigationSystem::DontCreate);
	if (!NavData) return;
	FPathFindingQuery Query(this, *NavData, Projected.Location, Goal);
	Query.SetAllowPartialPaths(true);
	const FPathFindingResult Result = Nav->FindPathSync(Query);
	++NavPathQueries;
	if (Result.IsSuccessful() && Result.Path.IsValid())
	{
		for (const FNavPathPoint& P : Result.Path->GetPathPoints()) PathPoints.Add(P.Location);
		if (PathPoints.Num() > 0 && FVector::DistSquared2D(PathPoints[0], Projected.Location) < 10000.f) PathIndex = 1;
	}
}

void ACBJQEnemy::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bDead || !GetWorld()) return;
	const double Now = GetWorld()->GetTimeSeconds();
	APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	const FVector MyLoc = GetActorLocation();
	const FVector Goal = PlayerPawn ? PlayerPawn->GetActorLocation() : MyLoc;
	const float Dist = FVector::Dist2D(MyLoc, Goal);

	if (Now >= NextNavTime) BuildPath(Goal, Now);
	FVector MoveDir = (Goal - MyLoc).GetSafeNormal2D();
	if (PathPoints.IsValidIndex(PathIndex))
	{
		FVector Way = PathPoints[PathIndex];
		if (FVector::Dist2D(MyLoc, Way) < 60.f) { ++PathIndex; if (PathPoints.IsValidIndex(PathIndex)) Way = PathPoints[PathIndex]; }
		MoveDir = (Way - MyLoc).GetSafeNormal2D();
	}

	const bool bMelee = EnemyType == ECBJQEnemyType::Melee;
	bool bMovedThisTick = false;
	if (bMelee || EnemyType == ECBJQEnemyType::ShieldElite || Dist > Rules.PreferredRange)
	{
		if (Dist > (bMelee ? 120.f : 260.f))
		{
			const FVector NewLoc = MyLoc + MoveDir * Rules.MoveSpeed * DeltaSeconds;
			SetActorLocation(NewLoc, true);
			bMovedThisTick = true;
		}
	}
	// Face the player for readability.
	if (PlayerPawn && Dist > 1.f)
	{
		const FRotator Look = (Goal - MyLoc).Rotation();
		SetActorRotation(FRotator(0.f, Look.Yaw, 0.f));
	}
	if (Dist <= Rules.AttackRange && Now >= NextAttackTime && PlayerPawn)
	{
		// Cover actually matters: no attack through blocking geometry.
		FHitResult Obstacle;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(CBJQEnemyLOS), false, this);
		const bool bBlocked = GetWorld()->LineTraceSingleByChannel(Obstacle, MyLoc + FVector(0.f, 0.f, 50.f), Goal + FVector(0.f, 0.f, 40.f), ECC_Visibility, Q)
			&& Obstacle.GetActor() != PlayerPawn;
		if (!bBlocked)
		{
			NextAttackTime = Now + Rules.AttackInterval;
			++AttackCount;
			if (ACBJQMissionGameMode* GM = Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()))
			{
				GM->ApplyPlayerDamage(Rules.AttackDamage * (bBoss ? 1.25f : 1.f), MyLoc, EnemyType);
			}
		}
	}

	// Visual-only presentation: the imported glTF monster meshes have no skeletal animation clips, so
	// add a light walk bob/sway while advancing and a brief lean/scale pop when hit. This never feeds
	// back into movement, targeting or collision.
	if (MonsterMesh && MonsterMesh->IsVisible())
	{
		FVector RelLoc = MonsterBaseRelLoc;
		FRotator RelRot = MonsterBaseRelRot;
		float Scale = MonsterBaseScale;
		if (bMovedThisTick)
		{
			WalkPhase += DeltaSeconds * 8.5f;
			RelLoc.Z += FMath::Sin(WalkPhase * 2.f) * 1.8f;
			RelRot.Roll = FMath::Sin(WalkPhase) * 3.0f;
			RelRot.Pitch = FMath::Sin(WalkPhase * 2.f) * 1.5f;
		}
		else
		{
			// Stationary breathing / weight shift (component-level only; glTF enemies have no anim clips).
			// Shield elites breathe slower with a smaller, more planted sway.
			const bool bElite = EnemyType == ECBJQEnemyType::ShieldElite;
			BreathPhase += DeltaSeconds * (bElite ? 1.85f : 2.15f);
			IdleSwayPhase += DeltaSeconds * (bElite ? 0.72f : 0.95f);
			const float BreathAmp = bElite ? 0.42f : 0.70f;
			const float SwayAmp = bElite ? 0.55f : 0.95f;
			RelLoc.Z += FMath::Sin(BreathPhase) * BreathAmp;
			RelRot.Roll += FMath::Sin(IdleSwayPhase) * SwayAmp;
			RelRot.Pitch += FMath::Sin(BreathPhase * 0.93f + 0.4f) * (bElite ? 0.30f : 0.50f);
			RelLoc.Y += FMath::Sin(IdleSwayPhase * 0.87f) * (bElite ? 0.25f : 0.55f);
		}
		const float HitAlpha = HitReactUntil > Now ? FMath::Clamp(static_cast<float>((HitReactUntil - Now) / 0.22), 0.f, 1.f) : 0.f;
		if (HitAlpha > 0.f)
		{
			RelRot.Pitch -= 6.f * HitAlpha;
			RelRot.Roll += 8.f * HitAlpha;
			Scale *= 1.f + 0.03f * HitAlpha;
		}
		MonsterMesh->SetRelativeLocationAndRotation(RelLoc, RelRot);
		MonsterMesh->SetRelativeScale3D(FVector(Scale));
	}
}
