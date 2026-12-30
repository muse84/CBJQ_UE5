#include "CBJQLoginFlow.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	const TCHAR* GLoginTokenSection = TEXT("CBJQ");
	const TCHAR* GLoginTokenKey = TEXT("LoginToken");

	TAutoConsoleVariable<int32> CVarLogin(
		TEXT("r.CBJQ.Login"), 1,
		TEXT("CBJQ login screen: 1=show login map flow (default), 0=skip and open the main map. -CBJQNoLogin also skips."),
		ECVF_Default);
}

namespace CBJQLogin
{
	const TCHAR* StateName(EState State)
	{
		switch (State)
		{
		case EState::Login: return TEXT("Login");
		case EState::Connecting: return TEXT("Connecting");
		case EState::Logined: return TEXT("Logined");
		case EState::Notice: return TEXT("Notice");
		case EState::ConnectFail: return TEXT("ConnectFail");
		default: return TEXT("Login");
		}
	}

	bool ParseState(const FString& Name, EState& OutState)
	{
		FString S = Name;
		S.TrimStartAndEndInline();
		if (S.Equals(TEXT("Login"), ESearchCase::IgnoreCase)) { OutState = EState::Login; return true; }
		if (S.Equals(TEXT("Connecting"), ESearchCase::IgnoreCase)) { OutState = EState::Connecting; return true; }
		if (S.Equals(TEXT("Logined"), ESearchCase::IgnoreCase)) { OutState = EState::Logined; return true; }
		if (S.Equals(TEXT("Notice"), ESearchCase::IgnoreCase)) { OutState = EState::Notice; return true; }
		if (S.Equals(TEXT("ConnectFail"), ESearchCase::IgnoreCase)) { OutState = EState::ConnectFail; return true; }
		return false;
	}

	EState Transition(EState Current, EAction Action)
	{
		switch (Action)
		{
		case EAction::Start:
			return Current == EState::Login ? EState::Connecting : Current;
		case EAction::ConnectOk:
			return Current == EState::Connecting ? EState::Logined : Current;
		case EAction::ConnectFail:
			return Current == EState::Connecting ? EState::ConnectFail : Current;
		case EAction::CloseDialog:
			return (Current == EState::Notice || Current == EState::ConnectFail) ? EState::Login : Current;
		case EAction::OpenNotice:
			return Current == EState::Login ? EState::Notice : Current;
		case EAction::SwitchAccount:
			return Current == EState::Login ? EState::Login : Current;
		default:
			return Current;
		}
	}

	bool IsLoginRequired(bool bNoLoginFlag, int32 CVarLoginValue)
	{
		if (bNoLoginFlag) return false;
		return CVarLoginValue != 0;
	}

	int32 ParseLoginCVarArg(const FString& Value, bool bSpecified)
	{
		if (!bSpecified) return -1;
		FString V = Value;
		V.TrimStartAndEndInline();
		if (V.IsEmpty()) return 1;
		if (V == TEXT("0") || V.Equals(TEXT("off"), ESearchCase::IgnoreCase) || V.Equals(TEXT("none"), ESearchCase::IgnoreCase)
			|| V.Equals(TEXT("false"), ESearchCase::IgnoreCase))
		{
			return 0;
		}
		return 1;
	}

	FString GenerateToken(int64 UnixSeconds)
	{
		return FString::Printf(TEXT("Tgame_%lld"), static_cast<long long>(UnixSeconds));
	}

	FString NormalizeAccount(const FString& Raw)
	{
		FString S = Raw;
		S.TrimStartAndEndInline();
		return S;
	}

	FString VersionText()
	{
		FString Version;
		GConfig->GetString(TEXT("/Script/EngineSettings.GeneralProjectSettings"), TEXT("ProjectVersion"), Version, GGameIni);
		Version.TrimStartAndEndInline();
		if (Version.IsEmpty()) Version = TEXT("0");
		return TEXT("W") + Version;
	}

	FString MainMapPath()
	{
		return TEXT("/Game/Maps/L_M5_Mission");
	}

	FString LobbyMapPath()
	{
		return TEXT("/Game/Maps/L_Main");
	}

	FString PostLoginMapPath(bool bToMission)
	{
		return bToMission ? MainMapPath() : LobbyMapPath();
	}

	bool IsLoginToMission()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("CBJQLoginToMission"));
	}

	FString LoginMapPath()
	{
		return TEXT("/Game/Maps/L_Login");
	}

	FString ReadIniString(const TCHAR* Section, const TCHAR* Key, const TCHAR* IniFile)
	{
		if (!IniFile || !Section || !Key) return FString();
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, IniFile)) return FString();
		TArray<FString> Lines;
		Text.ParseIntoArrayLines(Lines, false);
		const FString WantSection = FString::Printf(TEXT("[%s]"), Section);
		bool bInSection = false;
		for (FString Line : Lines)
		{
			Line.TrimStartAndEndInline();
			if (Line.IsEmpty() || Line.StartsWith(TEXT(";"))) continue;
			if (Line.StartsWith(TEXT("[")) && Line.EndsWith(TEXT("]")))
			{
				bInSection = Line.Equals(WantSection, ESearchCase::IgnoreCase);
				continue;
			}
			if (!bInSection) continue;
			int32 Eq = INDEX_NONE;
			if (Line.FindChar(TEXT('='), Eq))
			{
				FString K = Line.Left(Eq);
				K.TrimStartAndEndInline();
				if (K.Equals(Key, ESearchCase::IgnoreCase))
				{
					FString V = Line.Mid(Eq + 1);
					V.TrimStartAndEndInline();
					return V;
				}
			}
		}
		return FString();
	}

	bool WriteIniString(const TCHAR* Section, const TCHAR* Key, const FString& Value, const TCHAR* IniFile)
	{
		if (!IniFile || !Section || !Key) return false;
		FString Text;
		FFileHelper::LoadFileToString(Text, IniFile);
		TArray<FString> Lines;
		Text.ParseIntoArrayLines(Lines, false);
		const FString WantSection = FString::Printf(TEXT("[%s]"), Section);
		int32 SecStart = -1;
		int32 SecEnd = Lines.Num();
		for (int32 i = 0; i < Lines.Num(); ++i)
		{
			FString L = Lines[i];
			L.TrimStartAndEndInline();
			if (!L.StartsWith(TEXT("[")) || !L.EndsWith(TEXT("]"))) continue;
			if (SecStart >= 0)
			{
				SecEnd = i;
				break;
			}
			if (L.Equals(WantSection, ESearchCase::IgnoreCase)) SecStart = i;
		}
		const FString NewLine = FString::Printf(TEXT("%s=%s"), Key, *Value);
		bool bReplaced = false;
		if (SecStart >= 0)
		{
			for (int32 i = SecStart + 1; i < SecEnd; ++i)
			{
				FString L = Lines[i];
				L.TrimStartAndEndInline();
				int32 Eq = INDEX_NONE;
				if (L.FindChar(TEXT('='), Eq))
				{
					FString K = L.Left(Eq);
					K.TrimStartAndEndInline();
					if (K.Equals(Key, ESearchCase::IgnoreCase))
					{
						Lines[i] = NewLine;
						bReplaced = true;
						break;
					}
				}
			}
			if (!bReplaced)
			{
				Lines.Insert(NewLine, SecStart + 1);
			}
		}
		else
		{
			if (Lines.Num() > 0) Lines.Add(FString());
			Lines.Add(WantSection);
			Lines.Add(NewLine);
		}
		return FFileHelper::SaveStringToFile(FString::Join(Lines, TEXT("\n")) + TEXT("\n"), IniFile, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	FString LoadSavedToken()
	{
		return NormalizeAccount(ReadIniString(GLoginTokenSection, GLoginTokenKey, *GGameUserSettingsIni));
	}

	bool SaveSavedToken(const FString& Token)
	{
		return WriteIniString(GLoginTokenSection, GLoginTokenKey, NormalizeAccount(Token), *GGameUserSettingsIni);
	}

	float GetConnectSeconds()
	{
		float V = 0.8f;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginConnectSec="), V))
		{
			V = FMath::Clamp(V, 0.0f, 60.0f);
		}
		else
		{
			V = 0.8f;
		}
		return V;
	}

	FString GetPresetStateName()
	{
		FString S;
		if (!FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginPresetState="), S)) return FString();
		EState St;
		return ParseState(S, St) ? FString(StateName(St)) : FString();
	}

	FString GetLoginGirl()
	{
		FString G;
		if (!FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginGirl="), G)) G = TEXT("girl001");
		G.TrimStartAndEndInline();
		if (!G.Equals(TEXT("girl001")) && !G.Equals(TEXT("girl002")) && !G.Equals(TEXT("girl007"))) G = TEXT("girl001");
		return G;
	}

	FString GetShotPath()
	{
		FString P;
		FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginShot="), P);
		return P;
	}

	bool IsAutoLogin()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("CBJQLoginAuto"));
	}

	float GetShotDelay()
	{
		float V = 6.0f;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginShotDelay="), V))
		{
			V = FMath::Clamp(V, 0.5f, 60.0f);
		}
		return V;
	}

	const TArray<FString>& LoginBGKeys()
	{
		static const TArray<FString> Keys = {
			TEXT("001"), TEXT("002"), TEXT("004"), TEXT("005"), TEXT("006"), TEXT("007"), TEXT("008"), TEXT("009"), TEXT("010"),
			TEXT("011"), TEXT("012"), TEXT("013"), TEXT("014"), TEXT("015"), TEXT("016"), TEXT("017"), TEXT("018"), TEXT("019"),
			TEXT("020"), TEXT("021"), TEXT("022"), TEXT("023"), TEXT("024"), TEXT("025"),
			TEXT("dlc01"), TEXT("dlc02"), TEXT("dlc03"), TEXT("dlc04"), TEXT("dlc05"), TEXT("dlc06"), TEXT("dlc07"), TEXT("dlc08"),
			TEXT("dlc09"), TEXT("dlc10"), TEXT("dlc11"), TEXT("dlc13"), TEXT("dlc15"), TEXT("dlc21"), TEXT("dlc22"), TEXT("dlc23"), TEXT("dlc24"),
			TEXT("plotlogin_1"), TEXT("plotlogin_2") };
		return Keys;
	}

	int32 FindLoginBGIndex(const FString& Key)
	{
		FString K = Key;
		K.TrimStartAndEndInline();
		K.ToLowerInline();
		if (K.IsEmpty() || K == TEXT("video") || K == TEXT("mp4") || K == TEXT("default")) return 0;
		const TArray<FString>& Keys = LoginBGKeys();
		for (int32 i = 0; i < Keys.Num(); ++i)
		{
			if (Keys[i].Equals(K, ESearchCase::IgnoreCase)) return i + 1;
		}
		return -1;
	}

	int32 NextLoginBGIndex(int32 Index, int32 Delta, int32 KeyCount)
	{
		const int32 Total = FMath::Max(1, KeyCount + 1);
		int32 Next = (Index + Delta) % Total;
		if (Next < 0) Next += Total;
		return Next;
	}

	FString LoginBGAssetPath(const FString& Key)
	{
		return FString::Printf(TEXT("/Game/CBJQ/Login/BG/T_BG_%s"), *Key);
	}

	FString GetLoginBGArg()
	{
		FString K;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginBG="), K))
		{
			K.TrimStartAndEndInline();
			K.ToLowerInline();
		}
		return K;
	}

	FString GetLoginVideoPath()
	{
		FString P;
		if (!FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginVideo="), P) || P.IsEmpty())
		{
			P = TEXT("G:/cbjq_recon/samples_media/login.mp4");
		}
		return P;
	}

	bool IsFullLogin()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("CBJQFullLogin"));
	}

	bool IsSimpleStart(bool bFullLoginFlag)
	{
		return !bFullLoginFlag;
	}

	bool CanEnterOnInput(EState Current, bool bEnterRequested)
	{
		return Current == EState::Login && !bEnterRequested;
	}

	FString GetSimInput()
	{
		FString V;
		if (FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginSimInput="), V))
		{
			V.TrimStartAndEndInline();
			V.ToLowerInline();
		}
		return V;
	}

	float GetSimInputDelay()
	{
		float V = 0.8f;
		FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginSimDelay="), V);
		return FMath::Clamp(V, 0.1f, 30.f);
	}

	TArray<int32> SpineOnlyBGIndexes(const TArray<FString>& Keys, const TSet<FString>& SpineKeys)
	{
		TArray<int32> R;
		for (int32 i = 0; i < Keys.Num(); ++i)
		{
			if (SpineKeys.Contains(Keys[i])) R.Add(i + 1);
		}
		return R;
	}

	int32 NextSpineBGIndex(int32 CurrentIndex, int32 Delta, const TArray<int32>& ValidIndexes)
	{
		if (ValidIndexes.Num() == 0) return CurrentIndex;
		int32 Pos = ValidIndexes.IndexOfByKey(CurrentIndex);
		if (Pos == INDEX_NONE)
		{
			return Delta >= 0 ? ValidIndexes[0] : ValidIndexes.Last();
		}
		Pos = ((Pos + Delta) % ValidIndexes.Num() + ValidIndexes.Num()) % ValidIndexes.Num();
		return ValidIndexes[Pos];
	}

	bool ParseSpineRegistryJson(const FString& JsonText, TMap<FString, FSpineVersionSpec>& OutVersions, FString& OutBgRoot)
	{
		OutVersions.Reset();
		OutBgRoot.Reset();
		TSharedPtr<FJsonObject> RootObj;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
		if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
		{
			return false;
		}
		RootObj->TryGetStringField(TEXT("bgRoot"), OutBgRoot);
		const TSharedPtr<FJsonObject>* Versions = nullptr;
		if (!RootObj->TryGetObjectField(TEXT("versions"), Versions) || !Versions) return false;
		for (const auto& Pair : (*Versions)->Values)
		{
			const TSharedPtr<FJsonObject>* Ent = nullptr;
			if (!Pair.Value.IsValid() || !Pair.Value->TryGetObject(Ent) || !Ent) continue;
			FSpineVersionSpec Spec;
			(*Ent)->TryGetStringField(TEXT("bg"), Spec.Bg);
			const TArray<TSharedPtr<FJsonValue>>* LayerArr = nullptr;
			if ((*Ent)->TryGetArrayField(TEXT("layers"), LayerArr) && LayerArr)
			{
				for (const TSharedPtr<FJsonValue>& LV : *LayerArr)
				{
					const TSharedPtr<FJsonObject>* LO = nullptr;
					if (!LV.IsValid() || !LV->TryGetObject(LO) || !LO) continue;
					FSpineLayerSpec L;
					(*LO)->TryGetStringField(TEXT("atlas"), L.Atlas);
					(*LO)->TryGetStringField(TEXT("skel"), L.Skel);
					(*LO)->TryGetStringField(TEXT("png"), L.Png);
					if (!L.Atlas.IsEmpty() && !L.Skel.IsEmpty()) Spec.Layers.Add(L);
				}
			}
			if (Spec.Layers.Num() == 0)
			{
				FSpineLayerSpec L;
				(*Ent)->TryGetStringField(TEXT("atlas"), L.Atlas);
				(*Ent)->TryGetStringField(TEXT("skel"), L.Skel);
				(*Ent)->TryGetStringField(TEXT("png"), L.Png);
				if (!L.Atlas.IsEmpty() && !L.Skel.IsEmpty()) Spec.Layers.Add(L);
			}
			if (Spec.Layers.Num() > 0)
			{
				OutVersions.Add(FString(*Pair.Key), Spec);
			}
		}
		return OutVersions.Num() > 0;
	}

	/** Runtime helper used by the login game mode (CVar + command line). */
	bool IsLoginEnabledRuntime()
	{
		const TCHAR* Cmd = FCommandLine::Get();
		const bool bNoLogin = FParse::Param(Cmd, TEXT("CBJQNoLogin"));
		FString Val;
		const bool bHas = FParse::Value(Cmd, TEXT("CBJQLogin="), Val);
		int32 CV = CVarLogin.GetValueOnAnyThread();
		const int32 Arg = ParseLoginCVarArg(Val, bHas);
		if (Arg >= 0) CV = Arg;
		return IsLoginRequired(bNoLogin, CV);
	}
}
