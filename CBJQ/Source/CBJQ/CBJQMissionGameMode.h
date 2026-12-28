#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CBJQMission.h"
#include "CBJQEnemy.h"
#include "CBJQMissionGameMode.generated.h"

class UCBJQHUDWidget;
class USoundBase;
class ACameraActor;

UCLASS()
class CBJQ_API ACBJQMissionGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACBJQMissionGameMode();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY() FCBJQMissionRules Mission;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") TArray<TObjectPtr<ACBJQEnemy>> Enemies;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") TObjectPtr<ACBJQEnemy> BossEnemy;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") TObjectPtr<UCBJQHUDWidget> HUDWidget;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 Kills = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 ShotsFired = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 ShotHits = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 SkillCasts = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 SwitchCount = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 DamageEvents = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 WaveSpawns = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 AudioEvents = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") float DamageTaken = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") float LastHitFeedbackTime = -100.f;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") bool bHudVisible = true;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") bool bAutoPlay = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 LightingPreset = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") FString RunLabel;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") bool bDemoMode = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") FString DemoId;
	UPROPERTY() TArray<FVector> DemoSpawnPoints;
	UPROPERTY() TArray<FVector> DemoStageSpawnPoints;
	UPROPERTY() TArray<int32> DemoStagePointStarts;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") bool bDemoConfigLoaded = false;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 MaterialSlotsChecked = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 MaterialFallbackCount = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 MaterialCheckedActors = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 MaterialPresetSlotsSwapped = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 MaterialPresetFailedLoads = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 VisualCharactersApplied = 0;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") TArray<FString> VisualCharacterStates;
	UPROPERTY(BlueprintReadOnly, Category="CBJQ|Mission") int32 VFXSpawnedCount = 0;

	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") int32 GetAliveEnemyCount() const;
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") void NotifyEnemyDamaged(ACBJQEnemy* Enemy, float RawDamage, float HealthLoss);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") void NotifyEnemyKilled(ACBJQEnemy* Enemy);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") void ApplyPlayerDamage(float Amount, FVector SourceLocation, ECBJQEnemyType SourceType);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") ACBJQEnemy* SpawnEnemy(ECBJQEnemyType Type, FVector Location, bool bBoss);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") void ApplyLightingPreset(int32 Preset);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") int32 ApplyMaterialPreset(int32 Preset);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") int32 ApplyStylePreset(int32 Preset);
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") FString GetLightingPresetLabel() const;
	UFUNCTION(BlueprintCallable, Category="CBJQ|Mission") FString DebugGetMissionState() const;
	void NotifyVFXSpawned() { ++VFXSpawnedCount; }
	bool IsPresetShotMode() const { return bPresetShotMode; }

protected:
	FVector ArenaOrigin = FVector(-6700.f, 17500.f, 0.f);
	double StartWallTime = 0.0;
	double LastAutoFireTime = -1.0;
	double LastAutoSwitchTime = -1.0;
	double LastAutoSkillTime = -1.0;
	double LastAutoGrantTime = -1.0;
	double LastAutoBurstTime = -1.0;
	int32 LastAmmo = -1;
	int32 AutoSlot = 0;
	bool bTeamReady = false;
	bool bReportWritten = false;
	double QuitAtWall = -1.0;
	double LastAutoLogTime = -1.0;
	double LastFlankTime = -1.0;
	int32 FlankIndex = 0;
	FString ReportPath;
	FString PresetShotPath;
	FString HudShotPath;
	bool bPresetShotMode = false;
	bool bPendingHouseOpen = false;
	bool bPresetShotCaptured = false;
	bool bPresetShotSceneReady = false;
	bool bHudShotCaptured = false;
	// Experimental face/head close-up modifier for -CBJQPresetShot (-CBJQPresetCloseup=...).
	FString CloseupTarget;
	bool bCloseupMode = false;
	double CloseupSceneWall = 0.0;
	bool bCloseupAnimsFrozen = false;
	bool bCloseupCameraReady = false;
	bool bCloseupPixelsLogged = false;
	FVector CloseupFaceCenter = FVector::ZeroVector;
	float CloseupFaceHeight = 0.f;
	FString CloseupLabel;
	// Experimental eye-level close-up (degrees of backward actor pitch, 0 = off) and
	// preset-mode frame-time log (-CBJQPresetFrameLog=<path>, off by default).
	float CloseupEyeLiftDeg = 0.f;
	bool bFrameLogEnabled = false;
	FString FrameLogPath;
	double FrameLogLastWall = 0.0;
	TArray<float> FrameLogSamplesMs;
	int32 CurrentDemoStage = -1;
	UPROPERTY() TObjectPtr<ACameraActor> PresetCamera;
	UPROPERTY() TMap<FString, TObjectPtr<USoundBase>> Sounds;

	void AutoPlayTick(float DeltaSeconds);
	void ApplyTeamVisuals();
	void SetupPresetCamera();
	void PreparePresetShotScene();
	void FreezeCloseupAnims();
	void SetupCloseupCamera();
	void LogCloseupPixels();
	void WriteFrameLog();
	bool LoadDemoSliceConfig(const FString& InDemoId);
	void SpawnMissionWave();
	void PlayCue(const FString& Name, bool bCount = true);
	void WriteReportAndQuit(float Delay);
	void WriteReport();
};
