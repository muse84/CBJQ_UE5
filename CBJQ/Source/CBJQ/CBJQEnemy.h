#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CBJQEnemy.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;
class USkeletalMeshComponent;

UENUM(BlueprintType)
enum class ECBJQEnemyType : uint8 { Ranged, Melee, ShieldElite };

// Prototype enemy tuning: marked sandbox_placeholder (not claimed as original game data).
struct FCBJQEnemyRules
{
	float MaxHealth = 80.f;
	float MaxShield = 0.f;
	float MoveSpeed = 220.f;
	float AttackDamage = 6.f;
	float AttackInterval = 1.2f;
	float AttackRange = 1800.f;
	float PreferredRange = 1200.f;
	bool bIsElite = false;

	static FCBJQEnemyRules Get(ECBJQEnemyType Type)
	{
		FCBJQEnemyRules R;
		if (Type == ECBJQEnemyType::Ranged) { R.MaxHealth = 80.f; R.MoveSpeed = 210.f; R.AttackDamage = 2.f; R.AttackInterval = 2.0f; R.AttackRange = 2000.f; R.PreferredRange = 1250.f; }
		else if (Type == ECBJQEnemyType::Melee) { R.MaxHealth = 120.f; R.MoveSpeed = 340.f; R.AttackDamage = 4.f; R.AttackInterval = 1.8f; R.AttackRange = 170.f; R.PreferredRange = 100.f; }
		else { R.MaxHealth = 260.f; R.MaxShield = 120.f; R.MoveSpeed = 190.f; R.AttackDamage = 6.f; R.AttackInterval = 2.2f; R.AttackRange = 420.f; R.PreferredRange = 320.f; R.bIsElite = true; }
		return R;
	}
	// Shield absorbs first; returns applied damage (health loss excluding shield).
	static float ApplyDamage(float& Health, float& Shield, float Amount)
	{
		if (Amount <= 0.f || Health <= 0.f) return 0.f;
		float Left = Amount;
		if (Shield > 0.f)
		{
			const float Absorbed = FMath::Min(Shield, Left);
			Shield -= Absorbed;
			Left -= Absorbed;
		}
		const float HealthLoss = FMath::Min(Health, Left);
		Health -= HealthLoss;
		return HealthLoss;
	}
};

UCLASS()
class CBJQ_API ACBJQEnemy : public AActor
{
	GENERATED_BODY()

public:
	ACBJQEnemy();
	virtual void Tick(float DeltaSeconds) override;
	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, class AController* EventInstigator, AActor* DamageCauser) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UStaticMeshComponent> VisualComp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UStaticMeshComponent> HeadComp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UStaticMeshComponent> LegsComp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UStaticMeshComponent> WeaponComp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UStaticMeshComponent> ShieldComp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<UStaticMeshComponent> AccentComp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Enemy") TObjectPtr<USkeletalMeshComponent> MonsterMesh;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") FString VisualVariant;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") ECBJQEnemyType EnemyType = ECBJQEnemyType::Ranged;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") bool bBoss = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") float Health = 80.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") float MaxHealth = 80.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") float Shield = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") float MaxShield = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") bool bDead = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") int32 HitCount = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") bool bNavProjected = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") int32 NavPathQueries = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") int32 AttackCount = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Enemy") int32 LastHitSlot = -1;

	UFUNCTION(BlueprintCallable, Category="CBJQ|Enemy")
	void InitEnemy(ECBJQEnemyType InType, bool bInBoss);

protected:
	FCBJQEnemyRules Rules;
	double NextAttackTime = 0.0;
	double NextNavTime = 0.0;
	int32 PathIndex = 0;
	TArray<FVector> PathPoints;
	// Visual-only presentation state for the textured glTF monster mesh (no skeletal animation assets exist).
	FVector MonsterBaseRelLoc = FVector(0.f, 0.f, -92.f);
	FRotator MonsterBaseRelRot = FRotator::ZeroRotator;
	float MonsterBaseScale = 0.95f;
	float WalkPhase = 0.f;
	float BreathPhase = 0.f;
	float IdleSwayPhase = 0.f;
	double HitReactUntil = 0.0;

	void BuildPath(const FVector& Goal, double Now);
};
