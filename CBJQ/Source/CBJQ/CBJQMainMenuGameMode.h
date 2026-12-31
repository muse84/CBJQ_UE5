#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CBJQMainMenu.h"
#include "CBJQMainMenuGameMode.generated.h"

class UCBJQMainWidget;
class ACameraActor;
class ACBJQOperativeCharacter;
class UTexture2D;
class UMaterialInstanceDynamic;
class ASkyLight;

/**
 * Offline main lobby map (/Game/Maps/L_Main) game mode (v2: original lobby look).
 * 3D board character (full-body, right 55-70% of screen) stands in front of an original main-lobby background
 * picture (UI/Picture/Main/icon_main_bg001_1080 by default, texture parameter 'BG' on the map's MainBGPlane,
 * B cycles 001/002/G001..G014). UCBJQMainWidget draws the original-style UI with exported Mainnew2 sprite art:
 * player info bar, icon function column, 作战 (yellow battle button) / 宿舍 banners, role/outfit panel with
 * unit portraits, settings dialog, unavailable entries as dimmed icons.
 * Switches: -CBJQMainUnit=<unit|index>, -CBJQMainOutfit=<skin|index>, -CBJQMainBg=<001|002|G001..G014>,
 * -CBJQMainPreset=<rolepanel|setting>, -CBJQMainSim=<level|role|setting|touch|dorm|unit|outfit|bg>,
 * -CBJQMainSimDelay=<f>, -CBJQMainShot=<png> [-CBJQMainShotDelay=<f>].
 * Lookdev round switches (docs/LOOKDEV.md; runtime-only, defaults keep existing behavior):
 * -CBJQMainShotNoUI, -CBJQMainCamPreset=<full|half|face>, -CBJQMainFillScale=<f>,
 * -CBJQMainFreezePose=<t> (anim + idle life frozen at t seconds),
 * -CBJQMainFaceClip=<suffix> (runtime face anim suffix override; body idle unchanged).
 * Lookdev round 02 (space & contact): -CBJQMainContactShadow=<strength> (0=off default, runtime-only soft
 * radial contact-shadow plane under the character's feet; strength multiplies base opacity 0.55, clamped 0..1).
 * Lookdev round 03 (outfit & equipment): -CBJQMainOutfitWeaponMetallic=<0..1> (0=off default, runtime-only MID on
 * the lobby weapon slot overriding scalar Metallic of MI_wp04a_a001a_inst; nothing is saved back to assets).
 * Lookdev round 03b (leather vs cloth): -CBJQMainOutfitLeatherRoughness=<0..1> (0=off default, runtime-only MIDs on
 * the two leather slots MI_UpgradePBR_girl001_part01_inst / _inst_2 overriding scalar Roughness only; nothing saved).
 * Lookdev round 04 (hair & eyes): -CBJQMainOutfitHairRoughness=<0..1> (0=off default, runtime-only MIDs on the three
 * hair slots girl001_hair01_inst / _inst_2 / _shadow_inst overriding scalar Roughness only; nothing saved).
 * Lookdev round 05 (skin): -CBJQMainSkinSubsurface=<0..1> (0=off default, runtime-only MIDs on the three lobby skin
 * slots face01_inst / face01_inst_2 / body00_inst overriding scalar SubsurfaceStrength only; nothing saved).
 * Lookdev round 05b (skin specular): -CBJQMainSkinSpecular=<0..1> (0=off default, runtime-only MIDs on the same three
 * lobby skin slots overriding scalar Specular only; nothing saved).
 * Lookdev round 06 (performance): -CBJQMainPerfLog (default off; samples wall tick-to-tick frame intervals from
 * 3.0s until the shot and logs one CBJQ_MAIN perf line at shot time; no assets, no default changes).
 * Lookdev round 07 (environment light): -CBJQMainEnvLight=<0..4> (0 = off default, nothing spawned; runtime-only
 * Movable ASkyLight using SLS_CapturedScene, spawned at 1.5s at the viewer position, RecaptureSky() once;
 * nothing saved back to the map or assets).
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
	/** Original main-lobby sprite (exported Mainnew2 atlas crop, /Game/CBJQ/MainUI/Icons/<Name>), cached. */
	UTexture2D* GetIcon(const FString& Name);
	/** Original UI font faces: body (HarmonyOS Sans SC Medium) / title (HYZhengYuan-55W); nullptr -> default font. */
	UObject* GetFontFace(bool bTitle) const;
	const FString& GetBgKey() const { return BgKey; }
	void CycleBackground(int32 Delta);
	void ApplyBackground(const FString& Key);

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
	FString BgKey = TEXT("001");
	FVector BaseMeshRelLocation = FVector::ZeroVector;
	FRotator BaseMeshRelRotation = FRotator::ZeroRotator;
	int32 LobbyMatApplied = 0;

	// Lookdev round switches (docs/LOOKDEV.md): runtime-only overrides, nothing is saved back to assets.
	bool bShotNoUI = false;
	FString CamPreset = TEXT("full");
	float FillScale = 1.f;
	float FreezePoseTime = -1.f;
	FString FaceClip;
	int32 LookdevFillMatched = 0;
	bool bLookdevCamApplied = false;
	// Round 02: contact shadow under the feet (0 = off, runtime-only spawned plane + MID + transient texture).
	float ContactShadowStrength = 0.f;
	bool bLookdevSpaceApplied = false;
	float ContactShadowOpacityApplied = 0.f;
	// Round 03: weapon (equipment) Metallic scalar override (0 = off, runtime-only MID; nothing saved).
	float OutfitWeaponMetallic = 0.f;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> OutfitWeaponMID;
	// Round 03b: leather slot Roughness scalar override (0 = off, runtime-only MIDs; nothing saved).
	float OutfitLeatherRoughness = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitLeatherMIDs;
	// Round 04: hair slot Roughness scalar override (0 = off, runtime-only MIDs; nothing saved).
	float OutfitHairRoughness = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitHairMIDs;
	// Round 05: skin slot SubsurfaceStrength scalar override (0 = off, runtime-only MIDs; nothing saved).
	float OutfitSkinSubsurface = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinMIDs;
	// Round 05b: skin slot Specular scalar override (0 = off, runtime-only MIDs; nothing saved).
	float OutfitSkinSpecular = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinSpecularMIDs;
	// UE skin v2: skin slot RoughnessScale compensation for sRGB-decoded RoughC_weak masks (0 = off, runtime-only MIDs; nothing saved).
	float OutfitSkinRoughnessScale = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinRoughnessScaleMIDs;
	// UE skin v2b: skin v2 compensation preset (RoughnessScale + BloodStrength + OilStrength for sRGB-decoded masks; 0 = off, runtime-only MIDs; nothing saved).
	float OutfitSkinV2 = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinV2MIDs;
	// UE skin v2c: skin WarmTint vector override (blood warmth after permanent sRGB mask fix; 0 = off, runtime-only MIDs; nothing saved).
	float OutfitSkinWarmTint = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinWarmTintMIDs;
	// UE skin v2d: halve PoreTiling/FinePoreTiling on the skin slots so pore normals survive 1080p mip filtering (0 = off, runtime-only MIDs; nothing saved).
	float OutfitSkinPoreTiling = 0.f;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinPoreTilingMIDs;
	// UE skin v2e: PPV AutoExposureBias override (runtime-only, default off = no PPV change; parsed from -CBJQMainPpvExposureBias=<float>).
	float PpvExposureBiasOverride = 0.f;
	bool bPpvExposureBiasSet = false;
	bool bLookdevPpvOverrideApplied = false;
	int32 LookdevPpvOverrideApplied = 0;
	void ApplyLookdevPpvExposure();
	// UE skin v2f default: directional light intensity scale ON by default (0.7) for the lobby; -CBJQMainLightScale=<float> overrides (1 = legacy unscaled, 4.4/1.9/1.5/4.2/2.8/1.5).
	float LightScale = 0.7f;
	bool bLightScaleSet = false;
	bool bLightScaleExplicit = false;
	bool bLookdevLightScaleApplied = false;
	int32 LookdevLightScaleApplied = 0;
	void ApplyLookdevLightScale();
	// Round 06: optional frame-time logging (-CBJQMainPerfLog, default off; zero sampling when off).
	bool bPerfLog = false;
	double PerfLastSample = 0.0;
	TArray<double> PerfSamplesMs;
	// Round 07: runtime-only environment light (Movable SkyLight, SLS_CapturedScene); 0 = off, nothing spawned.
	float EnvLightIntensity = 0.f;
	bool bLookdevEnvApplied = false;
	UPROPERTY() TObjectPtr<ASkyLight> LookdevSkyLight;
	void ApplyLookdevFill();
	void ApplyLookdevCamera();
	void FreezeLookdevPose();
	void LogLookdevScene(bool bSceneLineOnly = false);
	void LogLookdevEnv(const TCHAR* Phase);
	void ApplyLookdevSpace();
	void ApplyLookdevEnv();

	UPROPERTY() TObjectPtr<ACameraActor> MainCamera;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> PortraitTextures;
	UPROPERTY() TObjectPtr<UTexture2D> AvatarTexture;
	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> IconCache;
	UPROPERTY() TObjectPtr<UTexture2D> BgTexture;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BgMID;
	UPROPERTY() TObjectPtr<AActor> ContactShadowActor;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ContactShadowMID;
	UPROPERTY() TObjectPtr<UTexture2D> ContactShadowTex;
	UPROPERTY() TObjectPtr<UObject> FontBody;
	UPROPERTY() TObjectPtr<UObject> FontTitle;
	TWeakObjectPtr<AActor> BgPlane;

	void SpawnBoardCharacter();
	void ApplySelection(const TCHAR* Source);
	/** Lobby-only material upgrade on the board character (R1-C SkinC weak MIs when present); never touches global assets. */
	void ApplyLobbyMaterials();
	void SetToast(const FString& Text, float Sec = 2.f);
	void OpenMap(const FString& Map, const TCHAR* Why);
	static TArray<FString> BackgroundKeys();
};
