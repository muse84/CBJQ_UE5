#include "CBJQHouseGameMode.h"
#include "CBJQOperativeCharacter.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "CBJQHUDWidget.h"
#include "CBJQCharacterSkin.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/App.h"
#include "Engine/Engine.h"
#include "UnrealClient.h"

ACBJQHouseGameMode::ACBJQHouseGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
}

void ACBJQHouseGameMode::BeginPlay()
{
	Super::BeginPlay();
	WallStart = FPlatformTime::Seconds();
	UWorld* W = GetWorld();
	if (!W) return;

	FParse::Value(FCommandLine::Get(), TEXT("CBJQHouse="), HouseGirlId);
	if (HouseGirlId.IsEmpty()) HouseGirlId = TEXT("girl001");
	FParse::Value(FCommandLine::Get(), TEXT("CBJQHouseStage="), StageName);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQHouseShot="), ShotPath);
	bOutfitUnlocked = !FParse::Param(FCommandLine::Get(), TEXT("CBJQHouseLocked"));

	OutfitRes = CBJQHouse::ResolveOutfit(HouseGirlId, bOutfitUnlocked);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE enter girl=%s unit=%s outfit=%s variant=%s display=%s unlocked=%d fallback_base=%d note=%s"),
		*HouseGirlId, *OutfitRes.UnitId, *OutfitRes.OutfitSkinId, *OutfitRes.Variant, *OutfitRes.DisplayName,
		OutfitRes.bRingLockUnlocked ? 1 : 0, OutfitRes.bFallbackBase ? 1 : 0, *OutfitRes.UnlockNote);

	SpawnHouseCharacter();
	ApplyHouseOutfit(OutfitRes);
	{
		const FVector CamLoc(-100.f, 180.f, 190.f);
		const FVector LookAt(-100.f, -60.f, 140.f);
		HouseCamera = W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform((LookAt - CamLoc).Rotation(), CamLoc));
		if (HouseCamera)
		{
			if (UCameraComponent* CamComp = HouseCamera->GetCameraComponent()) CamComp->SetFieldOfView(75.f);
			if (APlayerController* PC = W->GetFirstPlayerController()) PC->SetViewTarget(HouseCamera);
		}
	}

	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		if (!HUDWidget)
		{
			HUDWidget = CreateWidget<UCBJQHUDWidget>(PC, UCBJQHUDWidget::StaticClass());
			if (HUDWidget) HUDWidget->AddToViewport(10);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=%s char=%s anim_face=%s anim_body=%s prompt=E"),
		Interaction.StateName(), HouseChar ? *HouseChar->GetName() : TEXT("none"), *Interaction.FaceSuffix(), *Interaction.BodySuffix());
}

void ACBJQHouseGameMode::SpawnHouseCharacter()
{
	UWorld* W = GetWorld();
	if (!W || HouseChar) return;
	FVector Loc = HouseSpawnLocation;
	FRotator Rot(0.f, 0.f, 0.f);
	// Look toward the interaction point.
	FVector To = InteractPointLocation - Loc;
	To.Z = 0.f;
	if (!To.IsNearlyZero()) Rot = To.Rotation();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	HouseChar = W->SpawnActor<ACBJQOperativeCharacter>(ACBJQOperativeCharacter::StaticClass(), FTransform(Rot, Loc + FVector(0.f, 0.f, 2.f)), P);
	if (!HouseChar) return;
	HouseChar->BindOperativeSlot(0, TEXT("girl001"));
	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		PC->Possess(HouseChar);
		PC->SetControlRotation(Rot + FRotator(-10.f, 0.f, 0.f));
		if (HouseChar->CameraBoom)
		{
			HouseChar->CameraBoom->bUsePawnControlRotation = false;
			HouseChar->CameraBoom->SetRelativeRotation(FRotator(-10.f, 0.f, 0.f));
			HouseChar->CameraBoom->bDoCollisionTest = false;
			HouseChar->CameraBoom->TargetArmLength = 320.f;
			HouseChar->CameraBoom->SocketOffset = FVector(0.f, 0.f, 45.f);
		}
		HouseChar->TargetArmLengthConfig = 320.f;
	}
}

void ACBJQHouseGameMode::ApplyHouseOutfit(const FCBJQHouseOutfitRes& R)
{
	// Drive the existing unit/outfit resolver through its console variables, then apply visuals.
	if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.Unit")))
	{
		CV->Set(*R.UnitId, ECVF_SetByGameSetting);
	}
	if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.Skin")))
	{
		CV->Set(*R.OutfitSkinId, ECVF_SetByGameSetting);
	}
	if (HouseChar)
	{
		HouseChar->BindOperativeSlot(0, TEXT("girl001"));
		const bool bOk = HouseChar->ApplyOperativeVisuals();
		const FString Variant = FCBJQCharacterSkin::GetVariantForGirl(TEXT("girl001"));
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE outfit_applied ok=%d unit=%s outfit=%s variant=%s requested=%s state=%s"),
			bOk ? 1 : 0, *R.UnitId, *R.OutfitSkinId, *Variant, *R.Variant, *HouseChar->VisualMeshState);
	}
}

void ACBJQHouseGameMode::UpdateHouseAnims()
{
	if (!HouseChar) return;
	// For the base fallback character the face/body assets live on the base girl; for variants the
	// variant path is used by the character's house override (base path fallback inside the loader).
	HouseChar->SetHouseAnimOverride(Interaction.FaceSuffix(), Interaction.BodySuffix(), true);
}

FString ACBJQHouseGameMode::GetDialogueText() const
{
	if (Interaction.State == CBJQHouse::EInteractState::Talking)
	{
		return CBJQHouse::FInteraction::LineText(Interaction.LineIndex);
	}
	if (Interaction.State == CBJQHouse::EInteractState::QTEPending)
	{
		return FString::Printf(TEXT("QTE: 按 %s"), *CBJQHouse::FInteraction::QtePromptKey());
	}
	if (Interaction.State == CBJQHouse::EInteractState::QTEResult && Interaction.bLastQteOk)
	{
		return TEXT("……嗯，一言为定。");
	}
	return FString();
}

FString ACBJQHouseGameMode::GetStateText() const
{
	return FString::Printf(TEXT("state=%s line=%d fails=%d near=%d"), Interaction.StateName(), Interaction.LineIndex, Interaction.QteFails, bNearInteractPoint ? 1 : 0);
}

void ACBJQHouseGameMode::StartInteraction()
{
	if (!HouseChar) return;
	const float Dist = FVector::Dist2D(HouseChar->GetActorLocation(), InteractPointLocation);
	if (Dist > InteractRadius)
	{
		StatusMessage = FString::Printf(TEXT("距离交互点过远 (%.0f / %.0f)"), Dist, InteractRadius);
		return;
	}
	if (Interaction.Start())
	{
		StatusMessage.Reset();
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=%s line=%d text=%s"), Interaction.StateName(), Interaction.LineIndex, *CBJQHouse::FInteraction::LineText(Interaction.LineIndex));
		UpdateHouseAnims();
	}
}

void ACBJQHouseGameMode::PressQteKey(bool bCorrect)
{
	if (Interaction.PressQte(bCorrect))
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=%s ok=1 face=%s body=%s"), Interaction.StateName(), *Interaction.FaceSuffix(), *Interaction.BodySuffix());
		UpdateHouseAnims();
	}
	else if (Interaction.State == CBJQHouse::EInteractState::QTEPending)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=qte ok=0 fails=%d"), Interaction.QteFails);
	}
}

void ACBJQHouseGameMode::ReturnToMain()
{
	if (bReturnedToMain) return;
	bReturnedToMain = true;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE return_to_main target=%s"), *CBJQHouse::BackMapPath());
	if (UWorld* W = GetWorld())
	{
		UGameplayStatics::SetGamePaused(W, false);
		UGameplayStatics::OpenLevel(W, FName(*CBJQHouse::BackMapPath()));
	}
}

void ACBJQHouseGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* W = GetWorld();
	if (!W) return;
	APlayerController* PC = W->GetFirstPlayerController();
	const double WallNow = FPlatformTime::Seconds();

	// Input: E interact/advance, F QTE confirm, Esc/Backspace return to main.
	if (PC && !bReturnedToMain)
	{
		if (PC->WasInputKeyJustPressed(EKeys::E))
		{
			if (Interaction.State == CBJQHouse::EInteractState::Idle) StartInteraction();
			else if (Interaction.State == CBJQHouse::EInteractState::Talking)
			{
				if (Interaction.PressInteract())
				{
					if (Interaction.State == CBJQHouse::EInteractState::QTEPending)
					{
						UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=%s prompt=%s"), Interaction.StateName(), *CBJQHouse::FInteraction::QtePromptKey());
					}
					else
					{
						UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=%s line=%d text=%s"), Interaction.StateName(), Interaction.LineIndex, *CBJQHouse::FInteraction::LineText(Interaction.LineIndex));
					}
				}
			}
		}
		if (PC->WasInputKeyJustPressed(EKeys::F) && Interaction.State == CBJQHouse::EInteractState::QTEPending)
		{
			PressQteKey(true);
		}
		if (PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::BackSpace))
		{
			ReturnToMain();
			return;
		}
	}

	const CBJQHouse::EInteractState PrevState = Interaction.State;
	Interaction.Advance(DeltaSeconds);
	if (PrevState != Interaction.State)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=%s line=%d"), Interaction.StateName(), Interaction.LineIndex);
	}
	if (HouseChar)
	{
		bNearInteractPoint = FVector::Dist2D(HouseChar->GetActorLocation(), InteractPointLocation) <= InteractRadius;
	}
	UpdateHouseAnims();

	if (!bLoggedCam && WallNow - WallStart > 2.5 && HouseChar)
	{
		bLoggedCam = true;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE cam char_loc=%s cam_loc=%s arm=%.0f state=%s"), *HouseChar->GetActorLocation().ToString(), HouseChar->CameraComponent ? *HouseChar->CameraComponent->GetComponentLocation().ToString() : TEXT("none"), HouseChar->TargetArmLengthConfig, *HouseChar->VisualMeshState);
		if (HouseChar->GetMesh())
		{
			const FBoxSphereBounds MB = HouseChar->GetMesh()->Bounds;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE cam mesh_origin=%s mesh_extent=%s rel_scale=%s actor_scale=%s"), *MB.Origin.ToString(), *MB.BoxExtent.ToString(), *HouseChar->GetMesh()->GetRelativeScale3D().ToString(), *HouseChar->GetActorScale3D().ToString());
		}
		if (HouseCamera)
		{
			const FVector C = HouseCamera->GetActorLocation();
			const FVector T = FVector(-100.f, -60.f, 140.f);
			FHitResult Hit;
			if (W->LineTraceSingleByChannel(Hit, C, T, ECC_WorldStatic))
			{
				UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE cam blocked by=%s dist=%.1f hit=%s"), Hit.GetActor() ? *Hit.GetActor()->GetName() : TEXT("none"), Hit.Distance, *Hit.ImpactPoint.ToString());
			}
			else
			{
				UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE cam line_to_char clear"));
			}
		}
	}
	if (!HUDWidget)
	{
		if (APlayerController* PCh = W->GetFirstPlayerController())
		{
			HUDWidget = CreateWidget<UCBJQHUDWidget>(PCh, UCBJQHUDWidget::StaticClass());
			if (HUDWidget) HUDWidget->AddToViewport(10);
		}
	}
	if (HouseCamera)
	{
		if (APlayerController* PCam = W->GetFirstPlayerController()) PCam->SetViewTarget(HouseCamera);
		const bool bCloseStage = (StageName == TEXT("talk") || StageName == TEXT("qte") || StageName == TEXT("qteok"));
		const FVector CamLoc = bCloseStage ? FVector(-100.f, 115.f, 150.f) : FVector(-180.f, 180.f, 190.f);
		const FVector LookAt = bCloseStage ? FVector(-100.f, -60.f, 95.f) : FVector(-100.f, -60.f, 140.f);
		HouseCamera->SetActorLocationAndRotation(CamLoc, (LookAt - CamLoc).Rotation());
	}
	// Scripted showcase stages: -CBJQHouseStage=<idle|talk|qte|qteok|locked> + optional -CBJQHouseShot=<png>.
	if (!StageName.IsEmpty())
	{
		const double T = WallNow - WallStart;
		if (T >= 1.5 && !bAutoStarted && Interaction.State == CBJQHouse::EInteractState::Idle && (StageName == TEXT("talk") || StageName == TEXT("qte") || StageName == TEXT("qteok")))
		{
			bAutoStarted = true;
			
			StartInteraction();
			StageStepTime = WallNow;
		}
		if (Interaction.State == CBJQHouse::EInteractState::Talking && (StageName == TEXT("qte") || StageName == TEXT("qteok")) && WallNow - StageStepTime >= 1.2)
		{
			Interaction.PressInteract();
			StageStepTime = WallNow;
			if (Interaction.State == CBJQHouse::EInteractState::QTEPending)
				UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE state=qte prompt=%s"), *CBJQHouse::FInteraction::QtePromptKey());
		}
		if (StageName == TEXT("qteok") && Interaction.State == CBJQHouse::EInteractState::QTEPending && WallNow - StageStepTime >= 1.0)
		{
			PressQteKey(true);
			StageStepTime = WallNow;
		}
		const double ShotAt = (StageName == TEXT("qteok")) ? 7.2 : 9.0;
		if (!ShotPath.IsEmpty() && !bShotTaken && T >= ShotAt)
		{
			bShotTaken = true;
			FScreenshotRequest::RequestScreenshot(ShotPath, true, false);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE shot=%s state=%s unit=%s outfit=%s variant=%s"), *ShotPath, Interaction.StateName(), *OutfitRes.UnitId, *OutfitRes.OutfitSkinId, *OutfitRes.Variant);
			QuitAtWall = WallNow + 1.5;
		}
		if (QuitAtWall > 0.0 && WallNow >= QuitAtWall)
		{
			QuitAtWall = -1.0;
			if (PC) PC->ConsoleCommand(TEXT("quit"));
		}
	}
}
