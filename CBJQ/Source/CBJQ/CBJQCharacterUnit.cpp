#include "CBJQCharacterUnit.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

static TAutoConsoleVariable<FString> CVarCBJQUnit(
	TEXT("r.CBJQ.Unit"),
	TEXT("0"),
	TEXT("Active character unit/form per slot: 0=slot default, index 1..N, unit id (girl001a) or display name (辉夜 / 安卡希雅-辉夜). Command line -CBJQUnit=<token> overrides."),
	ECVF_Cheat);

namespace
{
	TSet<FString> GUnitWarned;

	struct FUnitTables
	{
		TArray<FCBJQOutfitDef> Outfits;
		TArray<FCBJQUnitDef> Units;
		FUnitTables()
		{
			Outfits = {
				// girl001 安卡希雅 (0..2)
				{ TEXT("skin01101"), TEXT("安卡希雅"), TEXT("Acacia"), TEXT("") },
				{ TEXT("skin01102"), TEXT("不灭榜首"), TEXT("Unbeatable Rank"), TEXT("girl001_02") },
				{ TEXT("skin01103"), TEXT("叶荫闲趣"), TEXT("Idle Cooldown"), TEXT("girl001_03") },
				// girl001a 安卡希雅-辉夜 (3..5)
				{ TEXT("skin01201"), TEXT("辉夜"), TEXT("Kaguya"), TEXT("girl001a") },
				{ TEXT("skin01202"), TEXT("次元追忆"), TEXT("Dimensional Memory"), TEXT("girl001a_02") },
				{ TEXT("skin01203"), TEXT("东流映荷"), TEXT("Allure of Lotus"), TEXT("girl001a_03") },
				// girl001b 安卡希雅-时之重奏 (6..7)
				{ TEXT("skin01301"), TEXT("时之重奏"), TEXT("Chrono Echo"), TEXT("girl001b") },
				{ TEXT("skin01302"), TEXT("缘音回响"), TEXT("Echo of Destiny"), TEXT("girl001b_02") },
				// girl002 里芙 (8..11)
				{ TEXT("skin02101"), TEXT("里芙"), TEXT("Lyfe"), TEXT("") },
				{ TEXT("skin02102"), TEXT("星宇巡游"), TEXT("Interstellar Voyager"), TEXT("girl002_02") },
				{ TEXT("skin02103"), TEXT("归航一心"), TEXT("Devoted Voyager"), TEXT("girl002_03") },
				{ TEXT("skin02104"), TEXT("不灭银星"), TEXT("Unbreakable Silver"), TEXT("girl002_04") },
				// girl002a 里芙-狂猎 (12..15)
				{ TEXT("skin02201"), TEXT("狂猎"), TEXT("Wild Hunt"), TEXT("girl002a") },
				{ TEXT("skin02202"), TEXT("宵宴绯盏"), TEXT("Nightfall Scarlet"), TEXT("girl002a_02") },
				{ TEXT("skin02203"), TEXT("霜舞盛典"), TEXT("Ice Dancer"), TEXT("girl002a_03") },
				{ TEXT("skin02204"), TEXT("街头规则"), TEXT("Street Code"), TEXT("girl002a_04") },
				// girl002b 里芙-无限之视 (16..18)
				{ TEXT("skin02301"), TEXT("无限之视"), TEXT("Infinite Sight"), TEXT("girl002b") },
				{ TEXT("skin02302"), TEXT("爱意凝晶"), TEXT("Frozen in Love"), TEXT("girl002b_02") },
				{ TEXT("skin02303"), TEXT("引风飒意"), TEXT("Ride the Breeze"), TEXT("girl002b_03") },
				// girl007 琴诺 (19)
				{ TEXT("skin07101"), TEXT("琴诺"), TEXT("Cherno"), TEXT("") },
				// girl007a 琴诺-悖谬 (20..23)
				{ TEXT("skin07201"), TEXT("悖谬"), TEXT("Enigma"), TEXT("girl007a") },
				{ TEXT("skin07202"), TEXT("见习侍奉"), TEXT("Apprentice Maid"), TEXT("girl007a_02") },
				{ TEXT("skin07203"), TEXT("静聆潮韵"), TEXT("Tidal Whispers"), TEXT("girl007a_04") },
				{ TEXT("skin07204"), TEXT("清荷雅弈"), TEXT("Dual Tranquility"), TEXT("girl007a_05") },
				// girl020 卜卜-小天师 (24..27)
				{ TEXT("skin20101"), TEXT("卜卜-小天师"), TEXT("Bubu - The Geomancer"), TEXT("") },
				{ TEXT("skin20102"), TEXT("元气愈养"), TEXT("Vitality Checkup"), TEXT("girl020_02") },
				{ TEXT("skin20103"), TEXT("畅饮狂欢"), TEXT("Fizzy Revelry"), TEXT("girl020_03") },
				{ TEXT("skin20104"), TEXT("雨沁轻衫"), TEXT("Drizzle Gossamer"), TEXT("girl020_04") },
				// girl020a 卜卜-灵鉴 (28..29)
				{ TEXT("skin20201"), TEXT("卜卜-灵鉴"), TEXT("Bubu - Specular Soul"), TEXT("girl020a") },
				{ TEXT("skin20202"), TEXT("绮恋星灵"), TEXT("Heartspell Magic"), TEXT("girl020a_02") },
			};
			Units = {
				{ TEXT("girl001"), TEXT("安卡希雅"), TEXT("Acacia"), TEXT("girl001"), 0, TEXT("skin01101"),
					TEXT("/Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon"), TEXT("/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst"),
					TEXT("1001101"), TEXT("1001301"), TEXT("1001401"), 0, 3 },
				{ TEXT("girl001a"), TEXT("安卡希雅-辉夜"), TEXT("Acacia - Kaguya"), TEXT("girl001"), 0, TEXT("skin01201"),
					TEXT(""), TEXT(""), TEXT("1101101"), TEXT("1101301"), TEXT("1101401"), 3, 3 },
				{ TEXT("girl001b"), TEXT("安卡希雅-时之重奏"), TEXT("Acacia - Chrono Echo"), TEXT("girl001"), 0, TEXT("skin01301"),
					TEXT("/Game/CBJQ/Weapons/WP10A/SM_WP10A_Weapon"), TEXT("/Game/CBJQ/Weapons/WP10A/Materials/MI_wp10a_a001a_s_inst"), TEXT("1201101"), TEXT("1201301"), TEXT("1201401"), 6, 2 },
				{ TEXT("girl002"), TEXT("里芙"), TEXT("Lyfe"), TEXT("girl002"), 1, TEXT("skin02101"),
					TEXT("/Game/CBJQ/Operators/girl002/Weapons/SM_girl002_Weapon"), TEXT("/Game/CBJQ/Operators/Materials/MI_wp01a_a001a_inst"),
					TEXT("1002201"), TEXT("1002301"), TEXT("1002401"), 8, 4 },
				{ TEXT("girl002a"), TEXT("里芙-狂猎"), TEXT("Lyfe - Wild Hunt"), TEXT("girl002"), 1, TEXT("skin02201"),
					TEXT(""), TEXT(""), TEXT("1102101"), TEXT("1102301"), TEXT("1102401"), 12, 4 },
				{ TEXT("girl002b"), TEXT("里芙-无限之视"), TEXT("Lyfe - Infinite Sight"), TEXT("girl002"), 1, TEXT("skin02301"),
					TEXT("/Game/CBJQ/Weapons/WP07A/SM_WP07A_Weapon"), TEXT("/Game/CBJQ/Weapons/WP07A/Materials/MI_wp07a_a001a_inst"), TEXT("1202101"), TEXT("1202301"), TEXT("1202401"), 16, 3 },
				{ TEXT("girl007"), TEXT("琴诺"), TEXT("Cherno"), TEXT("girl007"), 2, TEXT("skin07101"),
					TEXT("/Game/CBJQ/Operators/girl007/Weapons/SM_girl007_Weapon"), TEXT("/Game/CBJQ/Operators/Materials/MI_wp01a_a001a_inst"),
					TEXT("1007201"), TEXT("1007301"), TEXT("1007401"), 19, 1 },
				{ TEXT("girl007a"), TEXT("琴诺-悖谬"), TEXT("Cherno - Enigma"), TEXT("girl007"), 2, TEXT("skin07201"),
					TEXT(""), TEXT(""), TEXT("1107101"), TEXT("1107301"), TEXT("1107401"), 20, 4 },
				{ TEXT("girl020"), TEXT("卜卜-小天师"), TEXT("Bubu - The Geomancer"), TEXT("girl020"), 3, TEXT("skin20101"),
					TEXT("/Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon"), TEXT("/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst"),
					TEXT("1020108"), TEXT("1020301"), TEXT("1020401"), 24, 4 },
				{ TEXT("girl020a"), TEXT("卜卜-灵鉴"), TEXT("Bubu - Specular Soul"), TEXT("girl020"), 3, TEXT("skin20201"),
					TEXT("/Game/CBJQ/Weapons/WP07A/SM_WP07A_Weapon"), TEXT("/Game/CBJQ/Weapons/WP07A/Materials/MI_wp07a_a001a_inst"), TEXT("1120101"), TEXT("1120301"), TEXT("1120401"), 28, 2 },
			};
		}
	};

	const FUnitTables& Tables()
	{
		static FUnitTables T;
		return T;
	}

	bool TokenIsBase(const FString& T)
	{
		return T.IsEmpty() || T == TEXT("0") || T == TEXT("base") || T == TEXT("default") || T == TEXT("none") || T == TEXT("off");
	}

	bool IsNumericToken(const FString& T)
	{
		if (T.IsEmpty()) return false;
		for (int32 i = 0; i < T.Len(); ++i)
		{
			if (!FChar::IsDigit(T[i])) return false;
		}
		return true;
	}

	void WarnOnce(const FString& Key, const FString& Msg)
	{
		if (GUnitWarned.Contains(Key)) return;
		GUnitWarned.Add(Key);
		UE_LOG(LogTemp, Warning, TEXT("%s"), *Msg);
	}

	FString MatchFamily(const FString& GirlIdIn)
	{
		for (const TCHAR* G : { TEXT("girl001"), TEXT("girl002"), TEXT("girl007"), TEXT("girl020") })
		{
			if (GirlIdIn.Contains(G, ESearchCase::IgnoreCase)) return FString(G);
		}
		return FString();
	}

	bool OutfitMatchesToken(const FCBJQOutfitDef& O, const FString& Token)
	{
		if (Token.IsEmpty()) return false;
		return Token.Equals(O.SkinId, ESearchCase::IgnoreCase) || Token.Equals(O.NameZh, ESearchCase::IgnoreCase)
			|| Token.Equals(O.NameEn, ESearchCase::IgnoreCase) || (!FString(O.Variant).IsEmpty() && Token.Equals(O.Variant, ESearchCase::IgnoreCase));
	}
}

const TArray<FCBJQOutfitDef>& FCBJQCharacterUnit::Outfits()
{
	return Tables().Outfits;
}

const TArray<FCBJQUnitDef>& FCBJQCharacterUnit::AllUnits()
{
	return Tables().Units;
}

TArray<FCBJQOutfitDef> FCBJQCharacterUnit::OutfitsOf(const FCBJQUnitDef& Unit)
{
	TArray<FCBJQOutfitDef> R;
	const TArray<FCBJQOutfitDef>& All = Outfits();
	for (int32 i = Unit.OutfitBegin; i < Unit.OutfitBegin + Unit.OutfitCount && All.IsValidIndex(i); ++i) R.Add(All[i]);
	return R;
}

FString FCBJQCharacterUnit::IconEPath(const FCBJQUnitDef& Unit) { return FString::Printf(TEXT("/Game/CBJQ/UI/T_Unit_%s_E"), Unit.UnitId); }
FString FCBJQCharacterUnit::IconQPath(const FCBJQUnitDef& Unit) { return FString::Printf(TEXT("/Game/CBJQ/UI/T_Unit_%s_Q"), Unit.UnitId); }
FString FCBJQCharacterUnit::PortraitPath(const FCBJQUnitDef& Unit) { return FString::Printf(TEXT("/Game/CBJQ/UI/T_UnitPortrait_%s"), Unit.UnitId); }

FString FCBJQCharacterUnit::NormalizeToken(const FString& Raw)
{
	FString T = Raw;
	T.TrimStartAndEndInline();
	T.ToLowerInline();
	return T;
}

const FCBJQUnitDef* FCBJQCharacterUnit::FindUnit(const FString& UnitIdOrNameRaw)
{
	const FString T = NormalizeToken(UnitIdOrNameRaw);
	if (T.IsEmpty() || TokenIsBase(T)) return nullptr;
	for (const FCBJQUnitDef& U : AllUnits())
	{
		if (T.Equals(U.UnitId, ESearchCase::IgnoreCase) || T.Equals(U.DisplayNameZh, ESearchCase::IgnoreCase)
			|| T.Equals(U.DisplayNameEn, ESearchCase::IgnoreCase)) return &U;
	}
	// short alias: suffix after '-' (e.g. "辉夜" / "kaguya" for 安卡希雅-辉夜); only when unique
	for (const FCBJQUnitDef& U : AllUnits())
	{
		const FString Zh(U.DisplayNameZh);
		const FString En(U.DisplayNameEn);
		if (Zh.Contains(TEXT("-")) && T.Equals(Zh.RightChop(Zh.Find(TEXT("-")) + 1), ESearchCase::IgnoreCase)) return &U;
		if (En.Contains(TEXT("-")) && T.Equals(En.RightChop(En.Find(TEXT("-")) + 1), ESearchCase::IgnoreCase)) return &U;
	}
	return nullptr;
}

const FCBJQUnitDef* FCBJQCharacterUnit::DefaultUnitForGirl(const FString& GirlIdIn)
{
	const FString Family = MatchFamily(GirlIdIn);
	if (Family.IsEmpty()) return nullptr;
	for (const FCBJQUnitDef& U : AllUnits())
	{
		if (Family.Equals(U.GirlId, ESearchCase::IgnoreCase) && FString(U.BaseSkinId) != TEXT("") && U.OutfitBegin >= 0)
		{
			// default unit = first unit listed for the family (its base outfit has empty Variant for the base families,
			// and the unit's own variant dir for non-base units such as girl001a)
			if (U.UnitId == *Family) return &U;
		}
	}
	for (const FCBJQUnitDef& U : AllUnits())
	{
		if (Family.Equals(U.GirlId, ESearchCase::IgnoreCase)) return &U;
	}
	return nullptr;
}

FString FCBJQCharacterUnit::GetActiveUnitToken()
{
	FString Token;
	if (FParse::Value(FCommandLine::Get(), TEXT("CBJQUnit="), Token))
	{
		return NormalizeToken(Token);
	}
	return NormalizeToken(CVarCBJQUnit.GetValueOnAnyThread());
}

FString FCBJQCharacterUnit::GetActiveOutfitToken()
{
	FString Token;
	if (FParse::Value(FCommandLine::Get(), TEXT("CBJQSkin="), Token))
	{
		return NormalizeToken(Token);
	}
	if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.Skin")))
	{
		return NormalizeToken(CV->GetString());
	}
	return FString(TEXT("0"));
}

void FCBJQCharacterUnit::ResetWarnings()
{
	GUnitWarned.Reset();
}

const FCBJQUnitDef* FCBJQCharacterUnit::FindUnitByOutfitToken(const FString& GirlIdIn, const FString& TokenIn, const FCBJQOutfitDef** OutOutfit)
{
	const FString Family = MatchFamily(GirlIdIn);
	const FString Token = NormalizeToken(TokenIn);
	if (Family.IsEmpty() || Token.IsEmpty() || TokenIsBase(Token) || IsNumericToken(Token)) return nullptr;
	for (const FCBJQUnitDef& U : AllUnits())
	{
		if (!Family.Equals(U.GirlId, ESearchCase::IgnoreCase)) continue;
		for (int32 i = U.OutfitBegin; i < U.OutfitBegin + U.OutfitCount; ++i)
		{
			const FCBJQOutfitDef& O = Outfits()[i];
			if (OutfitMatchesToken(O, Token))
			{
				if (OutOutfit) *OutOutfit = &O;
				return &U;
			}
		}
	}
	return nullptr;
}

FCBJQCharacterUnit::FResolved FCBJQCharacterUnit::ResolveForGirl(const FString& GirlIdIn, const FString& UnitTokenIn, const FString& OutfitTokenIn, bool bLogWarnings)
{
	FResolved R;
	const FString Family = MatchFamily(GirlIdIn);
	if (Family.IsEmpty()) return R;
	const FCBJQUnitDef* DefaultUnit = DefaultUnitForGirl(Family);
	const FString UnitTok = NormalizeToken(UnitTokenIn);
	const FString OutTok = NormalizeToken(OutfitTokenIn);

	TArray<const FCBJQUnitDef*> FamilyUnits;
	for (const FCBJQUnitDef& U : AllUnits()) if (Family.Equals(U.GirlId, ESearchCase::IgnoreCase)) FamilyUnits.Add(&U);

	const FCBJQUnitDef* Unit = DefaultUnit;
	const bool bUnitExplicit = !TokenIsBase(UnitTok);
	if (bUnitExplicit)
	{
		if (IsNumericToken(UnitTok))
		{
			const int32 Idx = FCString::Atoi(*UnitTok);
			if (Idx >= 0 && Idx < FamilyUnits.Num()) Unit = FamilyUnits[Idx];
			else if (bLogWarnings) WarnOnce(FString::Printf(TEXT("%s|unit|%s"), *Family, *UnitTok),
				FString::Printf(TEXT("CBJQ_UNIT_INVALID girl=%s token=%s; falling back to slot default unit %s"), *Family, *UnitTok, DefaultUnit ? DefaultUnit->UnitId : TEXT("?")));
		}
		else
		{
			const FCBJQUnitDef* Found = FindUnit(UnitTok);
			if (Found && Family.Equals(Found->GirlId, ESearchCase::IgnoreCase)) Unit = Found;
			else if (Found)
			{
				// token targets another slot's family: a single global -CBJQUnit applies only to the matching slot family
			}
			else if (bLogWarnings)
			{
				WarnOnce(FString::Printf(TEXT("%s|unit|%s"), *Family, *UnitTok),
					FString::Printf(TEXT("CBJQ_UNIT_INVALID girl=%s token=%s; falling back to slot default unit %s"), *Family, *UnitTok,
						DefaultUnit ? DefaultUnit->UnitId : TEXT("?")));
			}
		}
	}
	else if (!TokenIsBase(OutTok) && !IsNumericToken(OutTok))
	{
		// legacy compatibility: old r.CBJQ.Skin=<skin id / variant> selects the owning unit when no unit token is given
		const FCBJQOutfitDef* OwnerOutfit = nullptr;
		if (const FCBJQUnitDef* OwnerUnit = FindUnitByOutfitToken(Family, OutTok, &OwnerOutfit))
		{
			Unit = OwnerUnit;
		}
	}
	R.Unit = Unit;
	if (!Unit) return R;

	const TArray<FCBJQOutfitDef>& All = Outfits();
	const FCBJQOutfitDef& BaseOutfit = All[Unit->OutfitBegin];
	const FCBJQOutfitDef* Outfit = &BaseOutfit;
	if (TokenIsBase(OutTok))
	{
		Outfit = &BaseOutfit;
	}
	else if (IsNumericToken(OutTok))
	{
		const int32 Idx = FCString::Atoi(*OutTok);
		if (Idx >= 0 && Idx < Unit->OutfitCount) Outfit = &All[Unit->OutfitBegin + Idx];
		else if (bLogWarnings) WarnOnce(FString::Printf(TEXT("%s|outfit|%s"), Unit->UnitId, *OutTok),
			FString::Printf(TEXT("CBJQ_SKIN_INVALID unit=%s token=%s out of range; keeping base outfit %s"), Unit->UnitId, *OutTok, BaseOutfit.SkinId));
	}
	else
	{
		bool bFound = false;
		for (int32 i = Unit->OutfitBegin; i < Unit->OutfitBegin + Unit->OutfitCount; ++i)
		{
			if (OutfitMatchesToken(All[i], OutTok)) { Outfit = &All[i]; bFound = true; break; }
		}
		if (!bFound)
		{
			// Classify the miss: same-family other unit -> cross-unit warning; another slot family -> silently ignored
			// (one global -CBJQSkin token only addresses the slot family that owns it); no outfit anywhere -> invalid.
			const FCBJQOutfitDef* OtherOutfit = nullptr;
			const FCBJQUnitDef* OtherUnit = FindUnitByOutfitToken(Family, OutTok, &OtherOutfit);
			bool bOwnedByOtherFamily = false;
			if (!OtherUnit)
			{
				for (const FCBJQUnitDef& U : AllUnits())
				{
					if (Family.Equals(U.GirlId, ESearchCase::IgnoreCase)) continue;
					if (FindUnitByOutfitToken(U.GirlId, OutTok, nullptr)) { bOwnedByOtherFamily = true; break; }
				}
			}
			if (bLogWarnings && !bOwnedByOtherFamily)
			{
				if (OtherUnit)
				{
					WarnOnce(FString::Printf(TEXT("%s|%s|%s"), Unit->UnitId, *OutTok, TEXT("cross")),
						FString::Printf(TEXT("CBJQ_SKIN_CROSS_UNIT unit=%s outfit_token=%s belongs_to_unit=%s; keeping unit base outfit %s"),
							Unit->UnitId, *OutTok, OtherUnit->UnitId, BaseOutfit.SkinId));
				}
				else
				{
					WarnOnce(FString::Printf(TEXT("%s|%s|%s"), Unit->UnitId, *OutTok, TEXT("invalid")),
						FString::Printf(TEXT("CBJQ_SKIN_INVALID unit=%s outfit_token=%s unknown; keeping unit base outfit %s"),
							Unit->UnitId, *OutTok, BaseOutfit.SkinId));
				}
			}
		}
	}
	R.Unit = Unit;
	R.Outfit = Outfit;
	return R;
}

FCBJQCharacterUnit::FResolved FCBJQCharacterUnit::GetActiveForGirl(const FString& GirlId)
{
	return ResolveForGirl(GirlId, GetActiveUnitToken(), GetActiveOutfitToken(), true);
}

FString FCBJQCharacterUnit::GetActiveVariantForGirl(const FString& GirlId)
{
	const FResolved R = GetActiveForGirl(GirlId);
	return R.Outfit ? FString(R.Outfit->Variant) : FString();
}
