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
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/DateTime.h"
#include "HAL/PlatformTime.h"
#include "EngineUtils.h"
#include "UnrealClient.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/PointLight.h"
#include "Engine/SpotLight.h"
#include "Engine/RectLight.h"
#include "Engine/PostProcessVolume.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/LightComponent.h"
#include "Engine/Engine.h"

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

	// Lookdev round 01 switches (docs/LOOKDEV.md): all default off, runtime-only.
	bShotNoUI = FParse::Param(FCommandLine::Get(), TEXT("CBJQMainShotNoUI"));
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainCamPreset="), CamPreset);
	CamPreset = CamPreset.ToLower();
	if (CamPreset != TEXT("half") && CamPreset != TEXT("face")) CamPreset = TEXT("full");
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainFillScale="), FillScale);
	FillScale = FMath::Clamp(FillScale, 0.f, 4.f);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainFreezePose="), FreezePoseTime);
	if (FreezePoseTime < 0.f) FreezePoseTime = -1.f;
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainFaceClip="), FaceClip);
	// Lookdev round 02 switch (docs/LOOKDEV.md): soft contact-shadow plane under the feet, default off.
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainContactShadow="), ContactShadowStrength);
	ContactShadowStrength = FMath::Clamp(ContactShadowStrength, 0.f, 2.f);
	// Lookdev round 03 switch (outfit & equipment): weapon-metal pilot, default off (0 = no override at all).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainOutfitWeaponMetallic="), OutfitWeaponMetallic);
	OutfitWeaponMetallic = FMath::Clamp(OutfitWeaponMetallic, 0.f, 1.f);
	// Lookdev round 03b switch (leather vs cloth): leather-slot Roughness pilot, default off (0 = no override at all).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainOutfitLeatherRoughness="), OutfitLeatherRoughness);
	OutfitLeatherRoughness = FMath::Clamp(OutfitLeatherRoughness, 0.f, 1.f);
	// Lookdev round 04 switch (hair & eyes): hair-slot Roughness pilot, default off (0 = no override at all).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainOutfitHairRoughness="), OutfitHairRoughness);
	OutfitHairRoughness = FMath::Clamp(OutfitHairRoughness, 0.f, 1.f);
	// Lookdev round 05 switch (skin): skin-slot SubsurfaceStrength pilot, default off (0 = no override at all).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSkinSubsurface="), OutfitSkinSubsurface);
	OutfitSkinSubsurface = FMath::Clamp(OutfitSkinSubsurface, 0.f, 1.f);
	// Lookdev round 05b switch (skin): skin-slot Specular pilot, default off (0 = no override at all).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSkinSpecular="), OutfitSkinSpecular);
	OutfitSkinSpecular = FMath::Clamp(OutfitSkinSpecular, 0.f, 1.f);
	// UE skin v2 switch (skin): skin-slot RoughnessScale compensation, default off (0 = no override at all, max 4.0).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSkinRoughnessScale="), OutfitSkinRoughnessScale);
	OutfitSkinRoughnessScale = FMath::Clamp(OutfitSkinRoughnessScale, 0.f, 4.f);
	// UE skin v2b switch (skin): skin v2 compensation preset (RoughnessScale+BloodStrength+OilStrength), default off (0 = nothing applied).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSkinV2="), OutfitSkinV2);
	OutfitSkinV2 = FMath::Clamp(OutfitSkinV2, 0.f, 1.f);
	// UE skin v2c switch (skin): skin WarmTint vector override (blood warmth), default off (0 = nothing applied).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSkinWarmTint="), OutfitSkinWarmTint);
	OutfitSkinWarmTint = FMath::Clamp(OutfitSkinWarmTint, 0.f, 1.f);
	// UE skin v2d switch (skin): halve PoreTiling/FinePoreTiling (pore UV frequency) on the three skin slots, default off (0 = nothing applied).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainSkinPoreTiling="), OutfitSkinPoreTiling);
	OutfitSkinPoreTiling = FMath::Clamp(OutfitSkinPoreTiling, 0.f, 1.f);
	// UE skin v2e switch (PPV exposure): runtime-only AutoExposureBias override on all APostProcessVolumes; default off (not passed = no change).
	if (FParse::Value(FCommandLine::Get(), TEXT("CBJQMainPpvExposureBias="), PpvExposureBiasOverride))
	{
		PpvExposureBiasOverride = FMath::Clamp(PpvExposureBiasOverride, -4.f, 4.f);
		bPpvExposureBiasSet = true;
	}
	// UE skin v2f default (light intensity): directional light scale defaults to 0.7 in the lobby; -CBJQMainLightScale=<float>
	// overrides it (clamp [0.05,4]); -CBJQMainLightScale=1 restores the legacy unscaled lights (on=0 applied=0). Runtime-only.
	LightScale = 0.7f;
	bLightScaleExplicit = false;
	if (FParse::Value(FCommandLine::Get(), TEXT("CBJQMainLightScale="), LightScale))
	{
		LightScale = FMath::Clamp(LightScale, 0.05f, 4.f);
		bLightScaleExplicit = true;
	}
	bLightScaleSet = !FMath::IsNearlyEqual(LightScale, 1.0f, 1e-4f);
	// Lookdev round 06 switch (performance): optional frame-time sampling + log, default off (no overhead when off).
	bPerfLog = FParse::Param(FCommandLine::Get(), TEXT("CBJQMainPerfLog"));
	// Lookdev round 07 switch (environment light): runtime-only Movable SkyLight, default off (0 = nothing spawned).
	FParse::Value(FCommandLine::Get(), TEXT("CBJQMainEnvLight="), EnvLightIntensity);
	EnvLightIntensity = FMath::Clamp(EnvLightIntensity, 0.f, 4.f);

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
	LogLookdevScene();
	if (EnvLightIntensity <= 0.f) LogLookdevEnv(TEXT("idle"));
	if (FillScale != 1.f) ApplyLookdevFill();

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
		if (!FaceClip.IsEmpty())
		{
			BoardChar->SetHouseAnimOverride(FaceClip, CBJQMain::BodyIdleSuffixFor(U.GirlId), true);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_faceclip=%s source=%s unit=%s"), *FaceClip, Source, U.UnitId);
		}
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

	// Lookdev round 03 (outfit & equipment), single variable, runtime-only, default off:
	// evidence (Evidence/quality/2026-12-31-round03-outfit/investigation.md) shows the girl001 weapon MI
	// MI_wp04a_a001a_inst is parented to M_CBJQ_Character with Metallic=0.0 and a default black MetallicMap
	// (non-metal equipment); the Outfit V3 metal master only covers girl002/girl007 body01_metal slots.
	// Override the Metallic scalar on a MID of the weapon slot; 0 leaves the lobby exactly as before (A/A2).
	int32 OutfitWeaponApplied = 0;
	if (OutfitWeaponMetallic > 0.f)
	{
		UStaticMeshComponent* WComp = BoardChar ? BoardChar->WeaponMesh : nullptr;
		UMaterialInterface* Cur = WComp ? WComp->GetMaterial(0) : nullptr;
		if (Cur)
		{
			float Before = -1.f;
			Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Metallic")), Before);
			const FString CurName = Cur->GetName();
			const TArray<FName> WSlots = WComp->GetMaterialSlotNames();
			const FString SlotName = WSlots.Num() > 0 ? WSlots[0].ToString() : FString(TEXT("?"));
			if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
			{
				MID->SetScalarParameterValue(TEXT("Metallic"), OutfitWeaponMetallic);
				WComp->SetMaterial(0, MID);
				OutfitWeaponMID = MID;
				float After = -1.f;
				MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Metallic")), After);
				OutfitWeaponApplied = 1;
				UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_outfit slot=%s mi=%s param=Metallic before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
					*SlotName, *CurName, Before, After,
					FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_outfit slot=%s mi=%s param=Metallic before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
					*SlotName, *CurName, Before, Before);
			}
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_outfit applied=0 reason=no_weapon_material weapon_mesh=%d"), WComp ? 1 : 0);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_outfit arg=%.3f target=weapon_param_metallic on=%d applied=%d unit=%s outfit=%s"),
		OutfitWeaponMetallic, OutfitWeaponMetallic > 0.f ? 1 : 0, OutfitWeaponApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// Lookdev round 03b (leather vs cloth), single variable, runtime-only, default off:
	// evidence (Evidence/quality/2026-12-31-round03-outfit/investigation.md) shows the girl001 outfit leather
	// slots (body01/body02 are cloth M_Char_Outfit_Cloth Roughness 0.58; part01/part01_inst_2 are leather
	// M_Char_Outfit_V2 Roughness 0.52). Override ONLY Roughness on MIDs of the leather slots, matched by
	// material name; 0 leaves the lobby exactly as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitLeatherApplied = 0;
	OutfitLeatherMIDs.Reset();
	if (OutfitLeatherRoughness > 0.f)
	{
		USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr;
		if (BodyComp)
		{
			const TArray<FName> SlotNames = BodyComp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = BodyComp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				const FString CurName = Cur->GetName();
				if (!CurName.Contains(TEXT("part01_inst"))) continue;
				const FString SlotName = SlotNames.IsValidIndex(i) ? SlotNames[i].ToString() : FString(TEXT("?"));
				float Before = -1.f;
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Roughness")), Before);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetScalarParameterValue(TEXT("Roughness"), OutfitLeatherRoughness);
					BodyComp->SetMaterial(i, MID);
					OutfitLeatherMIDs.Add(MID);
					float After = -1.f;
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Roughness")), After);
					++OutfitLeatherApplied;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_outfit slot=%s mi=%s param=Roughness before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, Before, After,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_outfit slot=%s mi=%s param=Roughness before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, Before, Before);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_outfit arg=%.3f target=leather_param_roughness on=%d applied=%d unit=%s outfit=%s"),
		OutfitLeatherRoughness, OutfitLeatherRoughness > 0.f ? 1 : 0, OutfitLeatherApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// Lookdev round 04 (hair & eyes), single variable, runtime-only, default off:
	// evidence (Evidence/quality/2026-12-31-round04-hair-eye/investigation.md) shows the girl001 hair slots
	// (MI_UpgradePBR_girl001_hair01_inst / _inst_2 / _shadow_inst, parent M_Char_Hair_V2, DefaultLit Masked) carry
	// Roughness 0.36 / Specular 0.6 / Anisotropy 0.7; white hair highlights read flat near the bright bg.
	// Override ONLY Roughness on MIDs of the hair slots, matched by material name (hair01); 0 leaves the lobby
	// exactly as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitHairApplied = 0;
	OutfitHairMIDs.Reset();
	if (OutfitHairRoughness > 0.f)
	{
		USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr;
		if (BodyComp)
		{
			const TArray<FName> SlotNames = BodyComp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = BodyComp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				const FString CurName = Cur->GetName();
				if (!CurName.Contains(TEXT("hair01"))) continue;
				const FString SlotName = SlotNames.IsValidIndex(i) ? SlotNames[i].ToString() : FString(TEXT("?"));
				float Before = -1.f;
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Roughness")), Before);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetScalarParameterValue(TEXT("Roughness"), OutfitHairRoughness);
					BodyComp->SetMaterial(i, MID);
					OutfitHairMIDs.Add(MID);
					float After = -1.f;
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Roughness")), After);
					++OutfitHairApplied;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_hair slot=%s mi=%s param=Roughness before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, Before, After,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_hair slot=%s mi=%s param=Roughness before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, Before, Before);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_hair arg=%.3f target=hair_param_roughness on=%d applied=%d unit=%s outfit=%s"),
		OutfitHairRoughness, OutfitHairRoughness > 0.f ? 1 : 0, OutfitHairApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// Lookdev round 05 (skin), single variable, runtime-only, default off:
	// evidence (Evidence/quality/2026-12-31-round05-skin/investigation.md) shows the three lobby skin slots
	// (SkinC/weak MIs MI_UpgradeFace_girl001_face01_inst / _inst_2 / MI_UpgradePBR_girl001_body00_inst, parent
	// M_Char_Skin_CWeak, MSM_SUBSURFACE_PROFILE) carry SubsurfaceStrength 0.70; SkinD/weak raises it to 0.82
	// (plus Specular 0.46->0.62 / body OilSpecBoost 0.08->0.12). Override ONLY SubsurfaceStrength on MIDs of the
	// skin slots, matched by the same slot-name rule as the lobby skin replacement; 0 leaves the lobby exactly
	// as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitSkinApplied = 0;
	OutfitSkinMIDs.Reset();
	if (OutfitSkinSubsurface > 0.f)
	{
		TArray<USkeletalMeshComponent*> SkinComps;
		if (USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr) SkinComps.Add(BodyComp);
		if (BoardChar && BoardChar->FaceMesh) SkinComps.Add(BoardChar->FaceMesh);
		for (USkeletalMeshComponent* Comp : SkinComps)
		{
			const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = Comp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				if (!SlotNames.IsValidIndex(i)) continue;
				const FString SlotName = SlotNames[i].ToString();
				const bool bSkinSlot = (SlotName.Contains(TEXT("face01_inst")) || SlotName.Contains(TEXT("body00_inst"))) && !SlotName.Contains(TEXT("shadow"));
				if (!bSkinSlot) continue;
				const FString CurName = Cur->GetName();
				float Before = -1.f;
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("SubsurfaceStrength")), Before);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetScalarParameterValue(TEXT("SubsurfaceStrength"), OutfitSkinSubsurface);
					Comp->SetMaterial(i, MID);
					OutfitSkinMIDs.Add(MID);
					float After = -1.f;
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("SubsurfaceStrength")), After);
					++OutfitSkinApplied;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=SubsurfaceStrength before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, Before, After,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=SubsurfaceStrength before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, Before, Before);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin arg=%.3f target=skin_param_subsurfacestrength on=%d applied=%d unit=%s outfit=%s"),
		OutfitSkinSubsurface, OutfitSkinSubsurface > 0.f ? 1 : 0, OutfitSkinApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// Lookdev round 05b (skin, specular), single variable, runtime-only, default off:
	// evidence (Evidence/quality/2026-12-31-round05-skin/investigation.md) showed SubsurfaceStrength alone is inert
	// on M_Char_Skin_CWeak and SkinD/weak vs SkinC/weak differs on three scalars; Specular 0.46->0.62 applies to all
	// three lobby skin slots (SkinC/weak MIs MI_UpgradeFace_girl001_face01_inst / _inst_2 / MI_UpgradePBR_girl001_body00_inst).
	// Override ONLY Specular on MIDs of the skin slots, matched by the same slot-name rule as the lobby skin
	// replacement; 0 leaves the lobby exactly as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitSkinSpecularApplied = 0;
	OutfitSkinSpecularMIDs.Reset();
	if (OutfitSkinSpecular > 0.f)
	{
		TArray<USkeletalMeshComponent*> SkinSpecComps;
		if (USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr) SkinSpecComps.Add(BodyComp);
		if (BoardChar && BoardChar->FaceMesh) SkinSpecComps.Add(BoardChar->FaceMesh);
		for (USkeletalMeshComponent* Comp : SkinSpecComps)
		{
			const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = Comp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				if (!SlotNames.IsValidIndex(i)) continue;
				const FString SlotName = SlotNames[i].ToString();
				const bool bSkinSlot = (SlotName.Contains(TEXT("face01_inst")) || SlotName.Contains(TEXT("body00_inst"))) && !SlotName.Contains(TEXT("shadow"));
				if (!bSkinSlot) continue;
				const FString CurName = Cur->GetName();
				float Before = -1.f;
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Specular")), Before);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetScalarParameterValue(TEXT("Specular"), OutfitSkinSpecular);
					Comp->SetMaterial(i, MID);
					OutfitSkinSpecularMIDs.Add(MID);
					float After = -1.f;
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Specular")), After);
					++OutfitSkinSpecularApplied;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=Specular before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, Before, After,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=Specular before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, Before, Before);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin arg=%.3f target=skin_param_specular on=%d applied=%d unit=%s outfit=%s"),
		OutfitSkinSpecular, OutfitSkinSpecular > 0.f ? 1 : 0, OutfitSkinSpecularApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// UE skin v2 (investigation Evidence/quality/2026-12-31-ue-skin-v2/investigation.md), single variable, runtime-only,
	// default off: the SkinC/weak mask textures (RoughC_weak/OilMask/BloodMask) are imported sRGB=True (TC_DEFAULT) but
	// sampled as linear MASKS (SAMPLERTYPE_MASKS), so RoughC_weak is gamma-decoded (face mean 0.722 sRGB -> 0.484 linear)
	// and the skin renders glossier than the Blender v2 reference material (which uses the raw linear 0.722).
	// Override ONLY RoughnessScale on MIDs of the three lobby skin slots (same slot-name rule); RoughnessScale 1.0 -> 1.5
	// restores the effective face mean to ~0.727. 0 leaves the lobby exactly as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitSkinRoughnessScaleApplied = 0;
	OutfitSkinRoughnessScaleMIDs.Reset();
	if (OutfitSkinRoughnessScale > 0.f)
	{
		TArray<USkeletalMeshComponent*> SkinRoughComps;
		if (USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr) SkinRoughComps.Add(BodyComp);
		if (BoardChar && BoardChar->FaceMesh) SkinRoughComps.Add(BoardChar->FaceMesh);
		for (USkeletalMeshComponent* Comp : SkinRoughComps)
		{
			const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = Comp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				if (!SlotNames.IsValidIndex(i)) continue;
				const FString SlotName = SlotNames[i].ToString();
				const bool bSkinSlot = (SlotName.Contains(TEXT("face01_inst")) || SlotName.Contains(TEXT("body00_inst"))) && !SlotName.Contains(TEXT("shadow"));
				if (!bSkinSlot) continue;
				const FString CurName = Cur->GetName();
				float Before = -1.f;
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("RoughnessScale")), Before);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetScalarParameterValue(TEXT("RoughnessScale"), OutfitSkinRoughnessScale);
					Comp->SetMaterial(i, MID);
					OutfitSkinRoughnessScaleMIDs.Add(MID);
					float After = -1.f;
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("RoughnessScale")), After);
					++OutfitSkinRoughnessScaleApplied;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=RoughnessScale before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, Before, After,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=RoughnessScale before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, Before, Before);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin arg=%.3f target=skin_param_roughnessscale on=%d applied=%d unit=%s outfit=%s"),
		OutfitSkinRoughnessScale, OutfitSkinRoughnessScale > 0.f ? 1 : 0, OutfitSkinRoughnessScaleApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// UE skin v2b (Evidence/quality/2026-12-31-ue-skin-v2b/report.md), preset switch, runtime-only, default off:
	// compensates the sRGB-decoded mask textures (RoughC_weak / Blood / OilMask imported sRGB=True but sampled as linear
	// SAMPLERTYPE_MASKS) on the three lobby skin slots. Compensation constants from measured mask means (raw 8-bit vs
	// sRGB-decoded linear): RoughC_weak face ratio 0.6712 (1/ratio 1.490), body 0.6365 (1.571) -> use 1.49 for all slots;
	// Blood face ratio 0.2990 -> 0.160/0.2990=0.535; body ratio 0.5613 -> 0.140/0.5613=0.249;
	// OilMask ratio 0.3889 -> face 0.200/0.3889=0.514, body 0.120/0.3889=0.309.
	// Only these three scalars are changed; Specular / SubsurfaceStrong / OilSpecBoost stay untouched.
	// 0 leaves the lobby exactly as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitSkinV2Applied = 0;
	OutfitSkinV2MIDs.Reset();
	if (OutfitSkinV2 > 0.f)
	{
		const float V2RoughnessScale = 1.49f;
		const float V2BloodFace = 0.535f;
		const float V2BloodBody = 0.249f;
		const float V2OilFace = 0.514f;
		const float V2OilBody = 0.309f;
		TArray<USkeletalMeshComponent*> SkinV2Comps;
		if (USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr) SkinV2Comps.Add(BodyComp);
		if (BoardChar && BoardChar->FaceMesh) SkinV2Comps.Add(BoardChar->FaceMesh);
		for (USkeletalMeshComponent* Comp : SkinV2Comps)
		{
			const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = Comp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				if (!SlotNames.IsValidIndex(i)) continue;
				const FString SlotName = SlotNames[i].ToString();
				const bool bFaceSlot = SlotName.Contains(TEXT("face01_inst"));
				const bool bBodySlot = SlotName.Contains(TEXT("body00_inst"));
				const bool bSkinSlot = (bFaceSlot || bBodySlot) && !SlotName.Contains(TEXT("shadow"));
				if (!bSkinSlot) continue;
				const FString CurName = Cur->GetName();
				const TCHAR* Targets[3] = { TEXT("RoughnessScale"), TEXT("BloodStrength"), TEXT("OilStrength") };
				const float TargetVals[3] = { V2RoughnessScale, bFaceSlot ? V2BloodFace : V2BloodBody, bFaceSlot ? V2OilFace : V2OilBody };
				float BeforeVals[3] = { -1.f, -1.f, -1.f };
				for (int32 t = 0; t < 3; ++t)
				{
					Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(Targets[t]), BeforeVals[t]);
				}
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					for (int32 t = 0; t < 3; ++t)
					{
						MID->SetScalarParameterValue(Targets[t], TargetVals[t]);
					}
					Comp->SetMaterial(i, MID);
					OutfitSkinV2MIDs.Add(MID);
					++OutfitSkinV2Applied;
					for (int32 t = 0; t < 3; ++t)
					{
						float After = -1.f;
						MID->GetScalarParameterValue(FHashedMaterialParameterInfo(Targets[t]), After);
						UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=%s before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
							*SlotName, *CurName, Targets[t], BeforeVals[t], After,
							FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
					}
				}
				else
				{
					for (int32 t = 0; t < 3; ++t)
					{
						UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=%s before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
							*SlotName, *CurName, Targets[t], BeforeVals[t], BeforeVals[t]);
					}
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin arg=%.3f target=skin_v2_comp on=%d applied=%d unit=%s outfit=%s"),
		OutfitSkinV2, OutfitSkinV2 > 0.f ? 1 : 0, OutfitSkinV2Applied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// UE skin v2c (Evidence/quality/2026-12-31-ue-skin-v2c/report.md), single vector variable, runtime-only, default off:
	// after the permanent sRGB mask fix the blood blend weight is real (face mean 0.068*0.16=0.011, body 0.338*0.14=0.047),
	// but the effective MI WarmTint before this round is (0.990,0.900,0.860) (R/G 1.100, override of the material default
	// 0.93/0.72/0.66), far below the diffuse linear R/G (face 1.859, body 1.562), so blending toward it cools / does not
	// redden the skin. New value (1.00,0.45,0.38) has R/G 2.222 (> both) and raises albedo R/G (face 1.861->1.867 mean,
	// +1.85% at p95 blood mask; body 1.575->1.600 mean). Override ONLY the WarmTint vector on MIDs of the three lobby
	// skin slots; 0 leaves the lobby exactly as before (A/A2, no MID created, no SetMaterial).
	int32 OutfitSkinWarmTintApplied = 0;
	OutfitSkinWarmTintMIDs.Reset();
	if (OutfitSkinWarmTint > 0.f)
	{
		const FLinearColor WarmTintNew(1.0f, 0.45f, 0.38f, 1.0f);
		TArray<USkeletalMeshComponent*> SkinWarmComps;
		if (USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr) SkinWarmComps.Add(BodyComp);
		if (BoardChar && BoardChar->FaceMesh) SkinWarmComps.Add(BoardChar->FaceMesh);
		for (USkeletalMeshComponent* Comp : SkinWarmComps)
		{
			const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = Comp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				if (!SlotNames.IsValidIndex(i)) continue;
				const FString SlotName = SlotNames[i].ToString();
				const bool bSkinSlot = (SlotName.Contains(TEXT("face01_inst")) || SlotName.Contains(TEXT("body00_inst"))) && !SlotName.Contains(TEXT("shadow"));
				if (!bSkinSlot) continue;
				const FString CurName = Cur->GetName();
				FLinearColor Before(0.f, 0.f, 0.f, 0.f);
				Cur->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("WarmTint")), Before);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetVectorParameterValue(TEXT("WarmTint"), WarmTintNew);
					Comp->SetMaterial(i, MID);
					OutfitSkinWarmTintMIDs.Add(MID);
					FLinearColor After(0.f, 0.f, 0.f, 0.f);
					MID->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("WarmTint")), After);
					++OutfitSkinWarmTintApplied;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=WarmTint before=(%.3f,%.3f,%.3f) after=(%.3f,%.3f,%.3f) runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, Before.R, Before.G, Before.B, After.R, After.G, After.B,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=WarmTint before=(%.3f,%.3f,%.3f) after=(%.3f,%.3f,%.3f) runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, Before.R, Before.G, Before.B, Before.R, Before.G, Before.B);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin arg=%.3f target=skin_warmtint on=%d applied=%d unit=%s outfit=%s"),
		OutfitSkinWarmTint, OutfitSkinWarmTint > 0.f ? 1 : 0, OutfitSkinWarmTintApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);

	// UE skin v2d (Evidence/quality/2026-12-31-ue-skin-v2d/report.md), single variable, runtime-only, default off:
	// on the sRGB-fixed baseline the pore normal maps are sampled with PoreTiling 12/FinePoreTiling 14 (face) and 14/16
	// (body); at 1080p lobby camera distances (face ~120-190 px wide) 512px pore maps at 12-16x UV tiling are far below
	// 1 texel/px and get averaged flat by mip filtering. Halve both pore UV scales (PoreTiling and FinePoreTiling x0.5
	// of the runtime before value: face 12->6 / 14->7, body 14->7 / 16->8) so pore detail is resolvable. Override ONLY
	// those two scalars via MID on the three lobby skin slots; 0 leaves the lobby exactly as before (A/A2, no MID, no SetMaterial).
	int32 OutfitSkinPoreTilingApplied = 0;
	OutfitSkinPoreTilingMIDs.Reset();
	if (OutfitSkinPoreTiling > 0.f)
	{
		TArray<USkeletalMeshComponent*> SkinPoreComps;
		if (USkeletalMeshComponent* BodyComp = BoardChar ? BoardChar->GetMesh() : nullptr) SkinPoreComps.Add(BodyComp);
		if (BoardChar && BoardChar->FaceMesh) SkinPoreComps.Add(BoardChar->FaceMesh);
		for (USkeletalMeshComponent* Comp : SkinPoreComps)
		{
			const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
			const TArray<UMaterialInterface*> Mats = Comp->GetMaterials();
			for (int32 i = 0; i < Mats.Num(); ++i)
			{
				UMaterialInterface* Cur = Mats[i];
				if (!Cur) continue;
				if (!SlotNames.IsValidIndex(i)) continue;
				const FString SlotName = SlotNames[i].ToString();
				const bool bSkinSlot = (SlotName.Contains(TEXT("face01_inst")) || SlotName.Contains(TEXT("body00_inst"))) && !SlotName.Contains(TEXT("shadow"));
				if (!bSkinSlot) continue;
				const FString CurName = Cur->GetName();
				float BeforePore = -1.f;
				float BeforeFine = -1.f;
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("PoreTiling")), BeforePore);
				Cur->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("FinePoreTiling")), BeforeFine);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Cur, this))
				{
					MID->SetScalarParameterValue(TEXT("PoreTiling"), BeforePore * 0.5f);
					MID->SetScalarParameterValue(TEXT("FinePoreTiling"), BeforeFine * 0.5f);
					Comp->SetMaterial(i, MID);
					OutfitSkinPoreTilingMIDs.Add(MID);
					++OutfitSkinPoreTilingApplied;
					float AfterPore = -1.f;
					float AfterFine = -1.f;
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("PoreTiling")), AfterPore);
					MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("FinePoreTiling")), AfterFine);
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=PoreTiling before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, BeforePore, AfterPore,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
					UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=FinePoreTiling before=%.3f after=%.3f runtime=mid applied=1 unit=%s outfit=%s"),
						*SlotName, *CurName, BeforeFine, AfterFine,
						FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=PoreTiling before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, BeforePore, BeforePore);
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_skin slot=%s mi=%s param=FinePoreTiling before=%.3f after=%.3f runtime=mid applied=0 reason=mid_failed"),
						*SlotName, *CurName, BeforeFine, BeforeFine);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skin arg=%.3f target=skin_poretiling on=%d applied=%d unit=%s outfit=%s"),
		OutfitSkinPoreTiling, OutfitSkinPoreTiling > 0.f ? 1 : 0, OutfitSkinPoreTilingApplied,
		FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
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

void ACBJQMainMenuGameMode::LogLookdevScene(bool bSceneLineOnly)
{
	UWorld* W = GetWorld();
	if (!W) return;
	int32 DirCount = 0, SkyCount = 0, PtCount = 0, SpotCount = 0, RectCount = 0, PpvCount = 0;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		++DirCount;
		if (bSceneLineOnly) continue;
		ADirectionalLight* L = *It;
		UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(L->GetLightComponent());
		if (!C) continue;
		const FLinearColor Col = C->GetLightColor();
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_light dir=%d name=%s loc=%s rot=%s intensity=%.4f color=(%.3f,%.3f,%.3f) priority=%d mobility=%d visible=%d casts_shadow=%d"),
			DirCount, *L->GetName(), *L->GetActorLocation().ToString(), *L->GetActorRotation().ToString(), C->Intensity,
			Col.R, Col.G, Col.B, C->ForwardShadingPriority, (int32)C->Mobility.GetValue(), C->IsVisible() ? 1 : 0, C->CastShadows ? 1 : 0);
	}
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		++SkyCount;
		if (bSceneLineOnly) continue;
		ASkyLight* L = *It;
		USkyLightComponent* C = L->GetLightComponent();
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_skylight sky=%d name=%s loc=%s intensity=%.4f mobility=%d visible=%d"),
			SkyCount, *L->GetName(), *L->GetActorLocation().ToString(), C ? C->Intensity : -1.f, (int32)L->GetRootComponent()->Mobility.GetValue(), C && C->IsVisible() ? 1 : 0);
	}
	for (TActorIterator<APointLight> It(W); It; ++It) ++PtCount;
	for (TActorIterator<ASpotLight> It(W); It; ++It) ++SpotCount;
	for (TActorIterator<ARectLight> It(W); It; ++It) ++RectCount;
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		++PpvCount;
		if (bSceneLineOnly) continue;
		APostProcessVolume* P = *It;
		const FPostProcessSettings& S = P->Settings;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_ppv idx=%d name=%s unbound=%d priority=%.1f bloom=%.3f bloom_thr=%.3f vignette=%.3f exp_bias=%.3f exp_min=%.3f exp_max=%.3f sat=%.3f contrast=%.3f white_temp=%.1f indirect_int=%.3f"),
			PpvCount, *P->GetName(), P->bUnbound ? 1 : 0, P->Priority, S.BloomIntensity, S.BloomThreshold, S.VignetteIntensity,
			S.AutoExposureBias, S.AutoExposureMinBrightness, S.AutoExposureMaxBrightness, S.ColorSaturation.X, S.ColorContrast.X, S.WhiteTemp, S.IndirectLightingIntensity);
	}
	int32 VpW = 0, VpH = 0;
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		const FIntPoint S = GEngine->GameViewport->Viewport->GetSizeXY();
		VpW = S.X; VpH = S.Y;
	}
	IConsoleVariable* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_scene map=%s dir_lights=%d sky_lights=%d point=%d spot=%d rect=%d ppv=%d viewport=%dx%d screenpct=%.1f cam_preset=%s fill_scale=%.3f freeze=%.3f shot_noui=%d"),
		*W->GetMapName(), DirCount, SkyCount, PtCount, SpotCount, RectCount, PpvCount, VpW, VpH, SP ? SP->GetFloat() : -1.f,
		*CamPreset, FillScale, FreezePoseTime, bShotNoUI ? 1 : 0);
}

void ACBJQMainMenuGameMode::LogLookdevEnv(const TCHAR* Phase)
{
	UWorld* W = GetWorld();
	int32 SkyCount = 0;
	if (W)
	{
		for (TActorIterator<ASkyLight> It(W); It; ++It) ++SkyCount;
	}
	USkyLightComponent* C = LookdevSkyLight ? LookdevSkyLight->GetLightComponent() : nullptr;
	if (!C)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_env arg=%.3f target=env_skylight on=%d applied=0 phase=%s skylight=none source_type=-1 realtime=0 intensity=0.000 cubemap_res=0 sky_distance=0.0 lower_hemi_black=0 capture_calls=0 cubemap_valid=0 irr_l0=0.00000 loc=%s mobility=-1 visible=0 scene_sky_lights=%d"),
			EnvLightIntensity, EnvLightIntensity > 0.f ? 1 : 0, Phase, *FVector::ZeroVector.ToString(), SkyCount);
		return;
	}
	const bool bCubeValid = C->GetProcessedSkyTexture() != nullptr;
	const float IrrL0 = C->GetIrradianceEnvironmentMap().GetLuminance().V[0];
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_env arg=%.3f target=env_skylight on=1 applied=1 phase=%s skylight=%s source_type=%d realtime=%d intensity=%.3f cubemap_res=%d sky_distance=%.1f lower_hemi_black=%d capture_calls=1 cubemap_valid=%d irr_l0=%.5f loc=%s mobility=%d visible=%d scene_sky_lights=%d"),
		EnvLightIntensity, Phase, *LookdevSkyLight->GetName(), (int32)C->SourceType.GetValue(), C->bRealTimeCapture ? 1 : 0, C->Intensity,
		C->CubemapResolution, C->SkyDistanceThreshold, C->bLowerHemisphereIsBlack ? 1 : 0, bCubeValid ? 1 : 0, IrrL0,
		*C->GetComponentLocation().ToString(), (int32)C->Mobility.GetValue(), C->IsVisible() ? 1 : 0, SkyCount);
}

void ACBJQMainMenuGameMode::ApplyLookdevPpvExposure()
{
	UWorld* W = GetWorld();
	if (!W) return;
	int32 Applied = 0;
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		APostProcessVolume* P = *It;
		if (!P) continue;
		const float BeforeBias = P->Settings.AutoExposureBias;
		const bool bBeforeOverride = P->Settings.bOverride_AutoExposureBias;
		// Runtime-only: only the AutoExposureBias scalar + its override flag are touched (no brightness min/max, lights,
		// materials or other post-process parameters). Unbound PPV settings are read by the renderer every frame.
		P->Settings.bOverride_AutoExposureBias = true;
		P->Settings.AutoExposureBias = PpvExposureBiasOverride;
		const float AfterBias = P->Settings.AutoExposureBias;
		const bool bAfterOverride = P->Settings.bOverride_AutoExposureBias;
		++Applied;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_ppv_override name=%s before_bias=%.3f override_before=%d after_bias=%.3f override_after=%d applied=1"),
			*P->GetName(), BeforeBias, bBeforeOverride ? 1 : 0, AfterBias, bAfterOverride ? 1 : 0);
	}
	LookdevPpvOverrideApplied = Applied;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_ppv_override arg=%.3f target=ppv_exposure_bias on=1 applied=%d unit=%s outfit=%s"),
		PpvExposureBiasOverride, Applied, FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
}

void ACBJQMainMenuGameMode::ApplyLookdevLightScale()
{
	UWorld* W = GetWorld();
	if (!W) return;
	int32 Applied = 0;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		ADirectionalLight* L = *It;
		UDirectionalLightComponent* C = L ? Cast<UDirectionalLightComponent>(L->GetLightComponent()) : nullptr;
		if (!C) continue;
		const float Before = C->Intensity;
		const float Target = Before * LightScale;
		C->SetIntensity(Target);
		C->MarkRenderStateDirty();
		const float After = C->Intensity;
		++Applied;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_lightscale name=%s before=%.4f scale=%.3f after=%.4f runtime=%.4f"),
			*L->GetName(), Before, LightScale, After, After);
	}
	LookdevLightScaleApplied = Applied;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_lightscale_summary arg=%.3f target=light_scale on=1 applied=%d default=%d unit=%s outfit=%s"),
		LightScale, Applied, bLightScaleExplicit ? 0 : 1, FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
}

void ACBJQMainMenuGameMode::ApplyLookdevEnv()
{
	UWorld* W = GetWorld();
	if (!W) return;
	// Round 07: runtime-only Movable SkyLight, SLS_CapturedScene. Recaptures the lobby from the viewer position
	// (bright unlit bg plane + character + 6 dir lights) once; nothing is saved back to the map or assets.
	const FVector Loc = GMainCamLoc;
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASkyLight* L = W->SpawnActor<ASkyLight>(ASkyLight::StaticClass(), FTransform(Loc), P);
	if (!L || !L->GetLightComponent())
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_env arg=%.3f target=env_skylight on=1 applied=0 phase=apply skylight=none reason=spawn_failed"), EnvLightIntensity);
		return;
	}
	LookdevSkyLight = L;
	USkyLightComponent* C = L->GetLightComponent();
	C->SetMobility(EComponentMobility::Movable);
	C->SourceType = SLS_CapturedScene;
	C->bRealTimeCapture = false;
	C->bCaptureEmissiveOnly = false;
	C->bLowerHemisphereIsBlack = false;
	C->CubemapResolution = 128;
	// SLS_CapturedScene uses SkyDistanceThreshold as the capture view's near plane (FMath::Max(threshold, 5)),
	// so the default 150000 clips the whole lobby (bg plane ~760uu, character ~500uu) to black; 5 = capture all.
	C->SkyDistanceThreshold = 5.f;
	C->SetIntensity(EnvLightIntensity);
	C->SetIndirectLightingIntensity(1.f);
	C->SetLightColor(FLinearColor::White);
	C->RecaptureSky();
	C->MarkRenderStateDirty();
	LogLookdevEnv(TEXT("apply"));
	// Scene line only: lets lookdev_scene report the live sky_lights count without duplicating light/ppv lines.
	LogLookdevScene(true);
}

void ACBJQMainMenuGameMode::ApplyLookdevFill()
{
	UWorld* W = GetWorld();
	if (!W) return;
	// The two front fills are identified by the exact build-script actor locations (build_main_level.py +
	// Evidence/m6/mainmenu/level_build.json); actor names are not trusted.
	static const FVector FillLocs[2] = { FVector(360.f, 260.f, 180.f), FVector(380.f, -320.f, 160.f) };
	LookdevFillMatched = 0;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		ADirectionalLight* L = *It;
		UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(L->GetLightComponent());
		if (!C) continue;
		int32 Match = INDEX_NONE;
		const FVector Loc = L->GetActorLocation();
		for (int32 i = 0; i < 2; ++i)
		{
			if (FVector::Dist(Loc, FillLocs[i]) <= 5.f) { Match = i; break; }
		}
		if (Match == INDEX_NONE) continue;
		const float Before = C->Intensity;
		const float After = Before * FillScale;
		C->SetIntensity(After);
		C->MarkRenderStateDirty();
		++LookdevFillMatched;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_fill name=%s slot=%d loc=%s mobility=%d before=%.4f scale=%.3f after=%.4f runtime=%.4f"),
			*L->GetName(), Match, *Loc.ToString(), (int32)C->Mobility.GetValue(), Before, FillScale, After, C->Intensity);
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_fill_summary scale=%.3f matched=%d"), FillScale, LookdevFillMatched);
}

void ACBJQMainMenuGameMode::ApplyLookdevCamera()
{
	if (!BoardChar || !MainCamera) return;
	FVector CamLoc = GMainCamLoc;
	FRotator CamRot = (GMainCamLookAt - GMainCamLoc).Rotation();
	float Fov = 38.f;
	FString Source = TEXT("default");
	if (CamPreset == TEXT("half") || CamPreset == TEXT("face"))
	{
		FBoxSphereBounds Bounds(ForceInit);
		FVector Center = FVector::ZeroVector;
		float Height = 0.f;
		float Frac = 0.5f;
		const float FovH = 35.f;
		bool bValid = false;
		if (CamPreset == TEXT("face") && BoardChar->FaceMesh)
		{
			Bounds = BoardChar->FaceMesh->Bounds;
			Center = Bounds.Origin;
			Height = FMath::Max(0.04f, static_cast<float>(Bounds.BoxExtent.Z) * 2.f);
			Frac = 0.48f;
			bValid = true;
			if (BoardChar->WeaponMesh) BoardChar->WeaponMesh->SetVisibility(false);
		}
		else if (USkeletalMeshComponent* Body = BoardChar->GetMesh())
		{
			Bounds = Body->Bounds;
			const float BodyH = static_cast<float>(Bounds.BoxExtent.Z) * 2.f;
			Center = Bounds.Origin + FVector(0.f, 0.f, BodyH * 0.18f);
			Height = BodyH * 0.58f;
			Frac = 0.72f;
			bValid = true;
		}
		if (bValid)
		{
			int32 VpW = 1920, VpH = 1080;
			if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
			{
				const FIntPoint S = GEngine->GameViewport->Viewport->GetSizeXY();
				if (S.X > 0 && S.Y > 0) { VpW = S.X; VpH = S.Y; }
			}
			const float TargetPx = Frac * static_cast<float>(VpH);
			const float TanH = FMath::Tan(FMath::DegreesToRadians(FovH * 0.5f));
			const float TanV = TanH * (static_cast<float>(VpH) / static_cast<float>(FMath::Max(1, VpW)));
			const float Dist = FMath::Clamp((Height * static_cast<float>(VpH)) / (2.f * TargetPx * FMath::Max(0.0001f, TanV)), 20.f, 3000.f);
			const FVector Fwd = BoardChar->GetActorForwardVector();
			CamLoc = Center + Fwd * Dist;
			CamRot = (Center - CamLoc).Rotation();
			Fov = FovH;
			Source = CamPreset;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_cam preset=%s center=%s height=%.4f frac=%.2f fov=%.1f dist=%.2f loc=%s rot=%s vp=%dx%d extent=%s"),
				*CamPreset, *Center.ToString(), Height, Frac, Fov, Dist, *CamLoc.ToString(), *CamRot.ToString(), VpW, VpH, *Bounds.BoxExtent.ToString());
		}
	}
	MainCamera->SetActorLocationAndRotation(CamLoc, CamRot);
	if (UCameraComponent* Cam = MainCamera->GetCameraComponent()) Cam->SetFieldOfView(Fov);
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr) PC->SetViewTarget(MainCamera);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_cam_applied source=%s loc=%s rot=%s fov=%.1f"), *Source, *CamLoc.ToString(), *CamRot.ToString(), Fov);
}

void ACBJQMainMenuGameMode::ApplyLookdevSpace()
{
	UWorld* W = GetWorld();
	if (!W) return;

	// Background plane (2D picture on a vertical plane): transform + bounds as actually present in L_Main.
	AStaticMeshActor* Plane = Cast<AStaticMeshActor>(BgPlane.Get());
	FVector BgLoc = FVector::ZeroVector, BgExt = FVector::ZeroVector, BgScale = FVector::ZeroVector;
	FRotator BgRot = FRotator::ZeroRotator;
	int32 BgFound = 0;
	if (Plane)
	{
		BgFound = 1;
		BgLoc = Plane->GetActorLocation();
		BgRot = Plane->GetActorRotation();
		BgScale = Plane->GetActorScale3D();
		if (UStaticMeshComponent* BgComp = Plane->GetStaticMeshComponent()) BgExt = BgComp->Bounds.BoxExtent;
	}
	// Any other static mesh actor in the map = potential floor / shadow receiver (L_Main has none today).
	int32 OtherStaticMeshes = 0;
	for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
	{
		if (*It != Plane && *It != ContactShadowActor.Get()) ++OtherStaticMeshes;
	}

	// Foot contact point from the board character's body bounds (runtime skeleton bounds, frozen pose).
	int32 BoundsValid = 0;
	FVector BoundOrigin = FVector::ZeroVector, BoundExtent = FVector::ZeroVector;
	float FootZ = 0.f;
	FVector FootXY = FVector::ZeroVector;
	if (BoardChar)
	{
		if (USkeletalMeshComponent* Body = BoardChar->GetMesh())
		{
			const FBoxSphereBounds B = Body->Bounds;
			BoundOrigin = B.Origin;
			BoundExtent = B.BoxExtent;
			FootZ = static_cast<float>(B.Origin.Z - B.BoxExtent.Z);
			FootXY = FVector(B.Origin.X, B.Origin.Y, 0.f);
			BoundsValid = 1;
		}
	}

	const float Opacity = FMath::Clamp(0.55f * ContactShadowStrength, 0.f, 1.f);
	int32 ContactOn = 0;
	FString ContactErr;
	if (ContactShadowStrength > 0.f && !ContactShadowActor)
	{
		// Primary plan: horizontal Engine plane + world-surface translucent/unlit material
		// /Game/CBJQ/VFX/M_CBJQ_VFX_Smoke (Emissive = Color*Intensity*Tex.RGB, Opacity = Opacity*Tex.A;
		// verified in Pipeline/ue/m5_build_assets.py). Color=black turns it into a soft dark blob.
		UStaticMesh* PlaneMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
		UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke.M_CBJQ_VFX_Smoke"));
		UTexture2D* Tex = nullptr;
		if (!BoundsValid) ContactErr = TEXT("no_body_bounds");
		else if (!PlaneMesh) ContactErr = TEXT("no_plane_mesh");
		else if (!BaseMat) ContactErr = TEXT("no_base_material");
		else
		{
			// Runtime-only radial gradient (white RGB + smoothstep alpha falloff), never saved.
			constexpr int32 N = 256;
			Tex = UTexture2D::CreateTransient(N, N, PF_B8G8R8A8);
			if (Tex)
			{
				Tex->SRGB = true;
				Tex->Filter = TF_Bilinear;
				Tex->AddressX = TA_Clamp;
				Tex->AddressY = TA_Clamp;
				Tex->NeverStream = true;
				FTexture2DMipMap& Mip = Tex->GetPlatformData()->Mips[0];
				uint8* D = static_cast<uint8*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
				if (D)
				{
					for (int32 Y = 0; Y < N; ++Y)
					{
						for (int32 X = 0; X < N; ++X)
						{
							const float DX = ((X + 0.5f) / N) * 2.f - 1.f;
							const float DY = ((Y + 0.5f) / N) * 2.f - 1.f;
							const float R = FMath::Clamp(1.f - FMath::Sqrt(DX * DX + DY * DY), 0.f, 1.f);
							const float A = R * R * (3.f - 2.f * R);
							uint8* P = D + (Y * N + X) * 4;
							P[0] = 255; P[1] = 255; P[2] = 255;
							P[3] = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(A * 255.f), 0, 255));
						}
					}
					Mip.BulkData.Unlock();
					Tex->UpdateResource();
				}
				else
				{
					ContactErr = TEXT("tex_lock_failed");
				}
			}
			else
			{
				ContactErr = TEXT("tex_create_failed");
			}
		}
		if (ContactErr.IsEmpty())
		{
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const float Yaw = BoardChar ? static_cast<float>(BoardChar->GetActorRotation().Yaw) : 0.f;
			const FVector Loc(FootXY.X, FootXY.Y, FootZ + 0.8f); // +0.8 over the sole plane avoids z-fighting
			const FRotator Rot(0.f, Yaw, 0.f); // horizontal (+Z normal), long axis along character facing
			const FVector Scale(1.2f, 0.95f, 1.f); // Engine Plane is 100x100cm -> 120 x 95 cm ellipse
			AStaticMeshActor* ShadowActor = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(Rot, Loc), SP);
			UMaterialInstanceDynamic* MID = nullptr;
			if (ShadowActor)
			{
				if (UStaticMeshComponent* SC = ShadowActor->GetStaticMeshComponent())
				{
					SC->SetMobility(EComponentMobility::Movable);
					SC->SetStaticMesh(PlaneMesh);
					MID = UMaterialInstanceDynamic::Create(BaseMat, this);
					if (MID)
					{
						MID->SetTextureParameterValue(TEXT("Tex"), Tex);
						MID->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.f, 0.f, 0.f, 1.f));
						MID->SetScalarParameterValue(TEXT("Intensity"), 1.f);
						MID->SetScalarParameterValue(TEXT("Opacity"), Opacity);
						SC->SetMaterial(0, MID);
						ContactShadowMID = MID;
					}
					SC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					SC->SetCastShadow(false);
					SC->SetReceivesDecals(false);
					ShadowActor->SetActorScale3D(Scale);
				}
			}
			if (ShadowActor && MID)
			{
				ContactShadowTex = Tex;
				ContactShadowActor = ShadowActor;
				ContactShadowOpacityApplied = Opacity;
				ContactOn = 1;
			}
			else
			{
				ContactErr = TEXT("spawn_or_mid_failed");
			}
		}
	}

	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_space bg_plane=%d bg_loc=%s bg_rot=%s bg_scale=%s bg_extent=%s other_static_mesh=%d body_bounds=%d body_origin=%s body_extent=%s foot_z=%.2f foot_xy=(%.2f,%.2f) contact_arg=%.3f contact_on=%d contact_opacity=%.3f"),
		BgFound, *BgLoc.ToString(), *BgRot.ToString(), *BgScale.ToString(), *BgExt.ToString(), OtherStaticMeshes,
		BoundsValid, *BoundOrigin.ToString(), *BoundExtent.ToString(), FootZ, FootXY.X, FootXY.Y,
		ContactShadowStrength, ContactOn, ContactOn ? ContactShadowOpacityApplied : 0.f);
	if (ContactOn && ContactShadowActor)
	{
		const UStaticMeshComponent* SC = Cast<AStaticMeshActor>(ContactShadowActor)->GetStaticMeshComponent();
		UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_space contact actor=%s loc=%s rot=%s scale=%s extent=%s mesh=%s material=%s parent=%s tex=transient_radial_256 opacity=%.3f color=(0.000,0.000,0.000)"),
			*ContactShadowActor->GetName(), *ContactShadowActor->GetActorLocation().ToString(), *ContactShadowActor->GetActorRotation().ToString(),
			*ContactShadowActor->GetActorScale3D().ToString(), SC ? *SC->Bounds.BoxExtent.ToString() : TEXT("?"),
			TEXT("/Engine/BasicShapes/Plane"), TEXT("/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke"), TEXT("/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke"), ContactShadowOpacityApplied);
	}
	else if (!ContactErr.IsEmpty())
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_MAIN lookdev_space contact_failed arg=%.3f reason=%s"), ContactShadowStrength, *ContactErr);
	}
}

void ACBJQMainMenuGameMode::FreezeLookdevPose()
{
	if (FreezePoseTime < 0.f || !BoardChar) return;
	const float T = FreezePoseTime;
	if (USkeletalMeshComponent* Body = BoardChar->GetMesh())
	{
		Body->SetPlayRate(0.f);
		Body->SetPosition(T, false);
	}
	if (USkeletalMeshComponent* Face = BoardChar->FaceMesh)
	{
		Face->SetPlayRate(0.f);
		Face->SetPosition(T, false);
	}
}

void ACBJQMainMenuGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWallNow();
	// Round 06 perf sampling: wall-clock interval between consecutive game ticks (unclamped real elapsed time,
	// not FApp::GetDeltaTime which the engine may clamp/smooth), from 3.0s (camera/pose/materials settled) to shot.
	if (bPerfLog && Now >= 3.0)
	{
		const double T = FPlatformTime::Seconds();
		if (PerfLastSample > 0.0)
		{
			PerfSamplesMs.Add((T - PerfLastSample) * 1000.0);
		}
		PerfLastSample = T;
	}
	if (FreezePoseTime >= 0.f) FreezeLookdevPose();
	// Lookdev close-up cameras are applied well before the shot so TSR/temporal history and motion blur settle
	// on the final framing (teleporting the camera on the shot frame smears the capture).
	if (CamPreset != TEXT("full") && !bLookdevCamApplied && Now >= 1.5)
	{
		bLookdevCamApplied = true;
		ApplyLookdevCamera();
	}
	// Round 02: contact shadow + scene/space diagnostics, placed at 1.5s once the frozen pose bounds are valid.
	if (!bLookdevSpaceApplied && Now >= 1.5)
	{
		bLookdevSpaceApplied = true;
		ApplyLookdevSpace();
	}
	// Round 07: environment light (Movable SkyLight, SLS_CapturedScene), applied at 1.5s once the scene/preset is set.
	if (EnvLightIntensity > 0.f && !bLookdevEnvApplied && Now >= 1.5)
	{
		bLookdevEnvApplied = true;
		ApplyLookdevEnv();
	}
	// UE skin v2e: PPV AutoExposureBias override, applied once at 1.5s after the PPV is loaded (same timing slot as space/env).
	if (!bLookdevPpvOverrideApplied && Now >= 1.5)
	{
		bLookdevPpvOverrideApplied = true;
		if (bPpvExposureBiasSet)
		{
			ApplyLookdevPpvExposure();
		}
		else
		{
			UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_ppv_override arg=0.000 target=ppv_exposure_bias on=0 applied=0 unit=%s outfit=%s"),
				FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
		}
	}
	// UE skin v2f: directional light intensity scale, applied once at 1.5s (same timing slot as space/env/ppv) so lights are loaded.
	if (!bLookdevLightScaleApplied && Now >= 1.5)
	{
		bLookdevLightScaleApplied = true;
		if (bLightScaleSet)
		{
			ApplyLookdevLightScale();
		}
		else
		{
			UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_lightscale_summary arg=%.3f target=light_scale on=0 applied=0 default=0 unit=%s outfit=%s"),
				LightScale, FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId);
		}
	}
	// Idle life: subtle breathing bob + slow body sway on the board character mesh (no extra assets).
	if (BoardChar)
	{
		if (USkeletalMeshComponent* BodyComp = BoardChar->GetMesh())
		{
			const float T = FreezePoseTime >= 0.f ? FreezePoseTime : static_cast<float>(Now);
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
		{
			int32 VpW = 0, VpH = 0;
			if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
			{
				const FIntPoint S = GEngine->GameViewport->Viewport->GetSizeXY();
				VpW = S.X; VpH = S.Y;
			}
			IConsoleVariable* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
			const FVector CamLoc = MainCamera ? MainCamera->GetActorLocation() : FVector::ZeroVector;
			const FRotator CamRot = MainCamera ? MainCamera->GetActorRotation() : FRotator::ZeroRotator;
			float Fov = 0.f;
			if (MainCamera)
			{
				if (UCameraComponent* Cam = MainCamera->GetCameraComponent()) Fov = Cam->FieldOfView;
			}
			USkyLightComponent* EnvC = LookdevSkyLight ? LookdevSkyLight->GetLightComponent() : nullptr;
			const int32 EnvOn = (EnvLightIntensity > 0.f && EnvC) ? 1 : 0;
			const int32 EnvCubeValid = (EnvC && EnvC->GetProcessedSkyTexture()) ? 1 : 0;
			if (EnvLightIntensity > 0.f) LogLookdevEnv(TEXT("shot"));
			if (bPpvExposureBiasSet)
			{
				// UE skin v2e: log the live PPV exposure bias right before the screenshot (after override applied at 1.5s).
				for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
				{
					APostProcessVolume* P = *It;
					if (P) UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_ppv_after name=%s exp_bias=%.3f override=%d arg=%.3f"),
						*P->GetName(), P->Settings.AutoExposureBias, P->Settings.bOverride_AutoExposureBias ? 1 : 0, PpvExposureBiasOverride);
				}
			}
			if (bLightScaleSet)
			{
				// UE skin v2f: log the live directional light intensities right before the screenshot (after scale applied at 1.5s).
				for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
				{
					ADirectionalLight* L = *It;
					UDirectionalLightComponent* C = L ? Cast<UDirectionalLightComponent>(L->GetLightComponent()) : nullptr;
					if (C) UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_light_after name=%s intensity=%.4f scale=%.3f target=%.4f"),
						*L->GetName(), C->Intensity, LightScale, C->Intensity);
				}
			}
			UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN lookdev_shot preset=%s unit=%s outfit=%s bg=%s cam=%s rot=%s fov=%.1f viewport=%dx%d screenpct=%.1f fill_scale=%.3f fill_matched=%d freeze=%.3f noui=%d contact_arg=%.3f contact_on=%d env_arg=%.3f env_on=%d env_cubemap_valid=%d shot=%s"),
				*CamPreset, FCBJQCharacterUnit::AllUnits()[UnitIndex].UnitId, FCBJQCharacterUnit::Outfits()[OutfitIndex].SkinId, *BgKey,
				*CamLoc.ToString(), *CamRot.ToString(), Fov, VpW, VpH, SP ? SP->GetFloat() : -1.f, FillScale, LookdevFillMatched, FreezePoseTime,
				bShotNoUI ? 1 : 0, ContactShadowStrength, ContactShadowActor ? 1 : 0, EnvLightIntensity, EnvOn, EnvCubeValid, *ShotPath);
			if (bPerfLog)
			{
				TArray<double> Sorted = PerfSamplesMs;
				Sorted.Sort();
				const int32 N = Sorted.Num();
				double Sum = 0.0;
				for (double V : Sorted) Sum += V;
				const double Avg = N > 0 ? Sum / N : 0.0;
				auto Pct = [&Sorted, N](double P) -> double
				{
					if (N <= 0) return 0.0;
					const int32 Idx = FMath::Clamp(FMath::CeilToInt(P * static_cast<double>(N)) - 1, 0, N - 1);
					return Sorted[Idx];
				};
				IConsoleVariable* VSyncVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VSync"));
				IConsoleVariable* MaxFpsVar = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
				const float ScreenPct2 = SP ? SP->GetFloat() : -1.f;
				const int32 RenderW = VpW > 0 ? FMath::RoundToInt(VpW * ScreenPct2 / 100.f) : 0;
				const int32 RenderH = VpH > 0 ? FMath::RoundToInt(VpH * ScreenPct2 / 100.f) : 0;
				UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN perf frames=%d avg_ms=%.2f p50_ms=%.2f p95_ms=%.2f p99_ms=%.2f min_ms=%.2f max_ms=%.2f fps=%.1f vsync=%d maxfps=%.0f screenpct=%.2f viewport=%dx%d render_est=%dx%d sample_from=3.00 sample_to=%.2f clock=wall_tick"),
					N, Avg, Pct(0.50), Pct(0.95), Pct(0.99), N > 0 ? Sorted[0] : 0.0, N > 0 ? Sorted[N - 1] : 0.0,
					Avg > 0.0 ? 1000.0 / Avg : 0.0, VSyncVar ? VSyncVar->GetInt() : -1,
					MaxFpsVar ? MaxFpsVar->GetFloat() : -1.f, ScreenPct2, VpW, VpH, RenderW, RenderH, Now);
			}
		}
		FScreenshotRequest::RequestScreenshot(ShotPath, !bShotNoUI, false);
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
