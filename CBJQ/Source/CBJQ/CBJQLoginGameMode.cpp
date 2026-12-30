#include "CBJQLoginGameMode.h"
#include "CBJQSlateClick.h"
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
#include "HAL/IConsoleManager.h"
#include "Async/Async.h"
#include "ImageCore.h"
#include "Misc/App.h"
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
	RestoreFrameCap();
	BGCache.Reset();
	BGCacheOrder.Reset();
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

ACBJQLoginGameMode::FBGEntry::~FBGEntry()
{
	for (FCBJQLoginSpineInstance* L : Layers) delete L;
	Layers.Reset();
}

void ACBJQLoginGameMode::RestoreFrameCap()
{
	if (!bFPSCapped) return;
	bFPSCapped = false;
	if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")))
	{
		CV->Set(PrevMaxFPS, ECVF_SetByCode);
	}
}

void ACBJQLoginGameMode::EvictCacheLRU()
{
	// fix6: never evict the active version or a version being finalized.
	while (BGCache.Num() > 5 && BGCacheOrder.Num() > 0)
	{
		int32 EvictIdx = INDEX_NONE;
		for (int32 i = 0; i < BGCacheOrder.Num(); ++i)
		{
			const FString& K = BGCacheOrder[i];
			if (K == BGKey) continue;
			if (FinalizeTask.IsValid() && FinalizeStage == 0 && K == FinalizeTask->Key) continue;
			EvictIdx = i;
			break;
		}
		if (EvictIdx == INDEX_NONE) break;
		const FString Old = BGCacheOrder[EvictIdx];
		BGCacheOrder.RemoveAt(EvictIdx);
		BGCache.Remove(Old);
	}
}

void ACBJQLoginGameMode::StoreActiveToCache()
{
	if (BGKey.IsEmpty() || SpineInstances.Num() == 0) return;
	TSharedPtr<FBGEntry> Entry = MakeShared<FBGEntry>();
	Entry->Layers = MoveTemp(SpineInstances);
	SpineInstances.Reset();
	Entry->BgImage.Reset(BgImageTexture);
	Entry->BgImageName = BgImageName;
	TArray<FString> Anims;
	for (FCBJQLoginSpineInstance* L2 : Entry->Layers) { if (L2) Anims.Add(L2->GetAnimationName()); }
	Entry->Anims = FString::Join(Anims, TEXT(","));
	BGCache.Add(BGKey, Entry);
	BGCacheOrder.Remove(BGKey);
	BGCacheOrder.Add(BGKey);
	// LRU: keep at most 5 versions
	EvictCacheLRU();
}

bool ACBJQLoginGameMode::BuildBGEntry(const FString& Key, const CBJQLogin::FSpineVersionSpec& Spec, FBGEntry& OutEntry, FString& OutError)
{
	if (!Spec.Bg.IsEmpty())
	{
		const FString BgPath = JoinAndCollapse(SpineBgRoot, Spec.Bg);
		TArray<uint8> BgBytes;
		if (FFileHelper::LoadFileToArray(BgBytes, *BgPath))
		{
			OutEntry.BgImage.Reset(FImageUtils::ImportBufferAsTexture2D(BgBytes));
			if (OutEntry.BgImage.IsValid()) OutEntry.BgImageName = Spec.Bg;
		}
	}
	TArray<FString> LoadedAnims;
	for (const CBJQLogin::FSpineLayerSpec& L : Spec.Layers)
	{
		FCBJQLoginSpineInstance* Inst = new FCBJQLoginSpineInstance();
		const FString AtlasPath = JoinAndCollapse(SpineRoot, L.Atlas);
		const FString SkelPath = JoinAndCollapse(SpineRoot, L.Skel);
		const FString PngPath = L.Png.IsEmpty() ? FString() : JoinAndCollapse(SpineRoot, L.Png);
		if (Inst->Load(AtlasPath, SkelPath, PngPath))
		{
			OutEntry.Layers.Add(Inst);
			LoadedAnims.Add(Inst->GetAnimationName());
		}
		else
		{
			delete Inst;
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN_SPINE layer_failed key=%s atlas=%s skel=%s"), *Key, *AtlasPath, *SkelPath);
		}
	}
	if (OutEntry.Layers.Num() == 0)
	{
		OutError = TEXT("no_layers");
		return false;
	}
	OutEntry.Anims = FString::Join(LoadedAnims, TEXT(","));
	return true;
}

void ACBJQLoginGameMode::StartPreloadTask(const FString& Key, int32 Index, const CBJQLogin::FSpineVersionSpec& Spec)
{
	TSharedPtr<FBGPreloadTask> Task = MakeShared<FBGPreloadTask>();
	Task->Key = Key;
	Task->Index = Index;
	const FString BgPath = Spec.Bg.IsEmpty() ? FString() : JoinAndCollapse(SpineBgRoot, Spec.Bg);
	const FString BgName = Spec.Bg;
	TArray<FString> AtlasPaths, SkelPaths, PngPaths;
	for (const CBJQLogin::FSpineLayerSpec& L : Spec.Layers)
	{
		AtlasPaths.Add(JoinAndCollapse(SpineRoot, L.Atlas));
		SkelPaths.Add(JoinAndCollapse(SpineRoot, L.Skel));
		PngPaths.Add(L.Png.IsEmpty() ? FString() : JoinAndCollapse(SpineRoot, L.Png));
	}
	PreloadTask = Task;
	// Heavy work (file IO + PNG decode + JSON bytes) runs on a thread-pool worker; no UObject access there.
	Async(EAsyncExecution::ThreadPool, [Task, BgPath, BgName, AtlasPaths, SkelPaths, PngPaths]()
	{
		const double T0 = FPlatformTime::Seconds();
		if (!BgPath.IsEmpty())
		{
			TArray<uint8> Bytes;
			if (FFileHelper::LoadFileToArray(Bytes, *BgPath))
			{
				FImage Img;
				if (FImageUtils::DecompressImage(Bytes.GetData(), Bytes.Num(), Img) && Img.RawData.Num() > 0)
				{
					Task->BgRaw = MoveTemp(Img.RawData);
					Task->BgW = Img.SizeX;
					Task->BgH = Img.SizeY;
					Task->BgName = BgName;
				}
			}
		}
		for (int32 i = 0; i < AtlasPaths.Num(); ++i)
		{
			FCBJQSpinePrepared P;
			if (FCBJQLoginSpineInstance::PrepareFromDisk(AtlasPaths[i], SkelPaths[i], PngPaths[i], P))
			{
				Task->Layers.Add(MoveTemp(P));
			}
		}
		Task->bOk = Task->Layers.Num() > 0;
		Task->BgMs = (FPlatformTime::Seconds() - T0) * 1000.0;
		Task->bDone.Store(true);
	});
}

void ACBJQLoginGameMode::FinalizePreloadTask()
{
	TSharedPtr<FBGPreloadTask> Task = PreloadTask;
	PreloadTask.Reset();
	PreloadNextAllowedWall = GetWallNow() + 0.2;
	if (!Task.IsValid() || !Task->bOk) return;
	// stale result: version is now active or already cached -> drop it
	if (Task->Key == BGKey || BGCache.Contains(Task->Key)) return;
	FinalizeTask = Task;
	FinalizeEntry = MakeShared<FBGEntry>();
	FinalizeStage = 0;
	FinalizeGen = BGGeneration;
	FinalizeT0 = FPlatformTime::Seconds();
}

void ACBJQLoginGameMode::StepFinalize()
{
	if (!FinalizeTask.IsValid() || !FinalizeEntry.IsValid()) { FinalizeTask.Reset(); FinalizeEntry.Reset(); FinalizeStage = 0; return; }
	if (FinalizeGen != BGGeneration || FinalizeTask->Key == BGKey || BGCache.Contains(FinalizeTask->Key))
	{
		FinalizeTask.Reset();
		FinalizeEntry.Reset();
		FinalizeStage = 0;
		FinalizeGen = -1;
		return;
	}
	if (FinalizeStage == 0)
	{
		// Frame A: upload the background picture texture only.
		FBGPreloadTask& Task = *FinalizeTask;
		if (Task.BgW > 0 && Task.BgH > 0 && Task.BgRaw.Num() > 0)
		{
			UTexture2D* Tex = UTexture2D::CreateTransient(Task.BgW, Task.BgH, PF_B8G8R8A8);
			if (Tex && Tex->GetPlatformData() && Tex->GetPlatformData()->Mips.Num() > 0)
			{
				Tex->SRGB = true;
				void* Data = Tex->GetPlatformData()->Mips[0].BulkData.Lock(LOCK_READ_WRITE);
				FMemory::Memcpy(Data, Task.BgRaw.GetData(), Task.BgRaw.Num());
				Tex->GetPlatformData()->Mips[0].BulkData.Unlock();
				Tex->UpdateResource();
				FinalizeEntry->BgImage.Reset(Tex);
				FinalizeEntry->BgImageName = Task.BgName;
			}
			Task.BgRaw.Reset();
		}
		FinalizeStage = 1;
		return; // next tick: Frame B
	}
	// Frame B: create Spine runtime objects (atlas upload + JSON parse) and commit the cache entry.
	FBGPreloadTask& Task = *FinalizeTask;
	TArray<FString> Anims;
	for (FCBJQSpinePrepared& P : Task.Layers)
	{
		FCBJQLoginSpineInstance* Inst = new FCBJQLoginSpineInstance();
		if (Inst->LoadPrepared(P))
		{
			FinalizeEntry->Layers.Add(Inst);
			Anims.Add(Inst->GetAnimationName());
		}
		else
		{
			delete Inst;
		}
	}
	if (FinalizeEntry->Layers.Num() > 0)
	{
		FinalizeEntry->Anims = FString::Join(Anims, TEXT(","));
		BGCache.Add(Task.Key, FinalizeEntry);
		BGCacheOrder.Remove(Task.Key);
		BGCacheOrder.Add(Task.Key);
		EvictCacheLRU();
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN preload key=%s bg_ms=%.1f gt_ms=%.1f cached=%d"),
			*Task.Key, Task.BgMs, (FPlatformTime::Seconds() - FinalizeT0) * 1000.0, BGCache.Num());
	}
	FinalizeTask.Reset();
	FinalizeEntry.Reset();
	FinalizeStage = 0;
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
	bLastLoadCached = false;
	// fix6: invalidate any in-flight preload/finalize work; stale results are dropped by generation/key checks.
	++BGGeneration;
	PreloadTask.Reset();
	FinalizeTask.Reset();
	FinalizeEntry.Reset();
	FinalizeStage = 0;
	FinalizeGen = -1;
	// move the currently active Spine version into the LRU cache instead of destroying it.
	StoreActiveToCache();
	for (FCBJQLoginSpineInstance* Inst : SpineInstances) delete Inst;
	SpineInstances.Reset();
	SpineTexture = nullptr;
	BgImageTexture = nullptr;
	BgImageName.Reset();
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
	FString Key = Keys.IsValidIndex(Index - 1) ? Keys[Index - 1] : FString(TEXT("001"));
	if (!SpineSpecs.Contains(Key))
	{
		// fix7: static-only versions are removed from the cycle; explicit -CBJQLoginBG=<static key> falls back to a spine version.
		int32 Fb = SpineBGIndexes.Num() > 0 ? SpineBGIndexes[0] : 1;
		const int32 P13 = CBJQLogin::FindLoginBGIndex(TEXT("013"));
		if (SpineBGIndexes.Contains(P13)) Fb = P13;
		const FString OldKey = Key;
		Index = Fb;
		Key = Keys.IsValidIndex(Fb - 1) ? Keys[Fb - 1] : FString(TEXT("013"));
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg_static_rejected key=%s fallback=%s"), *OldKey, *Key);
	}
	// Original Spine animation (route A) + original static background picture under it when this version has Spine data.
	if (const CBJQLogin::FSpineVersionSpec* Spec = SpineSpecs.Find(Key))
	{
		// fix4: cache hit -> instant switch (no PNG decode / JSON parse).
		if (TSharedPtr<FBGEntry>* HitPtr = BGCache.Find(Key))
		{
			TSharedPtr<FBGEntry> Hit = *HitPtr;
			BGCache.Remove(Key);
			BGCacheOrder.Remove(Key);
			SpineInstances = MoveTemp(Hit->Layers);
			for (FCBJQLoginSpineInstance* ReInst : SpineInstances) { if (ReInst) ReInst->Restart(); }
			BgImageTexture = Hit->BgImage.Get();
			BgImageName = Hit->BgImageName;
			Hit->BgImage.Reset();
			if (SpineInstances.Num() > 0)
			{
				SpineTexture = SpineInstances[0]->GetTexture();
				BGKey = Key;
				bLastLoadCached = true;
				PreloadTask.Reset();
				PreloadDirCursor = 1;
				PreloadActivateWall = GetWallNow() + 0.3;
				PreloadNextAllowedWall = PreloadActivateWall;
				UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg=%s source=spine_cached layers=%d bgimg=%s (%s) anims=%s index=%d/%d"),
					*Key, SpineInstances.Num(), BgImageTexture ? TEXT("ok") : TEXT("missing"),
					BgImageName.IsEmpty() ? TEXT("-") : *BgImageName, *Hit->Anims, Index, Total - 1);
				return;
			}
			UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN cache_entry_empty key=%s; reloading"), *Key);
		}
		FBGEntry Fresh;
		FString Err;
		if (BuildBGEntry(Key, *Spec, Fresh, Err))
		{
			SpineInstances = MoveTemp(Fresh.Layers);
			BgImageTexture = Fresh.BgImage.Get();
			BgImageName = Fresh.BgImageName;
			SpineTexture = SpineInstances[0]->GetTexture();
			BGKey = Key;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg=%s source=spine layers=%d/%d bgimg=%s (%s) anims=%s index=%d/%d"),
				*Key, SpineInstances.Num(), Spec->Layers.Num(), BgImageTexture ? TEXT("ok") : TEXT("missing"),
				BgImageName.IsEmpty() ? TEXT("-") : *BgImageName, *Fresh.Anims, Index, Total - 1);
			// fix5: kick off background neighbor preload 0.3s after this version becomes active.
			PreloadTask.Reset();
			PreloadDirCursor = 1;
			PreloadActivateWall = GetWallNow() + 0.3;
			PreloadNextAllowedWall = PreloadActivateWall;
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
	ApplyLoginBG(SpineBGIndexes.Num() > 0 ? CBJQLogin::NextSpineBGIndex(BGIndex, Delta, SpineBGIndexes) : CBJQLogin::NextLoginBGIndex(BGIndex, Delta, CBJQLogin::LoginBGKeys().Num()));
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN switch key=%s ms=%.1f cached=%d"), *BGKey, (FPlatformTime::Seconds() - T0) * 1000.0, bLastLoadCached ? 1 : 0);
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
	// fix4: cap the login screen to 60 fps (display refresh) unless -CBJQLoginUncapped (screenshots / benchmarks);
	// the previous t.MaxFPS is restored when leaving the login map.
	if (IConsoleVariable* FpsCV = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")))
	{
		if (!FParse::Param(FCommandLine::Get(), TEXT("CBJQLoginUncapped")))
		{
			PrevMaxFPS = FpsCV->GetFloat();
			FpsCV->Set(60.f, ECVF_SetByCode);
			bFPSCapped = true;
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN fps_cap=60 prev=%.1f uncapped=0"), PrevMaxFPS);
		}
		else
		{
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN fps_cap=0 uncapped=1"));
		}
	}
	FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginSwitchSeq="), SwitchSeq, false);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginSwitchInterval="), SwitchInterval);
	FParse::Value(FCommandLine::Get(), TEXT("CBJQLoginSwitchRepeats="), SwitchRepeats);
	SwitchRepeatLeft = FMath::Max(1, SwitchRepeats);
	LoadLoginLogo();
	LoadSpineRegistry();
	{
		TSet<FString> SpineKeys;
		for (const auto& Pair : SpineSpecs) SpineKeys.Add(Pair.Key);
		SpineBGIndexes = CBJQLogin::SpineOnlyBGIndexes(CBJQLogin::LoginBGKeys(), SpineKeys);
		UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN bg_versions spine=%d total=%d"), SpineBGIndexes.Num(), CBJQLogin::LoginBGKeys().Num());
	}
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
	RestoreFrameCap();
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
	// fix4 test hook: -CBJQLoginSwitchSeq=005,013,025,013 switches versions 0.7s apart (after the preload window).
	if (!SwitchSeq.IsEmpty() && State == CBJQLogin::EState::Login && SwitchStep == 0 && SwitchNextWall <= 0.0) SwitchNextWall = Now + 3.0;
	if (!SwitchSeq.IsEmpty() && SwitchNextWall > 0.0 && Now >= SwitchNextWall)
	{
		TArray<FString> Parts;
		SwitchSeq.ParseIntoArray(Parts, TEXT(","));
		if (SwitchStep >= Parts.Num() && SwitchRepeatLeft > 1)
		{
			--SwitchRepeatLeft;
			SwitchStep = 0;
		}
		if (SwitchStep < Parts.Num())
		{
			const int32 Idx = CBJQLogin::FindLoginBGIndex(Parts[SwitchStep]);
			if (Idx >= 0) CycleLoginBG(Idx - BGIndex);
			++SwitchStep;
			SwitchNextWall = Now + SwitchInterval;
		}
		else
		{
			SwitchNextWall = 0.0;
			QuitAtWall = Now + 0.3;
		}
	}
	// fix5: finish a completed background preload on the game thread, then schedule the next neighbor after a gap.
	if (State == CBJQLogin::EState::Login && SpineInstances.Num() > 0)
	{
		if (FinalizeTask.IsValid())
		{
			StepFinalize();
		}
		else if (PreloadTask.IsValid() && PreloadTask->bDone.Load())
		{
			FinalizePreloadTask();
		}
		if (!PreloadTask.IsValid() && !FinalizeTask.IsValid() && Now >= PreloadNextAllowedWall)
		{
			const TArray<FString>& Keys = CBJQLogin::LoginBGKeys();
			const int32 Count = SpineBGIndexes.Num();
			int32 Pos = SpineBGIndexes.IndexOfByKey(BGIndex);
			if (Pos == INDEX_NONE) Pos = 0;
			for (int32 Try = 0; Try < 2 && !PreloadTask.IsValid() && Count > 0; ++Try)
			{
				const int32 Dir = PreloadDirCursor;
				PreloadDirCursor = -Dir;
				const int32 NP = ((Pos + Dir) % Count + Count) % Count;
				const int32 NIdx = SpineBGIndexes[NP];
				const FString Key = Keys.IsValidIndex(NIdx - 1) ? Keys[NIdx - 1] : FString();
				if (Key.IsEmpty() || Key == BGKey || BGCache.Contains(Key)) continue;
				if (const CBJQLogin::FSpineVersionSpec* Spec = SpineSpecs.Find(Key))
				{
					StartPreloadTask(Key, NIdx, *Spec);
				}
			}
			if (!PreloadTask.IsValid()) PreloadNextAllowedWall = Now + 0.5;
		}
	}
	// fix3/fix4: once-per-5s perf log (fps, paints/s, advance_ms, frame p95, layers, key, state)
	{
		const double PerfNow = FPlatformTime::Seconds();
		if (PerfPrevTickWall > 0.0) PerfFrameMs.Add(static_cast<float>((PerfNow - PerfPrevTickWall) * 1000.0));
		PerfPrevTickWall = PerfNow;
		while (PerfFrameMs.Num() > 2000) PerfFrameMs.RemoveAt(0, 1);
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
			float P95 = 0.f;
			if (PerfFrameMs.Num() > 0)
			{
				TArray<float> Sorted = PerfFrameMs;
				Sorted.Sort();
				P95 = Sorted[FMath::Clamp(FMath::RoundToInt(Sorted.Num() * 0.95f), 0, Sorted.Num() - 1)];
			}
			float MaxMs = 0.f;
			for (float F : PerfFrameMs) MaxMs = FMath::Max(MaxMs, F);
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN perf fps=%.1f paints=%.1f/s advance_ms=%.3f frame_p95_ms=%.2f frame_max_ms=%.2f layers=%d key=%s state=%s cache=%d"),
				PerfFrames / PerfDt, Paints / PerfDt, PerfAdvCount > 0 ? PerfAdvMsSum / PerfAdvCount : 0.0, P95, MaxMs,
				SpineInstances.Num(), *BGKey, CBJQLogin::StateName(State), BGCache.Num());
			PerfLastWall = PerfNow;
			PerfFrameMs.Reset();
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
		if (SimInput == TEXT("slate_click"))
		{
			// fix7: real Slate hit-test click at viewport center (goes through NativeOnMouseButtonDown -> OnEnterRequested("click")).
			bool bOk = false;
			if (GEngine && GEngine->GameViewport)
			{
				if (TSharedPtr<SViewport> VP = GEngine->GameViewport->GetGameViewportWidget())
				{
					bOk = CBJQSlateClick::InjectViewportLocal(VP->GetCachedGeometry().GetLocalSize() * 0.5f);
				}
			}
			UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN sim=slate_click injected=%d"), bOk ? 1 : 0);
		}
		else if (LoginWidget) LoginWidget->SimulateEnterInput(SimInput);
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
