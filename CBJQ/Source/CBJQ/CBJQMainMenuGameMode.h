#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CBJQMainMenu.h"
#include "CBJQMainMenuGameMode.generated.h"

class UCBJQMainWidget;
class ACameraActor;
class ACBJQOperativeCharacter;
class UTexture2D;

/**
 * Offline main lobby map (/Game/Maps/L_Main) game mode.
 * 3D board character (default girl001 + default outfit, idle loop) with a fixed camera; UCBJQMainWidget
 * draws the original-style lobby UI: player info bar, function buttons (作战 -> /Game/Maps/L_M5_Mission,
 * 角色/时装 panel over 10 units, 宿舍 -> /Game/Maps/L_House_Girl001, settings: back to login / quit,
 * other buttons marked 未开放), board-character click cycles existing idle/interaction clips.
 * Switches: -CBJQMainUnit=<unit|index>, -CBJQMainOutfit=<skin|index>, -CBJQMainPreset=<rolepanel|setting>,
 * -CBJQMainSim=<level|role|setting|touch|dorm|unit|outfit> -CBJQMainSimDelay=<f>,
 * -CBJQMainShot=<png> [-CBJQMainShotDelay=<f>].
 */
UCLASS()
class CBJQ_API ACBJQMainMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACBJQMainMenuGameMode();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	int32 GetSelectedUnitIndex() const { return UnitIndex; }
	int32 GetSelectedOutfitIndex() const { return OutfitIndex; }
	bool IsRolePanelOpen() const { return bRolePanelOpen; }
	bool IsSettingPanelOpen() const { return bSettingPanelOpen; }
	const FString& GetToastText() const { return ToastText; }
	double GetToastUntil() const { return ToastUntil; }
	double GetWallNow() const;
	const FString& GetVersionText() const { return Version; }
	UTexture2D* GetPortraitTexture(int32 UnitIdx) const;
	UTexture2D* GetAvatarTexture() const { return AvatarTexture; }

	void HandleAction(CBJQMain::EAction Action);
	void CycleUnit(int32 Delta);
	void CycleOutfit(int32 Delta);
	void SelectUnit(int32 Index, const TCHAR* Source);
	void SelectOutfit(int32 Index, const TCHAR* Source);
	void TouchRole();
	void SetRolePanelOpen(bool bOpen);
	void SetSettingPanelOpen(bool bOpen);
	void OnLevelPressed();
	void OnDormPressed();
	void OnBackToLogin();
	void OnQuit();
	void OnUnavailable(CBJQMain::EAction Action);

	UPROPERTY() TObjectPtr<UCBJQMainWidget> MainWidget;
	UPROPERTY() TObjectPtr<ACBJQOperativeCharacter> BoardChar;

protected:
	int32 UnitIndex = 0;
	int32 OutfitIndex = 0;
	bool bRolePanelOpen = false;
	bool bSettingPanelOpen = false;
	FString ToastText;
	double ToastUntil = -1.0;
	FString Version;
	FString ShotPath;
	float ShotDelay = 6.f;
	bool bShotTaken = false;
	FString SimInput;
	float SimDelay = 1.5f;
	bool bSimDone = false;
	double WallStart = 0.0;
	double QuitAtWall = -1.0;
	bool bLevelOpenRequested = false;
	TArray<FString> AnimSuffixes;
	int32 TouchAnimIdx = 0;

	UPROPERTY() TObjectPtr<ACameraActor> MainCamera;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> PortraitTextures;
	UPROPERTY() TObjectPtr<UTexture2D> AvatarTexture;

	void SpawnBoardCharacter();
	void ApplySelection(const TCHAR* Source);
	void SetToast(const FString& Text, float Sec = 2.f);
	void OpenMap(const FString& Map, const TCHAR* Why);
};
