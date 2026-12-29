#include "CBJQCharacterSkin.h"
#include "CBJQCharacterUnit.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/PackageName.h"

static TAutoConsoleVariable<FString> CVarCBJQSkin(
	TEXT("r.CBJQ.Skin"),
	TEXT("0"),
	TEXT("Active outfit/skin variant per character: 0=base, index 1..N, skin id (e.g. skin01201) or variant name (e.g. girl001a). Command line -CBJQSkin=<token> overrides."),
	ECVF_Cheat);

namespace
{
	TSet<FString> GSkinWarnedTokens;
	const FString SkinRoot = TEXT("/Game/CBJQ/Characters");
}

const TArray<FCBJQSkinEntry>& FCBJQCharacterSkin::Entries()
{
	static const TArray<FCBJQSkinEntry> List = {
		{ TEXT("girl001"), TEXT("skin01102"), TEXT("girl001_02") },
		{ TEXT("girl001"), TEXT("skin01103"), TEXT("girl001_03") },
		{ TEXT("girl001"), TEXT("skin01201"), TEXT("girl001a") },
		{ TEXT("girl001"), TEXT("skin01202"), TEXT("girl001a_02") },
		{ TEXT("girl001"), TEXT("skin01203"), TEXT("girl001a_03") },
		{ TEXT("girl001"), TEXT("skin01301"), TEXT("girl001b") },
		{ TEXT("girl001"), TEXT("skin01302"), TEXT("girl001b_02") },
		{ TEXT("girl002"), TEXT("skin02102"), TEXT("girl002_02") },
		{ TEXT("girl002"), TEXT("skin02103"), TEXT("girl002_03") },
		{ TEXT("girl002"), TEXT("skin02104"), TEXT("girl002_04") },
		{ TEXT("girl002"), TEXT("skin02201"), TEXT("girl002a") },
		{ TEXT("girl002"), TEXT("skin02202"), TEXT("girl002a_02") },
		{ TEXT("girl002"), TEXT("skin02203"), TEXT("girl002a_03") },
		{ TEXT("girl002"), TEXT("skin02204"), TEXT("girl002a_04") },
		{ TEXT("girl002"), TEXT("skin02301"), TEXT("girl002b") },
		{ TEXT("girl002"), TEXT("skin02302"), TEXT("girl002b_02") },
		{ TEXT("girl002"), TEXT("skin02303"), TEXT("girl002b_03") },
		{ TEXT("girl007"), TEXT("skin07201"), TEXT("girl007a") },
		{ TEXT("girl007"), TEXT("skin07202"), TEXT("girl007a_02") },
		{ TEXT("girl007"), TEXT("skin07203"), TEXT("girl007a_04") },
		{ TEXT("girl007"), TEXT("skin07204"), TEXT("girl007a_05") },
		{ TEXT("girl020"), TEXT("skin20102"), TEXT("girl020_02") },
		{ TEXT("girl020"), TEXT("skin20103"), TEXT("girl020_03") },
		{ TEXT("girl020"), TEXT("skin20104"), TEXT("girl020_04") },
		{ TEXT("girl020"), TEXT("skin20201"), TEXT("girl020a") },
		{ TEXT("girl020"), TEXT("skin20202"), TEXT("girl020a_02") },
	};
	return List;
}

FString FCBJQCharacterSkin::NormalizeToken(const FString& Raw)
{
	FString T = Raw;
	T.TrimStartAndEndInline();
	T.ToLowerInline();
	if (T == TEXT("base") || T == TEXT("none") || T == TEXT("off") || T == TEXT("default"))
	{
		T = TEXT("0");
	}
	return T;
}

FString FCBJQCharacterSkin::GetActiveToken()
{
	FString Token;
	if (FParse::Value(FCommandLine::Get(), TEXT("CBJQSkin="), Token))
	{
		return NormalizeToken(Token);
	}
	FString CV = CVarCBJQSkin.GetValueOnAnyThread();
	return NormalizeToken(CV);
}

FString FCBJQCharacterSkin::MatchGirl(const FString& BoundCharacterId)
{
	// Longest / most specific tokens first so girl001 never matches girl0011-style ids by accident.
	for (const TCHAR* G : { TEXT("girl001"), TEXT("girl002"), TEXT("girl007"), TEXT("girl020") })
	{
		if (BoundCharacterId.Contains(G, ESearchCase::IgnoreCase)) return FString(G);
	}
	return FString();
}

int32 FCBJQCharacterSkin::VariantIndexForGirl(const FString& GirlId, const FString& TokenIn)
{
	const FString Token = NormalizeToken(TokenIn);
	if (Token.IsEmpty() || Token == TEXT("0"))
	{
		return 0;
	}
	if (Token.IsNumeric())
	{
		const int32 Idx = FCString::Atoi(*Token);
		int32 Count = 0;
		for (const FCBJQSkinEntry& E : Entries()) { if (GirlId.Equals(E.Girl, ESearchCase::IgnoreCase)) ++Count; }
		return (Idx >= 1 && Idx <= Count) ? Idx : INDEX_NONE;
	}
	int32 Index = 0;
	for (const FCBJQSkinEntry& E : Entries())
	{
		if (!GirlId.Equals(E.Girl, ESearchCase::IgnoreCase)) continue;
		++Index;
		if (Token.Equals(E.SkinId, ESearchCase::IgnoreCase) || Token.Equals(E.Variant, ESearchCase::IgnoreCase))
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

FString FCBJQCharacterSkin::VariantForIndex(const FString& GirlId, int32 Index)
{
	if (Index <= 0) return FString();
	int32 Cursor = 0;
	for (const FCBJQSkinEntry& E : Entries())
	{
		if (!GirlId.Equals(E.Girl, ESearchCase::IgnoreCase)) continue;
		++Cursor;
		if (Cursor == Index) return FString(E.Variant);
	}
	return FString();
}

bool FCBJQCharacterSkin::IsValidTokenForGirl(const FString& GirlId, const FString& Token)
{
	return VariantIndexForGirl(GirlId, Token) != INDEX_NONE;
}

FString FCBJQCharacterSkin::ResolveTokenForGirl(const FString& GirlIdIn, const FString& TokenIn, bool bLogWarnings)
{
	const FString Girl = MatchGirl(GirlIdIn);
	if (Girl.IsEmpty()) return FString();
	const FString Token = NormalizeToken(TokenIn);
	if (Token.IsEmpty() || Token == TEXT("0")) return FString();
	const int32 Index = VariantIndexForGirl(Girl, Token);
	if (Index == INDEX_NONE)
	{
		if (bLogWarnings)
		{
			const FString Key = Girl + TEXT(":") + Token;
			if (!GSkinWarnedTokens.Contains(Key))
			{
				GSkinWarnedTokens.Add(Key);
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_SKIN_INVALID girl=%s token=%s; falling back to base outfit"), *Girl, *Token);
			}
		}
		return FString();
	}
	return VariantForIndex(Girl, Index);
}

FString FCBJQCharacterSkin::GetVariantForGirl(const FString& GirlId)
{
	// Unit-aware: r.CBJQ.Unit selects the unit (形态), r.CBJQ.Skin only selects an outfit (时装) inside that unit.
	return FCBJQCharacterUnit::GetActiveVariantForGirl(GirlId);
}

void FCBJQCharacterSkin::ResetWarnings()
{
	GSkinWarnedTokens.Reset();
}

FString FCBJQCharacterSkin::SkinDir(const FString& Girl, const FString& Variant)
{
	return SkinRoot / Girl / TEXT("Skins") / Variant;
}

static FString SkinObjPath(const FString& PackagePath)
{
	const FString Name = FPackageName::GetLongPackageAssetName(PackagePath);
	return PackagePath + TEXT(".") + Name;
}

FString FCBJQCharacterSkin::BodyMeshPath(const FString& Girl, const FString& Variant)
{
	return SkinObjPath(SkinDir(Girl, Variant) / TEXT("Meshes") / (Variant + TEXT("_Body")));
}

FString FCBJQCharacterSkin::FaceMeshPath(const FString& Girl, const FString& Variant)
{
	return SkinObjPath(SkinDir(Girl, Variant) / TEXT("Meshes") / (Variant + TEXT("_Face")));
}

FString FCBJQCharacterSkin::MatDir(const FString& Girl, const FString& Variant)
{
	return SkinDir(Girl, Variant) / TEXT("Materials");
}

FString FCBJQCharacterSkin::BodyAnimPath(const FString& Girl, const FString& Variant, const FString& Suffix)
{
	return SkinObjPath(SkinDir(Girl, Variant) / TEXT("Anims") / TEXT("Body") / (Variant + TEXT("_") + Suffix));
}

FString FCBJQCharacterSkin::FaceAnimPath(const FString& Girl, const FString& Variant, const FString& Suffix)
{
	FString AssetName = Variant + TEXT("_");
	if (Suffix.Equals(TEXT("a_stand01"), ESearchCase::IgnoreCase))
	{
		AssetName += TEXT("a_stand01");
	}
	else if (Suffix.StartsWith(TEXT("gacha_"), ESearchCase::IgnoreCase))
	{
		AssetName += Suffix;
	}
	else
	{
		AssetName += TEXT("dlg_") + Suffix;
	}
	return SkinObjPath(SkinDir(Girl, Variant) / TEXT("Anims") / TEXT("Face") / AssetName);
}

FString FCBJQCharacterSkin::RemapBodyPath(const FString& GirlId, const FString& BasePath, const FString& Suffix, bool bLegacy)
{
	const FString Girl = MatchGirl(GirlId);
	if (Girl.IsEmpty()) return BasePath;
	const FString Variant = GetVariantForGirl(Girl);
	if (Variant.IsEmpty()) return BasePath;
	return BodyAnimPath(Girl, Variant, Suffix);
}

FString FCBJQCharacterSkin::RemapFacePath(const FString& GirlId, const FString& BasePath, const FString& Suffix, bool bLegacy)
{
	const FString Girl = MatchGirl(GirlId);
	if (Girl.IsEmpty()) return BasePath;
	const FString Variant = GetVariantForGirl(Girl);
	if (Variant.IsEmpty()) return BasePath;
	return FaceAnimPath(Girl, Variant, Suffix);
}
