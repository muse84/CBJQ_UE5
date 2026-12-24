#include "CBJQPythonBridge.h"

#include "CBJQTeamSubsystem.h"
#include "CBJQTrainingTarget.h"
#include "Engine/World.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/SceneCapture2D.h"
#include "Animation/SkeletalMeshActor.h"
#include "Engine/StaticMeshActor.h"
#include "Camera/CameraActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"

#if WITH_EDITOR
#include "Editor.h"
#include "Editor/EditorEngine.h"
#include "Editor/UnrealEdEngine.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "UnrealEdGlobals.h"
#endif

UCBJQTeamSubsystem* UCBJQPythonBridge::GetTeamSubsystem(UObject* WorldContext)
{
	if (!WorldContext) return nullptr;
	if (UWorld* World = WorldContext->GetWorld()) return World->GetSubsystem<UCBJQTeamSubsystem>();
	return nullptr;
}

bool UCBJQPythonBridge::SwitchTeamSlotByIndex(UCBJQTeamSubsystem* Subsystem, int32 TargetSlot, FString& OutReason)
{
	if (!Subsystem) { OutReason = TEXT("Subsystem null"); return false; }
	FText Reason;
	const bool bOk = Subsystem->SwitchToSlot(TargetSlot, Reason);
	OutReason = Reason.ToString();
	return bOk;
}

ASkeletalMeshActor* UCBJQPythonBridge::SpawnMeshActor(UObject* WorldContext, USkeletalMesh* Mesh, FVector Location)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World || !Mesh) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(ASkeletalMeshActor::StaticClass(), FTransform(Location), Params);
	if (Actor && Actor->GetSkeletalMeshComponent())
	{
		Actor->GetSkeletalMeshComponent()->SetMobility(EComponentMobility::Movable);
		Actor->GetSkeletalMeshComponent()->SetSkeletalMeshAsset(Mesh);
	}
	return Actor;
}

AStaticMeshActor* UCBJQPythonBridge::SpawnPropActor(UObject* WorldContext, UStaticMesh* Mesh, FVector Location)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World || !Mesh) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* Actor = World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(Location), Params);
	if (Actor && Actor->GetStaticMeshComponent())
	{
		Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
		Actor->GetStaticMeshComponent()->SetStaticMesh(Mesh);
	}
	return Actor;
}

ACameraActor* UCBJQPythonBridge::SpawnCameraActor(UObject* WorldContext, FVector Location, FRotator Rotation)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform(Rotation, Location), Params);
}

ASceneCapture2D* UCBJQPythonBridge::SpawnSceneCapture(UObject* WorldContext, UTextureRenderTarget2D* Target, FVector Location, FRotator Rotation)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World || !Target) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASceneCapture2D* Actor = World->SpawnActor<ASceneCapture2D>(ASceneCapture2D::StaticClass(), FTransform(Rotation, Location), Params);
	if (Actor && Actor->GetCaptureComponent2D())
	{
		USceneCaptureComponent2D* Comp = Actor->GetCaptureComponent2D();
		Comp->TextureTarget = Target;
		Comp->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
		Comp->bCaptureEveryFrame = false;
		Comp->bCaptureOnMovement = false;
		Comp->FOVAngle = 38.0f;
	}
	return Actor;
}

ACBJQTrainingTarget* UCBJQPythonBridge::SpawnTrainingTarget(UObject* WorldContext, FVector Location)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<ACBJQTrainingTarget>(ACBJQTrainingTarget::StaticClass(), FTransform(Location), Params);
}

bool UCBJQPythonBridge::EditorRequestPlayInNewWindow(int32 Width, int32 Height)
{
#if WITH_EDITOR
	if (!GUnrealEd)
	{
		return false;
	}
	ULevelEditorPlaySettings* Settings = GetMutableDefault<ULevelEditorPlaySettings>();
	if (!Settings)
	{
		return false;
	}
	Settings->LastExecutedPlayModeType = EPlayModeType::PlayMode_InEditorFloating;
	Settings->NewWindowWidth = Width;
	Settings->NewWindowHeight = Height;
	Settings->SaveConfig();

	FRequestPlaySessionParams SessionParams;
	SessionParams.WorldType = EPlaySessionWorldType::PlayInEditor;
	SessionParams.EditorPlaySettings = Settings;
	// Deliberately leave DestinationSlateViewport unset: a non-null viewport forces embedded PIE.
	GUnrealEd->RequestPlaySession(SessionParams);
	return true;
#else
	return false;
#endif
}
