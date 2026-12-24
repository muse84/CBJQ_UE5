#include "CBJQHUDWidget.h"
#include "CBJQMissionGameMode.h"
#include "CBJQTeamSubsystem.h"
#include "CBJQOperativeCharacter.h"
#include "Styling/CoreStyle.h"
#include "Rendering/DrawElements.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

static void CBJQDrawBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2D Pos, FVector2D Size, const FLinearColor& Color)
{
	FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Color);
}

static void CBJQDrawText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2D Pos, const FString& Text, int32 Size, const FLinearColor& Color)
{
	FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2D(1200.f, 40.f), FSlateLayoutTransform(Pos)), FText::FromString(Text), FCoreStyle::GetDefaultFontStyle("Bold", Size), ESlateDrawEffect::None, Color);
}

int32 UCBJQHUDWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	++PaintCount;
	const UWorld* W = GetWorld();
	const ACBJQMissionGameMode* GM = W ? Cast<ACBJQMissionGameMode>(W->GetAuthGameMode()) : nullptr;
	const UCBJQTeamSubsystem* Team = W ? W->GetSubsystem<UCBJQTeamSubsystem>() : nullptr;
	if (!GM || !Team || !GM->bHudVisible) return LayerId + 1;
	const FVector2D S = AllottedGeometry.GetLocalSize();
	int32 L = LayerId + 1;

	// Top center: mission clock, phase, enemy count.
	const int32 Mins = FMath::FloorToInt(GM->Mission.Elapsed / 60.f);
	const int32 Secs = FMath::FloorToInt(FMath::Fmod(GM->Mission.Elapsed, 60.f));
	const FString PhaseStr = GM->Mission.IsCleared() ? TEXT("CLEARED") : GM->Mission.IsFailed() ? TEXT("FAILED") : GM->Mission.bBossSpawned ? TEXT("BOSS") : TEXT("ACTIVE");
	const FString Top = FString::Printf(TEXT("M5 AREA01 // %02d:%02d // %s // ENEMIES %d // KILLS %d"), Mins, Secs, *PhaseStr, GM->GetAliveEnemyCount(), GM->Kills);
	CBJQDrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(S.X * 0.5f - 330.f, 16.f), FVector2D(660.f, 38.f), FLinearColor(0.02f, 0.03f, 0.05f, 0.72f));
	CBJQDrawText(OutDrawElements, L + 1, AllottedGeometry, FVector2D(S.X * 0.5f - 312.f, 23.f), Top, 16, FLinearColor(0.92f, 0.96f, 1.f, 1.f));
	L += 2;

	// Center crosshair + hit feedback.
	const FVector2D C(S.X * 0.5f, S.Y * 0.5f);
	CBJQDrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(C.X - 12.f, C.Y - 1.f), FVector2D(24.f, 2.f), FLinearColor(1, 1, 1, 0.9f));
	CBJQDrawBox(OutDrawElements, L, AllottedGeometry, FVector2D(C.X - 1.f, C.Y - 12.f), FVector2D(2.f, 24.f), FLinearColor(1, 1, 1, 0.9f));
	if (W && W->GetTimeSeconds() - GM->LastHitFeedbackTime < 0.35)
	{
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(C.X - 16.f, C.Y - 16.f), FVector2D(8.f, 2.f), FLinearColor(1.f, 0.2f, 0.15f, 1.f));
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, FVector2D(C.X + 8.f, C.Y - 16.f), FVector2D(8.f, 2.f), FLinearColor(1.f, 0.2f, 0.15f, 1.f));
	}
	L += 2;

	// Left bottom: three squad cards.
	for (int32 i = 0; i < Team->TeamState.Slots.Num() && i < 3; ++i)
	{
		const FCBJQOperativePersistentState& SlotState = Team->TeamState.Slots[i];
		const bool bActive = i == Team->TeamState.ActiveSlot;
		const FVector2D P(22.f, S.Y - 178.f + i * 54.f);
		CBJQDrawBox(OutDrawElements, L, AllottedGeometry, P, FVector2D(360.f, 48.f), bActive ? FLinearColor(0.08f, 0.20f, 0.32f, 0.82f) : FLinearColor(0.02f, 0.03f, 0.05f, 0.72f));
		const float HpFrac = SlotState.MaxHP > 0.f ? FMath::Clamp(SlotState.HP / SlotState.MaxHP, 0.f, 1.f) : 0.f;
		CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, P + FVector2D(8.f, 32.f), FVector2D(180.f * HpFrac, 8.f), FLinearColor(0.2f, 0.85f, 0.45f, 1.f));
		const int32 Charges = SlotState.NormalRuntime.Charges;
		const FString Line = FString::Printf(TEXT("%d %s  HP %3.0f/%3.0f  NE %3.0f  E[%d]  Q %.1fs"), i + 1, *SlotState.CharacterId, SlotState.HP, SlotState.MaxHP, SlotState.NormalEnergy, Charges,
			FMath::Max(0.0, SlotState.BurstRuntime.ReadyWorldTime - GM->GetWorld()->GetTimeSeconds()));
		CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(10.f, 6.f), Line, 12, bActive ? FLinearColor::White : FLinearColor(0.78f, 0.82f, 0.88f, 1.f));
	}
	L += 3;

	// Right bottom: ammo, shared burst energy, mission info.
	const ACBJQOperativeCharacter* Ch = Team->SlotActors.IsValidIndex(Team->TeamState.ActiveSlot) ? Team->SlotActors[Team->TeamState.ActiveSlot].Get() : nullptr;
	const int32 Ammo = Ch ? Ch->AmmoInMagazine : 0;
	const int32 Mag = Ch ? Ch->WeaponSpec.MagazineSize : 0;
	const FVector2D P(S.X - 330.f, S.Y - 126.f);
	const float BurstFrac = Team->TeamState.SharedCharacterEnergyMax > 0.f ? Team->TeamState.SharedCharacterEnergy / Team->TeamState.SharedCharacterEnergyMax : 0.f;
	CBJQDrawBox(OutDrawElements, L, AllottedGeometry, P, FVector2D(308.f, 104.f), FLinearColor(0.02f, 0.03f, 0.05f, 0.74f));
	CBJQDrawBox(OutDrawElements, L + 1, AllottedGeometry, P + FVector2D(12.f, 76.f), FVector2D(280.f * BurstFrac, 10.f), FLinearColor(0.95f, 0.65f, 0.15f, 1.f));
	const FString Res = FString::Printf(TEXT("AMMO %d / %d    TEAM BURST %.0f/%.0f"), Ammo, Mag, Team->TeamState.SharedCharacterEnergy, Team->TeamState.SharedCharacterEnergyMax);
	const FString Res2 = FString::Printf(TEXT("HOSTILES %d  BOSS %s  BOSS HP %.0f  DMG TAKEN %.0f"), GM->GetAliveEnemyCount(), GM->BossEnemy ? (GM->BossEnemy->bDead ? TEXT("DEAD") : TEXT("ALIVE")) : TEXT("----"), GM->BossEnemy && !GM->BossEnemy->bDead ? GM->BossEnemy->Health + GM->BossEnemy->Shield : 0.f, GM->DamageTaken);
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 8.f), Res, 14, FLinearColor(1.f, 0.9f, 0.55f, 1.f));
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 34.f), Res2, 11, FLinearColor(0.86f, 0.9f, 0.95f, 1.f));
	CBJQDrawText(OutDrawElements, L + 2, AllottedGeometry, P + FVector2D(12.f, 54.f), GM->GetLightingPresetLabel(), 11, FLinearColor(0.7f, 0.86f, 1.f, 1.f));
	return L + 3;
}
