#pragma once

#include "CoreMinimal.h"
#include "opensr_api.h"
#include <atomic>

class FRHICommandListBase;

struct FOpenSRContextRecord
{
	void* Handle = nullptr;
	uint32 RenderWidth = 0;
	uint32 RenderHeight = 0;
	uint32 OutputWidth = 0;
	uint32 OutputHeight = 0;
	int32 Preset = 0;
	const void* LastScenePtr = nullptr;
	std::atomic<bool> bResetHistory{ true };

	FOpenSRContextRecord() = default;
	FOpenSRContextRecord(const FOpenSRContextRecord&) = delete;
	FOpenSRContextRecord& operator=(const FOpenSRContextRecord&) = delete;
};

struct FCBJQOpenSRStatsRow
{
	uint64 Frame = 0;
	int32 Preset = 0;
	int32 EvalRc = 0;
	float GpuLastMs = 0.0f;
	float GpuAvgMs = 0.0f;
	uint32 RenderWidth = 0;
	uint32 RenderHeight = 0;
	uint32 OutputWidth = 0;
	uint32 OutputHeight = 0;
};

/** Owns the dynamically loaded OpenSR C API table and per-view D3D12 contexts. */
class FCBJQOpenSRRuntime
{
public:
	FCBJQOpenSRRuntime() = default;
	~FCBJQOpenSRRuntime();

	void Initialize();
	void Shutdown();

	bool IsFeatureEnabled() const;
	/** True when the runtime DLL/API is loaded and the process can actually run OpenSR (independent of the enable switch). */
	bool IsRuntimeAvailable() const;
	float GetScreenPercentageFraction() const;
	int32 GetEffectivePreset() const;
	bool IsStrictFailure() const;

	bool AreFormatsSupported(uint32 ColorFormat, uint32 DepthFormat, uint32 MotionFormat, uint32 OutputFormat, FString& OutReason) const;

	/** Called on the render thread from ITemporalUpscaler::AddPasses. Never calls Create on the calling thread. */
	FOpenSRContextRecord* GetOrCreateContext(uint64 ViewKey, uint32 RenderWidth, uint32 RenderHeight, uint32 OutputWidth, uint32 OutputHeight, int32 Preset, const void* ScenePtr);

	/** Must be called immediately from the RDG pass with the UE executing command list wrapper. */
	int32 EvaluateOnCommandList(void* ContextHandle, const OsrFrame& Frame, FRHICommandListBase& RHICmdListBase);
	void OnEvaluateComplete(FOpenSRContextRecord* Record, int32 EvalRc);

	void ReportFailure(const FString& Reason);

private:
	bool EnsureLibraryLoaded();
	FString ResolveNvngxDllPath() const;
	FString ResolveDlssError(const char* Fallback) const;
	void DestroyContextRecord(FOpenSRContextRecord& Record);
	void DestroyAllContexts();
	void WaitForGraphicsQueueIdle();
	void AppendStatsRow(const FCBJQOpenSRStatsRow& Row);
	void FlushStatsCsv();

	bool IsEnabledCached = false;
	void* ModuleHandle = nullptr;
	OsrApi Api{};
	bool bApiResolved = false;
	FString RuntimeDirectory;
	FString DataDirectory;
	FString LibraryError;

	mutable FCriticalSection ContextsMutex;
	TMap<uint64, TUniquePtr<FOpenSRContextRecord>> Contexts;

	std::atomic<bool> bShuttingDown{ false };
	std::atomic<bool> bRuntimeFailed{ false };
	std::atomic<bool> bFailureLatchedLogged{ false };

	FCriticalSection StatsMutex;
	TArray<FCBJQOpenSRStatsRow> StatsRows;
	std::atomic<uint64> EvaluatedFrameCount{ 0 };
	FString CsvSessionTag;
	bool bShutdownDone = false;
};
