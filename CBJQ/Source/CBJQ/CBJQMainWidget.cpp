#include "CBJQMainWidget.h"
#include "CBJQMainMenuGameMode.h"
#include "CBJQMainMenu.h"
#include "CBJQCharacterUnit.h"
#include "Styling/CoreStyle.h"
#include "Brushes/SlateImageBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/Texture2D.h"
#include "Rendering/DrawElements.h"
#include "Engine/World.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Fonts/SlateFontInfo.h"
#include "Fonts/CompositeFont.h"
#include "Misc/Paths.h"

namespace
{
	// Original TTFs copied to Content/CBJQ/Fonts (HarmonyOS Sans SC Medium for body, HYZhengYuan-55W for titles).
	// Loaded as loose files through FCompositeFont (the imported FontFace assets render CJK as tofu via FSlateFontInfo).
	TSharedPtr<FCompositeFont> GMainBodyFont;
	TSharedPtr<FCompositeFont> GMainTitleFont;

	TSharedPtr<FCompositeFont> LoadLooseFont(const TCHAR* FileName)
	{
		const FString File = FPaths::ProjectContentDir() / TEXT("CBJQ/Fonts") / FileName;
		if (!FPaths::FileExists(File)) return nullptr;
		TSharedRef<FCompositeFont> CF = MakeShared<FCompositeFont>();
		CF->DefaultTypeface.Fonts.Add(FTypefaceEntry(FName(TEXT("Regular")), File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad));
		return CF;
	}

	FSlateFontInfo MakeFont(int32 Size, bool bTitle = false)
	{
		TSharedPtr<FCompositeFont>& Slot = bTitle ? GMainTitleFont : GMainBodyFont;
		if (!Slot.IsValid())
		{
			Slot = LoadLooseFont(bTitle ? TEXT("HYZHENGYUAN-55W.ttf") : TEXT("HarmonyOS_Sans_SC_Medium.ttf"));
		}
		if (Slot.IsValid()) return FSlateFontInfo(Slot, static_cast<float>(Size), FName(TEXT("Regular")));
		return FCoreStyle::GetDefaultFontStyle(bTitle ? TEXT("Bold") : TEXT("Regular"), Size);
	}

	void DrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
	}

	void DrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(900.f, Font.Size + 16.f), FSlateLayoutTransform(Pos)), FText::FromString(Text),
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

	/** Rounded (pill/circle) box via FSlateRoundedBoxBrush; radius = half the size gives a circle. */
	void DrawRoundBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, float Radius, const FLinearColor& Fill, const FLinearColor& Outline, float OutlineW = 0.f)
	{
		FSlateRoundedBoxBrush Brush(FLinearColor::White, Radius, Outline, OutlineW);
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), &Brush, ESlateDrawEffect::None, Fill);
	}

	// Red badge: round dot with a thin white rim + tiny top-left highlight (original style, not a square).
	void DrawRedDot(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Center, float R)
	{
		DrawRoundBox(Out, Layer, Geo, FVector2D(Center.X - R, Center.Y - R), FVector2D(R * 2.f, R * 2.f), R, FLinearColor(0.96f, 0.17f, 0.16f, 1.f), FLinearColor(1.f, 0.94f, 0.92f, 0.95f), 1.2f);
		DrawRoundBox(Out, Layer + 1, Geo, FVector2D(Center.X - R * 0.45f, Center.Y - R * 0.55f), FVector2D(R * 0.7f, R * 0.55f), R * 0.3f, FLinearColor(1.f, 0.85f, 0.82f, 0.55f), FLinearColor::Transparent, 0.f);
	}

	// Dark translucent "metallic" plate used across the v3 UI (reference style: dark slanted plates, thin bright border).
	void DrawPlate(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, float Alpha = 0.72f, const FLinearColor& Border = FLinearColor(0.45f, 0.62f, 0.80f, 0.55f))
	{
		DrawBox(Out, Layer, Geo, Pos, Size, FLinearColor(0.035f, 0.05f, 0.075f, Alpha));
		DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(Size.X, 1.f), Border);
		DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X, Pos.Y + Size.Y - 1.f), FVector2D(Size.X, 1.f), Border);
		DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(2.f, Size.Y), Border);
		DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X + Size.X - 2.f, Pos.Y), FVector2D(2.f, Size.Y), Border);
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

	// Smooth left-side shade (fades 230->470px, no hard seam, no full-screen fill: the original lobby
	// background picture and the 3D board character render behind the widget).
	DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(230.f * S, Size.Y), FLinearColor(0.02f, 0.03f, 0.05f, 0.40f));
	for (int32 i = 0; i < 14; ++i)
	{
		const float A0 = static_cast<float>(i) / 14.f;
		const float A1 = static_cast<float>(i + 1) / 14.f;
		const float X0 = (230.f + 240.f * A0) * S;
		const float X1 = (230.f + 240.f * A1) * S;
		const float Alpha = 0.40f * (1.f - (A0 + A1) * 0.5f);
		DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(X0, 0.f), FVector2D(X1 - X0 + 1.f, Size.Y), FLinearColor(0.02f, 0.03f, 0.05f, Alpha));
	}

	// ================= Top player bar (original 1920x1080 design; sprite gui_main05_bg002_01) =================
	const float TopH = 98.f * S;
	DrawSprite(GM, OutDrawElements, L + 1, AllottedGeometry, TEXT("gui_main05_bg002_01"), FVector2D(0.f, 0.f), FVector2D(Size.X, TopH), FLinearColor(1.f, 1.f, 1.f, 0.96f));
	DrawBox(OutDrawElements, L + 2, AllottedGeometry, FVector2D(0.f, TopH - 2.f), FVector2D(Size.X, 2.f), FLinearColor(0.45f, 0.72f, 0.95f, 0.35f));
	// Avatar frame + portrait (PlayerInfo at 3,0)
	DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_AvatarFrame"), FVector2D(10.f * S, 8.f * S), FVector2D(84.f * S, 82.f * S));
	if (UTexture2D* Av = GM->GetAvatarTexture())
	{
		DrawImage(OutDrawElements, L + 4, AllottedGeometry, Av, FVector2D(21.f * S, 17.f * S), FVector2D(62.f * S, 62.f * S));
	}
	DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(106.f * S, 10.f * S), TEXT("指挥官"), MakeFont(FMath::RoundToInt(27.f * S), true), White);
	DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(106.f * S, 48.f * S), TEXT("等级 60"), MakeFont(FMath::RoundToInt(16.f * S)), FLinearColor(0.80f, 0.90f, 1.f, 0.95f));
	DrawBox(OutDrawElements, L + 4, AllottedGeometry, FVector2D(190.f * S, 55.f * S), FVector2D(180.f * S, 8.f * S), FLinearColor(0.02f, 0.03f, 0.05f, 0.85f));
	DrawBox(OutDrawElements, L + 5, AllottedGeometry, FVector2D(191.f * S, 56.f * S), FVector2D(112.f * S, 6.f * S), FLinearColor(0.55f, 0.88f, 1.f, 0.95f));

	// Resource chips: [icon][value][+] (original top-centre row).
	{
		struct FChip { const TCHAR* Icon; const TCHAR* Value; float X; };
		const FChip Chips[] = {
			{ TEXT("T_Main_EmblemBlue"), TEXT("120/240"), 760.f },
			{ TEXT("T_Main_Diamond"), TEXT("483200"), 950.f },
			{ TEXT("T_Main_EmblemRed"), TEXT("10110"), 1140.f },
			{ TEXT("T_Main_Cube"), TEXT("0"), 1330.f },
		};
		for (const FChip& C : Chips)
		{
			const FVector2D CP(C.X * S, 26.f * S);
			const FVector2D CS(180.f * S, 46.f * S);
			DrawPlate(OutDrawElements, L + 3, AllottedGeometry, CP, CS, 0.68f);
			DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, C.Icon, FVector2D(CP.X + 10.f * S, CP.Y + 7.f * S), FVector2D(32.f * S, 32.f * S));
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(CP.X + 48.f * S, CP.Y + 11.f * S), C.Value, MakeFont(FMath::RoundToInt(19.f * S)), White);
			DrawRoundBox(OutDrawElements, L + 5, AllottedGeometry, FVector2D(CP.X + CS.X - 34.f * S, CP.Y + 9.f * S), FVector2D(28.f * S, 28.f * S), 14.f * S,
				FLinearColor(0.08f, 0.17f, 0.28f, 0.95f), FLinearColor(0.50f, 0.78f, 1.f, 0.65f), 1.2f);
			DrawCenteredText(OutDrawElements, L + 6, AllottedGeometry, CP.X + CS.X - 20.f * S, CP.Y + 10.f * S, TEXT("+"), MakeFont(FMath::RoundToInt(20.f * S), true), White);
		}
	}

	// ================= Main screen buttons (original umg_main layout) =================
	const bool bPanelOpen = GM->IsRolePanelOpen() || GM->IsSettingPanelOpen();
	for (const CBJQMain::FButtonHit& B : Lay.Buttons)
	{
		const bool bHover = !bPanelOpen && B.Box.IsInside(HoverLocal);
		const FVector2D P = B.Box.Min;
		const FVector2D Sz = B.Box.GetSize();
		using CBJQMain::EAction;
		if (B.Action == EAction::Setting)
		{
			// original gear button: gui_main05_bg003_01 plate + gui_main05_icon001_01 gear (110x110)
			DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("gui_main05_bg003_01"), P, Sz, FLinearColor(1.f, 1.f, 1.f, bHover ? 1.f : 0.9f));
			DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, TEXT("gui_main05_icon001_01"), FVector2D(P.X - 2.f * S, P.Y - 6.f * S), FVector2D(84.f * S, 84.f * S), FLinearColor(1.f, 1.f, 1.f, bHover ? 1.f : 0.92f));
			DrawRedDot(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + Sz.X - 8.f * S, P.Y + 8.f * S), 5.f * S);
		}
		else if (B.Action == EAction::Notice || B.Action == EAction::Mail)
		{
			const float A = bHover ? 1.f : 0.88f;
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, P, Sz, 8.f * S, FLinearColor(0.04f, 0.07f, 0.11f, bHover ? 0.82f : 0.55f),
				FLinearColor(0.48f, 0.72f, 0.98f, bHover ? 0.85f : 0.35f), 1.2f);
			const TCHAR* IconName = B.Action == EAction::Mail ? TEXT("gui_main09_icon001_06") : TEXT("T_Main_BarSpeaker");
			DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, IconName, FVector2D(P.X + Sz.X * 0.5f - 34.f * S, P.Y + 8.f * S), FVector2D(68.f * S, 64.f * S), FLinearColor(1.f, 1.f, 1.f, A));
			DrawCenteredText(OutDrawElements, L + 5, AllottedGeometry, P.X + Sz.X * 0.5f, P.Y + Sz.Y - 24.f * S, CBJQMain::ActionLabel(B.Action), MakeFont(FMath::RoundToInt(15.f * S)), FLinearColor(0.94f, 0.97f, 1.f, A));
			DrawRedDot(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + Sz.X - 16.f * S, P.Y + 14.f * S), 5.f * S);
		}
		else if (B.Action == EAction::NewTask)
		{
			// activity banner (BtnActivityNew): gui_main09_btn001_13 + mask + 活动 / 可领取
			DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("gui_main09_btn001_13"), P, Sz, FLinearColor(1.f, 1.f, 1.f, bHover ? 1.f : 0.94f));
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(P.X + 130.f * S, P.Y + 20.f * S), TEXT("活动"), MakeFont(FMath::RoundToInt(28.f * S), true), White);
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(P.X + 228.f * S, P.Y + 30.f * S), TEXT("可领取 · 未开放"), MakeFont(FMath::RoundToInt(15.f * S)), FLinearColor(1.f, 0.90f, 0.55f, 0.95f));
			DrawSprite(GM, OutDrawElements, L + 6, AllottedGeometry, TEXT("T_Main_NotOpen"), FVector2D(P.X + Sz.X - 30.f * S, P.Y + 10.f * S), FVector2D(20.f * S, 20.f * S), FLinearColor(1.f, 1.f, 1.f, 0.9f));
		}
		else if (B.Action == EAction::Mission)
		{
			// task strip (PanelMission): dark plate + 任务 tag + text
			DrawPlate(OutDrawElements, L + 3, AllottedGeometry, P, Sz, bHover ? 0.85f : 0.72f, FLinearColor(0.50f, 0.74f, 0.96f, bHover ? 0.85f : 0.45f));
			DrawBox(OutDrawElements, L + 4, AllottedGeometry, FVector2D(P.X, P.Y + 22.f * S), FVector2D(96.f * S, Sz.Y - 44.f * S), FLinearColor(0.62f, 0.82f, 0.98f, 0.92f));
			DrawCenteredText(OutDrawElements, L + 5, AllottedGeometry, P.X + 48.f * S, P.Y + 33.f * S, TEXT("任务"), MakeFont(FMath::RoundToInt(25.f * S), true), FLinearColor(0.03f, 0.07f, 0.13f, 1.f));
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(P.X + 116.f * S, P.Y + 34.f * S), TEXT("拥有等级80的队员6位"), MakeFont(FMath::RoundToInt(20.f * S)), White);
			DrawSprite(GM, OutDrawElements, L + 6, AllottedGeometry, TEXT("T_Main_NotOpen"), FVector2D(P.X + Sz.X - 26.f * S, P.Y + Sz.Y - 24.f * S), FVector2D(15.f * S, 15.f * S), FLinearColor(1.f, 1.f, 1.f, 0.8f));
		}
		else if (B.Action == EAction::Level)
		{
			// battle panel (PanelFight): gui_main09_btn001_08 bg + 战斗 42 + 目前进度 100% + chapter
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, TEXT("gui_main09_btn001_08"), P, Sz, FLinearColor(1.f, 1.f, 1.f, bHover ? 1.f : 0.94f));
			const FSlateFontInfo TitleFont = MakeFont(FMath::RoundToInt(46.f * S), true);
			DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + 32.f * S, P.Y + 46.f * S), TEXT("战斗"), TitleFont, FLinearColor(0.f, 0.f, 0.f, 0.6f));
			DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + 30.f * S, P.Y + 43.f * S), TEXT("战斗"), TitleFont, White);
			DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + 152.f * S, P.Y + 46.f * S), TEXT("普通"), MakeFont(FMath::RoundToInt(20.f * S), true), FLinearColor(1.f, 0.90f, 0.58f, 0.95f));
			DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + 330.f * S, P.Y + 16.f * S), TEXT("目前进度"), MakeFont(FMath::RoundToInt(15.f * S)), FLinearColor(0.86f, 0.92f, 1.f, 0.95f));
			DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + 330.f * S, P.Y + 38.f * S), TEXT("100%"), MakeFont(FMath::RoundToInt(24.f * S), true), FLinearColor(0.75f, 0.95f, 1.f, 1.f));
			DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + 26.f * S, P.Y + 106.f * S), TEXT("第十四章 夙圆心行 · 进程 8/8"), MakeFont(FMath::RoundToInt(16.f * S)), FLinearColor(0.92f, 0.96f, 1.f, 0.95f));
			if (bHover)
			{
				DrawBox(OutDrawElements, L + 3, AllottedGeometry, P, FVector2D(Sz.X, 2.f), FLinearColor(1.f, 0.95f, 0.75f, 0.85f));
				DrawBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), FLinearColor(1.f, 0.95f, 0.75f, 0.85f));
			}
		}
		else if (B.Action == EAction::Gacha)
		{
			// welfare banner (BtnGacha 1345,580,512,128)
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, P, Sz, 10.f * S, bHover ? FLinearColor(0.10f, 0.18f, 0.30f, 0.92f) : FLinearColor(0.04f, 0.09f, 0.16f, 0.86f),
				FLinearColor(0.55f, 0.78f, 1.f, 0.55f), 1.2f);
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(P.X + 34.f * S, P.Y + 38.f * S), TEXT("福利"), MakeFont(FMath::RoundToInt(36.f * S), true), White);
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(P.X + 150.f * S, P.Y + 52.f * S), TEXT("活动 · 未开放"), MakeFont(FMath::RoundToInt(18.f * S)), FLinearColor(0.70f, 0.82f, 0.95f, 0.9f));
			DrawSprite(GM, OutDrawElements, L + 6, AllottedGeometry, TEXT("T_Main_NotOpen"), FVector2D(P.X + Sz.X - 34.f * S, P.Y + 16.f * S), FVector2D(20.f * S, 20.f * S), FLinearColor(1.f, 1.f, 1.f, 0.85f));
		}
		else if (B.Action == EAction::Dorm || B.Action == EAction::Role)
		{
			// base / role buttons (1411,736) / (1651,736)
			const bool bOpen = true;
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, P, Sz, 8.f * S, bHover ? FLinearColor(0.09f, 0.20f, 0.33f, 0.94f) : FLinearColor(0.04f, 0.09f, 0.16f, 0.84f),
				FLinearColor(0.50f, 0.76f, 1.f, bHover ? 0.9f : 0.45f), 1.2f);
			if (bHover || bOpen) DrawBox(OutDrawElements, L + 4, AllottedGeometry, P, FVector2D(5.f * S, Sz.Y), FLinearColor(0.35f, 0.78f, 1.f, 0.95f));
			DrawCenteredText(OutDrawElements, L + 5, AllottedGeometry, P.X + Sz.X * 0.56f, P.Y + 22.f * S, CBJQMain::ActionLabel(B.Action), MakeFont(FMath::RoundToInt(26.f * S), true), White);
		}
		else
		{
			// bottom row (编队/图鉴/背包/商店 1263/1461/1656,983,200,65)
			const bool bOpen = !IsNotOpenAction(B.Action);
			const float A = bHover ? 1.f : (bOpen ? 0.92f : 0.62f);
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, P, Sz, 8.f * S, bHover ? FLinearColor(0.08f, 0.17f, 0.28f, 0.9f) : FLinearColor(0.04f, 0.07f, 0.11f, 0.72f),
				FLinearColor(0.48f, 0.72f, 0.98f, bHover ? 0.85f : 0.38f), 1.2f);
			const TCHAR* IconName = IconForAction(B.Action);
			if (IconName) DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, IconName, FVector2D(P.X + 18.f * S, P.Y + 15.f * S), FVector2D(34.f * S, 34.f * S), FLinearColor(1.f, 1.f, 1.f, A));
			DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(P.X + 66.f * S, P.Y + 17.f * S), CBJQMain::ActionLabel(B.Action), MakeFont(FMath::RoundToInt(25.f * S), true), FLinearColor(0.96f, 0.98f, 1.f, A));
			if (!bOpen) DrawSprite(GM, OutDrawElements, L + 6, AllottedGeometry, TEXT("T_Main_NotOpen"), FVector2D(P.X + Sz.X - 24.f * S, P.Y + 5.f * S), FVector2D(15.f * S, 15.f * S), FLinearColor(1.f, 1.f, 1.f, 0.85f));
		}
	}

	// ================= Board character name plate at the feet + small translucent bottom hint =================
	if (const FCBJQUnitDef* U = FCBJQCharacterUnit::AllUnits().IsValidIndex(UnitIdx) ? &FCBJQCharacterUnit::AllUnits()[UnitIdx] : nullptr)
	{
		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		const int32 OIdx = GM->GetSelectedOutfitIndex();
		FString Tag = U->DisplayNameZh;
		if (Outfits.IsValidIndex(OIdx) && !FString(U->DisplayNameZh).Equals(Outfits[OIdx].NameZh, ESearchCase::IgnoreCase))
		{
			Tag = FString::Printf(TEXT("%s  ·  %s"), U->DisplayNameZh, Outfits[OIdx].NameZh);
		}
		if (!GM->IsRolePanelOpen() && !GM->IsSettingPanelOpen())
		{
			const float PlateCX = Size.X * 0.64f;
			const float PlateW = 300.f * S;
			const float PlateH = 46.f * S;
			const float PlateY = Size.Y - 134.f * S; // above the bottom button row (RightDown0)
			DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_PlateGrey"), FVector2D(PlateCX - PlateW * 0.5f, PlateY), FVector2D(PlateW, PlateH), FLinearColor(1.f, 1.f, 1.f, 0.86f));
			DrawCenteredText(OutDrawElements, L + 5, AllottedGeometry, PlateCX, PlateY + 9.f * S, Tag, MakeFont(FMath::RoundToInt(19.f * S), true), White);
		}
		// Bottom-left small translucent control hint, lifted off the screen edge with a comfortable margin.
		DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(26.f * S, Size.Y - 52.f * S),
			TEXT("点击角色切换动作  ←/→ 换角色  ↑/↓ 换时装  B 换背景  Esc 设置"), MakeFont(FMath::RoundToInt(13.f * S)), FLinearColor(0.90f, 0.94f, 1.f, 0.44f));
	}

	// Unavailable-action toast on the original dark panel sprite.
	if (!GM->GetToastText().IsEmpty() && Now < GM->GetToastUntil())
	{
		const FString& T = GM->GetToastText();
		const FVector2D TS = EstimateTextSize(T, 18.f * S);
		const FVector2D Pos(Size.X * 0.5f - (TS.X + 70.f * S) * 0.5f, 96.f * S);
		DrawSprite(GM, OutDrawElements, L + 9, AllottedGeometry, TEXT("T_Main_PanelDark"), Pos, FVector2D(TS.X + 70.f * S, 58.f * S), FLinearColor(1.f, 1.f, 1.f, 0.96f));
		DrawText(OutDrawElements, L + 10, AllottedGeometry, FVector2D(Pos.X + 35.f * S, Pos.Y + 16.f * S), T, MakeFont(FMath::RoundToInt(18.f * S), true), White);
	}

	// ================= Role / outfit panel (original card frame, header plate, close sprite, level bar) =================
	if (GM->IsRolePanelOpen())
	{
		const FVector2D P = Lay.RolePanel.Min;
		const FVector2D Sz = Lay.RolePanel.GetSize();
		DrawBox(OutDrawElements, L + 6, AllottedGeometry, P, Sz, FLinearColor(0.025f, 0.04f, 0.065f, 0.97f));
		DrawBox(OutDrawElements, L + 6, AllottedGeometry, FVector2D(P.X + Sz.X - 140.f * S, P.Y), FVector2D(140.f * S, Sz.Y), FLinearColor(0.05f, 0.10f, 0.17f, 0.35f));
		DrawPlate(OutDrawElements, L + 7, AllottedGeometry, P, Sz, 0.0f, FLinearColor(0.42f, 0.68f, 0.95f, 0.8f));
		// Header plate
		DrawSprite(GM, OutDrawElements, L + 8, AllottedGeometry, TEXT("T_Main_PlateGrey"), FVector2D(P.X - 6.f * S, P.Y - 6.f * S), FVector2D(360.f * S, 56.f * S), FLinearColor(1.f, 1.f, 1.f, 0.92f));
		DrawText(OutDrawElements, L + 9, AllottedGeometry, FVector2D(P.X + 20.f * S, P.Y + 6.f * S), TEXT("角色 / 时装"), MakeFont(FMath::RoundToInt(27.f * S), true), White);
		DrawText(OutDrawElements, L + 9, AllottedGeometry, FVector2D(P.X + 222.f * S, P.Y + 14.f * S), TEXT("10 角色 · 时装按归属"), MakeFont(FMath::RoundToInt(13.f * S)), FLinearColor(0.66f, 0.80f, 0.94f, 0.9f));
		DrawSprite(GM, OutDrawElements, L + 8, AllottedGeometry, TEXT("T_Main_CloseBtn"), Lay.RolePanelClose.Min, Lay.RolePanelClose.GetSize(), Lay.RolePanelClose.IsInside(HoverLocal) ? White : FLinearColor(0.85f, 0.9f, 1.f, 0.92f));
		DrawCenteredText(OutDrawElements, L + 9, AllottedGeometry, Lay.RolePanelClose.Min.X + 18.f * S, Lay.RolePanelClose.Min.Y + 4.f * S, TEXT("×"), MakeFont(FMath::RoundToInt(20.f * S), true), White);

		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		for (const CBJQMain::FButtonHit& B : Lay.UnitCards)
		{
			const bool bSel = B.Index == UnitIdx;
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D CP = B.Box.Min;
			const FVector2D CS = B.Box.GetSize();
			DrawBox(OutDrawElements, L + 8, AllottedGeometry, CP, CS, bSel ? FLinearColor(0.07f, 0.19f, 0.33f, 0.96f) : (bHover ? FLinearColor(0.08f, 0.11f, 0.16f, 0.96f) : FLinearColor(0.05f, 0.065f, 0.095f, 0.94f)));
			// Top accent bar (rarity color by unit index) + bottom bar
			const FLinearColor Rarity = (B.Index % 3 == 0) ? FLinearColor(0.95f, 0.72f, 0.35f, 0.95f) : ((B.Index % 3 == 1) ? FLinearColor(0.72f, 0.48f, 0.95f, 0.95f) : FLinearColor(0.42f, 0.70f, 0.98f, 0.95f));
			DrawBox(OutDrawElements, L + 9, AllottedGeometry, CP, FVector2D(CS.X, 3.f * S), Rarity);
			if (UTexture2D* Port = GM->GetPortraitTexture(B.Index))
			{
				const float PS = 86.f * S;
				DrawImage(OutDrawElements, L + 10, AllottedGeometry, Port, FVector2D(CP.X + (CS.X - PS) * 0.5f, CP.Y + 8.f * S), FVector2D(PS, PS));
			}
			if (bSel)
			{
				DrawSprite(GM, OutDrawElements, L + 11, AllottedGeometry, TEXT("T_Main_CardFrame"), CP, CS, FLinearColor(0.75f, 0.93f, 1.f, 0.95f));
			}
			if (Units.IsValidIndex(B.Index))
			{
				DrawCenteredText(OutDrawElements, L + 12, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 100.f * S, Units[B.Index].DisplayNameZh, MakeFont(FMath::RoundToInt(15.f * S), true), White);
				DrawText(OutDrawElements, L + 12, AllottedGeometry, FVector2D(CP.X + 12.f * S, CP.Y + 123.f * S), TEXT("Lv.80"), MakeFont(FMath::RoundToInt(10.f * S)), FLinearColor(0.78f, 0.88f, 0.98f, 0.9f));
				// attribute bar (reference card style: thin colored bar bottom-right)
				DrawBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(CP.X + 52.f * S, CP.Y + 128.f * S), FVector2D(CS.X - 64.f * S, 5.f * S), FLinearColor(0.06f, 0.09f, 0.13f, 0.9f));
				DrawBox(OutDrawElements, L + 13, AllottedGeometry, FVector2D(CP.X + 52.f * S, CP.Y + 128.f * S), FVector2D((CS.X - 64.f * S) * 0.72f, 5.f * S), Rarity);
			}
		}

		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		if (Units.IsValidIndex(UnitIdx))
		{
			const FCBJQUnitDef& U = Units[UnitIdx];
			DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(80.f * S, 640.f * S), FString::Printf(TEXT("%s 的时装（%d 套）"), U.DisplayNameZh, U.OutfitCount), MakeFont(FMath::RoundToInt(20.f * S), true), FLinearColor(0.86f, 0.94f, 1.f, 0.96f));
			DrawBox(OutDrawElements, L + 8, AllottedGeometry, FVector2D(80.f * S, 672.f * S), FVector2D(760.f * S, 1.f), FLinearColor(0.35f, 0.55f, 0.78f, 0.5f));
		}
		for (const CBJQMain::FButtonHit& B : Lay.OutfitRows)
		{
			if (!Outfits.IsValidIndex(B.Index)) continue;
			const bool bSel = B.Index == GM->GetSelectedOutfitIndex();
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D Op = B.Box.Min;
			const FVector2D Os = B.Box.GetSize();
			if (bSel)
			{
				DrawSprite(GM, OutDrawElements, L + 8, AllottedGeometry, TEXT("T_Main_BannerBlue"), Op, Os, FLinearColor(1.f, 1.f, 1.f, 0.95f));
			}
			else
			{
				DrawBox(OutDrawElements, L + 8, AllottedGeometry, Op, Os, bHover ? FLinearColor(0.10f, 0.15f, 0.22f, 0.95f) : FLinearColor(0.05f, 0.07f, 0.10f, 0.94f));
				DrawBox(OutDrawElements, L + 9, AllottedGeometry, Op, FVector2D(Os.X, 1.f), FLinearColor(0.32f, 0.46f, 0.60f, 0.75f));
				DrawBox(OutDrawElements, L + 9, AllottedGeometry, FVector2D(Op.X, Op.Y + Os.Y - 1.f), FVector2D(Os.X, 1.f), FLinearColor(0.32f, 0.46f, 0.60f, 0.75f));
			}
			const float TCX = Op.X + Os.X * (bSel ? 0.62f : 0.50f);
			if (bSel) DrawCenteredText(OutDrawElements, L + 10, AllottedGeometry, TCX + 1.f * S, Op.Y + 9.f * S, Outfits[B.Index].NameZh, MakeFont(FMath::RoundToInt(16.f * S), true), FLinearColor(0.f, 0.f, 0.f, 0.55f));
			DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, TCX, Op.Y + 8.f * S, Outfits[B.Index].NameZh, MakeFont(FMath::RoundToInt(16.f * S), bSel || bHover), White);
			DrawCenteredText(OutDrawElements, L + 11, AllottedGeometry, TCX, Op.Y + 36.f * S, Outfits[B.Index].SkinId, MakeFont(FMath::RoundToInt(10.f * S)), FLinearColor(0.70f, 0.82f, 0.95f, 0.88f));
		}
		DrawText(OutDrawElements, L + 8, AllottedGeometry, FVector2D(80.f * S, 900.f * S), TEXT("点击角色卡切换看板角色（默认时装）· 点击时装立即应用到看板角色"), MakeFont(FMath::RoundToInt(12.f * S)), FLinearColor(0.62f, 0.72f, 0.84f, 0.85f));
	}

	// ================= Settings dialog (same reference style) =================
	if (GM->IsSettingPanelOpen())
	{
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.01f, 0.015f, 0.025f, 0.60f));
		const FVector2D P = Lay.SettingPanel.Min;
		const FVector2D Sz = Lay.SettingPanel.GetSize();
		DrawBox(OutDrawElements, L + 11, AllottedGeometry, P, Sz, FLinearColor(0.025f, 0.04f, 0.065f, 0.96f));
		DrawPlate(OutDrawElements, L + 12, AllottedGeometry, P, Sz, 0.0f, FLinearColor(0.42f, 0.68f, 0.95f, 0.85f));
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_PlateGrey"), FVector2D(P.X - 6.f * S, P.Y - 6.f * S), FVector2D(240.f * S, 54.f * S), FLinearColor(1.f, 1.f, 1.f, 0.92f));
		DrawText(OutDrawElements, L + 14, AllottedGeometry, FVector2D(P.X + 26.f * S, P.Y + 4.f * S), TEXT("设置"), MakeFont(FMath::RoundToInt(28.f * S), true), White);
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_CloseBtn"), Lay.SettingClose.Min, Lay.SettingClose.GetSize(), Lay.SettingClose.IsInside(HoverLocal) ? White : FLinearColor(0.85f, 0.9f, 1.f, 0.92f));
		DrawCenteredText(OutDrawElements, L + 14, AllottedGeometry, Lay.SettingClose.Min.X + 18.f * S, Lay.SettingClose.Min.Y + 4.f * S, TEXT("×"), MakeFont(FMath::RoundToInt(20.f * S), true), White);
		DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(P.X + 30.f * S, P.Y + 76.f * S), TEXT("尘白禁区 离线复刻版 · 本地单机"), MakeFont(FMath::RoundToInt(15.f * S)), FLinearColor(0.84f, 0.90f, 0.97f, 1.f));
		DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(P.X + 30.f * S, P.Y + 108.f * S), TEXT("返回登录：回到 L_Login 启动页；退出游戏：关闭程序"), MakeFont(FMath::RoundToInt(13.f * S)), FLinearColor(0.64f, 0.72f, 0.84f, 0.9f));
		DrawBox(OutDrawElements, L + 13, AllottedGeometry, FVector2D(P.X + 30.f * S, P.Y + 142.f * S), FVector2D(Sz.X - 60.f * S, 1.f), FLinearColor(0.35f, 0.55f, 0.78f, 0.5f));
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_BannerBlue"), Lay.DialogBack.Min, Lay.DialogBack.GetSize(), Lay.DialogBack.IsInside(HoverLocal) ? White : FLinearColor(0.92f, 0.92f, 0.92f, 1.f));
		DrawCenteredText(OutDrawElements, L + 14, AllottedGeometry, Lay.DialogBack.Min.X + Lay.DialogBack.GetSize().X * 0.63f + 1.f * S, Lay.DialogBack.Min.Y + 17.f * S, TEXT("返回登录"), MakeFont(FMath::RoundToInt(22.f * S), true), FLinearColor(0.f, 0.f, 0.f, 0.55f));
		DrawCenteredText(OutDrawElements, L + 15, AllottedGeometry, Lay.DialogBack.Min.X + Lay.DialogBack.GetSize().X * 0.63f, Lay.DialogBack.Min.Y + 16.f * S, TEXT("返回登录"), MakeFont(FMath::RoundToInt(22.f * S), true), White);
		DrawSprite(GM, OutDrawElements, L + 13, AllottedGeometry, TEXT("T_Main_BannerPurple"), Lay.DialogQuit.Min, Lay.DialogQuit.GetSize(), Lay.DialogQuit.IsInside(HoverLocal) ? White : FLinearColor(0.92f, 0.92f, 0.92f, 1.f));
		DrawCenteredText(OutDrawElements, L + 14, AllottedGeometry, Lay.DialogQuit.Min.X + Lay.DialogQuit.GetSize().X * 0.63f + 1.f * S, Lay.DialogQuit.Min.Y + 17.f * S, TEXT("退出游戏"), MakeFont(FMath::RoundToInt(22.f * S), true), FLinearColor(0.f, 0.f, 0.f, 0.55f));
		DrawCenteredText(OutDrawElements, L + 15, AllottedGeometry, Lay.DialogQuit.Min.X + Lay.DialogQuit.GetSize().X * 0.63f, Lay.DialogQuit.Min.Y + 16.f * S, TEXT("退出游戏"), MakeFont(FMath::RoundToInt(22.f * S), true), White);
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
