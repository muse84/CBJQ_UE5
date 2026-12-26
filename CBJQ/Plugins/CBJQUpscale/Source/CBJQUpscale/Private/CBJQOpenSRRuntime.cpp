#include "CBJQOpenSRRuntime.h"

#include "CBJQUpscaleSettings.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "HAL/Event.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformProcess.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "RHI.h"
#include "RHICommandList.h"
#include "Stats/Stats.h"

#if PLATFORM_WINDOWS
#include "ID3D12DynamicRHI.h"
#include <Windows.h>
#include <d3d12.h>
#endif

DEFINE_LOG_CATEGORY_STATIC(LogCBJQOpenSR, Log, All);

DECLARE_STATS_GROUP(TEXT("CBJQ OpenSR"), STATGROUP_CBJQOpenSR, STATCAT_Advanced);
DECLARE_FLOAT_COUNTER_STAT(TEXT("OpenSR GPU Last ms"), STAT_CBJQOpenSR_GpuLastMs, STATGROUP_CBJQOpenSR);
DECLARE_FLOAT_COUNTER_STAT(TEXT("OpenSR GPU Avg ms"), STAT_CBJQOpenSR_GpuAvgMs, STATGROUP_CBJQOpenSR);

static TAutoConsoleVariable<int32> CVarOpenSREnabled(
	TEXT("r.CBJQ.OpenSR.Enabled"), -1,
	TEXT("0 disables OpenSR, 1 enables OpenSR, -1 (default) follows UCBJQUpscaleSettings::bEnableOpenSR."));
static TAutoConsoleVariable<int32> CVarOpenSRPreset(
	TEXT("r.CBJQ.OpenSR.Preset"), -1,
	TEXT("OpenSR preset override: 0=K, 1=L, 2=M, -1 (default) follows UCBJQUpscaleSettings::Preset."));
static TAutoConsoleVariable<float> CVarOpenSRScreenPercentage(
	TEXT("r.CBJQ.OpenSR.ScreenPercentage"), 66.6667f,
	TEXT("Primary render resolution percentage (render width/height fraction of output) when OpenSR view family is active."));
static TAutoConsoleVariable<FString> CVarOpenSRDlssPath(
	TEXT("r.CBJQ.OpenSR.DlssPath"), TEXT(""),
	TEXT("Optional override path to nvngx_dlss.dll (weights are read by OpenSR from this file; it is not loaded by CBJQ code)."));
static TAutoConsoleVariable<int32> CVarOpenSRLogCsv(
	TEXT("r.CBJQ.OpenSR.LogCsv"), 0,
	TEXT("1 buffers per-frame GetInfo gpu_ms samples and writes a CSV to Project/Saved/Profiling once at module shutdown (no per-frame disk I/O)."));

namespace
{
#if PLATFORM_WINDOWS
	FString ToWinPath(FString Path)
	{
		Path.ReplaceInline(TEXT("/"), TEXT("\\"));
		return Path;
	}

	FString GetOwnModuleDirectory()
	{
		static const uint8 AnchorAddress = 0;
		HMODULE Module = nullptr;
		if (GetModuleHandleExW(
			GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
			reinterpret_cast<const wchar_t*>(&AnchorAddress), &Module) && Module)
		{
			wchar_t Buffer[MAX_PATH * 4] = {};
			const DWORD Length = GetModuleFileNameW(Module, Buffer, UE_ARRAY_COUNT(Buffer));
			if (Length > 0 && Length < UE_ARRAY_COUNT(Buffer))
			{
				FString Path = FString::ConstructFromPtrSize(Buffer, Length);
				Path.ReplaceInline(TEXT("\\"), TEXT("/"));
				return FPaths::GetPath(Path);
			}
		}
		return FString();
	}

	void WaitForFenceIdle(ID3D12Device* Device, ID3D12CommandQueue* Queue)
	{
		if (!Device || !Queue)
		{
			return;
		}
		ID3D12Fence* Fence = nullptr;
		if (SUCCEEDED(Device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&Fence))) && Fence)
		{
			if (SUCCEEDED(Queue->Signal(Fence, 1)))
			{
				if (Fence->GetCompletedValue() < 1)
				{
					HANDLE Event = CreateEventW(nullptr, 0, 0, nullptr);
					if (Event)
					{
						if (SUCCEEDED(Fence->SetEventOnCompletion(1, Event)))
						{
							WaitForSingleObject(Event, 30000);
						}
						CloseHandle(Event);
					}
				}
			}
			Fence->Release();
		}
	}
#endif

	FString GetApiError(OsrApi& Api, const FString& Fallback)
	{
		char Buffer[1024] = {};
		if (Api.GetLastError && Api.GetLastError(Buffer, sizeof(Buffer)) >= 0 && Buffer[0] != 0)
		{
			return FString(UTF8_TO_TCHAR(Buffer));
		}
		return Fallback;
	}

#if PLATFORM_WINDOWS
	class FOpenSRCreateWorker final : public FRunnable
	{
	public:
		OsrApi ApiCopy{};
		LUID AdapterLuid{};
		ID3D12Device* Device = nullptr;
		uint32 Preset = 0;
		uint32 RenderWidth = 0, RenderHeight = 0, OutputWidth = 0, OutputHeight = 0;
		FString DlssPath, CacheDir, DataDir, LogPath;
		FEvent* DoneEvent = nullptr;

		int32 CheckRc = OSR_FAILED;
		int32 CreateRc = OSR_FAILED;
		void* Context = nullptr;
		bool bReady = false;
		FString ErrorMessage;

		virtual uint32 Run() override
		{
			const FString DlssW = ToWinPath(DlssPath);
			const FString CacheW = ToWinPath(CacheDir);
			const FString DataW = ToWinPath(DataDir);
			const FString LogW = ToWinPath(LogPath);

			OsrCreateInfo Ci{};
			Ci.size = sizeof(OsrCreateInfo);
			Ci.preset = Preset;
			// UE uses reversed-Z depth. K's auto-exposure chain is NOT ported (opensr_api.h:45), so do not set
			// OSR_CREATE_AUTO_EXPOSURE; pass explicit pre_exposure per frame. L/M compute exposure internally.
			Ci.flags = OSR_CREATE_HDR | OSR_CREATE_MV_LOW_RES | OSR_CREATE_DEPTH_INVERTED;
			Ci.backend = OSR_BACKEND_D3D12;
			Ci.d3d12_device = Device;
			Ci.max_render_width = FMath::Max(RenderWidth, OutputWidth);
			Ci.max_render_height = FMath::Max(RenderHeight, OutputHeight);
			Ci.output_width = OutputWidth;
			Ci.output_height = OutputHeight;
			Ci.dlss_path = reinterpret_cast<const wchar_t*>(*DlssW);
			Ci.cache_dir = reinterpret_cast<const wchar_t*>(*CacheW);
			Ci.data_dir = reinterpret_cast<const wchar_t*>(*DataW);
			Ci.log_path = reinterpret_cast<const wchar_t*>(*LogW);
			Ci.options = 0;

			CheckRc = ApiCopy.Check ? ApiCopy.Check(&AdapterLuid, Ci.dlss_path) : OSR_UNSUPPORTED;
			if (CheckRc != OSR_OK)
			{
				ErrorMessage = FString::Printf(TEXT("OsrApi::Check failed rc=%d: %s"), CheckRc, *GetApiError(ApiCopy, TEXT("adapter/nvngx_dlss.dll rejected")));
			}
			else if (ApiCopy.Create)
			{
				CreateRc = ApiCopy.Create(&Ci, &Context);
				if (CreateRc != OSR_OK || !Context)
				{
					ErrorMessage = FString::Printf(TEXT("OsrApi::Create failed rc=%d: %s"), CreateRc, *GetApiError(ApiCopy, TEXT("no detail")));
				}
				else
				{
					OsrInfo Info{};
					Info.size = sizeof(OsrInfo);
					ApiCopy.GetInfo(Context, &Info);
					bReady = (Info.state == OSR_STATE_READY);
					if (!bReady)
					{
						ErrorMessage = FString::Printf(TEXT("Context returned state=%u (expected READY=1): %s"), Info.state, UTF8_TO_TCHAR(Info.message));
					}
				}
			}

			if (DoneEvent)
			{
				DoneEvent->Trigger();
			}
			return bReady ? 0u : 1u;
		}
	};
#endif
}

FCBJQOpenSRRuntime::~FCBJQOpenSRRuntime()
{
	Shutdown();
}

void FCBJQOpenSRRuntime::Initialize()
{
	if (GetDefault<UCBJQUpscaleSettings>()->bAutoLoadLibrary)
	{
		if (!EnsureLibraryLoaded())
		{
			UE_LOG(LogCBJQOpenSR, Warning, TEXT("OpenSR library preload deferred/failed: %s"), *LibraryError);
		}
	}
	CsvSessionTag = FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S"));
}

void FCBJQOpenSRRuntime::Shutdown()
{
	if (bShutdownDone)
	{
		return;
	}
	bShuttingDown.store(true);

	// Must run on game thread so no render thread pass is recording against a context we are about to Destroy.
	if (IsInGameThread())
	{
		FlushRenderingCommands();
	}
	{
		FScopeLock Lock(&ContextsMutex);
		DestroyAllContexts();
	}
	FlushStatsCsv();

#if PLATFORM_WINDOWS
	if (ModuleHandle)
	{
		FreeLibrary(static_cast<HMODULE>(ModuleHandle));
		ModuleHandle = nullptr;
	}
#endif
	bApiResolved = false;
	bShutdownDone = true;
}

bool FCBJQOpenSRRuntime::IsFeatureEnabled() const
{
	if (bShuttingDown.load() || bRuntimeFailed.load())
	{
		return false;
	}
	const int32 CVarValue = CVarOpenSREnabled.GetValueOnAnyThread();
	const bool bEnabled = (CVarValue == -1) ? GetDefault<UCBJQUpscaleSettings>()->bEnableOpenSR : (CVarValue != 0);
#if PLATFORM_WINDOWS
	return bEnabled && IsRHID3D12();
#else
	return false;
#endif
}

bool FCBJQOpenSRRuntime::IsRuntimeAvailable() const
{
#if PLATFORM_WINDOWS
	return !bShuttingDown.load() && !bRuntimeFailed.load() && bApiResolved && IsRHID3D12();
#else
	return false;
#endif
}

float FCBJQOpenSRRuntime::GetScreenPercentageFraction() const
{
	return FMath::Clamp(CVarOpenSRScreenPercentage.GetValueOnAnyThread(), 25.0f, 100.0f) * 0.01f;
}

int32 FCBJQOpenSRRuntime::GetEffectivePreset() const
{
	const int32 CVarPreset = CVarOpenSRPreset.GetValueOnAnyThread();
	if (CVarPreset >= 0 && CVarPreset <= 2)
	{
		return CVarPreset;
	}
	return FMath::Clamp(static_cast<int32>(GetDefault<UCBJQUpscaleSettings>()->Preset), 0, 2);
}

bool FCBJQOpenSRRuntime::IsStrictFailure() const
{
	return GetDefault<UCBJQUpscaleSettings>()->bStrictFailure;
}

bool FCBJQOpenSRRuntime::AreFormatsSupported(uint32 ColorFormat, uint32 DepthFormat, uint32 MotionFormat, uint32 OutputFormat, FString& OutReason) const
{
#if PLATFORM_WINDOWS
	auto IsColorOk = [](uint32 F) -> bool
	{
		switch (static_cast<DXGI_FORMAT>(F))
		{
		case DXGI_FORMAT_R16G16B16A16_FLOAT:
		case DXGI_FORMAT_R11G11B10_FLOAT:
		case DXGI_FORMAT_R32G32B32A32_FLOAT:
		case DXGI_FORMAT_R8G8B8A8_UNORM:
		case DXGI_FORMAT_B8G8R8A8_UNORM:
		case DXGI_FORMAT_R10G10B10A2_UNORM:
		case DXGI_FORMAT_R9G9B9E5_SHAREDEXP:
			return true;
		default: return false;
		}
	};
	auto IsDepthOk = [](uint32 F) -> bool
	{
		switch (static_cast<DXGI_FORMAT>(F))
		{
		case DXGI_FORMAT_R32_FLOAT:
		case DXGI_FORMAT_D32_FLOAT:
		// UE SceneDepth is PF_DepthStencil -> D32_FLOAT_S8X24 (typeless backing). Accept both so
		// the OpenSR runtime can inspect/bind the resource itself; if the runtime rejects them we
		// need an explicit R32_FLOAT conversion pass instead.
		case DXGI_FORMAT_D32_FLOAT_S8X24_UINT:
		case DXGI_FORMAT_R32G8X24_TYPELESS:
		case DXGI_FORMAT_D24_UNORM_S8_UINT:
		case DXGI_FORMAT_R16_UNORM:
		case DXGI_FORMAT_R16_TYPELESS:
		case DXGI_FORMAT_R24G8_TYPELESS:
			return true;
		default: return false;
		}
	};
	auto IsMotionOk = [](uint32 F) -> bool
	{
		return F == static_cast<uint32>(DXGI_FORMAT_R16G16_FLOAT) || F == static_cast<uint32>(DXGI_FORMAT_R32G32_FLOAT);
	};
	auto IsOutputOk = [](uint32 F) -> bool
	{
		switch (static_cast<DXGI_FORMAT>(F))
		{
		case DXGI_FORMAT_R16G16B16A16_FLOAT:
		case DXGI_FORMAT_R11G11B10_FLOAT:
		case DXGI_FORMAT_R32G32B32A32_FLOAT:
		case DXGI_FORMAT_R8G8B8A8_UNORM:
		case DXGI_FORMAT_R8G8B8A8_UNORM_SRGB:
		case DXGI_FORMAT_B8G8R8A8_UNORM:
		case DXGI_FORMAT_B8G8R8A8_UNORM_SRGB:
		case DXGI_FORMAT_R10G10B10A2_UNORM:
		case DXGI_FORMAT_R9G9B9E5_SHAREDEXP:
			return true;
		default: return false;
		}
	};

	if (!IsColorOk(ColorFormat)) { OutReason = FString::Printf(TEXT("color DXGI_FORMAT=%u not in OpenSR supported list"), ColorFormat); return false; }
	if (!IsDepthOk(DepthFormat)) { OutReason = FString::Printf(TEXT("depth DXGI_FORMAT=%u not in OpenSR supported list"), DepthFormat); return false; }
	if (!IsMotionOk(MotionFormat)) { OutReason = FString::Printf(TEXT("motion DXGI_FORMAT=%u not in OpenSR supported list (need RG16F/RG32F)"), MotionFormat); return false; }
	if (!IsOutputOk(OutputFormat)) { OutReason = FString::Printf(TEXT("output DXGI_FORMAT=%u not in OpenSR supported list"), OutputFormat); return false; }
	return true;
#else
	OutReason = TEXT("OpenSR D3D12 backend requires Windows");
	return false;
#endif
}

bool FCBJQOpenSRRuntime::EnsureLibraryLoaded()
{
#if PLATFORM_WINDOWS
	if (bApiResolved && ModuleHandle)
	{
		return true;
	}

	TArray<FString> CandidateRoots;
	if (const FString EnvDir = FPlatformMisc::GetEnvironmentVariable(TEXT("CBJQ_OPENSR_DIR")); !EnvDir.IsEmpty())
	{
		CandidateRoots.Add(EnvDir);
	}
	CandidateRoots.Add(FPaths::Combine(FPaths::ProjectDir(), TEXT("Binaries/ThirdParty/OpenSR/Win64")));
	const FString OwnDir = GetOwnModuleDirectory();
	if (!OwnDir.IsEmpty())
	{
		CandidateRoots.Add(OwnDir);
	}

	FString ChosenDllPath;
	FString ChosenRoot;
	for (const FString& RawRoot : CandidateRoots)
	{
		FString Root = RawRoot;
		Root.ReplaceInline(TEXT("\\"), TEXT("/"));
		Root = FPaths::ConvertRelativePathToFull(Root);
		const FString DllCandidate = Root / TEXT("OpenSrRuntime.dll");
		if (FPaths::FileExists(DllCandidate))
		{
			ChosenDllPath = DllCandidate;
			ChosenRoot = Root;
			break;
		}
	}

	if (ChosenDllPath.IsEmpty())
	{
		LibraryError = TEXT("OpenSrRuntime.dll not found in CBJQ_OPENSR_DIR, Project/Binaries/ThirdParty/OpenSR/Win64, or plugin module directory");
		return false;
	}

	HMODULE Handle = LoadLibraryW(reinterpret_cast<const wchar_t*>(*ToWinPath(ChosenDllPath)));
	if (!Handle)
	{
		LibraryError = FString::Printf(TEXT("LoadLibraryW failed for %s (Win32 error %u; check dependent runtime DLLs on PATH/side-by-side)"), *ChosenDllPath, GetLastError());
		return false;
	}

	union FCbjqGetApiPtr { FARPROC Raw; PFN_OsrGetApi Fn; }; FCbjqGetApiPtr CastFn; CastFn.Raw = GetProcAddress(Handle, "OsrGetApi"); PFN_OsrGetApi GetApiFn = CastFn.Fn;
	if (!GetApiFn)
	{
		FreeLibrary(Handle);
		LibraryError = TEXT("OpenSrRuntime.dll exports no OsrGetApi symbol");
		return false;
	}

	OsrApi NewApi{};
	const int32 GetApiRc = GetApiFn(OSR_ABI_VERSION, &NewApi);
	if (GetApiRc != OSR_OK || NewApi.abi_version != OSR_ABI_VERSION || !NewApi.Create || !NewApi.Evaluate || !NewApi.Destroy || !NewApi.GetInfo)
	{
		FreeLibrary(Handle);
		LibraryError = FString::Printf(TEXT("OsrGetApi(ABI %d) failed rc=%d returned_abi=%u"), OSR_ABI_VERSION, GetApiRc, NewApi.abi_version);
		return false;
	}

	ModuleHandle = static_cast<void*>(Handle);
	Api = NewApi;
	bApiResolved = true;
	RuntimeDirectory = ChosenRoot;
	DataDirectory = ChosenRoot / TEXT("opensr");
	if (!FPaths::DirectoryExists(DataDirectory))
	{
		UE_LOG(LogCBJQOpenSR, Warning, TEXT("OpenSR data directory missing: %s (expected folder containing shaders\\*.spv)"), *DataDirectory);
	}
	UE_LOG(LogCBJQOpenSR, Log, TEXT("Loaded OpenSR runtime %s (data_dir=%s, version macro %s)"), *ChosenDllPath, *DataDirectory, UTF8_TO_TCHAR(OSR_RUNTIME_VERSION));
	return true;
#else
	LibraryError = TEXT("OpenSR D3D12 loader is Windows-only");
	return false;
#endif
}

FString FCBJQOpenSRRuntime::ResolveNvngxDllPath() const
{
	FString Path = CVarOpenSRDlssPath.GetValueOnAnyThread();
	if (Path.IsEmpty())
	{
		Path = GetDefault<UCBJQUpscaleSettings>()->NvngxDllPath;
	}
	if (Path.IsEmpty() || !FPaths::FileExists(Path))
	{
		// Portable secondary candidate: nvngx_dlss.dll placed next to project binaries.
		const FString ProjectCandidate = FPaths::Combine(FPaths::ProjectDir(), TEXT("Binaries/Win64/nvngx_dlss.dll"));
		if (FPaths::FileExists(ProjectCandidate))
		{
			return ProjectCandidate;
		}
	}
	return Path;
}

FString FCBJQOpenSRRuntime::ResolveDlssError(const char* Fallback) const
{
	return GetApiError(const_cast<OsrApi&>(Api), UTF8_TO_TCHAR(Fallback));
}

FOpenSRContextRecord* FCBJQOpenSRRuntime::GetOrCreateContext(
	uint64 ViewKey, uint32 RenderWidth, uint32 RenderHeight, uint32 OutputWidth, uint32 OutputHeight, int32 Preset, const void* ScenePtr)
{
#if PLATFORM_WINDOWS
	if (bShuttingDown.load() || bRuntimeFailed.load())
	{
		return nullptr;
	}
	FScopeLock Lock(&ContextsMutex);
	if (!EnsureLibraryLoaded())
	{
		ReportFailure(LibraryError);
		return nullptr;
	}

	if (TUniquePtr<FOpenSRContextRecord>* Found = Contexts.Find(ViewKey))
	{
		FOpenSRContextRecord* Existing = Found->Get();
		const bool bSameShape = Existing->RenderWidth == RenderWidth && Existing->RenderHeight == RenderHeight &&
			Existing->OutputWidth == OutputWidth && Existing->OutputHeight == OutputHeight && Existing->Preset == Preset;
		if (bSameShape && Existing->Handle)
		{
			return Existing;
		}
		// Size or preset changed: safely release the old context BEFORE creating the replacement.
		DestroyContextRecord(*Existing);
		Contexts.Remove(ViewKey);
	}

	const FString NvngxPath = ResolveNvngxDllPath();
	if (NvngxPath.IsEmpty() || !FPaths::FileExists(NvngxPath))
	{
		ReportFailure(FString::Printf(TEXT("nvngx_dlss.dll not found at '%s' (set NvngxDllPath or r.CBJQ.OpenSR.DlssPath)"), *NvngxPath));
		return nullptr;
	}
	if (DataDirectory.IsEmpty() || !FPaths::DirectoryExists(DataDirectory))
	{
		ReportFailure(FString::Printf(TEXT("OpenSR data_dir missing: %s (copy upstream opensr/ folder beside OpenSrRuntime.dll)"), *DataDirectory));
		return nullptr;
	}

	const FString SavedDir = FPaths::ProjectSavedDir();
	const FString CacheDir = SavedDir / TEXT("OpenSR/Cache");
	const FString LogDir = SavedDir / TEXT("Logs");
	IFileManager::Get().MakeDirectory(*CacheDir, true);
	IFileManager::Get().MakeDirectory(*LogDir, true);

	ID3D12DynamicRHI* D3D12RHI = GetID3D12DynamicRHI();
	ID3D12Device* Device = D3D12RHI->RHIGetDevice_NoMGPU();
	if (!Device)
	{
		ReportFailure(TEXT("RHIGetDevice_NoMGPU returned null"));
		return nullptr;
	}
	const LUID Luid = Device->GetAdapterLuid();

	FOpenSRCreateWorker Worker;
	Worker.ApiCopy = Api;
	Worker.AdapterLuid = Luid;
	Worker.Device = Device;
	Worker.Preset = static_cast<uint32>(Preset);
	Worker.RenderWidth = RenderWidth;
	Worker.RenderHeight = RenderHeight;
	Worker.OutputWidth = OutputWidth;
	Worker.OutputHeight = OutputHeight;
	Worker.DlssPath = NvngxPath;
	Worker.CacheDir = CacheDir;
	Worker.DataDir = DataDirectory; // Folder containing shaders/ and .spv payloads.
	Worker.LogPath = LogDir / (FString::Printf(TEXT("OpenSR_P%d.log"), Preset));
	Worker.DoneEvent = FPlatformProcess::GetSynchEventFromPool(false);

	FRunnableThread* Thread = FRunnableThread::Create(&Worker, TEXT("CBJQOpenSRCreateWorker"), 0, TPri_Normal);
	if (!Thread)
	{
		FPlatformProcess::ReturnSynchEventToPool(Worker.DoneEvent);
		ReportFailure(TEXT("Failed to spawn worker thread for OsrApi::Create"));
		return nullptr;
	}
	// Block only for this one-time context build; OsrApi::Create itself executes on the worker thread and builds to READY.
	Worker.DoneEvent->Wait();
	Thread->WaitForCompletion();
	delete Thread;
	FPlatformProcess::ReturnSynchEventToPool(Worker.DoneEvent);

	if (!Worker.bReady || !Worker.Context)
	{
		// Never retry Create every render frame after a deterministic failure.
		ReportFailure(Worker.ErrorMessage);
		return nullptr;
	}

	TUniquePtr<FOpenSRContextRecord> NewRecord = MakeUnique<FOpenSRContextRecord>();
	NewRecord->Handle = Worker.Context;
	NewRecord->RenderWidth = RenderWidth;
	NewRecord->RenderHeight = RenderHeight;
	NewRecord->OutputWidth = OutputWidth;
	NewRecord->OutputHeight = OutputHeight;
	NewRecord->Preset = Preset;
	NewRecord->LastScenePtr = ScenePtr;
	NewRecord->bResetHistory.store(true);

	FOpenSRContextRecord* Result = NewRecord.Get();
	Contexts.Add(ViewKey, MoveTemp(NewRecord));
	UE_LOG(LogCBJQOpenSR, Log, TEXT("OpenSR context READY preset=%d render=%ux%u output=%ux%u"), Preset, RenderWidth, RenderHeight, OutputWidth, OutputHeight);
	return Result;
#else
	return nullptr;
#endif
}

int32 FCBJQOpenSRRuntime::EvaluateOnCommandList(void* ContextHandle, const OsrFrame& Frame, FRHICommandListBase& RHICmdListBase)
{
#if PLATFORM_WINDOWS
	ID3D12DynamicRHI* D3D12RHI = GetID3D12DynamicRHI();
	ID3D12GraphicsCommandList* CommandList = D3D12RHI->RHIGetGraphicsCommandList(RHICmdListBase, 0);
	const int32 EvalRc = Api.Evaluate(ContextHandle, &Frame, CommandList);
	D3D12RHI->RHIFinishExternalComputeWork(RHICmdListBase, 0, CommandList);
	return EvalRc;
#else
	return OSR_UNSUPPORTED;
#endif
}

void FCBJQOpenSRRuntime::OnEvaluateComplete(FOpenSRContextRecord* Record, int32 EvalRc)
{
	if (!Record || !Record->Handle)
	{
		return;
	}
	OsrInfo Info{};
	Info.size = sizeof(OsrInfo);
	Api.GetInfo(Record->Handle, &Info);
	SET_FLOAT_STAT(STAT_CBJQOpenSR_GpuLastMs, Info.gpu_ms_last);
	SET_FLOAT_STAT(STAT_CBJQOpenSR_GpuAvgMs, Info.gpu_ms_average);

	const uint64 FrameIndex = EvaluatedFrameCount.fetch_add(1);
	if (CVarOpenSRLogCsv.GetValueOnRenderThread() != 0)
	{
		FCBJQOpenSRStatsRow Row;
		Row.Frame = FrameIndex;
		Row.Preset = Record->Preset;
		Row.EvalRc = EvalRc;
		Row.GpuLastMs = Info.gpu_ms_last;
		Row.GpuAvgMs = Info.gpu_ms_average;
		Row.RenderWidth = Record->RenderWidth;
		Row.RenderHeight = Record->RenderHeight;
		Row.OutputWidth = Record->OutputWidth;
		Row.OutputHeight = Record->OutputHeight;
		AppendStatsRow(Row);
	}

	if (FrameIndex % 60 == 0)
	{
		UE_LOG(LogCBJQOpenSR, Verbose, TEXT("OpenSR gpu_ms last=%.3f avg=%.3f frames=%u"), Info.gpu_ms_last, Info.gpu_ms_average, Info.frames);
	}
	if (EvalRc != OSR_OK || Info.state == OSR_STATE_FAILED)
	{
		const FString Detail = Info.message[0] ? FString(UTF8_TO_TCHAR(Info.message)) : ResolveDlssError("Evaluate failed");
		ReportFailure(FString::Printf(TEXT("OsrApi::Evaluate failed rc=%d state=%u: %s"), EvalRc, Info.state, *Detail));
	}
}

void FCBJQOpenSRRuntime::ReportFailure(const FString& Reason)
{
	bRuntimeFailed.store(true);
	UE_LOG(LogCBJQOpenSR, Error, TEXT("OpenSR failure (latched for session; subsequent frames fall back to default TSR): %s"), *Reason);
	if (IsStrictFailure())
	{
		ensureMsgf(false, TEXT("CBJQ OpenSR strict failure: %s"), *Reason);
	}
}

void FCBJQOpenSRRuntime::DestroyContextRecord(FOpenSRContextRecord& Record)
{
#if PLATFORM_WINDOWS
	if (Record.Handle && bApiResolved && Api.Destroy)
	{
		// OpenSR requires the device idle for this context's prior work before Destroy.
		WaitForGraphicsQueueIdle();
		Api.Destroy(Record.Handle);
	}
#endif
	Record.Handle = nullptr;
}

void FCBJQOpenSRRuntime::DestroyAllContexts()
{
	for (TPair<uint64, TUniquePtr<FOpenSRContextRecord>>& Pair : Contexts)
	{
		if (Pair.Value.IsValid())
		{
			DestroyContextRecord(*Pair.Value);
		}
	}
	Contexts.Empty();
}

void FCBJQOpenSRRuntime::WaitForGraphicsQueueIdle()
{
#if PLATFORM_WINDOWS
	if (IsRHID3D12())
	{
		ID3D12DynamicRHI* D3D12RHI = GetID3D12DynamicRHI();
		WaitForFenceIdle(D3D12RHI->RHIGetDevice_NoMGPU(), D3D12RHI->RHIGetCommandQueue());
	}
#endif
}

void FCBJQOpenSRRuntime::AppendStatsRow(const FCBJQOpenSRStatsRow& Row)
{
	FScopeLock Lock(&StatsMutex);
	if (StatsRows.Num() < 200000)
	{
		StatsRows.Add(Row);
	}
}

void FCBJQOpenSRRuntime::FlushStatsCsv()
{
	FScopeLock Lock(&StatsMutex);
	if (StatsRows.Num() == 0)
	{
		return;
	}
	// Single non-blocking-on-render-thread write at shutdown; never open/write files per frame in RDG callbacks.
	const FString OutDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Profiling"));
	IFileManager::Get().MakeDirectory(*OutDir, true);
	FString Csv = TEXT("frame,preset,eval_rc,gpu_ms_last,gpu_ms_avg,render_w,render_h,output_w,output_h\n");
	for (const FCBJQOpenSRStatsRow& Row : StatsRows)
	{
		Csv += FString::Printf(TEXT("%llu,%d,%d,%.4f,%.4f,%u,%u,%u,%u\n"),
			static_cast<unsigned long long>(Row.Frame), Row.Preset, Row.EvalRc,
			Row.GpuLastMs, Row.GpuAvgMs, Row.RenderWidth, Row.RenderHeight, Row.OutputWidth, Row.OutputHeight);
	}
	const FString OutFile = OutDir / (TEXT("CBJQOpenSR_") + CsvSessionTag + TEXT(".csv"));
	if (FFileHelper::SaveStringToFile(Csv, *OutFile, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		UE_LOG(LogCBJQOpenSR, Log, TEXT("Wrote OpenSR timing CSV (%d rows): %s"), StatsRows.Num(), *OutFile);
	}
	StatsRows.Empty();
}
