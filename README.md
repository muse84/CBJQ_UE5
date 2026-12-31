# CBJQ_UE5 — 《尘白禁区》UE 5.9 离线复刻工程

单机离线复刻工程：用原版《尘白禁区（Snowbreak: Containment Zone）》导出的网格 / 骨架 / 动画 / 贴图 / 文本 / Lua / UMG 数据，在 **Unreal Engine 5.9** 里重建一个可玩的离线版（启动页 → 主界面 → Area01 任务 → 宿舍）。

> **注意**：本仓库只包含源码、配置、管线脚本、文档与少量截图。二进制资产（`.uasset/.umap` 贴图/动画/地图，以及原版 pak 解包数据）**不进 Git**，所以克隆下来不能直接编译运行 UE 工程。完整环境、路径与缺口见 [`LOCAL_ENV.md`](LOCAL_ENV.md)。

## 快速状态（2026-12-31，HEAD 见 git log）

| 项 | 状态 |
|---|---|
| 角色（UnitId） | 10 个：girl001 安卡希雅 / girl001a 辉夜 / girl001b 时之重奏 / girl002 里芙 / girl002a 狂猎 / girl002b 无限之视 / girl007 琴诺 / girl007a 悖谬 / girl020 卜卜-小天师 / girl020a 卜卜-灵鉴 |
| 时装（outfit） | 26 个（30 条 outfit 行） |
| C++ 单元测试 | 50/50（`ExpectedMinTests=50`） |
| 启动页（L_Login） | 26 个有 Spine 3.8 动画的原版版本（内嵌 spine-cpp 3.8 运行时），原版底图 + 原版 LOGO + 左渐变；点击 / Enter / Space 进入，←/→ 切版本；已去掉离线登录表单 |
| 主界面（L_Main） | v8：原版 `umg_main` 控件树布局（1920×1080 dump）、136 张原版 sprite、原版主界面背景、场景数据驱动 PPV/灯色（MainMap Entry_01/Entry_06 dump）、3D 看板角色全身入画；角色/时装面板、设置面板按原版 dump 重建 |
| 任务 Area01 | `L_M5_Mission` 可通关（auto 10× cleared、77 kills / 76 waves、fallback 0） |
| 技能动画 | 30/30 技能 AnimMontage（10 角色 × Normal/Burst/Support），多段复合 montage；技能 VFX 时间点随 montage 对齐；20 套时装无专属动作 → 自动回退时间轴 |
| 材质/渲染 | Eye V4（默认开）、R1-C 皮肤弱档（`r.CBJQ.PilotSkinC=1` 默认关）、R1-D 皮肤试点（`r.CBJQ.PilotSkinD` 默认关）；OpenSR 默认后端；FSR 可用但退出期偶发崩溃 |
| Blender 管线 | `D:\tools\blender-5.2.6` 无头导入 PSK/PSA + Cycles(HIP) 渲染，供展板/效果图/QA |
| 原版数据逆向 | CUE4Parse 探针（`Pipeline/v5_probe`）可 dump UMG 控件树、PaperSprite、材质实例 MI、地图 Actor/PPV/灯光、原版文本/Lua |

当前缺口与后续路线见 [`ROADMAP.md`](ROADMAP.md)；完整进展日志见 [`Evidence/m6/README.md`](Evidence/m6/README.md) 与 [`HANDOFF_NEXT_SESSION.md`](HANDOFF_NEXT_SESSION.md)。

## 仓库结构

```
CBJQ/                     UE 5.9 工程
  Source/CBJQ/            C++（GameMode / Widget / 技能动画 / 登录 Spine / 材质等）
  Config/                 ini 及配置 JSON（unit_skills.json 等）
  Content/CBJQ/Config/    角色/时装/技能等配置 JSON（uasset 不入库）
  Plugins/CBJQUpscale/    OpenSR 等上采样设置（源码）
Pipeline/                 导出 / 导入 / 构建 / gate / 统计脚本（Python、PowerShell）
  ue/                     UE 编辑器 Python：建关卡、导资产、建 montage
  blender/                Blender 无头渲染（PSK/PSA 导入 + Cycles）
  v5_probe/               CUE4Parse 逆向探针（dump UI/材质/地图）
Evidence/                 文档与（本地）证据：README 进展日志、asset_id_map 缺口清单、截图
  m6/README.md            253KB 总进展日志，按 §章节记录每个里程碑
  m6/asset_id_map/        原版资源 id 映射 + gaps.md 缺口表
Tools/                    辅助工具
HANDOFF_NEXT_SESSION.md   交接日志（最新状态 + 下一步，读顶部即可）
PLAN_BRIEF.md             给外部 AI 规划用的一页式简报（2026-12-30 状态）
ROADMAP.md                路线图与缺口总表
LOCAL_ENV.md              本机环境/路径/命令/未入库项
docs/screens/             关键截图与对比板（压缩 JPG）
docs/MASTER_PLAN_PART1.md / MASTER_PLAN_APPENDIX_L-AE.md  Master Plan 正文（1–474 行）+ 附录 L–AE
docs/opencode/             AGENTS.md、opencode.json（脱敏）
docs/sessions/             完整会话导出（worker / 总控）
docs/stats/                token 与耗时统计（md + sessions.csv）
docs/LOCAL_HARDWARE.md     开发机硬件配置
```

## 阅读顺序（给外部协作者 / AI）

1. 本 README + [`PLAN_BRIEF.md`](PLAN_BRIEF.md)（一页式现状与规则）
2. [`ROADMAP.md`](ROADMAP.md)（已完成 / 缺口 / 候选方向）
3. [`HANDOFF_NEXT_SESSION.md`](HANDOFF_NEXT_SESSION.md) 顶部 100 行（最新状态）
4. [`docs/MASTER_PLAN_APPENDIX_L-AE.md`](docs/MASTER_PLAN_APPENDIX_L-AE.md)（master plan 附录 L–AE：从时装导入到登录/主界面 v8 的全部里程碑记录）
5. [`docs/README.md`](docs/README.md)（资料索引：Master Plan 正文、AGENTS.md、OpenCode 配置、会话导出、token/耗时统计、硬件配置）
6. [`Evidence/m6/README.md`](Evidence/m6/README.md) 对应章节（§40–§45：技能动画、登录、主界面）
5. 要动代码：`CBJQ/Source/CBJQ/`，测试在 `CBJQTests.cpp`（`ExpectedMinTests=50`）
6. 要动资产/关卡：`Pipeline/ue/`、`Pipeline/v5_probe/`、`LOCAL_ENV.md`

## 构建与验证（需本机环境，见 LOCAL_ENV.md）

```powershell
# C++ 构建 + 自动化测试（50 项）
powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50

# Gate（UE -game 自动化）
powershell -NoProfile -File Pipeline\run_login_gate.ps1
powershell -NoProfile -File Pipeline\run_main_gate.ps1
powershell -NoProfile -File Pipeline\run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_skills -EvidenceSubdir area01_skills
```

手动运行游戏（不打包 exe，用编辑器 `-game` 模式）：

```powershell
& 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'G:\CBJQ_UE5\CBJQ\CBJQ.uproject' -game -windowed -ResX=1600 -ResY=900 -p4 -nosplash -DDC=NoZenLocalFallback
```

- 启动页：点击 / Enter / Space 进入；←/→ 切 26 个原版动态版本；Esc 退出。
- 主界面：点「作战」进任务；←/→ 切角色，↑/↓ 切时装，B 切背景，Esc 设置。
- 已知：退出期偶发 `EXCEPTION_ACCESS_VIOLATION 0x3d8`（exit 777004，FSR 相关，默认后端 OpenSR 不受影响）。

## 约定（贡献 / 派单硬规则）

- **术语**：角色 = UnitId（10 个），时装 = outfit（26 套）；不写「皮肤/变体/换肤」指代时装。
- 不改玩法数值（伤害/CD/消耗/技能真值）、不改默认灯光预设、不改默认 `ini`（OpenSR/FSR 不动）。
- 不碰 `area02` 与 `L_M5_DemoLevel_1021`；`G:\cbjq_recon` 与 `D:\cbjq` 只读。
- `.uasset/.umap/大图/probe dump` 不入 Git；`Evidence/` 只保留文档与少量小图。
- 任务流程：先读盘 → 3–6 步计划 → 实现 → 测试/gate → 更新 README+HANDOFF+plan → commit。
- 需要多轮看图的视觉/UI/动画/场景类任务，派单时带「完成后通知总控审图」的触发条款（见 `AGENTS.md` 约定）。

## 截图

见 [`docs/screens/`](docs/screens/)：启动页、主界面 v8、角色面板、技能总览、技能 C 档改动前后对比、UV 切图对比、皮肤试点对比等。
