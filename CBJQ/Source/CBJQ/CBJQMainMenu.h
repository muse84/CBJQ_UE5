#pragma once

#include "CoreMinimal.h"

/**
 * Offline main lobby (/Game/Maps/L_Main) pure logic: map targets, unit/outfit selection
 * (10 units + outfits grouped per unit), the original-style button layout and hit testing.
 * All functions are deterministic and unit-tested (CBJQ.Main.*).
 */
namespace CBJQMain
{
	enum class EAction : uint8
	{
		None,
		Level,      // 作战 -> /Game/Maps/L_M5_Mission
		Role,       // 角色 / 时装 panel
		Dorm,       // 宿舍 -> /Game/Maps/L_House_Girl001 (existing entry)
		Mission,    // 任务 (not open)
		Bag,        // 背包 (not open)
		Handbook,   // 图鉴 (not open)
		Shop,       // 商城 (not open)
		Gacha,      // 抽卡 (not open)
		Setting,    // 设置 panel (back to login / quit)
		Mail,       // 邮件 (not open)
		Notice,     // 公告 (not open)
		NewTask, Friend, Formation, DLCCard, Banner, ReturnAct,    // 新任务 (not open)
		PanelClose,
		UnitCard,   // Index = unit index
		OutfitRow,  // Index = global outfit index
		TouchRole,  // board character click -> next idle/interaction clip
		DialogBack,
		DialogQuit,
	};

	struct FButtonHit
	{
		EAction Action = EAction::None;
		int32 Index = INDEX_NONE;
		FBox2D Box;
	};

	struct FMainLayout
	{
		float S = 1.f;
		FBox2D TopBar;
		FBox2D TouchZone;
		TArray<FButtonHit> Buttons;
		FBox2D RolePanel;
		TArray<FButtonHit> UnitCards;
		TArray<FButtonHit> OutfitRows;
		FBox2D RolePanelClose;
		FBox2D SettingPanel;
		FBox2D SettingClose;
		FBox2D DialogBack;
		FBox2D DialogQuit;
	};

	/** Map targets. */
	FString LobbyMapPath();
	FString LoginMapPath();
	FString MissionMapPath();
	FString HouseMapPath();

	const TCHAR* ActionLabel(EAction Action);
	const TCHAR* ActionKey(EAction Action);

	/** Unit / outfit selection helpers (10 units, outfits grouped per unit via FCBJQCharacterUnit). */
	int32 NumUnits();
	int32 WrapIndex(int32 Index, int32 Delta, int32 Count);
	/** -1 when the token matches no unit; numeric token = index into AllUnits(). */
	int32 FindUnitIndex(const FString& Token);
	/** Global outfit index inside the unit's range; empty/invalid/cross-unit -> the unit's base outfit. */
	int32 FindOutfitIndex(int32 UnitIndex, const FString& Token);
	int32 ClampOutfitIndex(int32 UnitIndex, int32 GlobalOutfitIndex);
	int32 StepOutfitIndex(int32 UnitIndex, int32 CurrentGlobal, int32 Delta);

	/** Board character clip suffixes that exist under /Game/CBJQ/Characters/<girl>/Anims/(Body|Face). */
	FString BodyIdleSuffixFor(const FString& GirlId);
	FString FaceIdleSuffixFor(const FString& GirlId);
	TArray<FString> TouchAnimSuffixesFor(const FString& GirlId);

	/** 1600x900 design-space layout scaled uniformly by Size.Y/900. */
	FMainLayout MakeMainLayout(const FVector2D& Size, int32 UnitIndex);
	/** Main-screen buttons (no panels open). */
	EAction HitTestMain(const FMainLayout& L, const FVector2D& Local);
	/** Role/outfit panel hit test; returns the card/row index (or INDEX_NONE). */
	int32 HitTestRolePanel(const FMainLayout& L, const FVector2D& Local, EAction& OutAction);
	/** Settings dialog hit test; returns 0=back, 1=quit, 2=close, -1=none. */
	int32 HitTestSettings(const FMainLayout& L, const FVector2D& Local);
}
