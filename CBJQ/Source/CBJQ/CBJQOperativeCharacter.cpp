#include "CBJQOperativeCharacter.h"

#include "CBJQCharacterLife.h"
#include "CBJQCharacterSkin.h"
#include "CBJQCharacterUnit.h"
#include "CBJQEyeV3.h"
#include "CBJQAnimBlend.h"
#include "CBJQSkillAnim.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimCompositeBase.h"
#include "Animation/Skeleton.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "CBJQTeamSubsystem.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerController.h"
#include "Components/InputComponent.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/SoftObjectPtr.h"
#include "UObject/UObjectGlobals.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Animation/AnimSequence.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/IConsoleManager.h"
#include "CBJQMissionGameMode.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/HitResult.h"
#include "DrawDebugHelpers.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

ACBJQOperativeCharacter::ACBJQOperativeCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(GetRootComponent());
	CameraBoom->TargetArmLength = TargetArmLengthConfig; // 450 已证来源见字段注释
	CameraBoom->bUsePawnControlRotation = true;

	CameraComponent = CreateDefaultSubobject<UCameraComponent>(TEXT("CameraComponent"));
	CameraComponent->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	CameraComponent->bUsePawnControlRotation = false;
	CameraComponent->SetFieldOfView(BaseFOV);

	FaceMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("FaceMesh"));
	FaceMesh->SetupAttachment(GetMesh());
	FaceMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	WeaponMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WeaponMesh"));
	WeaponMesh->SetupAttachment(GetMesh());
	WeaponMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AddTickPrerequisiteComponent(GetMesh());
	AddTickPrerequisiteComponent(FaceMesh);

	GetCharacterMovement()->MaxWalkSpeed = BaseMoveSpeed;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	bUseControllerRotationYaw = false;
	AmmoInMagazine = WeaponSpec.MagazineSize;
	WeaponSpec.Provenance.SourceKind = TEXT("sandbox_placeholder");
	WeaponSpec.Provenance.Verification = ECBJQVerification::Placeholder;
	WeaponSpec.Provenance.SourcePath = TEXT("DefaultGame.ini仅有ScatterSigma/AutoReloadDelay/PreFireTime，FireInterval/ReloadDuration/弹匣未证");
}

void ACBJQOperativeCharacter::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Ensure actor Tick (procedural idle/blink) runs after skeletal pose evaluation/finalization.
	if (GetMesh()) AddTickPrerequisiteComponent(GetMesh());
	if (FaceMesh) AddTickPrerequisiteComponent(FaceMesh);
}

void ACBJQOperativeCharacter::BindOperativeSlot(int32 SlotIndex, const FString& CharacterId)
{
	BoundSlotIndex = SlotIndex;
	BoundCharacterId = CharacterId;
	FaceExprRng.Initialize(0xCB10 + SlotIndex * 7919);
	FaceExprState = ECBJQFaceExprState::Off;
	FaceExprAssetPath.Reset();
	FaceExprSuffix.Reset();
	bFaceBlinkProg = true;
	bFaceExprLogged = false;
	bFaceExprInvalidLogged = false;
	FaceExprHitUntil = 0.0;
	FaceExprNextLightTime = -1.0;
	FaceExprLightEnd = -1.0;
	FaceExprLightVariant = -1;
	FaceExprHitSerial = 0;
	FaceExprAnimCache.Reset();
	BodyAnimCache.Reset();
	BodyAnimState = ECBJQBodyAnimState::Off;
	BodyAnimAssetPath.Reset();
	bBodyProg = true;
	bBodyAnimLogged = false;
	bBodyAnimInvalidLogged = false;
	BodyShootUntil = 0.0;
	bEyeSaccadeActive = false;
	bEyeSaccadeLogged = false;
	EyeSaccadeYaw = 0.f;
	EyeSaccadePitch = 0.f;
	FaceBlendSnapshot.Reset();
	FaceLastPose.Reset();
	FaceBlendStart = 0.0;
	FaceBlendDuration = 0.f;
	bFaceBlendActive = false;
	bFaceProbeFromDone = false;
	BodyBlendSnapshot.Reset();
	BodyLastPose.Reset();
	BodyBlendStart = 0.0;
	BodyBlendDuration = 0.f;
	bBodyBlendActive = false;
	bBodyProbeFromDone = false;
	if (LoadWeaponStatsForCharacter(CharacterId))
	{
		LastActionMessage = FString::Printf(TEXT("已加载角色真实武器参数：%s（Interval %.4fs / Mag %d / Reload %.2fs）"),
			*CharacterId, WeaponSpec.FireInterval, WeaponSpec.MagazineSize, WeaponSpec.ReloadDuration);
	}
}

bool ACBJQOperativeCharacter::LoadWeaponStatsForCharacter(const FString& CharacterId)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("CBJQ/Config/weapon_stats.json");
	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *Path)) return false;
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid()) return false;
	const TSharedPtr<FJsonObject>* WeaponsObj = nullptr;
	if (!Root->TryGetObjectField(TEXT("weapons"), WeaponsObj) || !WeaponsObj) return false;
	const TSharedPtr<FJsonObject>* EntryObj = nullptr;
	if (!(*WeaponsObj)->TryGetObjectField(CharacterId, EntryObj) || !EntryObj) return false;

	FCBJQWeaponSpec S;
	const TSharedPtr<FJsonObject>& E = *EntryObj;
	double Num = 0.0;
	if (E->TryGetNumberField(TEXT("fireInterval"), Num)) S.FireInterval = static_cast<float>(Num);
	if (E->TryGetNumberField(TEXT("magazineSize"), Num)) S.MagazineSize = FMath::RoundToInt(Num);
	if (E->TryGetNumberField(TEXT("damage"), Num)) S.Damage = static_cast<float>(Num);
	if (E->TryGetNumberField(TEXT("range"), Num)) S.Range = static_cast<float>(Num);
	if (E->TryGetNumberField(TEXT("reloadDuration"), Num)) S.ReloadDuration = static_cast<float>(Num);
	if (E->TryGetNumberField(TEXT("shotSpreadDeg"), Num)) S.ShotSpreadDeg = static_cast<float>(Num);
	if (E->TryGetNumberField(TEXT("recoilPitchPerShot"), Num)) S.RecoilPitchPerShot = static_cast<float>(Num);
	FString Str;
	if (E->TryGetStringField(TEXT("placeholderProvenance"), Str)) S.placeholder_provenance = Str;
	if (E->TryGetStringField(TEXT("sourceKind"), Str)) S.Provenance.SourceKind = Str;
	if (E->TryGetStringField(TEXT("sourcePath"), Str)) S.Provenance.SourcePath = Str;
	if (E->TryGetStringField(TEXT("tableRow"), Str)) S.Provenance.TableRow = Str;
	if (E->TryGetStringField(TEXT("verification"), Str))
	{
		S.Provenance.Verification = Str.Equals(TEXT("Verified"), ESearchCase::IgnoreCase) ? ECBJQVerification::Verified
			: Str.Equals(TEXT("Inferred"), ESearchCase::IgnoreCase) ? ECBJQVerification::Inferred : ECBJQVerification::Placeholder;
	}
	WeaponSpec = S;
	AmmoInMagazine = WeaponSpec.MagazineSize;
	return true;
}

void ACBJQOperativeCharacter::SetSlotPresentationActive(bool bActive)
{
	SetActorHiddenInGame(!bActive);
	SetActorEnableCollision(bActive);
	GetMesh()->SetVisibility(bActive, true);
	if (FaceMesh) FaceMesh->SetVisibility(bActive, true);
	if (WeaponMesh) WeaponMesh->SetVisibility(bActive, true);
	if (bActive)
	{
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	else
	{
		DisableInput(nullptr);
		GetCharacterMovement()->DisableMovement();
		StopSkillAnim(true); // slot switch / hide: interrupt skill montage
	}
}

bool ACBJQOperativeCharacter::SetOperativeMeshFromSoftPath(const FString& SoftObjectPath)
{
	// 不硬编码三名角色的模型路径；未加载到模型时保持无网格安全状态，不崩。
	USkeletalMesh* Loaded = LoadObject<USkeletalMesh>(nullptr, *SoftObjectPath);
	if (!Loaded)
	{
		LastActionMessage = TEXT("模型路径未加载成功，保留无网格安全回退：") + SoftObjectPath;
		return false;
	}
	GetMesh()->SetSkeletalMeshAsset(Loaded);
	GetMesh()->SetVisibility(!IsHidden(), true);
	return true;
}

bool ACBJQOperativeCharacter::ApplyOperativeVisuals()
{
	struct FOperativeVisualSpec
	{
		FString Body;
		FString Face;
		FString BodyAnim;
		FString FaceAnim;
		FString MatDir;
		FString BodyPrefix;
		FString FacePrefix;
		FString WeaponMesh;
		FString WeaponMat;
		FQuat HeadConj;
	};
	FOperativeVisualSpec Spec{};
	if (BoundCharacterId.Contains(TEXT("girl001")))
	{
		Spec = { TEXT("/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary"),
			TEXT("/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade"),
			TEXT("/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_wp04a_aim_stand"),
			TEXT("/Game/Girl001/Upgrade/Face/Animations/FA_a_stand01"),
			TEXT("/Game/Girl001/ColorLookdev/Materials"), TEXT("MI_UpgradePBR_"), TEXT("MI_UpgradeFace_"),
			TEXT("/Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon"),
			TEXT("/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst"),
			FQuat(0.530714775f, -0.467106201f, 0.466269193f, -0.531739282f) };
	}
	else if (BoundCharacterId.Contains(TEXT("girl002")))
	{
		Spec = { TEXT("/Game/CBJQ/Operators/girl002/Meshes/girl002_Body"),
			TEXT("/Game/CBJQ/Operators/girl002/Meshes/girl002_Face"),
			TEXT("/Game/CBJQ/Operators/girl002/Animations/Body/girl002_wp01a_aim_stand"),
			TEXT("/Game/CBJQ/Operators/girl002/Animations/Face/girl002_a_stand01"),
			TEXT("/Game/CBJQ/Operators/Materials"), TEXT("MI_"), TEXT("MI_"),
			TEXT("/Game/CBJQ/Operators/girl002/Weapons/SM_girl002_Weapon"),
			TEXT("/Game/CBJQ/Operators/Materials/MI_wp01a_a001a_inst"),
			FQuat(-0.532753273f, 0.464946128f, -0.464946076f, 0.532751532f) };
	}
	else if (BoundCharacterId.Contains(TEXT("girl007")))
	{
		Spec = { TEXT("/Game/CBJQ/Operators/girl007/Meshes/girl007_Body"),
			TEXT("/Game/CBJQ/Operators/girl007/Meshes/girl007_Face"),
			TEXT("/Game/CBJQ/Operators/girl007/Animations/Body/girl007_wp01a_aim_stand"),
			TEXT("/Game/CBJQ/Operators/girl007/Animations/Face/girl007_a_stand01"),
			TEXT("/Game/CBJQ/Operators/Materials"), TEXT("MI_"), TEXT("MI_"),
			TEXT("/Game/CBJQ/Operators/girl007/Weapons/SM_girl007_Weapon"),
			TEXT("/Game/CBJQ/Operators/Materials/MI_wp01a_a001a_inst"),
			FQuat(-0.538793462f, 0.457932793f, -0.457932679f, 0.538792005f) };
	}
	else if (BoundCharacterId.Contains(TEXT("girl020")))
	{
		// 第 4 槽 girl020（卜卜）：wp04a 武器沿用 girl001 的 wp04a 武器网格与 MI（变体/角色武器未单独解包）。
		Spec = { TEXT("/Game/CBJQ/Operators/girl020/Meshes/girl020_Body"),
			TEXT("/Game/CBJQ/Operators/girl020/Meshes/girl020_Face"),
			TEXT("/Game/CBJQ/Operators/girl020/Animations/Body/girl020_wp01a_aim_stand"),
			TEXT("/Game/CBJQ/Operators/girl020/Animations/Face/girl020_a_stand01"),
			TEXT("/Game/CBJQ/Operators/Materials"), TEXT("MI_"), TEXT("MI_"),
			TEXT("/Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon"),
			TEXT("/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst"),
			FQuat(0.530714775f, -0.467106201f, 0.466269193f, -0.531739282f) };
	}
	else
	{
		VisualMeshState = TEXT("unknown_character");
		return false;
	}

	// Outfit/skin variant (r.CBJQ.Skin / -CBJQSkin): override visuals when the variant assets exist, else keep base.
	AppliedSkinVariant = FString();
	{
		const FString WantVariant = FCBJQCharacterSkin::GetVariantForGirl(BoundCharacterId);
		AppliedSkinVariant = WantVariant;
		if (!WantVariant.IsEmpty())
		{
			const FString Girl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
			const FString SkinBody = FCBJQCharacterSkin::BodyMeshPath(Girl, WantVariant);
			const FString SkinFace = FCBJQCharacterSkin::FaceMeshPath(Girl, WantVariant);
			if (LoadObject<USkeletalMesh>(nullptr, *SkinBody) && LoadObject<USkeletalMesh>(nullptr, *SkinFace))
			{
				Spec.Body = SkinBody;
				Spec.Face = SkinFace;
				Spec.BodyAnim = FCBJQCharacterSkin::BodyAnimPath(Girl, WantVariant, TEXT("aim_stand"));
				Spec.FaceAnim = FCBJQCharacterSkin::FaceAnimPath(Girl, WantVariant, TEXT("a_stand01"));
				Spec.MatDir = FCBJQCharacterSkin::MatDir(Girl, WantVariant);
				Spec.BodyPrefix = TEXT("");
				Spec.FacePrefix = TEXT("");
				UE_LOG(LogTemp, Display, TEXT("CBJQ_SKIN slot=%d id=%s variant=%s body=%s face=%s"), BoundSlotIndex, *BoundCharacterId, *WantVariant, *Spec.Body, *Spec.Face);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_SKIN_MISSING slot=%d id=%s variant=%s body=%s face=%s; keeping base outfit"), BoundSlotIndex, *BoundCharacterId, *WantVariant, *SkinBody, *SkinFace);
			}
		}
	}
	// Unit weapon override (only units with their own unpacked weapon asset differ from the slot base).
	{
		const FCBJQCharacterUnit::FResolved UR = FCBJQCharacterUnit::GetActiveForGirl(BoundCharacterId);
		if (UR.Unit && UR.Unit->WeaponMesh && *UR.Unit->WeaponMesh)
		{
			Spec.WeaponMesh = UR.Unit->WeaponMesh;
			if (UR.Unit->WeaponMat && *UR.Unit->WeaponMat) Spec.WeaponMat = UR.Unit->WeaponMat;
		}
	}
	// New skeleton/mesh invalidates any in-flight crossfade snapshot.
	bFaceBlendActive = false; FaceBlendSnapshot.Reset();
	bBodyBlendActive = false; BodyBlendSnapshot.Reset();

	auto BindMeshMaterials = [](USkeletalMeshComponent* Comp, const FString& MatDir, const FString& Prefix)
	{
		if (!Comp) return;
		const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
		for (int32 i = 0; i < Comp->GetNumMaterials(); ++i)
		{
			if (!SlotNames.IsValidIndex(i)) continue;
			const FString AssetName = Prefix + SlotNames[i].ToString();
			const FString Path = MatDir / AssetName + TEXT(".") + AssetName;
			if (UMaterialInterface* MI = LoadObject<UMaterialInterface>(nullptr, *Path)) Comp->SetMaterial(i, MI);
		}
	};

	const bool bBody = SetOperativeMeshFromSoftPath(Spec.Body);
	if (!bBody) { VisualMeshState = TEXT("body_missing"); return false; }
	// The body mesh pivot sits at the feet (unlike the default ACharacter mesh offset), so seat
	// the mesh on the capsule bottom instead of leaving the operative floating at capsule centre.
	if (USkeletalMesh* BodyAsset = GetMesh()->GetSkeletalMeshAsset())
	{
		const FBoxSphereBounds MB = BodyAsset->GetBounds();
		const float MeshMinZ = MB.Origin.Z - MB.BoxExtent.Z;
		const float HalfHeight = GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
		GetMesh()->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight - MeshMinZ));
		BaseMeshRelLocation = GetMesh()->GetRelativeLocation();
	}
	BindMeshMaterials(GetMesh(), Spec.MatDir, Spec.BodyPrefix);
	if (UAnimSequence* BodyAnim = LoadObject<UAnimSequence>(nullptr, Spec.BodyAnim))
	{
		GetMesh()->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		GetMesh()->PlayAnimation(BodyAnim, true);
		bBodyAnimLogged = false;
	}

	bool bFace = false;
	if (FaceMesh)
	{
		if (USkeletalMesh* FaceAsset = LoadObject<USkeletalMesh>(nullptr, Spec.Face))
		{
			FaceMesh->SetSkeletalMeshAsset(FaceAsset);
			FaceMesh->SetVisibility(!IsHidden(), true);
			FaceMesh->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, TEXT("Bip001-Head"));
			FaceMesh->SetRelativeLocation(FVector::ZeroVector, false, nullptr, ETeleportType::TeleportPhysics);
			FaceMesh->SetRelativeRotation(Spec.HeadConj, false, nullptr, ETeleportType::TeleportPhysics);
			BindMeshMaterials(FaceMesh, Spec.MatDir, Spec.FacePrefix);
			// R1 eye realism pilot (default OFF): -CBJQRealismPilot or r.CBJQ.PilotEye=1 swaps the eye slot to the V4 pilot MI.
			{
				static TAutoConsoleVariable<int32> PilotEyeCVar(
					TEXT("r.CBJQ.PilotEye"), 1,
					TEXT("R1 eye realism pilot: 1 = use /Game/CBJQ/RealismPilot/Eye/MI_<girl>_eye01_V4_inst on the eye slot (default 1 = Eye V4; 0 or -CBJQNoPilotEye returns to M_Char_Eye_V3)."),
					ECVF_Default);
				const bool bPilotEye = !FParse::Param(FCommandLine::Get(), TEXT("CBJQNoPilotEye"))
					&& (PilotEyeCVar.GetValueOnAnyThread() != 0 || FParse::Param(FCommandLine::Get(), TEXT("CBJQRealismPilot")));
				if (bPilotEye && FaceMesh)
				{
					const FString PilotGirl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
					const FString PilotMI = FString::Printf(TEXT("/Game/CBJQ/RealismPilot/Eye/MI_%s_eye01_V4_inst"), *PilotGirl);
					UMaterialInterface* PilotMat = LoadObject<UMaterialInterface>(nullptr, *PilotMI);
					if (PilotMat)
					{
						const TArray<FName> PilotSlotNames = FaceMesh->GetMaterialSlotNames();
						for (int32 pi = 0; pi < FaceMesh->GetNumMaterials(); ++pi)
						{
							if (PilotSlotNames.IsValidIndex(pi))
							{
								const FString SN = PilotSlotNames[pi].ToString();
								if (SN.Contains(TEXT("eye01_inst")) && !SN.Contains(TEXT("shadow")))
								{
									FaceMesh->SetMaterial(pi, PilotMat);
									UE_LOG(LogTemp, Display, TEXT("CBJQ_REALISM_PILOT eye=1 slot=%d id=%s slot_name=%s mi=%s"), BoundSlotIndex, *BoundCharacterId, *SN, *PilotMI);
								}
							}
						}
					}
					else
					{
						UE_LOG(LogTemp, Warning, TEXT("CBJQ_REALISM_PILOT eye=1 id=%s mi_missing=%s"), *BoundCharacterId, *PilotMI);
					}
				}
			}
			if (UAnimSequence* FaceAnim = LoadObject<UAnimSequence>(nullptr, Spec.FaceAnim))
			{
				FaceMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				FaceMesh->PlayAnimation(FaceAnim, true);
				bFaceExprLogged = false;
			}
			bFace = true;
		}
	}

	// R1 skin-texture realism pilot (default OFF): r.CBJQ.PilotSkin 1=dn030 / 2=dn045, or -CBJQRealismPilot (=dn030 when cvar 0).
	{
		static TAutoConsoleVariable<int32> PilotSkinCVar(
			TEXT("r.CBJQ.PilotSkin"), 0,
			TEXT("R1 skin texture realism pilot: 0=off (default), 1=denoise0.30 pilot albedo, 2=denoise0.45 pilot albedo. -CBJQRealismPilot enables 1 when cvar is 0."),
			ECVF_Default);
		int32 PilotSkinMode = PilotSkinCVar.GetValueOnAnyThread();
		if (PilotSkinMode == 0 && FParse::Param(FCommandLine::Get(), TEXT("CBJQRealismPilot"))) PilotSkinMode = 1;
		if (PilotSkinMode == 1 || PilotSkinMode == 2)
		{
			const TCHAR* PilotTag = (PilotSkinMode == 1) ? TEXT("dn030") : TEXT("dn045");
			const FString PilotGirl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
			if (FaceMesh && PilotGirl == TEXT("girl001") && AppliedSkinVariant.IsEmpty())
			{
				const FString PilotFaceMI = FString::Printf(TEXT("/Game/CBJQ/RealismPilot/Skin/MI_UpgradeFace_girl001_face01_PilotSkin_%s"), PilotTag);
				if (UMaterialInterface* PilotMat = LoadObject<UMaterialInterface>(nullptr, *PilotFaceMI))
				{
					const TArray<FName> PilotSlotNames = FaceMesh->GetMaterialSlotNames();
					for (int32 pi = 0; pi < FaceMesh->GetNumMaterials(); ++pi)
					{
						if (PilotSlotNames.IsValidIndex(pi))
						{
							const FString SN = PilotSlotNames[pi].ToString();
							if (SN.Contains(TEXT("face01_inst")) && !SN.Contains(TEXT("shadow")))
							{
								FaceMesh->SetMaterial(pi, PilotMat);
								UE_LOG(LogTemp, Display, TEXT("CBJQ_REALISM_PILOT skin=%s id=%s part=face slot_name=%s mi=%s"), PilotTag, *BoundCharacterId, *SN, *PilotFaceMI);
							}
						}
					}
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_REALISM_PILOT skin=%s id=%s part=face mi_missing=%s"), PilotTag, *BoundCharacterId, *PilotFaceMI);
				}
			}
			if (GetMesh() && PilotGirl == TEXT("girl007") && AppliedSkinVariant == TEXT("girl007a_04"))
			{
				const FString PilotBodyMI = FString::Printf(TEXT("/Game/CBJQ/RealismPilot/Skin/MI_girl007a_04_body00_PilotSkin_%s"), PilotTag);
				if (UMaterialInterface* PilotMat = LoadObject<UMaterialInterface>(nullptr, *PilotBodyMI))
				{
					const TArray<FName> PilotSlotNames = GetMesh()->GetMaterialSlotNames();
					for (int32 pi = 0; pi < GetMesh()->GetNumMaterials(); ++pi)
					{
						if (PilotSlotNames.IsValidIndex(pi))
						{
							const FString SN = PilotSlotNames[pi].ToString();
							if (SN.Contains(TEXT("body00")) && !SN.Contains(TEXT("shadow")))
							{
								GetMesh()->SetMaterial(pi, PilotMat);
								UE_LOG(LogTemp, Display, TEXT("CBJQ_REALISM_PILOT skin=%s id=%s part=body slot_name=%s mi=%s"), PilotTag, *BoundCharacterId, *SN, *PilotBodyMI);
							}
						}
					}
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_REALISM_PILOT skin=%s id=%s part=body mi_missing=%s"), PilotTag, *BoundCharacterId, *PilotBodyMI);
				}
			}
		}
	}

	// R1-B2 body skin pilot (default OFF): r.CBJQ.PilotBody 1=dn055 / 2=dn065 / 3=noTile / 4=best(dn065+PBR), or -CBJQRealismPilot2 (=4).
	{
		static TAutoConsoleVariable<int32> PilotBodyCVar(
			TEXT("r.CBJQ.PilotBody"), 0,
			TEXT("R1-B3 body skin pilot (girl007a_04 body00): 0=off(default), 1=whole tile085_dn055, 2=whole tile085_dn065, 3=PBR-only weak(1.0/1.15), 4=PBR-only strong(1.4/1.3), 5=whole tile085_dn055+PBR strong. -CBJQRealismPilot2 enables 4 when cvar is 0."),
			ECVF_Default);
		int32 PilotBodyMode = PilotBodyCVar.GetValueOnAnyThread();
		if (PilotBodyMode == 0 && FParse::Param(FCommandLine::Get(), TEXT("CBJQRealismPilot2"))) PilotBodyMode = 4;
		if (PilotBodyMode >= 1 && PilotBodyMode <= 5 && GetMesh())
		{
			const FString PilotGirl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
			if (PilotGirl == TEXT("girl007") && AppliedSkinVariant == TEXT("girl007a_04"))
			{
				const TCHAR* BodyTag = (PilotBodyMode == 1) ? TEXT("v3_tile085_dn055")
					: (PilotBodyMode == 2) ? TEXT("v3_tile085_dn065")
					: (PilotBodyMode == 3) ? TEXT("v3_pbr_weak")
					: (PilotBodyMode == 4) ? TEXT("v3_pbr_strong")
					: TEXT("v3_tile085_dn055_pbr");
				const FString PilotBodyMI = FString::Printf(TEXT("/Game/CBJQ/RealismPilot/Body/MI_girl007a_04_body00_PilotBody_%s"), BodyTag);
				if (UMaterialInterface* PilotMat = LoadObject<UMaterialInterface>(nullptr, *PilotBodyMI))
				{
					const TArray<FName> PilotSlotNames = GetMesh()->GetMaterialSlotNames();
					for (int32 pi = 0; pi < GetMesh()->GetNumMaterials(); ++pi)
					{
						if (PilotSlotNames.IsValidIndex(pi))
						{
							const FString SN = PilotSlotNames[pi].ToString();
							if (SN.Contains(TEXT("body00")) && !SN.Contains(TEXT("shadow")))
							{
								GetMesh()->SetMaterial(pi, PilotMat);
								UE_LOG(LogTemp, Display, TEXT("CBJQ_REALISM_PILOT body=%s id=%s slot_name=%s mi=%s"), BodyTag, *BoundCharacterId, *SN, *PilotBodyMI);
							}
						}
					}
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("CBJQ_REALISM_PILOT body=%s id=%s mi_missing=%s"), BodyTag, *BoundCharacterId, *PilotBodyMI);
				}
			}
		}
	}

	// R1-C skin material pilot (default OFF): detail tiling/strength + RoughC breakup + SSS SP; r.CBJQ.PilotSkinC 1=weak 2=strong, or -CBJQRealismPilotC(=weak).
	{
		static TAutoConsoleVariable<int32> PilotSkinCCVar(
			TEXT("r.CBJQ.PilotSkinC"), 0,
			TEXT("R1-C skin detail/roughness/SSS pilot: 0=off (default), 1=weak, 2=strong. -CBJQRealismPilotC enables weak when cvar is 0."),
			ECVF_Default);
		int32 PilotSkinCMode = PilotSkinCCVar.GetValueOnAnyThread();
		if (PilotSkinCMode == 0 && FParse::Param(FCommandLine::Get(), TEXT("CBJQRealismPilotC"))) PilotSkinCMode = 1;
		if ((PilotSkinCMode == 1 || PilotSkinCMode == 2) && (FaceMesh || GetMesh()))
		{
			const TCHAR* PilotTier = (PilotSkinCMode == 1) ? TEXT("weak") : TEXT("strong");
			auto ReplaceSkinC = [&](USkeletalMeshComponent* Comp, const TCHAR* Part, bool bFace)
			{
				if (!Comp) return;
				const TArray<FName> SlotNames = Comp->GetMaterialSlotNames();
				for (int32 i = 0; i < Comp->GetNumMaterials(); ++i)
				{
					if (!SlotNames.IsValidIndex(i)) continue;
					const FString SN = SlotNames[i].ToString();
					const bool bMatch = bFace ? (SN.Contains(TEXT("face01_inst")) && !SN.Contains(TEXT("shadow")))
						: (SN.Contains(TEXT("body00_inst")) && !SN.Contains(TEXT("shadow")));
					if (!bMatch) continue;
					UMaterialInterface* Cur = Comp->GetMaterial(i);
					if (!Cur) continue;
					const FString CurName = Cur->GetName();
					const FString PilotMI = FString::Printf(TEXT("/Game/CBJQ/RealismPilot/SkinC/%s/%s"), PilotTier, *CurName);
					if (UMaterialInterface* PM = LoadObject<UMaterialInterface>(nullptr, *PilotMI))
					{
						Comp->SetMaterial(i, PM);
						UE_LOG(LogTemp, Display, TEXT("CBJQ_REALISM_PILOT skinC=%s id=%s part=%s slot_name=%s src=%s mi=%s"), PilotTier, *BoundCharacterId, Part, *SN, *CurName, *PilotMI);
					}
				}
			};
			ReplaceSkinC(FaceMesh, TEXT("face"), true);
			ReplaceSkinC(GetMesh(), TEXT("body"), false);
		}
	}

	bool bWeapon = false;
	if (WeaponMesh)
	{
		if (UStaticMesh* WeaponAsset = LoadObject<UStaticMesh>(nullptr, Spec.WeaponMesh))
		{
			WeaponMesh->SetStaticMesh(WeaponAsset);
			WeaponMesh->SetVisibility(!IsHidden(), true);
			WeaponMesh->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, TEXT("Bip001-R-Hand"));
			if (UMaterialInterface* WMat = LoadObject<UMaterialInterface>(nullptr, Spec.WeaponMat)) WeaponMesh->SetMaterial(0, WMat);
			bWeapon = true;
		}
	}

	{
		const FCBJQCharacterUnit::FResolved UR = FCBJQCharacterUnit::GetActiveForGirl(BoundCharacterId);
		const FString UnitIdLog = UR.Unit ? FString(UR.Unit->UnitId) : FString(TEXT("?"));
		const FString OutfitLog = UR.Outfit ? FString(UR.Outfit->SkinId) : FString(TEXT("?"));
		VisualMeshState = FString::Printf(TEXT("body=1 face=%d weapon=%d char=%s skin=%s unit=%s outfit=%s"), bFace ? 1 : 0, bWeapon ? 1 : 0, *BoundCharacterId,
			AppliedSkinVariant.IsEmpty() ? TEXT("base") : *AppliedSkinVariant, *UnitIdLog, *OutfitLog);
	}
	LastActionMessage = TEXT("已装配角色外观：") + VisualMeshState;
	return true;
}

void ACBJQOperativeCharacter::OnHideAllUI()
{
	if (ACBJQMissionGameMode* GM = GetWorld() ? Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()) : nullptr)
	{
		GM->bHudVisible = !GM->bHudVisible;
		LastActionMessage = GM->bHudVisible ? TEXT("HUD shown (H)") : TEXT("HUD hidden (H)");
	}
	else
	{
		LastActionMessage = TEXT("HideAllUI(H): no mission game mode");
	}
}

void ACBJQOperativeCharacter::OverrideWeaponSpec(const FCBJQWeaponSpec& NewSpec)
{
	WeaponSpec = NewSpec;
	AmmoInMagazine = FMath::Min(AmmoInMagazine, WeaponSpec.MagazineSize);
}

bool ACBJQOperativeCharacter::ImportWeaponOverrideJson(const FString& JsonText, FString& OutError)
{
	const bool bOk = WeaponSpec.ApplyOverrideJson(JsonText, OutError);
	if (bOk) AmmoInMagazine = WeaponSpec.MagazineSize;
	return bOk;
}

FCBJQCastOwnership ACBJQOperativeCharacter::MakeCurrentOwnership() const
{
	FCBJQCastOwnership Own;
	Own.OperatorSlotIndex = BoundSlotIndex;
	Own.CharacterId = BoundCharacterId;
	Own.DamageSnapshot = WeaponSpec.Damage; // 开火瞬间快照，不随后续切人/隐藏改变
	if (const UWorld* W = GetWorld())
	{
		if (const UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>()) Own.TeamId = Team->TeamState.TeamId;
	}
	return Own;
}

void ACBJQOperativeCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	const float TargetFOV = bIsAiming ? AimingFOV : BaseFOV;
	const float TargetArm = bIsAiming ? AimingArmLength : TargetArmLengthConfig;
	CameraComponent->SetFieldOfView(FMath::FInterpTo(CameraComponent->FieldOfView, TargetFOV, DeltaSeconds, AimInterpSpeed));
	CameraBoom->TargetArmLength = FMath::FInterpTo(CameraBoom->TargetArmLength, TargetArm, DeltaSeconds, AimInterpSpeed);
	GetCharacterMovement()->MaxWalkSpeed = bIsRushing ? RushMoveSpeed : BaseMoveSpeed;

	if (bSkillTimelineActive && Now >= SkillTimelineEndWorldTime)
	{
		FinishSkillTimeline(Now);
	}

	if (bInCover)
	{
		const float Peek = bIsAiming ? 35.f : 0.f;
		const FVector Target = CoverAnchorLocation + GetActorRightVector() * Peek;
		SetActorLocation(FMath::VInterpTo(GetActorLocation(), Target, DeltaSeconds, 14.f), false, nullptr, ETeleportType::None);
	}

	if (bIsReloading && Now >= ReloadEndWorldTime)
	{
		bIsReloading = false;
		AmmoInMagazine = WeaponSpec.MagazineSize;
	}

	if (bSkillMoveLockApplied && Now >= SkillMoveLockEndWorldTime)
	{
		bSkillMoveLockApplied = false;
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}

	// Skill AnimMontage playback: expire / interrupt / face skill aim direction.
	if (bSkillAnimActive)
	{
		if (IsHidden())
		{
			StopSkillAnim(true);
		}
		else if (SkillAnimStartTime >= 0.0 && Now - SkillAnimStartTime >= SkillAnimDuration)
		{
			StopSkillAnim(false);
		}
		else if (bSkillAnimFaceToSkillAim)
		{
			float TargetYaw = GetActorRotation().Yaw;
			if (const APlayerController* PC = Cast<APlayerController>(GetController()))
			{
				TargetYaw = PC->GetControlRotation().Yaw;
			}
			const float NewYaw = CBJQSkillAnim::StepYawTowardSkill(GetActorRotation().Yaw, TargetYaw, DeltaSeconds);
			SetActorRotation(FRotator(0.f, NewYaw, 0.f));
		}
	}

	// Montage-timed cast VFX: each queued cast fires exactly once at its trigger time (even if the montage was interrupted).
	for (int32 VfxIdx = SkillVfxQueue.Num() - 1; VfxIdx >= 0; --VfxIdx)
	{
		const FCBJQPendingSkillVfx& P = SkillVfxQueue[VfxIdx];
		if (Now - P.StartTime >= P.TriggerT)
		{
			const FCBJQPendingSkillVfx Copy = P;
			SkillVfxQueue.RemoveAt(VfxIdx);
			SpawnCastVfx(Copy.Kind, Copy.UnitId, Copy.SkillId, Copy.Role, TEXT("montage"), Copy.TriggerT, Copy.Len);
		}
	}

	if (bDrawFallbackCapsule && !GetMesh()->GetSkeletalMeshAsset() && !IsHidden())
	{
		DrawDebugCapsule(GetWorld(), GetActorLocation(), GetCapsuleComponent()->GetScaledCapsuleHalfHeight(), GetCapsuleComponent()->GetScaledCapsuleRadius(), FQuat::Identity, FColor::Cyan, false, -1.f, 0, 1.5f);
	}

	UpdateCharacterLife(Now);
}

void ACBJQOperativeCharacter::UpdateCharacterLife(double Now)
{
	if (!GetMesh() || !GetMesh()->GetSkeletalMeshAsset())
	{
		return;
	}
	// Runtime skin switch (r.CBJQ.Skin console variable / -CBJQSkin): reapply visuals when the resolved variant changes.
	if (FCBJQCharacterSkin::GetVariantForGirl(BoundCharacterId) != AppliedSkinVariant)
	{
		bFaceExprLogged = false;
		bBodyAnimLogged = false;
		ApplyOperativeVisuals();
		if (UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr)
		{
			Team->RefreshSlotUnit(BoundSlotIndex, false);
		}
	}
	bool bPresetFrozen = false;
	if (ACBJQMissionGameMode* GM = GetWorld() ? Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()) : nullptr)
	{
		bPresetFrozen = GM->IsPresetShotMode();
	}
	// Lookdev round 01 (docs/LOOKDEV.md): -CBJQCharacterFreezePose=<t> freezes idle life/blink/saccade at t
	// outside the mission preset mode too (runtime-only, default off).
	float LookdevFreezeT = -1.f;
	{
		static float CachedLookdevFreezeT = -2.f;
		if (CachedLookdevFreezeT < -1.5f)
		{
			CachedLookdevFreezeT = -1.f;
			FString Value;
			if (FParse::Value(FCommandLine::Get(), TEXT("CBJQCharacterFreezePose="), Value))
			{
				CachedLookdevFreezeT = FCString::Atof(*Value);
			}
		}
		LookdevFreezeT = CachedLookdevFreezeT;
	}
	if (LookdevFreezeT >= 0.f) bPresetFrozen = true;
	const bool bBlinkHold = CBJQCharacterLife::IsBlinkHoldForDebug();
	UpdateFaceExpression(Now);
	SyncSkillCastFromTeam(Now);
	UpdateBodyAnimation(Now);
	const float EffectiveTime = (LookdevFreezeT >= 0.f) ? LookdevFreezeT : (bPresetFrozen ? CBJQCharacterLife::GetFrozenIdleTime() : static_cast<float>(Now));
	if (!bLifePresetLogged)
	{
		bLifePresetLogged = true;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_CHARACTER_LIFE slot=%d id=%s idle=%d blink=%d preset_frozen=%d frozen_t=%.3f blink_hold=%d"),
			BoundSlotIndex, *BoundCharacterId, CBJQCharacterLife::IsIdleEnabled() ? 1 : 0,
			CBJQCharacterLife::IsBlinkEnabled() ? 1 : 0, bPresetFrozen ? 1 : 0,
			bPresetFrozen ? EffectiveTime : 0.f, bBlinkHold ? 1 : 0);
	}
	const bool bAllowSaccade = CBJQEyeV3::IsSaccadeAllowedForFaceState(FaceExprState, BoundCharacterId, FaceExprSuffix, bPresetFrozen);
	FCBJQEyeSaccadeState Saccade;
	if (bAllowSaccade)
	{
		Saccade = CBJQEyeV3::EvaluateSaccade(static_cast<float>(Now), BoundSlotIndex);
	}
	const float SaccadeYaw = bAllowSaccade ? Saccade.YawDeg : 0.f;
	const float SaccadePitch = bAllowSaccade ? Saccade.PitchDeg : 0.f;
	if (!bEyeSaccadeLogged || bEyeSaccadeActive != bAllowSaccade
		|| FMath::Abs(SaccadeYaw - EyeSaccadeYaw) > 1e-3f || FMath::Abs(SaccadePitch - EyeSaccadePitch) > 1e-3f)
	{
		bEyeSaccadeLogged = true;
		bEyeSaccadeActive = bAllowSaccade;
		EyeSaccadeYaw = SaccadeYaw;
		EyeSaccadePitch = SaccadePitch;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_EYE_SACCADE slot=%d id=%s enabled=%d yaw=%.2f pitch=%.2f faceState=%s suffix=%s index=%d interval=%.2f"),
			BoundSlotIndex, *BoundCharacterId, bAllowSaccade ? 1 : 0, SaccadeYaw, SaccadePitch,
			CBJQFaceExpr::StateName(FaceExprState), *FaceExprSuffix, Saccade.Index, Saccade.Interval);
	}
	ApplyAnimBlends(Now);
	CBJQCharacterLife::ApplyToCharacter(GetMesh(), FaceMesh, BoundSlotIndex, EffectiveTime, bPresetFrozen, bBlinkHold,
		bFaceBlinkProg, bBodyProg, bAllowSaccade, SaccadeYaw, SaccadePitch,
		BaseMeshRelLocation, GetActorRightVector(), GetActorUpVector());
}

void ACBJQOperativeCharacter::ApplyAnimBlends(double Now)
{
	const float ProbeAlpha = CBJQAnimBlend::GetProbeAlpha();
	auto Apply = [this, Now, ProbeAlpha](const TCHAR* Kind, USkeletalMeshComponent* Comp, bool& bActive, TArray<FTransform>& Snapshot,
		TArray<FTransform>& LastPose, double& Start, float& Duration)
	{
		if (!Comp) return;
		TArray<FTransform>& CS = const_cast<TArray<FTransform>&>(Comp->GetComponentSpaceTransforms());
		if (bActive)
		{
			if (CS.Num() == 0 || CS.Num() != Snapshot.Num())
			{
				bActive = false;
				Snapshot.Reset();
			}
			else
			{
				const float Alpha = (ProbeAlpha >= 0.f) ? ProbeAlpha : CBJQAnimBlend::EvaluateAlpha(Now, Start, Duration);
				if (ProbeAlpha >= 0.f) Comp->SetPosition(0.3f, false);
				if (Alpha < 1.f || ProbeAlpha >= 0.f)
				{
					CBJQAnimBlend::BlendPose(CS, Snapshot, Alpha);
					Comp->MarkRenderDynamicDataDirty();
					Comp->UpdateChildTransforms(EUpdateTransformFlags::OnlyUpdateIfUsingSocket);
				}
				if (ProbeAlpha < 0.f && Alpha >= 1.f)
				{
					bActive = false;
					Snapshot.Reset();
					const FString ToAsset = (FCString::Strcmp(Kind, TEXT("face")) == 0) ? FaceExprAssetPath : BodyAnimAssetPath;
					UE_LOG(LogTemp, Display, TEXT("CBJQ_ANIM_BLEND slot=%d id=%s kind=%s phase=end to=%s alpha=1.00 duration=%.2f"),
						BoundSlotIndex, *BoundCharacterId, Kind, *ToAsset, Duration);
				}
			}
		}
		LastPose = Comp->GetComponentSpaceTransforms();
	};
	Apply(TEXT("face"), FaceMesh, bFaceBlendActive, FaceBlendSnapshot, FaceLastPose, FaceBlendStart, FaceBlendDuration);
	Apply(TEXT("body"), GetMesh(), bBodyBlendActive, BodyBlendSnapshot, BodyLastPose, BodyBlendStart, BodyBlendDuration);
}

void ACBJQOperativeCharacter::NotifyFaceHit()
{
	if (!GetWorld()) return;
	FaceExprHitUntil = GetWorld()->GetTimeSeconds() + 2.1;
	++FaceExprHitSerial;
	StopSkillAnim(true); // hit: interrupt skill montage
}

void ACBJQOperativeCharacter::ClearHouseAnimOverride()
{
	bHouseAnimOverride = false;
	HouseFaceSuffixApplied.Reset();
	HouseBodySuffixApplied.Reset();
	HouseFaceAsset.Reset();
	HouseBodyAsset.Reset();
	bHouseAnimLogged = false;
}

void ACBJQOperativeCharacter::SetHouseAnimOverride(const FString& FaceSuffix, const FString& BodySuffix, bool bFaceLoop)
{
	bHouseAnimOverride = true;
	bHouseFaceLoop = bFaceLoop;
	const FString Girl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
	if (Girl.IsEmpty()) return;
	const FString Variant = AppliedSkinVariant;

	auto ResolveAnim = [&](bool bFace, const FString& Suffix) -> FString
	{
		TArray<FString> Cands;
		if (!Variant.IsEmpty())
		{
			Cands.Add(bFace ? FCBJQCharacterSkin::FaceAnimPath(Girl, Variant, Suffix) : FCBJQCharacterSkin::BodyAnimPath(Girl, Variant, Suffix));
		}
		Cands.Add(FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Anims/%s/%s_%s"), *Girl, bFace ? TEXT("Face") : TEXT("Body"), *Girl, *Suffix));
		for (const FString& P : Cands)
		{
			if (LoadObject<UAnimSequence>(nullptr, *P)) return P;
		}
		return FString();
	};

	bool bChanged = false;
	if (FaceSuffix != HouseFaceSuffixApplied || !HouseFaceAsset.IsEmpty() && !FaceMesh)
	{
		const FString Path = ResolveAnim(true, FaceSuffix);
		if (!Path.IsEmpty())
		{
			if (UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *Path))
			{
				if (FaceMesh)
				{
					FaceMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
					FaceMesh->PlayAnimation(Anim, bFaceLoop);
				}
				HouseFaceAsset = Path;
				HouseFaceSuffixApplied = FaceSuffix;
				bChanged = true;
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_HOUSE_ANIM_MISSING face suffix=%s path=%s"), *FaceSuffix, *Path);
			}
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_HOUSE_ANIM_MISSING face suffix=%s"), *FaceSuffix);
			HouseFaceSuffixApplied = FaceSuffix;
		}
	}
	if (BodySuffix != HouseBodySuffixApplied)
	{
		const FString Path = ResolveAnim(false, BodySuffix);
		UAnimSequence* Anim = Path.IsEmpty() ? nullptr : LoadObject<UAnimSequence>(nullptr, *Path);
		if (Anim && GetMesh())
		{
			GetMesh()->SetAnimationMode(EAnimationMode::AnimationSingleNode);
			GetMesh()->PlayAnimation(Anim, true);
			HouseBodyAsset = Path;
			HouseBodySuffixApplied = BodySuffix;
			bChanged = true;
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_HOUSE_ANIM_MISSING body suffix=%s path=%s"), *BodySuffix, *Path);
			HouseBodySuffixApplied = BodySuffix;
		}
	}
	if (bChanged || !bHouseAnimLogged)
	{
		bHouseAnimLogged = true;
		UE_LOG(LogTemp, Display, TEXT("CBJQ_HOUSE_ANIM id=%s variant=%s face=%s face_path=%s body=%s body_path=%s loop=%d"),
			*BoundCharacterId, *Variant, *HouseFaceSuffixApplied, *HouseFaceAsset, *HouseBodySuffixApplied, *HouseBodyAsset, bFaceLoop ? 1 : 0);
	}
}

void ACBJQOperativeCharacter::UpdateFaceExpression(double Now)
{
	if (bHouseAnimOverride) return;
	if (!FaceMesh) return;
	ACBJQMissionGameMode* GM = GetWorld() ? Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()) : nullptr;
	const bool bPreset = GM && GM->IsPresetShotMode();
	const float ProbeAlpha = CBJQAnimBlend::GetProbeAlpha();

	if (!CBJQFaceExpr::IsEnabled())
	{
		const bool bPresetBlink = !bPreset && CBJQCharacterLife::IsBlinkEnabled();
		if (!bFaceExprLogged || FaceExprState != ECBJQFaceExprState::Off)
		{
			FaceExprState = ECBJQFaceExprState::Off;
			FaceExprSuffix = TEXT("a_stand01");
			FaceExprAssetPath = FCBJQCharacterSkin::RemapFacePath(BoundCharacterId, CBJQFaceExpr::LegacyAssetPath(BoundCharacterId), TEXT("a_stand01"), true);
			bFaceBlinkProg = bPresetBlink;
			bFaceExprLogged = true;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_FACE_EXPR slot=%d id=%s state=off anim=a_stand01 blinkProg=%d loop=1 oneShot=0 forced=0 asset=%s"),
				BoundSlotIndex, *BoundCharacterId, bFaceBlinkProg ? 1 : 0, *FaceExprAssetPath);
		}
		return;
	}

	const FString Forced = CBJQFaceExpr::GetForcedName();
	bool bForced = false;
	ECBJQFaceExprState NewState = ECBJQFaceExprState::Idle;
	FCBJQFaceExprDecision Plan;
	if (!Forced.IsEmpty())
	{
		FCBJQFaceExprDecision FPlan;
		if (CBJQFaceExpr::ResolveForced(Forced, FPlan))
		{
			bForced = true;
			NewState = bPreset ? ECBJQFaceExprState::PresetForced : ECBJQFaceExprState::Forced;
			Plan = FPlan;
			Plan.State = NewState;
			bFaceExprInvalidLogged = false;
			// Evidence-only probe: -CBJQFaceExprProbeFrom=<expr> + -CBJQAnimBlendProbe=<alpha>; plays source for one tick then switches
			// to the target through the normal blend path frozen at <alpha>.
			FString ProbeFrom;
			if (ProbeAlpha >= 0.f && !bFaceProbeFromDone && FParse::Value(FCommandLine::Get(), TEXT("CBJQFaceExprProbeFrom="), ProbeFrom))
			{
				ProbeFrom.TrimStartAndEndInline();
				FCBJQFaceExprDecision FromPlan;
				if (CBJQFaceExpr::ResolveForced(ProbeFrom, FromPlan))
				{
					Plan = FromPlan;
					Plan.State = NewState;
					bFaceProbeFromDone = true;
				}
			}
		}
		else if (!bFaceExprInvalidLogged)
		{
			bFaceExprInvalidLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_FACE_EXPR_INVALID slot=%d id=%s forced=%s; using normal state"), BoundSlotIndex, *BoundCharacterId, *Forced);
		}
	}

	if (!bForced)
	{
		if (bPreset)
		{
			NewState = ECBJQFaceExprState::Preset;
			Plan = CBJQFaceExpr::Decide(NewState, BoundSlotIndex, 0);
		}
		else
		{
			const bool bVictory = GM && GM->Mission.IsCleared();
			const bool bBoss = GM && GM->Mission.bBossSpawned && !GM->Mission.bBossDead;
			const bool bCombat = GM && GM->GetAliveEnemyCount() > 0;
			const bool bOpening = GM && GM->Mission.Elapsed < 2.0f;
			const bool bHit = Now < FaceExprHitUntil;
			const bool bIdleCandidate = !(bVictory || bBoss || bCombat || bOpening || bHit);
			if (!bIdleCandidate)
			{
				// Cancel an in-flight light expression, but keep the absolute next-switch clock so a
				// quiet window after combat can still surface a light idle expression.
				FaceExprLightEnd = -1.0;
			}
			else
			{
				if (FaceExprNextLightTime < 0.0)
				{
					FaceExprNextLightTime = Now + static_cast<double>(FaceExprRng.FRandRange(8.f, 15.f));
				}
				if (FaceExprLightEnd > 0.0 && Now >= FaceExprLightEnd)
				{
					FaceExprLightEnd = -1.0;
				}
				if (FaceExprLightEnd <= 0.0 && Now >= FaceExprNextLightTime)
				{
					int32 V = FaceExprRng.RandRange(0, 3);
					if (V == FaceExprLightVariant) V = (V + 1) % 4;
					FaceExprLightVariant = V;
					FaceExprLightEnd = Now + 4.2;
					FaceExprNextLightTime = Now + static_cast<double>(FaceExprRng.FRandRange(8.f, 15.f));
				}
			}
			const bool bLight = FaceExprLightEnd > Now;
			NewState = CBJQFaceExpr::DetermineState(bPreset, bVictory, bBoss, bCombat, bOpening, bHit, bLight);
			int32 Variant = 0;
			if (NewState == ECBJQFaceExprState::IdleLight) Variant = FaceExprLightVariant;
			else if (NewState == ECBJQFaceExprState::Hit) Variant = FaceExprHitSerial + BoundSlotIndex;
			else if (NewState == ECBJQFaceExprState::Victory) Variant = BoundSlotIndex;
			Plan = CBJQFaceExpr::Decide(NewState, BoundSlotIndex, Variant);
			Plan.State = NewState;
		}
	}

	const FString BaseAssetPath = CBJQFaceExpr::ExpressionAssetPath(BoundCharacterId, Plan.Suffix, Plan.bLegacy);
	FString AssetPath = FCBJQCharacterSkin::RemapFacePath(BoundCharacterId, BaseAssetPath, Plan.Suffix, Plan.bLegacy);
	const bool bChanged = !bFaceExprLogged || FaceExprState != NewState || FaceExprAssetPath != AssetPath || bFaceBlinkProg != Plan.bBlinkProg;
	if (!bChanged) return;

	const FString OldAsset = FaceExprAssetPath;
	UAnimSequence* Anim = FaceExprAnimCache.FindRef(AssetPath);
	if (!Anim)
	{
		Anim = LoadObject<UAnimSequence>(nullptr, *AssetPath);
		if (Anim) FaceExprAnimCache.Add(AssetPath, Anim);
	}
	if (!Anim && AssetPath != BaseAssetPath)
	{
		// partial outfit variants may lack this face clip: try the variant's neutral a_stand01, then the base clip.
		const FString Girl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
		const FString Variant = FCBJQCharacterSkin::GetVariantForGirl(BoundCharacterId);
		if (!Girl.IsEmpty() && !Variant.IsEmpty())
		{
			// neutral face fallbacks shipped with the variant, in order of preference
			const TCHAR* Fallbacks[] = { TEXT("a_stand01"), TEXT("stand01") };
			for (const TCHAR* Fb : Fallbacks)
			{
				if (Anim) break;
				if (Plan.Suffix.Equals(Fb, ESearchCase::IgnoreCase)) continue;
				const FString StandPath = FCBJQCharacterSkin::FaceAnimPath(Girl, Variant, Fb);
				if (StandPath == AssetPath) continue;
				Anim = FaceExprAnimCache.FindRef(StandPath);
				if (!Anim)
				{
					Anim = LoadObject<UAnimSequence>(nullptr, *StandPath);
					if (Anim) FaceExprAnimCache.Add(StandPath, Anim);
				}
				if (Anim) AssetPath = StandPath;
			}
		}
		if (!Anim)
		{
			AssetPath = BaseAssetPath;
			Anim = FaceExprAnimCache.FindRef(AssetPath);
			if (!Anim)
			{
				Anim = LoadObject<UAnimSequence>(nullptr, *AssetPath);
				if (Anim) FaceExprAnimCache.Add(AssetPath, Anim);
			}
		}
	}
	const bool bProbeSwitch = (ProbeAlpha >= 0.f) && bForced && bFaceProbeFromDone && (OldAsset != AssetPath);
	const bool bNormalEligible = CBJQAnimBlend::IsEnabled() && !bForced && !bPreset && bFaceExprLogged && (OldAsset != AssetPath)
		&& FaceExprState != ECBJQFaceExprState::Preset && FaceExprState != ECBJQFaceExprState::PresetForced && FaceExprState != ECBJQFaceExprState::Forced;
	bool bStartBlend = false;
	if (Anim && (bProbeSwitch || bNormalEligible))
	{
		const TArray<FTransform>& CS = FaceMesh->GetComponentSpaceTransforms();
		const TArray<FTransform>* Src = &CS;
		if (!bProbeSwitch && FaceLastPose.Num() == CS.Num() && CS.Num() > 0) Src = &FaceLastPose;
		if (CS.Num() > 0 && Src->Num() == CS.Num())
		{
			FaceBlendSnapshot = *Src;
			FaceBlendStart = Now;
			FaceBlendDuration = CBJQAnimBlend::FaceBlendSeconds;
			bFaceBlendActive = true;
			bStartBlend = true;
		}
	}
	if (!bStartBlend && OldAsset != AssetPath)
	{
		bFaceBlendActive = false;
		FaceBlendSnapshot.Reset();
		FaceBlendDuration = 0.f;
	}
	if (Anim)
	{
		FaceMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		FaceMesh->PlayAnimation(Anim, Plan.bLoop);
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_FACE_EXPR_ANIM_MISSING slot=%d id=%s anim=%s asset=%s"), BoundSlotIndex, *BoundCharacterId, *Plan.Suffix, *AssetPath);
	}
	FaceExprState = NewState;
	FaceExprAssetPath = AssetPath;
	FaceExprSuffix = Plan.Suffix;
	bFaceBlinkProg = Plan.bBlinkProg;
	bFaceExprLogged = true;
	if (bStartBlend)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_ANIM_BLEND slot=%d id=%s kind=face phase=begin from=%s to=%s duration=%.2f alpha=0.00"),
			BoundSlotIndex, *BoundCharacterId, *OldAsset, *AssetPath, FaceBlendDuration);
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_FACE_EXPR slot=%d id=%s state=%s anim=%s blinkProg=%d loop=%d oneShot=%d forced=%d asset=%s blend=%.2f"),
		BoundSlotIndex, *BoundCharacterId, CBJQFaceExpr::StateName(NewState), *Plan.Suffix, bFaceBlinkProg ? 1 : 0,
		Plan.bLoop ? 1 : 0, Plan.bOneShot ? 1 : 0, bForced ? 1 : 0, *AssetPath, bStartBlend ? FaceBlendDuration : 0.f);
}

void ACBJQOperativeCharacter::UpdateBodyAnimation(double Now)
{
	if (bHouseAnimOverride) return;
	USkeletalMeshComponent* BodyMesh = GetMesh();
	if (!BodyMesh) return;
	ACBJQMissionGameMode* GM = GetWorld() ? Cast<ACBJQMissionGameMode>(GetWorld()->GetAuthGameMode()) : nullptr;
	const bool bPreset = GM && GM->IsPresetShotMode();
	// While a skill montage is playing, pause the idle/aim/shoot body state machine.
	if (bSkillAnimActive && !bPreset) return;
	// Read-only preset diagnostics: -CBJQPresetSkill=<Normal|Burst|Support> -CBJQPresetSkillTime=<t>
	// freezes the skill montage at t seconds (only in -CBJQPresetShot mode; no effect on gameplay).
	if (bPreset)
	{
		const FString PresetRole = CBJQSkillAnim::GetPresetSkillRole();
		if (!PresetRole.IsEmpty() && ApplyPresetSkillDiag(PresetRole, CBJQSkillAnim::GetPresetSkillTime(), BodyMesh))
		{
			return;
		}
	}
	const float ProbeAlpha = CBJQAnimBlend::GetProbeAlpha();

	auto LoadBodyAnim = [this](const FString& AssetPath) -> UAnimSequence*
	{
		UAnimSequence* Anim = BodyAnimCache.FindRef(AssetPath);
		if (!Anim)
		{
			Anim = LoadObject<UAnimSequence>(nullptr, *AssetPath);
			if (Anim) BodyAnimCache.Add(AssetPath, Anim);
		}
		return Anim;
	};
	// Skin-aware body anim loader: try the active skin variant path, fall back to the base path when missing.
	auto ResolveBody = [this, &LoadBodyAnim](const FString& BasePath, const FString& Suffix, bool bLegacy, UAnimSequence*& OutAnim) -> FString
	{
		FString P = FCBJQCharacterSkin::RemapBodyPath(BoundCharacterId, BasePath, Suffix, bLegacy);
		UAnimSequence* A = LoadBodyAnim(P);
		if (!A && P != BasePath)
		{
			// partial outfit variants lack some clips: use the variant's own idle, then the base clip.
			if (!Suffix.Equals(TEXT("base_idle01")))
			{
				const FString Girl = FCBJQCharacterSkin::MatchGirl(BoundCharacterId);
				const FString Variant = FCBJQCharacterSkin::GetVariantForGirl(BoundCharacterId);
				if (!Girl.IsEmpty() && !Variant.IsEmpty())
				{
					const FString IdlePath = FCBJQCharacterSkin::BodyAnimPath(Girl, Variant, TEXT("base_idle01"));
					if (IdlePath != P)
					{
						if (UAnimSequence* IdleAnim = LoadBodyAnim(IdlePath))
						{
							OutAnim = IdleAnim;
							return IdlePath;
						}
					}
				}
			}
			P = BasePath;
			A = LoadBodyAnim(P);
		}
		OutAnim = A;
		return P;
	};

	if (!CBJQBodyAnim::IsEnabled())
	{
		bBodyProg = !bPreset;
		if (!bBodyAnimLogged || BodyAnimState != ECBJQBodyAnimState::Off)
		{
			BodyAnimState = ECBJQBodyAnimState::Off;
			BodyAnimAssetPath = FCBJQCharacterSkin::RemapBodyPath(BoundCharacterId, CBJQBodyAnim::LegacyAssetPath(BoundCharacterId), TEXT("aim_stand"), true);
			bBodyAnimLogged = true;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_BODY_ANIM slot=%d id=%s state=off anim=aim_stand bodyProg=%d loop=1 forced=0 asset=%s"),
				BoundSlotIndex, *BoundCharacterId, bBodyProg ? 1 : 0, *BodyAnimAssetPath);
		}
		return;
	}

	const FString Forced = CBJQBodyAnim::GetForcedName();
	bool bForced = false;
	ECBJQBodyAnimState NewState = ECBJQBodyAnimState::Idle;
	FCBJQBodyAnimDecision Plan;
	FString AssetPath;
	UAnimSequence* PreloadedForced = nullptr;
	if (!Forced.IsEmpty())
	{
		FCBJQBodyAnimDecision FPlan;
		if (CBJQBodyAnim::ResolveForced(Forced, FPlan))
		{
			UAnimSequence* FAnim = nullptr;
			const FString FPath = ResolveBody(CBJQBodyAnim::BodyAssetPath(BoundCharacterId, FPlan.Suffix, false), FPlan.Suffix, false, FAnim);
			if (FAnim)
			{
				bForced = true;
				NewState = bPreset ? ECBJQBodyAnimState::PresetForced : ECBJQBodyAnimState::Forced;
				Plan = FPlan;
				Plan.State = NewState;
				AssetPath = FPath;
				PreloadedForced = FAnim;
				bBodyAnimInvalidLogged = false;
				FString ProbeFrom;
				if (ProbeAlpha >= 0.f && !bBodyProbeFromDone && FParse::Value(FCommandLine::Get(), TEXT("CBJQBodyAnimProbeFrom="), ProbeFrom))
				{
					ProbeFrom.TrimStartAndEndInline();
					FCBJQBodyAnimDecision FromPlan;
					if (CBJQBodyAnim::ResolveForced(ProbeFrom, FromPlan))
					{
						UAnimSequence* FromAnim = nullptr;
						const FString FromPath = ResolveBody(CBJQBodyAnim::BodyAssetPath(BoundCharacterId, FromPlan.Suffix, false), FromPlan.Suffix, false, FromAnim);
						if (FromAnim)
						{
							Plan = FromPlan;
							Plan.State = NewState;
							AssetPath = FromPath;
							PreloadedForced = FromAnim;
							bBodyProbeFromDone = true;
						}
					}
				}
			}
			else if (!bBodyAnimInvalidLogged)
			{
				bBodyAnimInvalidLogged = true;
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_BODY_ANIM_ANIM_MISSING slot=%d id=%s forced=%s asset=%s; using normal state"),
					BoundSlotIndex, *BoundCharacterId, *Forced, *FPath);
			}
		}
		else if (!bBodyAnimInvalidLogged)
		{
			bBodyAnimInvalidLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_BODY_ANIM_INVALID slot=%d id=%s forced=%s; using normal state"),
				BoundSlotIndex, *BoundCharacterId, *Forced);
		}
	}

	if (!bForced)
	{
		const bool bVictory = GM && GM->Mission.IsCleared();
		const bool bBoss = GM && GM->Mission.bBossSpawned && !GM->Mission.bBossDead;
		const bool bCombat = GM && GM->GetAliveEnemyCount() > 0;
		const bool bOpening = GM && GM->Mission.Elapsed < 2.0f;
		const bool bReload = bIsReloading;
		const bool bShoot = Now < BodyShootUntil;
		NewState = CBJQBodyAnim::DetermineState(bPreset, bReload, bShoot, bVictory, bOpening, bBoss, bCombat);
		const int32 Variant = FMath::FloorToInt(Now / 12.0) + BoundSlotIndex;
		Plan = CBJQBodyAnim::Decide(NewState, BoundSlotIndex, Variant);
		Plan.State = NewState;
		AssetPath = CBJQBodyAnim::BodyAssetPath(BoundCharacterId, Plan.Suffix, Plan.bLegacy);
	}

	if (!PreloadedForced)
	{
		// Remap the base path to the active skin variant; fall back to the base clip when missing.
		UAnimSequence* Resolved = nullptr;
		AssetPath = ResolveBody(AssetPath, Plan.Suffix, Plan.bLegacy, Resolved);
		PreloadedForced = Resolved;
	}
	const bool bChanged = !bBodyAnimLogged || BodyAnimState != NewState || BodyAnimAssetPath != AssetPath || bBodyProg != Plan.bBodyProg;
	if (!bChanged) return;

	const FString OldAsset = BodyAnimAssetPath;
	UAnimSequence* Anim = PreloadedForced;
	const bool bProbeSwitch = (ProbeAlpha >= 0.f) && bForced && bBodyProbeFromDone && (OldAsset != AssetPath);
	const bool bNormalEligible = CBJQAnimBlend::IsEnabled() && !bForced && !bPreset && bBodyAnimLogged && (OldAsset != AssetPath)
		&& BodyAnimState != ECBJQBodyAnimState::Preset && BodyAnimState != ECBJQBodyAnimState::PresetForced && BodyAnimState != ECBJQBodyAnimState::Forced;
	bool bStartBlend = false;
	if (Anim && (bProbeSwitch || bNormalEligible))
	{
		const TArray<FTransform>& CS = BodyMesh->GetComponentSpaceTransforms();
		const TArray<FTransform>* Src = &CS;
		if (!bProbeSwitch && BodyLastPose.Num() == CS.Num() && CS.Num() > 0) Src = &BodyLastPose;
		if (CS.Num() > 0 && Src->Num() == CS.Num())
		{
			BodyBlendSnapshot = *Src;
			BodyBlendStart = Now;
			BodyBlendDuration = CBJQAnimBlend::BodyBlendSeconds;
			bBodyBlendActive = true;
			bStartBlend = true;
		}
	}
	if (!bStartBlend && OldAsset != AssetPath)
	{
		bBodyBlendActive = false;
		BodyBlendSnapshot.Reset();
		BodyBlendDuration = 0.f;
	}
	if (Anim)
	{
		BodyMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		BodyMesh->PlayAnimation(Anim, Plan.bLoop);
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_BODY_ANIM_ANIM_MISSING slot=%d id=%s state=%s asset=%s"),
			BoundSlotIndex, *BoundCharacterId, CBJQBodyAnim::StateName(NewState), *AssetPath);
	}
	BodyAnimState = NewState;
	BodyAnimAssetPath = AssetPath;
	bBodyProg = Plan.bBodyProg;
	bBodyAnimLogged = true;
	if (bStartBlend)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_ANIM_BLEND slot=%d id=%s kind=body phase=begin from=%s to=%s duration=%.2f alpha=0.00"),
			BoundSlotIndex, *BoundCharacterId, *OldAsset, *AssetPath, BodyBlendDuration);
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_BODY_ANIM slot=%d id=%s state=%s anim=%s bodyProg=%d loop=%d forced=%d asset=%s blend=%.2f"),
		BoundSlotIndex, *BoundCharacterId, CBJQBodyAnim::StateName(NewState), *Plan.Suffix, bBodyProg ? 1 : 0,
		Plan.bLoop ? 1 : 0, bForced ? 1 : 0, *AssetPath, bStartBlend ? BodyBlendDuration : 0.f);
}

void ACBJQOperativeCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	PlayerInputComponent->BindAxis(TEXT("MoveForward"), this, &ACBJQOperativeCharacter::MoveForward);
	PlayerInputComponent->BindAxis(TEXT("MoveRight"), this, &ACBJQOperativeCharacter::MoveRight);
	PlayerInputComponent->BindAxis(TEXT("Turn"), this, &ACBJQOperativeCharacter::OnTurn);
	PlayerInputComponent->BindAxis(TEXT("LookUp"), this, &ACBJQOperativeCharacter::OnLookUp);

	PlayerInputComponent->BindAction(TEXT("Fire"), IE_Pressed, this, &ACBJQOperativeCharacter::OnFire);
	PlayerInputComponent->BindAction(TEXT("Aim"), IE_Pressed, this, &ACBJQOperativeCharacter::OnAimPressed);
	PlayerInputComponent->BindAction(TEXT("Aim"), IE_Released, this, &ACBJQOperativeCharacter::OnAimReleased);
	PlayerInputComponent->BindAction(TEXT("Dodge"), IE_Pressed, this, &ACBJQOperativeCharacter::OnDodge);
	PlayerInputComponent->BindAction(TEXT("Jump"), IE_Pressed, this, &ACBJQOperativeCharacter::OnJumpKey); // LeftControl
	PlayerInputComponent->BindAction(TEXT("Rush"), IE_Pressed, this, &ACBJQOperativeCharacter::OnRushPressed);
	PlayerInputComponent->BindAction(TEXT("Rush"), IE_Released, this, &ACBJQOperativeCharacter::OnRushReleased);
	PlayerInputComponent->BindAction(TEXT("Reload"), IE_Pressed, this, &ACBJQOperativeCharacter::StartReload);
	PlayerInputComponent->BindAction(TEXT("Skill2"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSkill2Normal); // E
	PlayerInputComponent->BindAction(TEXT("Skill3"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSkill3Burst); // Q -> SupperSkill
	PlayerInputComponent->BindAction(TEXT("Switch_F"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot0);
	PlayerInputComponent->BindAction(TEXT("Switch_B"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot1);
	PlayerInputComponent->BindAction(TEXT("Switch_C"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot2);
	PlayerInputComponent->BindAction(TEXT("Switch_D"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSwitchSlot3);
	PlayerInputComponent->BindAction(TEXT("BackSkill1"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSkill1);
	PlayerInputComponent->BindAction(TEXT("BackSkill2"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSkill2);
	PlayerInputComponent->BindAction(TEXT("BackSkill3"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSkill3);
	PlayerInputComponent->BindAction(TEXT("BackSuperSkill1"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSuperSkill1);
	PlayerInputComponent->BindAction(TEXT("BackSuperSkill2"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSuperSkill2);
	PlayerInputComponent->BindAction(TEXT("BackSuperSkill3"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBackSuperSkill3);
	PlayerInputComponent->BindAction(TEXT("BunkerInteract"), IE_Pressed, this, &ACBJQOperativeCharacter::OnBunkerInteract);
	PlayerInputComponent->BindAction(TEXT("SceneInteraction"), IE_Pressed, this, &ACBJQOperativeCharacter::OnSceneInteraction);
	PlayerInputComponent->BindAction(TEXT("Map"), IE_Pressed, this, &ACBJQOperativeCharacter::OnMapAction);
	PlayerInputComponent->BindAction(TEXT("HideAllUI"), IE_Pressed, this, &ACBJQOperativeCharacter::OnHideAllUI);
	PlayerInputComponent->BindAction(TEXT("PauseGame"), IE_Pressed, this, &ACBJQOperativeCharacter::OnPauseGame);
	// 故意不绑定 SupportSkillL / SupportSkillR：原作 PC 键 None 且 bAllowKeyboard=false。
}

void ACBJQOperativeCharacter::MoveForward(float Value) { AddMovementInput(GetActorForwardVector(), Value); }
void ACBJQOperativeCharacter::FireOnceForTest() { OnFire(); }
void ACBJQOperativeCharacter::MoveForwardForTest(float Value) { MoveForward(Value); }
void ACBJQOperativeCharacter::MoveRight(float Value) { AddMovementInput(GetActorRightVector(), Value); }
void ACBJQOperativeCharacter::OnTurn(float Value) { AddControllerYawInput(Value); }
void ACBJQOperativeCharacter::OnLookUp(float Value) { AddControllerPitchInput(Value); }

void ACBJQOperativeCharacter::SpawnVFXSprite(const FVector& Location, const FLinearColor& Color, float Scale, float Lifespan, int32 Kind)
{
	UWorld* W = GetWorld();
	if (!W) return;
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	const TCHAR* MatPath = TEXT("/Game/CBJQ/VFX/M_CBJQ_VFX.M_CBJQ_VFX");
	const TCHAR* TexPath = TEXT("/Game/CBJQ/VFX/Textures/T_VFX_Glow.T_VFX_Glow");
	float Intensity = 7.0f;
	float Opacity = 1.0f;
	switch (Kind)
	{
	case 1:
		TexPath = TEXT("/Game/CBJQ/VFX/Textures/T_VFX_Spark.T_VFX_Spark");
		Intensity = 9.0f;
		break;
	case 2:
		MatPath = TEXT("/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke.M_CBJQ_VFX_Smoke");
		TexPath = TEXT("/Game/CBJQ/VFX/Textures/T_VFX_Smoke.T_VFX_Smoke");
		Intensity = 0.42f;
		Opacity = 0.55f;
		break;
	case 3:
		MatPath = TEXT("/Game/CBJQ/VFX/M_CBJQ_VFX_Ring.M_CBJQ_VFX_Ring");
		TexPath = TEXT("/Game/CBJQ/VFX/Textures/T_VFX_Ring.T_VFX_Ring");
		Intensity = 5.0f;
		break;
	default:
		break;
	}
	UMaterialInterface* VfxMat = LoadObject<UMaterialInterface>(nullptr, MatPath);
	UTexture* SpriteTex = LoadObject<UTexture>(nullptr, TexPath);
	if (!Plane || !VfxMat || !SpriteTex) return;

	// Billboard the plane (+Z normal) toward the active camera; ring keeps an upright roll.
	FVector CamLoc = Location + FVector(0.f, 0.f, 50.f);
	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		if (PC->PlayerCameraManager) CamLoc = PC->PlayerCameraManager->GetCameraLocation();
	}
	FRotator Rot = FRotationMatrix::MakeFromZ((CamLoc - Location).GetSafeNormal()).Rotator();
	if (Kind != 3) Rot.Roll = FMath::FRandRange(0.f, 360.f);

	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Location, Rot, Params);
	if (!A) return;
	UStaticMeshComponent* Comp = A->GetStaticMeshComponent();
	if (!Comp)
	{
		A->Destroy();
		return;
	}
	Comp->SetMobility(EComponentMobility::Movable);
	Comp->SetStaticMesh(Plane);
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->SetCastShadow(false);
	if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(VfxMat, A))
	{
		MID->SetVectorParameterValue(TEXT("Color"), Color);
		MID->SetScalarParameterValue(TEXT("Intensity"), Intensity);
		MID->SetScalarParameterValue(TEXT("Opacity"), Opacity);
		MID->SetTextureParameterValue(TEXT("Tex"), SpriteTex);
		Comp->SetMaterial(0, MID);
	}
	A->SetActorScale3D(FVector(Scale, Scale, 1.f));
	A->SetLifeSpan(FMath::Max(0.03f, Lifespan));
	if (ACBJQMissionGameMode* GM = Cast<ACBJQMissionGameMode>(W->GetAuthGameMode())) GM->NotifyVFXSpawned();
}

void ACBJQOperativeCharacter::OnFire()
{
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (Now < NextFireWorldTime) { LastActionMessage = TEXT("射击间隔未到（sandbox FireInterval）"); return; }
	if (bIsReloading) { LastActionMessage = TEXT("换弹中"); return; }
	if (AmmoInMagazine <= 0) { StartReload(); return; }

	UWorld* W = GetWorld();
	if (!W) return;
	--AmmoInMagazine;
	NextFireWorldTime = Now + WeaponSpec.FireInterval;
	BodyShootUntil = Now + 0.35; // PreFireTime=0.04 不冒充射速间隔

	const FVector Start = CameraComponent->GetComponentLocation();
	FVector ShotDir = CameraComponent->GetForwardVector();
	if (WeaponSpec.ShotSpreadDeg > 0.f)
	{
		FRotator ShotRot = ShotDir.Rotation();
		ShotRot.Yaw += FMath::FRandRange(-WeaponSpec.ShotSpreadDeg, WeaponSpec.ShotSpreadDeg);
		ShotRot.Pitch += FMath::FRandRange(-WeaponSpec.ShotSpreadDeg, WeaponSpec.ShotSpreadDeg);
		ShotDir = ShotRot.Vector();
	}
	const FVector End = Start + ShotDir * WeaponSpec.Range;
	TArray<FHitResult> Hits;
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(CBJQ3DLineTrace), false, this);
	W->LineTraceMultiByChannel(Hits, Start, End, ECC_Visibility, QueryParams); // 真实3D世界+角色遮挡

	FVector ImpactPoint = End;
	bLastFireHit = false;
	LastFireHitActor = nullptr;
	LastFireHitSlot = BoundSlotIndex;
	LastFireHitCharacterId = BoundCharacterId;
	LastFireHitLocation = End;
	for (const FHitResult& Hit : Hits)
	{
		AActor* HitActor = Hit.GetActor();
		if (!HitActor || HitActor == this) continue;
		if (ImpactPoint.Equals(End)) ImpactPoint = Hit.ImpactPoint;
		UGameplayStatics::ApplyDamage(HitActor, WeaponSpec.Damage, GetController(), this, UDamageType::StaticClass());
		bLastFireHit = true;
		LastFireHitActor = HitActor;
		LastFireHitLocation = Hit.ImpactPoint;
		break; // 取首个遮挡命中；穿透规则不在本期原型内
	}
	{
		const FVector MuzzleLoc = (WeaponMesh ? WeaponMesh->GetComponentLocation() : Start) + ShotDir * 60.f;
		// Textured billboard sprites: muzzle glow + spark + short smoke puff, impact spark/glow/dust.
		SpawnVFXSprite(MuzzleLoc, FLinearColor(1.0f, 0.58f, 0.18f), 0.34f, 0.07f, 0);
		SpawnVFXSprite(MuzzleLoc + ShotDir * 8.f, FLinearColor(1.0f, 0.82f, 0.45f), 0.42f, 0.08f, 1);
		SpawnVFXSprite(MuzzleLoc + ShotDir * 14.f, FLinearColor(0.62f, 0.62f, 0.64f), 0.30f, 0.24f, 2);
		SpawnVFXSprite(ImpactPoint, bLastFireHit ? FLinearColor(1.0f, 0.78f, 0.22f) : FLinearColor(0.25f, 0.62f, 1.0f), 0.26f, 0.10f, 1);
		SpawnVFXSprite(ImpactPoint, bLastFireHit ? FLinearColor(1.0f, 0.62f, 0.18f) : FLinearColor(0.22f, 0.55f, 1.0f), 0.20f, 0.09f, 0);
		SpawnVFXSprite(ImpactPoint, FLinearColor(0.58f, 0.57f, 0.56f), 0.22f, 0.28f, 2);
	}
	if (WeaponSpec.RecoilPitchPerShot > 0.f && Controller)
	{
		FRotator ControlRot = Controller->GetControlRotation();
		ControlRot.Pitch = FMath::Clamp(ControlRot.Pitch + WeaponSpec.RecoilPitchPerShot, -80.f, 80.f);
		Controller->SetControlRotation(ControlRot);
	}
	if (bDrawDebugBallistics)
	{
		DrawDebugLine(W, Start, ImpactPoint, FColor::Yellow, false, 1.5f, 0, 0.05f);
		DrawDebugPoint(W, ImpactPoint, 10.f, FColor::Red, false, 2.f);
	}
	// 记录本次弹道所有权快照，外部投射物/持续效果可复用同一结构。
	FCBJQCastOwnership Own = MakeCurrentOwnership();
	if (UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>()) Team->RecordCastOwnership(Own);
	LastActionMessage = FString::Printf(TEXT("开火命中点(%.0f,%.0f,%.0f)，余弹%d，hit=%d slot=%d"), ImpactPoint.X, ImpactPoint.Y, ImpactPoint.Z, AmmoInMagazine, bLastFireHit ? 1 : 0, LastFireHitSlot);
}

void ACBJQOperativeCharacter::FireAtTargetForTest(FVector TargetLocation)
{
	// Standalone autoplay helper: deterministic eye-level ray at a known target (no spread/recoil),
	// still uses the real weapon cadence/ammo and real world occlusion trace.
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (Now < NextFireWorldTime) return;
	if (bIsReloading) return;
	if (AmmoInMagazine <= 0) { StartReload(); return; }
	UWorld* W = GetWorld();
	if (!W) return;
	--AmmoInMagazine;
	NextFireWorldTime = Now + WeaponSpec.FireInterval;
	BodyShootUntil = Now + 0.35;
	const FVector Start = GetActorLocation() + FVector(0.f, 0.f, 60.f);
	const FVector ShotDir = (TargetLocation - Start).GetSafeNormal();
	const FVector End = Start + ShotDir * WeaponSpec.Range;
	TArray<FHitResult> Hits;
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(CBJQ3DLineTrace), false, this);
	W->LineTraceMultiByChannel(Hits, Start, End, ECC_Visibility, QueryParams);
	FVector ImpactPoint = End;
	bLastFireHit = false;
	LastFireHitActor = nullptr;
	LastFireHitSlot = BoundSlotIndex;
	LastFireHitCharacterId = BoundCharacterId;
	LastFireHitLocation = End;
	for (const FHitResult& Hit : Hits)
	{
		AActor* HitActor = Hit.GetActor();
		if (!HitActor || HitActor == this) continue;
		if (ImpactPoint.Equals(End)) ImpactPoint = Hit.ImpactPoint;
		UGameplayStatics::ApplyDamage(HitActor, WeaponSpec.Damage, GetController(), this, UDamageType::StaticClass());
		bLastFireHit = true;
		LastFireHitActor = HitActor;
		LastFireHitLocation = Hit.ImpactPoint;
		break;
	}
	{
		const FVector MuzzleLoc = (WeaponMesh ? WeaponMesh->GetComponentLocation() : Start) + ShotDir * 60.f;
		// Textured billboard sprites: muzzle glow + spark + short smoke puff, impact spark/glow/dust.
		SpawnVFXSprite(MuzzleLoc, FLinearColor(1.0f, 0.58f, 0.18f), 0.34f, 0.07f, 0);
		SpawnVFXSprite(MuzzleLoc + ShotDir * 8.f, FLinearColor(1.0f, 0.82f, 0.45f), 0.42f, 0.08f, 1);
		SpawnVFXSprite(MuzzleLoc + ShotDir * 14.f, FLinearColor(0.62f, 0.62f, 0.64f), 0.30f, 0.24f, 2);
		SpawnVFXSprite(ImpactPoint, bLastFireHit ? FLinearColor(1.0f, 0.78f, 0.22f) : FLinearColor(0.25f, 0.62f, 1.0f), 0.26f, 0.10f, 1);
		SpawnVFXSprite(ImpactPoint, bLastFireHit ? FLinearColor(1.0f, 0.62f, 0.18f) : FLinearColor(0.22f, 0.55f, 1.0f), 0.20f, 0.09f, 0);
		SpawnVFXSprite(ImpactPoint, FLinearColor(0.58f, 0.57f, 0.56f), 0.22f, 0.28f, 2);
	}
	if (bDrawDebugBallistics)
	{
		DrawDebugLine(W, Start, ImpactPoint, FColor::Cyan, false, 1.5f, 0, 0.05f);
		DrawDebugPoint(W, ImpactPoint, 8.f, FColor::Red, false, 1.5f);
	}
	if (UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>()) Team->RecordCastOwnership(MakeCurrentOwnership());
	LastActionMessage = FString::Printf(TEXT("自动测试瞄准开火(%.0f,%.0f,%.0f) 余弹%d hit=%d"), ImpactPoint.X, ImpactPoint.Y, ImpactPoint.Z, AmmoInMagazine, bLastFireHit ? 1 : 0);
}

void ACBJQOperativeCharacter::StartReload()
{
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (bIsReloading || AmmoInMagazine >= WeaponSpec.MagazineSize) return;
	bIsReloading = true;
	ReloadEndWorldTime = Now + WeaponSpec.ReloadDuration; // 不用 AutoReloadDelayTime 冒充总换弹时长
	ReportMessage(FString::Printf(TEXT("开始换弹，时长%.2fs(sandbox_placeholder)"), WeaponSpec.ReloadDuration));
}

void ACBJQOperativeCharacter::OnDodge()
{
	// SpaceBar=闪避。临时用冲量实现（非原作翻滚技能链），FightPower -50 为候选证据默认可配置。
	if (UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr)
	{
		FString Reason;
		const int32 Slot = Team->GetActiveSlot();
		if (!Team->TeamState.SpendResource(Slot, ECBJQResourceKind::FightPower, DodgeFightPowerCost, Reason))
		{
			ReportMessage(TEXT("闪避拒绝：") + Reason);
			return;
		}
	}
	FVector Dir = GetLastMovementInputVector();
	if (Dir.SizeSquared() < 0.01f) Dir = GetActorForwardVector();
	LaunchCharacter(Dir.GetSafeNormal() * DodgeImpulseSpeed, true, false);
	ReportMessage(TEXT("临时闪避冲量已触发，扣除FightPower"));
}

void ACBJQOperativeCharacter::OnSwitchSlot0() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(0, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSwitchSlot1() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(1, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSwitchSlot2() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(2, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSwitchSlot3() { FText Reason; if (UCBJQTeamSubsystem* T = GetWorld()->GetSubsystem<UCBJQTeamSubsystem>()) { T->SwitchToSlot(3, Reason); ReportMessage(Reason.ToString()); } }
void ACBJQOperativeCharacter::OnSkill2Normal() { HandleCastRequest(ECBJQSkillSlotKind::Normal); }
void ACBJQOperativeCharacter::OnSkill3Burst() { HandleCastRequest(ECBJQSkillSlotKind::Burst); }

void ACBJQOperativeCharacter::DebugCastSkillByName(const FString& KindName)
{
	HandleCastRequest(KindName.Equals(TEXT("Burst"), ESearchCase::IgnoreCase) ? ECBJQSkillSlotKind::Burst : ECBJQSkillSlotKind::Normal);
}

void ACBJQOperativeCharacter::DebugCastSkill(ECBJQSkillSlotKind Kind)
{
	HandleCastRequest(Kind);
}

void ACBJQOperativeCharacter::HandleCastRequest(ECBJQSkillSlotKind Kind)
{
	UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	if (!Team) return;
	const int32 Slot = Team->GetActiveSlot();
	FCBJQSkillCastResult R = Team->TryCastSkill(Slot, Kind, 1);
	if (R.bSuccess && (Kind == ECBJQSkillSlotKind::Normal || Kind == ECBJQSkillSlotKind::Burst))
	{
		const FCBJQSkillDef& Def = Kind == ECBJQSkillSlotKind::Normal ? Team->TeamState.Slots[Slot].NormalSkill : Team->TeamState.Slots[Slot].BurstSkill;
		// 技能时间轴：优先用真实 SkillInfo Montage 路径/长度；没有长度时退到显式 cast lock（不冒充原作时长）。
		const double TimelineDuration = FMath::Max(0.05, Def.MontageLength > 0.05 ? Def.MontageLength : Def.GetCastLockDuration());
		bSkillTimelineActive = false;
		ActiveSkillMontagePath = Def.MontagePath;
		if (Def.CDType == ECBJQCDType::CastSuccess || Def.CDType == ECBJQCDType::MarkedRunning)
		{
			bSkillTimelineActive = true;
			ActiveSkillCastKind = Kind;
			ActiveSkillCastHandle = R.Handle;
			ActiveSkillTimelineDuration = TimelineDuration;
			SkillTimelineEndWorldTime = Team->GetNow() + TimelineDuration;
		}
		if (!Def.bCanMove)
		{
			SkillMoveLockEndWorldTime = Team->GetNow() + Def.GetCastLockDuration();
			bSkillMoveLockApplied = true;
			GetCharacterMovement()->DisableMovement();
		}
		// Skill-cast VFX are triggered from SyncSkillCastFromTeam (covers both player HandleCastRequest
		// and GM auto DebugCastSkill casts; the Team slot LastCastWorldTime change is the single source).
	}
	ReportMessage(R.Reason);
}

void ACBJQOperativeCharacter::FinishSkillTimeline(double Now)
{
	bSkillTimelineActive = false;
	StopSkillAnim(false);
	UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	if (!Team) return;
	const FCBJQSkillDef* Def = nullptr;
	if (Team->TeamState.Slots.IsValidIndex(BoundSlotIndex))
	{
		Def = ActiveSkillCastKind == ECBJQSkillSlotKind::Burst ? &Team->TeamState.Slots[BoundSlotIndex].BurstSkill : &Team->TeamState.Slots[BoundSlotIndex].NormalSkill;
	}
	FString Reason;
	if (Def && Def->CDType == ECBJQCDType::CastSuccess)
	{
		Team->NotifyCastSuccess(BoundSlotIndex, ActiveSkillCastKind, ActiveSkillCastHandle, Reason);
	}
	else if (Def && Def->CDType == ECBJQCDType::MarkedRunning)
	{
		Team->NotifyMarkedRunningFinished(BoundSlotIndex, ActiveSkillCastKind, ActiveSkillCastHandle, Reason);
	}
	if (Def && !Def->bCanMove && !bSkillMoveLockApplied)
	{
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
}

void ACBJQOperativeCharacter::OnBunkerInteract()
{
	ToggleCoverInternal();
}

bool ACBJQOperativeCharacter::ToggleCoverInternal()
{
	UWorld* W = GetWorld();
	if (!W) return false;
	if (bInCover)
	{
		bInCover = false;
		AttachedCoverActor = nullptr;
		if (!bSkillMoveLockApplied) GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		ReportMessage(TEXT("退出掩体"));
		return true;
	}
	FVector Fwd = CameraComponent ? CameraComponent->GetForwardVector() : GetActorForwardVector();
	Fwd.Z = 0.f;
	if (!Fwd.Normalize()) Fwd = GetActorForwardVector();
	const FVector Start = GetActorLocation() + FVector(0.f, 0.f, 40.f);
	const FVector End = Start + Fwd * 250.f;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CBJQCoverTrace), false, this);
	if (W->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params) && Hit.GetActor() && Hit.GetActor()->ActorHasTag(TEXT("CBJQCover")))
	{
		bInCover = true;
		AttachedCoverActor = Hit.GetActor();
		FVector Anchor = Hit.ImpactPoint + Hit.ImpactNormal * 60.f;
		Anchor.Z = GetActorLocation().Z;
		CoverAnchorLocation = Anchor;
		SetActorLocation(CoverAnchorLocation, false, nullptr, ETeleportType::TeleportPhysics);
		GetCharacterMovement()->DisableMovement();
		ReportMessage(FString::Printf(TEXT("贴靠掩体 %s"), *AttachedCoverActor->GetName()));
		return true;
	}
	ReportMessage(TEXT("T 掩体：前方250cm无 CBJQCover"));
	return false;
}

bool ACBJQOperativeCharacter::DebugToggleCover() { return ToggleCoverInternal(); }
bool ACBJQOperativeCharacter::DebugStartReload() { StartReload(); return bIsReloading; }
void ACBJQOperativeCharacter::DebugSetAiming(bool bAim) { bIsAiming = bAim; }
FString ACBJQOperativeCharacter::DebugGetSkillTimelineState() const
{
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	return FString::Printf(TEXT("Active=%d;Kind=%d;Handle=%lld;Remain=%.3f;Duration=%.3f;Montage=%s"),
		bSkillTimelineActive ? 1 : 0, static_cast<int32>(ActiveSkillCastKind), ActiveSkillCastHandle,
		FMath::Max(0.0, SkillTimelineEndWorldTime - Now), ActiveSkillTimelineDuration, *ActiveSkillMontagePath);
}

void ACBJQOperativeCharacter::OnBackSkillKey(int32 BackSkillIndex0To2)
{
	if (UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr)
	{
		FString Reason;
		Team->TryCastBackSkillByKeyIndex(BackSkillIndex0To2, Reason);
		ReportMessage(Reason);
	}
}

void ACBJQOperativeCharacter::OnPauseGame()
{
	if (Cast<APlayerController>(GetController())) UGameplayStatics::SetGamePaused(this, !UGameplayStatics::IsGamePaused(this));
}

void ACBJQOperativeCharacter::ReportMessage(const FString& Msg)
{
	LastActionMessage = Msg;
	UE_LOG(LogTemp, Display, TEXT("[CBJQ] Slot%d(%s): %s"), BoundSlotIndex, *BoundCharacterId, *Msg);
}

UAnimMontage* ACBJQOperativeCharacter::LoadSkillMontage(const FString& MontagePath)
{
	if (MontagePath.IsEmpty()) return nullptr;
	if (TObjectPtr<UAnimMontage>* Found = SkillAnimMontageCache.Find(MontagePath))
	{
		if (*Found) return *Found;
	}
	const FString AssetName = FPaths::GetBaseFilename(MontagePath);
	const FString ObjectPath = MontagePath + TEXT(".") + AssetName;
	UAnimMontage* Montage = LoadObject<UAnimMontage>(nullptr, *ObjectPath);
	if (Montage) SkillAnimMontageCache.Add(MontagePath, Montage);
	return Montage;
}

void ACBJQOperativeCharacter::SyncSkillCastFromTeam(double Now)
{
	UWorld* W = GetWorld();
	if (!W) return;
	UCBJQTeamSubsystem* Team = W->GetSubsystem<UCBJQTeamSubsystem>();
	if (!Team || !Team->TeamState.Slots.IsValidIndex(BoundSlotIndex)) return;
	FCBJQOperativePersistentState& Slot = Team->TeamState.Slots[BoundSlotIndex];
	const ECBJQSkillSlotKind Kinds[3] = { ECBJQSkillSlotKind::Normal, ECBJQSkillSlotKind::Burst, ECBJQSkillSlotKind::Support };
	const FCBJQSkillDef* Defs[3] = { &Slot.NormalSkill, &Slot.BurstSkill, &Slot.SupportSkill };
	const FCBJQSkillRuntimeState* Rts[3] = { &Slot.NormalRuntime, &Slot.BurstRuntime, &Slot.SupportRuntime };
	const bool bActive = Team->GetActiveSlot() == BoundSlotIndex;
	for (int32 i = 0; i < 3; ++i)
	{
		const double Last = Rts[i]->LastCastWorldTime;
		if (Last > SeenSkillCastTimes[i] + 1e-6)
		{
			SeenSkillCastTimes[i] = Last;
			if (bActive && Last > 0.0)
			{
				StartSkillAnim(Now, Kinds[i], *Defs[i]);
				if (Kinds[i] != ECBJQSkillSlotKind::Support)
				{
					FString VfxUnit;
					if (Team->TeamState.Slots.IsValidIndex(BoundSlotIndex) && !Slot.UnitId.IsEmpty()) VfxUnit = Slot.UnitId;
					if (VfxUnit.IsEmpty()) VfxUnit = BoundCharacterId;
					StartSkillVfx(Now, Kinds[i], *Defs[i], VfxUnit);
				}
			}
		}
	}
}

void ACBJQOperativeCharacter::StartSkillAnim(double Now, ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def)
{
	USkeletalMeshComponent* BodyMesh = GetMesh();
	if (!BodyMesh || bHouseAnimOverride) return;
	UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	FString UnitId;
	if (Team && Team->TeamState.Slots.IsValidIndex(BoundSlotIndex) && !Team->TeamState.Slots[BoundSlotIndex].UnitId.IsEmpty())
	{
		UnitId = Team->TeamState.Slots[BoundSlotIndex].UnitId;
	}
	if (UnitId.IsEmpty()) UnitId = BoundCharacterId;
	const FString Path = CBJQSkillAnim::MontageAssetPath(UnitId, Kind);
	const bool bEnabled = CBJQSkillAnim::IsEnabled();
	UAnimMontage* Montage = bEnabled ? LoadSkillMontage(Path) : nullptr;
	const FCBJQSkillAnimDecision D = CBJQSkillAnim::Decide(UnitId, Kind, Def, bEnabled, Montage != nullptr);
	if (!D.bPlay)
	{
		if (bEnabled && Montage == nullptr && !SkillAnimMissingLogged.Contains(Path))
		{
			SkillAnimMissingLogged.Add(Path);
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_SKILL_ANIM_MISSING slot=%d unit=%s role=%s id=%d montage=%s; fallback=timeline"),
				BoundSlotIndex, *UnitId, CBJQSkillAnim::RoleName(Kind), Def.SkillId, *Path);
		}
		return;
	}
	const FString ActiveVariant = FCBJQCharacterSkin::GetVariantForGirl(BoundCharacterId);
	if (!CheckSkillMontageSkeleton(BodyMesh, Montage, UnitId, D.RoleName, ActiveVariant))
	{
		return; // skin variant skeleton differs from the montage skeleton: fall back to the timeline logic
	}
	const double TimelineDuration = FMath::Max(0.05, Def.MontageLength > 0.05 ? Def.MontageLength : Def.GetCastLockDuration());
	bSkillAnimActive = true;
	SkillAnimMontage = Montage;
	SkillAnimUnitId = UnitId;
	ActiveSkillRole = D.RoleName;
	ActiveSkillAnimPath = D.MontagePath;
	ActiveSkillAnimSource = Def.MontagePath;
	SkillAnimKind = Kind;
	SkillAnimStartTime = Now;
	SkillAnimDuration = TimelineDuration;
	bSkillAnimFaceToSkillAim = D.bFaceToSkillAim;
	bBodyProg = false;
	// No AnimBlueprint in this project: single-node playback accepts a UAnimMontage directly
	// (UAnimSingleNodeInstance::SetAnimationAsset -> RestartMontage -> Montage_Play on the slot track).
	BodyMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	BodyMesh->PlayAnimation(Montage, false);
	if (D.bLockMove)
	{
		SkillMoveLockEndWorldTime = FMath::Max(SkillMoveLockEndWorldTime, Now + FMath::Max(TimelineDuration, Def.GetCastLockDuration()));
		bSkillMoveLockApplied = true;
		GetCharacterMovement()->DisableMovement();
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_SKILL_ANIM slot=%d unit=%s role=%s id=%d montage=%s len=%.3f actual=%.3f src=%s canmove=%d turn=%s"),
		BoundSlotIndex, *UnitId, *D.RoleName, Def.SkillId, *D.MontagePath, TimelineDuration,
		static_cast<double>(Montage->GetPlayLength()), *Def.MontagePath, Def.bCanMove ? 1 : 0, *Def.TurnType);
}

void ACBJQOperativeCharacter::StopSkillAnim(bool bInterrupted)
{
	if (!bSkillAnimActive) return;
	bSkillAnimActive = false;
	if (USkeletalMeshComponent* BodyMesh = GetMesh())
	{
		BodyMesh->Stop();
	}
	if (bInterrupted)
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_SKILL_ANIM_INTERRUPT slot=%d unit=%s role=%s"), BoundSlotIndex, *SkillAnimUnitId, *ActiveSkillRole);
	}
	SkillAnimMontage = nullptr;
	ActiveSkillRole.Reset();
	ActiveSkillAnimPath.Reset();
	// Force UpdateBodyAnimation to re-play the current task state (Idle/Combat) on the next frame.
	bBodyAnimLogged = false;
	BodyAnimState = ECBJQBodyAnimState::Off;
	BodyAnimAssetPath.Reset();
	bBodyProg = true;
}

bool ACBJQOperativeCharacter::ResolveSkillVfxTiming(ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def, const FString& UnitId, float& OutTriggerT, float& OutLen)
{
	if (!CBJQSkillAnim::IsEnabled()) return false;
	UAnimMontage* Montage = LoadSkillMontage(CBJQSkillAnim::MontageAssetPath(UnitId, Kind));
	USkeletalMeshComponent* BodyMesh = GetMesh();
	if (!Montage || !BodyMesh) return false;
	// Same skeleton compatibility rule as playback (silent here; StartSkillAnim / ApplyPresetSkillDiag log it).
	auto Collect = [](const USkeleton* Skel) -> TArray<FName>
	{
		TArray<FName> Out;
		if (!Skel) return Out;
		const FReferenceSkeleton& Ref = Skel->GetReferenceSkeleton();
		Out.Reserve(Ref.GetNum());
		for (int32 i = 0; i < Ref.GetNum(); ++i) Out.Add(Ref.GetBoneName(i));
		return Out;
	};
	const USkeletalMesh* MeshAsset = BodyMesh->GetSkeletalMeshAsset();
	const USkeleton* MeshSkel = MeshAsset ? MeshAsset->GetSkeleton() : nullptr;
	if (!CBJQSkillAnim::CompareBones(Collect(MeshSkel), Collect(Montage->GetSkeleton())).bSameOrder) return false;
	if (Montage->SlotAnimTracks.Num() == 0) return false;
	const FAnimTrack& Track = Montage->SlotAnimTracks[0].AnimTrack;
	const int32 NumSeg = Track.AnimSegments.Num();
	if (NumSeg <= 0) return false;
	const float Rate = FMath::Max(0.01f, Montage->RateScale);
	const float EffLen = static_cast<float>(Montage->GetPlayLength()) / Rate;
	const float LastStart = Track.AnimSegments.Last().StartPos / Rate;
	OutLen = EffLen;
	OutTriggerT = CBJQSkillAnim::ComputeVfxTriggerTime(NumSeg > 1, LastStart, EffLen);
	return true;
}

void ACBJQOperativeCharacter::StartSkillVfx(double Now, ECBJQSkillSlotKind Kind, const FCBJQSkillDef& Def, const FString& UnitId)
{
	// Skill-cast VFX: billboard energy ring + glow core + orbiting sparks (Normal=cyan, Burst=magenta).
	// When a skill montage will play, delay the group to the montage trigger time
	// (multi-segment: start of the last segment; single segment: 50% of the length); otherwise immediate.
	float TriggerT = 0.f;
	float VfxLen = 0.f;
	if (ResolveSkillVfxTiming(Kind, Def, UnitId, TriggerT, VfxLen))
	{
		FCBJQPendingSkillVfx P;
		P.StartTime = Now;
		P.TriggerT = TriggerT;
		P.Len = VfxLen;
		P.Kind = Kind;
		P.UnitId = UnitId;
		P.SkillId = Def.SkillId;
		P.Role = CBJQSkillAnim::RoleName(Kind);
		SkillVfxQueue.Add(P);
	}
	else
	{
		const float TimelineLen = static_cast<float>(FMath::Max(0.05, Def.MontageLength > 0.05 ? Def.MontageLength : Def.GetCastLockDuration()));
		SpawnCastVfx(Kind, UnitId, Def.SkillId, CBJQSkillAnim::RoleName(Kind), TEXT("immediate"), 0.f, TimelineLen);
	}
}

void ACBJQOperativeCharacter::SpawnCastVfx(ECBJQSkillSlotKind Kind, const FString& UnitId, int32 SkillId, const FString& RoleStr, const TCHAR* Mode, float TriggerT, float Len)
{
	const bool bBurstCast = Kind == ECBJQSkillSlotKind::Burst;
	const FLinearColor SkillColor = bBurstCast ? FLinearColor(1.0f, 0.42f, 0.88f) : FLinearColor(0.18f, 0.78f, 1.0f);
	const FVector SkillOrigin = GetActorLocation() + FVector(0.f, 0.f, 60.f);
	SpawnVFXSprite(SkillOrigin, SkillColor, bBurstCast ? 2.6f : 1.8f, 0.32f, 3);
	SpawnVFXSprite(SkillOrigin, SkillColor, bBurstCast ? 1.3f : 0.9f, 0.26f, 0);
	const int32 NumSparks = bBurstCast ? 12 : 8;
	const float RingRadius = bBurstCast ? 110.f : 75.f;
	for (int32 i = 0; i < NumSparks; ++i)
	{
		const float Ang = (2.f * PI * i) / static_cast<float>(NumSparks);
		const FVector Loc = SkillOrigin + FVector(FMath::Cos(Ang) * RingRadius, FMath::Sin(Ang) * RingRadius, 18.f);
		SpawnVFXSprite(Loc, SkillColor, bBurstCast ? 0.24f : 0.18f, 0.34f, 1);
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_SKILL_VFX slot=%d unit=%s role=%s id=%d mode=%s t=%.3f len=%.3f"),
		BoundSlotIndex, *UnitId, *RoleStr, SkillId, Mode, TriggerT, Len);
}

bool ACBJQOperativeCharacter::CheckSkillMontageSkeleton(USkeletalMeshComponent* BodyMesh, UAnimMontage* Montage, const FString& UnitId, const FString& RoleNameStr, const FString& Variant)
{
	const FString VarTag = Variant.IsEmpty() ? FString(TEXT("base")) : Variant;
	auto CollectBones = [](const USkeleton* Skel) -> TArray<FName>
	{
		TArray<FName> Out;
		if (!Skel) return Out;
		const FReferenceSkeleton& Ref = Skel->GetReferenceSkeleton();
		Out.Reserve(Ref.GetNum());
		for (int32 i = 0; i < Ref.GetNum(); ++i) Out.Add(Ref.GetBoneName(i));
		return Out;
	};
	const USkeletalMesh* MeshAsset = BodyMesh ? BodyMesh->GetSkeletalMeshAsset() : nullptr;
	const USkeleton* MeshSkel = MeshAsset ? MeshAsset->GetSkeleton() : nullptr;
	const USkeleton* AnimSkel = Montage ? Montage->GetSkeleton() : nullptr;
	const FCBJQBoneCompareResult C = CBJQSkillAnim::CompareBones(CollectBones(MeshSkel), CollectBones(AnimSkel));
	const int32 Total = FMath::Max(C.MeshTotal, C.AnimTotal);
	const FString Key = VarTag + TEXT("|") + RoleNameStr;
	if (!C.bSameOrder)
	{
		// The variant's own skeleton differs from the montage skeleton (different bone set/order): do not play, fall back.
		if (!SkillSkeletonLogged.Contains(Key))
		{
			SkillSkeletonLogged.Add(Key);
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_SKILL_ANIM_SKELETON_MISMATCH slot=%d unit=%s variant=%s role=%s same=%d order=%d matched=%d/%d; fallback=timeline"),
				BoundSlotIndex, *UnitId, *VarTag, *RoleNameStr, C.bSameSet ? 1 : 0, C.bSameOrder ? 1 : 0, C.Matched, Total);
		}
		return false;
	}
	if (!SkillSkeletonLogged.Contains(Key))
	{
		SkillSkeletonLogged.Add(Key);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_SKILL_ANIM_SKELETON slot=%d unit=%s variant=%s role=%s same=%d order=%d matched=%d/%d"),
			BoundSlotIndex, *UnitId, *VarTag, *RoleNameStr, C.bSameSet ? 1 : 0, C.bSameOrder ? 1 : 0, C.Matched, Total);
	}
	return true;
}

bool ACBJQOperativeCharacter::ApplyPresetSkillDiag(const FString& RoleName, float T, USkeletalMeshComponent* BodyMesh)
{
	if (!BodyMesh) return false;
	ECBJQSkillSlotKind Kind = ECBJQSkillSlotKind::Normal;
	if (RoleName.Equals(TEXT("Burst"), ESearchCase::IgnoreCase)) Kind = ECBJQSkillSlotKind::Burst;
	else if (RoleName.Equals(TEXT("Support"), ESearchCase::IgnoreCase)) Kind = ECBJQSkillSlotKind::Support;
	UCBJQTeamSubsystem* Team = GetWorld() ? GetWorld()->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	FString UnitId;
	if (Team && Team->TeamState.Slots.IsValidIndex(BoundSlotIndex) && !Team->TeamState.Slots[BoundSlotIndex].UnitId.IsEmpty())
	{
		UnitId = Team->TeamState.Slots[BoundSlotIndex].UnitId;
	}
	if (UnitId.IsEmpty()) UnitId = BoundCharacterId;
	const FString Path = CBJQSkillAnim::MontageAssetPath(UnitId, Kind);
	const FString Key = FString::Printf(TEXT("%s|%s|%.3f"), *UnitId, CBJQSkillAnim::RoleName(Kind), T);
	if (PresetSkillAppliedKey == Key) return true; // keep frozen
	UAnimMontage* Montage = LoadSkillMontage(Path);
	if (!Montage)
	{
		if (!bPresetSkillMissingLogged)
		{
			bPresetSkillMissingLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_SKILL_PRESET_MISSING slot=%d unit=%s role=%s montage=%s"), BoundSlotIndex, *UnitId, CBJQSkillAnim::RoleName(Kind), *Path);
		}
		return false;
	}
	if (!CheckSkillMontageSkeleton(BodyMesh, Montage, UnitId, CBJQSkillAnim::RoleName(Kind), FCBJQCharacterSkin::GetVariantForGirl(BoundCharacterId)))
	{
		return false; // skeleton mismatch: keep the normal preset body pose, do not play the montage
	}
	const float Len = Montage->GetPlayLength();
	const float ClampedT = FMath::Clamp(T, 0.f, FMath::Max(0.f, Len - 0.001f));
	BodyMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	BodyMesh->PlayAnimation(Montage, false);
	BodyMesh->SetPosition(ClampedT, false);
	BodyMesh->SetPlayRate(0.f);
	PresetSkillAppliedKey = Key;
	bBodyProg = false;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_SKILL_PRESET slot=%d unit=%s role=%s t=%.3f len=%.3f montage=%s"), BoundSlotIndex, *UnitId, CBJQSkillAnim::RoleName(Kind), ClampedT, Len, *Path);
	return true;
}
