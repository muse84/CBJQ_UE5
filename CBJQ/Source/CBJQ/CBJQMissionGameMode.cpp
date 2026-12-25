#include "CBJQMissionGameMode.h"
#include "CBJQHUDWidget.h"
#include "CBJQTeamSubsystem.h"
#include "CBJQOperativeCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "UnrealClient.h"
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
#include "Components/MeshComponent.h"
#include "Materials/MaterialInterface.h"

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
	FCBJQOperativePersistentState* Slot = Team->GetSlotState(Active);
	if (Slot)
	{
		Slot->HP = FMath::Max(0.f, Slot->HP - Amount);
		if (Slot->HP <= 0.f)
		{
			int32 Next = -1;
			for (int32 i = 0; i < 3; ++i)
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
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		if (UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			C->SetIntensity(bRealistic ? 5.0f : 4.4f);
			C->SetLightColor(SunCol);
			It->SetActorRotation(FRotator(bRealistic ? -28.f : -24.f, bRealistic ? -58.f : -122.f, 0.f));
			C->SetLightSourceAngle(bRealistic ? 1.6f : 2.2f);
		}
	}
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (USkyLightComponent* C = It->GetLightComponent())
		{
			C->SetIntensity(bRealistic ? 2.35f : 0.80f);
			C->SetLightColor(SkyCol);
		}
	}
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (UExponentialHeightFogComponent* C = It->GetComponent())
		{
			C->SetFogDensity(bRealistic ? 0.018f : 0.024f);
			C->SetFogInscatteringColor(FogCol);
		}
	}
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		FPostProcessSettings& S = It->Settings;
		S.bOverride_BloomIntensity = true; S.BloomIntensity = bRealistic ? 0.22f : 0.45f;
		S.bOverride_AutoExposureBias = true; S.AutoExposureBias = bRealistic ? 0.12f : 0.08f;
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
	const FVector CamLoc = ArenaOrigin + FVector(2800.f, -3200.f, 2600.f);
	const FVector LookAt = ArenaOrigin + FVector(0.f, 0.f, 150.f);
	const FRotator Rot = (LookAt - CamLoc).Rotation();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACameraActor* Cam = W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform(Rot, CamLoc), P);
	if (Cam)
	{
		Cam->GetCameraComponent()->SetFieldOfView(65.f);
		PC->SetViewTarget(Cam);
		PresetCamera = Cam;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_PRESET_CAMERA loc=%s rot=%s preset=%d"), *CamLoc.ToString(), *Rot.ToString(), LightingPreset);
	}
}

FString ACBJQMissionGameMode::DebugGetMissionState() const
{
	return FString::Printf(TEXT("phase=%d elapsed=%.2f boss=%d bossDead=%d alive=%d kills=%d shots=%d hits=%d"), static_cast<int32>(Mission.Phase), Mission.Elapsed, Mission.bBossSpawned ? 1 : 0, Mission.bBossDead ? 1 : 0, GetAliveEnemyCount(), Kills, ShotsFired, ShotHits);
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
			UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_DEMO_STAGE_TELEPORT stage=%d waves=%d center=%s"), Stage, WaveSpawns, *Center.ToString());
		}
	}
	if (Now - LastAutoSwitchTime >= 4.0f)
	{
		LastAutoSwitchTime = Now;
		FText R;
		const int32 Next = (AutoSlot + 1) % 3;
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
		static const FVector2D FlankOffsets[] = { {0.f, 650.f}, {650.f, 0.f}, {0.f, -750.f}, {-650.f, 0.f}, {-520.f, 560.f}, {520.f, 560.f} };
		const FVector2D Off = FlankOffsets[FlankIndex % UE_ARRAY_COUNT(FlankOffsets)];
		++FlankIndex;
		LastFlankTime = Now;
		const FVector NewLoc = ArenaOrigin + FVector(Off.X, Off.Y, 10.f);
		Ch->SetActorLocation(NewLoc, false, nullptr, ETeleportType::TeleportPhysics);
		UE_LOG(LogTemp, Verbose, TEXT("CBJQ_M5_FLANK %s"), *NewLoc.ToString());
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
		if (!PresetCamera) SetupPresetCamera();
		if (!bPresetShotCaptured && NowW - StartWallTime >= 5.0)
		{
			bPresetShotCaptured = true;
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
		bHudShotCaptured = true;
		FScreenshotRequest::RequestScreenshot(HudShotPath, true, false);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M6_HUD_SHOT path=%s"), *HudShotPath);
	}

	if (bAutoPlay && !Mission.IsActive() && !bReportWritten)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_M5_END %s"), *DebugGetMissionState());
		bAutoPlay = false;
		WriteReportAndQuit(0.8f);
	}
	if (QuitAtWall > 0.0 && FPlatformTime::Seconds() >= QuitAtWall)
	{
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
