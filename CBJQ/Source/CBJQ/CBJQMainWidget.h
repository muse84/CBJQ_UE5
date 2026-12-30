#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CBJQMainWidget.generated.h"

class ACBJQMainMenuGameMode;

/**
 * Offline main lobby widget (/Game/Maps/L_Main): NativePaint visuals + Slate input.
 * Top player info bar, original-style function buttons (作战/角色/宿舍/...), 3D board character click
 * (cycles available idle/interaction clips), role/outfit panel (10 units, outfits grouped per unit),
 * settings dialog (back to login / quit). Visual-only, no gameplay values.
 */
UCLASS()
class CBJQ_API UCBJQMainWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnKeyChar(const FGeometry& InGeometry, const FCharacterEvent& InCharacterEvent) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

	UPROPERTY(BlueprintReadOnly, Category = "CBJQ|Main") mutable int32 PaintCount = 0;
	mutable FVector2D HoverLocal = FVector2D(-1.f, -1.f);

private:
	ACBJQMainMenuGameMode* GetMainGM() const;
};
