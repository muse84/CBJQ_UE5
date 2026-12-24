# M5 — AREA01 10 分钟任务切片（Standalone 门禁）

## 结论

M5 最小可玩闭环已在 Standalone（`UnrealEditor-Cmd.exe -game`，非 PIE）跑通：AREA01 代表性切片、3 种敌人原型（远程/近战/护盾精英）、NavMesh 寻路、4 掩体、UMG HUD（`UUserWidget::NativePaint`，在场景/超分之后绘制）、4 条临时 WAV、两套灯光/材质地图预设，以及 600 秒逻辑时长的任务 + Boss 结算。连续 3 次真实地图 + 1 次 Original 预设 smoke 全部 `exit=0`，20/20 C++ 自动化测试通过。

## 代码与脚本改动

- `CBJQ/Source/CBJQ/CBJQMission.h`：纯规则 `FCBJQMissionRules`（600s、540s Boss、8s 波次、存活上限 6、失败终态），供 Automation 测试。
- `CBJQ/Source/CBJQ/CBJQEnemy.h/.cpp`：`ACBJQEnemy` 三种原型；护盾先吸收再扣血；`UNavigationSystemV1::FindPathSync` 寻路，无导航时仍可回退直走并记录 `navProjected/navPathQueries`；攻击前做遮挡 LOS 检查（掩体真实有效）。
- `CBJQ/Source/CBJQ/CBJQMissionGameMode.h/.cpp`：任务流程、波次、Boss、玩家扣血/自动换人、灯光预设切换、Standalone 自动游玩（`-CBJQAuto -CBJQTimeScale=10`）与 JSON 报告（`-CBJQReport=`）；事件触发临时音频。
- `CBJQ/Source/CBJQ/CBJQHUDWidget.h/.cpp`：UMG HUD（三槽 HP/NE/E 充能/Q CD、当前弹药、团队爆发能量、准星+命中反馈、任务计时/阶段/敌人数/Boss 血量/受伤、灯光预设标签）。
- `CBJQ/Source/CBJQ/CBJQOperativeCharacter.h/.cpp`：新增 `FireAtTargetForTest`（自动门禁用，真实弹药/射速/世界遮挡线检测）。
- `CBJQ/Source/CBJQ/CBJQTests.cpp`：新增 4 项 M5 测试（任务波次/Boss 门控、护盾伤害、原型差异、失败终态）。
- `Pipeline/ue/m5_build_assets.py`：导入临时 WAV；从项目内 Area01 副本地图裁剪 ISM 演员（只保留距出生点 1800–4200cm 的 29/501 个 ISM Actor 作背景环，清空 18m 战斗场地），添加地板、4 个 `CBJQCover` 掩体、PlayerStart、NavMeshBoundsVolume，覆盖 GameMode，保存两套地图。
- `Pipeline/run_standalone_m5.ps1`：Standalone 连续 N 次门禁，解析报告与日志失败关键字，写 `Evidence/m5/standalone/runs_summary.json`。
- `Pipeline/make_m5_audio.py`：生成 4 条临时占位 WAV（明确非原作音频）。

## 地图与资源

- 只读源 `G:\cbjq_recon\work\ue_area01\Area01\Content\Areas\Area01` 未修改；复制到 `CBJQ\Content\Areas\Area01`（328,685,770 字节，约 328.7MB）。
- `/Game/Maps/L_M5_Mission`（Realistic 材质/灯光）与 `/Game/Maps/L_M5_Mission_Original`（Original 材质/灯光）：保留 ISM 演员 **29 / 501**，删除 472 个（原 14,400 实例未整复制进任务地图），保留灯光/天空/雾/后处理/Girl 展示位；战斗场地 18m 清空并铺平地板，放 4 个掩体与 NavMeshBoundsVolume。
- 音频 `/Game/CBJQ/Audio/SFX_Fire|SFX_Hit|SFX_Skill|SFX_Voice`（SoundWave，4/4 导入）。
- 原灰盒训练场 `/Game/Maps/L_Dev_Lookdev` 未改，继续作回归图。

## 验收数据

C++ 测试：`Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 20` → **20 succeeded / 0 failed**（`Evidence\automation\index.json`）。

Standalone 门禁（1280×720，`-game -CBJQAuto -CBJQTimeScale=10`，逻辑时间 600s）：

| 运行 | 地图/预设 | exit | wall(s) | logical(s) | kills | Boss spawn/dead | shots/hits | nav projected/query | HUD paints | audio events | damage taken |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run1 | L_M5_Mission / REALISTIC | 0 | 70.4 | 600.30 | 77 | true/true | 4176/655 | 77/77 | 19035 | 4350 | 80 |
| run2 | L_M5_Mission / REALISTIC | 0 | 70.5 | 600.32 | 77 | true/true | 4176/655 | 77/77 | 19008 | 4350 | 78 |
| run3 | L_M5_Mission / REALISTIC | 0 | 70.4 | 600.23 | 77 | true/true | 4176/655 | 77/77 | 19024 | 4350 | 78 |
| original1 | L_M5_Mission_Original / ORIGINAL | 0 | 70.6 | 600.32 | 77 | true/true | 4177/655 | 77/77 | 18797 | 4351 | 78 |

3 次主门禁均 `cleared=true`、`failed=false`、`logFailures=[]`（无 Assertion/Fatal/appError）。汇总见 `Evidence/m5/standalone/runs_summary.json` 与 `original_smoke.json`；逐次报告/日志 `run1..3.report.json`、`run1..3.log`、`original1.*`；地图构建 `Evidence/m5/map_build.json`。

## 复跑

```powershell
& G:\CBJQ_UE5\Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 20
& G:\CBJQ_UE5\Pipeline\run_standalone_m5.ps1 -RunCount 3 -TimeScale 10 -LabelPrefix run -TimeoutSec 200
& G:\CBJQ_UE5\Pipeline\run_standalone_m5.ps1 -RunCount 1 -TimeScale 10 -Map /Game/Maps/L_M5_Mission_Original -Lighting 1 -LabelPrefix original -TimeoutSec 200
```

重建地图（需先跑 `python Pipeline\make_m5_audio.py` 生成 WAV）：

```powershell
$env:CBJQ_PY_REPORT='G:\CBJQ_UE5\Evidence\m5\map_build.json'
& 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'G:\CBJQ_UE5\CBJQ\CBJQ.uproject' -ExecCmds="py G:/CBJQ_UE5/Pipeline/ue/m5_build_assets.py" -unattended -nop4 -nosplash -DDC=NoZenLocalFallback
```

## 已知边界（M5 caveat）

- 10 分钟是**逻辑任务时间**：自动门禁以 `-CBJQTimeScale=10` 加速，墙钟约 70s/次，不是人工实时游玩 10–15 分钟；自动游玩由 C++ 固定策略驱动（选可见最近敌人、被掩体遮挡时侧移换位、切人/放 E/Q/换弹）。
- 敌人数值、武器/技能参数沿用 sandbox_placeholder 或 M3 真实参数；敌人血量/伤害/射速为原型占位，不是原作解包数值。
- 4 条 WAV 是脚本合成的临时占位音频，不是原作语音/音效。
- HUD 为 UMG `UUserWidget` 自绘（条/文字/准星/命中标记），没有角色头像贴图；键位 H 隐藏 UI 未接入 M5 HUD。
- 两套预设是两张独立地图 + 运行时灯光参数覆盖；未做单图实时切换材质实例集合。
- 完整 Cook 包尚未跑（`Cook 后材质 fallback=0` 留待 M6 CI）；当前 Standalone 走未 Cook 的工程内容，无缺失资产/材质加载错误日志。
- 屋顶黑色破面专项排查未在本轮完成（只保留 29 个 ISM 背景演员，需 M6 资产审计补）。
