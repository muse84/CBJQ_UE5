#pragma once

#include "CoreMinimal.h"

/** Resolved house appearance for one character (RingLock gate + unit/outfit lookup). */
struct FCBJQHouseOutfitRes
{
	FString GirlId;
	FString UnitId;
	FString DisplayName;
	FString OutfitSkinId;
	FString OutfitName;
	FString Variant;
	bool bRingLockUnlocked = false;
	bool bFallbackBase = false;
	FString UnlockNote;
};

/** Pure logic for the house (dorm) scene: unlock table, dialogue/QTE state machine, map paths. */
namespace CBJQHouse
{
	const TCHAR* HouseMapPath();
	const TCHAR* MainMapPath();
	/** RingLock.girl001: unlocked once outfit 安卡希雅-时之重奏【缘音回响】(skin01302) is owned. */
	bool RingLockOutfitUnlocked(const FString& GirlId, const FString& OutfitSkinId);
	/** Default appearance: 安卡希雅-时之重奏 (girl001b) + 缘音回响 (skin01302 / variant girl001b_02) when unlocked; else slot base. */
	FCBJQHouseOutfitRes ResolveOutfit(const FString& GirlId, bool bOutfitUnlocked);
	/** Explicit baseline resolution for the locked case (girl001 安卡希雅 base outfit). */
	FCBJQHouseOutfitRes ResolveBaseOutfit(const FString& GirlId);
	FString HudLine(const FCBJQHouseOutfitRes& R);
	/** Map to open when entering the house for a girl id (only girl001 supported; others fall back to girl001). */
	FString EntryMapFor(const FString& GirlId);
	/** Map to return to from the house (main mission map). */
	FString BackMapPath();

	enum class EInteractState : uint8
	{
		Idle,
		Talking,
		QTEPending,
		QTEResult
	};

	/** Pure interaction state machine: Idle -> Talking (lines) -> QTEPending -> QTEResult -> Idle. */
	struct FInteraction
	{
		EInteractState State = EInteractState::Idle;
		int32 LineIndex = 0;
		double StateTime = 0.0;
		int32 QteFails = 0;
		bool bLastQteOk = false;

		static int32 NumLines();
		static FString LineText(int32 Index);
		static FString QtePromptKey();

		bool Start();                      // Idle -> Talking
		bool PressInteract();              // Talking -> next line / QTEPending
		bool PressQte(bool bCorrectKey);   // QTEPending -> QTEResult (correct) / stays (wrong)
		void Advance(double DeltaSeconds); // QTEResult auto-returns to Idle after 1.6s
		FString FaceSuffix() const;
		FString BodySuffix() const;
		bool bFaceLoop() const;
		const TCHAR* StateName() const;
	};
}
