#include "CBJQMainMenu.h"
#include "CBJQCharacterUnit.h"

namespace CBJQMain
{
	FString LobbyMapPath() { return TEXT("/Game/Maps/L_Main"); }
	FString LoginMapPath() { return TEXT("/Game/Maps/L_Login"); }
	FString MissionMapPath() { return TEXT("/Game/Maps/L_M5_Mission"); }
	FString HouseMapPath() { return TEXT("/Game/Maps/L_House_Girl001"); }

	const TCHAR* ActionLabel(EAction Action)
	{
		switch (Action)
		{
		case EAction::Level: return TEXT("作战");
		case EAction::Role: return TEXT("角色");
		case EAction::Dorm: return TEXT("宿舍");
		case EAction::Mission: return TEXT("任务");
		case EAction::Bag: return TEXT("背包");
		case EAction::Handbook: return TEXT("图鉴");
		case EAction::Shop: return TEXT("商城");
		case EAction::Gacha: return TEXT("抽卡");
		case EAction::Setting: return TEXT("设置");
		case EAction::Mail: return TEXT("邮件");
		case EAction::Notice: return TEXT("公告");
		case EAction::Friend: return TEXT("好友");
		case EAction::Formation: return TEXT("编队");
		case EAction::DLCCard: return TEXT("DLC");
		case EAction::Banner: return TEXT("活动");
		case EAction::ReturnAct: return TEXT("归途道标");
		case EAction::NewTask: return TEXT("新任务");
		default: return TEXT("");
		}
	}

	const TCHAR* ActionKey(EAction Action)
	{
		switch (Action)
		{
		case EAction::Level: return TEXT("level");
		case EAction::Role: return TEXT("role");
		case EAction::Dorm: return TEXT("dorm");
		case EAction::Mission: return TEXT("mission");
		case EAction::Bag: return TEXT("bag");
		case EAction::Handbook: return TEXT("handbook");
		case EAction::Shop: return TEXT("shop");
		case EAction::Gacha: return TEXT("gacha");
		case EAction::Setting: return TEXT("setting");
		case EAction::Mail: return TEXT("mail");
		case EAction::Notice: return TEXT("notice");
		case EAction::NewTask: return TEXT("newtask");
		default: return TEXT("none");
		}
	}

	int32 NumUnits()
	{
		return FCBJQCharacterUnit::AllUnits().Num();
	}

	int32 WrapIndex(int32 Index, int32 Delta, int32 Count)
	{
		if (Count <= 0) return 0;
		int32 N = (Index + Delta) % Count;
		if (N < 0) N += Count;
		return N;
	}

	int32 FindUnitIndex(const FString& Token)
	{
		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		FString T = Token;
		T.TrimStartAndEndInline();
		if (T.IsEmpty()) return INDEX_NONE;
		if (T.IsNumeric())
		{
			const int32 Idx = FCString::Atoi(*T);
			return (Idx >= 0 && Idx < Units.Num()) ? Idx : INDEX_NONE;
		}
		const FCBJQUnitDef* U = FCBJQCharacterUnit::FindUnit(T);
		if (!U) return INDEX_NONE;
		for (int32 i = 0; i < Units.Num(); ++i)
		{
			if (Units[i].UnitId == U->UnitId) return i;
		}
		return INDEX_NONE;
	}

	int32 FindOutfitIndex(int32 UnitIndex, const FString& TokenIn)
	{
		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
		if (!Units.IsValidIndex(UnitIndex)) return INDEX_NONE;
		const FCBJQUnitDef& U = Units[UnitIndex];
		if (!Outfits.IsValidIndex(U.OutfitBegin)) return INDEX_NONE;
		FString T = TokenIn;
		T.TrimStartAndEndInline();
		if (T.IsEmpty() || T == TEXT("0")) return U.OutfitBegin;
		if (T.IsNumeric())
		{
			const int32 Local = FCString::Atoi(*T);
			return (Local >= 0 && Local < U.OutfitCount) ? U.OutfitBegin + Local : U.OutfitBegin;
		}
		for (int32 i = U.OutfitBegin; i < U.OutfitBegin + U.OutfitCount && Outfits.IsValidIndex(i); ++i)
		{
			const FCBJQOutfitDef& O = Outfits[i];
			if (T.Equals(O.SkinId, ESearchCase::IgnoreCase) || T.Equals(O.NameZh, ESearchCase::IgnoreCase)
				|| T.Equals(O.NameEn, ESearchCase::IgnoreCase)
				|| (!FString(O.Variant).IsEmpty() && T.Equals(O.Variant, ESearchCase::IgnoreCase)))
			{
				return i;
			}
		}
		// cross-unit / unknown token stays on the unit's base outfit
		return U.OutfitBegin;
	}

	int32 ClampOutfitIndex(int32 UnitIndex, int32 GlobalOutfitIndex)
	{
		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		if (!Units.IsValidIndex(UnitIndex)) return INDEX_NONE;
		const FCBJQUnitDef& U = Units[UnitIndex];
		if (U.OutfitCount <= 0) return INDEX_NONE;
		const int32 Lo = U.OutfitBegin;
		const int32 Hi = U.OutfitBegin + U.OutfitCount - 1;
		if (GlobalOutfitIndex < Lo || GlobalOutfitIndex > Hi) return U.OutfitBegin;
		return GlobalOutfitIndex;
	}

	int32 StepOutfitIndex(int32 UnitIndex, int32 CurrentGlobal, int32 Delta)
	{
		const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
		if (!Units.IsValidIndex(UnitIndex)) return INDEX_NONE;
		const FCBJQUnitDef& U = Units[UnitIndex];
		if (U.OutfitCount <= 0) return INDEX_NONE;
		const int32 Cur = ClampOutfitIndex(UnitIndex, CurrentGlobal) - U.OutfitBegin;
		const int32 Local = WrapIndex(Cur, Delta, U.OutfitCount);
		return U.OutfitBegin + Local;
	}

	FString BodyIdleSuffixFor(const FString& GirlId)
	{
		if (GirlId.Contains(TEXT("girl020"))) return TEXT("base_idle01");
		return TEXT("show_stand01");
	}

	FString FaceIdleSuffixFor(const FString& GirlId)
	{
		if (GirlId.Contains(TEXT("girl020"))) return TEXT("a_stand01");
		return TEXT("dlg_rest_idle01");
	}

	TArray<FString> TouchAnimSuffixesFor(const FString& GirlId)
	{
		TArray<FString> R;
		if (GirlId.Contains(TEXT("girl020")))
		{
			R = { TEXT("base_idle01"), TEXT("base_idle02") };
			return R;
		}
		R = { TEXT("show_stand01"), TEXT("show_idle01"), TEXT("base_idle01") };
		if (GirlId.Contains(TEXT("girl001")))
		{
			R.Add(TEXT("house_stand01"));
			R.Add(TEXT("ui_shy01"));
		}
		return R;
	}

	FMainLayout MakeMainLayout(const FVector2D& Size, int32 UnitIndex)
	{
		FMainLayout L;
		// v5: original umg_main.lua layout on the 1920x1080 reference canvas (see Evidence/m6/mainmenu/v5/dump_probe.md),
		// uniform-scaled by viewport height.
		L.S = FMath::Max(0.25f, static_cast<float>(Size.Y) / 1080.f);
		const float S = L.S;
		auto R = [S](float X, float Y, float W, float H) { return FBox2D(FVector2D(X * S, Y * S), FVector2D((X + W) * S, (Y + H) * S)); };

		L.TopBar = R(0.f, 0.f, 1920.f, 98.f);
		L.TouchZone = R(300.f, 280.f, 820.f, 660.f); // board character is now centre-left (~x 690)

		auto Add = [&L](EAction A, float X, float Y, float W, float H, int32 Index = INDEX_NONE)
		{
			FButtonHit B;
			B.Action = A;
			B.Index = Index;
			B.Box = FBox2D(FVector2D(X * L.S, Y * L.S), FVector2D((X + W) * L.S, (Y + H) * L.S));
			L.Buttons.Add(B);
		};
		// PanelLeft (0,0,558,1082): top icon row Mail/Notice + activity banner (MainActivity).
		Add(EAction::Notice, 28.f, 361.f, 166.f, 97.f);
		Add(EAction::Mail, 199.f, 361.f, 162.f, 97.f);
		Add(EAction::NewTask, 43.f, 632.f, 472.f, 88.f);
		// PanelRight (1161,0,718,1080): task strip, battle panel, welfare, base/role, bottom row.
		Add(EAction::Mission, 1235.f, 176.f, 631.f, 98.f);
		Add(EAction::Level, 1402.f, 365.f, 455.f, 140.f);
		Add(EAction::Gacha, 1345.f, 580.f, 512.f, 128.f);
		Add(EAction::Dorm, 1411.f, 736.f, 206.f, 76.f);
		Add(EAction::Role, 1651.f, 736.f, 206.f, 76.f);
		Add(EAction::Handbook, 1263.f, 983.f, 194.f, 65.f);
		Add(EAction::Bag, 1461.f, 983.f, 194.f, 65.f);
		Add(EAction::Shop, 1656.f, 983.f, 194.f, 65.f);
		Add(EAction::Setting, 1788.f, 5.f, 110.f, 84.f);

		// Role / outfit panel rebuilt from umg_role (1920x1080): full-screen light screen.
		L.RolePanel = R(0.f, 0.f, 1920.f, 1080.f);
		L.RolePanelClose = R(232.f, 959.f, 170.f, 84.f); // BtnFold
		const int32 NUnits = NumUnits();
		for (int32 i = 0; i < NUnits; ++i)
		{
			const int32 Row = i / 2;
			const int32 Col = i % 2;
			FButtonHit B;
			B.Action = EAction::UnitCard;
			B.Index = i;
			const int32 Col2 = i % 2;
			B.Box = R(46.f + Col2 * 126.f, 124.f + (i / 2) * 126.f, 120.f, 118.f);
			L.UnitCards.Add(B);
		}
		if (FCBJQCharacterUnit::AllUnits().IsValidIndex(UnitIndex))
		{
			const FCBJQUnitDef& U = FCBJQCharacterUnit::AllUnits()[UnitIndex];
			for (int32 k = 0; k < U.OutfitCount && k < 4; ++k)
			{
				FButtonHit B;
				B.Action = EAction::OutfitRow;
				B.Index = U.OutfitBegin + k;
				B.Box = R(320.f, 214.f + k * 88.f, 380.f, 66.f);
				L.OutfitRows.Add(B);
			}
		}

		// Settings (umg_setup layout): dimmed full screen + left category column + right panel.
		L.SettingPanel = R(380.f, 140.f, 1480.f, 860.f);
		L.SettingClose = R(1838.f, 34.f, 66.f, 66.f);
		L.DialogBack = R(440.f, 520.f, 1000.f, 84.f);
		L.DialogQuit = R(440.f, 630.f, 1000.f, 84.f);
		return L;
	}

	EAction HitTestMain(const FMainLayout& L, const FVector2D& Local)
	{
		for (const FButtonHit& B : L.Buttons)
		{
			if (B.Box.IsInside(Local)) return B.Action;
		}
		return EAction::None;
	}

	int32 HitTestRolePanel(const FMainLayout& L, const FVector2D& Local, EAction& OutAction)
	{
		OutAction = EAction::None;
		if (L.RolePanelClose.IsInside(Local)) { OutAction = EAction::PanelClose; return INDEX_NONE; }
		if (!L.RolePanel.IsInside(Local)) return INDEX_NONE;
		for (const FButtonHit& B : L.UnitCards)
		{
			if (B.Box.IsInside(Local)) { OutAction = EAction::UnitCard; return B.Index; }
		}
		for (const FButtonHit& B : L.OutfitRows)
		{
			if (B.Box.IsInside(Local)) { OutAction = EAction::OutfitRow; return B.Index; }
		}
		return INDEX_NONE;
	}

	int32 HitTestSettings(const FMainLayout& L, const FVector2D& Local)
	{
		if (L.SettingClose.IsInside(Local)) return 2;
		if (!L.SettingPanel.IsInside(Local)) return -1;
		if (L.DialogBack.IsInside(Local)) return 0;
		if (L.DialogQuit.IsInside(Local)) return 1;
		return -1;
	}
}
