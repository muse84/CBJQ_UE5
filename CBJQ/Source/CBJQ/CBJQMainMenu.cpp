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
		L.S = FMath::Max(0.25f, static_cast<float>(Size.Y) / 900.f);
		const float S = L.S;
		auto R = [S](float X, float Y, float W, float H) { return FBox2D(FVector2D(X * S, Y * S), FVector2D((X + W) * S, (Y + H) * S)); };

		L.TopBar = R(0.f, 0.f, 1600.f, 56.f);
		L.TouchZone = R(700.f, 70.f, 880.f, 610.f);

		auto Add = [&L](EAction A, float X, float Y, float W, float H, int32 Index = INDEX_NONE)
		{
			FButtonHit B;
			B.Action = A;
			B.Index = Index;
			B.Box = FBox2D(FVector2D(X * L.S, Y * L.S), FVector2D((X + W) * L.S, (Y + H) * L.S));
			L.Buttons.Add(B);
		};
		// Left function column (original-style grouping): mission / role / bag / handbook / shop / gacha / new task.
		Add(EAction::Mission, 28.f, 110.f, 132.f, 46.f);
		Add(EAction::Role, 28.f, 168.f, 132.f, 46.f);
		Add(EAction::Bag, 28.f, 226.f, 132.f, 46.f);
		Add(EAction::Handbook, 28.f, 284.f, 132.f, 46.f);
		Add(EAction::Shop, 28.f, 342.f, 132.f, 46.f);
		Add(EAction::Gacha, 28.f, 400.f, 132.f, 46.f);
		Add(EAction::NewTask, 28.f, 458.f, 132.f, 40.f);
		// Bottom right: dorm above the big battle button.
		Add(EAction::Dorm, 1290.f, 684.f, 270.f, 56.f);
		Add(EAction::Level, 1290.f, 752.f, 270.f, 104.f);
		// Top-right utility buttons (inside the player info bar).
		Add(EAction::Notice, 1196.f, 10.f, 110.f, 36.f);
		Add(EAction::Mail, 1316.f, 10.f, 110.f, 36.f);
		Add(EAction::Setting, 1436.f, 10.f, 110.f, 36.f);

		// Role / outfit panel (left side, board character stays visible on the right).
		L.RolePanel = R(40.f, 96.f, 820.f, 760.f);
		L.RolePanelClose = R(812.f, 104.f, 36.f, 32.f);
		const int32 NUnits = NumUnits();
		for (int32 i = 0; i < NUnits; ++i)
		{
			const int32 Row = i / 5;
			const int32 Col = i % 5;
			FButtonHit B;
			B.Action = EAction::UnitCard;
			B.Index = i;
			B.Box = R(60.f + Col * 154.f, 160.f + Row * 166.f, 144.f, 150.f);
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
				B.Box = R(60.f + k * 200.f, 600.f, 184.f, 64.f);
				L.OutfitRows.Add(B);
			}
		}

		// Settings dialog.
		L.SettingPanel = R(560.f, 280.f, 480.f, 300.f);
		L.SettingClose = R(980.f, 290.f, 36.f, 32.f);
		L.DialogBack = R(600.f, 470.f, 190.f, 60.f);
		L.DialogQuit = R(810.f, 470.f, 190.f, 60.f);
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
