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
	TSharedPtr<FCompositeFont> GMainNumFont;   // ZZGFjinghei (numbers / %)
	TSharedPtr<FCompositeFont> GMainTitanFont; // Project_Snow_Titan_Font (small latin sub-labels)
	float GDrawOffX = 0.f; // panel slide animation offset (set only while drawing an open panel)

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

	FSlateFontInfo MakeNumFont(int32 Size)
	{
		if (!GMainNumFont.IsValid()) GMainNumFont = LoadLooseFont(TEXT("ZZGFjinghei.ttf"));
		if (GMainNumFont.IsValid()) return FSlateFontInfo(GMainNumFont, static_cast<float>(Size), FName(TEXT("Regular")));
		return MakeFont(Size, true);
	}

	FSlateFontInfo MakeTitanFont(int32 Size)
	{
		if (!GMainTitanFont.IsValid()) GMainTitanFont = LoadLooseFont(TEXT("Project_Snow_Titan_Font.ttf"));
		if (GMainTitanFont.IsValid()) return FSlateFontInfo(GMainTitanFont, static_cast<float>(Size), FName(TEXT("Regular")));
		return MakeFont(Size, false);
	}

	void MW_DrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(FVector2D(Pos.X + GDrawOffX, Pos.Y))), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
	}

	void MW_DrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(900.f, Font.Size + 16.f), FSlateLayoutTransform(FVector2D(Pos.X + GDrawOffX, Pos.Y))), FText::FromString(Text),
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

	void MW_DrawCenteredText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, float CX, float Y, const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color)
	{
		const FVector2D TS = EstimateTextSize(Text, Font.Size);
		MW_DrawText(Out, Layer, Geo, FVector2D(CX - TS.X * 0.5f, Y), Text, Font, Color);
	}

	void DrawImage(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, UTexture2D* Tex, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Tint = FLinearColor::White)
	{
		if (!Tex) return;
		FSlateImageBrush Brush(Tex, FVector2f(static_cast<float>(Size.X), static_cast<float>(Size.Y)), FSlateColor(Tint));
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(FVector2D(Pos.X + GDrawOffX, Pos.Y))), &Brush, ESlateDrawEffect::None, Tint);
	}

	void DrawSprite(ACBJQMainMenuGameMode* GM, FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const TCHAR* Name, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Tint = FLinearColor::White)
	{
		DrawImage(Out, Layer, Geo, GM->GetIcon(Name), Pos, Size, Tint);
	}

	/** Rounded (pill/circle) box via FSlateRoundedBoxBrush; radius = half the size gives a circle. */
	void DrawRoundBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, float Radius, const FLinearColor& Fill, const FLinearColor& Outline, float OutlineW = 0.f)
	{
		FSlateRoundedBoxBrush Brush(FLinearColor::White, Radius, Outline, OutlineW);
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(FVector2D(Pos.X + GDrawOffX, Pos.Y))), &Brush, ESlateDrawEffect::None, Fill);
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
		MW_DrawBox(Out, Layer, Geo, Pos, Size, FLinearColor(0.035f, 0.05f, 0.075f, Alpha));
		MW_DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(Size.X, 1.f), Border);
		MW_DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X, Pos.Y + Size.Y - 1.f), FVector2D(Size.X, 1.f), Border);
		MW_DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(2.f, Size.Y), Border);
		MW_DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X + Size.X - 2.f, Pos.Y), FVector2D(2.f, Size.Y), Border);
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
			|| Action == EAction::Gacha || Action == EAction::Mail || Action == EAction::Notice || Action == EAction::NewTask
			|| Action == EAction::Friend || Action == EAction::Formation || Action == EAction::DLCCard || Action == EAction::Banner || Action == EAction::ReturnAct;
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
	// fix7: NativePaint-only widget needs Visible (not the UUserWidget default SelfHitTestInvisible) to receive mouse clicks.
	SetVisibility(ESlateVisibility::Visible);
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
	MW_DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(230.f * S, Size.Y), FLinearColor(0.02f, 0.03f, 0.05f, 0.40f));
	for (int32 i = 0; i < 14; ++i)
	{
		const float A0 = static_cast<float>(i) / 14.f;
		const float A1 = static_cast<float>(i + 1) / 14.f;
		const float X0 = (230.f + 240.f * A0) * S;
		const float X1 = (230.f + 240.f * A1) * S;
		const float Alpha = 0.40f * (1.f - (A0 + A1) * 0.5f);
		MW_DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(X0, 0.f), FVector2D(X1 - X0 + 1.f, Size.Y), FLinearColor(0.02f, 0.03f, 0.05f, Alpha));
	}

	// ================= Top player bar (original 1920x1080 design; gui_main05_bg002_01 at 0,0,1920,95.7) =================
	const float Pulse = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(static_cast<float>(Now) * 3.4f)); // red-dot breathing
	auto D = [&](const TCHAR* Name, float X, float Y, float W, float H, float A = 1.f)
	{
		DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, Name, FVector2D(X * S, Y * S), FVector2D(W * S, H * S), FLinearColor(1.f, 1.f, 1.f, A));
	};
	auto Txt = [&](float X, float Y, const TCHAR* Str, int32 Px, const FLinearColor& C, bool bTitle = false)
	{
		MW_DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(X * S, Y * S), Str, MakeFont(FMath::RoundToInt(Px * S), bTitle), C);
	};
	auto CenterT = [&](float CX, float Y, const TCHAR* Str, int32 Px, const FLinearColor& C, bool bTitle = false)
	{
		MW_DrawCenteredText(OutDrawElements, L + 6, AllottedGeometry, CX * S, Y * S, Str, MakeFont(FMath::RoundToInt(Px * S), bTitle), C);
	};
	const float TopH = 95.7f * S;
	D(TEXT("gui_main05_bg002_01"), 0.f, 0.f, 1920.f, 95.7f);
	// soft dark wash on the left half of the top bar for legibility

	// Avatar frame + portrait (PlayerInfo at 3,0)
	DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_AvatarFrame"), FVector2D(10.f * S, 8.f * S), FVector2D(84.f * S, 82.f * S));
	if (UTexture2D* Av = GM->GetAvatarTexture())
	{
		DrawImage(OutDrawElements, L + 4, AllottedGeometry, Av, FVector2D(21.f * S, 17.f * S), FVector2D(62.f * S, 62.f * S));
	}
	Txt(106.f, 10.f, TEXT("指挥官"), 27, White, true);
	Txt(106.f, 48.f, TEXT("等级 60"), 16, FLinearColor(0.80f, 0.90f, 1.f, 0.95f));
	MW_DrawBox(OutDrawElements, L + 4, AllottedGeometry, FVector2D(190.f * S, 55.f * S), FVector2D(180.f * S, 8.f * S), FLinearColor(0.02f, 0.03f, 0.05f, 0.85f));
	MW_DrawBox(OutDrawElements, L + 5, AllottedGeometry, FVector2D(191.f * S, 56.f * S), FVector2D(112.f * S, 6.f * S), FLinearColor(0.55f, 0.88f, 1.f, 0.95f));

	// Resource chips (top-centre row).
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
			const FVector2D CP(C.X * S, 24.f * S);
			const FVector2D CS(184.f * S, 46.f * S);
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, CP, CS, 8.f * S, FLinearColor(0.05f, 0.09f, 0.14f, 0.72f), FLinearColor(0.50f, 0.72f, 0.95f, 0.40f), 1.2f);
			DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, C.Icon, FVector2D(CP.X + 10.f * S, CP.Y + 7.f * S), FVector2D(32.f * S, 32.f * S));
			MW_DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(CP.X + 48.f * S, CP.Y + 11.f * S), C.Value, MakeFont(FMath::RoundToInt(19.f * S)), White);
			DrawRoundBox(OutDrawElements, L + 5, AllottedGeometry, FVector2D(CP.X + CS.X - 34.f * S, CP.Y + 9.f * S), FVector2D(28.f * S, 28.f * S), 14.f * S,
				FLinearColor(0.08f, 0.17f, 0.28f, 0.95f), FLinearColor(0.50f, 0.78f, 1.f, 0.65f), 1.2f);
			MW_DrawCenteredText(OutDrawElements, L + 6, AllottedGeometry, CP.X + CS.X - 20.f * S, CP.Y + 10.f * S, TEXT("+"), MakeFont(FMath::RoundToInt(20.f * S), true), White);
		}
	}

	// Decorative original zone markers (umg_main CanvasPanel_9/38). Touch hint is styled as a subtle dark pill (dynamic widget offline).
	D(TEXT("gui_main09_btn001_18"), 626.f, 345.f, 65.f, 66.f, 0.92f);
	D(TEXT("gui_main11_other001_03"), 626.f, 450.f, 65.f, 66.f, 0.92f);
	{
		const FVector2D TP(986.7f * S, 198.f * S);
		const FVector2D TS(240.f * S, 54.f * S);
		DrawRoundBox(OutDrawElements, L + 4, AllottedGeometry, TP, TS, 27.f * S, FLinearColor(0.03f, 0.06f, 0.10f, 0.34f), FLinearColor(0.75f, 0.90f, 1.f, 0.30f), 1.2f);
		DrawRoundBox(OutDrawElements, L + 5, AllottedGeometry, FVector2D(TP.X + 20.f * S, TP.Y + 21.f * S), FVector2D(12.f * S, 12.f * S), 6.f * S, FLinearColor(0.78f, 0.94f, 1.f, 0.55f + 0.40f * Pulse), FLinearColor(0.f, 0.f, 0.f, 0.f), 0.f);
		MW_DrawText(OutDrawElements, L + 5, AllottedGeometry, FVector2D(TP.X + 44.f * S, TP.Y + 14.f * S), TEXT("触摸互动"), MakeFont(FMath::RoundToInt(18.f * S), true), FLinearColor(0.96f, 0.98f, 1.f, 0.88f));
	}

	// ================= Main screen buttons (original umg_main 1920x1080 layout + original PaperSprite brushes) =================
	const bool bPanelOpen = GM->IsRolePanelOpen() || GM->IsSettingPanelOpen();
	for (const CBJQMain::FButtonHit& B : Lay.Buttons)
	{
		const bool bHover = !bPanelOpen && B.Box.IsInside(HoverLocal);
		const FVector2D P = B.Box.Min;
		const FVector2D Sz = B.Box.GetSize();
		using CBJQMain::EAction;
		switch (B.Action)
		{
		case EAction::Setting:
			D(TEXT("gui_common20_btn001_04"), 1786.f, 2.f, 116.f, 90.f, bHover ? 0.55f : 0.25f);
			D(TEXT("gui_main05_bg003_01"), 1789.6f, 5.f, 110.f, 84.f, bHover ? 1.f : 0.92f);
			D(TEXT("gui_main05_icon001_01"), 1789.f, -13.f, 110.f, 110.f, bHover ? 1.f : 0.94f);
			DrawRedDot(OutDrawElements, L + 6, AllottedGeometry, FVector2D(1888.f * S, 14.f * S), 6.f * S * (0.85f + 0.15f * Pulse));
			break;
		case EAction::Notice:
			D(TEXT("gui_common20_btn001_04"), 191.f, 370.5f, 178.f, 86.f, bHover ? 0.55f : 0.25f);
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, TEXT("gui_role08_other007_02"), FVector2D(178.7f * S, 361.f * S), FVector2D(177.7f * S, 88.f * S), FLinearColor(0.30f, 0.38f, 0.50f, bHover ? 0.95f : 0.80f));
			D(TEXT("gui_main09_icon001_07"), 225.f, 354.5f, 110.f, 110.f);
			CenterT(280.f, 420.f, TEXT("公告"), 16, White, true);
			DrawRedDot(OutDrawElements, L + 6, AllottedGeometry, FVector2D(338.f * S, 376.f * S), 6.f * S * (0.85f + 0.15f * Pulse));
			break;
		case EAction::Mail:
			D(TEXT("gui_common20_btn001_04"), 22.f, 370.5f, 178.f, 86.f, bHover ? 0.55f : 0.25f);
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, TEXT("gui_common08_btn009_03"), FVector2D(24.5f * S, 366.8f * S), FVector2D(167.f * S, 90.f * S), FLinearColor(0.30f, 0.38f, 0.50f, bHover ? 0.95f : 0.80f));
			D(TEXT("gui_main09_icon001_06"), 56.f, 354.5f, 110.f, 110.f);
			CenterT(111.f, 420.f, TEXT("邮件"), 16, White, true);
			DrawRedDot(OutDrawElements, L + 6, AllottedGeometry, FVector2D(168.f * S, 376.f * S), 6.f * S * (0.85f + 0.15f * Pulse));
			break;
		case EAction::Friend:
			D(TEXT("gui_common20_btn001_04"), 360.f, 370.6f, 178.f, 86.f, bHover ? 0.55f : 0.25f);
			DrawSprite(GM, OutDrawElements, L + 4, AllottedGeometry, TEXT("gui_role08_other007_02"), FVector2D(351.5f * S, 361.f * S), FVector2D(177.f * S, 88.f * S), FLinearColor(0.30f, 0.38f, 0.50f, bHover ? 0.95f : 0.80f));
			D(TEXT("gui_main09_icon001_08"), 394.f, 357.5f, 110.f, 110.f);
			CenterT(449.f, 420.f, TEXT("好友"), 16, White, true);
			break;
		case EAction::NewTask:
		{
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(24.f * S, 632.f * S), FVector2D(516.2f * S, 86.f * S), 10.f * S,
				FLinearColor(0.05f, 0.07f, 0.10f, 0.72f), FLinearColor(0.55f, 0.78f, 1.f, bHover ? 0.85f : 0.32f), 1.5f);
			D(TEXT("gui_common20_btn001_04"), 24.8f, 628.6f, 514.f, 88.f, bHover ? 0.40f : 0.10f);
			Txt(151.3f, 654.f, TEXT("活动"), 26, White);
			Txt(394.6f, 690.f, TEXT("可领取"), 14, FLinearColor(1.f, 0.94f, 0.62f, 1.f), true);
			DrawRedDot(OutDrawElements, L + 6, AllottedGeometry, FVector2D(512.f * S, 646.f * S), 6.f * S * (0.85f + 0.15f * Pulse));
			break;
		}
		case EAction::ReturnAct:
			D(TEXT("gui_main09_btn001_015"), 1368.f, 110.f, 234.f, 78.f, bHover ? 1.f : 0.94f);
			CenterT(1485.f, 138.f, TEXT("归途道标"), 22, White, true);
			break;
		case EAction::DLCCard:
			DrawRoundBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(1086.f * S, 362.f * S), FVector2D(300.f * S, 200.f * S), 8.f * S, FLinearColor(0.05f, 0.08f, 0.12f, 0.62f), FLinearColor(0.45f, 0.68f, 0.95f, 0.45f), 1.2f);
			D(TEXT("gui_common20_btn001_04"), 1092.2f, 379.5f, 280.9f, 155.6f, bHover ? 0.5f : 0.18f);
			CenterT(1236.f, 420.f, TEXT("DLC"), 34, FLinearColor(0.92f, 0.96f, 1.f, 0.92f), true);
			CenterT(1236.f, 470.f, TEXT("未开放"), 18, FLinearColor(0.72f, 0.84f, 0.96f, 0.9f));
			break;
		case EAction::Mission:
			DrawPlate(OutDrawElements, L + 3, AllottedGeometry, P, Sz, bHover ? 0.86f : 0.74f, FLinearColor(0.50f, 0.74f, 0.96f, bHover ? 0.9f : 0.5f));
			MW_DrawBox(OutDrawElements, L + 4, AllottedGeometry, FVector2D(P.X, P.Y + 22.f * S), FVector2D(96.f * S, Sz.Y - 44.f * S), FLinearColor(0.62f, 0.82f, 0.98f, 0.92f));
			CenterT(1235.f + 48.f, P.Y / S + 33.f, TEXT("任务"), 25, FLinearColor(0.03f, 0.07f, 0.13f, 1.f), true);
			Txt(1235.f + 116.f, P.Y / S + 34.f, TEXT("拥有等级80的队员6位"), 20, White);
			D(TEXT("T_Main_NotOpen"), 1235.f + 631.f - 28.f, P.Y / S + 20.f, 16.f, 16.f, 0.85f);
			break;
		case EAction::Level:
			D(TEXT("gui_main09_btn001_08"), 1341.f, 354.f, 580.f, 216.f, bHover ? 1.f : 0.95f);
			Txt(1405.f, 444.f, TEXT("战斗"), 42, FLinearColor(0.f, 0.f, 0.f, 0.55f), true);
			Txt(1403.f, 442.f, TEXT("战斗"), 42, White, true);
			Txt(1572.f, 466.f, TEXT("普通"), 21, FLinearColor(1.f, 0.90f, 0.58f, 0.95f), true);
			Txt(1690.f, 474.f, TEXT("目前进度"), 16, FLinearColor(0.86f, 0.92f, 1.f, 0.95f));
			MW_DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(1768.f * S, 496.f * S), TEXT("100%"), MakeNumFont(FMath::RoundToInt(22.f * S)), FLinearColor(0.78f, 0.96f, 1.f, 1.f));
			Txt(1410.f, 516.f, TEXT("第十四章 夙圆心行 · 进程 8/8"), 17, FLinearColor(0.92f, 0.96f, 1.f, 0.95f));
			D(TEXT("gui_bag05_bg001_01"), 1793.f, 535.f, 62.f, 40.f, 0.9f);
			D(TEXT("gui_main09_icon001_02"), 1824.f, 555.f, 36.f, 36.f, 0.95f);
			if (bHover)
			{
				D(TEXT("gui_common20_btn001_04"), 1402.f, 365.f, 455.f, 140.f, 0.35f);
			}
			break;
		case EAction::Gacha:
			D(TEXT("gui_main09_btn002_01"), 1385.5f, 558.5f, 441.f, 179.f, 0.95f);
			D(TEXT("gui_main09_btn002_03"), 1722.f, 580.6f, 88.f, 88.f, 0.96f);
			D(TEXT("gui_common20_btn001_04"), 1342.6f, 571.4f, 515.f, 132.f, bHover ? 0.48f : 0.16f);
			Txt(1376.8f, 606.f, TEXT("福利"), 40, White, true);
			MW_DrawText(OutDrawElements, L + 6, AllottedGeometry, FVector2D(1380.f * S, 668.f * S), TEXT("活动 · 未开放"), MakeFont(FMath::RoundToInt(16.f * S)), FLinearColor(0.75f, 0.88f, 1.f, 0.9f));
			break;
		case EAction::Dorm:
			D(TEXT("gui_bag05_bg001_01"), 1308.9f, 698.1f, 203.6f, 72.4f, 0.75f);
			D(TEXT("gui_main09_btn001_10"), 1393.5f, 728.f, 243.f, 106.f);
			D(TEXT("gui_main09_icon001_09"), 1318.f, 727.f, 284.f, 92.f, 0.30f);
			D(TEXT("gui_common20_btn001_04"), 1408.3f, 732.f, 212.f, 83.f, bHover ? 0.5f : 0.18f);
			CenterT(1476.f + 70.f, 754.f, TEXT("基地"), 26, White, true);
			break;
		case EAction::Role:
			D(TEXT("gui_bag05_bg001_01"), 1548.5f, 698.8f, 197.7f, 70.9f, 0.75f);
			D(TEXT("gui_main09_btn001_10"), 1633.5f, 728.f, 243.f, 106.f);
			D(TEXT("gui_main09_icon001_10"), 1554.f, 727.f, 284.f, 92.f, 0.30f);
			D(TEXT("gui_common20_btn001_04"), 1649.1f, 733.1f, 212.8f, 81.3f, bHover ? 0.5f : 0.18f);
			CenterT(1716.f + 70.f, 754.f, TEXT("角色"), 26, White, true);
			break;
		case EAction::Formation:
		case EAction::Handbook:
		case EAction::Bag:
		case EAction::Shop:
		{
			// v7: icon at native aspect (52x44) left of the label; dark plate + press plate behind label only; stays inside 1920.
			const float BX = B.Box.Min.X / S;
			const float BY = B.Box.Min.Y / S;
			const TCHAR* IconName = nullptr;
			if (B.Action == EAction::Formation) IconName = TEXT("gui_main05_icon010_01");
			else if (B.Action == EAction::Handbook) IconName = TEXT("gui_main05_icon004_01");
			else if (B.Action == EAction::Bag) IconName = TEXT("gui_main05_icon005_01");
			else IconName = TEXT("gui_main05_icon011_01");
			if (IconName) DrawSprite(GM, OutDrawElements, L + 5, AllottedGeometry, IconName, FVector2D((BX - 68.f) * S, (BY + 9.f) * S), FVector2D(52.f * S, 44.f * S), FLinearColor(0.10f, 0.16f, 0.24f, bHover ? 0.95f : 0.80f));
			D(TEXT("gui_role08_btn002_02"), BX, BY + 11.f, 194.f, 47.f, 0.88f);
			D(TEXT("gui_common20_btn001_04"), BX, BY + 11.f, 194.f, 47.f, bHover ? 0.50f : 0.16f);
			CenterT(BX + 94.f, BY + 21.f, CBJQMain::ActionLabel(B.Action), 22, White, true);
			D(TEXT("T_Main_NotOpen"), BX + 172.f, BY + 1.f, 13.f, 13.f, 0.8f);
			break;
		}
		case EAction::Banner:
			if (bHover)
			{
				DrawRoundBox(OutDrawElements, L + 6, AllottedGeometry, P, Sz, 8.f * S, FLinearColor(0.55f, 0.78f, 1.f, 0.16f), FLinearColor(0.55f, 0.78f, 1.f, 0.85f), 1.5f);
			}
			break;
		default:
			break;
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
			const float PlateCX = Size.X * 0.36f;
			const float PlateW = 300.f * S;
			const float PlateH = 46.f * S;
			const float PlateY = Size.Y - 134.f * S; // above the bottom button row (RightDown0)
			DrawSprite(GM, OutDrawElements, L + 3, AllottedGeometry, TEXT("T_Main_PlateGrey"), FVector2D(PlateCX - PlateW * 0.5f, PlateY), FVector2D(PlateW, PlateH), FLinearColor(1.f, 1.f, 1.f, 0.86f));
			MW_DrawCenteredText(OutDrawElements, L + 5, AllottedGeometry, PlateCX, PlateY + 9.f * S, Tag, MakeFont(FMath::RoundToInt(19.f * S), true), White);
		}
		// Bottom-left small translucent control hint, lifted off the screen edge with a comfortable margin.
		MW_DrawText(OutDrawElements, L + 3, AllottedGeometry, FVector2D(26.f * S, Size.Y - 52.f * S),
			TEXT("点击角色切换动作  ←/→ 换角色  ↑/↓ 换时装  B 换背景  Esc 设置"), MakeFont(FMath::RoundToInt(13.f * S)), FLinearColor(0.90f, 0.94f, 1.f, 0.44f));
	}

	// Unavailable-action toast on the original dark panel sprite.
	if (!GM->GetToastText().IsEmpty() && Now < GM->GetToastUntil())
	{
		const FString& T = GM->GetToastText();
		const FVector2D TS = EstimateTextSize(T, 18.f * S);
		const FVector2D Pos(Size.X * 0.5f - (TS.X + 70.f * S) * 0.5f, 96.f * S);
		DrawSprite(GM, OutDrawElements, L + 9, AllottedGeometry, TEXT("T_Main_PanelDark"), Pos, FVector2D(TS.X + 70.f * S, 58.f * S), FLinearColor(1.f, 1.f, 1.f, 0.96f));
		MW_DrawText(OutDrawElements, L + 10, AllottedGeometry, FVector2D(Pos.X + 35.f * S, Pos.Y + 16.f * S), T, MakeFont(FMath::RoundToInt(18.f * S), true), White);
	}

	// Panel open animation (0.16s slide-in from the left; fade is carried by the slide + scrim below).
	static bool GPrevPanelOpen = false;
	static double GPanelAnimStart = 0.0;
	const bool bAnyPanelOpen = GM->IsRolePanelOpen() || GM->IsSettingPanelOpen();
	if (bAnyPanelOpen != GPrevPanelOpen)
	{
		GPrevPanelOpen = bAnyPanelOpen;
		GPanelAnimStart = Now;
	}
	const float PanelAnim = bAnyPanelOpen ? FMath::Clamp(static_cast<float>((Now - GPanelAnimStart) / 0.16), 0.f, 1.f) : 1.f;
	GDrawOffX = (1.f - PanelAnim) * -90.f * S;

	// ================= Role / outfit panel (v7: rebuilt from umg_role dump, light opaque screen, dark ink 3C3D48) =================
	if (GM->IsRolePanelOpen())
	{
		const FLinearColor Ink(0.236f, 0.239f, 0.282f, 1.f);
		MW_DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.86f, 0.88f, 0.925f, 1.f));
		MW_DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(1180.f * S, Size.Y), FLinearColor(0.905f, 0.92f, 0.95f, 1.f));
		// vertical decor lines (RoleBlank1: gui_role08_bg004_01/02)
		DrawSprite(GM, OutDrawElements, L + 11, AllottedGeometry, TEXT("gui_role08_bg004_02"), FVector2D(740.f * S, 122.f * S), FVector2D(40.f * S, 860.f * S), FLinearColor(0.20f, 0.24f, 0.32f, 0.18f));
		// header: 角色 (248,12) + red accent + divider
		MW_DrawBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(238.f * S, 14.f * S), FVector2D(5.f * S, 38.f * S), FLinearColor(0.85f, 0.16f, 0.16f, 1.f));
		MW_DrawText(OutDrawElements, L + 12, AllottedGeometry, FVector2D(252.f * S, 10.f * S), TEXT("角色"), MakeFont(FMath::RoundToInt(36.f * S), true), Ink);
		MW_DrawBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(240.f * S, 88.f * S), FVector2D(1280.f * S, 2.f * S), FLinearColor(0.05f, 0.06f, 0.10f, 0.15f));
		// top-right title plate (rounded, no stretched sprite)
		DrawRoundBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(1552.f * S, 14.f * S), FVector2D(320.f * S, 76.f * S), 6.f * S, FLinearColor(0.12f, 0.16f, 0.24f, 0.94f), FLinearColor(0.35f, 0.45f, 0.60f, 0.55f), 1.5f);
		MW_DrawCenteredText(OutDrawElements, L + 13, AllottedGeometry, 1712.f * S, 32.f * S, TEXT("角色 / 时装"), MakeFont(FMath::RoundToInt(26.f * S), true), White);

		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		if (Units.IsValidIndex(UnitIdx))
		{
			// Right preview: big portrait + name/outfit summary.
			if (UTexture2D* Port = GM->GetPortraitTexture(UnitIdx))
			{
				DrawRoundBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(840.f * S, 140.f * S), FVector2D(480.f * S, 600.f * S), 12.f * S, FLinearColor(0.80f, 0.84f, 0.90f, 1.f), FLinearColor(0.30f, 0.36f, 0.46f, 0.35f), 1.5f);
				DrawImage(OutDrawElements, L + 13, AllottedGeometry, Port, FVector2D(860.f * S, 160.f * S), FVector2D(440.f * S, 560.f * S));
			}
			const int32 OIdx = GM->GetSelectedOutfitIndex();
			const FString OName = Outfits.IsValidIndex(OIdx) ? Outfits[OIdx].NameZh : FString();
			MW_DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(820.f * S, 820.f * S), Units[UnitIdx].DisplayNameZh, MakeFont(FMath::RoundToInt(44.f * S), true), Ink);
			MW_DrawText(OutDrawElements, L + 13, AllottedGeometry, FVector2D(820.f * S, 888.f * S), FString::Printf(TEXT("时装 %d 套 · 当前 %s"), Units[UnitIdx].OutfitCount, *OName), MakeFont(FMath::RoundToInt(20.f * S)), FLinearColor(0.236f, 0.239f, 0.282f, 0.82f));
		}

		// Unit cards (LeftList): light cards, dark text, red selection accent, original role plates.
		for (const CBJQMain::FButtonHit& B : Lay.UnitCards)
		{
			const bool bSel = B.Index == UnitIdx;
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D CP = B.Box.Min;
			const FVector2D CS = B.Box.GetSize();
			DrawRoundBox(OutDrawElements, L + 12, AllottedGeometry, CP, CS, 6.f * S,
				bSel ? FLinearColor(0.79f, 0.86f, 0.95f, 1.f) : (bHover ? FLinearColor(0.88f, 0.90f, 0.94f, 1.f) : FLinearColor(0.82f, 0.85f, 0.90f, 1.f)),
				FLinearColor(bSel ? 0.85f : 0.35f, bSel ? 0.16f : 0.40f, bSel ? 0.16f : 0.50f, bSel ? 0.95f : 0.28f), bSel ? 2.5f : 1.f);
			if (UTexture2D* Port = GM->GetPortraitTexture(B.Index))
			{
				DrawImage(OutDrawElements, L + 14, AllottedGeometry, Port, FVector2D(CP.X + 34.f * S, CP.Y + 6.f * S), FVector2D(52.f * S, 52.f * S));
			}
			if (Units.IsValidIndex(B.Index))
			{
				MW_DrawCenteredText(OutDrawElements, L + 15, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 60.f * S, Units[B.Index].DisplayNameZh, MakeFont(FMath::RoundToInt(14.f * S), true), Ink);
				MW_DrawCenteredText(OutDrawElements, L + 15, AllottedGeometry, CP.X + CS.X * 0.5f, CP.Y + 82.f * S, FString::Printf(TEXT("Lv.80 · %d套"), Units[B.Index].OutfitCount), MakeFont(FMath::RoundToInt(11.f * S)), FLinearColor(0.236f, 0.239f, 0.282f, 0.72f));
			}
			DrawSprite(GM, OutDrawElements, L + 15, AllottedGeometry, TEXT("gui_role08_bg001_02"), FVector2D(CP.X + 10.f * S, CP.Y + 100.f * S), FVector2D(100.f * S, 14.f * S), FLinearColor(0.25f, 0.30f, 0.40f, 0.5f));
		}

		// Outfit rows (RightList): original list plates (bg005_03 accent bar), selected = dark plate + white text.
		if (Units.IsValidIndex(UnitIdx))
		{
			const FCBJQUnitDef& U = Units[UnitIdx];
			MW_DrawText(OutDrawElements, L + 12, AllottedGeometry, FVector2D(320.f * S, 164.f * S), FString::Printf(TEXT("%s 的时装（%d 套）"), U.DisplayNameZh, U.OutfitCount), MakeFont(FMath::RoundToInt(22.f * S), true), FLinearColor(0.236f, 0.239f, 0.282f, 0.92f));
		}
		for (const CBJQMain::FButtonHit& B : Lay.OutfitRows)
		{
			if (!Outfits.IsValidIndex(B.Index)) continue;
			const bool bSel = B.Index == GM->GetSelectedOutfitIndex();
			const bool bHover = B.Box.IsInside(HoverLocal);
			const FVector2D Op = B.Box.Min;
			const FVector2D Os = B.Box.GetSize();
			DrawSprite(GM, OutDrawElements, L + 12, AllottedGeometry, TEXT("gui_role08_bg005_03"), FVector2D(Op.X, Op.Y), FVector2D(25.f * S, Os.Y), FLinearColor(bSel ? 1.f : 0.55f, bSel ? 1.f : 0.60f, bSel ? 1.f : 0.70f, 0.95f));
			DrawRoundBox(OutDrawElements, L + 13, AllottedGeometry, FVector2D(Op.X + 25.f * S, Op.Y), FVector2D(Os.X - 25.f * S, Os.Y), 4.f * S,
				bSel ? FLinearColor(0.16f, 0.22f, 0.32f, 0.98f) : (bHover ? FLinearColor(0.78f, 0.82f, 0.88f, 1.f) : FLinearColor(0.81f, 0.84f, 0.89f, 1.f)),
				FLinearColor(bSel ? 0.85f : 0.30f, bSel ? 0.16f : 0.36f, bSel ? 0.16f : 0.46f, bSel ? 0.95f : 0.25f), bSel ? 2.f : 1.f);
			MW_DrawText(OutDrawElements, L + 14, AllottedGeometry, FVector2D(Op.X + 48.f * S, Op.Y + 8.f * S), Outfits[B.Index].NameZh, MakeFont(FMath::RoundToInt(24.f * S), bSel), bSel ? White : FLinearColor(0.236f, 0.239f, 0.282f, 0.92f));
			MW_DrawText(OutDrawElements, L + 14, AllottedGeometry, FVector2D(Op.X + 48.f * S, Op.Y + 40.f * S), Outfits[B.Index].SkinId, MakeFont(FMath::RoundToInt(12.f * S)), bSel ? FLinearColor(0.80f, 0.90f, 1.f, 0.88f) : FLinearColor(0.236f, 0.239f, 0.282f, 0.65f));
		}

		// Bottom buttons from umg_role: BtnFold (close, 232,959,170,84), BtnCamera (512,969,105,70), BtnLike (637,969,105,70).
		{
			const bool bCloseHover = Lay.RolePanelClose.IsInside(HoverLocal);
			DrawRoundBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(232.f * S, 959.f * S), FVector2D(170.f * S, 84.f * S), 6.f * S,
				bCloseHover ? FLinearColor(0.14f, 0.19f, 0.28f, 0.98f) : FLinearColor(0.09f, 0.12f, 0.18f, 0.94f), FLinearColor(0.85f, 0.16f, 0.16f, 0.85f), 2.f);
			DrawSprite(GM, OutDrawElements, L + 14, AllottedGeometry, TEXT("gui_role12_other002_01"), FVector2D(244.f * S, 972.f * S), FVector2D(48.f * S, 44.f * S), FLinearColor(0.85f, 0.92f, 1.f, 0.95f));
			MW_DrawCenteredText(OutDrawElements, L + 14, AllottedGeometry, (232.f + 110.f) * S, 982.f * S, TEXT("关闭"), MakeFont(FMath::RoundToInt(24.f * S), true), White);
			DrawRoundBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(512.f * S, 969.f * S), FVector2D(105.f * S, 70.f * S), 6.f * S, FLinearColor(0.78f, 0.82f, 0.88f, 1.f), FLinearColor(0.30f, 0.38f, 0.50f, 0.45f), 1.5f);
			DrawSprite(GM, OutDrawElements, L + 14, AllottedGeometry, TEXT("gui_fashion01_icon003_06"), FVector2D(546.f * S, 981.f * S), FVector2D(48.f * S, 44.f * S), FLinearColor(0.10f, 0.16f, 0.24f, 0.95f));
			DrawRoundBox(OutDrawElements, L + 12, AllottedGeometry, FVector2D(637.f * S, 969.f * S), FVector2D(105.f * S, 70.f * S), 6.f * S, FLinearColor(0.78f, 0.82f, 0.88f, 1.f), FLinearColor(0.30f, 0.38f, 0.50f, 0.45f), 1.5f);
			DrawSprite(GM, OutDrawElements, L + 14, AllottedGeometry, TEXT("gui_role12_other001_03"), FVector2D(670.f * S, 983.f * S), FVector2D(38.f * S, 42.f * S), FLinearColor(0.10f, 0.16f, 0.24f, 0.95f));
		}
		MW_DrawText(OutDrawElements, L + 12, AllottedGeometry, FVector2D(800.f * S, 1020.f * S), TEXT("点击角色卡切换看板角色 · 点击时装立即应用到看板角色 · Esc 关闭"), MakeFont(FMath::RoundToInt(15.f * S)), FLinearColor(0.236f, 0.239f, 0.282f, 0.72f));
	}

	// ================= Settings (v7: rebuilt from umg_setup dump: dim 0.7 + left category column + right panel) =================
	if (GM->IsSettingPanelOpen())
	{
		MW_DrawBox(OutDrawElements, L + 16, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.f, 0.f, 0.f, 0.70f * PanelAnim));
		// PanelLeft dark column (36,161,372,919) + title 系统设置 at (44,61) HarmonyOS 46
		MW_DrawBox(OutDrawElements, L + 17, AllottedGeometry, FVector2D(36.f * S, 161.f * S), FVector2D(372.f * S, 919.f * S), FLinearColor(0.05f, 0.06f, 0.09f, 0.55f));
		MW_DrawText(OutDrawElements, L + 18, AllottedGeometry, FVector2D(44.f * S, 58.f * S), TEXT("系统设置"), MakeFont(FMath::RoundToInt(46.f * S)), White);
		{
			const TCHAR* Cats[] = { TEXT("系统设置"), TEXT("画面设置"), TEXT("声音设置"), TEXT("账号设置") };
			for (int32 i = 0; i < 4; ++i)
			{
				const float CY = 220.f + i * 86.f;
				if (i == 0) MW_DrawBox(OutDrawElements, L + 18, AllottedGeometry, FVector2D(36.f * S, (CY - 10.f) * S), FVector2D(372.f * S, 66.f * S), FLinearColor(0.85f, 0.16f, 0.16f, 0.88f));
				MW_DrawText(OutDrawElements, L + 19, AllottedGeometry, FVector2D(74.f * S, CY * S), Cats[i], MakeFont(FMath::RoundToInt(28.f * S), i == 0), i == 0 ? White : FLinearColor(0.82f, 0.86f, 0.92f, 0.86f));
			}
		}
		// Right panel title 基础设置 HarmonyOS 38 at (440,165)
		MW_DrawText(OutDrawElements, L + 18, AllottedGeometry, FVector2D(440.f * S, 162.f * S), TEXT("基础设置"), MakeFont(FMath::RoundToInt(38.f * S)), White);
		MW_DrawBox(OutDrawElements, L + 18, AllottedGeometry, FVector2D(440.f * S, 230.f * S), FVector2D(1360.f * S, 2.f * S), FLinearColor(1.f, 1.f, 1.f, 0.20f));
		{
			struct FRow { const TCHAR* K; const TCHAR* V; };
			const FRow Rows[] = {
				{ TEXT("画面质量"), TEXT("高") },
				{ TEXT("帧率上限"), TEXT("60") },
				{ TEXT("音量"), TEXT("开") },
				{ TEXT("运营模式"), TEXT("离线单机") },
			};
			for (int32 i = 0; i < 4; ++i)
			{
				const float RY = 262.f + i * 58.f;
				DrawRoundBox(OutDrawElements, L + 18, AllottedGeometry, FVector2D(440.f * S, RY * S), FVector2D(1360.f * S, 48.f * S), 4.f * S, FLinearColor(1.f, 1.f, 1.f, 0.05f), FLinearColor(1.f, 1.f, 1.f, 0.10f), 1.f);
				MW_DrawText(OutDrawElements, L + 19, AllottedGeometry, FVector2D(464.f * S, (RY + 10.f) * S), Rows[i].K, MakeFont(FMath::RoundToInt(22.f * S)), FLinearColor(0.92f, 0.94f, 0.97f, 0.94f));
				MW_DrawText(OutDrawElements, L + 19, AllottedGeometry, FVector2D(1580.f * S, (RY + 10.f) * S), Rows[i].V, MakeFont(FMath::RoundToInt(22.f * S), true), FLinearColor(0.76f, 0.90f, 1.f, 0.95f));
			}
		}
		// Action rows (layout hit boxes): 返回登录 (DialogBack), 退出游戏 (DialogQuit).
		{
			const bool bHoverBack = Lay.DialogBack.IsInside(HoverLocal);
			const FVector2D BP = Lay.DialogBack.Min;
			const FVector2D BS = Lay.DialogBack.GetSize();
			DrawRoundBox(OutDrawElements, L + 18, AllottedGeometry, BP, BS, 6.f * S, bHoverBack ? FLinearColor(0.16f, 0.22f, 0.32f, 0.96f) : FLinearColor(0.08f, 0.11f, 0.16f, 0.92f), FLinearColor(0.55f, 0.78f, 1.f, 0.65f), 1.5f);
			MW_DrawBox(OutDrawElements, L + 19, AllottedGeometry, FVector2D(BP.X + 396.f * S, BP.Y + 16.f * S), FVector2D(4.f * S, 52.f * S), FLinearColor(0.42f, 0.76f, 1.f, 0.92f));
			MW_DrawCenteredText(OutDrawElements, L + 20, AllottedGeometry, BP.X + BS.X * 0.5f, BP.Y + 22.f * S, TEXT("返回登录"), MakeFont(FMath::RoundToInt(28.f * S), true), White);
			const bool bHoverQuit = Lay.DialogQuit.IsInside(HoverLocal);
			const FVector2D QP = Lay.DialogQuit.Min;
			const FVector2D QS = Lay.DialogQuit.GetSize();
			DrawRoundBox(OutDrawElements, L + 18, AllottedGeometry, QP, QS, 6.f * S, bHoverQuit ? FLinearColor(0.28f, 0.10f, 0.10f, 0.96f) : FLinearColor(0.08f, 0.11f, 0.16f, 0.92f), FLinearColor(0.85f, 0.16f, 0.16f, 0.85f), 1.5f);
			MW_DrawBox(OutDrawElements, L + 19, AllottedGeometry, FVector2D(QP.X + 396.f * S, QP.Y + 16.f * S), FVector2D(4.f * S, 52.f * S), FLinearColor(0.90f, 0.22f, 0.20f, 0.95f));
			MW_DrawCenteredText(OutDrawElements, L + 20, AllottedGeometry, QP.X + QS.X * 0.5f, QP.Y + 22.f * S, TEXT("退出游戏"), MakeFont(FMath::RoundToInt(28.f * S), true), White);
		}
		// Bottom red warn bar (umg_setup PanelWarn / Image_98 red 0.6 + ImgTipsBg black 0.6, HYZ 22).
		MW_DrawBox(OutDrawElements, L + 17, AllottedGeometry, FVector2D(0.f, 994.f * S), FVector2D(Size.X, 6.f * S), FLinearColor(0.871f, 0.0666f, 0.021f, 0.6f));
		MW_DrawBox(OutDrawElements, L + 17, AllottedGeometry, FVector2D(0.f, 1000.f * S), FVector2D(Size.X, 80.f * S), FLinearColor(0.f, 0.f, 0.f, 0.60f));
		MW_DrawText(OutDrawElements, L + 18, AllottedGeometry, FVector2D(48.f * S, 1020.f * S), TEXT("返回登录：回到 L_Login 启动页；退出游戏：关闭程序"), MakeFont(FMath::RoundToInt(22.f * S), true), FLinearColor(0.94f, 0.94f, 0.94f, 0.95f));
		// Close button top-right (1885,38,65,66): common20 press + common09_bg001_01 + common11_bg001_04 + common11_icon001_02 32x32.
		{
			const bool bHover = Lay.SettingClose.IsInside(HoverLocal);
			DrawSprite(GM, OutDrawElements, L + 19, AllottedGeometry, TEXT("gui_common20_btn001_04"), Lay.SettingClose.Min, Lay.SettingClose.GetSize(), FLinearColor(1.f, 1.f, 1.f, bHover ? 0.75f : 0.40f));
			DrawSprite(GM, OutDrawElements, L + 19, AllottedGeometry, TEXT("gui_common09_bg001_01"), Lay.SettingClose.Min, Lay.SettingClose.GetSize(), FLinearColor(0.10f, 0.12f, 0.16f, 0.90f));
			DrawSprite(GM, OutDrawElements, L + 19, AllottedGeometry, TEXT("gui_common11_bg001_04"), Lay.SettingClose.Min, Lay.SettingClose.GetSize(), FLinearColor(0.55f, 0.72f, 0.92f, bHover ? 1.f : 0.75f));
			DrawSprite(GM, OutDrawElements, L + 20, AllottedGeometry, TEXT("gui_common11_icon001_02"), FVector2D(Lay.SettingClose.Min.X + 16.5f * S, Lay.SettingClose.Min.Y + 17.f * S), FVector2D(32.f * S, 32.f * S), White);
		}
	}
	GDrawOffX = 0.f;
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
	UE_LOG(LogTemp, Display, TEXT("CBJQ_MAIN click_received local=(%.0f,%.0f)"), Local.X, Local.Y);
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
