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
#include "Fonts/SlateFontInfo.h"

namespace
{
	FSlateFontInfo MakeFont(ACBJQMainMenuGameMode* GM, int32 Size, bool bTitle = false)
	{
		// Engine default Slate font (DroidSansFallback CJK) — the imported FontFace assets (HarmonyOS / HYZhengYuan)
		// render CJK as missing-glyph boxes when referenced directly via FSlateFontInfo(UObject*), so keep the
		// engine font for correct Chinese text (font assets kept under /Game/CBJQ/MainUI/Fonts as reference).
		return FCoreStyle::GetDefaultFontStyle(bTitle ? TEXT("Bold") : TEXT("Regular"), Size);
	}

	void DrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
	}

	void DrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color, float Scale = 1.f)
	{
		FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(900.f, (Font.Size + 16.f) * FMath::Max(1.f, Scale)), FSlateLayoutTransform(Pos)), FText::FromString(Text),
			Font, ESlateDrawEffect::None, Color);
	}

	FVector2D EstimateTextSize(const FString& Text, float FontSize)
	{
		float W = 0.f;
		for (int32 i = 0; i < Text.Len(); ++i)
		{
			W += (Text[i] > 127 ? 1.0f : 0.56f) * FontSize;
		}
		return FVector2D(W, FontSize * 1.35f);
	}

	void DrawCenteredText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, float CX, float Y, const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color)
	{
		const FVector2D TS = EstimateTextSize(Text, Font.Size);
		DrawText(Out, Layer, Geo, FVector2D(CX - TS.X * 0.5f, Y), Text, Font, Color);
	}

	void DrawImage(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, UTexture2D* Tex, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Tint = FLinearColor::White)
	{
		if (!Tex) return;
		FSlateImageBrush Brush(Tex, FVector2f(static_cast<float>(Size.X), static_cast<float>(Size.Y)), FSlateColor(Tint));
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), &Brush, ESlateDrawEffect::None, Tint);
	}

	void DrawSprite(ACBJQMainMenuGameMode* GM, FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const TCHAR* Name, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Tint = FLinearColor::White)
	{
		DrawImage(Out, Layer, Geo, GM->GetIcon(Name), Pos, Size, Tint);
	}

	const TCHAR* IconForAction(CBJQMain::EAction Action)
	{
		using CBJQMain::EAction;
		switch (Action)
		{
		case EAction::Mission: return TEXT("T_Main_IconList");
		case EAction::Role: return TEXT("T_Main_IconPeople");
		case EAction::Bag: return TEXT("T_Main_IconCube");
		case EAction::Handbook: return TEXT("T_Main_IconPhoto");
		case EAction::Shop: return TEXT("T_Main_IconDevice");
		case EAction::Gacha: return TEXT("T_Main_IconLadder");
		case EAction::NewTask: return TEXT("T_Main_IconSwap");
		default: return nullptr;
		}
	}

	bool IsLeftColumnAction(CBJQMain::EAction Action)
	{
		using CBJQMain::EAction;
		return Action == EAction::Mission || Action == EAction::Role || Action == EAction::Bag || Action == EAction::Handbook
			|| Action == EAction::Shop || Action == EAction::Gacha || Action == EAction::NewTask;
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
	const FLinearColor White(1.f, 1.f, 1.f, 1.f);
	const FLinearColor Dim(0.55f, 0.62f, 0.72f, 0.62f);

	// Smooth left-side shade for the function column (fades 220->430px, no hard seam, no full-screen fill:
	// the original lobby background picture + 3D board character are rendered behind the widget).
	DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(220.f * S, Size.Y), FLinearColor(0.02f, 0.03f, 0.05f, 0.42f));
	for (int32 i = 0; i < 14; ++i)
	{
		const float A0 = static_cast<float>(i) / 14.f;
		const float A1 = static_cast<float>(i + 1) / 14.f;
		const float X0 = (220.f + 210.f * A0) * S;
		const float X1 = (220.f + 210.f * A1) * S;
		const float Alpha = 0.42f * (1.f - (A0 + A1) * 0.5f);
		DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(X0, 0.f), FVector2D(X1 - X0 + 1.f, Size.Y), FLinearColor(0.02f, 0.03f, 0.05f, Alpha));
	}

	// --- Top player info bar (original plate / avatar frame / currency icons) ---
	const float TopH = 64.f * S;
	DrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(Size.X, TopH), FLinearColor(0.04f, 0.06f, 0.09f, 0.78f));
	DrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(0.f, TopH - 2.f), FVector2D(Size.X, 2.f), FLinearColor(0.45f, 0.72f, 0.95f, 0.55f));
	DrawSprite(GM, OutDrawElements, L + 2, AllottedGeometry, TEXT("T_Main_AvatarFrame"), FVector2D(8.f * S, 3.f * S), FVector2D(60.f * S, 58.f * S));
	if (UTexture2D* Av = GM->GetAvatarTexture())
	{
		DrawImage(OutDrawElements, L + 3, AllottedGeometry, Av, FVector2D(15.f * S, 10.f * S), FVector2D(44.f * S, 44.f * S));
	}
	DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(78.f * S, 6.f * S), TEXT("指挥官"), MakeFont(GM, FMath::RoundToInt(21.f * S), true), White);
	DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(78.f * S, 34.f * S), TEXT("Lv.60"), MakeFont(GM, FMath::RoundToInt(13.f * S)), FLinearColor(0.66f, 0.86f, 1.f, 0.95f));
	// Currency placeholders with original diamond icons.
	DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_Diamond"), FVector2D(512.f * S, 16.f * S), FVector2D(30.f * S, 30.f * S));
	DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(548.f * S, 20.f * S), TEXT("0"), MakeFont(GM, FMath::RoundToInt(16.f * S)), White);
	DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_DiamondSm"), FVector2D(650.f * S, 18.f * S), FVector2D(26.f * S, 26.f * S));
	DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(684.f * S, 20.f * S), TEXT("0"), MakeFont(GM, FMath::RoundToInt(16.f * S)), White);
	DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(800.f * S, 20.f * S), GM->GetVersionText(), MakeFont(GM, FMath::RoundToInt(14.f * S)), FLinearColor(0.70f, 0.78f, 0.88f, 0.92f));

	// --- Main screen buttons ---
	const bool bPanelOpen = GM->IsRolePanelOpen() || GM->IsSettingPanelOpen();
	for (const CBJQMain::FButtonHit& B : Lay.Buttons)
	{
		const bool bHover = !bPanelOpen && B.Box.IsInside(HoverLocal);
		const FVector2D P = B.Box.Min;
		const FVector2D Sz = B.Box.GetSize();
		using CBJQMain::EAction;
		if (IsLeftColumnAction(B.Action))
		{
			// Icon column: dark translucent plate + original icon + label; unavailable entries dimmed with yellow X corner mark.
			const bool bOpen = !IsNotOpenAction(B.Action);
			const float A = bHover ? 0.95f : (bOpen ? 0.82f : 0.55f);
			DrawBox(OutDrawElements, L + 2, AllottedGeometry, P, Sz, FLinearColor(0.03f, 0.05f, 0.08f, bHover ? 0.72f : 0.50f));
			if (bOpen || bHover) DrawBox(OutDrawElements, L + 3, AllottedGeometry, P, FVector2D(3.f * S, Sz.Y), FLinearColor(0.40f, 0.78f, 1.f, 0.95f));
			const TCHAR* IconName = IconForAction(B.Action);
			if (IconName)
			{
				DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, IconName, FVector2D(P.X + 12.f * S, P.Y + 6.f * S), FVector2D(34.f * S, 34.f * S), FLinearColor(1.f, 1.f, 1.f, A));
			}
			DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(P.X + 54.f * S, P.Y + 11.f * S), CBJQMain::ActionLabel(B.Action), MakeFont(GM, FMath::RoundToInt(18.f * S)), FLinearColor(0.95f, 0.98f, 1.f, bOpen ? 0.98f : 0.68f));
			if (!bOpen)
			{
				DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, TEXT("T_Main_NotOpen"), FVector2D(P.X + Sz.X - 22.f * S, P.Y + 5.f * S), FVector2D(16.f * S, 16.f * S), FLinearColor(1.f, 1.f, 1.f, 0.85f));
			}
		}
		else if (B.Action == EAction::Level)
		{
			// Original yellow battle button bar + title.
			const FLinearColor Tint = bHover ? FLinearColor(1.f, 1.f, 1.f, 1.f) : FLinearColor(0.94f, 0.94f, 0.94f, 1.f);
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, TEXT("T_Main_BattleBtn"), P, Sz, Tint);
			DrawCenteredText(OutDrawElements, L + 6, AllottedGeometry, P.X + Sz.X * 0.60f, P.Y + (Sz.Y - 40.f * S) * 0.5f, TEXT("作战"), MakeFont(GM, FMath::RoundToInt(36.f * S), true), White);
		}
		else if (B.Action == EAction::Dorm)
		{
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, TEXT("T_Main_BannerBlue"), P, Sz, FLinearColor(1.f, 1.f, 1.f, bHover ? 1.f : 0.9f));
			DrawCenteredText(OutDrawElements, L + 6, AllottedGeometry, P.X + Sz.X * 0.56f, P.Y + (Sz.Y - 26.f * S) * 0.5f, TEXT("宿舍"), MakeFont(GM, FMath::RoundToInt(24.f * S), true), White);
		}
		else
		{
			// Top-right utility buttons: original icon + small label.
			const float A = bHover ? 1.f : 0.82f;
			DrawBox(OutDrawElements, L + 2, AllottedGeometry, P, Sz, FLinearColor(0.03f, 0.05f, 0.08f, bHover ? 0.7f : 0.38f));
			const TCHAR* IconName = B.Action == EAction::Mail ? TEXT("T_Main_IconEnvelope") : (B.Action == EAction::Setting ? TEXT("T_Main_IconGear") : TEXT("T_Main_BarSpeaker"));
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, IconName, FVector2D(P.X + 6.f * S, P.Y + 4.f * S), FVector2D(28.f * S, Sz.Y - 8.f * S), FLinearColor(1.f, 1.f, 1.f, A));
			DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(P.X + 40.f * S, P.Y + 10.f * S), CBJQMain::ActionLabel(B.Action), MakeFont(GM, FMath::RoundToInt(15.f * S)), FLinearColor(0.94f, 0.97f, 1.f, A));
			if (IsNotOpenAction(B.Action))
			{
				DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, TEXT("T_Main_NotOpen"), FVector2D(P.X + Sz.X - 16.f * S, P.Y + 2.f * S), FVector2D(12.f * S, 12.f * S), FLinearColor(1.f, 1.f, 1.f, 0.85f));
			}
		}
	}

	// Board character name plate (no duplicate name: outfit name only shown when different from the unit name).
	if (const FCBJQUnitDef* U = FCBJQCharacterUnit::AllUnits().IsValidIndex(UnitIdx) ? &FCBJQCharacterUnit::AllUnits()[UnitIdx] : nullptr)
	{
		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		const int32 OIdx = GM->GetSelectedOutfitIndex();
		FString Tag = U->DisplayNameZh;
		if (Outfits.IsValidIndex(OIdx) && !FString(U->DisplayNameZh).Equals(Outfits[OIdx].NameZh, ESearchCase::IgnoreCase))
		{
			Tag = FString::Printf(TEXT("%s  ·  %s"), U->DisplayNameZh, Outfits[OIdx].NameZh);
		}
		const float PlateCX = Size.X * 0.66f;
		const float PlateY = Size.Y - 132.f * S;
		DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_PlateGrey"), FVector2D(PlateCX - 175.f * S, PlateY), FVector2D(350.f * S, 54.f * S), FLinearColor(1.f, 1.f, 1.f, 0.82f));
		DrawCenteredText(OutDrawElements, L + 5, AllottedGeometry, PlateCX, PlateY + 11.f * S, Tag, MakeFont(GM, FMath::RoundToInt(20.f * S), true), White);
		DrawCenteredText(OutDrawElements, L + 3, AllottedGeometry, Size.X * 0.50f, Size.Y - 34.f * S,
			TEXT("点击角色切换动作  ·  ←/→ 切换角色  ·  ↑/↓ 切换时装  ·  B 切换背景  ·  Esc 设置"), MakeFont(GM, FMath::RoundToInt(13.f * S)), FLinearColor(0.92f, 0.95f, 1.f, 0.88f));
	}

	// Unavailable-action toast on the original dark panel sprite.
	if (!GM->GetToastText().IsEmpty() && Now < GM->GetToastUntil())
	{
		const FString& T = GM->GetToastText();
		const FVector2D TS = EstimateTextSize(T, 18.f * S);
		const FVector2D Pos(Size.X * 0.5f - (TS.X + 70.f * S) * 0.5f, 92.f * S);
		DrawSprite(GM, OutDrawElements, L + 7, AllottedGeometry, TEXT("T_Main_PanelDark"), Pos, FVector2D(TS.X + 70.f * S, 58.f * S), FLinearColor(1.f, 1.f, 1.f, 0.96f));
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(Pos.X + 35.f * S, Pos.Y + 16.f * S), T, MakeFont(GM, FMath::RoundToInt(18.f * S)), White);
	}

	// --- Role / outfit panel ---
	if (GM->IsRolePanelOpen())
	{
		const FVector2D P = Lay.RolePanel.Min;
		const FVector2D Sz = Lay.RolePanel.GetSize();
		DrawBox(OutDrawElements, L + 6, AllottedGeometry, P, Sz, FLinearColor(0.035f, 0.05f, 0.075f, 0.97f));
		const FLinearColor BD(0.45f, 0.75f, 0.98f, 0.85f);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, P, FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, P, FVector2D(2.f, Sz.Y), BD);
		DrawBox(OutDrawElements, L + 7, AllottedGeometry, FVector2D(P.X + Sz.X - 2.f, P.Y), FVector2D(2.f, Sz.Y), BD);
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(60.f * S, 108.f * S), TEXT("角色 / 时装"), MakeFont(GM, FMath::RoundToInt(26.f * S), true), White);
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(230.f * S, 116.f * S), TEXT("10 角色 · 时装按归属"), MakeFont(GM, FMath::RoundToInt(14.f * S)), FLinearColor(0.65f, 0.78f, 0.92f, 0.9f));
		DrawSprite(GM, OutDrawElements, L + 8, AllottedGeometry, TEXT("T_Main_CloseBtn"), Lay.RolePanelClose.Min, Lay.RolePanelClose.GetSize(), Lay.RolePanelClose.IsInside(HoverLocal) ? White : FLinearColor(0.85f, 0.9f, 1.f, 0.9f));
		DrawCenteredText(OutDrawElements, L + 9, AllottedGeometry, Lay.RolePanelClose.Min.X + 18.f * S, Lay.RolePanelClose.Min.Y + 4.f * S, TEXT("×"), MakeFont(GM, FMath::RoundToInt(20.f * S)), White);

		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		for (const CBJQMain::FButtonHit& B : Lay.UnitCards)
		{
			const bool bSel = B.Index == UnitIdx;
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D CP = B.Box.Min;
			const FVector2D CS = B.Box.GetSize();
			DrawBox(OutDrawElements, L + 8, AllottedGeometry, CP, CS, bSel ? FLinearColor(0.08f, 0.20f, 0.34f, 0.97f) : (bHover ? FLinearColor(0.08f, 0.11f, 0.16f, 0.97f) : FLinearColor(0.055f, 0.07f, 0.10f, 0.95f)));
			const FLinearColor CardBD = bSel ? FLinearColor(0.55f, 0.88f, 1.f, 0.95f) : FLinearColor(0.28f, 0.40f, 0.54f, 0.7f);
			DrawBox(OutDrawElements, L + 9, AllottedGeometry, CP, FVector2D(CS.X, 2.f), CardBD);
			DrawBox(OutDrawElements, L + 9, AllottedGeometry, FVector2D(CP.X, CP.Y + CS.Y - 2.f), FVector2D(CS.X, 2.f), CardBD);
			if (UTexture2D* Port = GM->GetPortraitTexture(B.Index))
			{
				const float PS = 92.f * S;
				DrawImage(OutDrawElements, L + 10, AllottedGeometry, Port, FVector2D(CP.X + (CS.X - PS) * 0.5f, CP.Y + 8.f * S), FVector2D(PS, PS));
			}
			if (Units.IsValidIndex(B.Index))
			{
				DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 106.f * S, Units[B.Index].DisplayNameZh, MakeFont(GM, FMath::RoundToInt(15.f * S)), White);
				DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 128.f * S, Units[B.Index].UnitId, MakeFont(GM, FMath::RoundToInt(11.f * S)), FLinearColor(0.58f, 0.70f, 0.84f, 0.9f));
			}
		}

		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		if (Units.IsValidIndex(UnitIdx))
		{
			const FCBJQUnitDef& U = Units[UnitIdx];
			DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(60.f * S, 550.f * S), FString::Printf(TEXT("%s 的时装（%d 套）"), U.DisplayNameZh, U.OutfitCount), MakeFont(GM, FMath::RoundToInt(19.f * S), true), FLinearColor(0.85f, 0.93f, 1.f, 0.96f));
		}
		for (const CBJQMain::FButtonHit& B : Lay.OutfitRows)
		{
			if (!Outfits.IsValidIndex(B.Index)) continue;
			const bool bSel = B.Index == GM->GetSelectedOutfitIndex();
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D Op = B.Box.Min;
			const FVector2D Os = B.Box.GetSize();
			DrawBox(OutDrawElements, L + 8, AllottedGeometry, Op, Os, bSel ? FLinearColor(0.10f, 0.34f, 0.56f, 0.95f) : (bHover ? FLinearColor(0.10f, 0.14f, 0.20f, 0.95f) : FLinearColor(0.06f, 0.08f, 0.11f, 0.94f)));
			DrawBox(OutDrawElements, L + 9, AllottedGeometry, Op, FVector2D(Os.X, 2.f), bSel ? FLinearColor(0.75f, 0.93f, 1.f, 0.95f) : FLinearColor(0.32f, 0.45f, 0.58f, 0.7f));
			DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, Op.X + Os.X * 0.5f, Op.Y + 8.f * S, Outfits[B.Index].NameZh, MakeFont(GM, FMath::RoundToInt(16.f * S), bSel), White);
			DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, Op.X + Os.X * 0.5f, Op.Y + 36.f * S, Outfits[B.Index].SkinId, MakeFont(GM, FMath::RoundToInt(10.f * S)), FLinearColor(0.62f, 0.74f, 0.88f, 0.88f));
		}
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(60.f * S, 812.f * S), TEXT("点击角色卡切换看板角色（默认时装）· 点击时装立即应用到看板角色"), MakeFont(GM, FMath::RoundToInt(12.f * S)), FLinearColor(0.62f, 0.70f, 0.82f, 0.88f));
	}

	// --- Settings dialog ---
	if (GM->IsSettingPanelOpen())
	{
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.01f, 0.015f, 0.025f, 0.58f));
		const FVector2D P = Lay.SettingPanel.Min;
		const FVector2D Sz = Lay.SettingPanel.GetSize();
		DrawBox(OutDrawElements, L + 11, AllottedGeometry, P, Sz, FLinearColor(0.04f, 0.055f, 0.09f, 0.97f));
		const FLinearColor BD(0.45f, 0.75f, 0.98f, 0.9f);
		DrawBox(OutDrawElements, L + 12, AllottedGeometry, P, FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 12, AllottedGeometry, P, FVector2D(2.f, Sz.Y), BD);
		DrawBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(P.X + Sz.X - 2.f, P.Y), FVector2D(2.f, Sz.Y), BD);
		DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(P.X + 30.f, P.Y + 18.f), TEXT("设置"), MakeFont(GM, FMath::RoundToInt(26.f * S), true), White);
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_CloseBtn"), Lay.SettingClose.Min, Lay.SettingClose.GetSize(), Lay.SettingClose.IsInside(HoverLocal) ? White : FLinearColor(0.85f, 0.9f, 1.f, 0.9f));
		DrawCenteredText(OutDrawElements, L + 14, AllottedGeometry, Lay.SettingClose.Min.X + 18.f * S, Lay.SettingClose.Min.Y + 4.f * S, TEXT("×"), MakeFont(GM, FMath::RoundToInt(20.f * S)), White);
		DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(P.X + 30.f, P.Y + 78.f), TEXT("尘白禁区 离线复刻版 · 本地单机"), MakeFont(GM, FMath::RoundToInt(15.f * S)), FLinearColor(0.84f, 0.90f, 0.97f, 1.f));
		DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(P.X + 30.f, P.Y + 110.f), TEXT("返回登录：回到 L_Login 启动页；退出游戏：关闭程序"), MakeFont(GM, FMath::RoundToInt(13.f * S)), FLinearColor(0.62f, 0.70f, 0.82f, 0.9f));
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_BannerBlue"), Lay.DialogBack.Min, Lay.DialogBack.GetSize(), Lay.DialogBack.IsInside(HoverLocal) ? White : FLinearColor(0.9f, 0.9f, 0.9f, 1.f));
		DrawCenteredText(OutDrawElements, L + 15, AllottedGeometry, Lay.DialogBack.Min.X + Lay.DialogBack.GetSize().X * 0.56f, Lay.DialogBack.Min.Y + 18.f * S, TEXT("返回登录"), MakeFont(GM, FMath::RoundToInt(21.f * S), true), White);
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_BannerPurple"), Lay.DialogQuit.Min, Lay.DialogQuit.GetSize(), Lay.DialogQuit.IsInside(HoverLocal) ? White : FLinearColor(0.9f, 0.9f, 0.9f, 1.f));
		DrawCenteredText(OutDrawElements, L + 15, AllottedGeometry, Lay.DialogQuit.Min.X + Lay.DialogQuit.GetSize().X * 0.56f, Lay.DialogQuit.Min.Y + 18.f * S, TEXT("退出游戏"), MakeFont(GM, FMath::RoundToInt(21.f * S), true), White);
	}
	return L + 16;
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
	if (Key == EKeys::B) { GM->CycleBackground(1); InvalidateLayoutAndVolatility(); return FReply::Handled(); }
	return FReply::Unhandled();
}
