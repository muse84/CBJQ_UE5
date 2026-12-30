#include "CBJQMissionGameMode.h"
#include "CBJQHUDWidget.h"
#include "CBJQHouse.h"
#include "CBJQTeamSubsystem.h"
#include "CBJQOperativeCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "UnrealClient.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/PostProcessComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/App.h"
#include "HAL/PlatformTime.h"
#include "HAL/PlatformMisc.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Sound/SoundBase.h"
#include "NavigationSystem.h"
#include "Components/MeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "HAL/IConsoleManager.h"

namespace
{
	const FVector GPresetShotCamOffset(1100.f, -1400.f, 560.f);
	const FVector GPresetShotLookOffset(60.f, 0.f, 120.f);

	void CBJQSetCVar(const TCHAR* Name, const TCHAR* Value)
	{
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			V->Set(Value, ECVF_SetByGameSetting);
		}
	}
}

ACBJQMissionGameMode::ACBJQMissionGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
}

void ACBJQMissionGameMode::BeginPlay()
{
	Super::BeginPlay();
	UWorld* W = GetWorld();
	StartWallTime = FPlatformTime::Seconds();
	Mission.Start();
	for (TActorIterator<APlayerStart> It(W); It; ++It)
	{
		ArenaOrigin = It->GetActorLocation();
		break;
	}
	bAutoPlay = FParse::Param(FCommandLine::Get(), TEXT("CBJQAuto"));
	RunLabel = FPlatformMisc::GetEnvironmentVariable(TEXT("CBJQ_M5_LABEL"));
	if (RunLabel.IsEmpty()) RunLabel = TEXT("run");
	FParse::Value(FCommandLine::Get(), TEXT("CBJQReport="), ReportPath);
	float TimeScale = 1.f;
	FParse::Value(FCommandLine::Get(), TEXT("CBJQTimeScale="), TimeScale);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQLighting="), LightingPreset);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQDemo="), DemoId);
	if (!DemoId.IsEmpty())
	{
		bDemoMode = true;
		LoadDemoSliceConfig(DemoId);
	}
	FParse::Value(FCommandLine::Get(), TEXT("CBJQPresetShot="), PresetShotPath);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQHudShot="), HudShotPath);
	if (!PresetShotPath.IsEmpty())
	{
		bPresetShotMode = true;
		bAutoPlay = false;
		bHudVisible = false;
	}
	// Experimental close-up camera only exists as a modifier of -CBJQPresetShot. Without a shot path
	// (and without the switch) the preset path and all gameplay code are unchanged.
	FParse::Value(FCommandLine::Get(), TEXT("CBJQPresetCloseup="), CloseupTarget);
	CloseupTarget.TrimStartAndEndInline();
	bCloseupMode = bPresetShotMode && !CloseupTarget.IsEmpty();
	if (bCloseupMode)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_ARMED target=%s preset=%d"), *CloseupTarget, LightingPreset);
	}
	else if (!CloseupTarget.IsEmpty())
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_CLOSEUP_IGNORED target=%s reason=needs_CBJQPresetShot"), *CloseupTarget);
		CloseupTarget.Reset();
	}
	// Eye-level close-up modifier: -CBJQPresetCloseupEye=<deg> (bare flag = 30 deg) leans the
	// selected slot operative backward around the feet so the down-turned aim pose presents the
	// face/eyes to the camera. Only valid together with -CBJQPresetCloseup=slotN.
	if (bCloseupMode)
	{
		FString EyeLiftStr;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQPresetCloseupEye="), EyeLiftStr))
		{
			CloseupEyeLiftDeg = FCString::Atof(*EyeLiftStr);
		}
		else if (FParse::Param(FCommandLine::Get(), TEXT("CBJQPresetCloseupEye")))
		{
			CloseupEyeLiftDeg = 30.f;
		}
		if (CloseupEyeLiftDeg != 0.f)
		{
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_EYE_ARMED target=%s lift_deg=%.2f"), *CloseupTarget, CloseupEyeLiftDeg);
		}
	}
	// Preset-mode frame-time log (one wall-clock delta in ms per line). Off unless requested.
	if (bPresetShotMode)
	{
		FParse::Value(FCommandLine::Get(), TEXT("CBJQPresetFrameLog="), FrameLogPath);
		FrameLogPath.TrimStartAndEndInline();
		bFrameLogEnabled = !FrameLogPath.IsEmpty();
	}
	{
		FString HouseArg;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQHouse="), HouseArg) && !HouseArg.IsEmpty())
		{
			bPendingHouseOpen = true;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE_ENTER source=startup arg=%s target=%s"), *HouseArg, *CBJQHouse::EntryMapFor(HouseArg));
		}
	}
	ApplyStylePreset(LightingPreset);
	if (bAutoPlay && TimeScale > 0.f) UGameplayStatics::SetGlobalTimeDilation(W, TimeScale);
	for (const TCHAR* Name : { TEXT("SFX_Fire"), TEXT("SFX_Hit"), TEXT("SFX_Skill"), TEXT("SFX_Burst"), TEXT("SFX_Voice"),
		TEXT("SFX_Skill_Slot0"), TEXT("SFX_Skill_Slot1"), TEXT("SFX_Skill_Slot2"),
		TEXT("SFX_Burst_Slot0"), TEXT("SFX_Burst_Slot1"), TEXT("SFX_Burst_Slot2"),
		TEXT("SFX_Voice_Slot0"), TEXT("SFX_Voice_Slot1"), TEXT("SFX_Voice_Slot2") })
	{
		const FString Path = FString::Printf(TEXT("/Game/CBJQ/Audio/%s.%s"), Name, Name);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path)) Sounds.Add(Name, S);
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_BEGIN label=%s auto=%d origin=%s sounds=%d preset=%d matSwapped=%d"), *RunLabel, bAutoPlay ? 1 : 0, *ArenaOrigin.ToString(), Sounds.Num(), LightingPreset, MaterialPresetSlotsSwapped);
}

bool ACBJQMissionGameMode::LoadDemoSliceConfig(const FString& InDemoId)
{
	// DemoLevel slicing is data-first: the original map/task is cooked PAK content (cannot be
	// opened by this UE 5.9 project), so the extracted config drives the same flow on the
	// Area01 mission slice.
	const FString Path = FPaths::ProjectConfigDir() / (InDemoId + TEXT("_Slice.json"));
	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *Path))
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_DEMO_CONFIG_MISS %s"), *Path);
		return false;
	}
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid()) return false;
	const TSharedPtr<FJsonObject>* SliceObj = nullptr;
	if (!Root->TryGetObjectField(TEXT("slice"), SliceObj) || !SliceObj) return false;
	TSharedPtr<FJsonObject> Slice = *SliceObj;
	const float Duration = static_cast<float>(Slice->GetNumberField(TEXT("durationSeconds")));
	const float BossAt = static_cast<float>(Slice->GetNumberField(TEXT("bossSpawnSeconds")));
	const float Interval = static_cast<float>(Slice->GetNumberField(TEXT("waveIntervalSeconds")));
	const int32 MaxAlive = static_cast<int32>(Slice->GetNumberField(TEXT("maxAliveEnemies")));
	// Mission.Start() already ran above with defaults; override runtime pacing here.
	Mission.Configure(Duration, BossAt, Interval, MaxAlive);
	DemoSpawnPoints.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
	if (Slice->TryGetArrayField(TEXT("spawnPoints"), Points) && Points)
	{
		for (const TSharedPtr<FJsonValue>& V : *Points)
		{
			const TArray<TSharedPtr<FJsonValue>>* XYZ = nullptr;
			if (V.IsValid() && V->TryGetArray(XYZ) && XYZ && XYZ->Num() >= 3)
			{
				DemoSpawnPoints.Add(FVector((*XYZ)[0]->AsNumber(), (*XYZ)[1]->AsNumber(), (*XYZ)[2]->AsNumber()));
			}
		}
	}
	DemoStageSpawnPoints.Reset();
	DemoStagePointStarts.Reset();
	DemoStagePointStarts.Add(0);
	const TArray<TSharedPtr<FJsonValue>>* Stages = nullptr;
	if (Slice->TryGetArrayField(TEXT("spawnStages"), Stages) && Stages)
	{
		for (const TSharedPtr<FJsonValue>& StageVal : *Stages)
		{
			const TArray<TSharedPtr<FJsonValue>>* StagePoints = nullptr;
			if (StageVal.IsValid() && StageVal->TryGetArray(StagePoints) && StagePoints)
			{
				for (const TSharedPtr<FJsonValue>& V : *StagePoints)
				{
					const TArray<TSharedPtr<FJsonValue>>* XYZ = nullptr;
					if (V.IsValid() && V->TryGetArray(XYZ) && XYZ && XYZ->Num() >= 3)
					{
						DemoStageSpawnPoints.Add(FVector((*XYZ)[0]->AsNumber(), (*XYZ)[1]->AsNumber(), (*XYZ)[2]->AsNumber()));
					}
				}
			}
			DemoStagePointStarts.Add(DemoStageSpawnPoints.Num());
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_DEMO_STAGES stages=%d points=%d"), FMath::Max(0, DemoStagePointStarts.Num() - 1), DemoStageSpawnPoints.Num());
	bDemoConfigLoaded = true;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_DEMO_CONFIG id=%s path=%s duration=%.0f bossAt=%.0f interval=%.1f maxAlive=%d"), *InDemoId, *Path, Duration, BossAt, Interval, MaxAlive);
	return true;
}

int32 ACBJQMissionGameMode::GetAliveEnemyCount() const
{
	int32 N = 0;
	for (const ACBJQEnemy* E : Enemies) if (E && !E->bDead) ++N;
	return N;
}

void ACBJQMissionGameMode::NotifyEnemyDamaged(ACBJQEnemy* Enemy, float RawDamage, float HealthLoss)
{
	LastHitFeedbackTime = GetWorld()->GetTimeSeconds();
	PlayCue(TEXT("SFX_Hit"), false);
}

void ACBJQMissionGameMode::NotifyEnemyKilled(ACBJQEnemy* Enemy)
{
	if (!Enemy) return;
	++Kills;
	if (Enemy == BossEnemy || (Enemy && Enemy->bBoss))
	{
		Mission.NotifyBossDead();
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_BOSS_DEAD t=%.2f"), Mission.Elapsed);
	}
}

void ACBJQMissionGameMode::ApplyPlayerDamage(float Amount, FVector SourceLocation, ECBJQEnemyType SourceType)
{
	if (!Mission.IsActive() || Amount <= 0.f) return;
	UCBJQTeamSubsystem* Team = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>();
	if (!Team) return;
	++DamageEvents;
	DamageTaken += Amount;
	const int32 Active = Team->GetActiveSlot();
	if (Team->SlotActors.IsValidIndex(Active) && Team->SlotActors[Active])
	{
		// Visual-only face hit reaction; the state machine returns to the mission state afterwards.
		Team->SlotActors[Active]->NotifyFaceHit();
	}
	FCBJQOperativePersistentState* Slot = Team->GetSlotState(Active);
	if (Slot)
	{
		Slot->HP = FMath::Max(0.f, Slot->HP - Amount);
		if (Slot->HP <= 0.f)
		{
			int32 Next = -1;
			for (int32 i = 0; i < Team->TeamState.Slots.Num(); ++i)
			{
				const FCBJQOperativePersistentState* S = Team->GetSlotState(i);
				if (S && S->HP > 0.f) { Next = i; break; }
			}
			if (Next >= 0) { FText R; Team->SwitchToSlot(Next, R); }
			else { Mission.Fail(); WriteReportAndQuit(2.f); }
		}
	}
	PlayCue(TEXT("SFX_Hit"), false);
	UE_LOG(LogTemp, Verbose, TEXT("CBJQ_M5_PLAYER_DAMAGE %.1f total=%.1f"), Amount, DamageTaken);
}

ACBJQEnemy* ACBJQMissionGameMode::SpawnEnemy(ECBJQEnemyType Type, FVector Location, bool bBoss)
{
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACBJQEnemy* E = GetWorld()->SpawnActor<ACBJQEnemy>(ACBJQEnemy::StaticClass(), FTransform(Location), P);
	if (E)
	{
		E->InitEnemy(Type, bBoss);
		Enemies.Add(E);
		if (bBoss) BossEnemy = E;
	}
	return E;
}

void ACBJQMissionGameMode::SpawnMissionWave()
{
	const int32 W = Mission.WaveIndex;
	const ECBJQEnemyType Type = W % 3 == 1 ? ECBJQEnemyType::Ranged : W % 3 == 2 ? ECBJQEnemyType::Melee : ECBJQEnemyType::ShieldElite;
	if (Mission.bBossSpawned && !Mission.bBossDead && !BossEnemy)
	{
		const FVector BossLoc = ArenaOrigin + FVector(0.f, 900.f, -4.f);
		SpawnEnemy(ECBJQEnemyType::ShieldElite, BossLoc, true);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_BOSS_SPAWN t=%.2f loc=%s"), Mission.Elapsed, *BossLoc.ToString());
	}
	const float Angle = FMath::DegreesToRadians(static_cast<float>((W * 73) % 360));
	const float Radius = 850.f + (W % 3) * 220.f;
	FVector Loc;
	if (bDemoMode && DemoStageSpawnPoints.Num() > 0 && DemoStagePointStarts.Num() >= 2)
	{
		const int32 StageCount = DemoStagePointStarts.Num() - 1;
		const int32 Stage = FMath::Clamp(WaveSpawns / 12, 0, StageCount - 1);
		const int32 StageBegin = DemoStagePointStarts[Stage];
		const int32 StageEnd = DemoStagePointStarts[Stage + 1];
		const int32 StageSize = FMath::Max(1, StageEnd - StageBegin);
		Loc = DemoStageSpawnPoints[StageBegin + (WaveSpawns % StageSize)];
		Loc.Z += 10.f;
	}
	else if (bDemoMode && DemoSpawnPoints.Num() > 0)
	{
		Loc = DemoSpawnPoints[WaveSpawns % DemoSpawnPoints.Num()];
		Loc.Z += 10.f;
	}
	else
	{
		Loc = ArenaOrigin + FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, -4.f);
	}
	SpawnEnemy(Type, Loc, false);
	++WaveSpawns;
	UE_LOG(LogTemp, Verbose, TEXT("CBJQ_M5_WAVE %d type=%d t=%.2f"), W, static_cast<int32>(Type), Mission.Elapsed);
}

void ACBJQMissionGameMode::PlayCue(const FString& Name, bool bCount)
{
	if (!GetWorld()) return;
	FString Resolved = Name;
	if (Name == TEXT("SFX_Skill") || Name == TEXT("SFX_Burst") || Name == TEXT("SFX_Voice"))
	{
		if (UCBJQTeamSubsystem* Team = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>())
		{
			const int32 Slot = Team->GetActiveSlot();
			if (Slot >= 0 && Slot <= 2)
			{
				const FString SlotName = FString::Printf(TEXT("%s_Slot%d"), *Name, Slot);
				if (Sounds.Contains(SlotName)) Resolved = SlotName;
			}
		}
	}
	if (TObjectPtr<USoundBase>* S = Sounds.Find(Resolved))
	{
		if (*S)
		{
			UGameplayStatics::PlaySound2D(GetWorld(), *S, 0.5f);
			if (bCount) ++AudioEvents;
		}
	}
}

void ACBJQMissionGameMode::ApplyLightingPreset(int32 Preset)
{
	LightingPreset = Preset;
	UWorld* W = GetWorld();
	if (!W) return;
	const bool bRealistic = Preset == 0;
	const FLinearColor SunCol = bRealistic ? FLinearColor(1.f, 0.95f, 0.89f) : FLinearColor(1.f, 0.84f, 0.74f);
	const FLinearColor SkyCol = bRealistic ? FLinearColor(0.93f, 0.95f, 0.97f) : FLinearColor(0.72f, 0.75f, 0.82f);
	const FLinearColor FogCol = bRealistic ? FLinearColor(0.58f, 0.68f, 0.80f) : FLinearColor(0.24f, 0.22f, 0.26f);
	// Global render features: Lumen GI + Lumen reflections (software tracing), VSM, volumetric fog.
	CBJQSetCVar(TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("1"));
	CBJQSetCVar(TEXT("r.ReflectionMethod"), TEXT("1"));
	CBJQSetCVar(TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("1"));
	CBJQSetCVar(TEXT("r.Lumen.Reflections.Allow"), TEXT("1"));
	CBJQSetCVar(TEXT("r.Lumen.ScreenProbeGather.ScreenTraces"), TEXT("1"));
	CBJQSetCVar(TEXT("r.Lumen.Reflections.ScreenTraces"), TEXT("1"));
	// HWRT is an opt-in single-camera pilot only (-CBJQHWRT); DefaultEngine.ini stays software Lumen.
	const bool bHwrtPilot = FParse::Param(FCommandLine::Get(), TEXT("CBJQHWRT"));
	CBJQSetCVar(TEXT("r.Lumen.HardwareRayTracing"), bHwrtPilot ? TEXT("1") : TEXT("0"));
	if (bHwrtPilot)
	{
		// r.RayTracing is the master switch (project default 0); enabled only for this -CBJQHWRT run.
		CBJQSetCVar(TEXT("r.RayTracing"), TEXT("1"));
		CBJQSetCVar(TEXT("r.Lumen.HardwareRayTracing.LightingMode"), TEXT("1"));
		CBJQSetCVar(TEXT("r.Lumen.HardwareRayTracing.Reflections"), TEXT("1"));
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_LIGHTING preset=%d hwrt_pilot=%d"), Preset, bHwrtPilot ? 1 : 0);
	CBJQSetCVar(TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"), bRealistic ? TEXT("8") : TEXT("16"));
	CBJQSetCVar(TEXT("r.Shadow.Virtual.Enable"), TEXT("1"));
	CBJQSetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), bRealistic ? TEXT("-1.0") : TEXT("-0.5"));
	CBJQSetCVar(TEXT("r.VolumetricFog"), TEXT("1"));
	CBJQSetCVar(TEXT("r.VolumetricFog.GridPixelSize"), bRealistic ? TEXT("8") : TEXT("16"));
	CBJQSetCVar(TEXT("r.VolumetricFog.GridSizeZ"), bRealistic ? TEXT("64") : TEXT("32"));
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(It->GetLightComponent());
		if (!C) continue;
		// The maps carry a key sun and a weak sky-fill directional light; do not drive both as a sun.
		FString LightLabel = It->GetName();
#if WITH_EDITOR
		LightLabel = It->GetActorLabel();
#endif
		if (LightLabel.Contains(TEXT("Fill")))
		{
			// DSH tuned fill: warm bounce for morning daylight, cool sky bounce for neon dusk.
			C->SetIntensity(bRealistic ? 1.3f : 0.60f);
			C->SetLightColor(bRealistic ? FLinearColor(0.96f, 0.94f, 0.90f) : FLinearColor(0.62f, 0.66f, 0.80f));
			It->SetActorRotation(FRotator(-18.f, -132.f, 0.f));
			C->SetCastShadows(false);
			C->SetCastVolumetricShadow(false);
			C->SetVolumetricScatteringIntensity(0.f);
		}
		else
		{
			// Sun angles / intensity / source angle follow DSH Area01 levels (ue_build_level.py).
			C->SetIntensity(bRealistic ? 5.0f : 4.4f);
			C->SetLightColor(SunCol);
			It->SetActorRotation(FRotator(bRealistic ? -28.f : -24.f, bRealistic ? -58.f : -122.f, 0.f));
			C->SetLightSourceAngle(bRealistic ? 1.6f : 2.2f);
			C->SetCastShadows(true);
			C->SetCastVolumetricShadow(true);
			C->SetVolumetricScatteringIntensity(bRealistic ? 1.0f : 0.8f);
			C->SetDynamicShadowDistanceMovableLight(bRealistic ? 12000.f : 9000.f);
			C->SetAtmosphereSunLight(true);
		}
	}
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (USkyLightComponent* C = It->GetLightComponent())
		{
			C->SetRealTimeCapture(true);
			C->SetIntensity(bRealistic ? 2.35f : 0.80f);
			C->SetLightColor(SkyCol);
			C->SetLowerHemisphereColor(FLinearColor(0.04f, 0.04f, 0.05f));
			C->SetVolumetricScatteringIntensity(bRealistic ? 0.5f : 0.3f);
		}
	}
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (UExponentialHeightFogComponent* C = It->GetComponent())
		{
			// DSH fog is thin aerial perspective; the old 0.012/0.020 densities washed out the whole block.
			C->SetFogDensity(bRealistic ? 0.0018f : 0.0024f);
			C->SetFogHeightFalloff(0.12f);
			C->SetFogInscatteringColor(FogCol);
			C->SetStartDistance(300.f);
			C->SetFogMaxOpacity(bRealistic ? 0.28f : 0.60f);
			C->SetVolumetricFog(true);
			C->SetVolumetricFogScatteringDistribution(bRealistic ? 0.60f : 0.50f);
			C->SetVolumetricFogAlbedo(bRealistic ? FColor(190, 205, 225) : FColor(150, 140, 165));
			C->SetVolumetricFogExtinctionScale(bRealistic ? 0.35f : 0.50f);
			C->SetVolumetricFogDistance(bRealistic ? 12000.f : 9000.f);
			C->SetVolumetricFogStartDistance(200.f);
		}
	}
	// SkyAtmosphere: slight Mie haze for aerial perspective (morning) / warmer thicker dusk haze (neon style).
	for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
	{
		if (USkyAtmosphereComponent* A = It->GetComponent())
		{
			A->SetMieScatteringScale(bRealistic ? 0.0055f : 0.0085f);
			A->SetMieAbsorptionScale(bRealistic ? 0.0005f : 0.0008f);
			A->SetMieAnisotropy(bRealistic ? 0.78f : 0.82f);
			A->SetMieScattering(bRealistic ? FLinearColor(0.98f, 0.99f, 1.0f) : FLinearColor(1.0f, 0.86f, 0.74f));
			A->SetRayleighScatteringScale(bRealistic ? 0.0331f : 0.040f);
			A->SetSkyLuminanceFactor(bRealistic ? FLinearColor(1.0f, 1.0f, 1.0f) : FLinearColor(0.92f, 0.94f, 1.06f));
		}
	}
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		FPostProcessSettings& S = It->Settings;
		S.bOverride_DynamicGlobalIlluminationMethod = true;
		S.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::Lumen;
		S.bOverride_ReflectionMethod = true;
		S.ReflectionMethod = EReflectionMethod::Lumen;
		S.bOverride_LumenSceneLightingQuality = true; S.LumenSceneLightingQuality = bRealistic ? 1.5f : 1.0f;
		S.bOverride_LumenSceneDetail = true; S.LumenSceneDetail = bRealistic ? 2.0f : 1.0f;
		S.bOverride_LumenSceneViewDistance = true; S.LumenSceneViewDistance = bRealistic ? 20000.f : 16000.f;
		S.bOverride_LumenFinalGatherQuality = true; S.LumenFinalGatherQuality = bRealistic ? 1.5f : 1.0f;
		S.bOverride_LumenReflectionQuality = true; S.LumenReflectionQuality = bRealistic ? 1.5f : 1.0f;
		S.bOverride_LumenMaxTraceDistance = true; S.LumenMaxTraceDistance = bRealistic ? 20000.f : 15000.f;
		S.bOverride_LumenSceneLightingUpdateSpeed = true; S.LumenSceneLightingUpdateSpeed = 1.0f;
		S.bOverride_LumenFinalGatherLightingUpdateSpeed = true; S.LumenFinalGatherLightingUpdateSpeed = 1.0f;
		S.bOverride_LumenFrontLayerTranslucencyReflections = true; S.LumenFrontLayerTranslucencyReflections = 1;
		// Narrow histogram EV range around the bias so exposure cannot pump between street shadows and sky.
		S.bOverride_AutoExposureMethod = true; S.AutoExposureMethod = AEM_Histogram;
		S.bOverride_AutoExposureMinBrightness = true; S.AutoExposureMinBrightness = bRealistic ? -1.5f : -1.6f;
		S.bOverride_AutoExposureMaxBrightness = true; S.AutoExposureMaxBrightness = bRealistic ? 2.2f : 1.6f;
		S.bOverride_AutoExposureBias = true; S.AutoExposureBias = bRealistic ? 0.16f : 0.10f;
		S.bOverride_AutoExposureSpeedUp = true; S.AutoExposureSpeedUp = 2.5f;
		S.bOverride_AutoExposureSpeedDown = true; S.AutoExposureSpeedDown = 1.5f;
		// DSH style grading: bright bloom only for sun glints; dusk gets threshold, vignette and subtle grain.
		S.bOverride_BloomIntensity = true; S.BloomIntensity = bRealistic ? 0.22f : 0.45f;
		S.bOverride_BloomThreshold = true; S.BloomThreshold = bRealistic ? 0.75f : 0.35f;
		S.bOverride_VignetteIntensity = true; S.VignetteIntensity = bRealistic ? 0.08f : 0.38f;
		S.bOverride_AmbientOcclusionIntensity = true; S.AmbientOcclusionIntensity = bRealistic ? 0.65f : 0.60f;
		S.bOverride_WhiteTemp = true; S.WhiteTemp = 6500.f;
		S.bOverride_FilmGrainIntensity = true; S.FilmGrainIntensity = bRealistic ? 0.0f : 0.18f;
		S.bOverride_ColorSaturation = true;
		// DSH used 1.04/1.10 on a scene whose fog/neon carried colour. With the fog corrected to
		// its 0.0018/0.0024 density the wide panoramas already match DSH chroma at 1.34/1.65, but
		// the near framing is dominated by a neutral white/grey facade, so it gets a stronger
		// chroma lift to stay in the DSH reference range instead of falling below the old build.
		const bool bSatWideShot = FParse::Param(FCommandLine::Get(), TEXT("CBJQPresetWide"));
		if (bSatWideShot)
		{
			S.ColorSaturation = bRealistic ? FVector4(1.34, 1.34, 1.34, 1.0) : FVector4(1.65, 1.65, 1.65, 1.0);
		}
		else
		{
			S.ColorSaturation = bRealistic ? FVector4(1.85, 1.85, 1.85, 1.0) : FVector4(3.20, 3.20, 3.20, 1.0);
		}
		S.bOverride_ColorContrast = true;
		S.ColorContrast = bRealistic ? FVector4(1.06, 1.06, 1.06, 1.0) : FVector4(1.14, 1.14, 1.14, 1.0);
	}
}

int32 ACBJQMissionGameMode::ApplyMaterialPreset(int32 Preset)
{
	MaterialPresetSlotsSwapped = 0;
	MaterialPresetFailedLoads = 0;
	UWorld* W = GetWorld();
	if (!W) return 0;
	const bool bWantOriginal = Preset != 0;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		AActor* A = *It;
		if (!A) continue;
		for (UActorComponent* Comp : A->GetComponents())
		{
			UMeshComponent* Mesh = Cast<UMeshComponent>(Comp);
			if (!Mesh) continue;
			const int32 NumMats = Mesh->GetNumMaterials();
			for (int32 i = 0; i < NumMats; ++i)
			{
				UMaterialInterface* Mat = Mesh->GetMaterial(i);
				if (!Mat) continue;
				const FString MatPath = Mat->GetPathName();
				const FString MatName = Mat->GetName();
				FString TargetName;
				if (bWantOriginal && MatPath.Contains(TEXT("/Materials/Realistic/")) && MatName.StartsWith(TEXT("MI_Real_")))
				{
					TargetName = FString::Printf(TEXT("MI_Orig_%s"), *MatName.Mid(8));
				}
				else if (!bWantOriginal && MatPath.Contains(TEXT("/Materials/Original/")) && MatName.StartsWith(TEXT("MI_Orig_")))
				{
					TargetName = FString::Printf(TEXT("MI_Real_%s"), *MatName.Mid(8));
				}
				else
				{
					continue;
				}
				const FString TargetDir = bWantOriginal ? TEXT("/Game/Areas/Area01/Materials/Original/") : TEXT("/Game/Areas/Area01/Materials/Realistic/");
				const FString TargetPath = TargetDir + TargetName + TEXT(".") + TargetName;
				if (UMaterialInterface* NewMat = LoadObject<UMaterialInterface>(nullptr, *TargetPath))
				{
					if (Mat != NewMat)
					{
						Mesh->SetMaterial(i, NewMat);
						++MaterialPresetSlotsSwapped;
					}
				}
				else
				{
					++MaterialPresetFailedLoads;
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_M5_MAT_SWAP_MISS %s"), *TargetPath);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_MAT_SWAP preset=%d swapped=%d failed=%d"), Preset, MaterialPresetSlotsSwapped, MaterialPresetFailedLoads);
	return MaterialPresetSlotsSwapped;
}

int32 ACBJQMissionGameMode::ApplyStylePreset(int32 Preset)
{
	ApplyLightingPreset(Preset);
	return ApplyMaterialPreset(Preset);
}

FString ACBJQMissionGameMode::GetLightingPresetLabel() const
{
	return LightingPreset == 0 ? TEXT("LIGHT: REALISTIC / MAT: REALISTIC") : TEXT("LIGHT: ORIGINAL / MAT: ORIGINAL");
}

void ACBJQMissionGameMode::ApplyTeamVisuals()
{
	UWorld* W = GetWorld();
	UCBJQTeamSubsystem* Team = W ? W->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	VisualCharactersApplied = 0;
	VisualCharacterStates.Reset();
	if (!Team) return;
	for (ACBJQOperativeCharacter* Ch : Team->SlotActors)
	{
		if (!Ch) continue;
		Ch->ApplyOperativeVisuals();
		if (Ch->GetMesh() && Ch->GetMesh()->GetSkeletalMeshAsset() != nullptr) ++VisualCharactersApplied;
		VisualCharacterStates.Add(FString::Printf(TEXT("%d:%s:%s"), Ch->BoundSlotIndex, *Ch->BoundCharacterId, *Ch->VisualMeshState));
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_TEAM_VISUALS applied=%d states=%s"), VisualCharactersApplied, *FString::Join(VisualCharacterStates, TEXT(" | ")));
}

void ACBJQMissionGameMode::SetupPresetCamera()
{
	UWorld* W = GetWorld();
	if (!W) return;
	APlayerController* PC = W->GetFirstPlayerController();
	if (!PC) return;
	// -CBJQPresetWide switches the fixed preset camera to a high three-quarter panorama of the
	// whole Area01 street block (same scene, wider lens) for overview evidence shots.
	const bool bWideShot = FParse::Param(FCommandLine::Get(), TEXT("CBJQPresetWide"));
	const FVector CamOffset = bWideShot ? FVector(7000.f, -9000.f, 7200.f) : GPresetShotCamOffset;
	const FVector LookOffset = bWideShot ? FVector(0.f, 0.f, 150.f) : GPresetShotLookOffset;
	const float Fov = bWideShot ? 72.f : 60.f;
	const FVector CamLoc = ArenaOrigin + CamOffset;
	const FVector LookAt = ArenaOrigin + LookOffset;
	const FRotator Rot = (LookAt - CamLoc).Rotation();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	P.Name = TEXT("PresetCamera");
	ACameraActor* Cam = W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform(Rot, CamLoc), P);
	if (Cam)
	{
		Cam->GetCameraComponent()->SetFieldOfView(Fov);
		PC->SetViewTarget(Cam);
		PresetCamera = Cam;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_CAMERA loc=%s rot=%s fov=%.0f preset=%d wide=%d"), *CamLoc.ToString(), *Rot.ToString(), Fov, LightingPreset, bWideShot ? 1 : 0);
	}
}

void ACBJQMissionGameMode::FreezeCloseupAnims()
{
	UWorld* W = GetWorld();
	if (!W) return;
	for (TActorIterator<ACBJQOperativeCharacter> It(W); It; ++It)
	{
		ACBJQOperativeCharacter* Ch = *It;
		if (!Ch) continue;
		if (USkeletalMeshComponent* Body = Ch->GetMesh()) Body->bPauseAnims = true;
		if (Ch->FaceMesh) Ch->FaceMesh->bPauseAnims = true;
	}
	for (ACBJQEnemy* E : Enemies)
	{
		if (E && E->MonsterMesh) E->MonsterMesh->bPauseAnims = true;
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_ANIMS_FROZEN t_scene=%.2f"), FPlatformTime::Seconds() - CloseupSceneWall);
}

void ACBJQMissionGameMode::SetupCloseupCamera()
{
	UWorld* W = GetWorld();
	if (!W || !PresetCamera) return;
	APlayerController* PC = W->GetFirstPlayerController();
	if (!PC) return;

	// -CBJQPresetBody (with -CBJQPresetCloseup=slotN): frame the whole operative instead of the face.
	const bool bBodyShot = FParse::Param(FCommandLine::Get(), TEXT("CBJQPresetBody"));
	const bool bMidShot = FParse::Param(FCommandLine::Get(), TEXT("CBJQPresetBodyMid"));
	int32 TargetSlot = -1;
	int32 TargetEnemy = -1;
	const FString T = CloseupTarget.ToLower();
	if (T == TEXT("slot0") || T == TEXT("0") || T == TEXT("girl001")) TargetSlot = 0;
	else if (T == TEXT("slot1") || T == TEXT("1") || T == TEXT("girl002")) TargetSlot = 1;
	else if (T == TEXT("slot2") || T == TEXT("2") || T == TEXT("girl007")) TargetSlot = 2;
	else if (T == TEXT("slot3") || T == TEXT("3") || T == TEXT("girl020")) TargetSlot = 3;
	else if (T == TEXT("enemy0") || T == TEXT("e0") || T == TEXT("mon005")) TargetEnemy = 0;
	else if (T == TEXT("enemy1") || T == TEXT("e1") || T == TEXT("mon001")) TargetEnemy = 1;
	else if (T == TEXT("enemy2") || T == TEXT("e2") || T == TEXT("boss002")) TargetEnemy = 2;
	if (TargetSlot < 0 && TargetEnemy < 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_CLOSEUP_INVALID target=%s"), *CloseupTarget);
		return;
	}

	ACBJQOperativeCharacter* TargetCh = nullptr;
	ACBJQEnemy* TargetE = nullptr;
	UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>();
	FVector FaceCenter = FVector::ZeroVector;
	float FaceHeight = 0.2f;
	FBoxSphereBounds FaceBounds(ForceInit);
	FString Kind;
	FString IdLabel;

	if (TargetSlot >= 0)
	{
		if (!Team || !Team->SlotActors.IsValidIndex(TargetSlot)) { UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_CLOSEUP_MISSING slot=%d"), TargetSlot); return; }
		TargetCh = Team->SlotActors[TargetSlot];
		if (!TargetCh) { UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_CLOSEUP_MISSING slot=%d"), TargetSlot); return; }
		for (TActorIterator<ACBJQOperativeCharacter> It(W); It; ++It)
		{
			if (*It) It->SetActorHiddenInGame(*It != TargetCh);
		}
		for (ACBJQEnemy* E : Enemies) if (E) E->SetActorHiddenInGame(true);
		if (TargetCh->WeaponMesh) TargetCh->WeaponMesh->SetVisibility(false);
		Kind = TEXT("slot");
		IdLabel = FString::Printf(TEXT("slot%d_%s"), TargetSlot, *TargetCh->BoundCharacterId);
		if (TargetCh->FaceMesh)
		{
			FaceBounds = TargetCh->FaceMesh->Bounds;
			FaceCenter = FaceBounds.Origin;
			FaceHeight = FMath::Max(0.04f, static_cast<float>(FaceBounds.BoxExtent.Z) * 2.f);
			FaceBounds = FBoxSphereBounds(FaceCenter, FVector(FaceBounds.BoxExtent), FaceBounds.SphereRadius);
		}
		else if (TargetCh->GetMesh())
		{
			const FBoxSphereBounds FB = TargetCh->GetMesh()->Bounds;
			FaceCenter = FB.Origin + FVector(0.f, 0.f, FB.BoxExtent.Z * 0.62f);
			FaceHeight = static_cast<float>(FB.BoxExtent.Z) * 2.f * 0.22f;
			FaceBounds = FBoxSphereBounds(FaceCenter, FVector(FaceHeight * 0.5f), FaceHeight * 0.5f);
		}
		if (bBodyShot && TargetCh->GetMesh())
		{
			if (TargetCh->WeaponMesh) TargetCh->WeaponMesh->SetVisibility(true);
			const FBoxSphereBounds BB = TargetCh->GetMesh()->Bounds;
			const float BodyH = static_cast<float>(BB.BoxExtent.Z) * 2.f;
			FaceCenter = BB.Origin;
			FaceHeight = BodyH * 1.04f;
			FaceBounds = FBoxSphereBounds(FaceCenter, FVector(0.f, 0.f, FaceHeight * 0.5f), FaceHeight * 0.5f);
			Kind = TEXT("bodyshot");
		}
		if (bMidShot && TargetCh->GetMesh())
		{
			// R1-B3 mid-closeup: waist/chest-to-head framing (shoulder/arm/hand skin large), read-only camera flag.
			if (TargetCh->WeaponMesh) TargetCh->WeaponMesh->SetVisibility(true);
			const FBoxSphereBounds BB = TargetCh->GetMesh()->Bounds;
			const float BodyH = static_cast<float>(BB.BoxExtent.Z) * 2.f;
			FaceCenter = BB.Origin + FVector(0.f, 0.f, BodyH * 0.18f);
			FaceHeight = BodyH * 0.58f;
			FaceBounds = FBoxSphereBounds(FaceCenter, FVector(0.f, 0.f, FaceHeight * 0.5f), FaceHeight * 0.5f);
			Kind = TEXT("bodymid");
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_BODYMID id=%s center=%s face_h=%.3f"), *IdLabel, *FaceCenter.ToString(), FaceHeight);
		}
		if (CloseupEyeLiftDeg != 0.f)
		{
			// Diagnostic eye shot: hide the Body mesh (hair, bangs, raised hands) so the FaceMesh
			// (skin + eye material slots) is unobstructed. The value is only a non-zero enable flag.
			if (TargetCh->GetMesh()) TargetCh->GetMesh()->SetVisibility(false, false);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_EYE_FACE id=%s face_center=%s face_h=%.3f body_hidden=1"), *IdLabel, *FaceCenter.ToString(), FaceHeight);
		}
		if (TargetCh->GetMesh() && TargetCh->GetMesh()->DoesSocketExist(TEXT("Bip001-Head")))
		{
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_HEAD kind=slot id=%s head_bone=%s actor_loc=%s actor_rot=%s"),
				*IdLabel, *TargetCh->GetMesh()->GetSocketLocation(TEXT("Bip001-Head")).ToString(),
				*TargetCh->GetActorLocation().ToString(), *TargetCh->GetActorRotation().ToString());
		}
	}
	else
	{
		if (!Enemies.IsValidIndex(TargetEnemy) || !Enemies[TargetEnemy]) { UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_CLOSEUP_MISSING enemy=%d"), TargetEnemy); return; }
		TargetE = Enemies[TargetEnemy];
		for (TActorIterator<ACBJQOperativeCharacter> It(W); It; ++It) if (*It) (*It)->SetActorHiddenInGame(true);
		for (ACBJQEnemy* E : Enemies) if (E) E->SetActorHiddenInGame(E != TargetE);
		Kind = TEXT("enemy");
		IdLabel = FString::Printf(TEXT("enemy%d_%s"), TargetEnemy, *TargetE->VisualVariant);
		if (!TargetE->MonsterMesh || !TargetE->MonsterMesh->GetSkeletalMeshAsset())
		{
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_CLOSEUP_MISSING enemy=%d mesh=none"), TargetEnemy);
			return;
		}
		// Enemies keep their preset spawn spots for the wide shot, but some of those spots sit behind
		// street crates at portrait distance. Move only the target into the clear portrait spot used by
		// the operative close-ups, facing the original preset camera.
		const FVector WideCamLoc = ArenaOrigin + GPresetShotCamOffset;
		const FVector PortraitLoc = ArenaOrigin + FVector(0.f, 0.f, -4.f);
		const FRotator PortraitRot(0.f, (WideCamLoc - PortraitLoc).Rotation().Yaw, 0.f);
		TargetE->SetActorLocationAndRotation(PortraitLoc, PortraitRot, false, nullptr, ETeleportType::TeleportPhysics);
		USkeletalMeshComponent* MM = TargetE->MonsterMesh;
		MM->UpdateBounds();
		const FBoxSphereBounds MB = MM->Bounds;
		const float TotalH = static_cast<float>(MB.BoxExtent.Z) * 2.f;
		if (MM->DoesSocketExist(TEXT("Bip001-Head")))
		{
			const FVector HeadBone = MM->GetSocketLocation(TEXT("Bip001-Head"));
			FaceCenter = HeadBone + FVector(0.f, 0.f, TotalH * 0.04f);
			FaceHeight = TotalH * 0.22f;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_HEAD kind=enemy id=%s head_bone=%s actor_loc=%s actor_rot=%s total_h=%.1f"),
				*IdLabel, *HeadBone.ToString(), *TargetE->GetActorLocation().ToString(), *TargetE->GetActorRotation().ToString(), TotalH);
		}
		else
		{
			// No head bone (e.g. boss002 mech): use the upper part of the mesh bounds.
			FaceCenter = MB.Origin + FVector(0.f, 0.f, MB.BoxExtent.Z * 0.62f);
			FaceHeight = TotalH * 0.20f;
		}
		FaceBounds = FBoxSphereBounds(FaceCenter, FVector(0.f, 0.f, FaceHeight * 0.5f), FaceHeight * 0.5f);
	}

	if (FParse::Param(FCommandLine::Get(), TEXT("CBJQPresetCloseupArm")) && TargetSlot >= 0 && TargetCh && TargetCh->GetMesh())
	{
		USkeletalMeshComponent* ArmMesh = TargetCh->GetMesh();
		FVector ArmLoc = FaceCenter;
		const TCHAR* ArmSockets[] = { TEXT("Bip001-R-UpperArm"), TEXT("Bip001-R-Forearm"), TEXT("Bip001-R-Hand") };
		for (const TCHAR* S : ArmSockets)
		{
			if (ArmMesh->DoesSocketExist(S)) { ArmLoc = ArmMesh->GetSocketLocation(S); break; }
		}
		FaceCenter = ArmLoc;
		FaceHeight = 0.50f;
		Kind = TEXT("armshot");
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_ARM id=%s arm_center=%s"), *IdLabel, *FaceCenter.ToString());
	}

	AActor* TargetActor = TargetSlot >= 0 ? static_cast<AActor*>(TargetCh) : static_cast<AActor*>(TargetE);
	int32 VpW = 1600, VpH = 900;
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		const FIntPoint SZ = GEngine->GameViewport->Viewport->GetSizeXY();
		if (SZ.X > 0 && SZ.Y > 0) { VpW = SZ.X; VpH = SZ.Y; }
	}
	const float FovH = 35.f;
	const float TargetFrac = TargetSlot >= 0 ? (bBodyShot ? 0.84f : (bMidShot ? 0.72f : 0.48f)) : 0.42f;
	const float TargetPx = TargetFrac * static_cast<float>(VpH);
	const float TanH = FMath::Tan(FMath::DegreesToRadians(FovH * 0.5f));
	const float TanV = TanH * (static_cast<float>(VpH) / static_cast<float>(FMath::Max(1, VpW)));
	const float Dist = FMath::Clamp((FaceHeight * static_cast<float>(VpH)) / (2.f * TargetPx * FMath::Max(0.0001f, TanV)), 20.f, 3000.f);
	const float PredictedPx = FaceHeight * static_cast<float>(VpH) / (2.f * Dist * FMath::Max(0.0001f, TanV));
	const FVector Fwd = TargetActor->GetActorForwardVector();
	const FVector CamLoc = FaceCenter + Fwd * Dist;
	const FRotator CamRot = (FaceCenter - CamLoc).Rotation();
	PresetCamera->SetActorLocationAndRotation(CamLoc, CamRot);
	if (UCameraComponent* CamComp = PresetCamera->GetCameraComponent()) CamComp->SetFieldOfView(FovH);
	CloseupFaceCenter = FaceCenter;
	CloseupFaceHeight = FaceHeight;
	CloseupLabel = IdLabel;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP target=%s kind=%s id=%s face_center=%s face_extent=%s face_h=%.3f fov=%.1f dist=%.3f viewport=%dx%d target_px=%.0f predicted_px=%.0f actor_loc=%s actor_fwd=%s cam_loc=%s cam_rot=%s"),
		*CloseupTarget, *Kind, *IdLabel, *FaceCenter.ToString(), *FaceBounds.BoxExtent.ToString(), FaceHeight, FovH, Dist, VpW, VpH, TargetPx, PredictedPx,
		*TargetActor->GetActorLocation().ToString(), *Fwd.ToString(), *CamLoc.ToString(), *CamRot.ToString());
}

void ACBJQMissionGameMode::LogCloseupPixels()
{
	UWorld* W = GetWorld();
	if (!W) return;
	APlayerController* PC = W->GetFirstPlayerController();
	if (!PC) return;
	FVector2D Top, Bottom;
	const bool bTop = PC->ProjectWorldLocationToScreen(CloseupFaceCenter + FVector(0.f, 0.f, CloseupFaceHeight * 0.5f), Top, true);
	const bool bBot = PC->ProjectWorldLocationToScreen(CloseupFaceCenter - FVector(0.f, 0.f, CloseupFaceHeight * 0.5f), Bottom, true);
	const float Px = (bTop && bBot) ? FMath::Abs(static_cast<float>(Top.Y - Bottom.Y)) : -1.f;
	int32 VpW = 0, VpH = 0;
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		const FIntPoint SZ = GEngine->GameViewport->Viewport->GetSizeXY();
		VpW = SZ.X; VpH = SZ.Y;
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_CLOSEUP_PIXELS target=%s id=%s face_px=%.1f top_y=%.1f bottom_y=%.1f viewport=%dx%d bTop=%d bBot=%d"),
		*CloseupTarget, *CloseupLabel, Px, static_cast<float>(Top.Y), static_cast<float>(Bottom.Y), VpW, VpH, bTop ? 1 : 0, bBot ? 1 : 0);
}

void ACBJQMissionGameMode::WriteFrameLog()
{
	if (!bFrameLogEnabled || FrameLogSamplesMs.Num() == 0) return;
	TArray<float> Sorted = FrameLogSamplesMs;
	Sorted.Sort();
	const int32 N = Sorted.Num();
	double Sum = 0.0;
	for (const float V : Sorted) Sum += V;
	const float Mean = static_cast<float>(Sum / FMath::Max(1, N));
	const float P50 = Sorted[FMath::Clamp(N / 2, 0, N - 1)];
	const float P95 = Sorted[FMath::Clamp(FMath::CeilToInt(N * 0.95f) - 1, 0, N - 1)];
	FString Csv;
	Csv.Reserve(N * 8);
	for (const float V : FrameLogSamplesMs) { Csv += FString::Printf(TEXT("%.3f\n"), V); }
	const bool bSaved = FFileHelper::SaveStringToFile(Csv, *FrameLogPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_FRAME_LOG path=%s saved=%d frames=%d mean_ms=%.2f p50_ms=%.2f p95_ms=%.2f max_ms=%.2f"),
		*FrameLogPath, bSaved ? 1 : 0, N, Mean, P50, P95, Sorted.Last());
}

void ACBJQMissionGameMode::PreparePresetShotScene()
{
	// Preset shots double as a placement check for the three operatives, their weapons and all
	// three enemy models: spawn them on the arena floor in front of the fixed camera.
	UWorld* W = GetWorld();
	if (!W) return;
	const FVector CamLoc = ArenaOrigin + GPresetShotCamOffset;
	UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>();
	if (Team)
	{
		Team->BenchParkLocation = ArenaOrigin + FVector(0.f, 0.f, 10.f);
		Team->InitializeDefaultTeam();
		Team->SpawnAndBindSlotActors(ACBJQOperativeCharacter::StaticClass());
		ApplyTeamVisuals();
		FText R;
		Team->SwitchToSlot(0, R);
		const FVector Offsets[4] = { FVector(-330.f, 30.f, 10.f), FVector(-110.f, -70.f, 10.f), FVector(110.f, 30.f, 10.f), FVector(330.f, -70.f, 10.f) };
		const int32 LineupCount = FMath::Min(Team->SlotActors.Num(), 4);
		for (int32 i = 0; i < LineupCount; ++i)
		{
			ACBJQOperativeCharacter* Ch = Team->SlotActors[i];
			if (!Ch) continue;
			const FVector Loc = ArenaOrigin + Offsets[i];
			const FRotator Face = (CamLoc - Loc).Rotation();
			Ch->SetActorLocationAndRotation(Loc, FRotator(0.f, Face.Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
			// Preset shots show the whole squad in one frame, not just the active slot.
			Ch->SetSlotPresentationActive(true);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_CHAR slot=%d id=%s loc=%s state=%s"), i, *Ch->BoundCharacterId, *Loc.ToString(), *Ch->VisualMeshState);
		}
	}
	const FVector EnemyOffsets[3] = { FVector(320.f, 160.f, -4.f), FVector(560.f, -40.f, -4.f), FVector(760.f, 180.f, -4.f) };
	const ECBJQEnemyType EnemyTypes[3] = { ECBJQEnemyType::Ranged, ECBJQEnemyType::Melee, ECBJQEnemyType::ShieldElite };
	for (int32 i = 0; i < 3; ++i)
	{
		const FVector Loc = ArenaOrigin + EnemyOffsets[i];
		if (ACBJQEnemy* E = SpawnEnemy(EnemyTypes[i], Loc, false))
		{
			const FRotator Face = (CamLoc - Loc).Rotation();
			E->SetActorRotation(FRotator(0.f, Face.Yaw, 0.f));
			E->SetActorTickEnabled(false);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_ENEMY idx=%d type=%d loc=%s"), i, static_cast<int32>(EnemyTypes[i]), *Loc.ToString());
		}
	}
}

FString ACBJQMissionGameMode::DebugGetMissionState() const
{
	FString AliveInfo;
	for (const ACBJQEnemy* E : Enemies)
	{
		if (E && !E->bDead)
		{
			AliveInfo += FString::Printf(TEXT("[%s loc=%s hp=%.0f sh=%.0f nav=%d]"), *E->VisualVariant,
				*E->GetActorLocation().ToString(), E->Health, E->Shield, E->bNavProjected ? 1 : 0);
		}
	}
	return FString::Printf(TEXT("phase=%d elapsed=%.2f boss=%d bossDead=%d alive=%d kills=%d shots=%d hits=%d aliveInfo=%s"), static_cast<int32>(Mission.Phase), Mission.Elapsed, Mission.bBossSpawned ? 1 : 0, Mission.bBossDead ? 1 : 0, GetAliveEnemyCount(), Kills, ShotsFired, ShotHits, *AliveInfo);
}

void ACBJQMissionGameMode::AutoPlayTick(float DeltaSeconds)
{
	UWorld* W = GetWorld();
	UCBJQTeamSubsystem* Team = W ? W->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	if (!Team || !PC) return;
	if (!bTeamReady)
	{
		Team->BenchParkLocation = ArenaOrigin + FVector(0.f, 0.f, 10.f);
		Team->InitializeDefaultTeam();
		Team->SpawnAndBindSlotActors(ACBJQOperativeCharacter::StaticClass());
		ApplyTeamVisuals();
		const double Now0 = W->GetTimeSeconds();
		Team->DebugGrantResources(100.f, 100.f);
		FText R;
		Team->SwitchToSlot(0, R);
		LastAutoSwitchTime = Now0;
		LastAutoGrantTime = Now0;
		LastAutoSkillTime = Now0;
		LastAutoBurstTime = Now0;
		bTeamReady = true;
	}
	const double Now = W->GetTimeSeconds();
	if (Now - LastAutoGrantTime >= 5.0)
	{
		LastAutoGrantTime = Now;
		Team->DebugGrantResources(40.f, 100.f);
	}
	AutoSlot = Team->GetActiveSlot();
	ACBJQOperativeCharacter* Ch = Team->SlotActors.IsValidIndex(AutoSlot) ? Team->SlotActors[AutoSlot].Get() : nullptr;
	if (!Ch) return;
	// Auto-play follows the DemoLevel stage route: when the wave stage changes, move the
	// active operative (and the auto-play anchor) to the next checkpoint cluster.
	if (bDemoMode && DemoStageSpawnPoints.Num() > 0 && DemoStagePointStarts.Num() >= 2)
	{
		const int32 StageCount = DemoStagePointStarts.Num() - 1;
		const int32 Stage = FMath::Clamp(WaveSpawns / 12, 0, StageCount - 1);
		if (Stage != CurrentDemoStage)
		{
			CurrentDemoStage = Stage;
			const int32 StageBegin = DemoStagePointStarts[Stage];
			const int32 StageEnd = DemoStagePointStarts[Stage + 1];
			FVector Center = FVector::ZeroVector;
			const int32 StageSize = FMath::Max(1, StageEnd - StageBegin);
			for (int32 i = StageBegin; i < StageEnd; ++i) Center += DemoStageSpawnPoints[i];
			Center /= static_cast<float>(StageSize);
			ArenaOrigin = Center;
			// Keep the auto-play checkpoint position on the arena floor and away from the
			// stage spawn cluster so enemies do not materialise on top of the active operative.
			const FVector SafeLoc = ArenaOrigin + FVector(0.f, -1000.f, 10.f);
			Team->BenchParkLocation = SafeLoc;
			Ch->SetActorLocation(SafeLoc, false, nullptr, ETeleportType::TeleportPhysics);
			// Auto-play checkpoint rest: the stage anchor is a gate harness, not a player mechanic.
			for (FCBJQOperativePersistentState& SlotState : Team->TeamState.Slots)
			{
				SlotState.HP = SlotState.MaxHP;
			}
			LastFlankTime = Now;
			// Harness-only: any enemy still alive from the previous stage is relocated to one of
			// the new stage's spawn points, otherwise the old checkpoint is >100m behind the
			// teleported auto-play anchor and can never be reached/killed.
			for (int32 EnemyIdx = 0; EnemyIdx < Enemies.Num(); ++EnemyIdx)
			{
				ACBJQEnemy* Leftover = Enemies[EnemyIdx];
				if (!Leftover || Leftover->bDead) continue;
				const FVector Reloc = DemoStageSpawnPoints[StageBegin + (EnemyIdx % StageSize)] + FVector(0.f, 0.f, 10.f);
				Leftover->SetActorLocation(Reloc, false, nullptr, ETeleportType::TeleportPhysics);
				UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_DEMO_STAGE_ENEMY_MOVE stage=%d idx=%d variant=%s loc=%s"), Stage, EnemyIdx, *Leftover->VisualVariant, *Reloc.ToString());
			}
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_DEMO_STAGE_TELEPORT stage=%d waves=%d center=%s"), Stage, WaveSpawns, *Center.ToString());
		}
	}
	if (Now - LastAutoSwitchTime >= 4.0f)
	{
		LastAutoSwitchTime = Now;
		FText R;
		const int32 Next = (AutoSlot + 1) % FMath::Max(1, Team->TeamState.Slots.Num());
		if (Team->SwitchToSlot(Next, R)) { ++SwitchCount; PlayCue(TEXT("SFX_Voice")); AutoSlot = Team->GetActiveSlot(); Ch = Team->SlotActors[AutoSlot].Get(); }
	}
	// Aim at nearest living enemy from the camera pivot.
	ACBJQEnemy* Nearest = nullptr;
	float BestD = TNumericLimits<float>::Max();
	ACBJQEnemy* NearestVisible = nullptr;
	float BestVisibleD = TNumericLimits<float>::Max();
	for (ACBJQEnemy* E : Enemies)
	{
		if (!E || E->bDead) continue;
		const float D = FVector::DistSquared(E->GetActorLocation(), Ch->GetActorLocation());
		if (D < BestD) { BestD = D; Nearest = E; }
		if (D < BestVisibleD)
		{
			FHitResult BlockHit;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(CBJQAutoAim), false, Ch);
			const FVector Eye = Ch->GetActorLocation() + FVector(0.f, 0.f, 60.f);
			const bool bBlocked = W->LineTraceSingleByChannel(BlockHit, Eye, E->GetActorLocation() + FVector(0.f, 0.f, 10.f), ECC_Visibility, Q)
				&& BlockHit.GetActor() != E;
			if (!bBlocked) { BestVisibleD = D; NearestVisible = E; }
		}
	}
	if (NearestVisible) Nearest = NearestVisible;
	if (Nearest && Ch->CameraComponent)
	{
		const FVector CamLoc = Ch->CameraComponent->GetComponentLocation();
		const FRotator Aim = (Nearest->GetActorLocation() + FVector(0.f, 0.f, 15.f) - CamLoc).Rotation();
		PC->SetControlRotation(Aim);
		// Apply immediately so this tick's trace uses the new aim (avoid one-frame lag).
		Ch->CameraComponent->SetWorldRotation(Aim);
	}
	// If every living enemy is hiding behind cover, flank to a nearby open spot (auto-play only).
	if (!NearestVisible && Nearest && Now - LastFlankTime > 1.2)
	{
		// On the full Area01 block the fixed arena offsets can all be behind real street geometry,
		// so first search for a navmesh spot around the blocked enemy that has clear line of sight.
		UNavigationSystemV1* FlankNav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(W);
		const FVector EnemyLoc = Nearest->GetActorLocation();
		bool bFlankFound = false;
		FVector NewLoc = FVector::ZeroVector;
		for (int32 Ring = 0; Ring < 2 && !bFlankFound; ++Ring)
		{
			const float Radius = Ring == 0 ? 260.f : 420.f;
			for (int32 Step = 0; Step < 12 && !bFlankFound; ++Step)
			{
				const float Ang = FMath::DegreesToRadians(static_cast<float>((Step * 30 + FlankIndex * 37) % 360));
				FVector Candidate = EnemyLoc + FVector(FMath::Cos(Ang) * Radius, FMath::Sin(Ang) * Radius, 10.f);
				if (FlankNav)
				{
					FNavLocation Projected;
					if (!FlankNav->ProjectPointToNavigation(Candidate, Projected, FVector(120.f, 120.f, 200.f))) continue;
					Candidate = Projected.Location;
				}
				FHitResult FlankHit;
				FCollisionQueryParams FQ(SCENE_QUERY_STAT(CBJQAutoFlank), false, Ch);
				const FVector Eye = Candidate + FVector(0.f, 0.f, 60.f);
				const bool bStillBlocked = W->LineTraceSingleByChannel(FlankHit, Eye, EnemyLoc + FVector(0.f, 0.f, 10.f), ECC_Visibility, FQ)
					&& FlankHit.GetActor() != Nearest;
				if (!bStillBlocked) { NewLoc = Candidate; bFlankFound = true; }
			}
		}
		if (!bFlankFound)
		{
			static const FVector2D FlankOffsets[] = { {0.f, 650.f}, {650.f, 0.f}, {0.f, -750.f}, {-650.f, 0.f}, {-520.f, 560.f}, {520.f, 560.f} };
			const FVector2D Off = FlankOffsets[FlankIndex % UE_ARRAY_COUNT(FlankOffsets)];
			NewLoc = ArenaOrigin + FVector(Off.X, Off.Y, 10.f);
		}
		++FlankIndex;
		LastFlankTime = Now;
		Ch->SetActorLocation(NewLoc, false, nullptr, ETeleportType::TeleportPhysics);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_FLANK loc=%s los=%d target=%s"), *NewLoc.ToString(), bFlankFound ? 1 : 0, *EnemyLoc.ToString());
	}
	if (Now - LastAutoSkillTime >= 2.0)
	{
		LastAutoSkillTime = Now;
		const FString R = Team->DebugCastSkill(AutoSlot, TEXT("Normal"), 1);
		if (R.StartsWith(TEXT("Success=1"))) { ++SkillCasts; PlayCue(TEXT("SFX_Skill")); }
	}
	if (Now - LastAutoBurstTime >= 4.5)
	{
		LastAutoBurstTime = Now;
		const FString R = Team->DebugCastSkill(AutoSlot, TEXT("Burst"), 1);
		if (R.StartsWith(TEXT("Success=1"))) { ++SkillCasts; PlayCue(TEXT("SFX_Burst")); }
	}
	const int32 PrevAmmo = Ch->AmmoInMagazine;
	if (Nearest) Ch->FireAtTargetForTest(Nearest->GetActorLocation() + FVector(0.f, 0.f, 10.f));
	else Ch->FireOnceForTest();
	if (Ch->AmmoInMagazine < PrevAmmo)
	{
		++ShotsFired;
		PlayCue(TEXT("SFX_Fire"));
		if (Ch->bLastFireHit)
		{
			if (ACBJQEnemy* HitE = Cast<ACBJQEnemy>(Ch->LastFireHitActor)) { if (!HitE->bDead) ++ShotHits; }
		}

	}
}

void ACBJQMissionGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* W = GetWorld();
	if (!W) return;
	if (bPresetShotMode)
	{
		const double NowW = FPlatformTime::Seconds();
		if (bFrameLogEnabled && bPresetShotSceneReady && !bPresetShotCaptured)
		{
			if (FrameLogLastWall > 0.0) FrameLogSamplesMs.Add(static_cast<float>((NowW - FrameLogLastWall) * 1000.0));
			FrameLogLastWall = NowW;
		}
		if (!PresetCamera) SetupPresetCamera();
		if (PresetCamera && !bPresetShotSceneReady)
		{
			bPresetShotSceneReady = true;
			PreparePresetShotScene();
			CloseupSceneWall = NowW;
			FrameLogLastWall = NowW;
		}
		if (bCloseupMode && bPresetShotSceneReady && CloseupSceneWall > 0.0)
		{
			// Let the idle animation settle for ~0.8s after the scene has actually spawned, then freeze
			// and move to the face/head close-up. Timed from scene spawn so the first stalled tick after
			// map load cannot collapse all stages into one frame (which sampled stale mesh bounds).
			const double CloseupAge = NowW - CloseupSceneWall;
			if (!bCloseupAnimsFrozen && CloseupAge >= 0.8) { FreezeCloseupAnims(); bCloseupAnimsFrozen = true; }
			if (bCloseupAnimsFrozen && !bCloseupCameraReady && CloseupAge >= 1.0) { SetupCloseupCamera(); bCloseupCameraReady = true; }
			if (bCloseupCameraReady && !bCloseupPixelsLogged && CloseupAge >= 1.6) { LogCloseupPixels(); bCloseupPixelsLogged = true; }
		}
		// Possessing the freshly spawned team pawns resets the view target to the pawn, so keep
		// the dedicated preset camera active every tick until the capture.
		if (PresetCamera)
		{
			if (APlayerController* PC = W->GetFirstPlayerController()) PC->SetViewTarget(PresetCamera);
		}
		// Wait long enough for the enemy master material's shader to finish compiling in -game
		// (cold shader compile used to finish after the old 5s capture, leaving black silhouettes).
		const bool bHwrtPilot = FParse::Param(FCommandLine::Get(), TEXT("CBJQHWRT"));
		const double PresetCaptureDelay = bHwrtPilot ? 28.0 : 12.0;
		if (!bPresetShotCaptured && NowW - StartWallTime >= PresetCaptureDelay)
		{
			bPresetShotCaptured = true;
			for (TActorIterator<ACBJQOperativeCharacter> It(W); It; ++It)
			{
				if (ACBJQOperativeCharacter* Ch = *It)
				{
					const FBoxSphereBounds MB = Ch->GetMesh() ? Ch->GetMesh()->Bounds : FBoxSphereBounds();
					USkeletalMeshComponent* Body = Ch->GetMesh();
					const bool bHasHandSocket = Body && Body->DoesSocketExist(TEXT("Bip001-R-Hand"));
					const FVector HandLoc = bHasHandSocket ? Body->GetSocketLocation(TEXT("Bip001-R-Hand")) : FVector::ZeroVector;
					const FVector WeaponLoc = Ch->WeaponMesh ? Ch->WeaponMesh->GetComponentLocation() : FVector::ZeroVector;
					const FVector FaceLoc = Ch->FaceMesh ? Ch->FaceMesh->GetComponentLocation() : FVector::ZeroVector;
					const bool bHasHeadSocket = Body && Body->DoesSocketExist(TEXT("Bip001-Head"));
					const FVector HeadLoc = bHasHeadSocket ? Body->GetSocketLocation(TEXT("Bip001-Head")) : FVector::ZeroVector;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_CHAR_BOUNDS id=%s loc=%s actorScale=%s meshRelScale=%s meshOrigin=%s meshExtent=%s handSocket=%d handLoc=%s weaponLoc=%s weaponAttached=%d faceLoc=%s faceAttached=%d headSocket=%d headLoc=%s"),
						*Ch->BoundCharacterId, *Ch->GetActorLocation().ToString(), *Ch->GetActorScale3D().ToString(),
						*Body->GetRelativeScale3D().ToString(), *MB.Origin.ToString(), *MB.BoxExtent.ToString(),
						bHasHandSocket ? 1 : 0, *HandLoc.ToString(), *WeaponLoc.ToString(),
						(Ch->WeaponMesh && Ch->WeaponMesh->GetAttachParent()) ? 1 : 0,
						*FaceLoc.ToString(), (Ch->FaceMesh && Ch->FaceMesh->GetAttachParent()) ? 1 : 0,
						bHasHeadSocket ? 1 : 0, *HeadLoc.ToString());
				}
			}
			for (ACBJQEnemy* E : Enemies)
			{
				if (!E) continue;
				const FBoxSphereBounds MB = E->MonsterMesh ? E->MonsterMesh->Bounds : FBoxSphereBounds();
				UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_ENEMY_BOUNDS variant=%s loc=%s meshRelScale=%s meshOrigin=%s meshExtent=%s"),
					*E->VisualVariant, *E->GetActorLocation().ToString(),
					E->MonsterMesh ? *E->MonsterMesh->GetRelativeScale3D().ToString() : TEXT("none"),
					*MB.Origin.ToString(), *MB.BoxExtent.ToString());
			}
			WriteFrameLog();
			FScreenshotRequest::RequestScreenshot(PresetShotPath, false, false);
			QuitAtWall = NowW + 1.5;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_SHOT path=%s preset=%d swapped=%d failed=%d"), *PresetShotPath, LightingPreset, MaterialPresetSlotsSwapped, MaterialPresetFailedLoads);
		}
		if (QuitAtWall > 0.0 && NowW >= QuitAtWall)
		{
			QuitAtWall = -1.0;
			if (APlayerController* PC = W->GetFirstPlayerController()) PC->ConsoleCommand(TEXT("quit"));
		}
		return;
	}
	if (bAutoPlay && Mission.IsActive()) AutoPlayTick(DeltaSeconds);
	if (!bTeamReady)
	{
		if (UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>())
		{
			APlayerController* PC = W->GetFirstPlayerController();
			if (PC)
			{
				Team->BenchParkLocation = ArenaOrigin + FVector(0.f, 0.f, 10.f);
				Team->InitializeDefaultTeam();
				Team->SpawnAndBindSlotActors(ACBJQOperativeCharacter::StaticClass());
				ApplyTeamVisuals();
				FText R;
				Team->SwitchToSlot(0, R);
				bTeamReady = true;
				LastAutoLogTime = -1.0;
			}
		}
	}

	if (bTeamReady && !bPresetShotMode)
	{
		const int32 Alive = GetAliveEnemyCount();
		Mission.Tick(DeltaSeconds, Alive);
		if (Mission.IsActive())
		{
			if (Mission.ShouldSpawnWave(Alive, DeltaSeconds)) SpawnMissionWave();
			if (Mission.bBossSpawned && !Mission.bBossDead && !BossEnemy)
			{
				SpawnEnemy(ECBJQEnemyType::ShieldElite, ArenaOrigin + FVector(0.f, 900.f, -4.f), true);
				UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_BOSS_SPAWN t=%.2f"), Mission.Elapsed);
			}
		}
	}

	// HUD is created once and draws after the scene/upscaler pass.
	if (!HUDWidget)
	{
		if (APlayerController* PC = W->GetFirstPlayerController())
		{
			HUDWidget = CreateWidget<UCBJQHUDWidget>(PC, UCBJQHUDWidget::StaticClass());
			if (HUDWidget) HUDWidget->AddToViewport(10);
		}
	}
	if (!HudShotPath.IsEmpty() && !bHudShotCaptured && bTeamReady && HUDWidget && FPlatformTime::Seconds() - StartWallTime >= 8.0)
	{
		bool bSkillReady = true;
		if (FParse::Param(FCommandLine::Get(), TEXT("CBJQHudShotOnSkill")))
		{
			// Diagnostics: capture the HUD only while the active operative is playing a skill AnimMontage.
			bSkillReady = false;
			if (UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>())
			{
				const int32 AS = Team->GetActiveSlot();
				if (Team->SlotActors.IsValidIndex(AS) && Team->SlotActors[AS])
				{
					if (ACBJQOperativeCharacter* ACh = Cast<ACBJQOperativeCharacter>(Team->SlotActors[AS].Get()))
					{
						bSkillReady = ACh->IsSkillAnimActive();
					}
				}
			}
		}
		if (bSkillReady)
		{
			bHudShotCaptured = true;
			FScreenshotRequest::RequestScreenshot(HudShotPath, true, false);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_HUD_SHOT path=%s"), *HudShotPath);
		}
	}

	if (bAutoPlay && !Mission.IsActive() && !bReportWritten)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_END %s"), *DebugGetMissionState());
		bAutoPlay = false;
		WriteReportAndQuit(0.8f);
	}
	if (QuitAtWall > 0.0 && FPlatformTime::Seconds() >= QuitAtWall)
	{
		// fix4: make sure the HUD screenshot is on disk before quitting (shutdown crash can race the async write).
		if (!HudShotPath.IsEmpty() && bHudShotCaptured && !FPaths::FileExists(HudShotPath))
		{
			static double HudWaitStart = 0.0;
			static double HudReqLast = 0.0;
			const double HudNow = FPlatformTime::Seconds();
			if (HudWaitStart <= 0.0) HudWaitStart = HudNow;
			if (HudNow - HudWaitStart < 3.0)
			{
				if (HudNow - HudReqLast >= 0.4)
				{
					HudReqLast = HudNow;
					FScreenshotRequest::RequestScreenshot(HudShotPath, true, false);
					UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_HUD_SHOT retry path=%s"), *HudShotPath);
				}
				return;
			}
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_M6_HUD_SHOT missing_after_wait path=%s"), *HudShotPath);
		}
		QuitAtWall = -1.0;
		if (APlayerController* PC = W->GetFirstPlayerController()) PC->ConsoleCommand(TEXT("quit"));
		return;
	}
	if (bAutoPlay && !bReportWritten && Mission.Elapsed - LastAutoLogTime >= 30.f)
	{
		LastAutoLogTime = Mission.Elapsed;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_PROGRESS %s"), *DebugGetMissionState());
	}
}

void ACBJQMissionGameMode::WriteReportAndQuit(float Delay)
{
	if (!bReportWritten)
	{
		WriteReport();
		bReportWritten = true;
		QuitAtWall = FPlatformTime::Seconds() + Delay;
	}
}

void ACBJQMissionGameMode::WriteReport()
{
	if (ReportPath.IsEmpty()) return;
	int32 NavProjected = 0, NavQueries = 0, NavFallback = 0;
	for (const ACBJQEnemy* E : Enemies)
	{
		if (!E) continue;
		if (E->bNavProjected) ++NavProjected;
		if (E->NavPathQueries > 0) ++NavQueries;
		if (!E->bNavProjected && E->NavPathQueries == 0) ++NavFallback;
	}
	const double Wall = FPlatformTime::Seconds() - StartWallTime;
	MaterialSlotsChecked = 0;
	MaterialFallbackCount = 0;
	MaterialCheckedActors = 0;
	TArray<FString> FallbackDetails;
	TSet<FString> UniqueMaterials;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A || A->IsHidden()) continue;
		bool bActorChecked = false;
		for (UActorComponent* Comp : A->GetComponents())
		{
			UMeshComponent* Prim = Cast<UMeshComponent>(Comp);
			if (!Prim || !Prim->IsVisible()) continue;
			const int32 NumMats = Prim->GetNumMaterials();
			if (NumMats <= 0) continue;
			bActorChecked = true;
			for (int32 i = 0; i < NumMats; ++i)
			{
				++MaterialSlotsChecked;
				UMaterialInterface* Mat = Prim->GetMaterial(i);
				const FString MatName = Mat ? Mat->GetName() : TEXT("<null>");
				const FString MatPath = Mat ? Mat->GetPathName() : TEXT("<null>");
				UniqueMaterials.Add(MatPath);
				const bool bFallback = !Mat
					|| MatName.Contains(TEXT("DefaultMaterial"))
					|| MatName.Contains(TEXT("WorldGridMaterial"))
					|| MatName.Contains(TEXT("MI_Fallback"))
					|| MatPath.Contains(TEXT("/Engine/EngineMaterials/"));
				if (bFallback)
				{
					++MaterialFallbackCount;
					if (FallbackDetails.Num() < 20)
					{
						FallbackDetails.Add(FString::Printf(TEXT("%s[%d]=%s"), *A->GetName(), i, *MatName));
					}
				}
			}
		}
		if (bActorChecked) ++MaterialCheckedActors;
	}
	TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
	Obj->SetBoolField(TEXT("ok"), Mission.IsCleared());
	Obj->SetBoolField(TEXT("cleared"), Mission.IsCleared());
	Obj->SetBoolField(TEXT("failed"), Mission.IsFailed());
	Obj->SetStringField(TEXT("label"), RunLabel);
	Obj->SetStringField(TEXT("state"), DebugGetMissionState());
	Obj->SetNumberField(TEXT("logicalSeconds"), Mission.Elapsed);
	Obj->SetNumberField(TEXT("wallSeconds"), Wall);
	Obj->SetNumberField(TEXT("kills"), Kills);
	Obj->SetBoolField(TEXT("bossSpawned"), Mission.bBossSpawned);
	Obj->SetBoolField(TEXT("bossDead"), Mission.bBossDead);
	Obj->SetNumberField(TEXT("waves"), WaveSpawns);
	Obj->SetNumberField(TEXT("shots"), ShotsFired);
	Obj->SetNumberField(TEXT("hits"), ShotHits);
	Obj->SetNumberField(TEXT("skillCasts"), SkillCasts);
	Obj->SetNumberField(TEXT("switches"), SwitchCount);
	Obj->SetNumberField(TEXT("damageEvents"), DamageEvents);
	Obj->SetNumberField(TEXT("damageTaken"), DamageTaken);
	Obj->SetNumberField(TEXT("enemiesSpawned"), Enemies.Num());
	Obj->SetNumberField(TEXT("navProjectedEnemies"), NavProjected);
	Obj->SetNumberField(TEXT("navPathQueryEnemies"), NavQueries);
	Obj->SetNumberField(TEXT("navFallbackEnemies"), NavFallback);
	Obj->SetNumberField(TEXT("audioCuesLoaded"), Sounds.Num());
	Obj->SetNumberField(TEXT("audioEvents"), AudioEvents);
	Obj->SetNumberField(TEXT("hudPaintCount"), HUDWidget ? HUDWidget->PaintCount : 0);
	Obj->SetNumberField(TEXT("hudVisible"), HUDWidget ? 1 : 0);
	Obj->SetStringField(TEXT("lightingPreset"), GetLightingPresetLabel());
	Obj->SetNumberField(TEXT("materialPresetSlotsSwapped"), MaterialPresetSlotsSwapped);
	Obj->SetNumberField(TEXT("materialPresetFailedLoads"), MaterialPresetFailedLoads);
	Obj->SetNumberField(TEXT("visualCharactersApplied"), VisualCharactersApplied);
	Obj->SetNumberField(TEXT("vfxSpawned"), VFXSpawnedCount);
	Obj->SetBoolField(TEXT("hudToggleVisible"), bHudVisible);
	TArray<TSharedPtr<FJsonValue>> VisualJson;
	for (const FString& V : VisualCharacterStates) VisualJson.Add(MakeShared<FJsonValueString>(V));
	Obj->SetArrayField(TEXT("visualCharacterStates"), VisualJson);
	Obj->SetBoolField(TEXT("demoMode"), bDemoMode);
	Obj->SetStringField(TEXT("demoId"), DemoId);
	Obj->SetBoolField(TEXT("demoConfigLoaded"), bDemoConfigLoaded);
	Obj->SetNumberField(TEXT("missionDurationSeconds"), Mission.DurationSeconds);
	Obj->SetNumberField(TEXT("missionBossSeconds"), Mission.BossSpawnSeconds);
	Obj->SetNumberField(TEXT("missionWaveIntervalSeconds"), Mission.WaveIntervalSeconds);
	Obj->SetNumberField(TEXT("missionMaxAlive"), Mission.MaxAliveLimit);
	Obj->SetNumberField(TEXT("timeScale"), UGameplayStatics::GetGlobalTimeDilation(GetWorld()));
	Obj->SetNumberField(TEXT("materialSlotsChecked"), MaterialSlotsChecked);
	Obj->SetNumberField(TEXT("materialFallbackCount"), MaterialFallbackCount);
	Obj->SetNumberField(TEXT("materialCheckedActors"), MaterialCheckedActors);
	Obj->SetNumberField(TEXT("materialUniqueCount"), UniqueMaterials.Num());
	TArray<TSharedPtr<FJsonValue>> MaterialFallbackJson;
	for (const FString& D : FallbackDetails) MaterialFallbackJson.Add(MakeShared<FJsonValueString>(D));
	Obj->SetArrayField(TEXT("materialFallbackDetails"), MaterialFallbackJson);
	FString Out;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Out);
	FJsonSerializer::Serialize(Obj, Writer);
	FFileHelper::SaveStringToFile(Out, *ReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_REPORT %s"), *ReportPath);
}
