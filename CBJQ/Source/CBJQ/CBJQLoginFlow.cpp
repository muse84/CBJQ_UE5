#include "CBJQLoginFlow.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"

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
