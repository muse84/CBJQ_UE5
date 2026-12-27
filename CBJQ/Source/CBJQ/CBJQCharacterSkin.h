#pragma once

#include "CoreMinimal.h"

/** One outfit / skin variant entry (skin id <-> asset variant directory). */
struct FCBJQSkinEntry
{
	const TCHAR* Girl;
	const TCHAR* SkinId;
	const TCHAR* Variant;
};

/**
 * Outfit/skin variant resolver (Task: character skins).
 * Active token comes from command line -CBJQSkin=<skin_id|variant|index> or the CVar r.CBJQ.Skin.
 * Index 0 is the default (base) outfit of each girl; 1..N follow the entry table order per girl.
 * Unknown tokens / indexes log one warning and fall back to the base outfit.
 * Imported assets live under /Game/CBJQ/Characters/<girl>/Skins/<variant>/.
 */
class CBJQ_API FCBJQCharacterSkin
{
public:
	static const TArray<FCBJQSkinEntry>& Entries();
	static FString NormalizeToken(const FString& Raw);
	static FString GetActiveToken();
	/** Returns the matched girl token (girl001/girl002/girl007) or empty when BoundId matches none. */
	static FString MatchGirl(const FString& BoundCharacterId);
	/** Resolve a token for one girl. Returns empty for base/0, the variant name when matched, and also empty (with a warning) when invalid. */
	static FString ResolveTokenForGirl(const FString& GirlId, const FString& Token, bool bLogWarnings = true);
	static bool IsValidTokenForGirl(const FString& GirlId, const FString& Token);
	/** Variant index within the girl: 0 = base, 1..N = table order, INDEX_NONE = invalid token. */
	static int32 VariantIndexForGirl(const FString& GirlId, const FString& Token);
	static FString VariantForIndex(const FString& GirlId, int32 Index);
	static FString GetVariantForGirl(const FString& GirlId);
	static void ResetWarnings();

	static FString SkinDir(const FString& Girl, const FString& Variant);
	static FString BodyMeshPath(const FString& Girl, const FString& Variant);
	static FString FaceMeshPath(const FString& Girl, const FString& Variant);
	static FString MatDir(const FString& Girl, const FString& Variant);
	static FString BodyAnimPath(const FString& Girl, const FString& Variant, const FString& Suffix);
	static FString FaceAnimPath(const FString& Girl, const FString& Variant, const FString& Suffix);
	/** Remap a base anim asset path to the active skin variant when one is selected; returns BasePath otherwise. */
	static FString RemapBodyPath(const FString& GirlId, const FString& BasePath, const FString& Suffix, bool bLegacy);
	static FString RemapFacePath(const FString& GirlId, const FString& BasePath, const FString& Suffix, bool bLegacy);
};
