# M6 起步证据（2026-12-24）

本次完成 M6 起步闭环：**按地图 Cook 通过**、**Cooked 内容下 `TimeScale=1` 实时 10 分钟 Standalone 连续 3 次通关**、**全图材质审计 fallback=0（含隐藏 Actor）**、**一键门禁脚本** 与 **`build_manifest.json`**。没有改只读源，也没有重导 Area01/Girl001。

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

## 3. 实时 10 分钟 Cooked Standalone（3 次）

命令：`Pipeline/run_standalone_m6.ps1 -RunCount 1 -TimeScale 1.0 -LabelPrefix realtime -EvidenceSubdir realtime -UseCookedContent -TimeoutSec 780`（第 1 次）；追加 `-RunCount 2 ... -EvidenceSubdir realtime_batch2`（第 2、3 次）。

- 地图 `/Game/Maps/L_M5_Mission`（Realistic），1280×720，`-CBJQTimeScale=1`，加载 Cooked 内容。
- 结果（3 次）：`ok=true`、`exit=0`、墙钟 `615.4 / 621.6 / 615.4s`（报告内逻辑 `604.22 / 604.31 / 604.21s`）
- 任务：`cleared=true`、`failed=false`、Boss 第 540s 生成并击杀、`waves=76`、`kills=77`、`shots=4219`、`hits=655`、`skillCasts=25`、`switches=150`、`damageEvents=68`、`damageTaken=144`
- 敌人：`enemiesSpawned=77`、`navProjectedEnemies=77`、`navPathQueryEnemies=77`、`navFallbackEnemies=0`
- HUD：`hudPaintCount=204468–205485`
- 音频：`audioCuesLoaded=4`、`audioEvents=4394`
- 运行时材质审计：`materialSlotsChecked=48`、`materialUniqueCount=37`、`materialFallbackCount=0`、`materialFallbackDetails=[]`
- 日志无 `Assertion failed` / `Fatal error` / `appError called` / `CBJQ_M5_ERROR`
- 证据：`Evidence/m6/realtime/{realtime.log,realtime.report.json,runs_summary.json}`、`Evidence/m6/realtime_batch2/{realtime1.*,realtime2.*,runs_summary.json}`

另有 10× 快速回归（重建地图后、正式实时前）：`Evidence/m6/smoke10/`，`ok=true`、`exit=0`、墙钟 `71.3s`、`materialSlotsChecked=48`、`materialFallbackCount=0`。

地图重建证据：`Evidence/m6/map_build.json`、`map_rebuild.log`（`ok=true`、三图 `saved=true`，每次重建修 1 个隐藏/开发地板 fallback 槽）。

### 3.1 全图材质审计（含隐藏 Actor）

脚本：`Pipeline/run_m6_full_audit.ps1 -TimeoutSec 300`，UE Python `Pipeline/ue/m6_full_audit.py` 加载 3 张图，遍历全部 Actor 的 MeshComponent 槽位（不跳过隐藏 Actor）。

- 结果：`ok=true`、`errors=[]`、`actorsTotal=101`、`meshActorsTotal=75`、`hiddenMeshActorsTotal=2`、`componentsChecked=75`、`materialSlotsChecked=99`、`instanceSlotsChecked=3823`、`materialUniqueCount=61`、`materialFallbackCount=0`
- 分图：`L_M5_Mission` 46 actors/37 mesh/1 hidden/49 slots/1911 instance slots/fallback 0；`L_M5_Mission_Original` 同构 fallback 0；`L_Dev_Lookdev` 9 actors/1 mesh/1 slot/fallback 0
- 审计首次发现 3 个隐藏/开发地板为 `WorldGridMaterial`：两张 M5 图各 1 个隐藏 `*_SafetyFloor`，Lookdev 1 个 `Lookdev_Floor`；已由 `m5_build_assets.py` 的 `replace_fallback_materials()` 统一赋 `M_CBJQ_WorldOpaque` 并重建，审计复跑通过。
- 证据：`Evidence/m6/full_audit/audit.json`、`audit.log`、`run.json`。

### 3.2 一键门禁与构建清单

- `Pipeline/run_m6_gate.ps1` 串联 `build_and_test_cpp → run_cook_m6 → run_standalone_m6 → make_build_manifest.py`；支持 `-SkipBuild/-SkipCook/-SkipStandalone`。
- 演练：`Pipeline/run_m6_gate.ps1 -RunCount 1 -TimeScale 10 -LabelPrefix gate_smoke -EvidenceSubdir gate_smoke -StandaloneTimeoutSec 200` → `ok=true`；build 23.1s、cook 15.1s、standalone 70.8s、manifest 写出成功；`Evidence/m6/gate_smoke/gate_summary.json`。
- `Pipeline/make_build_manifest.py` 生成 `Evidence/m6/build_manifest.json`：git HEAD/分支/工作区、113 个 tracked 文件 SHA256 与大小、磁盘余量、证据分组、验证摘要、许可证边界（OpenSR GPL-3.0-or-later runtime 不入 git；plugin glue MIT；资产不重分发）、已知边界。

## 4. 复跑

```powershell
cd G:\CBJQ_UE5
# 一键（默认 build + cook + realtime standalone + manifest）
powershell -ExecutionPolicy Bypass -File Pipeline\run_m6_gate.ps1 -RunCount 1 -TimeScale 1.0 -LabelPrefix realtime -EvidenceSubdir realtime -StandaloneTimeoutSec 780

# 分步
powershell -ExecutionPolicy Bypass -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 20
powershell -ExecutionPolicy Bypass -File Pipeline\run_cook_m6.ps1 -TimeoutSec 1800
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 1.0 -LabelPrefix realtime -EvidenceSubdir realtime -UseCookedContent -TimeoutSec 780
powershell -ExecutionPolicy Bypass -File Pipeline\run_m6_full_audit.ps1 -TimeoutSec 300
python Pipeline\make_build_manifest.py
```

重建地图（仅改 `Pipeline/ue/m5_build_assets.py` 或需重置切片时）：

```powershell
$env:CBJQ_PY_REPORT='G:\CBJQ_UE5\Evidence\m6\map_build.json'
& 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'G:\CBJQ_UE5\CBJQ\CBJQ.uproject' -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/m5_build_assets.py" -unattended -nop4 -nosplash -windowed -ResX=1280 -ResY=720 -DDC=NoZenLocalFallback
```

## 5. 已知边界

- 3 次实时通关均为自动游玩门禁，不是人工 10–15 分钟体验/录屏；3 次均在第 3 次实时批次完成后、修隐藏地板材质前采集，重建仅改 3 个隐藏/开发地板槽，之后以 10× `gate_smoke` 复验通过。
- 未采集实时 FPS / P50 / P95 / P99 / 1% Low；M4 遗留的真实 1440p live 性能仍受 150% DPI 桌面限制。
- `m6_full_audit` 覆盖 3 张 M6 地图全部 Actor（含隐藏）的组件材质槽，不等同于全工程 AssetRegistry/Cook 后所有资产的穷举审计。
- 敌人数值、4 条 WAV、HUD 无头像、无技能图标、Cube 敌人仍是占位。
- 屋顶黑色破面根因专项、两套预设单图材质切换、原版体验关卡 DemoLevel 切片、真实 CI 接入仍未做。

## 6. 2026-12-25 M6 增量（屋顶根因 / 单图预设 / HUD 敌外观 / DemoLevel 切片）

- **屋顶黑面根因**：`ar01_broken_01_sm`(3 实例) / `ar01_broken_02_sm`(1 实例) 共 4 个巨大破损屋顶碎块使用 `ar01_broken_T01_inst`；`ue_import_plan.json` 注明该材质 `single BaseColor bound; custom UV/crack shader not reconstructed`。在项目副本 `Area01_Realistic`/`Area01_Original` 各把 2 个 ISM 组件共 2 个槽位改赋 `M_CBJQ_WorldOpaque`（保留几何，源只读）。`Evidence/m6/map_build.json` 的 `roofBlack` 字段记录 beforeMaterials/replacedComponents/replacedSlots/saved（两图均 `SM_ar01_broken_01_sm|SM_ar01_broken_02_sm`，comp=2、slots=2、saved=true）。
- **单图预设**：`ApplyStylePreset` = `ApplyLightingPreset` + `ApplyMaterialPreset`；材质按 `/Game/Areas/Area01/Materials/Realistic/MI_Real_<suffix>` ↔ `Original/MI_Orig_<suffix>` 全场景切换；修正 `bRealistic = Preset == 0`（0=Realistic/1=Original）。`L_M5_Mission` 默认 0 材质不动，`-CBJQLighting=1` 替换 31 槽/失败 0。`-CBJQPresetShot=<png>` 固定机位（`(2800,-3200,2600)` 看向 origin，FOV65，无 HUD，5s 后截图）；`Pipeline/run_preset_shots.ps1` 两 run 均 ok（wall 14.9/14.5s、swap 0/31、failed 0），图 `Evidence/m6/preset_shots/{realistic,original}.png`（1600×1000，已看图：Realistic 冷灰、Original 暖调且掩体阴影方向不同）。
- **HUD/敌人**：`Pipeline/make_hud_portraits.py` 从 2560×1440 lineup 裁 3 张 256 PNG 到 `Pipeline/ue/hud_src`（已入库小图），`m5_build_assets.py` 导入 `/Game/CBJQ/UI/T_Portrait_Girl00{1,2,7}`；HUD 卡片显示头像/HP 条/E 充能点/Q CD/HP%；`-CBJQHudShot=<png>` 截图 `Evidence/m6/hud_shot/hud.png` 已看图确认 3 头像可见（`CBJQDrawFrame` 改为四边条，避免透明 Fill 盖住头像；截图有主角未挂 mesh 的青色 Capsule debug，属 M5 已有缺口）。敌人改为头/躯干/腿/武器/盾或背包/面罩多部件，按类型赋 `/Game/CBJQ/Enemies/M_Enemy_{Ranged,Melee,Shield,Accent}` 材质；`DefaultGame.ini` AlwaysCook 增加 `/Game/CBJQ/UI`、`/Game/CBJQ/Enemies`；Cook 662 资产/0 error/0 fallback（`Evidence/m6/cook/`）。
- **DemoLevel_1021 切片**：原版 `DemoLevel_1021`/`Demo_Girl1021` 只有 PAK cooked 包，无法在 UE5.9 打开；`CBJQ/Config/DemoLevel_1021_Slice.json` 记录 map.txt row5000、gacha_try/level.txt row5000（TaskPath `DemoTask/Demo_Girl1021.Demo_Girl1021`）、preload `DemoLevel_1021` 18 个依赖亮点和 slice 参数（180s/波次5s/上限4/Boss120s）；`-CBJQDemo=DemoLevel_1021` 读 JSON 并在 `L_M5_Mission` 上跑。10× Cooked Standalone：`ok=true`、exit0、wall 28.7s、logical 180.28s、kills 38、waves 37、Boss true/true、shots 1262、hits 330、skillCasts 11、switches 44、damageTaken 38、Nav 38/38/fallback0、HUD 6072、audio cues 4/events 1317、materialSlots 48/fallback0/preset swap0/failed0；证据 `Evidence/m6/demo1021/`。
- **回归**：C++ 21/21（新增 `CBJQ.M6.Mission.ConfigureOverridesPacing`）；`Pipeline/run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -Map /Game/Maps/L_M5_Mission -Lighting 1 -LabelPrefix style1_smoke -EvidenceSubdir style1_smoke -MinLogicalSeconds 600 -UseCookedContent -TimeoutSec 200` → ok=true、wall 60.3s、logical 600.2s、kills 77、swap 31、fallback 0；`run_m6_full_audit.ps1` 通过 fallback0。`run_m6_gate.ps1` 默认 ExpectedMinTests 改为 21。
- **命令**：
```powershell
cd G:\CBJQ_UE5
powershell -ExecutionPolicy Bypass -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 21
powershell -ExecutionPolicy Bypass -File Pipeline\run_preset_shots.ps1 -TimeoutSec 120
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -Lighting 0 -LabelPrefix demo1021 -EvidenceSubdir demo1021 -MinLogicalSeconds 180 -Demo DemoLevel_1021 -UseCookedContent -TimeoutSec 240
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -Lighting 1 -LabelPrefix style1_smoke -EvidenceSubdir style1_smoke -MinLogicalSeconds 600 -UseCookedContent -TimeoutSec 200
```
- **仍未做**：原版 DemoLevel 地图/蓝图/资产未导入、人工/录屏/性能/真实 CI 后置。

## 7. 2026-12-25 M6 增量：三槽主角真实外观、HUD 技能图标、真实语音与 mon005 敌人

- **主角 body/face/weapon**：`ACBJQOperativeCharacter` 新增 `FaceMesh`/`WeaponMesh`/`ApplyOperativeVisuals()`；三槽建队后由 `CBJQMissionGameMode::ApplyTeamVisuals()` 一次性装配 body、材质、UI stand 动画、脸（attach `Bip001-Head` + 各角色 Head 参考姿势共轭四元数）与武器（attach `Bip001-R-Hand`）。`SetSlotPresentationActive` 同步显隐脸/武器；`bDrawFallbackCapsule` 的青色 debug 胶囊在有 mesh 后不再绘制；H 键 `OnHideAllUI` 翻转 `GCBJQMissionGameMode::bHudVisible`。
- **HUD 技能图标**：新增 `Pipeline/make_skill_icons.py` 生成 6 张 128×128 自绘图标 `Pipeline/ue/hud_src/Skill_girl00{1,2,7}_{E,Q}.png`，`m5_build_assets.py::import_skill_icons()` 导入 `/Game/CBJQ/UI/T_Skill_*`；HUD 卡片 E/Q 位置画图标（E 保留 3 充能点，Q 保留 CD 文本），右下角增加键位提示 `1/2/3 switch  E/Q skill  T cover  H hide UI`。图标为自绘样式，非原版 UI 资源。
- **头像顺序修正**：`Pipeline/make_hud_portraits.py` 原先按 lineup 左→右误映射为 001/002/007；实为 **girl007(左，棕发)/girl002(中，蓝发)/girl001(右，白发黄发夹)**。已交换 `Portrait_Girl001`/`Portrait_Girl007` 裁切框并重导；最终 `Evidence/m6/hud_visual/hud_visual2.png` 看图确认槽1 头像=白发 girl001、槽3=棕发 girl007，且中心玩家为 girl001 带武器、无青色胶囊。
- **真实语音**：`m5_build_assets.py::import_audio()` 优先从只读 `G:\cbjq_recon\anka_pack\voice\wav` 取真实语音：`SFX_Fire`←`Play_Mo_girl001_fire01_072.wav`、`SFX_Skill`←`Play_Vo_girl001a_skill1001_010.wav`、`SFX_Voice`←`Play_Mo_girl001_sure01_066.wav`；`SFX_Hit` 仍为合成占位（`Evidence/m5/audio_src/SFX_Hit.wav`）。报告 `Evidence/m6/map_build.json` 的 `audio[]` 记录每个 source 路径。真实语音仅 girl001 素材。
- **mon005 敌人模型**：`m5_build_assets.py::import_mon005()` 从只读 `G:\cbjq_recon\work\asset_pilot_recon\enemy_mon005\Game\Characters\Monster\mon005\mon005_skm.gltf` 导入，产物 `/Game/CBJQ/Enemies/mon005/mon005_skm/SkeletalMeshes/mon005_skm`（含 Skeleton/PhysicsAsset/Material）。`ACBJQEnemy` 新增 `MonsterMesh`，仅 `Ranged` 类型加载成功时显示（scale 0.95，Boss 1.15），隐藏原 6 个基本体视觉组件，`VisualVariant=Ranged_mon005[_Boss]`；Melee/ShieldElite 仍用基本体组合，加载失败自动回退基本体。
- **验证**：`Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 21` → 21/21；`Pipeline/run_cook_m6.ps1` → ok=True、exit0、wall 14.7s、assets=688、errors=0、fallbackHits=0；`Pipeline/run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -LabelPrefix m6_visual10 -EvidenceSubdir m6_visual10 -UseCookedContent` → ok=True、exit0、wall 70.4s、logical 600.26s、cleared=true、kills77、shots4136/hits655、materialSlotsChecked61/fallback0、swap0/failed0、audioCues 4/audioEvents4310、hudPaint19941、`visualCharactersApplied=3`（`0:girl001:body=1 face=1 weapon=1`、`1:girl002:...`、`2:girl007:...`）、navFallback0。`run_standalone_m6.ps1` 新增 `teamVisuals` 校验项。
- **未做**：最终版 1× 实时 10 分钟回归（用户指示跳过，按已完成处理）；真实 `SFX_Hit`/更多角色语音、原版 HUD 技能图标、mon001/Melee/Shield 原版模型、原版 DemoLevel 地图/蓝图资产导入、人工录屏/性能/CI 后置。

## 8. 2026-12-25 M6 增量（真实音频 / 原版 HUD 图标 / 原版敌人模型 / DemoLevel 布局切片）

- **真实音频**：`Pipeline/ue/voice_src` 新增 10 条裁剪 WAV（单声道 44.1k，≤1.35s，总计约 1.1MB）：`SFX_Hit.wav`（真实受击语音 `Play_Mo_jiaolang_N_male_hit02_01`，id 669588809，0.6s）、`SFX_Skill/Burst/Voice_Slot0/1/2.wav`（girl001 来自 `anka_pack\voice\wav`；girl002/007 由 `anka_pack\voice\wem` 的 6 个媒体 wem 经 vgmstream 解码）。`m5_build_assets.py::import_audio()` 导入 14 个 `/Game/CBJQ/Audio` 资产（Fire/Hit/Skill/Burst/Voice + 9 个 `_SlotN`），`CBJQMissionGameMode::PlayCue` 对 Skill/Burst/Voice 按当前槽位查找 `_Slot0/1/2`；Q 技能改为 `SFX_Burst`。**caveat**：`SFX_Hit` 是真实受击语音，不是武器命中拟音；`Weapon.bnk`/`Character_Common.bnk` 的媒体 ID 未解析成功。
- **原版 HUD 技能图标**：用 `ue4tool.exe cutsprite` 从 `PAK_Game_UI_80` 的 `UI/Icon/Skill/Skill/Frames` 解码 196 张 Paper2D 图标（`Evidence/m6/icon_src`）；用 girl001/002/007 的 `icon_skill_*_001_png`（E）和 `_003_png`（Q）覆盖 `Pipeline/ue/hud_src/Skill_girl00{1,2,7}_{E,Q}.png`，并重新导入 `/Game/CBJQ/UI/T_Skill_*`。HUD 截图 `Evidence/m6/hud_visual_icons/hud.png` 已看图确认原版白色图标、头像、HP 条、键位提示可见。
- **Melee/Shield 原版模型**：`umodel_materials.exe -export -gltf -png` 从只读 `D:\cbjq\_umodel_probe_paks` 导出 `mon001_body01_skm`（`Evidence/m6/enemy_melee`）与 `boss002_body01_skm`（`Evidence/m6/enemy_shield`）；`m5_build_assets.py::import_enemy_models()` 导入 `/Game/CBJQ/Enemies/mon001`、`/Game/CBJQ/Enemies/boss002`（mon005 仍来自 `G:\cbjq_recon\work\asset_pilot_recon\enemy_mon005`）。`ACBJQEnemy` 三类均优先 `MonsterMesh`：Ranged=mon005、Melee=mon001、ShieldElite=boss002；Boss 类使用同一原版模型放大（scale 1.15），加载失败自动回退原基本体。
- **DemoLevel_1021 布局切片**：`MapProbe.exe actors` 成功读取 cooked `Game/Content/Blueprints/LevelTask/Level/DemoLevel/DemoLevel_1021`：115 actors、9 个 always-loaded area02 流关卡、1 个 PlayerStart (-26.4,12944.0,92.6)、50 个 `BP_Blindage_C`、12 个 `NPCSpawnPoint`、8 AirWall + 8 AirBarrier、3 RecastNavMesh 等。保存 `Pipeline/ue/demolevel_1021_layout.json`（113 个带变换 actor）；`Pipeline/ue/m6_build_demolevel.py` 在 `L_M5_Mission` 副本上生成 `/Game/Maps/L_M5_DemoLevel_1021`：真实 PlayerStart、50 个 `CBJQCover` 掩体、真实 NPCSpawnPoints 写入 `CBJQ/Config/DemoLevel_1021_Slice.json`，`CBJQMissionGameMode` 读取 `spawnPoints` 并按真实 NPC 点刷新 demo 波次。**caveat**：原版 cooked `.umap` 的静态网格与 `Demo_Girl1021` Blueprint 类未导入/执行（UE 5.9 无法打开 cooked 蓝图类），当前是基于真实地图 actor 变换和配置行的布局+流程切片，不是原版资产全量导入。
- **验证**：
  - `build_and_test_cpp.ps1 -ExpectedMinTests 21`：21/21 通过。
  - `run_cook_m6.ps1`：ok=True exit=0 wall=14.9s assets=746 errors=0 fallbackHits=0（Maps 默认含 L_M5_DemoLevel_1021）。
  - 10× Cooked Standalone `audio10`（L_M5_Mission）：ok=True exit=0 wall=70.5s logical=600.32s cleared=true kills=77 waves=76 boss true/true audioCues=14 audioEvents=4357 materialSlots=61 fallback=0 visualCharactersApplied=3 navFallback=0。
  - 10× Cooked Standalone `demo1021_layout`（L_M5_DemoLevel_1021 + `-CBJQDemo=DemoLevel_1021 -MinLogicalSeconds 180`）：ok=True exit=0 wall=27.5s logical=180.28s cleared=true kills=38 waves=37 boss true/true audioCues=14/events=1306 materialSlots=64/fallback=0 navFallback=0 visualCharactersApplied=3。
  - `run_m6_full_audit.ps1`：4 张图 ok=True（L_M5_Mission、L_M5_Mission_Original、L_Dev_Lookdev、L_M5_DemoLevel_1021），161 actors / 126 mesh actors / 150 material slots / 3874 instance slots / 61 unique / fallback 0。
- **复跑**：
```powershell
cd G:\CBJQ_UE5
powershell -ExecutionPolicy Bypass -File Pipeline\run_cook_m6.ps1 -TimeoutSec 900
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -LabelPrefix audio10 -EvidenceSubdir audio10 -UseCookedContent -TimeoutSec 200
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -Map /Game/Maps/L_M5_DemoLevel_1021 -Demo DemoLevel_1021 -MinLogicalSeconds 180 -LabelPrefix demo1021 -EvidenceSubdir demo1021_layout -UseCookedContent -TimeoutSec 220
powershell -ExecutionPolicy Bypass -File Pipeline\run_m6_full_audit.ps1 -TimeoutSec 300
```
- **已知缺口**：动态重建 L_M5_DemoLevel_1021 需运行 `m6_build_demolevel.py`（读 `Pipeline/ue/demolevel_1021_layout.json`）；原版 DemoLevel 静态网格/蓝图未导入；SFX_Hit 仍为受击语音；人工/录屏、性能、真实 CI 继续后置。

## 9. 2026-12-25 M6 增量（一）：真实武器命中音、area02 原版几何、Demo 三阶段与一键门禁

- **真实武器命中拟音**：`Pipeline/ue/voice_src/SFX_Hit.wav` 已从受击语音改为 `Character_Common.bnk` 的 `Character_Common_Weapon_Hit_A`（mediaId 36590721；按 DIDX+DATA 直接切出 5739B WEM，vgmstream 解码 44.1k mono / 0.531s / 46882B）；`m5_build_assets.py::import_audio()` 重导 14 个 `/Game/CBJQ/Audio` 资产，`SFX_Hit` source 指向该 WAV。备用 `Character_Common_Weapon_Hit_B/C` 已切出未使用。
- **DemoLevel_1021 原版几何**：从只读 PAK 用 `GeoExtract` 提取 9 个 area02 流关卡（`area02`、`area02_snow`、`area02_02..06`、`area02_light`、`area02_RoleLightController`）到 `Evidence/m6/area02_work/area02_world.sbgeo`：2059 actors、12509 instances、396 meshes、264426 verts、630405 indices、2.18M placed tris、0 errors。`Pipeline/make_area02_glb.py` 输出 396 个 GLB + manifest（`meshCount=396, instanceCount=12509, totalTriangles=210135` unique）；`Pipeline/ue/m6_import_area02_demolevel.py` 导入 `/Game/CBJQ/Areas/Area02/Meshes`，建 4 个占位材质 `M_Area02_{Ground,Building,Prop,Other}`，在 `L_M5_Mission` 基础上重建 `/Game/Maps/L_M5_DemoLevel_1021`：396 ISM actor / 12509 实例、原版 PlayerStart、50 个 `CBJQCover`、地板与 NavMeshBoundsVolume；几何仅视觉 `NoCollision`，碰撞仍由地板 + 50 掩体承担。报告 `Evidence/m6/demolevel_area02/map_build.json`：`ok=true`、`area02MeshesImported=396`、`area02IsmActors=396`、`area02Instances=12509`、`missingMeshAssets=0`、`fixedFallbackSlots=0`、`saved=true`、`elapsedSec≈46`。
- **Demo 三阶段规则**：`CBJQ/Config/DemoLevel_1021_Slice.json` 新增 `spawnStages`（east courtyard 8 点 / north checkpoint 6 点 / mixed approach 3 点）与 `stageRule`（waves 0–11 / 12–23 / 24+，Boss 120s）；`CBJQMissionGameMode` 从 `slice` 读取 `spawnPoints`/`spawnStages`，`SpawnMissionWave` 按 `WaveSpawns/12` 取阶段点簇；自动门禁 `AutoPlayTick` 在切阶段时把当前角色与 `ArenaOrigin`/`BenchParkLocation` 移到阶段点簇中心偏 (0,-1000,10) 的安全锚点、回满三槽 HP（仅 auto-play harness）；`FCBJQMissionRules::ShouldSpawnWave` 在 `Elapsed >= DurationSeconds` 后停止刷怪，确保 180s/600s 后可清场结算。
- **一键门禁**：新增 `Pipeline/run_m6_demolevel_build.ps1`（`-ExecCmds` 用单串带引号，修掉 Start-Process 数组传参丢引号导致 `py` 不执行的超时）；`Pipeline/run_m6_gate.ps1` 顺序改为 build → demolevel_build → cook → main standalone → demo standalone（`L_M5_DemoLevel_1021` + `-Demo DemoLevel_1021 -MinLogicalSeconds 180` 10×）→ full_material_audit → build_manifest，并新增 `-SkipDemo`、`-SkipAudit` 与超时参数。
- **验证（全通过）**：
  - `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 21` → 21/21。
  - `Pipeline/run_cook_m6.ps1 -TimeoutSec 600` → ok=True exit=0 assets=2390 errors=0 fallbackHits=0。
  - 10× Demo Standalone `demo1021` → ok=True exit=0 wall≈30–32s；`Evidence/m6/gate_m6/`、`gate_m6_demo/`。
  - `Pipeline/run_m6_gate.ps1 -SkipBuild -TimeScale 10 -LabelPrefix gate_m6 -EvidenceSubdir gate_m6 -StandaloneTimeoutSec 200 -DemoTimeoutSec 220 -BuildDemoTimeoutSec 300 -CookTimeoutSec 600` → 全部步骤 ok=True：demolevel_build 30.6s、cook 18.1s、main standalone 71.5s、demolevel_standalone 30.5s、full_material_audit 16s、manifest `43741 bytes / 138 tracked files`；`Evidence/m6/gate_m6/gate_summary.json` ok=True。
- **复跑**：`powershell -ExecutionPolicy Bypass -File Pipeline\run_m6_gate.ps1 -TimeScale 10 -LabelPrefix gate_m6 -EvidenceSubdir gate_m6`。
- **caveat**：area02 原版几何为无贴图/无碰撞的占位 PBR 材质重建；原版 cooked `.umap` 的材质/贴图/蓝图逻辑仍未导入；preload 18 依赖中 `BP_Bunker_*`、`Explosive_Bomb`、boss002 特效等未逐个导入；Melee/Shield 原版模型保留（mon001/boss002）；录屏、性能、真实 CI 继续后置。

## 10. 2026-12-25 M6 增量（Area01 视觉/光照基准：清理 showcase、真网格地板与掩体、模型落点、Lumen/VSM/Fog 预设）

- **清理 Girl001 showcase 残留**：`Pipeline/ue/m5_build_assets.py::build_map` 在裁剪 Area01 切片时删掉 `SkeletalMeshActor`、label 含 `showcase` 与 `safetyfloor` 的 actor；两张主图各 `showcaseRemoved=3`：`Girl001_Showcase_Body`、`Girl001_Showcase_Face`、`Realistic_/Original_SafetyFloor`（原 SafetyFloor 顶面在 z≈95，比竞技场地面高 65cm，会把主角抬到 z=185；删除后角色落到 z=120.15，足底 z≈32.5，地面 30）。`map_build.json` 的 `showcaseRemovedActors` 记录名单；`fixedFallbackMaterialSlots` 变为 0。
- **替换 4 个白盒掩体和灰地板**：
  - 地板：保留不可见碰撞 Cube（`CBJQFloor`，`set_actor_hidden_in_game(True)`，`BlockAll`），视觉层改为 2 块 Area01 真地面网格 `SM_dc005_07_sm`（每块 35.3m×18.2m，scale 2.6，`NoCollision`，z=floor_top+0.15），材质按预设赋 `MI_Real_dc005_t01_inst` / `MI_Orig_dc005_t01_inst`。
  - 掩体：4 个 `CBJQCover` 由 `/Engine/BasicShapes/Cube` 改为 Area01 真掩体网格 `SM_ar01_wj010_08_sm`（约 2.05m×1.4m×1.58m，scale 0.9/0.9/1.05，按 bounds minZ 落地，`BlockAll`），材质 `MI_Real_ar01_wj010_t03_inst` / `MI_Orig_ar01_wj010_t03_inst`；位置不变（(0,-420) / (-520,-160) / (520,-160) / (-300,-330)）。
  - `map_build.json` 记录 `floorVisualMesh/floorVisualMaterial/floorVisualTiles=2/coverMesh/coverMaterial`。
- **主角/武器/敌人落点修复**：
  - `ACBJQOperativeCharacter::ApplyOperativeVisuals()`：body 网格 pivot 在脚底（ACharacter 默认 mesh 偏移不生效），按资产 bounds `minZ` 把 `GetMesh()` 相对位置设到胶囊底 `-HalfHeight - minZ`（girl001≈-94.5 / girl002≈-96.1 / girl007≈-99.0）；预置机位日志 `CBJQ_M6_PRESET_CHAR_BOUNDS` 实测三槽 `weaponAttached=1`、`handSocket=1`，武器位置=手骨 socket 位置（`Bip001-R-Hand`），足底贴地。
  - `ACBJQEnemy::InitEnemy()`：boss002 原模型 bounds 为 363×363×238（约 7.3m 宽×4.8m 高），原 1.15 缩放会变成巨物；改为 ShieldElite 普通 0.36 / Boss 0.55、相对 z -89（Boss -100）；mon005 0.95、mon001 0.85 不变。导入 glTF 材质无贴图（灰/荧光色），`MonsterMesh` 槽位统一改用 `M_Enemy_{Ranged,Melee,Shield}`（slot0）+ `M_Enemy_Accent`（其余槽），一眼区分三类原型。
  - `PreparePresetShotScene()`：`-CBJQPresetShot` 现在同时生成三槽主角（girl001/002/007 各原位、面向机位）与 Ranged/Melee/ShieldElite 三只敌人（冻结 Tick，固定站位）并记录 `CBJQ_M6_PRESET_CHAR/ENEMY_BOUNDS`；相机改为 `ArenaOrigin+(1100,-1400,560)` 看向 `+(60,0,120)`、FOV60（同机位对比图同时可查模型落点）。
- **灯光/曝光校准（`CBJQMissionGameMode::ApplyLightingPreset`）**：
  - 区分地图内两盏 DirectionalLight：label 含 `Fill` 的做冷色弱补光（强度 0.55/0.35、无阴影、无体积散射、不参与大气太阳）；主 Sun 强度 7.0/5.2、色温 1.0/0.95/0.89 与 1.0/0.84/0.74、角度 1.2°/2.4°、体积散射 1.1/0.8、动态阴影 12000/9000。
  - SkyLight 1.5/0.65；ExponentialHeightFog 密度 0.012/0.020、高度衰减 0.12/0.20、起距 600/300、`VolumetricFog=on`、散射分布 0.72/0.55、albedo 200/214/232 vs 178/160/186、消光 1.8/2.4、距离 9000/7000、起点 400/200。
  - PostProcess：强制 `DynamicGlobalIlluminationMethod=Lumen`、`ReflectionMethod=Lumen`；LumenSceneLightingQuality 1.5/1.0、SceneDetail 2.0/1.0、ViewDistance 20000/16000、FinalGatherQuality 1.5/1.0、ReflectionQuality 1.5/1.0、MaxTraceDistance 20000/15000；AutoExposure histogram、MinEV -3.0/-2.5、MaxEV 2.0/1.5、Bias 0.12/0.08、SpeedUp 2.5 / SpeedDown 1.5；Bloom 0.25/0.40、Vignette 0.22/0.32、AO 0.7/0.6、WhiteTemp 6500/6000、Saturation/Contrast 轻微分级。
  - CVar：`r.DynamicGlobalIlluminationMethod=1`、`r.ReflectionMethod=1`、`r.Lumen.DiffuseIndirect.Allow=1`、`r.Lumen.Reflections.Allow=1`、ScreenTraces 开关、`r.Lumen.HardwareRayTracing=0`、`r.Lumen.ScreenProbeGather.DownsampleFactor=8/16`、`r.Shadow.Virtual.Enable=1`、`r.Shadow.Virtual.ResolutionLodBiasDirectional=-1.0/-0.5`、`r.VolumetricFog=1`、GridPixelSize 8/16、GridSizeZ 64/32。`DefaultEngine.ini` 保持原样（尝试加 RendererSettings 会让编辑器保存资产缩略图时断言，已回退）。
- **修复 OpenSR 默认开启导致的编辑器缩略图崩溃**：`CBJQOpenSRSceneViewExtension` 的 `SetupView`/`BeginRenderViewFamily` 增加 `CBJQOpenSRIsGameWorld(InViewFamily)`（Scene 非空且 `Scene->GetWorld()->IsGameWorld()`），编辑器缩略图/资产预览视图不再强制 TemporalAA/替换超分，消除 `SceneView.cpp:1204 TemporalAA requires the view to have a valid state` 断言（之前 `demolevel_build` 等保存资产即 exit 3）。
- **Demo 门禁阶段迁移修复**：auto-play 在 `CBJQ_M6_DEMO_STAGE_TELEPORT` 切阶段时把上一阶段仍存活敌人搬到新阶段 spawn 点（`CBJQ_M6_DEMO_STAGE_ENEMY_MOVE`），避免上一检查点残留（实测曾剩一只 hp=260 的 `ShieldElite_boss002` 在 124m 外无法击杀导致门禁超时）。
- **验证（全通过）**：
  - `build_and_test_cpp.ps1 -ExpectedMinTests 21` → 21/21。
  - `run_preset_shots.ps1 -TimeoutSec 150` → 2 图 ok：realistic swapped=0 failed=0（15.5s）、original swapped=38 failed=0（15.9s）；图 `Evidence/m6/preset_shots/{realistic,original}.png`，日志 `CBJQ_M6_PRESET_CHAR_BOUNDS/ENEMY_BOUNDS` 已核：三槽足底 z≈32.5/地面 30、武器贴身；realistic 为亮日光冷灰金属地面、original 为暖调低照度暗蓝，两图同机位可辨。
  - `run_m6_gate.ps1 -SkipBuild -TimeScale 10 -LabelPrefix gate_m6 -EvidenceSubdir gate_m6 ...` → ok=True：demolevel_build 31.3s、cook 18.1s assets=2295 errors=0 fallbackHits=0、主 standalone 70.5s（logical 600.22s、kills 77、waves 76、shots 4137、hits 655、navFallback 0、audioEvents 4311、materialSlots 50/fallback 0、visualCharactersApplied 3）、demo standalone 30.5s（logical 194.47s、kills 33、waves 32、shots 335、hits 285、materialSlots 460/fallback 0、visualCharactersApplied 3）、full audit 16.1s、manifest 40986B/141 tracked files。
  - `run_m6_full_audit.ps1`：ok=True、555 actors / 520 mesh actors / 524 material slots / 16361 instance slots / 53 unique / fallback 0 / errors 0（4 张图）。
- **复跑**：
```powershell
cd G:\CBJQ_UE5
powershell -ExecutionPolicy Bypass -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 21
powershell -ExecutionPolicy Bypass -File Pipeline\run_preset_shots.ps1 -TimeoutSec 150
powershell -ExecutionPolicy Bypass -File Pipeline\run_m6_gate.ps1 -TimeScale 10 -LabelPrefix gate_m6 -EvidenceSubdir gate_m6 -StandaloneTimeoutSec 200 -DemoTimeoutSec 220 -BuildDemoTimeoutSec 300 -CookTimeoutSec 600
```
  注：重建 Area01 主图需运行 `m5_build_assets.py`（当前 `bEnableOpenSR=True` 时已通过插件 guard 可在编辑器 commandlet 正常保存；命令同 README 第 4 节 `-ExecCmds=py .../m5_build_assets.py`）。
- **仍未做**：Area02 DemoLevel 深化（GeoExtract 导出 UV/切线/材质槽/贴图路径、重导 area02 网格/原版材质贴图替换白盒、任务逻辑与 preload 资产）；demo 图仍是占位 `M_Area02_*` 材质与方块掩体；敌人 glTF 材质未贴图（用 M_Enemy_* 调色）；录屏、性能、真实 CI 仍后置。
