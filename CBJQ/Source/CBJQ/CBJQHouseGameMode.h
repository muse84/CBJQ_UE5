#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CBJQHouse.h"
#include "CBJQHouseGameMode.generated.h"

class ACBJQOperativeCharacter;
class UCBJQHUDWidget;
class ACameraActor;

/** Dorm scene game mode for /Game/Maps/L_House_Girl001 (house_girl001). */
UCLASS()
class CBJQ_API ACBJQHouseGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACBJQHouseGameMode();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(BlueprintReadOnly, Category="CBJQ|House") TObjectPtr<ACBJQOperativeCharacter> HouseChar;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|House") TObjectPtr<UCBJQHUDWidget> HUDWidget;
	UPROPERTY() TObjectPtr<ACameraActor> HouseCamera;
	FCBJQHouseOutfitRes OutfitRes;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|House") FString StatusMessage;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|House") bool bReturnedToMain = false;

	CBJQHouse::FInteraction Interaction;

	bool IsInteractionPromptVisible() const { return Interaction.State == CBJQHouse::EInteractState::Idle && bNearInteractPoint; }
	FString GetDialogueText() const;
	FString GetStateText() const;
	void StartInteraction();
	void PressQteKey(bool bCorrect);

protected:
	FVector HouseSpawnLocation = FVector(-100.f, -60.f, 92.f);
	FVector InteractPointLocation = FVector(-100.f, 80.f, 100.f);
	float InteractRadius = 200.f;
	bool bNearInteractPoint = false;
	bool bOutfitUnlocked = true;
	FString HouseGirlId = TEXT("girl001");
	FString StageName;
	FString ShotPath;
	bool bShotTaken = false;
	bool bLoggedCam = false;
	double WallStart = 0.0;
	double StageStepTime = 0.0;
	bool bAutoStarted = false;
	bool bAutoQtePressed = false;
	double QuitAtWall = -1.0;

	void SpawnHouseCharacter();
	void ApplyHouseOutfit(const FCBJQHouseOutfitRes& R);
	void UpdateHouseAnims();
	void ReturnToMain();
};
