#include "CBJQLoginWidget.h"
#include "CBJQLoginGameMode.h"
#include "CBJQLoginFlow.h"
#include "CBJQLoginSpine.h"
#include "Styling/CoreStyle.h"
#include "Brushes/SlateImageBrush.h"
#include "Engine/Texture2D.h"
#include "Rendering/DrawElements.h"
#include "Engine/World.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Framework/Application/SlateApplication.h"

namespace
{
	// 1600x900 design-space layout; scaled uniformly by (viewport height / 900).
	struct FLoginLayout
	{
		float S = 1.f;
		FBox2D AccountBox;
		FBox2D BtnStart;
		FBox2D BtnSwitch;
		FBox2D BtnNotice;
		FBox2D BtnQuit;
		FBox2D DialogOk;
		FBox2D DialogPanel;
	};

	FLoginLayout MakeLayout(const FVector2D& Size)
	{
		FLoginLayout L;
		L.S = FMath::Max(0.25f, static_cast<float>(Size.Y) / 900.f);
		auto R = [&L](float X, float Y, float W, float H) { return FBox2D(FVector2D(X * L.S, Y * L.S), FVector2D((X + W) * L.S, (Y + H) * L.S)); };
		L.AccountBox = R(150.f, 470.f, 330.f, 44.f);
		L.BtnStart = R(150.f, 540.f, 330.f, 52.f);
		L.BtnSwitch = R(150.f, 606.f, 330.f, 40.f);
		L.BtnNotice = R(150.f, 656.f, 158.f, 36.f);
		L.BtnQuit = R(322.f, 656.f, 158.f, 36.f);
		L.DialogPanel = R(460.f, 250.f, 680.f, 340.f);
		L.DialogOk = R(720.f, 520.f, 160.f, 44.f);
		return L;
	}

	void DrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FVector2D& Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
	}

	void DrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Pos, const FString& Text, int32 Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(900.f, Size + 16.f), FSlateLayoutTransform(Pos)), FText::FromString(Text),
			FCoreStyle::GetDefaultFontStyle("Bold", Size), ESlateDrawEffect::None, Color);
	}

	void DrawCenteredText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2D& Center, const FString& Text, int32 Size, const FLinearColor& Color)
	{
		float W = 0.f;
		for (const TCHAR Ch : Text) W += (Ch > 127) ? static_cast<float>(Size) : static_cast<float>(Size) * 0.56f;
		DrawText(Out, Layer, Geo, FVector2D(Center.X - W * 0.5f, Center.Y - Size * 0.72f), Text, Size, Color);
	}

	void DrawButton(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FBox2D& Box, const FString& Label, int32 FontSize, bool bPrimary, bool bHover)
	{
		const FVector2D Pos = Box.Min;
		const FVector2D Size = Box.GetSize();
		const FLinearColor Fill = bPrimary ? (bHover ? FLinearColor(0.15f, 0.55f, 0.85f, 0.95f) : FLinearColor(0.10f, 0.42f, 0.68f, 0.92f))
			: (bHover ? FLinearColor(0.16f, 0.20f, 0.27f, 0.95f) : FLinearColor(0.08f, 0.10f, 0.14f, 0.88f));
		const FLinearColor Border(0.55f, 0.82f, 1.f, 0.85f);
		DrawBox(Out, Layer, Geo, Pos, Size, Fill);
		DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(Size.X, 2.f), Border);
		DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X, Pos.Y + Size.Y - 2.f), FVector2D(Size.X, 2.f), Border);
		DrawBox(Out, Layer + 1, Geo, Pos, FVector2D(2.f, Size.Y), Border);
		DrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X + Size.X - 2.f, Pos.Y), FVector2D(2.f, Size.Y), Border);
		DrawText(Out, Layer + 2, Geo, FVector2D(Pos.X + 18.f * (Size.Y / (bPrimary ? 52.f : 40.f)), Pos.Y + (Size.Y - FontSize * 1.35f) * 0.5f), Label, FontSize, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
	}
}

ACBJQLoginGameMode* UCBJQLoginWidget::GetLoginGM() const
{
	const UWorld* W = GetWorld();
	return W ? Cast<ACBJQLoginGameMode>(W->GetAuthGameMode()) : nullptr;
}

void UCBJQLoginWidget::NativeConstruct()
{
	Super::NativeConstruct();
	// fix7: UUserWidget defaults to SelfHitTestInvisible -> a NativePaint-only widget never receives mouse events.
	// Make it hit-testable so the real Slate click path reaches NativeOnMouseButtonDown.
	SetVisibility(ESlateVisibility::Visible);
	SetIsFocusable(true);
	SetKeyboardFocus();
}

void UCBJQLoginWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	// fix3: the Spine skeleton advances every frame in ACBJQLoginGameMode::Tick, but Slate caches the paint output;
	// without a per-frame invalidation the screen only redraws on external events (mouse move/hover) -> looks frozen/stuttery.
	// Paint-only invalidation is cheap (no layout/volatility invalidation).
	Invalidate(EInvalidateWidgetReason::Paint);
}

int32 UCBJQLoginWidget::FindButtonAt(const FGeometry& Geo, const FVector2D& Local) const
{
	const ACBJQLoginGameMode* GM = GetLoginGM();
	if (!GM) return -1;
	FLoginLayout L = MakeLayout(Geo.GetLocalSize());
	const CBJQLogin::EState St = GM->GetLoginState();
	if (St == CBJQLogin::EState::Notice || St == CBJQLogin::EState::ConnectFail)
	{
		return L.DialogOk.IsInside(Local) ? 4 : -1;
	}
	if (St != CBJQLogin::EState::Login) return -1;
	if (L.BtnStart.IsInside(Local)) return 0;
	if (L.BtnSwitch.IsInside(Local)) return 1;
	if (L.BtnNotice.IsInside(Local)) return 2;
	if (L.BtnQuit.IsInside(Local)) return 3;
	return -1;
}

int32 UCBJQLoginWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	++PaintCount;
	int32 L = LayerId + 1;
	const FVector2D Size = AllottedGeometry.GetLocalSize();
	const float S = FMath::Max(0.25f, static_cast<float>(Size.Y) / 900.f);
	ACBJQLoginGameMode* GM = GetLoginGM();
	if (!GM) return L;
	const bool bSimple = !GM->IsFullLogin();

	// Shared 2400x1080 virtual canvas (cover): original background picture + Spine layers align on it.
	const float CoverS = FMath::Max(static_cast<float>(Size.X) / 2400.f, static_cast<float>(Size.Y) / 1080.f);
	const float CanvasOX = (static_cast<float>(Size.X) - 2400.f * CoverS) * 0.5f;
	const float CanvasOY = (static_cast<float>(Size.Y) - 1080.f * CoverS) * 0.5f;
	auto DrawLeftShade = [&]()
	{
		// Light left shade as ONE hardware-interpolated horizontal gradient (no stepped boxes -> no vertical banding):
		// alpha 0.34 at the left edge, fading smoothly to 0 at ~640px (keeps the original art bright, text readable).
		const float FadeW = 640.f * S;
		const FLinearColor Ink(0.01f, 0.015f, 0.03f);
		TArray<FSlateGradientStop> Stops;
		Stops.Add(FSlateGradientStop(FVector2f(0.f, 0.f), FLinearColor(Ink.R, Ink.G, Ink.B, 0.34f)));
		Stops.Add(FSlateGradientStop(FVector2f(190.f * S, 0.f), FLinearColor(Ink.R, Ink.G, Ink.B, 0.28f)));
		Stops.Add(FSlateGradientStop(FVector2f(410.f * S, 0.f), FLinearColor(Ink.R, Ink.G, Ink.B, 0.13f)));
		Stops.Add(FSlateGradientStop(FVector2f(FadeW, 0.f), FLinearColor(Ink.R, Ink.G, Ink.B, 0.f)));
		FSlateDrawElement::MakeGradient(OutDrawElements, L + 1,
			AllottedGeometry.ToPaintGeometry(FVector2D(FadeW, Size.Y), FSlateLayoutTransform(FVector2D(0.f, 0.f))),
			MoveTemp(Stops), Orient_Vertical);
		// Subtle bottom fade (0 -> 0.20 over 120px) instead of a flat 150px black bar.
		const float BotH = 120.f * S;
		TArray<FSlateGradientStop> BStops;
		BStops.Add(FSlateGradientStop(FVector2f(0.f, 0.f), FLinearColor(Ink.R, Ink.G, Ink.B, 0.f)));
		BStops.Add(FSlateGradientStop(FVector2f(0.f, BotH), FLinearColor(Ink.R, Ink.G, Ink.B, 0.20f)));
		FSlateDrawElement::MakeGradient(OutDrawElements, L + 2,
			AllottedGeometry.ToPaintGeometry(FVector2D(Size.X, BotH), FSlateLayoutTransform(FVector2D(0.f, Size.Y - BotH))),
			MoveTemp(BStops), Orient_Horizontal);
	};
	DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.01f, 0.012f, 0.02f, 1.f));
	bool bSpineDrawn = false;
	const TArray<FCBJQLoginSpineInstance*>& Spines = GM->GetSpineLayers();
	if (Spines.Num() > 0)
	{
		// 1) bottom original background picture (cover-fit inside the shared canvas).
		if (UTexture2D* BgTex = GM->GetBgImageTexture())
		{
			const float TW = static_cast<float>(BgTex->GetSizeX());
			const float TH = static_cast<float>(BgTex->GetSizeY());
			if (TW > 1.f && TH > 1.f)
			{
				const float ImgS = FMath::Max(2400.f / TW, 1080.f / TH) * CoverS;
				const FVector2D ImgSize(TW * ImgS, TH * ImgS);
				const FVector2D ImgPos(CanvasOX + (2400.f * CoverS - ImgSize.X) * 0.5f, CanvasOY + (1080.f * CoverS - ImgSize.Y) * 0.5f);
				FSlateImageBrush BgBrush(BgTex, FVector2f(static_cast<float>(ImgSize.X), static_cast<float>(ImgSize.Y)), FSlateColor(FLinearColor::White));
				FSlateDrawElement::MakeBox(OutDrawElements, L, AllottedGeometry.ToPaintGeometry(ImgSize, FSlateLayoutTransform(ImgPos)), &BgBrush, ESlateDrawEffect::None, FLinearColor::White);
			}
		}
		// 2) Spine layers bottom -> top on the same canvas with one shared slow camera push/pan.
		const double Now = GM->GetWallNow();
		const float Zoom = 1.02f + 0.02f * FMath::Sin(static_cast<float>(Now) * 0.25f);
		const float PanX = 10.f * FMath::Sin(static_cast<float>(Now) * 0.20f);
		const float PanY = 4.f * FMath::Sin(static_cast<float>(Now) * 0.13f);
		for (FCBJQLoginSpineInstance* Sp : Spines)
		{
			if (!Sp || !Sp->IsLoaded() || !Sp->GetTexture()) continue;
			TArray<FSlateVertex> Verts;
			TArray<SlateIndex> Idx;
			Sp->AppendScreenVerts(AllottedGeometry, CanvasOX, CanvasOY, CoverS, Zoom, PanX, PanY, Verts, Idx);
			if (Verts.Num() > 0 && Idx.Num() > 0)
			{
				FSlateBrush Brush;
				Brush.SetResourceObject(Sp->GetTexture());
				Brush.ImageSize = FVector2D(Sp->GetTexture()->GetSizeX(), Sp->GetTexture()->GetSizeY());
				FSlateResourceHandle Handle = Brush.GetRenderingResource();
				FSlateDrawElement::MakeCustomVerts(OutDrawElements, L, Handle, Verts, Idx, nullptr, 0, 0);
				bSpineDrawn = true;
			}
		}
	}
	if (bSpineDrawn)
	{
		DrawLeftShade();
	}
	else if (UTexture* BG = GM->GetActiveBGTexture())
	{
		const float TexW = BG->GetSurfaceWidth();
		const float TexH = BG->GetSurfaceHeight();
		if (TexW > 1.f && TexH > 1.f)
		{
			const float TexAspect = TexW / TexH;
			const float ScrAspect = static_cast<float>(Size.X) / FMath::Max(1.f, static_cast<float>(Size.Y));
			FVector2D ImgPos(0.f, 0.f), ImgSize = Size;
			if (ScrAspect > TexAspect) { ImgSize.Y = Size.X / TexAspect; ImgPos.Y = (Size.Y - ImgSize.Y) * 0.5f; }
			else { ImgSize.X = Size.Y * TexAspect; ImgPos.X = (Size.X - ImgSize.X) * 0.5f; }
			FSlateImageBrush BgBrush(BG, FVector2f(static_cast<float>(ImgSize.X), static_cast<float>(ImgSize.Y)), FSlateColor(FLinearColor::White));
			FSlateDrawElement::MakeBox(OutDrawElements, L, AllottedGeometry.ToPaintGeometry(ImgSize, FSlateLayoutTransform(ImgPos)), &BgBrush, ESlateDrawEffect::None, FLinearColor::White);
			DrawLeftShade();
		}
	}
	else
	{
		// 3D fallback scene: dark gradient panel behind the login controls.
		DrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(620.f * S, Size.Y), FLinearColor(0.015f, 0.02f, 0.035f, 0.78f));
		DrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(620.f * S, 0.f), FVector2D(3.f * S, Size.Y), FLinearColor(0.25f, 0.65f, 0.95f, 0.55f));
	}

	// Original logo (resource id 1008000 = gui_login_icon01_00_Mul) with a same-texture shadow (like Logoshadow).
	if (UTexture2D* Logo = GM->GetLogoTexture())
	{
		const float LogoAspect = static_cast<float>(Logo->GetSizeX()) / FMath::Max(1.f, static_cast<float>(Logo->GetSizeY()));
		const FVector2D LogoSize(250.f * S, 250.f * S / LogoAspect);
		const FVector2D LogoPos(118.f * S, 104.f * S);
		FSlateImageBrush Shadow(Logo, FVector2f(static_cast<float>(LogoSize.X), static_cast<float>(LogoSize.Y)), FSlateColor(FLinearColor(0.f, 0.f, 0.f, 0.55f)));
		FSlateDrawElement::MakeBox(OutDrawElements, L + 2, AllottedGeometry.ToPaintGeometry(LogoSize, FSlateLayoutTransform(LogoPos + FVector2D(5.f, 6.f) * S)), &Shadow, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, 0.55f));
		FSlateImageBrush LogoBrush(Logo, FVector2f(static_cast<float>(LogoSize.X), static_cast<float>(LogoSize.Y)), FSlateColor(FLinearColor::White));
		FSlateDrawElement::MakeBox(OutDrawElements, L + 3, AllottedGeometry.ToPaintGeometry(LogoSize, FSlateLayoutTransform(LogoPos)), &LogoBrush, ESlateDrawEffect::None, FLinearColor::White);
		DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(124.f * S, LogoPos.Y + LogoSize.Y + 8.f * S),
			bSimple ? TEXT("SNOWBREAK: CONTAINMENT ZONE") : TEXT("SNOWBREAK: CONTAINMENT ZONE  ·  OFFLINE LOGIN"), 14, FLinearColor(0.86f, 0.92f, 1.f, 0.95f));
	}
	else
	{
		DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(120.f * S, 150.f * S), TEXT("尘白禁区"), 62, FLinearColor(0.96f, 0.98f, 1.f, 1.f));
		DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(124.f * S, 232.f * S), TEXT("SNOWBREAK: CONTAINMENT ZONE"), 19, FLinearColor(0.55f, 0.82f, 1.f, 0.95f));
		DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(124.f * S, 262.f * S), TEXT("OFFLINE LOGIN  ·  离线复刻"), 14, FLinearColor(0.62f, 0.68f, 0.78f, 0.9f));
	}

	if (bSimple)
	{
		// Simplified start screen: original art only + a single unobtrusive "click to enter" prompt (no form).
		if (GM->GetLoginState() == CBJQLogin::EState::Login)
		{
			const float Pulse = 0.72f + 0.28f * (0.5f + 0.5f * FMath::Sin(static_cast<float>(GM->GetWallNow()) * 3.0f));
			const FVector2D C(static_cast<float>(Size.X) * 0.5f, static_cast<float>(Size.Y) * 0.80f);
			const float BoxW = 460.f * S;
			const float BoxH = 100.f * S;
			DrawBox(OutDrawElements, L + 2, AllottedGeometry, FVector2D(C.X - BoxW * 0.5f, C.Y - BoxH * 0.5f), FVector2D(BoxW, BoxH), FLinearColor(0.02f, 0.03f, 0.05f, 0.48f));
			DrawBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(C.X - BoxW * 0.5f, C.Y - BoxH * 0.5f), FVector2D(BoxW, 2.f), FLinearColor(0.55f, 0.82f, 1.f, 0.55f * Pulse));
			DrawBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(C.X - BoxW * 0.5f, C.Y + BoxH * 0.5f - 2.f), FVector2D(BoxW, 2.f), FLinearColor(0.55f, 0.82f, 1.f, 0.55f * Pulse));
			DrawCenteredText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(C.X, C.Y - 13.f * S), TEXT("点击进入游戏"), 34, FLinearColor(0.96f, 0.98f, 1.f, Pulse));
			DrawCenteredText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(C.X, C.Y + 27.f * S), TEXT("点击任意处 / Enter / Space 进入 · ←/→ 切换背景 · Esc 退出"), 14, FLinearColor(0.75f, 0.82f, 0.92f, 0.9f));
		}
	}
	else
	{
	// Server row + account row.
	DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(150.f * S, 415.f * S), TEXT("服务器"), 16, FLinearColor(0.62f, 0.70f, 0.82f, 1.f));
	DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(230.f * S, 415.f * S), TEXT("本地离线"), 18, FLinearColor(0.85f, 0.95f, 0.80f, 1.f));
	DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(150.f * S, 444.f * S), TEXT("账号"), 16, FLinearColor(0.62f, 0.70f, 0.82f, 1.f));
	{
		FLoginLayout Lay = MakeLayout(Size);
		const FVector2D P = Lay.AccountBox.Min;
		const FVector2D Sz = Lay.AccountBox.GetSize();
		const bool bEditing = GM->GetLoginState() == CBJQLogin::EState::Login;
		DrawBox(OutDrawElements, L + 2, AllottedGeometry, P, Sz, FLinearColor(0.03f, 0.045f, 0.07f, 0.92f));
		const FLinearColor BD = bEditing ? FLinearColor(0.45f, 0.80f, 1.f, 0.95f) : FLinearColor(0.30f, 0.36f, 0.45f, 0.8f);
		DrawBox(OutDrawElements, L + 3, AllottedGeometry, P, FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 3, AllottedGeometry, P, FVector2D(2.f, Sz.Y), BD);
		DrawBox(OutDrawElements, L + 3, AllottedGeometry, FVector2D(P.X + Sz.X - 2.f, P.Y), FVector2D(2.f, Sz.Y), BD);
		const FString& Acc = GM->GetAccountText();
		if (Acc.IsEmpty())
		{
			DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(P.X + 12.f, P.Y + 11.f * S), TEXT("留空则自动生成账号"), 14, FLinearColor(0.45f, 0.50f, 0.58f, 0.9f));
		}
		else
		{
			DrawText(OutDrawElements, L + 4, AllottedGeometry, FVector2D(P.X + 12.f, P.Y + 10.f * S), Acc, 17, FLinearColor(0.92f, 0.96f, 1.f, 1.f));
		}
		if (bEditing && FMath::Fmod(GM->GetWallNow(), 1.0f) < 0.55f)
		{
			const float CaretX = P.X + 12.f + Acc.Len() * 9.5f * S + 2.f;
			DrawBox(OutDrawElements, L + 4, AllottedGeometry, FVector2D(FMath::Min(CaretX, P.X + Sz.X - 12.f), P.Y + 8.f * S), FVector2D(2.f, Sz.Y - 16.f * S), FLinearColor(0.85f, 0.95f, 1.f, 0.9f));
		}
		const FVector2D M = HoverLocal;
		DrawButton(OutDrawElements, L + 3, AllottedGeometry, Lay.BtnStart, TEXT("开始游戏"), 22, true, Lay.BtnStart.IsInside(M));
		DrawButton(OutDrawElements, L + 3, AllottedGeometry, Lay.BtnSwitch, TEXT("切换账号"), 15, false, Lay.BtnSwitch.IsInside(M));
		DrawButton(OutDrawElements, L + 3, AllottedGeometry, Lay.BtnNotice, TEXT("公告"), 15, false, Lay.BtnNotice.IsInside(M));
		DrawButton(OutDrawElements, L + 3, AllottedGeometry, Lay.BtnQuit, TEXT("退出游戏"), 15, false, Lay.BtnQuit.IsInside(M));
	}
	DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(150.f * S, 712.f * S), TEXT("Enter 开始游戏 · Esc 关闭弹窗 · ←/→ 切换原版背景 · 点击按钮"), 13, FLinearColor(0.55f, 0.62f, 0.72f, 0.85f));
	}

	// Version (bottom-left, W + ProjectVersion), current original background and server note.
	DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(22.f * S, (Size.Y / S) - 40.f), GM->GetVersionText(), 16, FLinearColor(0.70f, 0.76f, 0.85f, 0.95f));
	if (!bSimple)
	{
		DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(22.f * S, (Size.Y / S) - 66.f), TEXT("服务器：本地离线"), 13, FLinearColor(0.55f, 0.62f, 0.72f, 0.85f));
	}
	{
		const int32 NumSpineLayers = GM->GetSpineLayers().Num();
		const FString BgLabel = NumSpineLayers > 0 ? FString::Printf(TEXT("原版登录 Spine 动图 %s (%d 层)"), *GM->GetBGKey(), NumSpineLayers)
			: (GM->IsBGVideo() ? FString(TEXT("原版登录动画 login.mp4")) : FString::Printf(TEXT("原版登录图 %s"), *GM->GetBGKey()));
		DrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(22.f * S, (Size.Y / S) - 88.f), BgLabel, 12, FLinearColor(0.62f, 0.70f, 0.82f, 0.85f));
	}

	const CBJQLogin::EState St = GM->GetLoginState();
	if (St == CBJQLogin::EState::Connecting)
	{
		DrawBox(OutDrawElements, L + 8, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.01f, 0.015f, 0.025f, 0.62f));
		DrawBox(OutDrawElements, L + 9, AllottedGeometry, FVector2D(620.f * S, 400.f * S), FVector2D(360.f * S, 72.f * S), FLinearColor(0.04f, 0.06f, 0.10f, 0.95f));
		DrawText(OutDrawElements, L + 10, AllottedGeometry, FVector2D(700.f * S, 422.f * S), TEXT("正在连接…"), 24, FLinearColor(0.90f, 0.96f, 1.f, 1.f));
		const int32 Dots = static_cast<int32>(GM->GetWallNow() * 3.0f) % 4;
		DrawText(OutDrawElements, L + 10, AllottedGeometry, FVector2D(880.f * S, 428.f * S), FString::ChrN(Dots, TEXT('.')), 22, FLinearColor(0.55f, 0.82f, 1.f, 1.f));
		DrawText(OutDrawElements, L + 10, AllottedGeometry, FVector2D(700.f * S, 486.f * S), FString::Printf(TEXT("离线连接 %s (%.1fs)"), *GM->GetAccountText(), CBJQLogin::GetConnectSeconds()), 13, FLinearColor(0.55f, 0.62f, 0.72f, 0.9f));
	}
	else if (St == CBJQLogin::EState::Notice || St == CBJQLogin::EState::ConnectFail)
	{
		DrawBox(OutDrawElements, L + 8, AllottedGeometry, FVector2D(0.f, 0.f), Size, FLinearColor(0.01f, 0.015f, 0.025f, 0.66f));
		FLoginLayout Lay = MakeLayout(Size);
		const FVector2D P = Lay.DialogPanel.Min;
		const FVector2D Sz = Lay.DialogPanel.GetSize();
		DrawBox(OutDrawElements, L + 9, AllottedGeometry, P, Sz, FLinearColor(0.04f, 0.055f, 0.09f, 0.97f));
		const FLinearColor BD(0.45f, 0.80f, 1.f, 0.9f);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, P, FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(P.X, P.Y + Sz.Y - 2.f), FVector2D(Sz.X, 2.f), BD);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, P, FVector2D(2.f, Sz.Y), BD);
		DrawBox(OutDrawElements, L + 10, AllottedGeometry, FVector2D(P.X + Sz.X - 2.f, P.Y), FVector2D(2.f, Sz.Y), BD);
		const bool bNotice = St == CBJQLogin::EState::Notice;
		DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 34.f, P.Y + 26.f), bNotice ? TEXT("公告 · 离线复刻说明") : TEXT("连接失败"), 24, FLinearColor(0.95f, 0.98f, 1.f, 1.f));
		DrawBox(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 34.f, P.Y + 70.f), FVector2D(Sz.X - 68.f, 2.f), FLinearColor(0.3f, 0.42f, 0.55f, 0.8f));
		if (bNotice)
		{
			const TArray<FString> Lines = {
				TEXT("本作为《尘白禁区》离线单机复刻版，不连接任何真实服务器。"),
				TEXT("点击「开始游戏」将使用本地账号进入主关卡（/Game/Maps/L_M5_Mission）。"),
				TEXT("账号保存在本机 GameUserSettings [CBJQ] LoginToken。"),
				TEXT("原版 XGSDK / 实名防沉迷 / 扫码 / 区服选择 / 语言切换 / 版本更新下载 / 改名引导 已略去。"),
				TEXT("原版流程：Login -> RequestLoginParam -> DownloadServer -> ConnectServer -> Logined -> 主关卡。") };
			float Y = P.Y + 90.f;
			for (const FString& Ln : Lines)
			{
				DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 34.f, Y), Ln, 15, FLinearColor(0.84f, 0.90f, 0.97f, 1.f));
				Y += 34.f;
			}
		}
		else
		{
			DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 34.f, P.Y + 104.f), TEXT("无法连接服务器（预设失败状态）。"), 17, FLinearColor(1.f, 0.72f, 0.66f, 1.f));
			DrawText(OutDrawElements, L + 11, AllottedGeometry, FVector2D(P.X + 34.f, P.Y + 144.f), TEXT("点击「确定」返回登录页重新开始。"), 15, FLinearColor(0.84f, 0.90f, 0.97f, 1.f));
		}
		DrawButton(OutDrawElements, L + 11, AllottedGeometry, Lay.DialogOk, TEXT("确定"), 18, true, Lay.DialogOk.IsInside(HoverLocal));
	}
	return L + 12;
}

FReply UCBJQLoginWidget::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	HoverLocal = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
	return FReply::Unhandled();
}

void UCBJQLoginWidget::SimulateEnterInput(const FString& Mode)
{
	ACBJQLoginGameMode* GM = GetLoginGM();
	if (!GM) return;
	GM->OnEnterRequested(Mode == TEXT("click") ? TEXT("sim_click") : TEXT("sim_key"));
	InvalidateLayoutAndVolatility();
}

FReply UCBJQLoginWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	ACBJQLoginGameMode* GM = GetLoginGM();
	if (!GM) return FReply::Unhandled();
	{
		const FVector2D ClickLocal = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN click_received local=(%.0f,%.0f) state=%s simple=%d"), ClickLocal.X, ClickLocal.Y,
			CBJQLogin::StateName(GM->GetLoginState()), GM->IsFullLogin() ? 0 : 1);
	}
	if (!GM->IsFullLogin())
	{
		// Simple start screen: left click anywhere enters the game once (no version switching by mouse).
		if (InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
		{
			GM->OnEnterRequested(TEXT("click"));
		}
		SetKeyboardFocus();
		InvalidateLayoutAndVolatility();
		return FReply::Handled();
	}
	const FVector2D Local = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
	const int32 Idx = FindButtonAt(InGeometry, Local);
	switch (Idx)
	{
	case 0: GM->OnStartPressed(); break;
	case 1: GM->OnSwitchAccountPressed(); break;
	case 2: GM->OnNoticePressed(); break;
	case 3: GM->OnQuitPressed(); break;
	case 4: GM->OnCloseDialogPressed(); break;
	default: break;
	}
	SetKeyboardFocus();
	InvalidateLayoutAndVolatility();
	return FReply::Handled();
}

FReply UCBJQLoginWidget::NativeOnKeyChar(const FGeometry& InGeometry, const FCharacterEvent& InCharacterEvent)
{
	ACBJQLoginGameMode* GM = GetLoginGM();
	if (!GM || GM->GetLoginState() != CBJQLogin::EState::Login) return FReply::Unhandled();
	if (!GM->IsFullLogin()) return FReply::Handled();
	const TCHAR Ch = InCharacterEvent.GetCharacter();
	if (Ch >= 32 && Ch != 127)
	{
		if (GM->AppendAccountChar(Ch))
		{
			InvalidateLayoutAndVolatility();
		}
	}
	return FReply::Handled();
}

FReply UCBJQLoginWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	ACBJQLoginGameMode* GM = GetLoginGM();
	if (!GM) return FReply::Unhandled();
	const FKey Key = InKeyEvent.GetKey();
	const CBJQLogin::EState St = GM->GetLoginState();
	if (!GM->IsFullLogin())
	{
		// Simple start screen: Enter / Space enter once, ←/→ cycle backgrounds, Esc quits.
		if (St == CBJQLogin::EState::Login && (Key == EKeys::Enter || Key == EKeys::SpaceBar))
		{
			GM->OnEnterRequested(Key == EKeys::Enter ? TEXT("key_enter") : TEXT("key_space"));
			InvalidateLayoutAndVolatility();
			return FReply::Handled();
		}
		if (St == CBJQLogin::EState::Login && (Key == EKeys::Left || Key == EKeys::Right))
		{
			GM->CycleLoginBG(Key == EKeys::Right ? 1 : -1);
			InvalidateLayoutAndVolatility();
			return FReply::Handled();
		}
		if (Key == EKeys::Escape)
		{
			GM->OnQuitPressed();
			return FReply::Handled();
		}
		return FReply::Unhandled();
	}
	if (Key == EKeys::Enter)
	{
		if (St == CBJQLogin::EState::Login) GM->OnStartPressed();
		else if (St == CBJQLogin::EState::Notice || St == CBJQLogin::EState::ConnectFail) GM->OnCloseDialogPressed();
		InvalidateLayoutAndVolatility();
		return FReply::Handled();
	}
	if (Key == EKeys::Escape)
	{
		if (St == CBJQLogin::EState::Notice || St == CBJQLogin::EState::ConnectFail)
		{
			GM->OnCloseDialogPressed();
			InvalidateLayoutAndVolatility();
			return FReply::Handled();
		}
	}
	if (Key == EKeys::BackSpace && St == CBJQLogin::EState::Login)
	{
		GM->BackspaceAccountChar();
		InvalidateLayoutAndVolatility();
		return FReply::Handled();
	}
	if (St == CBJQLogin::EState::Login && (Key == EKeys::Left || Key == EKeys::Right))
	{
		GM->CycleLoginBG(Key == EKeys::Right ? 1 : -1);
		InvalidateLayoutAndVolatility();
		return FReply::Handled();
	}
	return FReply::Unhandled();
}
