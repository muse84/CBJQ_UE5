#include "CBJQLoginGameMode.h"
#include "CBJQLoginWidget.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/Skeleton.h"
#include "Animation/SkeletalMeshActor.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "MediaPlayer.h"
#include "MediaTexture.h"
#include "FileMediaSource.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "CBJQLoginSpine.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/DateTime.h"
#include "HAL/PlatformTime.h"

namespace
{
	FString JoinAndCollapse(const FString& Base, const FString& Rel)
	{
		FString P = FPaths::Combine(Base, Rel);
		FPaths::CollapseRelativeDirectories(P);
		return P;
	}

	bool IsLoginEnabledRuntime()
	{
		const TCHAR* Cmd = FCommandLine::Get();
		const bool bNoLogin = FParse::Param(Cmd, TEXT("CBJQNoLogin"));
		FString Val;
		const bool bHas = FParse::Value(Cmd, TEXT("CBJQLogin="), Val);
		int32 CV = 1;
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CBJQ.Login")))
		{
			CV = Var->GetInt();
		}
		const int32 Arg = CBJQLogin::ParseLoginCVarArg(Val, bHas);
		if (Arg >= 0) CV = Arg;
		return CBJQLogin::IsLoginRequired(bNoLogin, CV);
	}

	struct FLoginSceneSpec
	{
		const TCHAR* MeshCandidates[2];
		const TCHAR* AnimCandidates[2];
		const TCHAR* FaceMeshCandidates[2];
		const TCHAR* FaceAnimCandidates[2];
		FQuat HeadConj;
	};

	FLoginSceneSpec SceneSpecFor(const FString& GirlId)
	{
		if (GirlId == TEXT("girl002"))
		{
			return { { TEXT("/Game/CBJQ/Operators/girl002/Meshes/girl002_Body"), nullptr },
				{ TEXT("/Game/CBJQ/Operators/girl002/Animations/Body/girl002_ui_login01"), nullptr },
				{ TEXT("/Game/CBJQ/Operators/girl002/Meshes/girl002_Face"), nullptr },
				{ TEXT("/Game/CBJQ/Operators/girl002/Animations/Face/girl002_a_stand01"), nullptr },
				FQuat(-0.532753273f, 0.464946128f, -0.464946076f, 0.532751532f) };
		}
		if (GirlId == TEXT("girl007"))
		{
			return { { TEXT("/Game/CBJQ/Operators/girl007/Meshes/girl007_Body"), nullptr },
				{ TEXT("/Game/CBJQ/Operators/girl007/Animations/Body/girl007_ui_login01"), nullptr },
				{ TEXT("/Game/CBJQ/Operators/girl007/Meshes/girl007_Face"), nullptr },
				{ TEXT("/Game/CBJQ/Operators/girl007/Animations/Face/girl007_a_stand01"), nullptr },
				FQuat(-0.538793462f, 0.457932793f, -0.457932679f, 0.538792005f) };
		}
		return { { TEXT("/Game/CBJQ/Operators/girl001/Meshes/girl001_Body"), TEXT("/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary") },
			{ TEXT("/Game/CBJQ/Operators/girl001/Animations/Body/girl001_ui_login01"), TEXT("/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_ui_login01") },
			{ TEXT("/Game/CBJQ/Operators/girl001/Meshes/girl001_Face"), TEXT("/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade") },
			{ TEXT("/Game/CBJQ/Operators/girl001/Animations/Face/girl001_a_stand01"), TEXT("/Game/Girl001/Upgrade/Face/Animations/FA_a_stand01") },
			FQuat(0.530714775f, -0.467106201f, 0.466269193f, -0.531739282f) };
	}

	UAnimSequence* LoadFirstAnim(const TCHAR* const Paths[2], USkeletalMesh* MatchMesh)
	{
		for (int32 i = 0; i < 2; ++i)
		{
			if (!Paths[i]) continue;
			UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, Paths[i]);
			if (!A) continue;
			if (!MatchMesh || A->GetSkeleton() == MatchMesh->GetSkeleton()) return A;
		}
		return LoadObject<UAnimSequence>(nullptr, Paths[0]);
	}
}

ACBJQLoginGameMode::ACBJQLoginGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
}

double ACBJQLoginGameMode::GetWallNow() const
{
	return FPlatformTime::Seconds() - WallStart;
}

void ACBJQLoginGameMode::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearSpine();
	if (MediaPlayer)
	{
		MediaPlayer->Close();
	}
	Super::EndPlay(EndPlayReason);
}

void ACBJQLoginGameMode::ClearSpine()
{
	for (FCBJQLoginSpineInstance* Inst : SpineInstances)
	{
		delete Inst;
	}
	SpineInstances.Reset();
	SpineTexture = nullptr;
	BgImageTexture = nullptr;
	BgImageName.Reset();
}

void ACBJQLoginGameMode::LoadSpineRegistry()
{
	FString RegPath;
	if (!FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginSpineRegistry="), RegPath) || RegPath.IsEmpty())
	{
		RegPath = FPaths::Combine(FPaths::ProjectDir(), TEXT("../Evidence/m6/login/orig/spine/login_spine_registry.json"));
	}
	FPaths::NormalizeFilename(RegPath);
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *RegPath))
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN_SPINE registry_missing path=%s"), *RegPath);
		return;
	}
	SpineRoot = FPaths::GetPath(RegPath);
	FString BgRootRel;
	if (!CBJQLogin::ParseSpineRegistryJson(JsonText, SpineSpecs, BgRootRel))
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN_SPINE registry_parse_failed path=%s"), *RegPath);
		return;
	}
	SpineBgRoot = JoinAndCollapse(SpineRoot, BgRootRel.IsEmpty() ? FString(TEXT(".")) : BgRootRel);
	int32 TotalLayers = 0;
	for (const auto& Pair : SpineSpecs) TotalLayers += Pair.Value.Layers.Num();
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN_SPINE registry versions=%d layers=%d root=%s bgRoot=%s"), SpineSpecs.Num(), TotalLayers, *SpineRoot, *SpineBgRoot);
}

UTexture* ACBJQLoginGameMode::GetActiveBGTexture() const
{
	if (bBGIsVideo && MediaTexture) return MediaTexture;
	return BackgroundTexture;
}

void ACBJQLoginGameMode::LoadLoginLogo()
{
	LogoTexture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/Login/T_Login_Logo.T_Login_Logo"));
	LogoWideTexture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/Login/T_Login_LogoWide.T_Login_LogoWide"));
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN logo main=%s wide=%s"),
		LogoTexture ? *LogoTexture->GetPathName() : TEXT("missing"), LogoWideTexture ? *LogoWideTexture->GetPathName() : TEXT("missing"));
}

void ACBJQLoginGameMode::ApplyLoginBG(int32 Index)
{
	const TArray<FString>& Keys = CBJQLogin::LoginBGKeys();
	const int32 Total = Keys.Num() + 1; // 0 = original login.mp4 animation, 1..N = per-version key art
	Index = ((Index % Total) + Total) % Total;
	BGIndex = Index;
	if (MediaPlayer && MediaPlayer->IsPlaying())
	{
		MediaPlayer->Close();
	}
	ClearSpine();
	bBGIsVideo = false;
	BackgroundTexture = nullptr;
	BGKey.Reset();
	if (Index == 0)
	{
		const FString Video = CBJQLogin::GetLoginVideoPath();
		if (FPaths::FileExists(Video))
		{
			if (!MediaPlayer)
			{
				MediaPlayer = NewObject<UMediaPlayer>(this, TEXT("CBJQLoginMediaPlayer"));
				MediaPlayer->SetLooping(true);
			}
			if (!MediaTexture)
			{
				MediaTexture = NewObject<UMediaTexture>(this, TEXT("CBJQLoginMediaTexture"));
				MediaTexture->SetMediaPlayer(MediaPlayer);
				MediaTexture->UpdateResource();
			}
			UFileMediaSource* Src = NewObject<UFileMediaSource>(this);
			Src->SetFilePath(Video);
			const bool bOpened = MediaPlayer->OpenSource(Src);
			const bool bPlayed = bOpened ? MediaPlayer->Play() : false;
			if (bOpened)
			{
				bBGIsVideo = true;
				BGKey = TEXT("video_login");
				UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg=%s source=video file=%s index=0 played=%d"), *BGKey, *Video, bPlayed ? 1 : 0);
				return;
			}
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN bg=video_open_failed file=%s; falling back to 001 picture"), *Video);
		}
		Index = 1; // fallback: first key art
	}
	const FString Key = Keys.IsValidIndex(Index - 1) ? Keys[Index - 1] : FString(TEXT("001"));
	// Original Spine animation (route A) + original static background picture under it when this version has Spine data.
	if (const CBJQLogin::FSpineVersionSpec* Spec = SpineSpecs.Find(Key))
	{
		// Bottom background picture (Bg/ art, drawn cover-aligned on the shared 2400x1080 canvas).
		if (!Spec->Bg.IsEmpty())
		{
			const FString BgPath = JoinAndCollapse(SpineBgRoot, Spec->Bg);
			TArray<uint8> BgBytes;
			if (FFileHelper::LoadFileToArray(BgBytes, *BgPath))
			{
				BgImageTexture = FImageUtils::ImportBufferAsTexture2D(BgBytes);
				if (BgImageTexture) BgImageName = Spec->Bg;
			}
		}
		// Spine layers bottom -> top (e.g. 002 = sp_login_bg002_01 background scene + sp_login_bg002_02 character).
		TArray<FString> LoadedAnims;
		for (const CBJQLogin::FSpineLayerSpec& L : Spec->Layers)
		{
			FCBJQLoginSpineInstance* Inst = new FCBJQLoginSpineInstance();
			const FString AtlasPath = JoinAndCollapse(SpineRoot, L.Atlas);
			const FString SkelPath = JoinAndCollapse(SpineRoot, L.Skel);
			const FString PngPath = L.Png.IsEmpty() ? FString() : JoinAndCollapse(SpineRoot, L.Png);
			if (Inst->Load(AtlasPath, SkelPath, PngPath))
			{
				SpineInstances.Add(Inst);
				LoadedAnims.Add(Inst->GetAnimationName());
			}
			else
			{
				delete Inst;
				UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN_SPINE layer_failed key=%s atlas=%s skel=%s"), *Key, *AtlasPath, *SkelPath);
			}
		}
		if (SpineInstances.Num() > 0)
		{
			SpineTexture = SpineInstances[0]->GetTexture();
			BGKey = Key;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg=%s source=spine layers=%d/%d bgimg=%s (%s) anims=%s index=%d/%d"),
				*Key, SpineInstances.Num(), Spec->Layers.Num(), BgImageTexture ? TEXT("ok") : TEXT("missing"),
				BgImageName.IsEmpty() ? TEXT("-") : *BgImageName, *FString::Join(LoadedAnims, TEXT(",")), Index, Total - 1);
			return;
		}
		ClearSpine();
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN bg=%s source=spine_failed; falling back to static picture"), *Key);
	}
	const FString Path = CBJQLogin::LoginBGAssetPath(Key);
	BackgroundTexture = LoadObject<UTexture2D>(nullptr, *Path);
	if (!BackgroundTexture)
	{
		BackgroundTexture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/CBJQ/Login/T_Login_BG.T_Login_BG"));
	}
	BGKey = BackgroundTexture ? Key : FString();
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg=%s source=texture asset=%s index=%d/%d"), *BGKey, *Path, Index, Total - 1);
}

void ACBJQLoginGameMode::CycleLoginBG(int32 Delta)
{
	const double T0 = FPlatformTime::Seconds();
	ApplyLoginBG(CBJQLogin::NextLoginBGIndex(BGIndex, Delta, CBJQLogin::LoginBGKeys().Num()));
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN switch key=%s ms=%.1f"), *BGKey, (FPlatformTime::Seconds() - T0) * 1000.0);
}

void ACBJQLoginGameMode::SetState(CBJQLogin::EState NewState, const FString& Why)
{
	State = NewState;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN state=%s token=%s version=%s elapsed=%.3f why=%s"),
		CBJQLogin::StateName(State), *AccountText, *Version, GetWallNow(), *Why);
}

void ACBJQLoginGameMode::BeginPlay()
{
	Super::BeginPlay();
	WallStart = FPlatformTime::Seconds();
	Version = CBJQLogin::VersionText();
	GirlId = CBJQLogin::GetLoginGirl();
	bAuto = CBJQLogin::IsAutoLogin();
	ShotPath = CBJQLogin::GetShotPath();
	PresetStateName = CBJQLogin::GetPresetStateName();
	bFullLogin = CBJQLogin::IsFullLogin();
	SimInput = CBJQLogin::GetSimInput();
	AccountText = CBJQLogin::LoadSavedToken();

	UWorld* W = GetWorld();
	if (!W) return;

	if (!IsLoginEnabledRuntime())
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN state=Skip no_login=1 map=%s"), *CBJQLogin::PostLoginMapPath(CBJQLogin::IsLoginToMission()));
		OpenMainMap();
		return;
	}

	// Original login art: default = original login.mp4 animation (Movies/login/login.mp4, MediaPlayer loop);
	// -CBJQLoginBG=<001..025|dlcXX|plotlogin_1|2> picks one original per-version key art (T_BG_<key>); Left/Right cycles.
	// If neither video nor texture is present, fall back to the 3D scene (girl001/002/007 ui_login01).
	LoadLoginLogo();
	LoadSpineRegistry();
	{
		const int32 ArgIdx = CBJQLogin::FindLoginBGIndex(CBJQLogin::GetLoginBGArg());
		const double LoadT0 = FPlatformTime::Seconds();
		ApplyLoginBG(ArgIdx >= 0 ? ArgIdx : 0);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN load_ms=%.1f key=%s layers=%d"), (FPlatformTime::Seconds() - LoadT0) * 1000.0, *BGKey, SpineInstances.Num());
	}
	const bool bHasSpine = SpineInstances.Num() > 0;
	if (!bHasSpine && !GetActiveBGTexture())
	{
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN background=3d_scene (original login art missing)"));
		SpawnScene();
	}

	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		LoginWidget = CreateWidget<UCBJQLoginWidget>(PC, UCBJQLoginWidget::StaticClass());
		if (LoginWidget)
		{
			LoginWidget->AddToViewport(10);
			FInputModeUIOnly Mode;
			Mode.SetWidgetToFocus(LoginWidget->TakeWidget());
			Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
			PC->SetInputMode(Mode);
			PC->bShowMouseCursor = true;
			LoginWidget->SetKeyboardFocus();
		}
	}

	State = CBJQLogin::EState::Login;
	if (FParse::Param(FCommandLine::Get(), TEXT("CBJQLoginPresetSwitch")))
	{
		// Preset diagnostic: show the account field after "切换账号" (new Tgame_<now> token written + saved).
		AccountText = CBJQLogin::GenerateToken(FDateTime::UtcNow().ToUnixTimestamp());
		CBJQLogin::SaveSavedToken(AccountText);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN switch_account token=%s saved=1 preset=1"), *AccountText);
	}
	// Preset states belong to the legacy form (diagnostic shots); the default start screen always shows Login.
	if (bFullLogin && !PresetStateName.IsEmpty())
	{
		CBJQLogin::EState PS = CBJQLogin::EState::Login;
		CBJQLogin::ParseState(PresetStateName, PS);
		State = PS;
		if (PS == CBJQLogin::EState::Connecting)
		{
			bHoldConnecting = true;
			AccountText = AccountText.IsEmpty() ? CBJQLogin::GenerateToken(FDateTime::UtcNow().ToUnixTimestamp()) : AccountText;
		}
	}
	else if (bAuto)
	{
		OnStartPressed();
	}

	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN state=%s token=%s version=%s elapsed=%.3f auto=%d simple=%d full=%d preset=%s girl=%s connectSec=%.2f login=%d map=%s"),
		CBJQLogin::StateName(State), *AccountText, *Version, GetWallNow(), bAuto ? 1 : 0,
		bFullLogin ? 0 : 1, bFullLogin ? 1 : 0,
		PresetStateName.IsEmpty() ? TEXT("none") : *PresetStateName, *GirlId, CBJQLogin::GetConnectSeconds(), 1, *CBJQLogin::PostLoginMapPath(CBJQLogin::IsLoginToMission()));
}

void ACBJQLoginGameMode::StartConnecting(double Now, const TCHAR* Source)
{
	AccountText = CBJQLogin::NormalizeAccount(AccountText);
	FString TokenSource = TEXT("saved");
	if (AccountText.IsEmpty())
	{
		AccountText = CBJQLogin::GenerateToken(FDateTime::UtcNow().ToUnixTimestamp());
		TokenSource = TEXT("generated");
	}
	CBJQLogin::SaveSavedToken(AccountText);
	ConnectStartWall = Now;
	ConnectEndWall = Now + CBJQLogin::GetConnectSeconds();
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN token=%s token_source=%s connect_sec=%.2f saved=1"), *AccountText, *TokenSource, CBJQLogin::GetConnectSeconds());
	SetState(CBJQLogin::Transition(State, CBJQLogin::EAction::Start), Source);
}

void ACBJQLoginGameMode::OpenMainMap()
{
	if (bLevelOpenRequested) return;
	bLevelOpenRequested = true;
	const FString Map = CBJQLogin::PostLoginMapPath(CBJQLogin::IsLoginToMission());
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN open_level map=%s to_mission=%d"), *Map, CBJQLogin::IsLoginToMission() ? 1 : 0);
	if (UWorld* W = GetWorld())
	{
		UGameplayStatics::OpenLevel(W, FName(*Map));
	}
}

void ACBJQLoginGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWallNow();
	const double PerfT0 = FPlatformTime::Seconds();
	for (FCBJQLoginSpineInstance* Inst : SpineInstances)
	{
		if (Inst && Inst->IsLoaded()) Inst->Advance(DeltaSeconds);
	}
	// fix3: once-per-5s perf log (fps = game ticks/s, paints = widget NativePaint calls/s, advance_ms = Spine advance cost)
	{
		const double PerfNow = FPlatformTime::Seconds();
		if (SpineInstances.Num() > 0)
		{
			PerfAdvMsSum += (PerfNow - PerfT0) * 1000.0;
			++PerfAdvCount;
		}
		if (PerfLastWall <= 0.0)
		{
			PerfLastWall = PerfNow;
			PerfPaintLast = LoginWidget ? LoginWidget->PaintCount : 0;
		}
		++PerfFrames;
		const double PerfDt = PerfNow - PerfLastWall;
		if (PerfDt >= 5.0)
		{
			const int32 Paints = (LoginWidget ? LoginWidget->PaintCount : 0) - PerfPaintLast;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN perf fps=%.1f paints=%.1f/s advance_ms=%.3f layers=%d key=%s state=%s"),
				PerfFrames / PerfDt, Paints / PerfDt, PerfAdvCount > 0 ? PerfAdvMsSum / PerfAdvCount : 0.0,
				SpineInstances.Num(), *BGKey, CBJQLogin::StateName(State));
			PerfLastWall = PerfNow;
			PerfFrames = 0;
			PerfPaintLast = LoginWidget ? LoginWidget->PaintCount : 0;
			PerfAdvMsSum = 0.0;
			PerfAdvCount = 0;
		}
	}

	// Automated gate input: route a synthetic click/key through the widget's simple-start handler once.
	if (!SimInput.IsEmpty() && !bSimSent && State == CBJQLogin::EState::Login && Now >= CBJQLogin::GetSimInputDelay())
	{
		bSimSent = true;
		if (LoginWidget) LoginWidget->SimulateEnterInput(SimInput);
		else OnEnterRequested(*SimInput);
	}

	if (State == CBJQLogin::EState::Connecting && !bHoldConnecting && Now >= ConnectEndWall)
	{
		const double Elapsed = Now - ConnectStartWall;
		State = CBJQLogin::Transition(State, CBJQLogin::EAction::ConnectOk);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN state=%s token=%s version=%s elapsed=%.3f"), CBJQLogin::StateName(State), *AccountText, *Version, Elapsed);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN logined token=%s version=%s elapsed=%.3f girl=%s"), *AccountText, *Version, Elapsed, *GirlId);
		OpenMainMap();
		return;
	}

	if (!ShotPath.IsEmpty() && !bShotTaken && Now >= CBJQLogin::GetShotDelay())
	{
		bShotTaken = true;
		FScreenshotRequest::RequestScreenshot(ShotPath, true, false);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN shot=%s state=%s token=%s"), *ShotPath, CBJQLogin::StateName(State), *AccountText);
		QuitAtWall = Now + 1.5;
	}
	if (QuitAtWall > 0.0 && Now >= QuitAtWall)
	{
		QuitAtWall = -1.0;
		if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
		{
			PC->ConsoleCommand(TEXT("quit"));
		}
	}
}

void ACBJQLoginGameMode::OnEnterRequested(const TCHAR* Source)
{
	if (!CBJQLogin::CanEnterOnInput(State, bEnterRequested)) return;
	bEnterRequested = true;
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN enter_requested source=%s simple=%d state=%s"), Source, bFullLogin ? 0 : 1, CBJQLogin::StateName(State));
	StartConnecting(GetWallNow(), Source);
}

void ACBJQLoginGameMode::OnStartPressed()
{
	if (State != CBJQLogin::EState::Login) return;
	bEnterRequested = true;
	StartConnecting(GetWallNow(), TEXT("start_button"));
}

void ACBJQLoginGameMode::OnSwitchAccountPressed()
{
	if (State != CBJQLogin::EState::Login) return;
	const int64 Sec = FDateTime::UtcNow().ToUnixTimestamp();
	FString NewToken = CBJQLogin::GenerateToken(Sec);
	if (NewToken == CBJQLogin::NormalizeAccount(AccountText))
	{
		NewToken += TEXT("1");
	}
	AccountText = NewToken;
	CBJQLogin::SaveSavedToken(AccountText);
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN switch_account token=%s saved=1"), *AccountText);
}

void ACBJQLoginGameMode::OnNoticePressed()
{
	if (State != CBJQLogin::EState::Login) return;
	SetState(CBJQLogin::Transition(State, CBJQLogin::EAction::OpenNotice), TEXT("notice_button"));
}

void ACBJQLoginGameMode::OnCloseDialogPressed()
{
	if (State != CBJQLogin::EState::Notice && State != CBJQLogin::EState::ConnectFail) return;
	SetState(CBJQLogin::Transition(State, CBJQLogin::EAction::CloseDialog), TEXT("dialog_ok"));
}

void ACBJQLoginGameMode::OnQuitPressed()
{
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN quit_requested state=%s"), CBJQLogin::StateName(State));
	UKismetSystemLibrary::QuitGame(this, GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr, EQuitPreference::Quit, false);
}

bool ACBJQLoginGameMode::AppendAccountChar(TCHAR Ch)
{
	if (State != CBJQLogin::EState::Login) return false;
	if (AccountText.Len() >= 48) return false;
	AccountText.AppendChar(Ch);
	return true;
}

void ACBJQLoginGameMode::BackspaceAccountChar()
{
	if (State != CBJQLogin::EState::Login || AccountText.IsEmpty()) return;
	AccountText.RemoveAt(AccountText.Len() - 1);
}

void ACBJQLoginGameMode::SpawnScene()
{
	UWorld* W = GetWorld();
	if (!W) return;
	const FLoginSceneSpec Spec = SceneSpecFor(GirlId);

	USkeletalMesh* BodyMesh = nullptr;
	UAnimSequence* BodyAnim = nullptr;
	for (int32 i = 0; i < 2 && !BodyMesh; ++i)
	{
		if (!Spec.MeshCandidates[i]) continue;
		USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, Spec.MeshCandidates[i]);
		if (!M) continue;
		UAnimSequence* A = LoadFirstAnim(Spec.AnimCandidates, M);
		if (A && A->GetSkeleton() == M->GetSkeleton())
		{
			BodyMesh = M;
			BodyAnim = A;
		}
	}
	if (!BodyMesh)
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN scene_missing girl=%s body=1"), *GirlId);
		return;
	}
	if (!BodyAnim)
	{
		BodyAnim = LoadFirstAnim(Spec.AnimCandidates, BodyMesh);
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	BodyActor = W->SpawnActor<ASkeletalMeshActor>(ASkeletalMeshActor::StaticClass(), FVector(0.f, 0.f, 0.f), FRotator(0.f, 0.f, 0.f), SP);
	if (BodyActor)
	{
		USkeletalMeshComponent* Comp = BodyActor->GetSkeletalMeshComponent();
		if (Comp)
		{
			Comp->SetSkeletalMeshAsset(BodyMesh);
			if (BodyAnim)
			{
				Comp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				Comp->PlayAnimation(BodyAnim, true);
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN scene girl=%s body=%s anim=%s bones=%d"), *GirlId, *BodyMesh->GetPathName(), BodyAnim ? *BodyAnim->GetPathName() : TEXT("none"), BodyMesh->GetSkeleton() ? BodyMesh->GetSkeleton()->GetReferenceSkeleton().GetNum() : 0);

	// Face mesh attached to the head socket with the rest-pose conjugation quaternion (same as the operative character).
	if (BodyActor && BodyActor->GetSkeletalMeshComponent())
	{
		USkeletalMesh* FaceMesh = nullptr;
		UAnimSequence* FaceAnim = nullptr;
		for (int32 i = 0; i < 2 && !FaceMesh; ++i)
		{
			if (!Spec.FaceMeshCandidates[i]) continue;
			USkeletalMesh* FM = LoadObject<USkeletalMesh>(nullptr, Spec.FaceMeshCandidates[i]);
			if (!FM) continue;
			UAnimSequence* FA = LoadFirstAnim(Spec.FaceAnimCandidates, FM);
			if (FA && FA->GetSkeleton() == FM->GetSkeleton())
			{
				FaceMesh = FM;
				FaceAnim = FA;
			}
		}
		if (FaceMesh)
		{
			FaceActor = W->SpawnActor<ASkeletalMeshActor>(ASkeletalMeshActor::StaticClass(), FVector(0.f, 0.f, 0.f), FRotator(0.f, 0.f, 0.f), SP);
			if (FaceActor)
			{
				USkeletalMeshComponent* FC = FaceActor->GetSkeletalMeshComponent();
				if (FC)
				{
					FC->SetSkeletalMeshAsset(FaceMesh);
					if (FaceAnim)
					{
						FC->SetAnimationMode(EAnimationMode::AnimationSingleNode);
						FC->PlayAnimation(FaceAnim, true);
					}
					FC->AttachToComponent(BodyActor->GetSkeletalMeshComponent(), FAttachmentTransformRules::SnapToTargetNotIncludingScale, FName(TEXT("Bip001-Head")));
					FC->SetRelativeLocation(FVector::ZeroVector);
					FC->SetRelativeRotation(Spec.HeadConj);
				}
			}
		}
	}

	// Camera: 3/4 front-right framing; the login panel occupies the left 620px of a 1600x900 screen.
	const FVector CamLoc(365.f, 95.f, 158.f);
	const FVector LookAt(0.f, 58.f, 102.f);
	LoginCamera = W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform((LookAt - CamLoc).Rotation(), CamLoc), SP);
	if (LoginCamera)
	{
		if (UCameraComponent* Cam = LoginCamera->GetCameraComponent()) Cam->SetFieldOfView(40.f);
		if (APlayerController* PC = W->GetFirstPlayerController())
		{
			PC->SetViewTarget(LoginCamera);
		}
	}
}
