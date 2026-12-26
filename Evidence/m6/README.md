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

## 11. 2026-12-25 M6 增量（Area01 完整街区接入、敌人原版贴图、VFX、Lumen 距离场与盛大回归）

- **完整 Area01 接入主线**：`Pipeline/ue/m5_build_assets.py::build_map` 不再按 1800–4200 cm 距离裁剪，改为保留 DSH 全量 `501 ISM actor / 14,400 实例`（两图各 `kept=507, deleted=3, ismKept=501/501, ismInstancesKept=14400`）；删除 `SkeletalMeshActor` 与 label 含 `showcase`/`safetyfloor` 的 3 个 actor（`Girl001_Showcase_Body/Face` + `SafetyFloor`）。不再加 90m 隐形地板/2 块视觉假地板/圆环裁剪，碰撞靠 Area01 ISM 自身 profile（DSH 统计 459 BlockAll + 42 NoCollision）与 4 个真实网格掩体 `SM_ar01_wj010_08_sm`（`CBJQCover`，位于出生点附近 `(0,-420)/(-520,-160)/(520,-160)/(-300,-330)`，底 z=8.3）。PlayerStart 放在真实街区出生点 `(-6700,17500,108.3)`、沿用源 yaw；`NavMeshBoundsVolume` 置于 `origin.z+100`、scale `(60,60,15)`；`map_build.json` 记 `floorVisualMesh=null, floorCollisionSource='Area01 ISM real collision'`。`fixedFallbackMaterialSlots=5/图`（DSH 自带的 5 个 WorldGridMaterial 代理槽位→`M_CBJQ_WorldOpaque`）。`M_CBJQ_WorldOpaque` 补 `used_with_instanced_static_meshes=True/used_with_nanite=True` 并重编译，消除 runtime `missing usage flag` 警告。破碎屋顶 `ar01_broken_*` 仍按第 6/10 节替换为 WorldOpaque（`roofBlack` 两图各 2 组件/2 槽位）。
- **敌人原版贴图/材质**：新增 `import_enemy_textures()` 导入 32 张 PNG 到 `/Game/CBJQ/Enemies/<mon005|mon001|boss002>/Textures/T_<stem>_{d,n,r,a}[suffix]`（保持引擎默认导入设置：`_d` sRGB/TC_DEFAULT、`_n` TC_NORMALMAP、`_r/_a` linear/TC_DEFAULT；**不要**在导入后改 `compression_settings/srgb`，否则 -game 平台数据变黑）；新增母材质 `/Game/CBJQ/Enemies/M_Enemy_Textured`（BaseColorTex=COLOR、NormalTex=NORMAL、PackedTex/EmissiveTex=LINEAR_COLOR；Packed R/G/B→Metallic/Roughness/AO；`EmissiveStrength` 全部设 0，因源 `_a` 不是可用自发光掩码、在 Lumen 下会过曝成白/粉），把 glTF 导入生成的 11 个 `*_inst` MIC 父级改为该母材质并绑定对应贴图（`enemyMaterialUpdates=11/11 saved`）。`CBJQEnemy.cpp::InitEnemy` 不再强制覆写 `MonsterMesh` 槽位为单色 `M_Enemy_*`，仅在槽位为空/Default/WorldGrid 时回退；`CBJQ_ENEMY_MATS` 日志确认 Ranged 1 槽 mon005、Melee 2 槽 mon001+wp01、ShieldElite 4 槽 boss002。截图确认 boss002 深蓝/黑机甲、mon001 棕红人形、mon005 黄褐兜帽均正常带贴图。**残留**：`MI_wp04a_a001a_inst`/`MI_wp01a_a001a_inst` 有 `missing usage flag Nanite` 警告（旧有）；`M_Enemy_*` 仍保留为基本体回退材质。
- **VFX**：新增 unlit 母材质 `/Game/CBJQ/VFX/M_CBJQ_VFX`（`Color` vector * `Intensity` scalar → Emissive）；`ACBJQOperativeCharacter::SpawnVFXBurst()` 用 `/Engine/BasicShapes/Sphere` + MID 生成短命无碰撞火花：开火枪口（橙，0.07/0.06s）、命中点（金/蓝，0.08/0.12s）、E 技能青色 6 环（0.11/0.35s）+中心、Q 技能品红 10 环（0.16/0.35s）+中心；`NotifyVFXSpawned()` 计数写入报告 `vfxSpawned`（本轮 golden 10× run 8086 次）。
- **Lumen/GI 校准**：`CBJQ/Config/DefaultEngine.ini` 的 `[/Script/Engine.RendererSettings]` 增加 `r.GenerateMeshDistanceFields=True`（保留 `r.AllowStaticLighting=False`、`r.Shadow.Virtual.Enable=1`）；HUD/全景图中屏幕红色“Lumen is enabled, but has no ray tracing data”警告消失，Lumen GI/Reflections 生效且画面明显更亮。**未开 HWRT**（`r.Lumen.HardwareRayTracing=0` 保持，未做全局/单机位光追试点）；VSM/VolumetricFog/曝光/Bloom/雾参数沿用第 10 节 `ApplyLightingPreset`。Realistic 街面深色水坑/裂纹斑块经与 DSH 原图 `bright_play_realistic_01.png` 对照为 DSH 的 `dc005_08_sm`/`dc004_09_sm` 半透明近似材质，属既有表现、非本轮黑面回退。
- **机位/截图**：
  - `SetupPresetCamera()` 新增 `-CBJQPresetWide` 宽景模式：offset `(7000,-9000,7200)` 看向 `(0,0,150)`、FOV72；普通机位仍 `(1100,-1400,560)` 看向 `(60,0,120)`、FOV60。修复两个 bug：`SpawnActor` 使用 3 参重载 + `P.Name='PresetCamera'`；`PreparePresetShotScene()` 生成/占有三槽角色会把 ViewTarget 重置回 pawn，现在 preset Tick 每帧重新 `SetViewTarget(PresetCamera)`。普通 preset 截图等待从 5s 延到 12s（等敌人母材质冷编译）。
  - `PreparePresetShotScene()` 对三槽角色调用 `SetSlotPresentationActive(true)`，三槽同框可见（girl007 左、girl002 中、girl001 右持武器），默认玩法下仍只显示当前槽。
  - `Pipeline/run_preset_shots.ps1` 新增 `-Wide`（输出 `panorama_{realistic,original}.png` + `panorama_summary.json`），默认输出 `{realistic,original}.png` + `preset_shots_summary.json`。本轮全部 ok、exit0、swap failed=0：normal realistic 0 / original 599 槽；wide 同样 0/599。图：`Evidence/m6/preset_shots/{realistic,original,panorama_realistic,panorama_original}.png`（实际 1423×889），已看图确认：普通图为真实街道近景（三人+三类敌人贴图正常，无黑剪影），全景图为真实城市街区俯瞰（白/灰塔楼、街道、破损楼体；Original 有粉紫霓虹）。
  - HUD 截图 `Evidence/m6/hud_area01/hud.png`（1600×900，`-CBJQHudShot=...`，`-game`，手动等文件后结束进程），已看图确认：真实 Lumen 街景、三槽 HUD 卡片/头像/HP/弹药/BURST/键位提示正常、无红色 Lumen 警告、无黑敌人。
- **玩法闭环（10× Cooked，完整街区）**：
  - 修复 `AutoPlayTick` 卡死：完整街区下固定 flank 偏移可能全被真实街景遮挡，最后一只 Melee 在 `(-6154,18669,104)` 卡住（76 kills、600s 后仍 1 alive、shots 5万+ 无命中，旧 gate 在 780s 超时）。现在先绕被遮挡敌人按 260/420cm 两圈×12 方向做 `ProjectPointToNavigation` + ECC_Visibility LOS 搜索，找到可直视且在 NavMesh 上的点再传送（失败才回退旧固定偏移）；仅 auto-play harness，不改任务规则。
  - `run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01 -EvidenceSubdir area01`（Area02 冻结，故 `-SkipDemo` 只跑主线；仍执行 cook + 全图审计 + manifest）：`gate_summary.json ok=true`；cook ok=True exit0 wall=22.3s assets=8669 errors=0 fallbackHits=0；standalone ok=True exit0 wall=73.1s；full audit ok=True wall=17.2s。
  - 主线 `Evidence/m6/area01/area01.report.json`：ok=True cleared=true logicalSeconds=600.30 wallSeconds=60.54 kills=77 waves=76 bossSpawned/bossDead=true shots=4043 hits=655 skillCasts=25 switches=148 damageTaken=153 navProjected=77/77 navPathQuery=77/77 navFallback=0 audioCues=14 audioEvents=4216 hudPaint=6758 lightingPreset='LIGHT: REALISTIC / MAT: REALISTIC' materialPresetSlotsSwapped=0 failed=0 visualCharactersApplied=3 materialSlotsChecked=625 materialUniqueCount=277 materialFallbackCount=0 vfxSpawned=8086。
  - 次轮演练 `area01_probe`（同参数，临时目录）同样 ok=True logical600.64 wall60.57 kills77 fallback0 vfx8082，证明稳定。
  - Demo 回归（未改 area02 代码）：`run_standalone_m6.ps1 ... -Map /Game/Maps/L_M5_DemoLevel_1021 -Demo DemoLevel_1021 -MinLogicalSeconds 180 -EvidenceSubdir area01_demo_regression` ok=True exit0 wall=32.4s（报告 logical=207.23s wall=21.68s kills=23 waves=22 boss true/true shots=229 hits=205 navFallback=0 materialSlotsChecked=464 fallback=0 vfxSpawned=458 visualCharactersApplied=3）。`area01` gate 首跑（未修 flank 前）里的 `demolevel_build` 重建通过：ok=True wall=429.86s（Area02 冻结后不再作为最终门禁步骤；现有 `L_M5_DemoLevel_1021` 保留未删）。
  - `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 21`：`CPP build and automation checks succeeded.`（21/21）。
  - `run_m6_full_audit.ps1`（4 图：`L_M5_Mission`、`L_M5_Mission_Original`、`L_Dev_Lookdev`、`L_M5_DemoLevel_1021`）：ok=True errors=0 actorsTotal=1493 meshActors=1458 hiddenMeshActors=0 materialSlots=1660 instanceSlots=43525 uniqueMaterials=521 fallback=0。
  - `map_build.json`：ok=True errors=[] warnings=[]；enemyTextures=32，enemyMaterialUpdates=11，vfxMaterial compiled，sharedMaterialUsage compiled。
- **改动文件**：`Pipeline/ue/m5_build_assets.py`、`Pipeline/run_preset_shots.ps1`、`CBJQ/Source/CBJQ/CBJQEnemy.cpp`、`CBJQMissionGameMode.cpp/.h`、`CBJQOperativeCharacter.cpp/.h`、`CBJQ/Config/DefaultEngine.ini`、`Evidence/m6/README.md`、`HANDOFF_NEXT_SESSION.md`、master plan。未提交任何 Content 下 uasset/umap/大二进制/大 Evidence；`Evidence/m6/README.md` 用 `git add -f`。
- **仍未做/边界**：Area02 深化（冻结，按用户要求本轮不动）；HWRT 光追未试点；真实 1440p live 性能/录屏/真实 CI 继续后置；武器 MI 的 Nanite usage 警告与街面深色半透明水坑为既有表现；固定机位图实际输出 1423×889 为窗口/DPI 限制，与 1600×1000 请求不同。

## 12. 2026-12-25 M6 增量（Area01 画面逼真感收口：材质调参、贴图化 VFX、DSH 灯光对齐、角色/敌人表现、HWRT 单机位试点）

- **先诊断**：`Evidence/m6/visual_gap.md`（11 项按影响排序的差距清单 + DSH `ue_build_level.py` / `ue_build_materials.py` 原始参数）；UE 探针 `Evidence/m6/area01_probe.json`（`L_M5_Mission` 514 actors / 505 mesh actors / 15,482 材质槽 / 259 材质 / 955 张贴图）与 `Evidence/m6/area01_mi_probe.json`（两风格各 261 个 MI 的父级、标量/向量/贴图参数）。贴图导入核查：506 TC_DEFAULT+230 NORMALMAP+219 MASKS，mip 全开、LODGroup WORLD，**不存在导入导致的系统性远景发糊**；发糊/发灰主因是运行时雾与曝光覆盖了 DSH 基准。
- **材质（G2/G3/G5/G6）**：`Pipeline/ue/m5_build_assets.py::tune_area01_mis()` 对两风格共 **416 个 MI** 落盘调参（`materialTuning.changed=416, saved=true`）：terrain 44、broken_roof 2、pbr_dominant 270、pbr_facade_dominant 10、foliage 22、mask 28、translucent_puddle_glass 24、board 4、brand 2、proxy_surfaces 6、pbr_flat_roughness 2、road_wet 2。
  - 半透明水坑/玻璃：`OpacityScale` 0.55→**0.34/0.46**，`RoughnessScale` .22→**0.10/0.14**，`Specular` .7→**.84/.80**，`Tint` 提亮偏中性，`NormalStrength` 1.40/1.25；湿面不再是大块死黑。
  - 破损屋顶 `ar01_broken`：不再赋纯色 `M_CBJQ_WorldOpaque`；`fix_area01_broken_materials()` 改为把 `Area01_Realistic/Original` 两张源图的 2 槽位赋 `MI_Real_ar01_broken_T01_inst` / `MI_Orig_ar01_broken_T01_inst`，MI 补真实 `T_ar01_jz001_t01_n` / `T_ar01_jz001_t01_r`，tint 提亮到 (1.25,1.18,1.08)/(0.85,0.80,0.78)，加 `EmissiveTint`+`EmissiveStrength` .22/.14 与 `two_sided=True` 兜底背光面。
  - 代理槽：`WorldGridMaterial`/`DitherOpacity`/`CycleFloor` 改用真实混凝土/地砖的 Base/Normal/Rough 贴图与 tint，不再是平涂深灰。
  - 地形/道路/植被/mask/建筑主 MI：按 DSH 风格与类别重设 roughness/specular/normal，消除统一 ×0.84 的均一反射。
  - **武器 Nanite 警告修复**：新增 `fix_weapon_nanite_usage()`，对 `MI_wp04a_a001a_inst`/`MI_wp01a_a001a_inst` 的母材质 `M_CBJQ_Character` 设 `used_with_nanite=True` 并重编译保存（`weaponNanite` 两项 after=true/compiled/saved）；运行日志 `missing usage flag` 计数为 0。
- **VFX 贴图化（G4）**：新增 `Pipeline/make_vfx_textures.py` 生成 4 张 256×256 RGBA（`Pipeline/ue/vfx_src/vfx_{glow,spark,smoke,ring}.png`，RGB 已按 alpha 预乘避免纯色方块），导入 `/Game/CBJQ/VFX/Textures/T_VFX_*`；新建 3 个 Unlit 母材质 `/Game/CBJQ/VFX/M_CBJQ_VFX`（Additive）、`M_CBJQ_VFX_Smoke`（Translucent）、`M_CBJQ_VFX_Ring`（Additive），参数 `Tex/Color/Intensity/Opacity`。`ACBJQOperativeCharacter::SpawnVFXSprite()` 用 `/Engine/BasicShapes/Plane` 朝向相机 billboard：枪口软边火光+火花+短烟、命中点金/蓝火花+光晕+烟、E/Q 技能环+光晕+8–12 个火花，生命周期 0.07–0.34s，NoCollision/无阴影，计数写入 `vfxSpawned`（10× 主线 golden **24,276**）。
  - 同时修掉一个显眼 bug：`DrawDebugLine` 厚度参数在 UE5 是世界单位，旧 `bDrawDebugBallistics` 默认 true + 厚度 2 会在开火时画出一根 2m 宽的黄色光柱；现默认 `false`、厚度改 0.05，HUD 实机图已无黄柱。
- **灯光/大气（G1/G7/G8）**：`CBJQMissionGameMode::ApplyLightingPreset` 对齐 DSH 已调基准：Realistic Sun 5.0/(1,.95,.89)/angle1.6°、Fill 1.3、Sky 2.35；Original Sun 4.4/(1,.84,.74)/angle2.2°、Fill .60、Sky .80；雾密度 **0.0018/0.0024**（旧 0.012/0.020）、height falloff .12、max opacity .28/.60、体积雾 extinction .35/.50；SkyLight `SetRealTimeCapture(true)` + 低半球色；PostProcess 还原 BloomThreshold .75/.35、Vignette .08/.38、Original FilmGrain .18、EV 范围收窄到 **-1.5..2.2 / -1.6..1.6**、bias .16/.10；`ASkyAtmosphere` 设 Mie/Rayleigh 散射与色调（Realistic 轻霭、Original 暖紫黄昏）。Lumen GI/Reflections、VSM 继续开启，`r.Lumen.HardwareRayTracing=0` 默认不改。
  - **饱和度回调**：去雾后近景白/灰立面变中性，裁黑边统计显示近景饱和度掉到 .102/.169（DSH 区间 .128–.156 / .284–.333）。确认主因是内容/机位（近景无霓虹，旧版蓝雾是假色度）而非曝光；`ApplyLightingPreset` 增加 `-CBJQPresetWide` 判定：全景保持 Realistic 1.34 / Original 1.65，**近景（普通机位/HUD）改为 Realistic 1.85 / Original 3.20**。
- **角色/敌人/武器表现（G9）**：
  - 三槽主角动画路径由 `ui_stand01` 换成持枪瞄准待机：girl001 `Girl001AnimLibrarygirl001_wp04a_aim_stand` + 脸 `FA_a_stand01`；girl002 `girl002_wp01a_aim_stand` + 脸 `girl002_a_stand01`；girl007 `girl007_wp01a_aim_stand` + 脸 `girl007_a_stand01`。武器仍 attach `Bip001-R-Hand`，落点/缩放不变。
  - 敌人 glTF 模型没有骨骼动画资产（缺口已确认），`CBJQEnemy` 增加纯视觉程序化表现：移动时 `MonsterMesh` 轻微上下 bob + roll/pitch 摆动，受击 0.22s 内前倾/侧倾 + 3% 缩放弹一下；不参与移动、瞄准、碰撞或伤害结算。
- **裁黑边后的亮度/饱和度统计**（`Evidence/m6/visual_after/stats.{json,md}`；本机截图裁 y45..844，DSH 参考为完整画面）：
  - realistic：before meanL .457/p95 .744/std .187/**sat .192** → after **.487/.742/.183/.138**（DSH bright_play .491/.907/.266/.128；bright_hero .481/.803/.202/.156）
  - original：before .431/.739/.187/**.199** → after **.416/.725/.188/.294**（DSH hero_original .417/.790/.249/.333；play_original .322/.447/.072/.284）
  - panorama_realistic：before .465/.811/.202/.173 → after **.487/.809/.210/.177**；panorama_original：before .417/.648/.147/.237 → after **.400/.672/.171/.290**
  - hud：before .472/.915/.279/.209 → after **.489/.921/.237/.209**；全部 after 图 hi 过曝像素 ≤0.006（仅 panorama_realistic 0.0060），均落在 DSH 区间或略优，没有整体变暗/过曝。
- **HWRT 单机位试点（G10）**：RX 9070 XT 暴露 DXR tier 1.1（`D3D12 ray tracing tier 1.1 and bindless resources are supported`），但 `r.RayTracing` 在 RHI 启动期即被读取，运行时设 CVar 无效。`run_preset_shots.ps1 -Hwrt` 仅对本次进程追加 `-CBJQHWRT -ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True -ini:Engine:[/Script/Engine.RendererSettings]:r.SkinCache.CompileShaders=1`（**DefaultEngine.ini 默认值未改**）。Lumen 硬件 RT PSO 编译约 10–18s/个，冷启动每图约 +2 分钟。
  - 首次试点：`hwrt_original.png` 正常、与软件 Lumen 同机位 MAE≈5.01；`hwrt_realistic.png` **破图**（上半黑块/缺瓦/蓝黑天空，MAE≈53.4）。
  - 本轮收口复跑（材质/VFX/动作修复后）：`hwrt_realistic.png` 与 `hwrt_original.png` 均已查看，画面完整无破图；但既有破图记录与冷编译成本仍在，**结论：DXR 可用、Original 可用；Realistic 早期试点出现破图、复跑正常但不作为默认；HWRT 保持 `-CBJQHWRT`/`-Hwrt` opt-in，不全局开启**。
- **验证（全部通过）**：
  - `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 21` → `CPP build and automation checks succeeded.`（21/21）。
  - `Pipeline/run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_vis -EvidenceSubdir area01_vis` → `gate_summary.json ok=True`：cook ok=True exit0 wall 23.3s **assets=8673 errors=0 fallbackHits=0**；standalone `area01_vis` ok=True exit0 wall 73.4s（报告 logicalSeconds 600.33 / wallSeconds 60.54 / kills 77 / waves 76 / bossSpawned+bossDead true / shots 4046 / hits 655 / navFallbackEnemies 0 / audioCuesLoaded 14 / audioEvents 4218 / hudPaintCount 6446 / visualCharactersApplied 3 / materialSlotsChecked 638 / materialUniqueCount 291 / **materialFallbackCount 0** / vfxSpawned 24276 / lightingPreset `LIGHT: REALISTIC / MAT: REALISTIC` / swap 0 / failed 0）；full audit ok=True 18.5s；manifest 92305B/141 tracked files（提交前）。
  - `run_m6_full_audit.ps1`（4 图）：ok=True errors=0 actorsTotal 1493 / meshActors 1458 / hiddenMeshActors 0 / materialSlots 1660 / instanceSlots 43525 / uniqueMaterials 523 / **materialFallbackCount 0**。
  - gate 日志 `Evidence/m6/area01_vis/area01_vis.log`：`missing usage flag`、`Lumen is enabled, but has no ray tracing`、`Failed to compile Material`、`Fatal error` 命中数 **0**；`CBJQ_ENEMY_MATS` 三类敌人槽位均为带贴图 `*_inst`。
  - Demo 回归（Area02 代码/地图零改动，只跑不改）：`run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -Map /Game/Maps/L_M5_DemoLevel_1021 -Demo DemoLevel_1021 -MinLogicalSeconds 180 -LabelPrefix demo1021 -EvidenceSubdir area01_vis_demo_regression -UseCookedContent -TimeoutSec 220` → ok=True exit0 wall 33.1s。
  - 图：`Evidence/m6/visual_after/after/{realistic,original,panorama_realistic,panorama_original,hwrt_realistic,hwrt_original,hud}.png`；并排对比 `visual_after/compare/{realistic,original,panorama_realistic,panorama_original,hud}_compare.png`；before 基线 `visual_after/before/`（5c016d7）。6 张固定机位图（含 HWRT 复跑）均为最新构建重拍。
- **复跑命令**：
```powershell
cd G:\CBJQ_UE5
powershell -ExecutionPolicy Bypass -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 21
# 重建 Area01 主图与材质/VFX/武器修复（Editor commandlet）
$env:CBJQ_PY_REPORT='G:\CBJQ_UE5\Evidence\m6\map_build.json'
& 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'G:\CBJQ_UE5\CBJQ\CBJQ.uproject' -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/m5_build_assets.py" -unattended -nop4 -nosplash -windowed -ResX=1280 -ResY=720 -DDC=NoZenLocalFallback -abslog="G:\CBJQ_UE5\Evidence\m6\map_rebuild.log"
powershell -ExecutionPolicy Bypass -File Pipeline\run_preset_shots.ps1 -TimeoutSec 180
powershell -ExecutionPolicy Bypass -File Pipeline\run_preset_shots.ps1 -Wide -TimeoutSec 180
powershell -ExecutionPolicy Bypass -File Pipeline\run_preset_shots.ps1 -Hwrt -TimeoutSec 420
powershell -ExecutionPolicy Bypass -File Pipeline\run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_vis -EvidenceSubdir area01_vis
powershell -ExecutionPolicy Bypass -File Pipeline\run_standalone_m6.ps1 -RunCount 1 -TimeScale 10 -Map /Game/Maps/L_M5_DemoLevel_1021 -Demo DemoLevel_1021 -MinLogicalSeconds 180 -LabelPrefix demo1021 -EvidenceSubdir area01_vis_demo_regression -UseCookedContent -TimeoutSec 220
python Pipeline\make_build_manifest.py
```
- **残留/边界**：① 4 个真实掩体位置按用户要求未移动，固定机位里仍贴在挡墙外侧（写进残留）；② `ar01_broken_*` 已修（真实法线/粗糙度 + 提亮 + emissive/two_sided + 赋专用 MI），但 Realistic 全景中近景那堆黑色碎板经探针确认不是 broken 命名网格（附近 75 个 ISM 里无 broken；最暗候选 `ar01_wj026_03_sm` 15 实例等），疑似废墟网格背光/法线问题，本轮未定位到具体材质，保留为残留；③ 敌人无骨骼动画资产，移动/受击为程序化视觉表现而非原版动画；④ HWRT 仅 opt-in，不默认开启；⑤ 录屏/性能/真实 CI 继续后置；⑥ 未提交任何 Content uasset/umap/大图证据。

## 13. 2026-12-25 M6 增量（OpenSR 0.1.4 → 0.1.5 升级、HWRT 连续 3 轮稳定化与软件 Lumen 对照）

- **DLSS-on-AMD 调研**：`Evidence/m6/dlss5_amd_feasibility.md`。环境：Win11 Pro 10.0.26300、RX 9070 XT（驱动 32.0.32031.5009 = Adrenalin 26.12.1）、DXR tier 1.1；UE 5.9 与项目均无 NVIDIA DLSS 5 / Streamline / NRD 插件（只有 Experimental NeuralRendering/denoiser 与 `CBJQUpscale`）。DLSS 5 NR 实际输入只需颜色帧+运动矢量（训练期才用 albedo/normal/等缓冲，不要求硬件光追）；社区 AMD 方案（NeuralHub / lmxxf / RedDukeDev / HexNeural）都是对已调用 FSR/DLSS/XeSS 或 Present 的现成游戏做 hook/捕获，不能在自研 UE5.9 工程里直接通过“官方 DLSS UE 插件 + NeuralHub”落地。路线结论：A 先升级 OpenSR（本轮已做）；B 稳定 HWRT 后再评估外部 NR 试验（本轮只做 HWRT 稳定化）；C 官方 DLSS 5 UE 插件 + NeuralHub 当前不可行。路线 B 的外部 NR 试验本轮不做，等用户确认 `nvngx_dlssnr.dll` 版本后另开。
- **OpenSR 0.1.5 升级**：
  - 下载 `OpenSR-0.1.5.zip` 到 `ReferenceCache/opensr/upstream_v0.1.5/`：21,374,107 B，SHA256 `fce17938654b96632142cf430716184ca100f89ec5add058a30f2663005f3bae`（与 GitHub release 一致）；上游 header 在 `runtime/include/opensr_api.h`（raw 根路径 404，需按 repo tree 取），0.1.4 header 与插件本地副本 SHA256 完全相同；0.1.5 header 仅 `OSR_RUNTIME_VERSION` 0.1.4→0.1.5 与注释差异，`OSR_ABI_VERSION 1` / `OSR_ABI_VERSION_VK 2` 及结构体/标志未变。
  - `dumpbin /exports`：0.1.4 与 0.1.5 DLL 都只有 1 个导出 `OsrGetApi`（RVA 0x134D0 → 0x146D0），无 FileVersion 资源。
  - 旧 DLL SHA256 `2788843104C7B18D292565EDBA97DF2ACCA29ED90915F6A8426B666A46183378`（1,032,192 B）备份在 `ReferenceCache/opensr/backup_runtime_v0.1.4/`；新 DLL SHA256 `C6BB7AAA110273CE9EFFF21845879183B368A1915CDD606BC82F455967A818D9`（1,054,208 B），`CBJQ/Binaries/ThirdParty/OpenSR/Win64` 现含 `opensr/`、`opensr-gfx103/`、`opensr-gfx11/`、`LICENSE`（GPL-3.0，sha `230184F60BAE2FEAF244F10A8BAC053C8FF33A183BCC365B4D8B876D2B7F4809`）、`MIT-PERMISSION.md`、`THEAUTOMATIC-PERMISSION.md`、`THIRD_PARTY.md`、`OpenSrRuntime.dll`；插件头文件 `CBJQ/Plugins/CBJQUpscale/ThirdParty/OpenSR/includes/opensr_api.h` 更新到 0.1.5（该路径 untracked/gitignored；插件源码不引用 `OSR_RUNTIME_VERSION`/ABI 宏，ABI 无需重编译，仍全量重编通过）。
  - 运行日志：`Loaded OpenSR runtime ... OpenSrRuntime.dll (..., version macro 0.1.5)`，`OpenSR context READY preset=0 render=1250x781 output=1423x889`。
  - 0.1.4（before，`Evidence/m6/opensr_upgrade/before`）vs 0.1.5（after）同机位 6 图 MAE：realistic 1.95（p99 23，max 200，变化像素 82.1%）、original 3.33（22/189/89.2%）、panorama_realistic 2.38（25/188/83.8%）、panorama_original 3.13（26/199/89.1%）、hwrt_realistic 2.48（30/192/83.8%）、hwrt_original 3.76（28/200/89.3%）；均 none identical。上游 release notes：同网络、RX 9000 K 约 +10%（1440p/4K）、L/M +3–6%、新增 25 种颜色格式、动态分辨率与 create-without-memory 修复、RX6000 修复。**结论：性能/格式修复，画质不变（非画质提升）**；保留 0.1.5（兼容且为上游最新修复版）。
- **HWRT 稳定化（`Evidence/m6/hwrt/README.md`）**：
  - 3 轮连续 `run_preset_shots.ps1 -Hwrt` 全部 exit 0，整轮墙钟 84.1 / 85.5 / 84.7s（每轮 Realistic+Original，每次 28s 固定等待）；6/6 图正常（run1 两张已目视，无黑块/缺瓦）；适配器专用显存峰值 10,137 / 10,173 / 10,154 MB（约 10.15 GB / 16 GB），无 OOM/Device lost/RHI Error，日志坏模式命中 0。
  - 同机位 HWRT vs 软件 Lumen MAE：Realistic 5.04 / 4.32 / 5.28，Original 5.69 / 6.24 / 6.23；HWRT 轮间 MAE Realistic 1.87/1.28/2.20、Original 3.85/3.85/2.72。对比图 `Evidence/m6/hwrt/compare/{realistic,original}_sw_vs_hwrt.png`（左上软件 Lumen，其余 run1–3），原始图/日志 `hwrt/run{1,2,3}/`，指标 `hwrt_metrics.json`。
  - 首次 Realistic 破图原因（分析）：最可能是**冷 RTPSO 编译与 28s 固定截图窗口的竞态**——旧 0.1.4 首次 run 日志显示 4 个 Lumen RTPSO 每个需 10.3–17.8s，Realistic 在首进程可能尚未就绪即截图；随后 Original 进程 PSO 已缓存所以正常。0.1.5 单跑时 PSO 仅 108–320 ms/个，之后 3 轮 0 次新编译、6/6 正常。已排除显存耗尽（10.15<16 GB、无 OOM）、设备丢失/驱动崩溃（无日志）、Distance Fields 缺失（已开启、软件 Lumen 正常）；未完全证据：无冷启动逐帧 GPU 时间线、未清缓存复现 0.1.4 首跑、Nanite RT 未单独对照。按“冷缓存首跑不稳定、暖缓存稳定”处理。
  - 单机位代价：墙钟包含固定等待差异（软件 12s vs HWRT 28s）与启动/编译缓存波动，**不是帧耗时**；真实帧时间/帧率未测（后置）。结论：Realistic/Original 在暖 PSO 缓存下均可开 HWRT（3/3），但保持 `-CBJQHWRT`/`-Hwrt` **opt-in**，`DefaultEngine.ini` 默认不改；首次使用建议先预热一次并给 >45s 冷启动时间。
- **验证收尾**：
  - `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 21` → `CPP build and automation checks succeeded.`（21/21）。
  - `Pipeline/run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_rt -EvidenceSubdir area01_rt` → `gate_summary.json ok=True`：cook ok=True wall 23.6s **assets=8673 errors=0 fallbackHits=0**；standalone `area01_rt` ok=True exit0 wall≈74s（报告 logicalSeconds 601.53 / wallSeconds 60.78 / kills 77 / waves 76 / boss true/true / shots 3840 / hits 655 / navFallbackEnemies 0 / audio 14/4012 / hudPaint 6232 / visualCharactersApplied 3 / materialSlotsChecked 636 / materialUniqueCount 289 / **materialFallbackCount 0** / vfxSpawned 23040 / swap 0 / failed 0）；日志确认 OpenSR runtime `version macro 0.1.5`；full audit ok=True（4 图 1493 actors / 1458 mesh / 1660 材质槽 / 43525 实例槽 / 523 unique / **fallback 0**）；manifest 提交前 92799 B / 146 tracked files（提交后重生成）。
  - 仅提交源码/脚本/文档（`Evidence/m6/README.md`、`HANDOFF_NEXT_SESSION.md`、master plan、`Evidence/m6/hwrt/README.md` 等文档）；runtime/zip/DLL/大图/probe 不进 Git；`DefaultEngine.ini` 默认未改。
- **边界/未做**：Area02 未动（无 area02 代码/地图改动）；路线 2 外部 DLSS 5 NR 试验未做（待用户确认 `nvngx_dlssnr.dll` 版本另开）；HWRT 真实帧耗时/全量性能/录屏/真实 CI 后置；未清驱动 PSO 缓存做冷启动对照。

## 14. 2026-12-26 M6 增量（路线 2：DLSS 5 NR 外部成品帧试验，决策门未通过 → 停在文档）

- **结论**：在 RX 9070 XT 上实测了 lmxxf 的 Magpie 外部成品帧路径，但**决策门未通过**：不投入带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub），不写 `LmxxfNrBackend` UE 插件，不改默认渲染链；OpenSR 主线与 `-Hwrt` opt-in 不受影响。工程源码 / `DefaultEngine.ini` / `DefaultGame.ini` / Area02 / `L_M5_DemoLevel_1021` 未改动。
- **版本缺口（关键）**：计划中的 0.46.1 Magpie 包（31-block Small，310.9.16.0 提权，900 档≈3.94ms）在 Quark（匿名下载需登录）/Gofile（`error-notPremium`）均无法获取，作者 Google Drive 镜像只到 0.31。实际用官方镜像 **`Magpie-DLSS5-AMD-0.31.zip`**（339,077,522 B，SHA256 `ACD8E64B…B558F`，解压 `G:\tools_dlss5\magpie031`）：`release.json` `modules=58`、`source_commit=1c3950c8…`、kind magpie；包内自带权重，**运行时不需要本机 `nvngx_dlssnr.dll`**。故本轮只测到 0.31 的 58-module 重模型，不能代替 0.46.1/31-block Small。
- **本机 DLL 事实（只读核对）**：`D:\cbjq\...\Win64`、`E:\007 First Light\Retail`、`…\dlss_inspect\runtime\resources\payload\streamline\` 三处 `nvngx_dlssnr.dll` 同一内容：165,840,496 B，**310.8.0.0**，SHA256 `8270B350…4CC206`；`D:\CodeVein2\...\Win64` 不存在；本机无 310.9.16.0（未下载）。310.8 是否匹配 0.46.1 权重本轮未进入实测，不是本轮阻塞点。
- **运行方式（仓库外）**：桌面物理 2560×1440 / 150% DPI，`-ResX=1600 -ResY=900` 实际 2400×1350 超 Magpie 输入上限，改用 **`-ResX=1067 -ResY=600`** → 物理客户区 **1600×900**（覆盖层 `1600X900 EXACT`，900 档）；预设机位同 `preset_shots`（16:9 而非上游 1.6:1）。`Magpie.exe` + `Alt+Shift+A` 启用 DLSS5-AMD 链（FSR3_SR=DLSS5 1×+AMDOF → FSR4_SR 放大到 2560×1440 → XeSS FG 零 MV），默认 0.31 flags 未调参。脚本 `G:\tools_dlss5\{capture_run.ps1,capture_auto.ps1,make_evidence.py}`，原始素材在 `G:\tools_dlss5\runs\`，证据目录 `Evidence/m6/dlss5_nr_external/`。
- **实测数据**（`Evidence/m6/dlss5_nr_external/README.md` + `stats.json` + `images/`）：
  - 覆盖层：Realistic 预设 `42 FPS (23.9 MS)`、Original 预设 `47 FPS (21.1 MS)`、auto Realistic `41–42 FPS (24.1–24.2 MS)`，均 `1600X900 EXACT`；无崩溃 / `INIT FAILED`（社区 #21 的 0.46 崩溃在旧驱动 32.0.32015.7029 上，本机 32.0.32031.5009 + 0.31 未复现）。
  - 观感：同机位 before/after 全图 MAE Realistic 12.65 / Original 15.10 / auto 16.28，PSNR 20.53 / 20.03 / 18.91 dB；锐度 +20.6% / +11.2% / +21.0%。变化以**全局偏冷偏蓝、暗部更深、对比/饱和更高、边缘更利**为主，不是可辨识的材质/皮肤/脸部重绘；Original 增量小于 Realistic。
  - HUD：整帧走网络，文字仍可读、无错字/双影/错位；小字与图标略软，左栏亮度 87.3→83.3；1 s 间隔连续帧见发丝/边缘偏软、轻微光晕，**无块状坏点/撕裂**；拖影未做 >30 fps 定量，脸部不可评（三槽远景角色仅约 45–90 px 高）。
  - 未测：VRAM；raw 游戏自身 FPS（只有网络自身 21–24 ms/帧，低于 60 Hz，不能给出掉帧百分比）。
- **判定**：收益主要是“调色 + 锐化 + 冷色偏移”，HUD 回退轻微可接受，但性能（0.31）41–47 FPS 明显不达标且目标版本 0.46.1 缺位 → **不投工程**。重开条件：拿到 0.46.1 Magpie 包重测 900 档 Small 的 ms/FPS 与近景（脸/头发 ≥200px）+ >30 fps 连续帧；确认净增成本 ≤ ~5–8 ms 且非单纯调色/锐化后再按附录 A 离线序列测试评估。
- **边界**：只写文档（`Evidence/m6/dlss5_nr_external/README.md`、本节、`HANDOFF_NEXT_SESSION.md`、master plan），未提交任何二进制/大图/DLL/权重/包/脚本；`Evidence/` 与 `G:\tools_dlss5\` 均不在 Git；未动 `G:\cbjq_recon`、`D:\cbjq`；未下载未知来源文件。

**0.46 复测（2026-12-26 晚，用户提供 `Magpie-DLSS5-AMD-0.46.zip` 后按重开条件执行；结论仍未过门，工程零改动）**
- **包核实**：`C:\Users\曹力文\Downloads\Magpie-DLSS5-AMD-0.46.zip`，491,574,372 B，SHA256 `D99CD557A3470D5CC26DDA08D9490D4069E33C8F38E4DF70AC7146011F360FBE`（与用户给的一致）；解压 `G:\tools_dlss5\magpie046`（878 文件）。`release.json`：`modules=80`、`small_weights=93`、`default_mode="0.5"`、`git_base_commit=2f19eebc`；`dlss5-amd.addon64` SHA256 `BA6746A6…93731`（与 issue #21 报告一致），`Magpie.exe`/`dxgi.dll` 与 0.31 包同 SHA。Small 权重在 `DLSS5-AMD\native-game-tiled-assets\small\`（93 文件）。
- **关键坑（已解决）**：0.46 zip 不带 `DLSS5-AMD\logs\` 目录；缺该目录时 addon 虽在 ReShade.log 注册、Magpie 也跑 FSR3→FSR4，但 DLSS5 完全不初始化（无 overlay、无日志、静默回退 FSR4-only）。手动建目录后正常。另：custom-config 显式写 `DLSS5_NOTICE=1`/`DLSS5_SHOW_FPS=1` 时截图无角标，只保留 `DLSS5_FRAME_STATS=2`、`DLSS5_HIP_MEMORY=1` 后角标恢复；`frame-stats.txt` 未生成，帧耗用 `native-game-oneshot.txt` 的 `every_frame avg_ms_per_frame`。
- **确认 Small 0.5x**：日志 `processing=1600x1024`（900 档）/ `1920x1152`（1080 档），与 0.46 README 的 Small900/1080 几何一致；overlay `1600X900 EXACT` / `1920X1080 EXACT`。0.46 在驱动 32.0.32031.5009 上无崩溃（#21 崩溃发生于旧驱动 32.0.32015.7029）。
- **高画质 No-NR 源**：`-ini:Engine:[ConsoleVariables]:r.CBJQ.OpenSR.Enabled=0` 关 OpenSR（日志无 `OpenSR context READY`）；进程级 `__COMPAT_LAYER=HIGHDPIAWARE` 让 `-ResX=1600 -ResY=900` / `1920x1080` 原生渲染（内部截图与窗口同尺寸，不再 1067×600 被 DWM 拉到 1600×900）；`[ConsoleVariables]` 覆盖 `r.ScreenPercentage=100`、`r.Lumen.ScreenProbeGather.DownsampleFactor=1`、`r.Lumen.Reflections.DownsampleFactor=1`、`r.Lumen.Reflections.ScreenSpaceReconstruction.NumSamples=48`、`r.LumenScene.Radiosity.HemisphereProbeResolution=16`（PP 三字段 `LumenSceneLightingQuality/FinalGatherQuality/ReflectionQuality` 写死在 `ApplyLightingPreset`，不改源码/资产动不了，改用等效 CVar 推到高于 PP 上限 4.0 的值）。未用 `-Hwrt`。基线相对上一轮标准源：Realistic MAE 5.10/PSNR 27.25 dB、锐度 2.28→3.30；Original 6.95/26.27、锐度 2.51→3.82。
- **0.46 实测（overlay/oneshot）**：900 Realistic `27 FPS (37.0 MS) 1600X900`（avg 37.0/37.7ms）、900 Original `49 FPS (20.3 MS)`（20.3–21.1）、1080 Realistic `21 FPS (47.8 MS) 1920X1080`（47.8）、1080 Original `37 FPS (27.3 MS)`（26.9/27.3）；同高画质 auto Realistic 0.31 对照 `18 FPS (54.4 MS)`（非同一预设场景）。仍**无 raw 游戏 FPS 独立测量**，不能把输出帧间隔直接当归 DLSS5 净成本。
- **VRAM（`DLSS5_HIP_MEMORY=1`）**：900 档 DLSS5 自有 298.0 MiB（weights 147.6 + pool 146.9 + gather 3.5，共享 input/history/output 68.8），设备空闲 14743.7→14217.7（−526.0 MiB，总量 16304 MiB）；1080 档自有 520.7 MiB（weights 147.6 + pool 368.0 + gather 5.0，共享 93.4），空闲 14617.3→13483.2（−1134.1 MiB）。
- **画质（高画质源，对比 No-NR）**：900 Realistic 全图 MAE 11.14/PSNR 20.91 dB、锐度 3.30→4.40（+33.3%）；900 Original 14.18/20.55、锐度 3.82→4.02（+5.2%）；1080 Realistic 9.80/22.06、锐度 3.05→3.50；1080 Original 14.20/21.09、锐度 3.84→3.81（−0.8%）；auto Realistic t20 15.54/18.54、锐度 3.60→4.41；HUD 面板 MAE 11.72/24.91 dB、锐度 5.33→5.36（0.31 为 15.20/22.75、4.05→4.20）。观感仍是**全局冷蓝偏移 + 压暗 + 对比/饱和提高 + 轻锐化**，无材质/皮肤/脸部细节重绘；Original 增量更小。
- **HUD/伪影/连续帧**：HUD 文字与图标清晰、无错字/重影/错位、无明显回退。auto 主角后脑/长发约 230px（1600 源）/约 370px（2560 输出），发丝柔化/轻光晕、无块状坏点；预设机位角色 1080 下采样约 145px、2560 输出约 193px（<200px），脸仅 25–30px → **无 ≥200px 脸部近景，脸部闪烁仍不可评**。>30fps 连拍（`burst046.py`，中心 1100×990 1:1）：早段 130 帧/4.011s=32.41 fps（p50 30.3ms），f2/f3 无稳定拖影；晚段 156 帧/5.03s=31.01 fps（p50 32.3ms），静止段后第 81 帧遇镜头硬切（单帧过渡，不算稳态拖影）。
- **判定**：工具链打通、比 0.31 更适合验证，但决策门仍未通过 → 不投带 MV 宿主路线、不写 `LmxxfNrBackend`；工程/ini/Area02 零改动。证据：`Evidence/m6/dlss5_nr_external/README.md` §7 + `stats046.json` + `images046/` + `logs046/`（均 gitignore，不提交）；脚本/原始素材/046 包在 `G:\tools_dlss5\`（不进 Git）。重开剩余：≥200px 脸部近景（需批准改相机/源码或离线序列）、raw 游戏 FPS 与 DLSS5 成本分账（PresentMon/引擎帧时间）、确认收益超出调色/锐化后再按附录 A 离线序列测试评估。

**脸部/头部近景补拍（2026-12-26 深夜，实验开关 `-CBJQPresetCloseup`；决策门仍未通过）**
- **源码（唯一改动，默认关闭）**：`CBJQMissionGameMode.h/.cpp` 新增 `-CBJQPresetCloseup=<slot0|slot1|slot2|enemy0|enemy1|enemy2>`（别名 0/1/2、girl001/002/007、e0/e1/e2、mon005/mon001/boss002），只作 `-CBJQPresetShot` 修饰；场景生成 0.8s 冻结骨骼动画→1.0s 隐藏非目标/角色隐藏武器/敌人移到无遮挡肖像位→切近景相机（FOV35；角色用 FaceMesh bounds、脸高占视口 48%；敌人有 `Bip001-Head` 用头骨+0.22×总高、boss002 用包围盒上部 62%→42%）；1.6s 用 `ProjectWorldLocationToScreen` 复算打印 `CBJQ_M6_CLOSEUP_PIXELS`。日志实测：girl001 900 `face_h=25.820 dist=151.648 → 432.0px`（top 234/bottom 666），1080 518.4px；mon001 900 头骨 `total_h=176.6 face_h=38.858 dist=260.830 → 378px`；boss002 1080 453.6px。修掉两个坑：计时改从场景生成起算（原 BeginPlay 计时在首帧卡顿时把冻结/切相机/像素日志挤进同一帧，采到未稳定 mesh bounds 导致 before/after 机位不一致）；每次拍摄前重启 Magpie（长驻进程偶发忽略 Alt+Shift+A）。
- **回归**：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_face -EvidenceSubdir area01_face` → ok=True：cook ok wall 22.7s assets=8673 errors=0 fallbackHits=0；standalone `area01_face` ok=True wall 73.9s（logical 602.32 / kills 77 / waves 76 / boss true/true / shots 4039 / hits 655）；full audit ok=True **materialFallbackCount=0**（1493 actors）；默认 standalone 日志 CLOSEUP 行 0；manifest 93,283 B / 148 tracked。
- **近景采集（0.46 Small，高画质 No-NR 源）**：24 组 = Realistic/Original × 1600×900/1920×1080 × 6 目标（girl001/002/007 + mon005/mon001/boss002），before=HQ No-NR，after=Magpie 0.46 Small 0.5x（overlay 均 `1600X900 EXACT`/`1920X1080 EXACT`）；DLSS5 自有 VRAM 同 Small（900 298.0 MiB / 1080 520.7 MiB）。overlay ms（oneshot avg 末值）→fps：900 Realistic 35.0–37.8ms（26.5–28.6）、900 Original 20.6–26.7（37.5–48.5）、1080 Realistic 46.9–50.6（19.8–21.3）、1080 Original 27.2–30.0（33.3–36.8）。raw 游戏帧时间仍未测，不能当 DLSS5 净成本。
- **指标（脸部 ROI=2560 中心 1100×1100 映射回源分辨率；vs No-NR）**：全图 MAE 7.99–12.85；ROI MAE 6.10–11.87、ROI PSNR 22.12–28.98 dB；ROI 锐度：900 Realistic +20.2%~+25.2%、900 Original −11.6%~−4.9%、1080 Realistic −1.7%~+13.9%、1080 Original −12.3%~−23.2%。与 0.46 老机位（全图 MAE 9.8–14.2、锐度 −0.8%~+33.3%）同量级。目视 6 目标（`images_face/grid_900_realistic_face_zoom.jpg`、`grid_1080_original_face_zoom.jpg`）：仍是全局冷色/对比 + 锐化（1080 Original 偏平滑），无毛孔/新发丝/眼睛高光/材质纹理重绘。
- **连续帧**：冻结近景 4 帧 @0.496–0.524s（PowerShell 读屏，实际 ~2fps，**非 >30fps 逐帧**）：900 Original ROI MAE 1.09–1.39 稳定；1080 Original 前三帧 1.10/1.22，f2→f3 8.39（ROI 局部亮度 +4%、平移 0、无块状坏点，原因未定）；帧级 >30fps 脸部闪烁/拖影仍未测（上轮 31–32fps 连拍只覆盖 auto 后脑/头发）。
- **判定**：**决策门仍未通过 → 停在文档，不投带 MV 宿主路线、不写 `LmxxfNrBackend`**。理由：观感仍只到调色+锐化/平滑，无材质/皮肤/发丝重绘；1080 Realistic 输出 20–21fps、900 Realistic ~27fps 且 raw 帧时间未分账；脸部帧级闪烁未验证。工程改动仅此默认关闭实验开关（随文档提交）；默认 ini/Area02/`L_M5_DemoLevel_1021`/玩法未动。证据 `Evidence/m6/dlss5_nr_external/README.md` §8 + `stats_face.json` + `images_face/`（gitignore）；`Evidence/m6/area01_face/`；原始运行/脚本/0.46 包在 `G:\tools_dlss5\`（不进 Git）。
## 15. 2026-12-26 晚 M6 增量（角色材质去塑料感：三槽 girl001/002/007 皮肤/头发/眼睛）

- **盘点**：`Evidence/m6/character_materials/gap.md` + `probe_before.json`（65 个运行时 MI）。三槽实际父材质是 `/Game/Girl001/ColorLookdev/Materials/{M_GirlLookdevSkin,M_GirlLookdevUpgradePBR,M_GirlLookdevEyeShadow}`（girl001 用 `MI_UpgradePBR_*` / `MI_UpgradeFace_*`，girl002/007 用 `/Game/CBJQ/Operators/Materials/MI_girlXXX_*`；`/Game/CBJQ/Operators/Materials/MI_girl001_*` 旧集运行时不用）。问题：girl002/007 脸 RoughnessTex=White_Linear（恒定 1.0）、NormalTex=baseTex_n（占位）、Specular .5、SubsurfaceStrength .32；girl001 脸 `_skin_rm` 灰度带仅 150–181/255 无分区；body00 皮肤是 DefaultLit + 固定 Roughness .55/.58；三槽头发与眼睛均为 DefaultLit（Roughness .46/.35，无各向异性/无发丝法线/无 clear coat）。无独立眉/睫毛/牙/口腔材质槽；服装/眼影/武器槽未动。
- **新增资产（可重复生成，无 C++ 改动）**：
  - `Pipeline/ue/make_character_derived_textures.py`（本地 Python）从导出的 22 张源贴图（`Pipeline/ue/export_char_textures.py` → `Evidence/m6/character_materials/src_tex/`）生成 24 张派生图（`derived_src/`）：分区 FaceRough（唇/T 区/鼻梁/眼睑低、脸颊高，均值 .465–.480、范围 .28–.54）、BodyRough、Face/Body Blood mask、Pore/BodyPore tileable detail normal、程序化竖发丝 HairNormal、分区 EyeRough（虹膜 ~0.09–0.12/瞳孔 0.06/巩膜 0.20/周边 0.30）。原贴图未改。`_r` PNG 在 stock import 下为 sRGB，故 PNG 值 `v^(1/2.2)` 预编码、母材质用 COLOR 采样还原线性值（不在导入后改 compression/srgb，避免黑采样）。
  - `Pipeline/ue/character_materials.py`（Editor commandlet）：导入派生图到 `/Game/CBJQ/Characters/<girl>/Derived/`；建 `SP_Char_Skin`（SubsurfaceProfile，MeanFreePathColor (1,.30,.20)、distance 1.2、distribution .75）与母材质 `/Game/CBJQ/Characters/Materials/{M_Char_Skin,M_Char_Hair,M_Char_Eye}`；重父 21 个运行时 MI（皮肤脸 6 + 皮肤身体 body00 3 + 头发 9 + 眼睛 3），0 error。`M_Char_Skin` = MSM_SUBSURFACE_PROFILE（SubsurfaceColor 也接上）+ 分区 Roughness + 肤色/血色 lerp + 叠加毛孔法线 + 弱 rim；`M_Char_Hair` = **DefaultLit + MP_ANISOTROPY + MP_TANGENT（HairAttributes）** + 发丝法线 + Masked/TwoSided（**踩坑**：先用 MSM_HAIR 会把卡片发片压成近黑——银发→黑、浅蓝→深蓝，改 DefaultLit 后颜色保留且有定向高光）；`M_Char_Eye` = MSM_CLEAR_COAT（0.6/0.06） + 分区 roughness + Fresnel×Catchlight + IrisGlow 微自发光。回滚：`before_mi_state.json` + `Pipeline/ue/rollback_character_materials.py`。
- **拍摄**：高画质 No-NR 源（同路线 2 复测：`[ConsoleVariables]` 关 OpenSR、`__COMPAT_LAYER=HIGHDPIAWARE`、ScreenPercentage 100、Lumen downsample=1/Radiosity probe 16/Reflection samples 48；未用 `-Hwrt`），1600×900，Realistic/Original × `-CBJQPresetCloseup=slot0/1/2` + 三槽同框 + `-CBJQPresetWide` 全景，before（改前）与 after（重父后）各 10 张；证据 `Evidence/m6/character_materials/{before,after,compare}/`、`stats.json`。
- **指标（before vs after）**：脸部 ROI MAE 3.20–6.54、PSNR 24.68–29.83 dB；ROI 亮度 +0.3~+1.0、RGB 变化 ≤1.5/255（无发灰/过红/压暗）；ROI 锐度 Realistic +3.4%/+9.7%/+13.2%、Original +5.8%/+13.8%/+11.8%；全图 MAE team Realistic 0.85 / Original 2.86，wide 0.58 / 1.85，全图亮度不变。目视：发片出现细密发丝纹理与收窄的定向高光带（girl002 浅蓝发、girl007 黑发白挑染、girl001 银发），脸部光影更立体且肤色保持；`after` 日志无 Lumen 警告/材质编译错误（10 个日志坏模式 0）。
- **限制**：三槽固定 `aim_stand` 低头 + 刘海/眼睑（girl001 护目镜）遮住虹膜 → **眼睛 clear coat / catchlight 的目视验收在本批机位不可评**（材质编译/连线/挂载已确认）；无 1:1 脸部毛孔专项特写。未改默认灯光/玩法/HUD/武器/服装/网格/骨架/原贴图。
- **回归**：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_mat -EvidenceSubdir area01_mat` → `gate_summary.json ok=True`：cook 22.8s **assets=8673 errors=0 fallbackHits=0**；standalone ok wall 60.76s（logical 601.84 / kills 77 / waves 76 / boss true+dead / shots 4039 / hits 655 / materialSlots 632 / unique 285 / **materialFallbackCount 0** / visualCharactersApplied 3）；full audit ok=True（1493 actors / 1458 mesh / 1660 槽 / 43525 实例槽 / 523 unique / **fallback 0**）；manifest 93,391 B / 148 tracked。默认启动无 `CBJQ_M6_CLOSEUP` 行、OpenSR `context READY` 仍在；`DefaultEngine.ini`/`DefaultGame.ini`/源码/Area02/地图未改。
- **提交范围**：仅 `Pipeline/ue/{make_character_derived_textures.py,character_materials.py,rollback_character_materials.py}` + 文档（本节目录 README、`Evidence/m6/README.md`、`HANDOFF_NEXT_SESSION.md`、master plan）；uasset/派生贴图/截图/证据目录不进 Git。下一步（待用户确认）：用同一批近景机位 + Magpie 0.46 Small 对照升级后的材质，判断 DLSS 5 NR 是否出现超出调色/锐化的收益。
## 16. 2026-12-26 深夜 M6 增量（路线 2 续：眼部诊断近景 + 升级材质 cc791e5 × 0.46 NR 复测 + 帧级连拍；决策门仍未通过）

- **结论**：决策门仍未通过 → **路线 2 暂停**，不投带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub），不写 `LmxxfNrBackend`；保留 cc791e5 角色材质升级、OpenSR 主线、`-Hwrt` opt-in；默认灯光/ini/玩法、Area02、`L_M5_DemoLevel_1021` 未动。唯一源码改动：默认关闭的实验开关 `-CBJQPresetCloseupEye=<非0>`（仅诊断：隐藏 Body 只留 FaceMesh）+ `-CBJQPresetFrameLog=<path>`（preset 帧时间日志）；另修 `rollback_character_materials.py` 读取 `before_mi_state.json` 的 UTF-8 BOM（`utf-8-sig`，回退 `ok=True restored=21`，随后 `character_materials.py` 重新应用 `ok=True mis=21`）。
- **眼部近景**：之前三槽低头/刘海/护目镜挡住虹膜，本轮用 `-CBJQPresetCloseup=slotN -CBJQPresetCloseupEye=<非0>` 隐藏 Body（头发/手/衣服含 girl001 护目镜）只留 FaceMesh，相机/姿态不变，拍 Realistic+Original × girl001/002/007 before（065f0ad 材质）/after（cc791e5 材质，1600×900 No-NR HQ 源）。图 `Evidence/m6/dlss5_nr_external/images_nr_mat/eye_*`，指标 `stats_eye.json`（face ROI 432² `(584,234,1016,666)`、双眼 ROI `(670,380,930,520)`）：face MAE Realistic 3.45–3.53 / Original 6.41–7.07；eye ROI MAE 9.15–10.87 / 13.42–15.24，PSNR 21.3–25.0 dB；锐度变化 −2.2%…+11.2%；after 三槽均可看到**白色角膜高光点 + 更亮的湿润反光**，眼周/额头皮肤高光更集中，无死眼/过曝（`lum_max` 221.5–228.8，无 >235）。限制：before/after 独立启动导致眨眼相位可能不同（Realistic girl001 before 几乎闭眼、after 睁开，此 pair 差值不作材质归因）；girl001 游戏内仍被护目镜遮挡，眼部材质主要作技术验证；浮空脸为诊断图，不代表正式构图。
- **新材质 × 0.46 NR**：16 对（slot0/1/2/team × Realistic/Original × 1600×900/1920×1080），before=HQ No-NR 源，after=Magpie 0.46 Small（覆盖层确认 `1600X900 EXACT` / `1920X1080 EXACT`）。全图 MAE 8.31–14.01 / PSNR 20.70–24.53；ROI MAE 6.45–17.37 / PSNR 22.06–29.11；ROI 锐度 Realistic 900 +18.0…+22.9%、1080 +5.0…+19.5%，Original 900 −4.0…−7.7%、1080 −2.0…−10.9%（柔化/平滑）。对比 065f0ad 旧材质 + 0.46（`stats_nr_mat.json.old_compare`）：全图 MAE 差 ±0.96 内，ROI MAE 有降有升，锐度方向/量级相近；覆盖层 avg ms：900R 37.2–39.4（25.4–26.9 fps）、900O 21.3–22.4（44.7–46.9）、1080R 47.5–50.5（19.8–21.1）、1080O 27.4–31.3（32.0–36.5），与旧材质基本一致。No-NR 源已含新材质的细发丝/毛孔/分区粗糙度；0.46 之后仍只是全局偏冷蓝+对比/饱和+锐化（Original 为柔化），**没有新增毛孔/发丝/眼神结构，未出现超出调色+锐化的材质级重绘**。after 屏幕截图偶见鼠标指针（Magpie 抓整屏的采集伪影）。
- **帧级/分账**：`-CBJQPresetFrameLog`（900 Realistic slot1 closeup，HQ No-NR）：raw 游戏 306 帧 p50 34.4 ms（~29.1 fps，mean 36.82），Magpie 激活 281 帧 p50 37.49 ms（~26.7 fps，mean 39.48），与覆盖层 37.55 ms 一致 → 整链约 37.5 ms/帧，DLSS5 耗时与整链输出帧率重合；HQ 源本身在该机位只有 ~29 fps。连拍：脚本检测黄色覆盖层后抓 ROI（440×200）**116 帧 / 4.031 s = 28.78 fps**（PIL ImageGrab 上限 ~28.8–29 fps，未装 ffmpeg/OBS，未到 30 fps）；眼睛 ROI 逐帧平均差 p50 1.08 / p95 1.63 / max 7.56（f56→f57 单次瞬态；top3 7.56/4.59/3.56），无持续闪烁/拖影/撕裂/方块；高频脸部闪烁仍属**部分未验证**。VRAM 同 §7.3 的 0.46 Small 实测：900 owned 298.0 MiB / 1080 owned 520.7 MiB（本轮未重复统计）。
- **验证收尾**：C++ `build_and_test_cpp.ps1 -ExpectedMinTests 21` 通过；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_nr2 -EvidenceSubdir area01_nr2` → gate_summary ok=True，standalone wall 75.9s / logical 602.61 / kills 77 / waves 76 / boss true+dead / shots 3798 / hits 655 / navFallback 0；full audit ok=True：1493 actors / 1458 mesh / 1660 材质槽 / 43525 实例槽 / 523 unique / **fallback 0**；gate 日志 `CBJQ_M6_CLOSEUP` 0 行（默认不触发近景），`OpenSR context READY` 保持 1；manifest 提交前 94,293 B / 153 tracked files。证据：`Evidence/m6/dlss5_nr_external/README.md` §9、`images_nr_mat/`、`stats_nr_mat.json`、`stats_eye.json`；`Evidence/m6/area01_nr2/`、`full_audit/`；原始素材 `G:\tools_dlss5\runs046\`。
- **未做/边界**：未实现带 MV 宿主或 `LmxxfNrBackend`；未改默认渲染/玩法/ini/Area02；未达到 ≥30 fps 连续采集；未重测 VRAM；HLOD/全景旧数据未重拍。

## 17. 2026-12-27 M6 增量（超分后端仲裁层 + AMD FSR 4.1.2 UE 5.9 实机接入，Stage A）

- **结论**：在 `CBJQUpscale` 内加入最小仲裁层 `r.CBJQ.Upscaler=auto|tsr|opensr|fsr|dlss`（默认 `opensr`，命令行 `-CBJQUpscaler=` 可覆盖），首帧 tick 仲裁、切前先关全部外部后端；不采用社区 `UpscalerSwitcher`（仓库只有 README、All Rights Reserved、不支持 OpenSR），只借鉴其设计。AMD FSR 4.1.2（MIT）在 UE 5.9 通过本地源码重编 + 两个 5.9 版本头补丁跑通，日志确认实际使用 `FSR Upscaling provider 4.1.2`；默认配置仍 OpenSR 预设 K + TSR 回退，`DefaultEngine.ini` / `DefaultGame.ini` / 玩法 / Area02 / `L_M5_DemoLevel_1021` 未改。
- **仲裁层**：`Private/CBJQUpscaleArbiter.h/.cpp`；`OnPostEngineInit` 先 `HoldAllBackendsDisabled()` 再注册 `FCBJQOpenSRSceneViewExtension`，并用 `FTSTicker::GetCoreTicker()` 排首帧 `ApplyOnFirstFrame`。可用性只按 CVar 探测（DLSS `r.NGX.DLSS.Enable`、FSR `r.FidelityFX.FSR.Enabled` 或 `FSR3.Enabled`、OpenSR `IsRuntimeAvailable()`），无厂商编译期依赖。`auto` 顺序 DLSS→FSR→OpenSR→TSR；显式请求不可用回退 TSR 并打 Warning；`CBJQOpenSRRuntime` 新增 `IsRuntimeAvailable()`。日志 `CBJQ_UPSCALER backend=... requested=... available_dlss=... available_fsr=... available_opensr=...`。
- **FSR 4.1.2 / UE 5.9**：官方 zip（2,705,716,304 B）只有 `FSR-530..580`，无 5.9；5.8 预编译 DLL 被 5.9 以 BuildId 不符拒绝。把 `FSR-580/FSR` 装到 `D:\Epic Games\UE_5.9\UE_5.9\Engine\Plugins\Marketplace\FSR`（仓库外），改 `EngineVersion=5.9.0`、`Installed=false`，临时目录联接 `CBJQ/Plugins/FSR` + 临时 uproject 启用 FSR，用 `Toolchains/run_ue_build_with_autosdk.ps1` 编译成功（`Result: Succeeded`）；随后删除联接、还原 uproject。兼容补丁只改引擎 Marketplace 副本：新增 `FSlateApplication_5_9_0.h` / `FRDGBuilder_5_9_0.h`（从 UE 5.9 头文件抽取类体 + MIT 头），版本上限守卫 5.9→5.10；`FRDGBuilder_5_9_0.h` 中把 UE 5.9 收紧为 protected/private 的 `FRDGPass` barrier 辅助与 `FRDGBuffer::PendingCommitSize` 访问改为空实现/关闭分支（FSR 不调用这些内联辅助）。`FSR.uplugin` 未进 Git，`CBJQ.uproject` 未启用 FSR，测试用 `-EnablePlugins=FSR` 进程级加载。
- **FSR 实机**：`run_preset_shots.ps1 -Upscaler fsr -EvidenceSubdir upscale_backends\fsr -ExtraArgs "-EnablePlugins=FSR" -TimeoutSec 200` → Realistic/Original 均 ok=True、exit0、wall 26.3/24.9s、swap failed=0；日志 `CBJQ_UPSCALER backend=fsr requested=fsr available_dlss=0 available_fsr=1 available_opensr=1`、`LogFSR: Successfully initialized FSR Upscaling provider using version '4.1.2'`、FSR FrameInterpolation 4.0.2、`Found a custom swapchain provider: 'FSRSwapchainProvider'`，无 `OpenSR context READY`。图 `Evidence/m6/upscale_backends/fsr/{realistic,original}.png`（1423×889）已目视确认正常。
- **对比 OpenSR**（`Pipeline/compare_upscaler_shots.py`，`fsr/compare_vs_opensr.json`，图 1423×889）：Realistic 全图 MAE 4.7559 / PSNR 31.14 dB，锐度 OpenSR 540.61 → FSR 394.34（0.729×）；Original MAE 4.0866 / PSNR 30.88 dB，锐度 474.81 → 328.85（0.693×）；亮度均值接近（R 111.33→114.79、O 95.52→95.36）。本轮 FSR 默认 QualityMode、未调 Sharpness，Laplacian 口径更柔，属观感待调项。
- **auto/回退/默认**：加载 FSR 时 `-Upscaler auto`（`auto_with_fsr/`）→ `backend=fsr requested=auto`，无告警；不加载 FSR 时 `-Upscaler fsr`（`fsr_fallback/`）→ `backend=tsr requested=fsr` + warning，无 FSR/OpenSR context；默认（`opensr/`）→ `backend=opensr`，仲裁日志在 `OpenSR context READY` 之前，无 FSR provider。
- **回归**：C++ `build_and_test_cpp.ps1 -ExpectedMinTests 21` 通过；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_ups -EvidenceSubdir area01_ups` → `gate_summary.json ok=True`：cook wall 25.1s assets=8673 errors=0 fallbackHits=0；standalone step wall 74.35s、report logical 600.33s、kills 77、waves 76、boss true/true、shots 4050、hits 655、materialSlots 638、fallback 0、visualChars 3；standalone 日志 `CBJQ_UPSCALER backend=opensr requested=opensr`、`OpenSR context READY preset=0`、无 FSR 加载；full audit ok=True：1493 actors / 1458 mesh / 1660 材质槽 / 43525 实例槽 / 523 unique / **fallback 0**；manifest 提交前 94,765 B / 153 tracked files。
- **边界/未做**：FSR 的 5.9 支持为本地补丁，非 AMD 官方支持范围；不提交 FSR 源码/二进制/zip（在 `Archive/` 与引擎 Marketplace，均仓库外/忽略）；DLSS 未安装未实测；仲裁为首帧一次性，运行中改 CVar 不保证完整热切换；未改 NR / MV 宿主路线。



## 18. 2026-12-27 M6 增量（方向 A：角色生命感 + 皮肤/布料 V2 细节 + HWRT 展示）

- **结论**：三槽主角加程序化呼吸/重心/头微动 + 眼睑骨随机眨眼（3–6s 间隔、90ms 闭眼、42°）；敌人保留 bob/sway/受击并补静止呼吸（盾牌精英更稳）；皮肤/头发/服装 V2 派生层（18 张新图、3 个 V2 母材质、29 个 MI 重父，可回滚 29/29）；HWRT 展示 10/10 稳定。未改默认灯光/ini/玩法/HUD/Area02/`L_M5_DemoLevel_1021`；未改原贴图/网格/骨架；大图/uasset/Evidence 资产不进 Git。
- **盘点**：`Evidence/m6/character_life/gap.md` + `probe_life.json`（181 AnimSequence；当前实际播放 `aim_stand` 1.9667s + face `a_stand01` 2.0s；另有未用 `base_idle01` 4.97–5.37s / `show_idle01` 6.73–7.47s）+ `probe_bones.json` / `probe_bones_names.json`：三槽 body 200/331/213 骨、face 各 44 骨（16 个 `upperLidMain*`/`lowerLidMain*` 等眼睑/眼/眉/颌/唇骨）；所有 Mesh `MorphTarget=[]`；敌人 mon005 66 / mon001 67 / boss002 87 骨，无动画资产。服装 11 MI 为原版 diffuse+normal + 常量 Roughness .52–.58，无独立鞋/手套/眉睫/口腔槽。
- **生命感实现**：`CBJQCharacterLife.h/.cpp` 纯数学 `EvaluateIdle`/`EvaluateBlink`/`BlinkInterval` + `ACBJQOperativeCharacter::UpdateCharacterLife`（`PostInitializeComponents` 加 Tick prerequisite，确保在骨骼评估后修改 read buffer；Body 改后 `UpdateChildTransforms(OnlyUpdateIfUsingSocket)` 带动脸/武器）；`r.CBJQ.CharacterIdle`/`r.CBJQ.CharacterBlink` 默认 1，`-CBJQCharacterIdle=0`/`-CBJQNoCharacterIdle`/`-CBJQCharacterBlink=0`/`-CBJQNoCharacterBlink`/`-CBJQCharacterIdleTime=<t>`/`-CBJQCharacterBlinkHold`；预设模式冻结相位（默认 t=0，全零）并各角色首次写 `CBJQ_CHARACTER_LIFE ... preset_frozen=1`，普通玩法写 `preset_frozen=0`。敌人 `CBJQEnemy.cpp` 加 `BreathPhase/IdleSwayPhase`（Ranged/Melee 幅度 0.70/0.95，ShieldElite 0.42/0.55 且更慢）。
- **证据**：`Evidence/m6/character_life/{idle,blink,hud}/`。idle t=0/1/3/6 team 4 张 `ok=True`、`CBJQ_CHARACTER_LIFE` 均 `idle=1 blink=1`，日志 `faceAttached=1/weaponAttached=1` 全槽；`idle_t0_1_3_6_sheet.jpg`。眨眼 3 槽 open/closed Realistic：`blink_slots_open_vs_closed.jpg`，眼 ROI MAE 1.83/2.61/1.82、max 202/197/185，目视上睑下落遮住部分虹膜，不缩放眼球。HUD：`hud/realtime_hud.png`（`-CBJQAuto -CBJQTimeScale=1`，OpenSR 默认）与 `hud/realistic_hud.png`（10×，运动模糊）；`CBJQ_M6_HUD_SHOT`。
- **材质 V2**：`Pipeline/ue/make_character_life_textures.py` 生成 18 张新派生图到 `derived_src/`（FaceDetail_d/OilMask_r/PoreFine_n/BodyPoreFine_n/HairFine_n/共享 ClothWeave_n/LeatherGrain_n/ClothRough_r；`_r`/`_d` 沿用 gamma 预编码，原贴图/旧 derived_src 未改）；`Pipeline/ue/character_life_materials.py` 导入并建 `M_Char_Skin_V2`（DetailAlb乘性叠加、OilMask rough 降至 0、OilSpecBoost、双尺度毛孔法线，保留 SP_Char_Skin）、`M_Char_Hair_V2`（第二层细发丝法线 + Fresnel 背光 0.06，保留 Anisotropy/Tangent）、`M_Char_Outfit_V2`（11 服装 MI：weave/leather grain 法线 + DetailRough 变化；金属槽仍非金属，只变粗糙度）；重父 29 MI、0 error；`before_mi_state.json` + `rollback_character_life.py` 实测回滚 29/29 → 重新应用 29/29。
- **V2 vs cc791e5 指标**（1600×900 HQ No-NR，10 对；`metrics_v2.json`、`before/after/compare/`）：全图 MAE Realistic 0.79–3.50 / PSNR 27.06–45.57，Original 1.79–4.98 / 27.11–40.26；脸 ROI MAE 2.43–4.44（R）/4.36–6.08（O），PSNR 26.20–33.08；ROI RGB 变化 Realistic ≤1.32/255、Original ≤1.59/255（均 ≤±2）；ROI 锐度 Realistic −1.7…−9.9%、Original +0.3…+2.4%；全图亮度 +0.03…+0.10。目视 `compare/*_1to1_before_vs_after.png`：发丝条纹/定向高光更清楚，服装近景细微织纹，脸部雀斑/油光克制；非全面锐化（Realistic 锐度略降属亮度分配）。
- **HWRT 展示**（`-Hq -Hwrt`，进程级 `r.RayTracing=True` + `r.SkinCache.CompileShaders=1`，`-Hq` 用 `-CBJQUpscaler=tsr` 保持 No-NR 软件基线；10 张 = 2 风格 × slot0/1/2/team/wide，`hwrt/`、`hwrt_metrics.json`、`compare/*_sw_vs_hwrt.jpg`）：10/10 ok、wall 40.9–41.8s、日志 `Ray tracing is enabled`、无黑屏/错误；vs 软件 Lumen MAE Realistic 3.66–6.43 / PSNR 25.1–32.3，Original 5.62–7.82 / 23.9–29.8；差异主要是玻璃反射/间接光细节。保持 opt-in，不改默认。
- **回归**：新增 C++ 测试 `CBJQ.M6.Character.IdlePose`（t=0 零位、三槽周期差、幅度上限、blink 3–6s/90ms/确定性）；`build_and_test_cpp.ps1 -ExpectedMinTests 22` 通过（22/22）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_life -EvidenceSubdir area01_life` ok=True：cook 20.2s assets=8673 errors=0 fallbackHits=0；standalone step 73.9s（logical 600.32s、kills 77、waves 76、boss true/true、shots 4049、hits 655、materialSlots 639、fallback 0、visualChars 3、audioEvents 4221、hudPaint 6635、vfx 24294）；full audit ok=True 1493 actors / 1458 mesh / 1660 槽 / 43525 实例槽 / 523 unique / **fallback 0**；默认日志 3 条 `CBJQ_CHARACTER_LIFE ... preset_frozen=0 idle=1 blink=1`、`CBJQ_M6_CLOSEUP` 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1。manifest 提交前 95,536 B / 156 tracked。
- **边界**：无 MorphTarget/BlendShape、无专用 blink/breath 动画、敌人无骨骼动画；无鞋/手套/眉睫/口腔槽；金属槽仅 roughness 变化；`BlinkHold` 仅证据；未做 >30fps 脸部连续闪烁；`DefaultEngine.ini`/`DefaultGame.ini`/玩法/HUD 逻辑/Area02/`L_M5_DemoLevel_1021` 未改。复跑命令见 `Evidence/m6/character_life/README.md` §5。

