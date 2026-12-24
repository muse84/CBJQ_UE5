#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CBJQPythonBridge.generated.h"

class UCBJQTeamSubsystem;
class USkeletalMesh;
class UStaticMesh;
class ASkeletalMeshActor;
class AStaticMeshActor;
class ACameraActor;
class ASceneCapture2D;
class ACBJQTrainingTarget;
class UTextureRenderTarget2D;

UCLASS()
class CBJQ_API UCBJQPythonBridge : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category="CBJQ|Bridge", meta=(WorldContext="WorldContext"))
	static UCBJQTeamSubsystem* GetTeamSubsystem(UObject* WorldContext);

	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge")
	static bool SwitchTeamSlotByIndex(UCBJQTeamSubsystem* Subsystem, int32 TargetSlot, FString& OutReason);

	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge", meta=(WorldContext="WorldContext"))
	static ASkeletalMeshActor* SpawnMeshActor(UObject* WorldContext, USkeletalMesh* Mesh, FVector Location);

	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge", meta=(WorldContext="WorldContext"))
	static AStaticMeshActor* SpawnPropActor(UObject* WorldContext, UStaticMesh* Mesh, FVector Location);

	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge", meta=(WorldContext="WorldContext"))
	static ACameraActor* SpawnCameraActor(UObject* WorldContext, FVector Location, FRotator Rotation);

	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge", meta=(WorldContext="WorldContext"))
	static ASceneCapture2D* SpawnSceneCapture(UObject* WorldContext, UTextureRenderTarget2D* Target, FVector Location, FRotator Rotation);

	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge", meta=(WorldContext="WorldContext"))
	static ACBJQTrainingTarget* SpawnTrainingTarget(UObject* WorldContext, FVector Location);

	// Editor-only: request PIE in a separate 2560x1440 window (settings copied to CDO, no forced viewport).
	UFUNCTION(BlueprintCallable, Category="CBJQ|Bridge")
	static bool EditorRequestPlayInNewWindow(int32 Width, int32 Height);
};
