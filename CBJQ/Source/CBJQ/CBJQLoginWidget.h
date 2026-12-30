#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CBJQLoginWidget.generated.h"

class ACBJQLoginGameMode;

/**
 * Offline login screen widget (UMG, NativePaint visuals + Slate input events).
 * Mouse click / keyboard typing / Enter submit / Esc close dialogs are handled here and forwarded
 * to ACBJQLoginGameMode. Visual-only: no gameplay values, no real network.
 */
UCLASS()
class CBJQ_API UCBJQLoginWidget : public UUserWidget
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

	/** Automated gate hook: performs the same enter request as a click ("click") or key ("key") on the simple start screen. */
	void SimulateEnterInput(const FString& Mode);

	UPROPERTY(BlueprintReadOnly, Category = "CBJQ|Login") mutable int32 PaintCount = 0;
	mutable FVector2D HoverLocal = FVector2D(-1.f, -1.f);

private:
	ACBJQLoginGameMode* GetLoginGM() const;
	int32 FindButtonAt(const FGeometry& Geo, const FVector2D& Local) const;
};
