#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CBJQTrainingTarget.generated.h"

class UStaticMeshComponent;

// 灰盒训练靶：只做可验证的受伤/归属记录，不冒充原作敌人 AI。
UCLASS()
class CBJQ_API ACBJQTrainingTarget : public AActor
{
	GENERATED_BODY()

public:
	ACBJQTrainingTarget();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Target") TObjectPtr<UStaticMeshComponent> MeshComp;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Target") float MaxHealth = 100.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Target") float Health = 100.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Target") int32 HitCount = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Target") int32 LastHitSlot = -1;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Target") FString LastHitCharacterId;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Target") float LastDamage = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Target") bool bDead = false;

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, class AController* EventInstigator, AActor* DamageCauser) override;

	UFUNCTION(BlueprintCallable, Category="CBJQ|Target")
	void ResetTarget();
};
