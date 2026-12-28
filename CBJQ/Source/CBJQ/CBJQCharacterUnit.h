#pragma once

#include "CoreMinimal.h"

/** One outfit (cardskin row) inside a character unit. Variant "" = the base character assets (no Skins/ folder). */
struct FCBJQOutfitDef
{
	const TCHAR* SkinId;
	const TCHAR* NameZh;
	const TCHAR* NameEn;
	const TCHAR* Variant;
};

/** One character unit (原版“形态”): an independent operator form with its own skins/outfits, skills, icons and (optional) weapon. */
struct FCBJQUnitDef
{
	const TCHAR* UnitId;
	const TCHAR* DisplayNameZh;
	const TCHAR* DisplayNameEn;
	const TCHAR* GirlId;      // asset family: girl001 / girl002 / girl007 / girl020
	int32 SlotIndex;          // team slot whose family this unit belongs to (0..3)
	const TCHAR* BaseSkinId;  // default outfit skin id (cardskin)
	const TCHAR* WeaponMesh;  // empty = inherit the slot's base weapon
	const TCHAR* WeaponMat;
	const TCHAR* NormalSkillId;
	const TCHAR* BurstSkillId;
	const TCHAR* SupportSkillId;
	int32 OutfitBegin;        // range in Outfits() (outfits[OutfitBegin] is always the unit base outfit)
	int32 OutfitCount;
};

/**
 * Unit (形态) + Outfit (时装) two-layer resolution.
 *   -CBJQUnit=<unitId|display name|index> / r.CBJQ.Unit  selects the unit of a slot; index 0 = slot default unit.
 *   -CBJQSkin=<skinId|variant|index>      / r.CBJQ.Skin  selects an outfit ONLY inside the active unit.
 * Legacy compatibility: when no explicit unit token is set, an outfit token that names a skin id or variant of another
 * unit of the same family adopts that unit (old r.CBJQ.Skin=skin01201 / girl001a still works). Invalid or cross-unit
 * outfit tokens warn once (CBJQ_SKIN_INVALID / CBJQ_SKIN_CROSS_UNIT) and fall back to the unit's base outfit.
 */
class CBJQ_API FCBJQCharacterUnit
{
public:
	struct FResolved
	{
		const FCBJQUnitDef* Unit = nullptr;
		const FCBJQOutfitDef* Outfit = nullptr;
	};

	static const TArray<FCBJQUnitDef>& AllUnits();
	static const TArray<FCBJQOutfitDef>& Outfits();
	static TArray<FCBJQOutfitDef> OutfitsOf(const FCBJQUnitDef& Unit);
	static const FCBJQUnitDef* FindUnit(const FString& UnitIdOrName);
	static const FCBJQUnitDef* DefaultUnitForGirl(const FString& GirlId);
	static const FCBJQUnitDef* FindUnitByOutfitToken(const FString& GirlId, const FString& Token, const FCBJQOutfitDef** OutOutfit = nullptr);

	static FString IconEPath(const FCBJQUnitDef& Unit);
	static FString IconQPath(const FCBJQUnitDef& Unit);
	static FString PortraitPath(const FCBJQUnitDef& Unit);

	static FString NormalizeToken(const FString& Raw);
	static FString GetActiveUnitToken();
	static FString GetActiveOutfitToken();
	static void ResetWarnings();
	static FResolved ResolveForGirl(const FString& GirlId, const FString& UnitToken, const FString& OutfitToken, bool bLogWarnings = true);
	static FResolved GetActiveForGirl(const FString& GirlId);
	/** Variant directory name of the active unit+outfit; empty = base assets (no Skins folder). */
	static FString GetActiveVariantForGirl(const FString& GirlId);
};
