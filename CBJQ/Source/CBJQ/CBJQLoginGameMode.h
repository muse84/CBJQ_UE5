#pragma once

#include "CoreMinimal.h"
#include "CBJQLoginSpine.h"
#include "UObject/StrongObjectPtr.h"
#include "GameFramework/GameModeBase.h"
#include "CBJQLoginFlow.h"
#include "CBJQLoginGameMode.generated.h"

class UCBJQLoginWidget;
class ACameraActor;
class ASkeletalMeshActor;
class UTexture2D;
class UTexture;
class UMediaPlayer;
class UMediaTexture;
class FCBJQLoginSpineInstance;

/**
 * Offline login map (/Game/Maps/L_Login) game mode.
 * Shows UCBJQLoginWidget over a 3D scene (existing girl001/002/007 mesh playing <girl>_ui_login01),
 * runs the offline state machine (Login -> Connecting -> Logined) and opens /Game/Maps/L_M5_Mission.
 * Switches: r.CBJQ.Login (default 1), -CBJQNoLogin, -CBJQLoginAuto, -CBJQLoginPresetState=<Login|Connecting|Notice|ConnectFail>,
 * -CBJQLoginConnectSec=<f>, -CBJQLoginGirl=<girl001|girl002|girl007>, -CBJQLoginShot=<png> [-CBJQLoginShotDelay=<f>].
 */
UCLASS()
class CBJQ_API ACBJQLoginGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACBJQLoginGameMode();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	CBJQLogin::EState GetLoginState() const { return State; }
	const FString& GetAccountText() const { return AccountText; }
	FString GetVersionText() const { return Version; }
	double GetWallNow() const;
	/** Current background: original login video (MediaTexture) or the selected original version key art. */
	UTexture* GetActiveBGTexture() const;
	UTexture2D* GetLogoTexture() const { return LogoTexture; }
	bool IsBGVideo() const { return bBGIsVideo; }
	const FString& GetBGKey() const { return BGKey; }
	void CycleLoginBG(int32 Delta);
	/** Original Spine animation playback for versions that have Spine data (route A): ordered layers (bottom -> top). */
	FCBJQLoginSpineInstance* GetSpine() const { return SpineInstances.Num() > 0 ? SpineInstances[0] : nullptr; }
	const TArray<FCBJQLoginSpineInstance*>& GetSpineLayers() const { return SpineInstances; }
	/** Bottom static background picture for the active version (original Bg/ art, drawn under the Spine layers). */
	UTexture2D* GetBgImageTexture() const { return BgImageTexture; }
	const FString& GetBgImageName() const { return BgImageName; }

	/** True when -CBJQFullLogin is given (legacy offline login form); default is the simplified click-to-enter start screen. */
	bool IsFullLogin() const { return bFullLogin; }
	/** Single-shot enter request from click / Enter / Space on the simplified start screen. */
	void OnEnterRequested(const TCHAR* Source);
	bool HasEnterRequested() const { return bEnterRequested; }
	void OnStartPressed();
	void OnSwitchAccountPressed();
	void OnNoticePressed();
	void OnCloseDialogPressed();
	void OnQuitPressed();
	bool AppendAccountChar(TCHAR Ch);
	void BackspaceAccountChar();

	UPROPERTY() TObjectPtr<UCBJQLoginWidget> LoginWidget;

protected:
	CBJQLogin::EState State = CBJQLogin::EState::Login;
	FString AccountText;
	FString Version;
	FString GirlId = TEXT("girl001");
	FString PresetStateName;
	FString ShotPath;
	bool bAuto = false;
	bool bFullLogin = false;
	bool bEnterRequested = false;
	bool bSimSent = false;
	FString SimInput;
	bool bHoldConnecting = false;
	bool bShotTaken = false;
	bool bLevelOpenRequested = false;
	double WallStart = 0.0;
	double ConnectStartWall = 0.0;
	double ConnectEndWall = 0.0;
	double QuitAtWall = -1.0;
	UPROPERTY() TObjectPtr<UTexture2D> BackgroundTexture;
	UPROPERTY() TObjectPtr<UTexture2D> LogoTexture;
	UPROPERTY() TObjectPtr<UTexture2D> LogoWideTexture;
	UPROPERTY() TObjectPtr<UMediaPlayer> MediaPlayer;
	UPROPERTY() TObjectPtr<UMediaTexture> MediaTexture;
	int32 BGIndex = 0;
	TArray<int32> SpineBGIndexes;
	bool bBGIsVideo = false;
	FString BGKey;
	void ApplyLoginBG(int32 Index);
	void LoadLoginLogo();
	UPROPERTY() TObjectPtr<UTexture2D> SpineTexture;
	UPROPERTY() TObjectPtr<UTexture2D> BgImageTexture;
	FString BgImageName;
	TMap<FString, CBJQLogin::FSpineVersionSpec> SpineSpecs;
	FString SpineRoot;
	FString SpineBgRoot;
	TArray<FCBJQLoginSpineInstance*> SpineInstances;
	void LoadSpineRegistry();
	void ClearSpine();
	UPROPERTY() TObjectPtr<ACameraActor> LoginCamera;
	UPROPERTY() TObjectPtr<ASkeletalMeshActor> BodyActor;
	UPROPERTY() TObjectPtr<ASkeletalMeshActor> FaceActor;

	void StartConnecting(double Now, const TCHAR* Source);
	void OpenMainMap();
	void SpawnScene();
	void SetState(CBJQLogin::EState NewState, const FString& Why);
	bool bSceneSpawned = false;
	// fix4: loaded-version cache (LRU, up to 5) + neighbor preload + frame cap
	struct FBGEntry
	{
		TStrongObjectPtr<UTexture2D> BgImage;
		FString BgImageName;
		FString Anims;
		TArray<FCBJQLoginSpineInstance*> Layers;
		~FBGEntry();
	};
	TMap<FString, TSharedPtr<FBGEntry>> BGCache;
	TArray<FString> BGCacheOrder;
	void StoreActiveToCache();
	bool BuildBGEntry(const FString& Key, const CBJQLogin::FSpineVersionSpec& Spec, FBGEntry& OutEntry, FString& OutError);
	struct FBGPreloadTask
	{
		FString Key;
		int32 Index = 0;
		TAtomic<bool> bDone{false};
		bool bOk = false;
		double BgMs = 0.0;
		int32 BgW = 0;
		int32 BgH = 0;
		FString BgName;
		TArray<uint8> BgRaw;
		TArray<FCBJQSpinePrepared> Layers;
	};
	TSharedPtr<FBGPreloadTask> PreloadTask;
	double PreloadActivateWall = 0.0;
	double PreloadNextAllowedWall = 0.0;
	int32 PreloadDirCursor = 1;
	bool bPreloadEnabled = true;
	void StartPreloadTask(const FString& Key, int32 Index, const CBJQLogin::FSpineVersionSpec& Spec);
	void FinalizePreloadTask();
	TSharedPtr<FBGPreloadTask> FinalizeTask;
	TSharedPtr<FBGEntry> FinalizeEntry;
	int32 FinalizeStage = 0;
	double FinalizeT0 = 0.0;
	void StepFinalize();
	int32 BGGeneration = 0;
	int32 FinalizeGen = -1;
	void EvictCacheLRU();
	FString SwitchSeq;
	int32 SwitchStep = 0;
	double SwitchNextWall = 0.0;
	double SwitchInterval = 0.7;
	int32 SwitchRepeats = 1;
	int32 SwitchRepeatLeft = 1;
	bool bLastLoadCached = false;
	float PrevMaxFPS = 0.f;
	bool bFPSCapped = false;
	void RestoreFrameCap();
	TArray<float> PerfFrameMs;
	double PerfPrevTickWall = 0.0;
	// fix3 perf stats (logged every 5s while in login)
	double PerfLastWall = 0.0;
	int32 PerfFrames = 0;
	int32 PerfPaintLast = 0;
	double PerfAdvMsSum = 0.0;
	int32 PerfAdvCount = 0;
};
