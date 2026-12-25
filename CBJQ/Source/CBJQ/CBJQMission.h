#pragma once

#include "CoreMinimal.h"
#include "CBJQMission.generated.h"

// M5 mission pacing (pure rules so Automation tests can verify without a world).
USTRUCT()
struct FCBJQMissionRules
{
	GENERATED_BODY()
	static constexpr float MissionDuration = 600.f;      // 10 logical minutes
	static constexpr float BossSpawnTime = 540.f;        // boss pressure point near the end
	static constexpr float WaveInterval = 8.f;
	static constexpr int32 MaxAliveEnemies = 6;

	enum class EPhase : uint8 { NotStarted, Active, Cleared, Failed };

	EPhase Phase = EPhase::NotStarted;
	float Elapsed = 0.f;
	float NextWaveTime = 0.f;
	int32 WaveIndex = 0;
	bool bBossSpawned = false;
	bool bBossDead = false;
	// Runtime pacing (defaults match the M5 ten-minute mission; DemoLevel slices may override).
	float DurationSeconds = MissionDuration;
	float BossSpawnSeconds = BossSpawnTime;
	float WaveIntervalSeconds = WaveInterval;
	int32 MaxAliveLimit = MaxAliveEnemies;

	void Configure(float InDuration, float InBossSpawn, float InWaveInterval, int32 InMaxAlive)
	{
		DurationSeconds = FMath::Max(1.f, InDuration);
		BossSpawnSeconds = FMath::Max(0.f, InBossSpawn);
		WaveIntervalSeconds = FMath::Max(0.1f, InWaveInterval);
		MaxAliveLimit = FMath::Max(1, InMaxAlive);
	}
	void Start() { *this = FCBJQMissionRules(); Phase = EPhase::Active; NextWaveTime = 0.f; }
	void Tick(float DeltaSeconds, int32 AliveEnemies)
	{
		if (Phase != EPhase::Active) return;
		Elapsed += FMath::Max(0.f, DeltaSeconds);
		if (Elapsed >= BossSpawnSeconds) bBossSpawned = true;
		if (Elapsed >= DurationSeconds && bBossSpawned && bBossDead && AliveEnemies <= 0)
		{
			Phase = EPhase::Cleared;
		}
	}
	void NotifyBossDead() { bBossDead = true; }
	bool ShouldSpawnWave(int32 AliveEnemies, float DeltaSeconds)
	{
		if (Phase != EPhase::Active) return false;
		// Wave spawning stops at the mission duration so the remaining enemies + boss can be
		// cleared and the mission can settle into Cleared instead of spawning forever.
		if (Elapsed >= DurationSeconds) return false;
		if (AliveEnemies >= MaxAliveLimit) return false;
		if (Elapsed + DeltaSeconds < NextWaveTime) return false;
		NextWaveTime = FMath::Max(NextWaveTime + WaveIntervalSeconds, Elapsed + DeltaSeconds);
		++WaveIndex;
		return true;
	}
	void Fail() { if (Phase == EPhase::Active) Phase = EPhase::Failed; }
	bool IsCleared() const { return Phase == EPhase::Cleared; }
	bool IsFailed() const { return Phase == EPhase::Failed; }
	bool IsActive() const { return Phase == EPhase::Active; }
};
