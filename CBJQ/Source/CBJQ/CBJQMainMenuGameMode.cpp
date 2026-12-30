#include "CBJQMainMenuGameMode.h"
#include "CBJQSlateClick.h"
#include "CBJQMainWidget.h"
#include "CBJQCharacterUnit.h"
#include "CBJQCharacterSkin.h"
#include "CBJQOperativeCharacter.h"
#include "CBJQLoginFlow.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/ConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Engine/World.h"
#include "Engine/Texture2D.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/DateTime.h"
#include "HAL/PlatformTime.h"
#include "EngineUtils.h"
#include "UnrealClient.h"

namespace
{
	// Board character capsule centre at Z=96 (CharacterMovement capsule half-height) so its feet rest at Z=0.
	// Camera pulled back for a full-body framing in the right 55-70% of the screen (FOV 38).
	const FVector GMainCharLoc(0.f, 126.f, 96.f); // v6: centre-left stage (screen x ~0.36)
	const FVector GMainCamLoc(500.f, 40.f, 148.f); // v6: pulled back so the full body fits between the top bar and bottom row
	const FVector GMainCamLookAt(0.f, 80.f, 92.f);

	void SetStringCVar(const TCHAR* Name, const FString& Value)
	{
		if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			CV->Set(*Value, ECVF_SetByGameSetting);
		}
	}
}

ACBJQMainMenuGameMode::ACBJQMainMenuGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
}

double ACBJQMainMenuGameMode::GetWallNow() const
{
	return FPlatformTime::Seconds() - WallStart;
}

TArray<FString> ACBJQMainMenuGameMode::BackgroundKeys()
{
	TArray<FString> K = { TEXT("001"), TEXT("002") };
	for (int32 i = 1; i <= 14; ++i) K.Add(FString::Printf(TEXT("G%03d"), i));
	return K;
}

void ACBJQMainMenuGameMode::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Super::EndPlay(EndPlayReason);
}

UTexture2D* ACBJQMainMenuGameMode::GetPortraitTexture(int32 UnitIdx) const
{
	if (!PortraitTextures.IsValidIndex(UnitIdx)) return nullptr;
	return PortraitTextures[UnitIdx];
}

UTexture2D* ACBJQMainMenuGameMode::GetIcon(const FString& Name)
{
	if (TObjectPtr<UTexture2D>* Found = IconCache.Find(Name))
	{
		return Found->Get();
	}
	const FString Path = FString::Printf(TEXT("/Game/CBJQ/MainUI/Icons/%s.%s"), *Name, *Name);
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *Path);
	IconCache.Add(Name, Tex);
	return Tex;
}

UObject* ACBJQMainMenuGameMode::GetFontFace(bool bTitle) const
{
	return bTitle ? FontTitle.Get() : FontBody.Get();
}

void ACBJQMainMenuGameMode::ApplyBackground(const FString& Key)
{
	const TArray<FString> Keys = BackgroundKeys();
	FString K = Key;
	K.TrimStartAndEndInline();
	if (!Keys.Contains(K))
	{
		K = TEXT("001");
	}
	BgKey = K;
	const FString Path = FString::Printf(TEXT("/Game/CBJQ/MainUI/T_Main_BG_%s.T_Main_BG_%s"), *K, *K);
	BgTexture = LoadObject<UTexture2D>(nullptr, *Path);
	if (!BgPlane.IsValid())
	{
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(TEXT("MainBGPlane")))
			{
				BgPlane = *It;
				break;
			}
		}
	}
	bool bPlaneSet = false;
	if (BgPlane.IsValid() && BgTexture)
	{
		if (AStaticMeshActor* Plane = Cast<AStaticMeshActor>(BgPlane.Get()))
		{
			if (UStaticMeshComponent* Comp = Plane->GetStaticMeshComponent())
			{
				if (!BgMID)
				{
					if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/CBJQ/MainUI/M_MainBG.M_MainBG")))
					{
						BgMID = UMaterialInstanceDynamic::Create(Base, this);
					}
				}
				if (BgMID)
				{
					BgMID->SetTextureParameterValue(TEXT("BG"), BgTexture);
					Comp->SetMaterial(0, BgMID);
					bPlaneSet = true;
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN bg=%s texture=%s plane=%d asset=%s"), *BgKey, BgTexture ? TEXT("ok") : TEXT("missing"), bPlaneSet ? 1 : 0, *Path);
	if (AStaticMeshActor* Plane = Cast<AStaticMeshActor>(BgPlane.Get()))
	{
		const FVector Loc = Plane->GetActorLocation();
		const FRotator Rot = Plane->GetActorRotation();
		const FVector Sc = Plane->GetActorScale3D();
		FVector Ext(0.f);
		if (UStaticMeshComponent* Comp = Plane->GetStaticMeshComponent()) Ext = Comp->Bounds.BoxExtent;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN bg_plane loc=%s rot=%s scale=%s extent=%s"), *Loc.ToString(), *Rot.ToString(), *Sc.ToString(), *Ext.ToString());
	}
}

void ACBJQMainMenuGameMode::CycleBackground(int32 Delta)
{
	const TArray<FString> Keys = BackgroundKeys();
	int32 Idx = Keys.IndexOfByKey(BgKey);
	if (Idx == INDEX_NONE) Idx = 0;
	Idx = (Idx + Delta) % Keys.Num();
	if (Idx < 0) Idx += Keys.Num();
	ApplyBackground(Keys[Idx]);
}

void ACBJQMainMenuGameMode::BeginPlay()
{
	Super::BeginPlay();
	WallStart = FPlatformTime::Seconds();
	UWorld* W = GetWorld();
	if (!W) return;

	Version = CBJQLogin::VersionText();
	if (Version == TEXT("W") || Version == TEXT("W0") || Version.Len() < 3) Version = TEXT("W1.0.0.0");

	FString UnitTok = TEXT("girl001");
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainUnit="), UnitTok);
	UnitIndex = CBJQMain::FindUnitIndex(UnitTok);
	if (UnitIndex < 0) UnitIndex = 0;
	FString OutfitTok;
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainOutfit="), OutfitTok);
	OutfitIndex = CBJQMain::FindOutfitIndex(UnitIndex, OutfitTok);
	FString BgTok = TEXT("001");
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainBg="), BgTok);
	FString Preset;
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainPreset="), Preset);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainShot="), ShotPath);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainShotDelay="), ShotDelay);
	ShotDelay = FMath::Clamp(ShotDelay, 0.5f, 60.f);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSim="), SimInput);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSimDelay="), SimDelay);
	SimDelay = FMath::Clamp(SimDelay, 0.1f, 30.f);

	// Original UI fonts (FontFace assets imported from recon export/fonts/UI/Font).
	FontBody = LoadObject<UObject>(nullptr, TEXT("/Game/CBJQ/MainUI/Fonts/F_MainBody.F_MainBody"));
	FontTitle = LoadObject<UObject>(nullptr, TEXT("/Game/CBJQ/MainUI/Fonts/F_MainTitle.F_MainTitle"));

	// Original main-lobby background behind the 3D board character.
	ApplyBackground(BgTok);

	// Board-character portraits for the role panel (existing /Game/CBJQ/UI unit portraits).
	const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
	PortraitTextures.SetNum(Units.Num());
	for (int32 i = 0; i < Units.Num(); ++i)
	{
		PortraitTextures[i] = LoadObject<UTexture2D>(nullptr, *FCBJQCharacterUnit::PortraitPath(Units[i]));
	}
	AvatarTexture = PortraitTextures.IsValidIndex(UnitIndex) ? PortraitTextures[UnitIndex].Get() : nullptr;

	MainCamera = W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform((GMainCamLookAt - GMainCamLoc).Rotation(), GMainCamLoc));
	if (MainCamera)
	{
		if (UCameraComponent* Cam = MainCamera->GetCameraComponent()) Cam->SetFieldOfView(38.f);
		if (APlayerController* PC = W->GetFirstPlayerController()) PC->SetViewTarget(MainCamera);
	}

	SpawnBoardCharacter();

	if (Preset == TEXT("rolepanel")) bRolePanelOpen = true;
	else if (Preset == TEXT("setting")) bSettingPanelOpen = true;

	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		MainWidget = CreateWidget<UCBJQMainWidget>(PC, UCBJQMainWidget::StaticClass());
		if (MainWidget)
		{
			MainWidget->AddToViewport(10);
			FInputModeUIOnly Mode;
			Mode.SetWidgetToFocus(MainWidget->TakeWidget());
			Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
			PC->SetInputMode(Mode);
			PC->bShowMouseCursor = true;
			MainWidget->SetKeyboardFocus();
		}
	}

	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN state=enter map=%s unit=%s outfit=%s bg=%s preset=%s shot=%s sim=%s fonts=%d/%d icons=%d cam=%s look=%s"),
		*CBJQMain::LobbyMapPath(), Units[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId, *BgKey,
		Preset.IsEmpty() ? TEXT("none") : *Preset, ShotPath.IsEmpty() ? TEXT("none") : *ShotPath,
		SimInput.IsEmpty() ? TEXT("none") : *SimInput, FontBody ? 1 : 0, FontTitle ? 1 : 0, IconCache.Num(),
		*GMainCamLoc.ToString(), *GMainCamLookAt.ToString());
}

void ACBJQMainMenuGameMode::SpawnBoardCharacter()
{
	UWorld* W = GetWorld();
	if (!W || BoardChar) return;
	FVector To = GMainCamLoc - GMainCharLoc;
	To.Z = 0.f;
	const FRotator Rot = To.IsNearlyZero() ? FRotator::ZeroRotator : To.Rotation();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	BoardChar = W->SpawnActor<ACBJQOperativeCharacter>(ACBJQOperativeCharacter::StaticClass(), FTransform(Rot, GMainCharLoc), P);
	if (!BoardChar)
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN board_char=missing"));
		return;
	}
	ApplySelection(TEXT("begin_play"));
}

void ACBJQMainMenuGameMode::ApplySelection(const TCHAR* Source)
{
	const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
	const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
	if (Units.Num() == 0 || Outfits.Num() == 0) return;
	UnitIndex = CBJQMain::WrapIndex(UnitIndex, 0, Units.Num());
	OutfitIndex = CBJQMain::ClampOutfitIndex(UnitIndex, OutfitIndex);
	const FCBJQUnitDef& U = Units[UnitIndex];
	const FCBJQOutfitDef& O = Outfits[OutfitIndex];
	SetStringCVar(TEXT("r.CBJQ.Unit"), U.UnitId);
	SetStringCVar(TEXT("r.CBJQ.Skin"), O.SkinId);
	bool bOk = false;
	FString Variant;
	if (BoardChar)
	{
		BoardChar->BindOperativeSlot(0, U.GirlId);
		bOk = BoardChar->ApplyOperativeVisuals();
		Variant = FCBJQCharacterSkin::GetVariantForGirl(U.GirlId);
		AnimSuffixes = CBJQMain::TouchAnimSuffixesFor(U.GirlId);
		TouchAnimIdx = 0;
		BoardChar->ClearHouseAnimOverride();
		BoardChar->SetHouseAnimOverride(CBJQMain::FaceIdleSuffixFor(U.GirlId), CBJQMain::BodyIdleSuffixFor(U.GirlId), true);
		if (PortraitTextures.IsValidIndex(UnitIndex)) AvatarTexture = PortraitTextures[UnitIndex];
		ApplyLobbyMaterials();
		if (USkeletalMeshComponent* BodyComp = BoardChar->GetMesh())
		{
			BaseMeshRelLocation = BodyComp->GetRelativeLocation();
			BaseMeshRelRotation = BodyComp->GetRelativeRotation();
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN apply source=%s unit=%s girl=%s outfit=%s variant=%s ok=%d board=%d"),
		Source, U.UnitId, U.GirlId, O.SkinId, Variant.IsEmpty() ? TEXT("base") : *Variant, bOk ? 1 : 0, BoardChar ? 1 : 0);
}

void ACBJQMainMenuGameMode::ApplyLobbyMaterials()
{
	LobbyMatApplied = 0;
	if (!BoardChar) return;
	// Lobby-only skin upgrade: reuse the R1-C "weak" RealismPilot MI set (detail tiling + RoughC breakup +
	// SSS) on the board character instance. Loaded by MI name so the global MI assets are never modified.
	// v8: optional low-risk R1-D pilot (clone of weak with Specular 0.46->0.62, SubsurfaceStrength 0.70->0.82,
	// OilSpecBoost_body 0.08->0.12, nudged toward original MI values); default OFF (r.CBJQ.PilotSkinD=0).
	static TAutoConsoleVariable<int32> PilotSkinDCVar(
		TEXT("r.CBJQ.PilotSkinD"),
		0,
		TEXT("v8 lobby skin pilot D (higher specular/SSS/oil toward original MI values): 0=off (default SkinC weak), 1=SkinD weak"));
	const bool bSkinD = PilotSkinDCVar.GetValueOnAnyThread() != 0 || FParse::Param(FCommandLine::Get(), TEXT("CBJQPilotSkinD"));
	const TCHAR* SkinFolder = bSkinD ? TEXT("SkinD/weak") : TEXT("SkinC/weak");
	TArray<USkeletalMeshComponent*> Comps;
	if (USkeletalMeshComponent* BodyComp = BoardChar->GetMesh()) Comps.Add(BodyComp);
	if (BoardChar->FaceMesh) Comps.Add(BoardChar->FaceMesh);
	for (USkeletalMeshComponent* Comp : Comps)
	{
		const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
		for (int32 i = 0; i < Comp->GetNumMaterials(); ++i)
		{
			if (!SlotNames.IsValidIndex(i)) continue;
			const FString SN = SlotNames[i].ToString();
			const bool bSkinSlot = (SN.Contains(TEXT("face01_inst")) || SN.Contains(TEXT("body00_inst"))) && !SN.Contains(TEXT("shadow"));
			if (!bSkinSlot) continue;
			UMaterialInterface* Cur = Comp->GetMaterial(i);
			if (!Cur) continue;
			const FString Path = FString::Printf(TEXT("/Game/CBJQ/RealismPilot/%s/%s"), SkinFolder, *Cur->GetName());
			if (UMaterialInterface* LobbyMI = LoadObject<UMaterialInterface>(nullptr, *Path))
			{
				Comp->SetMaterial(i, LobbyMI);
				++LobbyMatApplied;
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lobby_mat applied=%d unit=%s outfit=%s source=%s"), LobbyMatApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId, SkinFolder);
}

void ACBJQMainMenuGameMode::SetToast(const FString& Text, float Sec)
{
	ToastText = Text;
	ToastUntil = GetWallNow() + Sec;
}

void ACBJQMainMenuGameMode::OpenMap(const FString& Map, const TCHAR* Why)
{
	if (bLevelOpenRequested) return;
	bLevelOpenRequested = true;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN state=open_level map=%s why=%s unit=%s outfit=%s"), *Map, Why,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
	if (UWorld* W = GetWorld()) UGameplayStatics::OpenLevel(W, FName(*Map));
}

void ACBJQMainMenuGameMode::OnLevelPressed()
{
	OpenMap(CBJQMain::MissionMapPath(), TEXT("level_button"));
}

void ACBJQMainMenuGameMode::OnDormPressed()
{
	OpenMap(CBJQMain::HouseMapPath(), TEXT("dorm_button"));
}

void ACBJQMainMenuGameMode::OnBackToLogin()
{
	OpenMap(CBJQMain::LoginMapPath(), TEXT("setting_back_login"));
}

void ACBJQMainMenuGameMode::OnQuit()
{
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN action=quit state=quit"));
	UKismetSystemLibrary::QuitGame(this, GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr, EQuitPreference::Quit, false);
}

void ACBJQMainMenuGameMode::OnUnavailable(CBJQMain::EAction Action)
{
	SetToast(FString::Printf(TEXT("%s · 未开放"), CBJQMain::ActionLabel(Action)));
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN action=%s state=not_open"), CBJQMain::ActionKey(Action));
}

void ACBJQMainMenuGameMode::HandleAction(CBJQMain::EAction Action)
{
	using CBJQMain::EAction;
	switch (Action)
	{
	case EAction::Level: OnLevelPressed(); break;
	case EAction::Role: SetRolePanelOpen(!bRolePanelOpen); break;
	case EAction::Setting: SetSettingPanelOpen(!bSettingPanelOpen); break;
	case EAction::Dorm: OnDormPressed(); break;
	case EAction::None: break;
	default: OnUnavailable(Action); break;
	}
}

void ACBJQMainMenuGameMode::SetRolePanelOpen(bool bOpen)
{
	bRolePanelOpen = bOpen;
	if (bOpen) bSettingPanelOpen = false;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN state=rolepanel open=%d unit=%s"), bOpen ? 1 : 0, FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId);
}

void ACBJQMainMenuGameMode::SetSettingPanelOpen(bool bOpen)
{
	bSettingPanelOpen = bOpen;
	if (bOpen) bRolePanelOpen = false;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN state=setting open=%d"), bOpen ? 1 : 0);
}

void ACBJQMainMenuGameMode::SelectUnit(int32 Index, const TCHAR* Source)
{
	const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
	if (!Units.IsValidIndex(Index)) return;
	UnitIndex = Index;
	OutfitIndex = Units[Index].OutfitBegin;
	ApplySelection(Source);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN unit_switch source=%s index=%d unit=%s girl=%s outfit=%s"), Source, UnitIndex,
		Units[UnitIndex].UnitId, Units[UnitIndex].GirlId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
}

void ACBJQMainMenuGameMode::CycleUnit(int32 Delta)
{
	const int32 N = CBJQMain::NumUnits();
	if (N <= 0) return;
	SelectUnit(CBJQMain::WrapIndex(UnitIndex, Delta, N), TEXT("key_unit"));
}

void ACBJQMainMenuGameMode::SelectOutfit(int32 Index, const TCHAR* Source)
{
	if (!FCBJQCharacterUnit::Outfits().IsValidIndex(Index)) return;
	const int32 Clamped = CBJQMain::ClampOutfitIndex(UnitIndex, Index);
	if (Clamped == INDEX_NONE) return;
	OutfitIndex = Clamped;
	ApplySelection(Source);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN outfit_switch source=%s unit=%s outfit=%s name=%s"), Source,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId, FCBJQCharacterUnit::Outfits()[OutfitIndex].NameZh);
}

void ACBJQMainMenuGameMode::CycleOutfit(int32 Delta)
{
	const int32 Next = CBJQMain::StepOutfitIndex(UnitIndex, OutfitIndex, Delta);
	if (Next != INDEX_NONE) SelectOutfit(Next, TEXT("key_outfit"));
}

void ACBJQMainMenuGameMode::TouchRole()
{
	const FString Girl = FCBJQCharacterUnit::AllUnits()[UnitIndex].GirlId;
	if (AnimSuffixes.Num() == 0) AnimSuffixes = CBJQMain::TouchAnimSuffixesFor(Girl);
	if (AnimSuffixes.Num() == 0 || !BoardChar) return;
	TouchAnimIdx = (TouchAnimIdx + 1) % AnimSuffixes.Num();
	const FString& Suffix = AnimSuffixes[TouchAnimIdx];
	BoardChar->SetHouseAnimOverride(CBJQMain::FaceIdleSuffixFor(Girl), Suffix, true);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN touch_anim unit=%s index=%d/%d body=%s face=%s"), FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId,
		TouchAnimIdx + 1, AnimSuffixes.Num(), *Suffix, *CBJQMain::FaceIdleSuffixFor(Girl));
}

void ACBJQMainMenuGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWallNow();
	// Idle life: subtle breathing bob + slow body sway on the board character mesh (no extra assets).
	if (BoardChar)
	{
		if (USkeletalMeshComponent* BodyComp = BoardChar->GetMesh())
		{
			const float T = static_cast<float>(Now);
			const float Breath = FMath::Sin(T * (2.f * PI / 4.2f));
			BodyComp->SetRelativeLocation(BaseMeshRelLocation + FVector(0.f, 0.f, Breath * 1.2f));
			BodyComp->SetRelativeRotation(BaseMeshRelRotation + FRotator(FMath::Sin(T * 0.62f) * 0.6f, FMath::Sin(T * 0.45f + 0.7f) * 1.3f, FMath::Sin(T * 1.2f + 0.3f) * 0.4f));
		}
	}
	if (!SimInput.IsEmpty() && !bSimDone && Now >= SimDelay)
	{
		bSimDone = true;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN sim=%s delay=%.2f"), *SimInput, SimDelay);
		if (SimInput == TEXT("level")) OnLevelPressed();
		else if (SimInput == TEXT("slate_level"))
		{
			// fix7: real Slate hit-test click on the "作战" (Level) button center.
			if (GEngine && GEngine->GameViewport)
			{
				if (TSharedPtr<SViewport> VP = GEngine->GameViewport->GetGameViewportWidget())
				{
					const FGeometry Geo = VP->GetCachedGeometry();
					const CBJQMain::FMainLayout Lay = CBJQMain::MakeMainLayout(Geo.GetLocalSize(), UnitIndex);
					for (const CBJQMain::FButtonHit& B : Lay.Buttons)
					{
						if (B.Action == CBJQMain::EAction::Level)
						{
							const bool bOk = CBJQSlateClick::InjectViewportLocal(B.Box.GetCenter());
							UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN sim=slate_level injected=%d local=(%.0f,%.0f)"), bOk ? 1 : 0, B.Box.GetCenter().X, B.Box.GetCenter().Y);
							break;
						}
					}
				}
			}
		}
		else if (SimInput == TEXT("dorm")) OnDormPressed();
		else if (SimInput == TEXT("role")) SetRolePanelOpen(true);
		else if (SimInput == TEXT("setting")) SetSettingPanelOpen(true);
		else if (SimInput == TEXT("touch")) TouchRole();
		else if (SimInput == TEXT("unit")) CycleUnit(1);
		else if (SimInput == TEXT("outfit")) CycleOutfit(1);
		else if (SimInput == TEXT("bg")) CycleBackground(1);
	}
	if (!ShotPath.IsEmpty() && !bShotTaken && Now >= ShotDelay)
	{
		bShotTaken = true;
		FScreenshotRequest::RequestScreenshot(ShotPath, true, false);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN shot=%s unit=%s outfit=%s bg=%s rolepanel=%d setting=%d state=%s"), *ShotPath,
			FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId, *BgKey,
			bRolePanelOpen ? 1 : 0, bSettingPanelOpen ? 1 : 0, FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId);
		QuitAtWall = Now + 1.5;
	}
	if (QuitAtWall > 0.0 && Now >= QuitAtWall)
	{
		QuitAtWall = -1.0;
		if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
		{
			PC->ConsoleCommand(TEXT("quit"));
		}
	}
}
