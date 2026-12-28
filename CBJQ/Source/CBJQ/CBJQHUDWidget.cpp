#include "CBJQHUDWidget.h"
#include "CBJQHouseGameMode.h"
#include "CBJQMissionGameMode.h"
#include "CBJQTeamSubsystem.h"
#include "CBJQOperativeCharacter.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateBrush.h"
#include "Brushes/SlateImageBrush.h"
#include "Rendering/DrawElements.h"
#include "Engine/World.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "Misc/PackageName.h"

static void CBJQDrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2D Pos, FVector2D Size, const FLinearColor& Color)
{
	FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
}

static void CBJQDrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2D Pos, const FString& Text, int32 Size, const FLinearColor& Color)
{
	FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(1200.f, 40.f), FSlateLayoutTransform(Pos)), FText::FromString(Text), FCoreStyle::GetDefaultFontStyle("Bold", Size), ESlateDrawEffect::None, Color);
}

static void CBJQDrawFrame(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2D Pos, FVector2D Size,
	const FLinearColor& Fill, const FLinearColor& Border, float BorderWidth = 2.f)
{
	if (Fill.A > 0.001f)
	{
		CBJQDrawBox(Out, Layer, Geo, Pos + FVector2D(BorderWidth, BorderWidth), Size - FVector2D(BorderWidth * 2.f, BorderWidth * 2.f), Fill);
	}
	if (Border.A > 0.001f && BorderWidth > 0.f)
	{
		CBJQDrawBox(Out, Layer + 1, Geo, Pos, FVector2D(Size.X, BorderWidth), Border);
		CBJQDrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X, Pos.Y + Size.Y - BorderWidth), FVector2D(Size.X, BorderWidth), Border);
		CBJQDrawBox(Out, Layer + 1, Geo, Pos, FVector2D(BorderWidth, Size.Y), Border);
		CBJQDrawBox(Out, Layer + 1, Geo, FVector2D(Pos.X + Size.X - BorderWidth, Pos.Y), FVector2D(BorderWidth, Size.Y), Border);
	}
}

static void CBJQDrawImage(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2D Pos, FVector2D Size,
	UTexture2D* Texture, const FLinearColor& Tint)
{
	if (!Texture) return;
	FSlateImageBrush Brush(Texture, FVector2f(static_cast<float>(Size.X), static_cast<float>(Size.Y)), FSlateColor(Tint));
	FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), &Brush, ESlateDrawEffect::None, Tint);
}

int32 UCBJQHUDWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	++PaintCount;
	const UWorld* W = GetWorld();
	if (const ACBJQHouseGameMode* HGM = W ? Cast<ACBJQHouseGameMode>(W->GetAuthGameMode()) : nullptr)
	{
		const FVector2D S = AllottedGeometry.GetLocalSize();
		int32 L = LayerId + 1;
		CBJQDrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(560.f, 196.f), FLinearColor(0.02f, 0.03f, 0.05f, 0.62f));
		CBJQDrawFrame(OutDrawElements, L + 1, AllottedGeometry, FVector2D(0.f, 0.f), FVector2D(560.f, 196.f), FLinearColor(0, 0, 0, 0), FLinearColor(0.55f, 0.78f, 1.f, 0.8f));
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 10.f), TEXT("宿舍 · house_girl001"), 20, FLinearColor(0.85f, 0.93f, 1.f, 1.f));
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 44.f), CBJQHouse::HudLine(HGM->OutfitRes), 15, FLinearColor(1.f, 0.92f, 0.72f, 1.f));
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 74.f), HGM->GetStateText(), 14, FLinearColor(0.75f, 0.9f, 0.8f, 1.f));
		const FString Dialogue = HGM->GetDialogueText();
		if (!Dialogue.IsEmpty())
		{
			CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 102.f), Dialogue, 17, FLinearColor(1.f, 1.f, 1.f, 1.f));
		}
		else if (HGM->IsInteractionPromptVisible())
		{
			CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 102.f), TEXT("[E] 与安卡希雅交谈"), 17, FLinearColor(0.8f, 1.f, 0.85f, 1.f));
		}
		if (!HGM->StatusMessage.IsEmpty())
		{
			CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 128.f), HGM->StatusMessage, 13, FLinearColor(1.f, 0.7f, 0.5f, 1.f));
		}
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(16.f, 160.f), TEXT("WASD 移动 · 鼠标转视角 · E 交互/下一句 · F QTE · Esc 返回主场景"), 12, FLinearColor(0.8f, 0.84f, 0.9f, 0.9f));
		return L + 3;
	}
	const ACBJQMissionGameMode* GM = W ? Cast<ACBJQMissionGameMode>(W->GetAuthGameMode()) : nullptr;
	const UCBJQTeamSubsystem* Team = W ? W->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	if (!GM || !Team || !GM->bHudVisible) return LayerId + 1;

	UCBJQHUDWidget* Self = const_cast<UCBJQHUDWidget*>(this);
	if (!Self->Portrait0)
	{
		Self->Portrait0 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Portrait_Girl001.T_Portrait_Girl001"));
		Self->Portrait1 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Portrait_Girl002.T_Portrait_Girl002"));
		Self->Portrait2 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Portrait_Girl007.T_Portrait_Girl007"));
		Self->SkillE0 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl001_E.T_Skill_girl001_E"));
		Self->SkillE1 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl002_E.T_Skill_girl002_E"));
		Self->SkillE2 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl007_E.T_Skill_girl007_E"));
		Self->SkillQ0 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl001_Q.T_Skill_girl001_Q"));
		Self->SkillQ1 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl002_Q.T_Skill_girl002_Q"));
		Self->SkillQ2 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl007_Q.T_Skill_girl007_Q"));
		Self->Portrait3 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Portrait_Girl020.T_Portrait_Girl020"));
		Self->SkillE3 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl020_E.T_Skill_girl020_E"));
		Self->SkillQ3 = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/UI/T_Skill_girl020_Q.T_Skill_girl020_Q"));
	}

	const FVector2D S = AllottedGeometry.GetLocalSize();
	int32 L = LayerId + 1;
	const double Now = W ? W->GetTimeSeconds() : 0.0;
	auto GetUnitTex = [Self](const FString& Path) -> UTexture2D*
	{
		if (Path.IsEmpty()) return nullptr;
		if (TObjectPtr<UTexture2D>* Found = Self->UnitTextures.Find(Path)) return Found->Get();
		const FString Full = Path.Contains(TEXT(".")) ? Path : (Path + TEXT(".") + FPackageName::GetLongPackageAssetName(Path));
		UTexture2D* T = LoadObject<UTexture2D>(nullptr, *Full);
		Self->UnitTextures.Add(Path, T);
		return T;
	};

	// Top center: mission clock, phase, enemy count.
	const int32 Mins = FMath::FloorToInt(GM->Mission.Elapsed / 60.f);
	const int32 Secs = FMath::FloorToInt(FMath::Fmod(GM->Mission.Elapsed, 60.f));
	const FString PhaseStr = GM->Mission.IsCleared() ? TEXT("CLEARED") : GM->Mission.IsFailed() ? TEXT("FAILED") : GM->Mission.bBossSpawned ? TEXT("BOSS") : TEXT("ACTIVE");
	const FString Top = FString::Printf(TEXT("M5 AREA01 // %02d:%02d // %s // ENEMIES %d // KILLS %d"), Mins, Secs, *PhaseStr, GM->GetAliveEnemyCount(), GM->Kills);
	CBJQDrawFrame(OutDrawElements, L, AllottedGeometry, FVector2D(S.X * 0.5f - 330.f, 16.f), FVector2D(660.f, 38.f),
		FLinearColor(0.02f, 0.03f, 0.05f, 0.72f), FLinearColor(0.22f, 0.42f, 0.58f, 0.9f), 1.5f);
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, FVector2D(S.X * 0.5f - 312.f, 23.f), Top, 16, FLinearColor(0.92f, 0.96f, 1.f, 1.f));
	L += 3;

	// Center crosshair + hit feedback.
	const FVector2D C(S.X * 0.5f, S.Y * 0.5f);
	CBJQDrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(C.X - 12.f, C.Y - 1.f), FVector2D(24.f, 2.f), FLinearColor(1, 1, 1, 0.9f));
	CBJQDrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(C.X - 1.f, C.Y - 12.f), FVector2D(2.f, 24.f), FLinearColor(1, 1, 1, 0.9f));
	if (W && W->GetTimeSeconds() - GM->LastHitFeedbackTime < 0.35)
	{
		const FLinearColor Hit(1.f, 0.2f, 0.15f, 1.f);
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(C.X - 16.f, C.Y - 16.f), FVector2D(8.f, 2.f), Hit);
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(C.X + 8.f, C.Y - 16.f), FVector2D(8.f, 2.f), Hit);
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(C.X - 16.f, C.Y + 14.f), FVector2D(8.f, 2.f), Hit);
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(C.X + 8.f, C.Y + 14.f), FVector2D(8.f, 2.f), Hit);
	}
	L += 2;

	// Left bottom: squad cards with portraits, HP bar, E charge pips and Q cooldown.
	// Layout adapts to the slot count (3 cards normally, 4 with girl020; 3 again with -CBJQNoFourthSlot).
	const int32 CardCount = FMath::Clamp(Team->TeamState.Slots.Num(), 1, 4);
	const float CardPitch = 70.f;
	const float CardStackTop = S.Y - 26.f - CardPitch * CardCount;
	for (int32 i = 0; i < Team->TeamState.Slots.Num() && i < 4; ++i)
	{
		const FCBJQOperativePersistentState& SlotState = Team->TeamState.Slots[i];
		const bool bActive = i == Team->TeamState.ActiveSlot;
		const FVector2D P(22.f, FMath::Max(60.f, CardStackTop) + i * CardPitch);
		const FLinearColor Fill = bActive ? FLinearColor(0.06f, 0.16f, 0.26f, 0.90f) : FLinearColor(0.02f, 0.03f, 0.05f, 0.76f);
		const FLinearColor Border = bActive ? FLinearColor(0.35f, 0.82f, 1.0f, 1.f) : FLinearColor(0.22f, 0.28f, 0.36f, 0.9f);
		CBJQDrawFrame(OutDrawElements, L, AllottedGeometry, P, FVector2D(404.f, 62.f), Fill, Border, 2.f);
		if (bActive)
		{
			CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(4.f, 8.f), FVector2D(4.f, 46.f), FLinearColor(1.f, 0.72f, 0.18f, 1.f));
		}
		UTexture2D* Portrait = GetUnitTex(SlotState.PortraitPath);
		if (!Portrait) Portrait = i == 1 ? Self->Portrait1 : i == 2 ? Self->Portrait2 : i == 3 ? Self->Portrait3 : Self->Portrait0;
		CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 7.f), FVector2D(48.f, 48.f), FLinearColor(0.01f, 0.02f, 0.03f, 1.f));
		CBJQDrawImage(OutDrawElements, L + 3, AllottedGeometry, P + FVector2D(12.f, 7.f), FVector2D(48.f, 48.f), Portrait,
			bActive ? FLinearColor::White : FLinearColor(0.72f, 0.76f, 0.82f, 1.f));
		if (!Portrait)
		{
			// No portrait art: keep the slot identifiable with a short tag instead of a blank tile.
			CBJQDrawText(OutDrawElements, L + 3, AllottedGeometry, P + FVector2D(16.f, 18.f), (SlotState.UnitId.IsEmpty() ? SlotState.CharacterId : SlotState.UnitId).Right(4).ToUpper(), 12, FLinearColor(0.80f, 0.86f, 0.92f, 1.f));
		}
		CBJQDrawFrame(OutDrawElements, L + 4, AllottedGeometry, P + FVector2D(12.f, 7.f), FVector2D(48.f, 48.f),
			FLinearColor(0.f, 0.f, 0.f, 0.f), bActive ? FLinearColor(0.9f, 0.75f, 0.35f, 1.f) : FLinearColor(0.28f, 0.34f, 0.42f, 1.f), 1.5f);

		const float HpFrac = SlotState.MaxHP > 0.f ? FMath::Clamp(SlotState.HP / SlotState.MaxHP, 0.f, 1.f) : 0.f;
		const FString DisplayName = SlotState.UnitName.IsEmpty() ? SlotState.CharacterId : SlotState.UnitName;
		const FString Line = FString::Printf(TEXT("%d  %s  HP %.0f/%.0f  NE %.0f"), i + 1, *DisplayName, SlotState.HP, SlotState.MaxHP, SlotState.NormalEnergy);
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(68.f, 3.f), Line, 11,
			bActive ? FLinearColor::White : FLinearColor(0.80f, 0.84f, 0.90f, 1.f));

		// HP bar.
		CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(68.f, 46.f), FVector2D(210.f, 7.f), FLinearColor(0.10f, 0.12f, 0.15f, 1.f));
		CBJQDrawBox(OutDrawElements, L + 3, AllottedGeometry, P + FVector2D(68.f, 46.f), FVector2D(210.f * HpFrac, 7.f), FLinearColor(0.20f, 0.85f, 0.45f, 1.f));

		// E skill icon + charge pips (up to 3).
		UTexture2D* EIcon = GetUnitTex(SlotState.IconEPath);
		if (!EIcon) EIcon = i == 1 ? Self->SkillE1 : i == 2 ? Self->SkillE2 : i == 3 ? Self->SkillE3 : Self->SkillE0;
		UTexture2D* QIcon = GetUnitTex(SlotState.IconQPath);
		if (!QIcon) QIcon = i == 1 ? Self->SkillQ1 : i == 2 ? Self->SkillQ2 : i == 3 ? Self->SkillQ3 : Self->SkillQ0;
		if (!EIcon) CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(68.f, 21.f), FVector2D(20.f, 20.f), FLinearColor(0.10f, 0.14f, 0.19f, 1.f));
		if (!QIcon) CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(150.f, 21.f), FVector2D(20.f, 20.f), FLinearColor(0.14f, 0.11f, 0.10f, 1.f));
		CBJQDrawImage(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(68.f, 21.f), FVector2D(20.f, 20.f), EIcon,
			bActive ? FLinearColor::White : FLinearColor(0.70f, 0.76f, 0.84f, 1.f));
		const int32 Charges = FMath::Clamp(SlotState.NormalRuntime.Charges, 0, 3);
		for (int32 j = 0; j < 3; ++j)
		{
			const FVector2D PipPos = P + FVector2D(92.f + j * 17.f, 26.f);
			CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, PipPos, FVector2D(12.f, 9.f), FLinearColor(0.09f, 0.12f, 0.16f, 1.f));
			if (j < Charges) CBJQDrawBox(OutDrawElements, L + 3, AllottedGeometry, PipPos + FVector2D(1.5f, 1.5f), FVector2D(9.f, 6.f), FLinearColor(0.35f, 0.82f, 1.f, 1.f));
		}

		// Q skill icon + cooldown / ready.
		const double QLeft = FMath::Max(0.0, SlotState.BurstRuntime.ReadyWorldTime - Now);
		const FString QStr = SlotState.BurstRuntime.bMarkedRunning ? TEXT("RUN") : QLeft > 0.05 ? FString::Printf(TEXT("%.1fs"), QLeft) : TEXT("RDY");
		CBJQDrawImage(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(150.f, 21.f), FVector2D(20.f, 20.f), QIcon,
			QLeft > 0.05 ? FLinearColor(0.62f, 0.66f, 0.72f, 1.f) : FLinearColor::White);
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(175.f, 22.f), QStr, 11,
			QLeft > 0.05 ? FLinearColor(0.62f, 0.66f, 0.72f, 1.f) : FLinearColor(1.f, 0.80f, 0.30f, 1.f));

		// Bottom-right: current outfit name of the active unit (falls back to HP%).
		const FString OutfitLabel = SlotState.OutfitName.IsEmpty() ? FString::Printf(TEXT("HP %.0f%%"), HpFrac * 100.f) : SlotState.OutfitName;
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(316.f, 24.f), OutfitLabel, 9, FLinearColor(0.62f, 0.72f, 0.80f, 1.f));
	}
	L += 5;

	// Right bottom: ammo, shared burst energy, mission info.
	const ACBJQOperativeCharacter* Ch = Team->SlotActors.IsValidIndex(Team->TeamState.ActiveSlot) ? Team->SlotActors[Team->TeamState.ActiveSlot].Get() : nullptr;
	const int32 Ammo = Ch ? Ch->AmmoInMagazine : 0;
	const int32 Mag = Ch ? Ch->WeaponSpec.MagazineSize : 0;
	const FVector2D P(S.X - 330.f, S.Y - 126.f);
	const float BurstFrac = Team->TeamState.SharedCharacterEnergyMax > 0.f ? Team->TeamState.SharedCharacterEnergy / Team->TeamState.SharedCharacterEnergyMax : 0.f;
	CBJQDrawFrame(OutDrawElements, L, AllottedGeometry, P, FVector2D(308.f, 104.f), FLinearColor(0.02f, 0.03f, 0.05f, 0.76f), FLinearColor(0.30f, 0.30f, 0.20f, 0.9f), 1.5f);
	CBJQDrawBox(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 86.f), FVector2D(280.f, 8.f), FLinearColor(0.10f, 0.10f, 0.08f, 1.f));
	CBJQDrawBox(OutDrawElements, L + 3, AllottedGeometry, P + FVector2D(12.f, 86.f), FVector2D(280.f * FMath::Clamp(BurstFrac, 0.f, 1.f), 8.f), FLinearColor(0.95f, 0.65f, 0.15f, 1.f));
	const FString Res = FString::Printf(TEXT("AMMO %d / %d    BURST %.0f/%.0f"), Ammo, Mag, Team->TeamState.SharedCharacterEnergy, Team->TeamState.SharedCharacterEnergyMax);
	const FString Res2 = FString::Printf(TEXT("HOSTILES %d   BOSS %s"), GM->GetAliveEnemyCount(), GM->BossEnemy ? (GM->BossEnemy->bDead ? TEXT("DEAD") : TEXT("ALIVE")) : TEXT("----"));
	const FString Res3 = FString::Printf(TEXT("DMG %.0f   PRESET %s"), GM->DamageTaken, GM->LightingPreset == 0 ? TEXT("REALISTIC") : TEXT("ORIGINAL"));
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 6.f), Res, 14, FLinearColor(1.f, 0.9f, 0.55f, 1.f));
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 32.f), Res2, 11, FLinearColor(0.86f, 0.9f, 0.95f, 1.f));
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 50.f), Res3, 11, FLinearColor(0.7f, 0.86f, 1.f, 1.f));
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 68.f), TEXT("1/2/3/4 switch  E/Q skill  T cover  H hide UI"), 9, FLinearColor(0.55f, 0.60f, 0.68f, 1.f));
	return L + 4;
}
