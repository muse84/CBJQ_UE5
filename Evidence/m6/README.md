# M6 起步证据（2026-12-24）

本次完成 M6 前两项最小可验证闭环：**按地图 Cook 通过** 与 **Cooked 内容下 `TimeScale=1` 实时 10 分钟 Standalone 通关且材质 fallback=0**。没有改只读源，也没有重导 Area01/Girl001。

## 1. 本轮修复

- **Cook 收集动态加载音频**：`CBJQ/Config/DefaultGame.ini` 增加 `[/Script/UnrealEd.ProjectPackagingSettings]` 与 `+DirectoriesToAlwaysCook=(Path="/Game/CBJQ/Audio")`。GameMode 通过 `LoadObject("/Game/CBJQ/Audio/SFX_*")` 动态加载，仅按地图 Cook 不会自动收集这 4 条 SoundWave。
- **音频 GC 悬空崩溃**：`CBJQMissionGameMode.h` 中 `TMap<FString, TObjectPtr<USoundBase>> Sounds` 补 `UPROPERTY()`。未加时首次实时运行 73s 在 `PlayCue -> PlaySound2D` 崩溃（约 60s GC 后指针悬空）；加后 604s 全程无崩溃，4394 次 audioEvents。
- **掩体默认材质**：`Pipeline/ue/m5_build_assets.py` 生成的 4 个 `CBJQCover` 立方体原先未赋材质，实时报告审计到 4 个 `WorldGridMaterial`。现复用 `M_CBJQ_WorldOpaque`，重建 `/Game/Maps/L_M5_Mission` 与 `L_M5_Mission_Original`。
- **Cook 日志目录忽略**：`.gitignore` 增加 `CBJQ/Build/`（Cook 生成 `CookerOpenOrder.log`）。

## 2. Cook 结果

脚本：`Pipeline/run_cook_m6.ps1 -TimeoutSec 1800`

- 命令：`UnrealEditor-Cmd.exe CBJQ.uproject -run=Cook -TargetPlatform=Windows -Map=/Game/Maps/L_M5_Mission+/Game/Maps/L_M5_Mission_Original+/Game/Maps/L_Dev_Lookdev -SkipZenStore ...`
- 日志 `Evidence/m6/cook/cook.log`，报告 `Evidence/m6/cook/cook_report.json`
- `ok=true`、`processExit=0`、`wallSeconds=15.2`（增量）
- `cookedAssetFileCount=645`、`cookedFileCount=657`、`Packages Cooked: 804`
- `errorLineCount=0`、`fallbackLogHitCount=0`
- 必需项全部落盘：3 张 `.umap`、`CBJQ/Audio/SFX_Fire.uasset`、`Areas/Area01/Materials`

说明：`-SkipZenStore` 让 Cook 产物落到 `CBJQ/Saved/Cooked/Windows/CBJQ/Content`；UE 5.9 默认写 Zen Store 时该目录没有 uasset。旧坏资产 `/Game/CBJQ/Operators/girl001/Animations/Face/*` 仍会触发 `-CookAll` 断言，但不在 M5 地图引用链，按地图 Cook 不受影响，本轮未删除旧资产。

## 3. 实时 10 分钟 Cooked Standalone

脚本：`Pipeline/run_standalone_m6.ps1 -RunCount 1 -TimeScale 1.0 -LabelPrefix realtime -EvidenceSubdir realtime -UseCookedContent -TimeoutSec 780`

- 地图 `/Game/Maps/L_M5_Mission`（Realistic），1280×720，`-CBJQTimeScale=1`，加载 Cooked 内容。
- 证据：`Evidence/m6/realtime/realtime.log`、`realtime.report.json`、`runs_summary.json`
- 结果：`ok=true`、`exit=0`、墙钟 `615.4s`（报告内 `wallSeconds=604.53s`，逻辑 `604.22s`）
- 任务：`cleared=true`、`failed=false`、Boss 第 540s 生成并击杀、`waves=76`、`kills=77`、`shots=4219`、`hits=655`、`skillCasts=25`、`switches=150`、`damageEvents=68`、`damageTaken=144`
- 敌人：`enemiesSpawned=77`、`navProjectedEnemies=77`、`navPathQueryEnemies=77`、`navFallbackEnemies=0`
- HUD：`hudPaintCount=204940`
- 音频：`audioCuesLoaded=4`、`audioEvents=4394`
- 材质审计：`materialCheckedActors=36`、`materialSlotsChecked=48`、`materialUniqueCount=37`、`materialFallbackCount=0`、`materialFallbackDetails=[]`
- 日志无 `Assertion failed` / `Fatal error` / `appError called` / `CBJQ_M5_ERROR`

另有一次 10× 快速回归（重建地图后、正式实时前）：`Evidence/m6/smoke10/`，`ok=true`、`exit=0`、墙钟 `71.3s`、`materialSlotsChecked=48`、`materialFallbackCount=0`；用于先确认掩体材质修复。

地图重建证据：`Evidence/m6/map_build.json`、`map_rebuild.log`（`ok=true`、两图 `saved=true`）。

## 4. 复跑

```powershell
cd G:\CBJQ_UE5
powershell -ExecutionPolicy Bypass -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 20
powershell -ExecutionPolicy Bypass -File Pipeline\run_cook_m6.ps1 -TimeoutSec 1800
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 1.0 -LabelPrefix realtime -EvidenceSubdir realtime -UseCookedContent -TimeoutSec 780
```

重建地图（仅改 `Pipeline/ue/m5_build_assets.py` 或需重置切片时）：

```powershell
$env:CBJQ_PY_REPORT='G:\CBJQ_UE5\Evidence\m6\map_build.json'
& 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'G:\CBJQ_UE5\CBJQ\CBJQ.uproject' -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/m5_build_assets.py" -unattended -nop4 -nosplash -DDC=NoZenLocalFallback
```

## 5. 已知边界

- 本轮实时只跑了 1 次（未跑 3 连跑），且是自动游玩门禁，不是人工 10–15 分钟体验/录屏。
- 未采集实时 FPS / P50 / P95 / P99 / 1% Low；M4 遗留的真实 1440p live 性能仍受 150% DPI 桌面限制。
- 材质审计在 `WriteReport()` 时遍历当时可见 Actor 的 `UMeshComponent` 槽位，能证明任务场景运行时无 fallback，但不等同于全工程 AssetRegistry/Cook 后所有资产的穷举审计。
- 敌人数值、4 条 WAV、HUD 无头像、无技能图标、Cube 敌人仍是占位。
- 屋顶黑色破面专项、两套预设单图材质切换、原版体验关卡 DemoLevel 切片仍未做。
