#pragma once

#include "CoreMinimal.h"

/**
 * Offline login flow (visual/shell only; no real server, no gameplay values).
 * Mirrors the original Login.lua / umg_login.lua state machine:
 *   Login -> (start) -> Connecting -> (connect result) -> Logined, plus Notice / ConnectFail dialogs.
 */
namespace CBJQLogin
{
	enum class EState : uint8
	{
		Login,
		Connecting,
		Logined,
		Notice,
		ConnectFail,
	};

	enum class EAction : uint8
	{
		Start,          // Start Game button / auto login
		ConnectOk,      // connection finished
		ConnectFail,    // preset failure
		CloseDialog,    // OK / Esc on Notice / ConnectFail
		OpenNotice,     // Notice button
		SwitchAccount,  // new account token (stays in Login)
	};

	const TCHAR* StateName(EState State);
	bool ParseState(const FString& Name, EState& OutState);
	/** Pure state machine transition (invalid actions keep the current state). */
	EState Transition(EState Current, EAction Action);

	/** -CBJQNoLogin wins; r.CBJQ.Login / -CBJQLogin=0 disables the login screen (go straight to main map). */
	bool IsLoginRequired(bool bNoLoginFlag, int32 CVarLoginValue);
	/** Parse `-CBJQLogin=<value>`: returns -1 when absent, otherwise 0/1 (off/none/0/false -> 0). */
	int32 ParseLoginCVarArg(const FString& Value, bool bSpecified);

	/** "Tgame_<UnixSeconds>" (original BtnNewAccount: string.format("Tgame_%d", GetTime())). */
	FString GenerateToken(int64 UnixSeconds);
	/** Trim whitespace; empty result means "no token". */
	FString NormalizeAccount(const FString& Raw);

	/** "W" + [/Script/EngineSettings.GeneralProjectSettings] ProjectVersion (missing/empty -> "W0"). */
	FString VersionText();

	/** Target map after login: /Game/Maps/L_M5_Mission. */
	FString MainMapPath();
	/** Main lobby map opened after a normal login: /Game/Maps/L_Main. */
	FString LobbyMapPath();
	/** Post-login map: -CBJQLoginToMission -> MainMapPath(), otherwise LobbyMapPath(). */
	FString PostLoginMapPath(bool bToMission);
	/** -CBJQLoginToMission: skip the lobby and open the mission map directly after login (gate). */
	bool IsLoginToMission();
	/** Login map: /Game/Maps/L_Login. */
	FString LoginMapPath();

	/** Generic ini string helpers (LoginToken lives in GameUserSettings [CBJQ] LoginToken). */
	FString ReadIniString(const TCHAR* Section, const TCHAR* Key, const TCHAR* IniFile);
	bool WriteIniString(const TCHAR* Section, const TCHAR* Key, const FString& Value, const TCHAR* IniFile);
	FString LoadSavedToken();
	bool SaveSavedToken(const FString& Token);

	/** -CBJQLoginConnectSec=<f> (default 0.8). */
	float GetConnectSeconds();
	/** -CBJQLoginPresetState=<Login|Connecting|Notice|ConnectFail> (empty if absent/invalid). */
	FString GetPresetStateName();
	/** -CBJQLoginGirl=girl001|girl002|girl007 (default girl001). */
	FString GetLoginGirl();
	/** -CBJQLoginShot=<png> (screenshot path, empty = no screenshot). */
	FString GetShotPath();
	/** -CBJQLoginAuto (auto login -> open main map). */
	bool IsAutoLogin();
	/** -CBJQLoginShotDelay=<f> (default 6.0 s). */
	float GetShotDelay();

	/** Original login background versions (one key art per login_bg id + DLC picture variants), ordered. */
	const TArray<FString>& LoginBGKeys();
	/** -CBJQLoginBG=<key>: empty/"video" -> 0 (original login.mp4 animation); "001".."025"/"dlcXX"/"plotlogin_1|2" -> 1..N; invalid -> -1. */
	int32 FindLoginBGIndex(const FString& Key);
	/** Cycle helper over indices 0..KeyCount (0 = original video), wrapping around. */
	int32 NextLoginBGIndex(int32 Index, int32 Delta, int32 KeyCount);
	/** /Game/CBJQ/Login/BG/T_BG_<key> */
	FString LoginBGAssetPath(const FString& Key);
	/** -CBJQLoginBG= (raw token, trimmed/lowercased; empty when absent). */
	FString GetLoginBGArg();
	/** -CBJQLoginVideo=<mp4> (default G:/cbjq_recon/samples_media/login.mp4, read-only sample). */
	FString GetLoginVideoPath();

	/** -CBJQFullLogin: keep the legacy offline login form (account/switch/notice/quit); default is the simplified click-to-enter start screen. */
	bool IsFullLogin();
	/** Default start screen is "original art + click to enter": true unless -CBJQFullLogin is given. */
	bool IsSimpleStart(bool bFullLoginFlag);
	/** Single-shot click/key-to-enter guard: only in Login state and before the first enter request (no double trigger). */
	bool CanEnterOnInput(EState Current, bool bEnterRequested);
	/** -CBJQLoginSimInput=<click|key>: simulated input for the automated gate (empty = none). */
	FString GetSimInput();
	/** -CBJQLoginSimDelay=<f> (default 0.8 s). */
	float GetSimInputDelay();

	/** One Spine layer of a login version (paths relative to the registry directory). */
	struct FSpineLayerSpec
	{
		FString Atlas;
		FString Skel;
		FString Png;
	};
	/** One login version: static background picture (relative to bgRoot) + ordered Spine layers. */
	struct FSpineVersionSpec
	{
		FString Bg;
		TArray<FSpineLayerSpec> Layers;
	};
	/**
	 * Parse login_spine_registry.json v2 ({"bgRoot": "...", "versions": {"001": {"bg": "...", "layers": [{"atlas","skel","png"}]}}}).
	 * Legacy entries without "layers" fall back to a single layer from the top-level atlas/skel/png fields.
	 */
	/** 1-based indices into LoginBGKeys() that have a Spine version spec (static-only keys are excluded from the cycle). */
	TArray<int32> SpineOnlyBGIndexes(const TArray<FString>& Keys, const TSet<FString>& SpineKeys);
	/** Next 1-based BG index among the valid spine-only indexes (wraps; from video/static start returns first/last). */
	int32 NextSpineBGIndex(int32 CurrentIndex, int32 Delta, const TArray<int32>& ValidIndexes);
	bool ParseSpineRegistryJson(const FString& JsonText, TMap<FString, FSpineVersionSpec>& OutVersions, FString& OutBgRoot);
}
