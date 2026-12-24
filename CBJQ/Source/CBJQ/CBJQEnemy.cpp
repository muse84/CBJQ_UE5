#include "CBJQEnemy.h"
#include "CBJQOperativeCharacter.h"
#include "CBJQMissionGameMode.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "UObject/ConstructorHelpers.h"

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

	VisualComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VisualComp"));
	VisualComp->SetupAttachment(Capsule);
	VisualComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	VisualComp->SetRelativeLocation(FVector(0.f, 0.f, -6.f));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded()) VisualComp->SetStaticMesh(Cube.Object);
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
	if (VisualComp)
	{
		const FVector Scale = InType == ECBJQEnemyType::ShieldElite ? FVector(1.35f, 1.35f, 1.9f) : InType == ECBJQEnemyType::Melee ? FVector(0.75f, 0.75f, 1.7f) : FVector(0.65f, 0.65f, 1.75f);
		VisualComp->SetRelativeScale3D(Scale * (bBoss ? 1.35f : 1.f));
	}
	NextNavTime = 0.0;
}

float ACBJQEnemy::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (bDead || DamageAmount <= 0.f) return 0.f;
	const float Applied = FCBJQEnemyRules::ApplyDamage(Health, Shield, DamageAmount);
	HitCount++;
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
	if (bMelee || EnemyType == ECBJQEnemyType::ShieldElite || Dist > Rules.PreferredRange)
	{
		if (Dist > (bMelee ? 120.f : 260.f))
		{
			const FVector NewLoc = MyLoc + MoveDir * Rules.MoveSpeed * DeltaSeconds;
			SetActorLocation(NewLoc, true);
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
}
