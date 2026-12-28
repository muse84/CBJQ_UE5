#include "CBJQHouse.h"
#include "CBJQCharacterUnit.h"

namespace CBJQHouse
{
	const TCHAR* HouseMapPath()
	{
		return TEXT("/Game/Maps/L_House_Girl001");
	}

	const TCHAR* MainMapPath()
	{
		return TEXT("/Game/Maps/L_M5_Mission");
	}

	FString BackMapPath()
	{
		return FString(MainMapPath());
	}

	FString EntryMapFor(const FString& GirlId)
	{
		// Only the house_girl001 scene is reconstructed; other girls share the entry (deferred).
		return FString(HouseMapPath());
	}

	bool RingLockOutfitUnlocked(const FString& GirlId, const FString& OutfitSkinId)
	{
		// RingLock.girl001 = obtain 安卡希雅-时之重奏【缘音回响】 (skin01302). Other girls are not in the table.
		return GirlId.Equals(TEXT("girl001"), ESearchCase::IgnoreCase) && OutfitSkinId.Equals(TEXT("skin01302"), ESearchCase::IgnoreCase);
	}

	FCBJQHouseOutfitRes ResolveBaseOutfit(const FString& GirlId)
	{
		FCBJQHouseOutfitRes R;
		R.GirlId = GirlId;
		const FCBJQUnitDef* Unit = FCBJQCharacterUnit::DefaultUnitForGirl(GirlId);
		if (Unit)
		{
			R.UnitId = Unit->UnitId;
			R.DisplayName = Unit->DisplayNameZh;
			const FCBJQOutfitDef* Outfit = nullptr;
			if (FCBJQCharacterUnit::FindUnitByOutfitToken(GirlId, Unit->BaseSkinId, &Outfit) && Outfit)
			{
				R.OutfitSkinId = Outfit->SkinId;
				R.OutfitName = Outfit->NameZh;
				R.Variant = Outfit->Variant;
			}
		}
		R.bRingLockUnlocked = false;
		R.bFallbackBase = true;
		R.UnlockNote = TEXT("needs unlock RingLock.girl001: 安卡希雅-时之重奏【缘音回响】");
		return R;
	}

	FCBJQHouseOutfitRes ResolveOutfit(const FString& GirlId, bool bOutfitUnlocked)
	{
		// girl001 house: target unit girl001b (安卡希雅-时之重奏) + outfit skin01302 (缘音回响, variant girl001b_02).
		if (!bOutfitUnlocked || !GirlId.Equals(TEXT("girl001"), ESearchCase::IgnoreCase))
		{
			return ResolveBaseOutfit(GirlId);
		}
		FCBJQHouseOutfitRes R;
		R.GirlId = GirlId;
		if (const FCBJQUnitDef* Unit = FCBJQCharacterUnit::FindUnit(TEXT("girl001b")))
		{
			R.UnitId = Unit->UnitId;
			R.DisplayName = Unit->DisplayNameZh;
			const FCBJQOutfitDef* Outfit = nullptr;
			if (FCBJQCharacterUnit::FindUnitByOutfitToken(GirlId, TEXT("skin01302"), &Outfit) && Outfit)
			{
				R.OutfitSkinId = Outfit->SkinId;
				R.OutfitName = Outfit->NameZh;
				R.Variant = Outfit->Variant;
			}
		}
		R.bRingLockUnlocked = RingLockOutfitUnlocked(GirlId, R.OutfitSkinId);
		R.bFallbackBase = R.UnitId.IsEmpty() || R.OutfitSkinId.IsEmpty();
		if (R.bFallbackBase)
		{
			return ResolveBaseOutfit(GirlId);
		}
		return R;
	}

	FString HudLine(const FCBJQHouseOutfitRes& R)
	{
		return FString::Printf(TEXT("%s  |  unit %s  |  outfit %s (%s)%s"),
			*R.DisplayName, *R.UnitId, *R.OutfitName, *R.OutfitSkinId,
			R.Variant.IsEmpty() ? TEXT("") : *FString::Printf(TEXT("  variant %s"), *R.Variant));
	}

	int32 FInteraction::NumLines()
	{
		return 3;
	}

	FString FInteraction::LineText(int32 Index)
	{
		static const TCHAR* Lines[] = {
			TEXT("来得正好，我有事问你。"),
			TEXT("“众神决斗”，是什么？"),
			TEXT("似乎是最近很流行的卡牌游戏。")
		};
		return FString(Lines[FMath::Clamp(Index, 0, 2)]);
	}

	FString FInteraction::QtePromptKey()
	{
		return FString(TEXT("F"));
	}

	bool FInteraction::Start()
	{
		if (State != EInteractState::Idle) return false;
		State = EInteractState::Talking;
		LineIndex = 0;
		StateTime = 0.0;
		QteFails = 0;
		bLastQteOk = false;
		return true;
	}

	bool FInteraction::PressInteract()
	{
		if (State != EInteractState::Talking) return false;
		if (LineIndex + 1 < NumLines())
		{
			++LineIndex;
			StateTime = 0.0;
			return true;
		}
		State = EInteractState::QTEPending;
		StateTime = 0.0;
		return true;
	}

	bool FInteraction::PressQte(bool bCorrectKey)
	{
		if (State != EInteractState::QTEPending) return false;
		if (!bCorrectKey)
		{
			++QteFails;
			return false;
		}
		State = EInteractState::QTEResult;
		StateTime = 0.0;
		bLastQteOk = true;
		return true;
	}

	void FInteraction::Advance(double DeltaSeconds)
	{
		StateTime += DeltaSeconds;
		if (State == EInteractState::QTEResult && StateTime >= 1.6)
		{
			State = EInteractState::Idle;
			LineIndex = 0;
			StateTime = 0.0;
		}
	}

	FString FInteraction::FaceSuffix() const
	{
		switch (State)
		{
		case EInteractState::Talking: return FString(TEXT("house_dialogue_talk01"));
		case EInteractState::QTEPending: return FString(TEXT("house_dialogue_happy01"));
		case EInteractState::QTEResult: return FString(TEXT("house_dialogue_smile01"));
		default: return FString(TEXT("house_dialogue_rest_idle01"));
		}
	}

	FString FInteraction::BodySuffix() const
	{
		if (State == EInteractState::Idle) return FString(TEXT("house_stand01"));
		if (State == EInteractState::QTEResult) return FString(TEXT("house_thank01"));
		return FString(TEXT("house_watchtv_idle01"));
	}

	bool FInteraction::bFaceLoop() const
	{
		return State != EInteractState::QTEResult;
	}

	const TCHAR* FInteraction::StateName() const
	{
		switch (State)
		{
		case EInteractState::Talking: return TEXT("talk");
		case EInteractState::QTEPending: return TEXT("qte");
		case EInteractState::QTEResult: return TEXT("qte_ok");
		default: return TEXT("idle");
		}
	}
}
