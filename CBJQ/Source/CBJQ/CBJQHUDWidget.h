#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CBJQHUDWidget.generated.h"

class UTexture2D;

// UMG HUD: NativePaint draws into the Slate viewport after scene rendering/upscaling.
UCLASS()
class CBJQ_API UCBJQHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

	UPROPERTY(BlueprintReadOnly, Category="CBJQ|HUD") mutable int32 PaintCount = 0;
	UPROPERTY() mutable TObjectPtr<UTexture2D> Portrait0 = nullptr;
	UPROPERTY() mutable TObjectPtr<UTexture2D> Portrait1 = nullptr;
	UPROPERTY() mutable TObjectPtr<UTexture2D> Portrait2 = nullptr;
};
