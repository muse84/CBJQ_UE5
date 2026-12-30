#include "CBJQMainWidget.h"
#include "CBJQMainMenuGameMode.h"
#include "CBJQMainMenu.h"
#include "CBJQCharacterUnit.h"
#include "Styling/CoreStyle.h"
#include "Brushes/SlateImageBrush.h"
#include "Engine/Texture2D.h"
#include "Rendering/DrawElements.h"
#include "Engine/World.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"

namespace
{
	void DrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
	}

	void DrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FString& Text, int32 Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(900.f, Size + 16.f), FSlateLayoutTransform(Pos)), FText::FromString(Text),
			FCoreStyle::GetDefaultFontStyle("Bold", Size), ESlateDrawEffect::None, Color);
	}

	FVector2D EstimateTextSize(const FString& Text, int32 Size)
	{
		float W = 0.f;
		for (int32 i = 0; i < Text.Len(); ++i)
		{
			W += (Text[i] > 127 ? 1.0f : 0.58f) * Size;
		}
		return FVector2D(W, Size * 1.35f);
	}

	void DrawCenteredText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, float CX, float Y, const FString& Text, int32 Size, const FLinearColor& Color)
	{
		const FVector2D TS = EstimateTextSize(Text, Size);
		DrawText(Out, Layer, Geo, FVector2D(CX - TS.X * 0.5f, Y), Text, Size, Color);
	}

	void DrawImage(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, UTexture2D* Tex, const FVector2D& Pos, const FVector2D& Size, float Alpha = 1.f)
	{
		if (!Tex) return;
		FSlateImageBrush Brush(Tex, FVector2f(static_cast<float>(Size.X), static_cast<float>(Size.Y)), FSlateColor(FLinearColor(1.f, 1.f, 1.f, Alpha)));
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), &Brush, ESlateDrawEffect::None, FLinearColor(1.f, 1.f, 1.f, Alpha));
	}

	void DrawButton(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FBox2D& Box, const FString& Label, int32 FontSize, bool bPrimary, bool bHover, bool bSelected)
	{
		const FVector2D Pos = Box.Min;
		const FVector2D Size = Box.GetSize();
		const FLinearColor Fill = bSelected ? FLinearColor(0.12f, 0.50f, 0.80f, 0.95f)
			: bPrimary ? (bHover ? FLinearColor(0.15f, 0.55f, 0.85f, 0.95f) : FLinearColor(0.10f, 0.42f, 0.68f, 0.94f))
			: (bHover ? FLinearColor(0.16f, 0.20f, 0.27f, 0.94f) : FLinearColor(0.07f, 0.09f, 0.13f, 0.86f));
		const FLinearColor Border = bSelected ? FLinearColor(0.85f, 0.96f, 1.f, 0.95f) : FLinearColor(0.55f, 0.82f, 1.f, 0.80f);
		DrawBox(Out, Layer, Geo, Pos, Size, Fill);
		DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(Size.X, 2.f), Border);
		DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X, Pos.Y + Size.Y - 2.f), FVector2D(Size.X, 2.f), Border);
		DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(2.f, Size.Y), Border);
		DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X + Size.X - 2.f, Pos.Y), FVector2D(2.f, Size.Y), Border);
		const FVector2D TS = EstimateTextSize(Label, FontSize);
		DrawText(Out, Layer + 2, Geo, FVector2D(Pos.X + (Size.X - TS.X) * 0.5f, Pos.Y + (Size.Y - TS.Y) * 0.5f), Label, FontSize, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
	}

	bool IsNotOpenAction(CBJQMain::EAction Action)
	{
		using CBJQMain::EAction;
		return Action == EAction::Mission || Action == EAction::Bag || Action == EAction::Handbook || Action == EAction::Shop
			|| Action == EAction::Gacha || Action == EAction::Mail || Action == EAction::Notice || Action == EAction::NewTask;
	}
}

ACBJQMainMenuGameMode* UCBJQMainWidget::GetMainGM() const
{
	const UWorld* W = GetWorld();
	return W ? Cast<ACBJQMainMenuGameMode>(W->GetAuthGameMode()) : nullptr;
}

void UCBJQMainWidget::NativeConstruct()
{
	Super::NativeConstruct();
	SetIsFocusable(true);
	SetKeyboardFocus();
}

void UCBJQMainWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
}

int32 UCBJQMainWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	++PaintCount;
	int32 L = LayerId + 1;
	const FVector2D Size = AllottedGeometry.GetLocalSize();
	ACBJQMainMenuGameMode* GM = GetMainGM();
	if (!GM) return L;
	const int32 UnitIdx = GM->GetSelectedUnitIndex();
	const CBJQMain::FMainLayout Lay = CBJQMain::MakeMainLayout(Size, UnitIdx);
	const float S = Lay.S;
	const double Now = GM->GetWallNow();

	// Keep the 3D lobby scene (lives behind the widget) visible: no full-screen opaque fill.
	// Soft left side shade so the function column reads cleanly, plus a subtle horizon line and bottom hatch.
	DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(196.f * S, Size.Y), FLinearColor(0.01f, 0.015f, 0.025f, 0.50f));
	DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 560.f * S), FVector2D(Size.X, 2.f), FLinearColor(0.25f, 0.55f, 0.85f, 0.18f));
	DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, Size.Y - 58.f * S), FVector2D(Size.X, 58.f * S), FLinearColor(0.01f, 0.015f, 0.025f, 0.45f));

	// --- Top player info bar ---
	const float TopH = 56.f * S;
	DrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(Size.X, TopH), FLinearColor(0.02f, 0.03f, 0.045f, 0.88f));
	DrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(0.f, TopH - 2.f), FVector2D(Size.X, 2.f), FLinearColor(0.30f, 0.60f, 0.90f, 0.55f));
	// Avatar placeholder (board unit portrait) + nickname + level.
	const float AvSize = 40.f * S;
	DrawBox(OutDrawElements, L + 2, AllottedGeometry, FVector2D(10.f * S, 8.f * S), FVector2D(AvSize, AvSize), FLinearColor(0.07f, 0.10f, 0.15f, 0.95f));
	if (UTexture2D* Av = GM->GetAvatarTexture())
	{
		DrawImage(OutDrawElements, L + 3, AllottedGeometry, Av, FVector2D(12.f * S, 10.f * S), FVector2D(AvSize - 4.f * S, AvSize - 4.f * S));
	}
	DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(60.f * S, 8.f * S), TEXT("指挥官"), 17, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
	DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(60.f * S, 30.f * S), TEXT("Lv.60"), 13, FLinearColor(0.62f, 0.82f, 1.f, 0.95f));
	// Currency placeholders.
	DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(520.f * S, 18.f * S), TEXT("钻石  0"), 14, FLinearColor(0.80f, 0.88f, 0.97f, 0.95f));
	DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(700.f * S, 18.f * S), TEXT("金币  0"), 14, FLinearColor(0.80f, 0.88f, 0.97f, 0.95f));
	DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(880.f * S, 18.f * S), GM->GetVersionText(), 14, FLinearColor(0.62f, 0.70f, 0.82f, 0.90f));

	// --- Main screen buttons (original-style layout, same rectangles as the hit test) ---
	const bool bPanelOpen = GM->IsRolePanelOpen() || GM->IsSettingPanelOpen();
	for (const CBJQMain::FButtonHit& B : Lay.Buttons)
	{
		const bool bPrimary = B.Action == CBJQMain::EAction::Level;
		const bool bHover = !bPanelOpen && B.Box.IsInside(HoverLocal);
		FString Label = CBJQMain::ActionLabel(B.Action);
		if (IsNotOpenAction(B.Action)) Label += TEXT(" · 未开放");
		DrawButton(OutDrawElements, L + 2, AllottedGeometry, B.Box, Label, bPrimary ? 30 : (B.Action == CBJQMain::EAction::Dorm ? 20 : 17), bPrimary, bHover, false);
	}

	// Board character name / outfit tag + control hint.
	if (const FCBJQUnitDef* U = FCBJQCharacterUnit::AllUnits().IsValidIndex(UnitIdx) ? &FCBJQCharacterUnit::AllUnits()[UnitIdx] : nullptr)
	{
		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		const int32 OIdx = GM->GetSelectedOutfitIndex();
		const FString Tag = Outfits.IsValidIndex(OIdx)
			? FString::Printf(TEXT("%s  ·  %s"), U->DisplayNameZh, Outfits[OIdx].NameZh)
			: FString(U->DisplayNameZh);
		DrawCenteredText(OutDrawElements, L + 3, AllottedGeometry, Size.X * 0.66f, Size.Y - 118.f * S, Tag, 20, FLinearColor(0.95f, 0.98f, 1.f, 0.96f));
		DrawCenteredText(OutDrawElements, L + 3, AllottedGeometry, Size.X * 0.50f, Size.Y - 34.f * S,
			TEXT("点击角色切换动作  ·  ←/→ 切换角色  ·  ↑/↓ 切换时装  ·  Esc 设置"), 13, FLinearColor(0.62f, 0.70f, 0.82f, 0.88f));
	}

	// Unavailable-action toast.
	if (!GM->GetToastText().IsEmpty() && Now < GM->GetToastUntil())
	{
		const FString& T = GM->GetToastText();
		const FVector2D TS = EstimateTextSize(T, 18);
		const FVector2D Pos(Size.X * 0.5f - TS.X * 0.5f - 20.f * S, 96.f * S);
		DrawBox(OutDrawElements, L + 5, AllottedGeometry, Pos, FVector2D(TS.X + 40.f * S, 42.f * S), FLinearColor(0.05f, 0.07f, 0.11f, 0.94f));
		DrawBox(OutDrawElements, L + 6, AllottedGeometry, Pos, FVector2D(TS.X + 40.f * S, 2.f), FLinearColor(0.55f, 0.82f, 1.f, 0.9f));
		DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(Pos.X + 20.f * S, Pos.Y + 9.f * S), T, 18, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
	}

	// --- Role / outfit panel ---
	if (GM->IsRolePanelOpen())
	{
		const FVector2D P = Lay.RolePanel.Min;
		const FVector2D Sz = Lay.RolePanel.GetSize();
		DrawBox(OutDrawElements, L + 6, AllottedGeometry, P, Sz, FLinearColor(0.03f, 0.045f, 0.07f, 1.f));
		const FLinearColor BD(0.45f, 0.80f, 1.f, 0.85f);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, P, FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, P, FVector2D(2.f, Sz.Y), BD);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, FVector2D(P.X + Sz.X - 2.f, P.Y), FVector2D(2.f, Sz.Y), BD);
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(60.f * S, 112.f * S), TEXT("角色 / 时装（10 角色 · 时装按归属）"), 22, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
		DrawButton(OutDrawElements, L + 8, AllottedGeometry, Lay.RolePanelClose, TEXT("×"), 20, false, Lay.RolePanelClose.IsInside(HoverLocal), false);

		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		for (const CBJQMain::FButtonHit& B : Lay.UnitCards)
		{
			const bool bSel = B.Index == UnitIdx;
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D CP = B.Box.Min;
			const FVector2D CS = B.Box.GetSize();
			DrawBox(OutDrawElements, L + 8, AllottedGeometry, CP, CS, bSel ? FLinearColor(0.10f, 0.30f, 0.50f, 0.95f) : (bHover ? FLinearColor(0.09f, 0.13f, 0.19f, 0.95f) : FLinearColor(0.05f, 0.065f, 0.095f, 0.94f)));
			const FLinearColor CardBD = bSel ? FLinearColor(0.85f, 0.96f, 1.f, 0.95f) : FLinearColor(0.30f, 0.45f, 0.60f, 0.7f);
			DrawBox(OutDrawElements, L + 9, AllottedGeometry, CP, FVector2D(CS.X, 2.f), CardBD);
			DrawBox(OutDrawElements, L + 9, AllottedGeometry, FVector2D(CP.X, CP.Y + CS.Y - 2.f), FVector2D(CS.X, 2.f), CardBD);
			if (UTexture2D* Port = GM->GetPortraitTexture(B.Index))
			{
				const float PS = 92.f * S;
				DrawImage(OutDrawElements, L + 10, AllottedGeometry, Port, FVector2D(CP.X + (CS.X - PS) * 0.5f, CP.Y + 8.f * S), FVector2D(PS, PS));
			}
			if (Units.IsValidIndex(B.Index))
			{
				DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 106.f * S, Units[B.Index].DisplayNameZh, 15, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
				DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 128.f * S, Units[B.Index].UnitId, 11, FLinearColor(0.58f, 0.70f, 0.84f, 0.9f));
			}
		}

		// Outfit rows for the selected unit only (grouped by owner unit).
		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		if (Units.IsValidIndex(UnitIdx))
		{
			const FCBJQUnitDef& U = Units[UnitIdx];
			DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(60.f * S, 552.f * S), FString::Printf(TEXT("%s 的时装（%d 套）"), U.DisplayNameZh, U.OutfitCount), 18, FLinearColor(0.80f, 0.90f, 1.f, 0.95f));
		}
		for (const CBJQMain::FButtonHit& B : Lay.OutfitRows)
		{
			if (!Outfits.IsValidIndex(B.Index)) continue;
			const bool bSel = B.Index == GM->GetSelectedOutfitIndex();
			const bool bHover = B.Box.IsInside(HoverLocal);
			DrawButton(OutDrawElements, L + 8, AllottedGeometry, B.Box, Outfits[B.Index].NameZh, 16, false, bHover, bSel);
			DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, B.Box.Min.X + B.Box.GetSize().X * 0.5f, B.Box.Min.Y + 45.f * S, Outfits[B.Index].SkinId, 9, FLinearColor(0.58f, 0.70f, 0.84f, 0.85f));
		}
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(60.f * S, 812.f * S), TEXT("点击角色卡切换看板角色（默认时装）· 点击时装立即应用到看板角色"), 12, FLinearColor(0.58f, 0.66f, 0.78f, 0.88f));
	}

	// --- Settings dialog ---
	if (GM->IsSettingPanelOpen())
	{
		DrawBox(OutDrawElements, L + 8, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.01f, 0.015f, 0.025f, 0.62f));
		const FVector2D P = Lay.SettingPanel.Min;
		const FVector2D Sz = Lay.SettingPanel.GetSize();
		DrawBox(OutDrawElements, L + 9, AllottedGeometry, P, Sz, FLinearColor(0.04f, 0.055f, 0.09f, 0.97f));
		const FLinearColor BD(0.45f, 0.80f, 1.f, 0.9f);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, P, FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, P, FVector2D(2.f, Sz.Y), BD);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(P.X + Sz.X - 2.f, P.Y), FVector2D(2.f, Sz.Y), BD);
		DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 30.f, P.Y + 20.f), TEXT("设置"), 24, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
		DrawButton(OutDrawElements, L + 11, AllottedGeometry, Lay.SettingClose, TEXT("×"), 20, false, Lay.SettingClose.IsInside(HoverLocal), false);
		DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 30.f, P.Y + 76.f), TEXT("尘白禁区 离线复刻版 · 本地单机"), 15, FLinearColor(0.84f, 0.90f, 0.97f, 1.f));
		DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 30.f, P.Y + 106.f), TEXT("返回登录：回到 L_Login 启动页；退出游戏：关闭程序"), 13, FLinearColor(0.62f, 0.70f, 0.82f, 0.9f));
		DrawButton(OutDrawElements, L + 11, AllottedGeometry, Lay.DialogBack, TEXT("返回登录"), 20, true, Lay.DialogBack.IsInside(HoverLocal), false);
		DrawButton(OutDrawElements, L + 11, AllottedGeometry, Lay.DialogQuit, TEXT("退出游戏"), 20, false, Lay.DialogQuit.IsInside(HoverLocal), false);
	}
	return L + 14;
}

FReply UCBJQMainWidget::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	HoverLocal = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
	return FReply::Unhandled();
}

FReply UCBJQMainWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	ACBJQMainMenuGameMode* GM = GetMainGM();
	if (!GM) return FReply::Unhandled();
	if (InMouseEvent.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Handled();
	const FVector2D Local = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
	const CBJQMain::FMainLayout Lay = CBJQMain::MakeMainLayout(InGeometry.GetLocalSize(), GM->GetSelectedUnitIndex());
	if (GM->IsSettingPanelOpen())
	{
		const int32 Hit = CBJQMain::HitTestSettings(Lay, Local);
		if (Hit == 0) GM->OnBackToLogin();
		else if (Hit == 1) GM->OnQuit();
		else if (Hit == 2) GM->SetSettingPanelOpen(false);
	}
	else if (GM->IsRolePanelOpen())
	{
		CBJQMain::EAction Act = CBJQMain::EAction::None;
		const int32 Idx = CBJQMain::HitTestRolePanel(Lay, Local, Act);
		if (Act == CBJQMain::EAction::PanelClose) GM->SetRolePanelOpen(false);
		else if (Act == CBJQMain::EAction::UnitCard) GM->SelectUnit(Idx, TEXT("panel"));
		else if (Act == CBJQMain::EAction::OutfitRow) GM->SelectOutfit(Idx, TEXT("panel"));
	}
	else
	{
		const CBJQMain::EAction Act = CBJQMain::HitTestMain(Lay, Local);
		if (Act != CBJQMain::EAction::None) GM->HandleAction(Act);
		else if (Lay.TouchZone.IsInside(Local)) GM->TouchRole();
	}
	SetKeyboardFocus();
	InvalidateLayoutAndVolatility();
	return FReply::Handled();
}

FReply UCBJQMainWidget::NativeOnKeyChar(const FGeometry& InGeometry, const FCharacterEvent& InCharacterEvent)
{
	return FReply::Unhandled();
}

FReply UCBJQMainWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	ACBJQMainMenuGameMode* GM = GetMainGM();
	if (!GM) return FReply::Unhandled();
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape)
	{
		if (GM->IsSettingPanelOpen()) GM->SetSettingPanelOpen(false);
		else if (GM->IsRolePanelOpen()) GM->SetRolePanelOpen(false);
		else GM->SetSettingPanelOpen(true);
		InvalidateLayoutAndVolatility();
		return FReply::Handled();
	}
	if (GM->IsSettingPanelOpen()) return FReply::Handled();
	if (Key == EKeys::Left) { GM->CycleUnit(-1); InvalidateLayoutAndVolatility(); return FReply::Handled(); }
	if (Key == EKeys::Right) { GM->CycleUnit(1); InvalidateLayoutAndVolatility(); return FReply::Handled(); }
	if (Key == EKeys::Up) { GM->CycleOutfit(-1); InvalidateLayoutAndVolatility(); return FReply::Handled(); }
	if (Key == EKeys::Down) { GM->CycleOutfit(1); InvalidateLayoutAndVolatility(); return FReply::Handled(); }
	return FReply::Unhandled();
}
