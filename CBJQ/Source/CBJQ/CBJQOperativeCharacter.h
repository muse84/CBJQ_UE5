#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "CBJQTypes.h"
#include "CBJQOperativeCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;

UCLASS()
class CBJQ_API ACBJQOperativeCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ACBJQOperativeCharacter();

	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Camera") TObjectPtr<USpringArmComponent> CameraBoom;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="CBJQ|Camera") TObjectPtr<UCameraComponent> CameraComponent;

	// 450 来源：安卡 TargetArmLength 已证。FOV 90 是引擎默认/显式配置，不宣称原作已证。
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float TargetArmLengthConfig = 450.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float BaseFOV = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float AimingFOV = 65.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float AimingArmLength = 300.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Camera") float AimInterpSpeed = 12.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float BaseMoveSpeed = 600.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float RushMoveSpeed = 900.f; // sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float DodgeImpulseSpeed = 1200.f; // 临时冲量实现 sandbox_placeholder
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Move") float DodgeFightPowerCost = 50.f; // 候选证据默认，可配置覆盖

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Weapon") FCBJQWeaponSpec WeaponSpec;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Weapon") bool bDrawDebugBallistics = true; // 开发开关：弹着点+弹道线
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="CBJQ|Weapon") bool bDrawFallbackCapsule = true;

	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") int32 BoundSlotIndex = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") FString BoundCharacterId;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") int32 AmmoInMagazine = 24;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|State") FString LastActionMessage;

	void BindOperativeSlot(int32 SlotIndex, const FString& CharacterId);
	void SetSlotPresentationActive(bool bActive);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Visual") bool SetOperativeMeshFromSoftPath(const FString& SoftObjectPath);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void FireOnceForTest();
	UFUNCTION(BlueprintCallable, Category="CBJQ|Debug") void MoveForwardForTest(float Value);

	void OverrideWeaponSpec(const FCBJQWeaponSpec& NewSpec);
	bool ImportWeaponOverrideJson(const FString& JsonText, FString& OutError);
	FCBJQCastOwnership MakeCurrentOwnership() const;

protected:
	bool bIsAiming = false;
	bool bIsRushing = false;
	bool bIsReloading = false;
	bool bSkillMoveLockApplied = false;
	double NextFireWorldTime = -1.0;
	double ReloadEndWorldTime = -1.0;
	double SkillMoveLockEndWorldTime = -1.0;

	void MoveForward(float Value);
	void MoveRight(float Value);
	void OnTurn(float Value);
	void OnLookUp(float Value);
	void OnFire();
	void OnAimPressed() { bIsAiming = true; }
	void OnAimReleased() { bIsAiming = false; }
	void OnDodge();
	void OnJumpKey() { Jump(); } // LeftControl=跳跃（原作映射）
	void OnRushPressed() { bIsRushing = true; }
	void OnRushReleased() { bIsRushing = false; }
	void StartReload();

	void OnSwitchSlot0();
	void OnSwitchSlot1();
	void OnSwitchSlot2();
	void OnSkill2Normal();
	void OnSkill3Burst();
	void OnBackSkillKey(int32 BackSkillIndex0To2);
	void OnBackSkill1() { OnBackSkillKey(0); }
	void OnBackSkill2() { OnBackSkillKey(1); }
	void OnBackSkill3() { OnBackSkillKey(2); }
	void OnBackSuperSkill1() { LastActionMessage = TEXT("Alt+1后台大招接口预留：首期未自动绑Support/Burst伤害逻辑"); }
	void OnBackSuperSkill2() { LastActionMessage = TEXT("Alt+2后台大招接口预留"); }
	void OnBackSuperSkill3() { LastActionMessage = TEXT("Alt+3后台大招接口预留"); }
	void OnBunkerInteract() { LastActionMessage = TEXT("BunkerInteract(T)已绑定，掩体交互逻辑待实现"); }
	void OnSceneInteraction() { LastActionMessage = TEXT("SceneInteraction(F)已绑定，场景交互逻辑待实现"); }
	void OnMapAction() { LastActionMessage = TEXT("Map(G)已绑定"); }
	void OnHideAllUI() { LastActionMessage = TEXT("HideAllUI(H)已绑定"); }
	void OnPauseGame();

	void HandleCastRequest(ECBJQSkillSlotKind Kind);
	void ReportMessage(const FString& Msg);
};
