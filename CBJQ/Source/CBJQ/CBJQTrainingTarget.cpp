#include "CBJQTrainingTarget.h"

#include "CBJQOperativeCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

ACBJQTrainingTarget::ACBJQTrainingTarget()
{
	PrimaryActorTick.bCanEverTick = false;
	MeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MeshComp"));
	RootComponent = MeshComp;
	MeshComp->SetCollisionProfileName(TEXT("BlockAll"));
	MeshComp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded()) MeshComp->SetStaticMesh(CubeMesh.Object);
	SetActorScale3D(FVector(0.8f, 0.8f, 0.8f));
	Health = MaxHealth;
}

float ACBJQTrainingTarget::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (bDead || DamageAmount <= 0.f) return 0.f;
	const float Applied = FMath::Min(DamageAmount, Health);
	Health = FMath::Max(0.f, Health - DamageAmount);
	LastDamage = DamageAmount;
	HitCount++;
	if (const ACBJQOperativeCharacter* InstigatorCharacter = Cast<ACBJQOperativeCharacter>(DamageCauser))
	{
		LastHitSlot = InstigatorCharacter->BoundSlotIndex;
		LastHitCharacterId = InstigatorCharacter->BoundCharacterId;
	}
	else
	{
		LastHitSlot = -1;
		LastHitCharacterId.Reset();
	}
	bDead = Health <= 0.f;
	return Applied;
}

void ACBJQTrainingTarget::ResetTarget()
{
	Health = MaxHealth;
	bDead = false;
	LastDamage = 0.f;
}
