# Master Plan 正文与附录 A–K（原始文件第 1–474 行）

> 从本地 `C:\Users\曹力文\.opencode\plan\2026-12-24-cbjq-ue5-master-plan.md` 原样摘录第 1–474 行（截至附录 K 末尾；附录 L–AE 见 `docs/MASTER_PLAN_APPENDIX_L-AE.md`）。正文未改动，仅做了密钥模式扫描/脱敏。

# 《尘白禁区》UE5 重建：两条对话盘点 + 现有资源 + 统一执行计划

日期：2026-12-24  
状态（2026-12-24）：**M0–M4 部分完成**（Git `5fc54d4` → `05f9c5c` → `7c29982` → `ac9ba83` → `9c184db` → `532efed` → `e1305f9`），M5 待开始。M4 已通过 OpenSR K 1280×720 实机对照、确定性中性站姿/正脸 closeup、1280/2560 截图对照与独立 PIE 新窗口 live 性能（输出 1554×874，K 623 非零样本 mean 0.9176 ms/P50 1.0052/P95 1.1404/max 1.5814 ms）；真实 1440p 实时性能受 150% DPI/桌面窗口 client 最大 1554×874 限制未测、待续。本文件是交接总览；细节以 `G:\CBJQ_UE5\HANDOFF_NEXT_SESSION.md` 与归档旧详细计划为准。

> 2026-12-24 清理：活动目录只保留本计划；旧详细计划移入 `archive\`；旧探针脚本已归入 `G:\CBJQ_UE5\Archive\obsolete_20261224\scripts\`；清掉 VS 安装缓存、OpenSR 原始帧、旧重复导出、坏脸资产等共约 **4.34 GiB**（G 盘可用 69.95 → 74.29 GiB）。

---

## 一、两条对话到底做了什么

### A. DSH 线（12/15 – 12/23，解包 → 单角色 → 材质 → 宿舍）

会话链：`session-7d707cbe`（12/15，本地单机资源）→ `adee8d86` → `45aa3fcc`（girl001 切片、UE AREA01 材质试验）→ `606b4571` → `86130d15`（12/23，安卡宿舍解包/家具/UE5 问答）。

已产出：

- 综合资源索引：`G:\cbjq_recon\ue5_rebuild_resource_pack`（4554 份 PAK Settings 文本、5008 份解密 Lua、59 份原生 INI、4579 份 Miku 服务端 JSON 参考、Preload 依赖清单；SQLite 索引包括 config_index 415,853 行、asset_path_index、preload_index、server_reference_index）。
- 安卡资源包：`G:\cbjq_recon\anka_pack`（glTF/PSA/贴图/语音/材质参数）与 `work/ue_area01`（AREA01 约 501 网格、14,400 实例、954 贴图；材质重建试验）。
- **可直接复用的安卡 UE 资产**：`G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001`，282 个 `.uasset` / 334.47 MB：
  - `Library/girl001_anim_library/.../Girl001AnimLibrary` + `_Skeleton` + 111 条动作；
  - `Upgrade/Face/girl001_face01_skm/.../Girl001FaceUpgrade` + `Girl001FaceUpgrade_Skeleton`（44 骨）+ 19 条原生脸动画 `FA_*`（含 `FA_show_idle01`）；
  - 皮肤 `M_GirlLookdevSkin` + 身体 8 槽 `MI_UpgradePBR_*` + 脸 4 槽 `MI_UpgradeFace_*`；
  - 头部挂接参考脚本 `Area01/Tools/ue_add_girl_showcase.py`（身体与脸都是 SkeletalMeshActor；脸 attach 到 `Bip001-Head`；girl001 参考姿势 `REST_Q_CONJ=(0.530714775365583, -0.46710620082509924, 0.4662691934821965, -0.5317392815740274)`）。
- 宿舍专题：安卡宿舍解包图集、Wiki 家具核查、16 个家具蓝图三维总览、13 套家具实景 WebGL 查看器（`dorm_pack` 与 `docs/dorm_*`）。
- 战斗/本地端报告：`work/combat_config_probe/REPORT.md`（SkillInfo sample3 6787 行、BulletInfo sample4 1018 行）、`local_configs_probe`、`local_server_review`（109 条 CallGSApi，SourceLink commit `e2943c...`）。

DSH 没做的：没有 C++ 编译链，没有三人轮换代码，没有 OpenSR 集成；旧 AREA01 工程只作参考。

### B. OpenCode 线（12/23 16:41 – 12/24 11:44，`ses_d5df02b8`，标题「dsh复刻尘白任务」）

- 前段按用户要求审查 DSH 的工具/流程并修复，整理本地端配置与小游戏资源。
- 12/24 进 Plan 模式，确定四条主线：① 3 人轮换必须底层实现；② 以和谐后官方基础资源为基线（排除 10 个反和谐 mods，按 ResourceAmend 语义）；③ 自研 UE 超分，OpenSR 为主、TSR 兜底、LMxxf NR 后续实验；④ 先放 G 盘，新硬盘到后迁移。
- build 阶段完成：
  - 删除 `G:\strata-models\q4` 的 Qwen4 三个权重（约 23.38 GB），建立 `G:\CBJQ_UE5`；
  - 便携 MSVC 工具链：`Toolchains\AutoSDK`（MSVC 14.44.35207 + Win SDK 10.0.26100.0；`UE_SDKS_ROOT` 机制；由 `Pipeline\setup_portable_autosdk.py` 用微软官方 VSIX/MSI payload 离线拼装，不写注册表）；`Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 16` 16/16 通过；
  - C++ 三人轮换核心与技能规则：`CBJQTypes`、`CBJQTeamCore`、`UCBJQTeamSubsystem`、`ACBJQOperativeCharacter`、`CBJQPythonBridge`、`CBJQTests`；技能/键位数据 `CBJQ/Content/CBJQ/Config/three_operator_skills.json`、`CBJQ/Config/DefaultInput.ini`；PIE 数值验证通过（初始三人默认 girl001/girl002/girl007；安卡 E 1001101 扣 4 常规能量、Q 1001301 扣 100 爆发能量、切人后各槽保持）；
  - C++ 模块及 `CBJQUpscale` 插件可编译链接；7 个母材质（Skin/Character/Hair/Eye/FaceDecal/WorldOpaque/WorldMasked）编译 0 错 0 fallback；
  - 材质参数导出管线 `Tools/MaterialPipeline`（安卡 312 MI、三人队 59 MI、武器 2 MI）与贴图导出 `Tools/TextureExporter`；
  - 和谐基线：`Pipeline/harmonize_baseline.py`，21/21 测试通过；结论是安卡基础皮肤 0 条改造记录，不需换装；
  - OpenSR：独立 D3D12 探针实测（K/L/M 档均跑通，K 720p→1080p P50≈0.856 ms；L≈3.01 ms；M≈2.18 ms），`CBJQUpscale` 插件已编译并加载 OpenSR 0.1.4 runtime，默认 `bEnableOpenSR=false`；
  - 三人候选筛选报告 `Generated/team_selection`；三人身体/武器已导入。
- 踩的坑（详见 HANDOFF 第 4 节）：VS BuildTools 因 UAC 未确认 + 压缩丢记录重复下载两次、VC Redist 卡死导致 Temp 暴涨；`Operators/*_Face` 全为 0-bounds 坏脸；旧的 `pie_team3_visual_verify.py` 改乱弃用；`pie_team3_scene_capture_verify.py` 数值断言可用但脸仍坏；Git 大量变更未提交；OpenSR 仅有离线探针数据，游戏内未验收。
- 与 DSH 的重叠：重复做了部分安卡导入/武器/材质探查；但 C++ 核心、便携工具链、OpenSR、基线工具是新增。**下一步不要再导出安卡**，直接用 DSH 的 Girl001。

---

## 二、现有资源清单与状态

| 类别 | 位置 | 状态 |
|---|---|---|
| 只读原游戏 | `D:\cbjq` | 不改；含 Paks、MikuSB、`_umodel_probe_paks` |
| 只读综合资料包 | `G:\cbjq_recon\ue5_rebuild_resource_pack` | 封存、SHA 校验，只读 |
| 安卡源码/资源 | `G:\cbjq_recon\anka_pack`、`work\ue_area01\Area01`、`work\girl001_*` | 只读参考；Girl001 资产可直接复制 |
| 宿舍专题 | `G:\cbjq_recon\dorm_pack`、`docs\dorm_*` | 已完成（非当前主线） |
| 旧 AREA01 工程 | `G:\cbjq_recon\work\ue_area01\Area01` | 只作参考，不直接当新工程 |
| 全部 JSON/INI/索引 | `G:\cbjq_recon\ue5_rebuild_resource_pack\indexes\*.sqlite`、`tools/query_pack.py` | 可查询 |
| 战斗/本地服配置 | `work\combat_config_probe`、`local_configs_probe`、`local_server_review` | 报告齐全，参数仍需按字段核实 |
| UE 工程 | `G:\CBJQ_UE5\CBJQ\CBJQ.uproject`（UE 5.9.0） | 可编译；`Girl001`（282 资产）与 `Operators` 三人身体/新脸已就位 |
| C++ 源码 | `G:\CBJQ_UE5\CBJQ\Source\CBJQ\*` | 16/16 测试通过（2026-12-24）；`UCBJQTeamSubsystem` 已接每槽视觉 Rig 绑定/显隐 |
| 插件 | `G:\CBJQ_UE5\CBJQ\Plugins\CBJQUpscale` | 已编译加载，默认关闭 |
| 母材质 | `G:\CBJQ_UE5\CBJQ\Content\CBJQ\Generated\Materials\*` | 7 个，0 错 0 fallback |
| 材质/贴图管线 | `G:\CBJQ_UE5\Tools\MaterialPipeline`、`TextureExporter` | 已产出 `Generated/materials*`、`Generated/material_textures` |
| 便携工具链 | `G:\CBJQ_UE5\Toolchains\AutoSDK` | 已就绪，无需再装 MSVC |
| OpenSR 测试台 | `G:\CBJQ_UE5\Tools\OpenSRProbe`、`ReferenceCache\opensr` | DLL 310.8.0.0 验证通过；插件 runtime 已加载 |
| 基线工具 | `G:\CBJQ_UE5\Pipeline\harmonize_baseline.py`、`Generated\baseline` | 21/21 通过；10 个 mod 全部排除 |
| 自动验收证据 | `G:\CBJQ_UE5\Evidence\automation\index.json`、`Evidence\opensr\report.json`、`Evidence\baseline` | 16 成功 / 0 失败 |
| 候选队友 | `G:\CBJQ_UE5\Generated\team_selection` | girl002（86 分）、girl007（85.58 分） |
| Git | `G:\CBJQ_UE5\.git` | `de541e9` → `5fc54d4`(M0) → `05f9c5c`(M1) → `7c29982`(M2)；工作区干净 |
| 坏资产/旧脸 | `Operators\*\Meshes\*_Face` | 已替换：girl002/girl007 新脸 bounds 9.02/9.21 cm；旧 0-bounds 脸和 `_FaceDiag` 已清 |
| 弃用脚本 | `Pipeline\ue\pie_team3_visual_verify.py` | 已改乱，不用 |

### 今日（本次盘点）已核对的客观事实

- 关键路径存在：HANDOFF、CBJQ.uproject、TeamSubsystem、CBJQUpscale、AutoSDK、OpenSR 探针、baseline、team_selection、`G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001`、`ue_add_girl_showcase.py`、两份资料包。
- `G:\CBJQ_UE5\CBJQ\Content` 下尚 **没有** `Girl001` 目录（复制动作还没发生）。
- 磁盘：G 盘可用约 **69.95 GiB**，C 盘可用约 **14.72 GiB**（C 盘偏紧）。
- Git 工作区不干净：5 个修改（uproject、DefaultInput.ini、Build.cs、material_builder.py、ue_stage0_bootstrap.py）+ 31 个未跟踪（源码/插件/配置/脚本）。

---

## 三、不变的红线

1. `D:\cbjq` 原游戏与 `G:\cbjq_recon\ue5_rebuild_resource_pack` 只读，不写入、不改名、不删。
2. 不再重新导出安卡整套资产；只用 DSH 的 `Girl001`。
3. 坏脸禁止混入：任何 `*_Face` 导入后必须断言 bounds 非零（> 5 cm）。
4. 不做静默 fallback：母材质/材质实例/插件加载失败要报错。
5. 危险动作前确认：无 `UnrealEditor` 进程；不 `git push`；清理文件先确认路径。
6. 大二进制/Generated/DDC 不进 Git；Git 只提交源码、配置、脚本、文档。
7. 不猜游戏参数：查不到出处就标 `Inferred/Placeholder`，并在验收前攻坚。

---

## 四、统一执行计划

### M0 — 收尾与快照（0.5 天，最先做）— **已完成（`5fc54d4`）**

1. 确认 `UnrealEditor` 未运行；清理/保留 VS 安装器残留缓存由用户确认后处理（只清 `ReferenceCache\vs_buildtools`、`ReferenceCache\vs` 等冗余安装器，不动有效 payload；预计可释放少量空间，但先看目录大小）。
2. 在 `G:\CBJQ_UE5` 做一次**选择性** Git 提交：`CBJQ/Source`、`CBJQ/Config`、`CBJQ/Plugins`、`CBJQ/CBJQ.uproject`、`Pipeline`、`Tools`、`HANDOFF_NEXT_SESSION.md`、本计划（如果复制进仓库）；排除 `Generated/`、`Evidence/`、`Binaries/`、`Intermediate/`、`Saved/`、`DDC/`、`Content` 的大二进制和 zip。
3. 生成一份 `build_manifest.json` 记录基线哈希、工具版本、当前 commit。

**验收**：`git status` 干净或只剩明确排除项；manifest 可复现；HANDOFF 与本计划都在。

### M1 — 接入 DSH 安卡资产 + 真脸基准图（1–2 天）— **已完成（`05f9c5c`）**

1. 复制 `G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001` → `G:\CBJQ_UE5\CBJQ\Content\Girl001`（只复制，不改源；虚拟路径 `/Game/Girl001/...`）。
2. 写独立验证脚本（例如 `Pipeline\ue\verify_girl001_assets.py`），通过 `Pipeline\run_ue.ps1 -PythonScript ...` 运行，报告落 `Evidence\girl001_reuse\report.json`，检查：
   - `Girl001AnimLibrary`、`Girl001AnimLibrary_Skeleton`、`Girl001FaceUpgrade`、`Girl001FaceUpgrade_Skeleton`、`M_GirlLookdevSkin`、8 个 `MI_UpgradePBR_*`、4 个 `MI_UpgradeFace_*` 均能加载；
   - 脸 `get_bounds().box_extent` 非零（几厘米到十几厘米）；
   - 19 条 `FA_*` 动画 skeleton 指向 `Girl001FaceUpgrade_Skeleton`，`play_length > 0`；
   - AssetRegistry 依赖中无 `/Game/` 外部缺失包。
3. 照 `ue_add_girl_showcase.py` 写干净展示脚本（不复用改乱的旧脚本），重点：SceneCapture2D + `PRM_UseShowOnlyList` 白名单、`M_GirlLookdevSkin`、`REST_Q_CONJ`、身体 yaw 面向玩家、脸 attach 到 `Bip001-Head`、先 `ui_sayhello01` + `FA_show_idle01`。
4. 产出安卡正脸特写 + 基准阵容图到 `Evidence\girl001_reuse\shots\`，**必须用 read 工具真看图**确认皮肤/眼睛/头发/五官/朝向正常；给出 `meanChroma` 等像素检查数据但不只看 `ok:true`。

**验收**：资产加载全绿、脸 bounds 非零、真图确认无灰/无错位/无翻转/皮肤材质正确。

### M2 — 三人视觉 Rig 接入 `UCBJQTeamSubsystem`（2–4 天）— **已完成（`7c29982`）**

> 完成记录：girl002/girl007 脸用 UModel `.gltf` 重导并绑定 `MI_*`（23 个旧 MI 重挂 DSH 母材质）；44 骨 PSA 动画重导；三人各自从参考姿势 Head 四元数求共轭挂接；每 tick 同步身体/脸动画位置；`bind_slot_visual_rig` + 显隐；PIE 资源/技能/切人断言与四张截图真图确认；证据 `Evidence\team3_rig\README.md`。武器尚未接入。

1. 定型每槽 Rig：主身体 SkeletalMeshActor / `ACBJQOperativeCharacter`（隐藏原 Mesh 或直接承载移动）+ 脸 Actor；在 C++ 或 Python 桥中把脸原生 attach 到对应骨架的 `Bip001-Head`；身体/脸用同一时间轴驱动，避免两套长度不同的 SingleNode 各播各的。
2. girl002 / girl007 脸重导（不要用当前 0-bounds 的 `Operators/*_Face`）：
   - 路线 A（优先）：UModel 导 `.gltf`（targets=0）+ `.psa` 基础面部动作；参考 `ue_import_face_anims.py`，30 fps，Y 轴取负修正；
   - 路线 B：改 CharacterExporter 关闭 morph targets 重导，导入后立即断言 bounds 非零；
   - 每个角色从自身参考姿势的 Head 四元数求共轭，**不得硬套 girl001 常数**。
3. 身体/武器：girl001 直接用 DSH 库；girl002/007 用已导入的 `/Game/CBJQ/Operators` 身体与已导武器映射（girl001→wp04a，girl002/007→wp01a）。
4. 接切换：`Switch_F/B/C` 或 1/2/3 控制槽位；切走时保留状态、切回恢复；`UCBJQTeamSubsystem` 原 16 项 C++ 测试继续全过。
5. PIE 截图脚本改干净版：预热 ≥0.4 秒再 `play_animation`，开启 `visibility_based_anim_tick_option` 或让相机朝向目标；SceneCapture 白名单只放角色/武器/灯/大气/PP/地板，排除 MatineeCam 预览球；截图带 `.png` 扩展名。

**验收**：三人真实五官、贴地、朝向一致、武器在手；切 1/2/3 后身体/脸/控制权/状态全部跟随；切走再切回能量/CD 不变；C++ 16 项测试和 PIE 断言全过；三套截图真图检查通过。

### M3 — 技能时间轴 + 最小战斗闭环（约 1 周）— 已完成（`ac9ba83`）

1. 用 `SkillInfo`/已导出参数为安卡 E 1001101、Q 1001301、支援 1001401 与 girl002/007 技能建 DataAsset/映射；E/Q Montage 用真实 Montage 路径，接入 `CastSuccess`/`MarkedRunning` 已有逻辑；未解字段（如 `Trap.LifeTime`、`FireSpeed`、`ReloadTime`、闪避无敌帧）逐项查表/实测并标来源，查不到的标 Placeholder，不用整段 `AM_girl001_base_special` 时长当无敌帧。
2. 原键位：WASD、Space 闪避、LeftCtrl 跳跃、LeftShift 冲刺、R 换弹、E 常规、Q 爆发、1/2/3 切人、Z/X/C 后台技能、T 掩体、F 交互、H 隐藏 UI；支援键按原表（PC 键位为 None 的不硬编）。
3. 3D 射击最小闭环：弹道/射线、弹匣、换弹、射速、后坐/散布（查 `CV_ScatterAdd`、`DT_WeaponRecoilConfig`）；最小掩体系统（T 贴靠、蹲伏/探头）。
4. 子弹/陷阱归属快照保持，切人不改施法者参数（C++ 已有基础，接真实武器/技能验证）。

**验收**：灰盒训练场 3–4 个掩体与多距离靶；连续 15 分钟 3 人轮换自动/手动跑，无技能卡 CD、无负能量、无状态丢失、无残留投射物、无归属错。

> **M3 完成（`ac9ba83`）**：新增 `weapon_stats.json`、技能时间轴、掩体 T、训练靶与训练场脚本，C++ 16 项测试通过；30s smoke 与 900 世界秒自动 soak（`slomo 10`）通过：1484 发、892 命中、449 次切换、166 次时间轴起止、108 次 Marked 清理、0 负能量、0 弹药越界、0 归属错。证据 `Evidence\training_ground\README.md`。注意：加速逻辑时间非人工实时 15 分钟；真实 UE AnimMontage 资产未导，技能/武器仍有 Placeholder 字段。

### M4 — OpenSR 实机接入与性能门禁（约 1 周）— 部分完成（`9c184db` + `532efed` + `e1305f9`；live 1554×874，1440p 实时受 DPI/窗口限制）

1. 启用 `r.CBJQ.OpenSR.Enabled 1`（默认仍 `false`）；固定相机序列与动画序列，做 TSR vs OpenSR K 档对照。
2. 校对 MV 符号/缩放、jitter、pre-exposure、透明头发与半透明特效（如鬼影/闪烁调 `r.CBJQ.OpenSR.MvFlipX/Y`、MV scale），切人/瞬移触发 reset。
3. 记录 `OsrInfo.gpu_ms` 与整帧 GPU 时间：1440p Quality 目标超分 <1.5 ms、平均 90 FPS / 1% Low ≥60（RX 9070 XT 16GB 实机为准，未验证前只作目标）；OpenSR 异常时明确报警切回 TSR。
4. 截图/录屏对比：静止细节、快速转身、侧移头发、连续切人、爆发特效；保存 PNG 矩阵与短视频。
5. LMxxf NR 仅做离线/开关实验，不进主线；商用边界继续保留（OpenSR GPL-3.0-or-later，NVIDIA 权重 DLL 不随包分发）。

**验收**：TSR 兜底可回退；OpenSR 实机连续运行无崩溃/黑屏/花屏；固定序列对照图与性能表落盘（非仅探针数据）。

> **M4 当前记录（`9c184db`）**：OpenSR 0.1.4 实机接入通过（LoadingPhase=PostConfigInit、velocity UNORM→RG16F decode shader、RDG SRVCompute、RHI 执行期 EnqueueLambda 延迟 `RHIFlushResourceBarriers`/`EvaluateOnCommandList`）；TSR baseline 与 OpenSR K 1280×720 PIE 固定序列通过（各 6 张对照图，无 Assertion/OpenSR failure；`Evidence\m4_opensr\README.md`）。实测超分 GPU 非零帧 587 样本（653x367→978x550 组）：mean 0.3552 ms / P50 0.3332 ms / P95 0.4348 ms / max 1.0547 ms。**待续**：1440p/性能门禁（整帧 FPS、1% Low、OpenSR <1.5ms 目标）、确定性动画/正脸 closeup、录屏矩阵、CSV 多视口混采清理；默认 `bEnableOpenSR=false`、TSR 回退保留。

> **M4 补完更新（`532efed`）**：所有场景 Rig 已改中性站姿并冻结动画（girl001/002/007 `ui_stand01` + 相应脸 `stand`；`set_play_rate(0)`+`set_position(0.2)`），closeup 相机已改拍正脸并真看图确认。1280/2560 固定序列均通过；2560 六对 `analysis_2560_screens.json`：MAE 0.861–1.646、PSNR 36.07–40.13、gt32≤0.23%、`identical=false`（`tsr`/`opensr` 为 2560 证据，`tsr_1280x720`/`opensr_1280x720` 为 1280 备份）。**真实 2560×1440 实时性能尚未测得**：PIE 实时视口恒为 653x367→978x550；尝试 `r.SetRes`、`LastExecutedPlayModeType=PlayMode_InEditorFloating`、`NewWindowWidth/Height=2560×1440` 与 1707×960 均未改变视口；CSV 的 `1707x961->2560x1440` 仅 24 帧且 `gpu_ms_last=0`（HighResShot 临时上下文），非零样本仅 978x550 组（1280 run 587 非零 mean0.3552/P50 0.3332/P95 0.4348/max1.0547；2560 run 627 非零 mean0.3587/P50 0.3381/P95 0.4226/max1.0734）。1440p 实时性能/90FPS/1%Low 与录屏矩阵仍待 `-game`/New Editor Window UI 路径补测。

> **M4 新窗口补完（`e1305f9`）**：`CBJQPythonBridge::EditorRequestPlayInNewWindow(Width,Height)`（editor-only，`CBJQ.Build.cs` Editor 加 `UnrealEd`）：CDO 设 `LastExecutedPlayModeType=PlayMode_InEditorFloating`、`NewWindowWidth/Height`、SaveConfig；`FRequestPlaySessionParams{WorldType=PlayInEditor, EditorPlaySettings=Settings}` 不设 `DestinationSlateViewport`，调 `GUnrealEd->RequestPlaySession`（绕开 `EditorRequestBeginPlayWithSettings` 无条件设 ActiveLevelViewport 的坑）。`m4_opensr_verify.py` `request_pie()` 优先调用该 helper，独立 PIE 新窗口真正打开：live 视口输出 `1037x583→1554x874`（K, 66.67%），OpenSR live CSV 699 行，live 组 672 行/623 非零：mean **0.9176 ms** / P50 **1.0052** / P95 **1.1404** / max **1.5814 ms**，eval_rc 全 0、`logFailures=[]`；另一轮 619 非零 mean .8922/P50 .9760/P95 1.1503/max 1.9377。请求 2560×1440、补偿 4216×2372（1.647×）、`-nohighdpi`+comp1.0 均仍被桌面 1707×960 逻辑@150% DPI（物理 2560×1440）钳到 client 1554×874；HighResShot 2560 临时上下文 24 帧全 0。真实 live 2560×1440/90FPS/1%Low 与录屏矩阵仍受环境阻塞未测。最新 2560 六对（`analysis_2560_screens.json`，全 2560×1440，identical=false）：lineup MAE1.653/PSNR37.437/gt8 2.90%/gt32 0.12%；closeup 0.918/40.256/1.12%/0.09%；pan 1.769/35.585/3.98%/0.27%；switch0 1.250/38.719/1.99%/0.10%；switch1 1.323/38.989/2.18%/0.05%；switch2 1.340/38.264/2.52%/0.10%。默认 `bEnableOpenSR=false` + TSR 回退保留；1280 备份 `tsr_1280x720/`/`opensr_1280x720/`，2560 canonical `tsr/`/`opensr/`；证据汇总 `Evidence\m4_opensr\README.md`。

### M5 — AREA01 10–15 分钟任务切片（2–3 周）

1. 按任务路线和 GirlRush 的 AREA01 子关卡清单选代表性区域，不整复制 14,400 实例；用地图配置查 `MapPath/GameMode/LuaClass`。
2. 碰撞分类（墙/地/掩体 BlockAll；小装饰 NoCollision；负缩放单独记录）；分块 NavMesh + 寻路检查；屋顶黑色破面按 Nanite/法线切线/背面/UV/负缩放专项排查。
3. 2–3 个敌人原型（远程步兵、近战压迫、护盾精英），行为树/StateTree；1 个精英压力点 + 1 个 Boss 结算。
4. UMG HUD：三队员头像/生命/冷却/切人状态、弹药、耐力、常规能量、团队爆发能量、E/Q 技能充能与 CD、准星命中反馈；全部超分之后绘制。
5. 音频 WAV（武器/受击/技能/语音）可先挂临时；视频 CG/Spine 不验收。

**验收**：Standalone 连续 3 次 10–15 分钟通关无阻断错误；无穿墙/卡死/任务卡流程；Cook 后材质 fallback=0。

> **M5 当前记录（最小闭环完成，待提交）**：C++ 新增 `CBJQEnemy`（远程/近战/护盾精英，护盾先吸收、NavMesh 寻路、掩体 LOS）、`CBJQMissionGameMode`（600s 逻辑时长、8s 波次/上限 6、540s Boss 精英、`-CBJQAuto -CBJQTimeScale=10` 自动门禁 + JSON 报告）、`CBJQHUDWidget`（UMG NativePaint 超分后绘制）、`CBJQMission.h` 纯规则与 4 项 M5 测试；`Pipeline/ue/m5_build_assets.py` 从只读源复制 Area01 到工程内，裁剪 `/Game/Maps/L_M5_Mission` 与 `_Original`（仅保留 29/501 ISM Actor 背景环、18m 空战场、地板、4 掩体、PlayerStart、NavMeshBoundsVolume），4 条临时 WAV 导入 `/Game/CBJQ/Audio`。`Pipeline/run_standalone_m5.ps1` 跑 3 次 Realistic + 1 次 Original：全部 exit0、`cleared=true`、600.2–600.3 逻辑秒、77 kills、Boss dead、4176–4177 shots/655 hits、Nav 77/77、HUD paint ~19000、audio ~4350、`logFailures=[]`；C++ 测试 20/20。证据 `Evidence\m5\README.md`。**未完成/边界**：10 分钟为 10× 加速逻辑时间（墙钟约 70s/次）；敌人数值/音频为占位；HUD 无头像；两套预设为两张独立地图；完整 Cook fallback=0 与屋顶黑色破面专项、真实实时 10–15 分钟人工/录屏留 M6。

### M6 — 打磨、自动验收与迁移（约 1 周）

1. CI 自动验收：资产数量与引用完整、材质 fallback=0、截图亮度/色度检查、骨骼/脸/武器距离、三人资源守恒、任务流程、Standalone 退出码。
2. 性能与稳定性复测（P50/P95/P99、显存、shader 编译卡顿）；两套灯光/材质预设（OriginalHarmonized / ExtremeReconstruct）固定角度图。
3. 新硬盘到后按原计划迁移（G→新盘），迁移前确认进程退出、目标路径为空、只读资料不动；迁移脚本/清单可重放。
4. 明确分支：A 高还原复刻；B 自持资源商业版（换自持 FSR/自有模型，清 OpenSR GPL 与 NVIDIA 权重依赖）。

**验收**：`build_manifest.json` 完整；新盘重建一次通过；交付清单（工程、脚本、报告、截图、许可证边界）齐全。

> **M6 当前记录（起步，2026-12-24）**：`Pipeline/run_cook_m6.ps1` 按地图 Cook 3 张图（`L_M5_Mission`、`L_M5_Mission_Original`、`L_Dev_Lookdev`，`-SkipZenStore`），`DefaultGame.ini` 增加 `DirectoriesToAlwaysCook=/Game/CBJQ/Audio` 以收集 4 条动态加载 WAV；结果 645 资产/657 文件、日志 804 packages、0 error、0 fallback 命中。修复 `CBJQMissionGameMode.h` 的 `Sounds` TMap 缺 `UPROPERTY()` 导致约 60s GC 后 `PlaySound2D` 悬空崩溃（首次实时 73s 复现）；修复掩体 4 个、隐藏 `SafetyFloor` 与 `L_Dev_Lookdev` 地板 `WorldGridMaterial`（复用 `M_CBJQ_WorldOpaque`），每次重建各修 1 个隐藏/开发地板槽。`Pipeline/run_standalone_m6.ps1 -UseCookedContent -TimeScale 1` 实时 10 分钟 **3 次**（`realtime/` + `realtime_batch2/`）：均 exit0、墙钟 615.4/621.6/615.4s、逻辑 604.22/604.31/604.21s、`cleared=true`、Boss 540s 生成并击杀、77 kills/76 waves、4219 shots/655 hits、Nav 77/77（fallback 0）、HUD paint 204468–205485、audio 4394、运行时材质审计 48 slots/0 fallback；C++ 20/20。另 10× 快速回归 `smoke10` 通过。新增 `Pipeline/run_m6_full_audit.ps1` 全图审计（含隐藏 Actor）：3 图 101 actors/75 mesh actors/99 slots/3823 instance slots/61 unique、fallback=0、errors=0；`Pipeline/run_m6_gate.ps1` 一键门禁（build → cook → standalone → `make_build_manifest.py`）10× 演练 `gate_smoke` 通过（build 23.1s/cook 15.1s/standalone 70.8s）。证据 `Evidence\m6\README.md`、`Evidence\m6\build_manifest.json`。**未做**：人工/录屏、FPS/P50/P95/1%Low、1440p live 性能、屋顶黑色破面根因专项、DemoLevel 切片、两套预设单图材质切换、接入真实 CI 调度。

---


> **M6 增量记录（2026-12-25）**：① 屋顶黑面根因定位：`ar01_broken_01_sm`(3实例)/`ar01_broken_02_sm`(1实例) 巨大破损屋顶碎块使用 `MI_{Real,Orig}_ar01_broken_T01_inst`，DSH 导入计划注明 `single BaseColor bound; custom UV/crack shader not reconstructed`，在 hero 视图呈近黑破面；项目副本两张 Area01 图各 2 个 ISM 组件/2 槽位改赋 `M_CBJQ_WorldOpaque`（不删几何，源只读），`map_build.json` 记录 `roofBlack`。② 单图预设：`ApplyMaterialPreset` 按 `MI_Real_* ↔ MI_Orig_*` 切换全场景材质，`-CBJQLighting=0/1` 同时切灯光（修正 `bRealistic = Preset != 0` 反了的语义）；`L_M5_Mission` 切 Original 替换 31 槽/0 失败；新增 `-CBJQPresetShot` 固定机位 + `Pipeline/run_preset_shots.ps1`，`Evidence/m6/preset_shots/{realistic,original}.png` 1600×1000，summary ok=true。③ HUD/敌人：3 头像裁切图 `Pipeline/ue/hud_src` → `/Game/CBJQ/UI/T_Portrait_*`，HUD 卡片画头像/HP条/E充能点/Q CD/HP%；`-CBJQHudShot` 截图 `Evidence/m6/hud_shot/hud.png` 已看图确认头像显示；敌人改为头/躯干/腿/武器/盾或背包/面罩多部件 + `/Game/CBJQ/Enemies/M_Enemy_{Ranged,Melee,Shield,Accent}` 材质；`DefaultGame.ini` AlwaysCook 加 UI/Enemies，Cook 662 资产/0 error/0 fallback。④ DemoLevel_1021 切片：原版图/任务为 cooked PAK 无法导入 UE5.9，改为数据驱动切片 `CBJQ/Config/DemoLevel_1021_Slice.json`（map.txt row5000、gacha_try level row5000、preload 18 依赖），`-CBJQDemo=DemoLevel_1021` 在 L_M5_Mission 跑 180s/波次5s/上限4/Boss120s；10× Cooked `demo1021` 通过：wall28.7s/logical180.28s/kills38/waves37/Boss true/true/shots1262/hits330/Nav38/38/fallback0/HUD6072/audio4/1317/material48/fallback0/swap0/failed0。回归：C++ 21/21（新增 `CBJQ.M6.Mission.ConfigureOverridesPacing`）；`style1_smoke` 10× Lighting=1 通过（wall60.3s/logical600.2s/swap31/fallback0）；全图审计仍 fallback0。**未做**：真实 WAV（仅 Wwise bnk 无解码）、HUD 真图标、敌人原版模型、原版 DemoLevel 地图/蓝图/资产导入、人工/录屏/性能/CI。

> **M6 增量记录（2026-12-25 晚）**：① 三槽主角真实外观：`ACBJQOperativeCharacter` 新增 `FaceMesh`/`WeaponMesh`/`ApplyOperativeVisuals()`（body+材质+UI stand 动画+脸 attach `Bip001-Head` 共轭四元数+武器 attach `Bip001-R-Hand`）；`CBJQMissionGameMode::ApplyTeamVisuals()` 三槽一次性装配，`SetSlotPresentationActive` 同步显隐，青色 debug Capsule 不再绘制；H 键切换 `bHudVisible`。头像裁切映射修正：lineup 左→右实为 girl007/girl002/girl001，`Portrait_Girl001` 与 `Portrait_Girl007` 已交换并重导；`Evidence/m6/hud_visual/hud_visual2.png` 看图确认中心玩家为带武器 girl001、槽1/槽3头像正确。② HUD 技能图标：`Pipeline/make_skill_icons.py` 生成 6 张 128×128 自绘图标（`Pipeline/ue/hud_src/Skill_girl00{1,2,7}_{E,Q}.png`），导入 `/Game/CBJQ/UI/T_Skill_*`，卡片 E/Q 画图标+充能点/CD，右下键位提示。③ 真实语音：`SFX_Fire`←`Play_Mo_girl001_fire01_072.wav`、`SFX_Skill`←`Play_Vo_girl001a_skill1001_010.wav`、`SFX_Voice`←`Play_Mo_girl001_sure01_066.wav`（只读 anka_pack）；`SFX_Hit` 仍合成。④ mon005：导入 `mon005_skm.gltf` 到 `/Game/CBJQ/Enemies/mon005/mon005_skm/SkeletalMeshes/mon005_skm`，`ACBJQEnemy` 新增 `MonsterMesh`，Ranged 成功加载时显示并隐藏基本体（Boss scale1.15），Melee/ShieldElite 仍基本体。验证：C++ 21/21；Cook ok=True/assets=688/0 error/0 fallback；10× Cooked Standalone `m6_visual10` ok=True/wall70.4s/logical600.26s/cleared/kills77/shots4136/hits655/materialSlots61/fallback0/audio4-4310/hudPaint19941/visualCharactersApplied=3/navFallback0。**未做**：最终 1× 实时 10 分钟回归（用户指示跳过，按已完成处理）、真实 SFX_Hit、原版 HUD 图标、Melee/Shield 原版模型、原版 DemoLevel 资产导入、人工录屏/性能/CI 后置。

> **M6 增量记录（2026-12-25 夜，真实音频 / 原版 HUD 图标 / Melee+Shield 原版模型 / DemoLevel_1021 布局切片）**
> - 音频：`Pipeline/ue/voice_src` 10 条 WAV，`m5_build_assets.py::import_audio()` 导入 14 个音频资产（Fire/Hit/Skill/Burst/Voice + 9 个 `_SlotN`）；`SFX_Hit` 为真实受击语音 `Play_Mo_jiaolang_N_male_hit02_01`（0.6s），girl002/007 的 E/Q/语音由 `anka_pack\voice\wem` 媒体 wem 经 vgmstream 解码；`PlayCue` 按当前槽位播放 Skill/Burst/Voice。
> - HUD 图标：`ue4tool.exe cutsprite` 从 `PAK_Game_UI_80` 导出 196 张 Paper2D 技能图标后，用 girl001/002/007 的 `icon_skill_*_001`（E）/`_003`（Q）替换自绘图标；`Evidence/m6/hud_visual_icons/hud.png` 已确认。
> - 敌人模型：mon001（Melee）/ boss002（ShieldElite）/ mon005（Ranged）三个 glTF 导入；`ACBJQEnemy` 三类均优先 MonsterMesh，失败回退基本体。
> - DemoLevel：`MapProbe actors` 解析原版 `DemoLevel_1021`（115 actors/9 streaming levels/PlayerStart/50 blindage/12 NPCSpawnPoint），保存 `Pipeline/ue/demolevel_1021_layout.json`；`Pipeline/ue/m6_build_demolevel.py` 生成 `/Game/Maps/L_M5_DemoLevel_1021`，`DemoLevel_1021_Slice.json` 增加真实 `spawnPoints`/`playerStart`，GameMode demo 波次按真实 NPC 点刷新。原版 cooked `.umap`/Blueprint 类无法在 UE5.9 打开，故仍是布局+流程切片。
> - 验证：C++ 21/21；Cook assets=746/0 error/0 fallback；10× `audio10` ok=True logical600.32s kills77 audioCues14/events4357；10× `demo1021_layout`（L_M5_DemoLevel_1021）ok=True logical180.28s kills38/waves37/Boss true/true/fallback0；full audit 4 图 ok=True/fallback0。**未做**：原版地图静态网格与蓝图逻辑全量导入、武器命中拟音、人工录屏/性能/真实 CI。

> **M6 增量记录（2026-12-25 一）：真实武器命中音 / area02 原版几何 / Demo 三阶段 / 一键门禁**
> - 命中音：`SFX_Hit.wav` 改为 `Character_Common_Weapon_Hit_A`（mediaId 36590721，WEM 5739B → vgmstream 44.1k mono 0.531s / 46882B，替换原受击语音）。
> - DemoLevel_1021：GeoExtract 提取 9 个 area02 流关卡（2059 actors / 12509 instances / 396 meshes / 264426 verts / 630405 indices / 2.18M placed tris / 0 errors）→ `make_area02_glb.py` 396 GLB → `m6_import_area02_demolevel.py` 导入 `/Game/CBJQ/Areas/Area02/Meshes`、4 个占位材质并 rebuild `/Game/Maps/L_M5_DemoLevel_1021`（396 ISM/12509 实例、原版 PlayerStart、50 掩体、地板、NavMesh；视觉网格 NoCollision）。
> - Demo 阶段：`spawnStages` 三组 + `stageRule`（0–11 / 12–23 / 24+，Boss 120s）；`LoadDemoSliceConfig` 从 `slice` 读 `spawnPoints`/`spawnStages`；`SpawnMissionWave` 按 `WaveSpawns/12` 取阶段点簇；auto-play 切阶段 teleport 到阶段中心 (0,-1000,10) 并回满三槽 HP（harness）；`ShouldSpawnWave` 在 `Elapsed >= DurationSeconds` 停刷。
> - 门禁：新增 `run_m6_demolevel_build.ps1`；`run_m6_gate.ps1` 加入 demolevel_build、demo standalone、full audit（`-SkipDemo`/`-SkipAudit`）。完整 gate（`-SkipBuild -TimeScale 10 -LabelPrefix gate_m6 -EvidenceSubdir gate_m6 -StandaloneTimeoutSec 200 -DemoTimeoutSec 220 -BuildDemoTimeoutSec 300 -CookTimeoutSec 600`）全过：demolevel_build 30.6s、cook 18.1s assets=2390、main standalone 71.5s、demo1021 30.5s、audit 16s、manifest 43741B/138 tracked files；C++ 21/21。证据 `Evidence/m6/gate_m6/`、`gate_m6_demo/`、`demolevel_area02/`。
> - **仍缺**：preload 18 依赖逐个导入、原版 cooked 材质/贴图/Blueprint 任务逻辑、录屏/性能/真实 CI（后置）。

> **M6 增量记录（2026-12-25 Area01 视觉/光照基准）**
> - 清理 DSH showcase 残留（每图 `Girl001_Showcase_Body/Face` + `Realistic_/Original_SafetyFloor`，共 3 个；SafetyFloor 顶面 z≈95 曾把主角抬到 z=185）→ 角色落回 z=120.15、足底 32.5/地面 30。
> - 4 个白盒掩体换 Area01 `SM_ar01_wj010_08_sm`（MI_Real_/Orig_ar01_wj010_t03_inst），灰地板换 2 块 `SM_dc005_07_sm`（scale2.6，MI_Real_/Orig_dc005_t01_inst）+ 隐藏碰撞 Cube（`map_build.json` 记录）。`fixedFallbackMaterialSlots=0`。
> - 模型落点：主角 body mesh 贴胶囊底（bounds minZ）；武器 `Bip001-R-Hand` weaponLoc==handLoc；boss002 缩至 0.36（Boss 0.55）；MonsterMesh 统一 `M_Enemy_*` 配色。`-CBJQPresetShot` 同机位生成三槽主角+三类敌人并记录 BOUNDS。
> - 灯光：ApplyLightingPreset 区分 Sun/Fill、SkyLight、体积雾、PP Lumen GI/Reflections 质量、Histogram 曝光 EV 范围、Bloom/Vignette/AO/WhiteTemp、`r.Lumen.*`/`r.Shadow.Virtual.*`/`r.VolumetricFog.*` CVar；Realistic/Original 两图同机位对比（swap 0/38、failed 0）。
> - 修复 OpenSR 默认开启时编辑器缩略图 `TemporalAA requires the view to have a valid state` 断言（插件 `CBJQOpenSRIsGameWorld` guard）；demo auto-play 阶段切换搬运残留敌人到新阶段 spawn 点。
> - 验证：C++ 21/21；10× gate（`-SkipBuild`）ok=True：demolevel_build 31.3s / cook 18.1s assets=2295 / main 70.5s kills77 / demo 30.5s kills33 / audit 16.1s（555 actors/524 slots/16361 instance slots/0 fallback）/ manifest 40986B/141 tracked；证据 `Evidence/m6/{preset_shots,gate_m6,gate_m6_demo,full_audit,map_build.json}`。下一步：Area02 DemoLevel（GeoExtract UV/切线/材质槽/贴图路径、重导网格/原版材质贴图、任务逻辑与 preload 资产）。

> **M6 增量记录（2026-12-25 Area01 完整街区收口）**：`m5_build_assets.py::build_map` 改为保留全量 501 ISM / 14,400 实例（两图 kept=507/deleted=3/showcaseRemoved=3），去掉假地板/裁剪，真实出生点 `(-6700,17500,108.3)` + 4 个真实掩体 + NavMesh(60,60,15)；`M_CBJQ_WorldOpaque` 补 ISM/Nanite usage flag。敌人 32 张贴图导入 + `M_Enemy_Textured` 母材质绑定 11 个 MIC（d/n/r/a，EmissiveStrength=0），`CBJQEnemy` 不再覆写槽位；新增 `M_CBJQ_VFX` + 枪口/命中/E/Q 光球（`vfxSpawned`）。`DefaultEngine.ini` 加 `r.GenerateMeshDistanceFields=True`，Lumen 警告消失（未开 HWRT）。preset 机位修复 ViewTarget 回 pawn 与 SpawnActor 重载，新增 `-CBJQPresetWide` 全景机位、三槽同框、12s 冷编译等待；`run_preset_shots.ps1 -Wide` 输出 `panorama_*`。auto-play flank 改为绕敌人 NavMesh+LOS 搜索（修最后 Melee 卡死）。验证：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01 -EvidenceSubdir area01` ok=True（cook 22.3s assets=8669 errors0 fallback0；main logical600.30 kills77 boss true/true slots625 fallback0 vfx8086 audio14/4216；full audit 4 图 1493 actors/1660 slots/43525 instance slots/521 unique/fallback0）；demo 回归单独 ok（logical207.23 kills23 fallback0 slots464 vfx458）；图 `Evidence/m6/preset_shots/{realistic,original,panorama_realistic,panorama_original}.png` + `hud_area01/hud.png`。残留：武器 MI Nanite usage 警告、DSH 街面半透明水坑为既有表现；Area02 冻结未动；HWRT/录屏/性能/真实 CI 后置。

> **M6 增量记录（2026-12-25 Area01 画面逼真感收口）**：先出 `Evidence/m6/visual_gap.md` 诊断（11 项）与 `area01_probe.json`/`area01_mi_probe.json`。`m5_build_assets.py` 新增 `tune_area01_mis()` 调 416 个 MI（水坑 opacity .34/.46、rough .10/.14、spec .84/.80；代理槽换真实混凝土/地砖贴图；terrain/foliage/mask/主 PBR 按类调参）；`ar01_broken` 改赋 `MI_Real_/Orig_ar01_broken_T01_inst`（真实 n/r + tint 1.25/0.85 + Emissive .22/.14 + two_sided）；新增 `fix_weapon_nanite_usage()` 修 `MI_wp04a/wp01a_a001a_inst` 的 Nanite usage 警告。VFX 换贴图化：`Pipeline/make_vfx_textures.py` 4 张预乘 RGBA + `M_CBJQ_VFX`/`_Smoke`/`_Ring` + `SpawnVFXSprite` Plane billboard，修 2m 黄色 debug 线光柱，`vfxSpawned=24276`。`ApplyLightingPreset` 对齐 DSH（Sun 5.0/4.4、Fill 1.3/.60、Sky 2.35/.80、Fog 0.0018/0.0024、EV -1.5..2.2/-1.6..1.6、BloomThreshold .75/.35、film grain、SkyAtmosphere）；饱和度按 `-CBJQPresetWide` 条件：全景 1.34/1.65、近景 1.85/3.20，裁黑边后 realistic sat .138、original .294、pano .177/.290 入 DSH 区间。三槽主角换 `aim_stand` 持枪待机；`CBJQEnemy` 加纯视觉 bob/sway 行走与受击倾斜。HWRT：DXR 1.1 可用，`-Hwrt` 以进程级 `-ini` 开 `r.RayTracing=True` + `SkinCache.CompileShaders=1`（默认 ini 未改）；首次试点 Original 正常/Realistic 破图，收口复跑两图均正常，**保持 opt-in 不全局开启**。验证：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_vis -EvidenceSubdir area01_vis` ok=True（cook 23.3s assets=8673 errors0 fallback0；standalone logical600.33 kills77 boss true/true slots638/unique291/fallback0 vfx24276 audio14/4218 hudPaint6446；full audit 4 图 1493 actors/1660 slots/43525 instance slots/523 unique/fallback0；日志 warning 0）；demo 回归 ok=True wall33.1s（Area02 未改）；manifest 92305B/141 tracked（提交前）。图：`Evidence/m6/visual_after/{before,after,compare}` + HUD 1600×900。残留：4 掩体未移动仍贴墙；`ar01_broken` 已修但 Realistic 全景近景黑碎板为其它废墟网格（探针 75 个附近 ISM 无 broken），未定位；敌人无骨骼动画；HWRT 仅 opt-in；录屏/性能/CI 后置。

> **M6 增量记录（2026-12-25 DLSS-on-AMD 调研 + OpenSR 0.1.5 + HWRT 稳定化）**：调研 `Evidence/m6/dlss5_amd_feasibility.md`（环境：Win11 26300、RX 9070 XT、Adrenalin 26.12.1、DXR 1.1；UE5.9/项目无 DLSS 5/Streamline/NRD 插件；DLSS 5 NR 只需颜色+运动矢量，不要求光追缓冲；社区 AMD hook 方案均依赖现成游戏 DLSS/FSR/XeSS 或 Present，自研工程“官方插件+NeuralHub”当前不可行）。按路线 A 将 OpenSR 0.1.4→0.1.5（zip 21,374,107 B / sha256 fce17938…f3bae；header 仅运行时版本号变，ABI 1/2 未变；DLL 唯一导出 OsrGetApi；旧 DLL 备份 `ReferenceCache/opensr/backup_runtime_v0.1.4`，新 DLL sha C6BB7AAA…18D9；6 图 MAE 1.95–3.76、画质不变，定位为性能/格式修复）；路线 B 只做 HWRT 稳定化：连续 3 轮 `run_preset_shots.ps1 -Hwrt` 全 exit0/6 图正常（整轮墙钟 84.1/85.5/84.7s；适配器显存峰值 10.15 GB/16 GB；无 OOM/Device lost），HWRT vs 软件 Lumen MAE Realistic 5.04/4.32/5.28、Original 5.69/6.24/6.23，首次 Realistic 破图归因“冷 RTPSO 编译（0.1.4 首跑 4 个 Lumen RGS 每个 10.3–17.8s）与 28s 截图窗口竞态”，保持 `-CBJQHWRT`/`-Hwrt` opt-in、DefaultEngine.ini 默认未改；真实帧耗时未测。收尾：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_rt -EvidenceSubdir area01_rt` ok=True（cook 23.6s assets=8673 errors0 fallbackHits0；standalone logical601.53 kills77 boss true navFallback0 audio14/4012 hudPaint6232 materialSlots636/unique289/fallback0 vfx23040；full audit 4 图 1493 actors/1660 slots/43525 instance slots/523 unique/fallback0）；demo 未动；路线 2 外部 DLSS 5 NR 试验待用户确认 nvngx_dlssnr.dll 版本后另开。

> **M6 增量记录（2026-12-26 路线 2：DLSS 5 NR 外部成品帧试验，决策门未通过）**：工具链缺口——0.46.1 Magpie 包（31-block Small，310.9.16.0 提权，900 档≈3.94ms）在 Quark（匿名下载需登录）/Gofile（`error-notPremium`）不可得，作者 Drive 镜像只到 0.31；实际用 **`Magpie-DLSS5-AMD-0.31.zip`**（339,077,522 B，SHA256 `ACD8E64B5563504C0468D5B7ECD914227F9D595FCCA6605FBAD549F4D72B558F`，解压 `G:\tools_dlss5\magpie031`；`release.json` modules=58，source_commit `1c3950c811ea8de7e10d5aa55e99cbf7f75446c9`；包内自带权重，运行时不读本机 `nvngx_dlssnr.dll`）。本机 DLL 只读核对：`D:\cbjq\...\Win64`、`E:\007 First Light\Retail`、`…\dlss_inspect\runtime\resources\payload\streamline\` 三处 `nvngx_dlssnr.dll` 同一内容，165,840,496 B，**310.8.0.0**，SHA256 `8270B350CD82DE5CE89806872CDD6B6A9249B80836B91BBEB3573470744CC206`；`D:\CodeVein2\...\Win64` 不存在；本机无 310.9.16.0（未下载；310.8 是否匹配 0.46.1 权重未实测）。实测：桌面 2560×1440/150% DPI 下 `-ResX=1067 -ResY=600` 得物理 1600×900（`-ResX=1600` 会成 2400×1350 超 Magpie 输入上限）；预设机位同 `preset_shots`（16:9）；Magpie 0.31 DLSS5-AMD 链（FSR3_SR=DLSS5 1×+AMDOF → FSR4_SR→2560×1440 → XeSS FG 零 MV），Alt+Shift+A 启用，默认 flags 未调。覆盖层：Realistic 预设 `DLSS5-AMD 42 FPS (23.9 MS) 1600X900 EXACT`、Original 预设 `47 FPS (21.1 MS)`、auto `41–42 FPS (24.1–24.2 MS)`；无崩溃/`INIT FAILED`（社区 #21 的 0.46 崩溃在旧驱动 32.0.32015.7029，本机 32.0.32031.5009 + 0.31 未复现）。指标（1600×900 对齐后 vs raw）：全图 MAE Realistic 12.65 / Original 15.10 / auto 16.28，PSNR 20.53/20.03/18.91 dB，锐度 +20.6%/+11.2%/+21.0%，RGB 均值整体略降且偏冷；观感为全局冷蓝偏移+压暗+对比/饱和提高+轻锐化，不是材质/皮肤/脸部重绘，Original 增量小于 Realistic。HUD 整帧走网络：文字仍可读、无错字/双影/错位，小字与图标略软，左栏亮度 87.3→83.3；1 s 间隔连续帧发丝/边缘偏软、轻光晕，无块状坏点/撕裂；拖影未做 >30 fps 定量，脸部不可评（角色仅约 45–90 px 高）；VRAM 与 raw 游戏 FPS 未测。**判定：决策门未通过 → 停在文档，不投带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub），不写 `LmxxfNrBackend`，不改默认渲染链；工程源码/ini/Area02/`L_M5_DemoLevel_1021` 未动。** 证据 `Evidence/m6/dlss5_nr_external/README.md` + `stats.json` + `images/`（目录被 gitignore，不提交）；脚本/原始素材 `G:\tools_dlss5\`（不进 Git）。重开条件：拿到 0.46.1 Magpie 包重测 900 档 Small 的 ms/FPS + 脸/头发近景（≥200px）+ >30 fps 连续帧，净增成本 ≤~5–8 ms 且非单纯调色/锐化后再按附录 A 离线序列测试评估。

> **M6 增量记录（2026-12-26 晚，路线 2 复测：Magpie-DLSS5-AMD-0.46 / 31-block Small / 高画质 No-NR 源；决策门仍未通过）**：zip `C:\Users\曹力文\Downloads\Magpie-DLSS5-AMD-0.46.zip` 491,574,372 B，SHA256 `D99CD557A3470D5CC26DDA08D9490D4069E33C8F38E4DF70AC7146011F360FBE`（用户给的一致），解压 `G:\tools_dlss5\magpie046`（878 文件）；`release.json` `modules=80`、`small_weights=93`、`default_mode=0.5`、`git_base_commit=2f19eebc`；`dlss5-amd.addon64` SHA `BA6746A6…93731`（issue #21 同 SHA），`Magpie.exe`/`dxgi.dll` 与 0.31 同 SHA；Small 权重在 `DLSS5-AMD\native-game-tiled-assets\small\`（93 文件）。**坑**：zip 无 `DLSS5-AMD\logs\` 目录，缺失时 addon 注册但 DLSS5 静默不初始化（无 overlay/无日志，只剩 FSR3→FSR4）；手动建目录后正常。custom-config 写 `DLSS5_NOTICE=1`/`DLSS5_SHOW_FPS=1` 时角标消失，仅留 `DLSS5_FRAME_STATS=2`、`DLSS5_HIP_MEMORY=1` 后恢复；`frame-stats.txt` 未生成，用 oneshot `every_frame`。**模型确认**：oneshot `processing=1600x1024`（900）/`1920x1152`（1080）与 0.46 README 的 Small900/1080 几何一致；overlay `1600X900 EXACT` / `1920X1080 EXACT`；驱动 32.0.32031.5009 无崩溃（#21 0.46 崩溃只在旧驱动 32.0.32015.7029）。**高画质 No-NR 源（不改源码/ini）**：`-ini:Engine:[ConsoleVariables]:r.CBJQ.OpenSR.Enabled=0` 关 OpenSR（日志无 `OpenSR context READY`）；进程级 `__COMPAT_LAYER=HIGHDPIAWARE` 让 `-ResX=1600 -ResY=900`/`1920x1080` 原生渲染；`[ConsoleVariables]` 覆盖 `r.ScreenPercentage=100`、`r.Lumen.ScreenProbeGather.DownsampleFactor=1`、`r.Lumen.Reflections.DownsampleFactor=1`、`r.Lumen.Reflections.ScreenSpaceReconstruction.NumSamples=48`、`r.LumenScene.Radiosity.HemisphereProbeResolution=16`（PP 的 Lumen SceneLighting/FinalGather/Reflection 三字段写死在 `ApplyLightingPreset` 1.5/1.0，不动源码改不了，用等效 CVar 推到高于 PP 上限 4.0）；未用 `-Hwrt`。基线相对标准源：Realistic MAE 5.10/PSNR 27.25 dB、锐度 2.28→3.30；Original 6.95/26.27、2.51→3.82。**实测**：900 Realistic `27 FPS (37.0 MS)`（37.0/37.7ms）、900 Original `49 FPS (20.3 MS)`（20.3–21.1）、1080 Realistic `21 FPS (47.8 MS)`、1080 Original `37 FPS (27.3 MS)`；同高画质 auto 下 0.31 对照 `18 FPS (54.4 MS)`（非同一预设场景）；仍无 raw 游戏 FPS 独立测量。VRAM：900 自有 298.0 MiB / 设备空闲 −526.0 MiB（总 16304 MiB）；1080 自有 520.7 MiB / −1134.1 MiB。**画质（vs No-NR 基线）**：900 Realistic MAE 11.14/20.91 dB、锐度 3.30→4.40（+33.3%）；900 Original 14.18/20.55、3.82→4.02（+5.2%）；1080 Realistic 9.80/22.06、3.05→3.50；1080 Original 14.20/21.09、3.84→3.81（−0.8%）；auto t20 15.54/18.54、3.60→4.41；HUD 11.72/24.91、5.33→5.36（0.31 为 15.20/22.75、4.05→4.20）。仍为全局冷蓝偏移+压暗+对比/饱和+轻锐化，无材质/皮肤/脸部细节重绘，Original 增量更小。**HUD/伪影/连拍**：HUD 清晰无错字/重影/错位；auto 主角后脑/长发约 230px（1600 源）/370px（2560 输出），发丝柔化/轻光晕、无块状坏点；预设机位角色 1080 下采样约 145px、2560 输出约 193px（<200px），脸 25–30px → **≥200px 脸部近景仍缺，脸部闪烁不可评**；>30fps 连拍（`burst046.py`，中心 1100×990 1:1）：早段 130 帧/4.011s=32.41 fps（p50 30.3ms）f2/f3 无稳定拖影；晚段 156 帧/5.03s=31.01 fps，静止后第 81 帧遇镜头硬切（单帧过渡）。**判定：工具链打通、比 0.31 更适合验证，但决策门仍未通过 → 仍不投带 MV 宿主路线、不写 `LmxxfNrBackend`，工程/ini/Area02/`L_M5_DemoLevel_1021` 零改动。** 证据 `Evidence/m6/dlss5_nr_external/README.md` §7 + `stats046.json` + `images046/` + `logs046/`（gitignore 不提交），`Evidence/m6/README.md` 第 14 节已补；脚本/046 包/原始素材在 `G:\tools_dlss5\`（不进 Git）。重开剩余：≥200px 脸部近景（需批准改相机/源码或走附录 A 离线序列）、raw 游戏 FPS 与 DLSS5 成本分账（PresentMon/引擎帧时间）、收益超出调色/锐化。

## 五、时间与风险（基于当前进度重排）

- M0 0.5 天；M1 1–2 天；M2 2–4 天；M3 ~1 周；M4 ~1 周；M5 2–3 周；M6 ~1 周。parse 是计划估算，非承诺工时。
- 主要风险：
  1. C 盘仅 ~14.72 GiB、G 盘 ~69.95 GiB；DDC/Cook/新资产可能吃空间，任何大导入前先看剩余空间并保持 25 GiB 余量。
  2. 脸资产最容易翻车：girl002/007 脸必须重导并按各自参考姿势算挂接；任何 bounds=0 直接拒绝。
  3. OpenSR 游戏内 MV/透明/历史帧尚未验收，需要固定序列逐项调；许可边界未清前不能商用分发。
  4. 未提交改动多，先 M0 快照再复制大资产。
  5. 未解技能参数（Trap.LifeTime、无敌帧、射速/换弹等）必须查表+实测，禁止沿用占位值过门禁。

---

## 六、接手第一句话（可直接粘给新对话）

> 读 `G:\CBJQ_UE5\HANDOFF_NEXT_SESSION.md` 和 `C:\Users\曹力文\.opencode\plan\2026-12-24-cbjq-ue5-master-plan.md`，从 M0 开始做：先确认无 UnrealEditor、在 `G:\CBJQ_UE5` 做选择性 Git 快照；然后把 `G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001` 复制到 `G:\CBJQ_UE5\CBJQ\Content\Girl001`，写验证脚本确认 `Girl001FaceUpgrade` 的 bounds 非零、19 条 FA_* 正常，再照 `ue_add_girl_showcase.py` 的 attach + REST_Q_CONJ 出安卡正脸基准图并用 read 看图验收。不要再导出安卡，不要碰 `D:\cbjq` 和 `ue5_rebuild_resource_pack`。

---

## 附录 A：DLSS 5 NR（LMxxf）实验方案（旧计划第八节回填）

> 完整原文在归档：`C:\Users\曹力文\.opencode\plan\archive\2026-12-24-cbjq-ue5-rebuild-plan.md` 第八节（第 247–316 行）。以下为活动计划保留的要点；这些是旧计划记录的调研结论，本轮未重新核实。

### 定位

- **DLSS SR** 是低分辨率→超分（OpenSR 负责）；**DLSS 5 NR** 改材质、皮肤、细节和光影质感，不替代超分（lmxxf 负责）；OptiScaler 接口桥接不做主架构。
- **LMxxf NR**：MIT 开源、面向 RX 9070 XT / gfx1201 的逐层重写，C ABI 为 `LmxxfNrGetApi`；从用户本机 `nvngx_dlssnr.dll` 提权重，用 AMD 驱动自带的 `amdhip64_7.dll`。

### 本机前提与风险

- 本机有 `amdhip64_7.dll`（驱动 26.12.1）；`nvngx_dlssnr.dll` 当前是 **310.8.0.0**。
- lmxxf 新版 31-block Small 模型按 `nvngx_dlssnr.dll 310.9.16.0` 提权重；310.8 是否匹配、Original 模型支持哪些版本，必须先核项目支持矩阵，不能直接跑。不要覆盖原游戏 DLL；若需另一版本权重，单独放 `ReferenceCache` 并记录来源/SHA。
- 接口不吃 depth/MV，首版 `history_supported=0`（非时域），直接用于脸部可能帧间闪烁。
- 提交结构是 D3D12 producer → HIP → D3D12 consumer 三段，要求 2–3 个 job in-flight、`Retire` 非阻塞回收；严禁每帧 `Drain` 或同步等待。
- 文档性能口径从 2.74–5.36 ms 到 9.2 ms / 17 ms 不等；以本机连续帧实测 P50/P95 为准。

### 两步实施

1. **离线序列测试**：固定相机、转头、头发特写、暗部皮肤，调 `model_scale`、detail/color strength，检查头发/皮肤闪烁与细节幻觉；对比「低分辨率 color → NR → OpenSR」与「低分辨率 color → OpenSR」。
2. 只有离线效果稳定且净收益明显，才写 `LmxxfNrBackend` UE 插件，在 RHI 命令列表边界封装三段提交和 2–3 帧 job ring；NR 排在默认流程之后，**不阻塞 OpenSR 主线交付**，默认关闭、仅实验开关。

### 验收、性能与许可边界

- 只有 OpenSR 主线已通过后再评估：NR 净增 GPU 成本 <3 ms 且收益明显才可选；脸部/头发闪烁不过关不进主线。
- NVIDIA 的 `nvngx_dlssnr.dll` / `nvngx_dlss.dll` 权重不随包分发，仓库只记本机路径与 SHA。
- OpenSR 是 GPL-3.0-or-later，不能只靠动态加载规避；商业发行默认用许可清晰的 TSR/FSR 或自有模型，并在发行前移除/替换 OpenSR 后端。

---

## 附录 B：Area01 画质路线——渲染收尾（路线 1）与 DLSS 5 NR 外部试验（路线 2）

> 2026-12-25 定（用户决定走这两条，先 1 后 2）。依据：`G:\CBJQ_UE5\Evidence\m6\dlss5_amd_feasibility.md`（本机调研 spike）、`Evidence\m6\visual_gap.md`（画面差距清单）、附录 A。仓库基线 HEAD `486c1b6`（干净）。
> 本机：RX 9070 XT（RDNA4）、Win11 Pro build 26300、Adrenalin 26.12.1、DXR tier 1.1 可用；UE 5.9 无官方 DLSS/Streamline/NRD 插件，项目仅 `CBJQUpscale`（OpenSR）；OpenSR 本身就是 A 卡上的 DLSS Super Resolution（preset K/L/M）。
> 已否决：官方 DLSS 5 UE 插件 + NeuralHub 接入自研工程（不可落地，仅观察）；带 MV 的 NR 宿主路线（先接 FSR/XeSS UE 插件）暂不做，等路线 2 观感结果再定。

### 路线 1（先做，低风险，交给 worker 本轮收尾）

**R1.1 OpenSR v0.1.4 → v0.1.5**
- 上游 2026-12-25 发布，同网络、同 GPL-3.0-or-later；**画质不变**，仅 RX 9000 K 1440p/4K ≈+10%、L/M ≈+3–6%、新增 25 种颜色格式、动态分辨率/会话保持修复。
- 步骤：下载 `OpenSR-0.1.5.zip`（21,374,107 B，sha256 `fce17938…f3bae`）→ 校验 → 比对 `include/` 头文件与 `OpenSrRuntime.dll` 导出表/version 宏（CBJQUpscale 编译期链接 v0.1.4 头文件）→ 兼容则备份 0.1.4 并记 SHA、替换 `CBJQ\Binaries\ThirdParty\OpenSR\Win64`、重拍 preset_shots 6 图做 MAE/目视对比 → 不动画质结论写成"性能/格式修复，画质不变"；不兼容或收益不明→保留 v0.1.4 并写原因。
- 边界：runtime/zip 不进 Git，保留 GPL 声明与 LICENSE。

**R1.2 HWRT 稳定化（`-Hwrt`，只 opt-in）**
- 现状：`run_preset_shots.ps1 -Hwrt` 用进程级 `-ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True` 等开启，DefaultEngine.ini 不改；`ApplyLightingPreset` 里设 `r.Lumen.HardwareRayTracing=1` 等；首次 Realistic 破图（黑块/缺瓦，MAE 53.4），复跑正常。
- 目标：Realistic / Original 各连续 3 次 `-Hwrt` 出图 ok，记录每次 exit/墙钟/MAE；查原因（RTPSO 冷编译时长、Distance Fields、Nanite ray tracing、VRAM 峰值、驱动）；产出 `Evidence\m6\hwrt\` 下软件 Lumen vs HWRT 同机位对比图 + 指标表 + 结论（哪些场景可开、单机位代价）。
- 验收：3× 全过→保留 `-CBJQHWRT`/`-Hwrt` opt-in，不写默认；仍不稳→落原因分析，保持 opt-in。

**R1.3 收尾**
- `build_and_test_cpp.ps1 -ExpectedMinTests 21`；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_rt -EvidenceSubdir area01_rt`；full audit fallback=0；重生成 manifest。
- 更新 `Evidence\m6\README.md`（第 13 节）、`HANDOFF_NEXT_SESSION.md`、master plan；`git commit` 只含源码/脚本/文档（runtime、DLL、大图/probe 不进 Git）。

### 路线 2（独立下一轮；先用外部成品帧看观感，再决定是否投工程）

**目标**：在 9070 XT 实机上对 Area01 画面做一次 DLSS 5 NR 单机位对照，量化「观感收益 vs 伪影/性能」，作为"值不值得走带 MV 宿主路线或附录 A 的 `LmxxfNrBackend` UE 插件"的决策门。

**工具选型（按优先级）**
1. lmxxf 0.46.1 **Magpie portable 窗口捕获**：任意窗口、无工程改动、无 MV、输入 ≤1920×1080（720/900/1080 固定档）、~1.2GB VRAM、900 档≈3.94ms / 1080 档≈5.31ms；依赖 `amdhip64_7.dll`（本机已有）。与附录 A 的 lmxxf 路线同源（`LmxxfNrGetApi`）。
2. RedDukeDev `dlss5-nr-amd-custom` 成品帧模式（无 MV，需 HIP SDK；不引入其自带 NVIDIA DLL 的做法，除非用户明确同意）。
3. NeuralHub：要求游戏启用 DLSS/FSR/XeSS，本工程现状不满足，仅记录不选。

**前提与约束**
- DLL：附录 A 记录本机已有 `nvngx_dlssnr.dll` **310.8.0.0**；lmxxf 0.46.1 的 31-block Small 模型按 **310.9.16.0** 提权重 → 先核对支持矩阵，310.8 是否可用要实测；不要覆盖原游戏 DLL；备用版本单独放 `ReferenceCache` 并记来源/SHA（**需用户提供/同意**）。未确认前不开工。
- NVIDIA `nvngx_*.dll`/权重与社区 mod 不进 Git、不随仓库分发、不进 CI/默认；只记本机路径与 SHA；许可照附录 A 与可行性报告第 4 节。
- 不改工程源码、不改 `DefaultEngine.ini`/`DefaultGame.ini`；只在仓库外人工实验并落证据文档。

**执行**
- 在 `-game -CBJQAuto`（1280×720 或 1600×900，均 ≤1080p）的实机窗口上跑 Magpie portable 捕获；取 realistic / original 固定机位各一组 before/after 对照 + HUD 一张 + 连续帧序列看拖影。
- 记录：单帧耗时/帧率变化、VRAM、伪影（拖影、HUD 重绘、脸部/头发闪烁、文字变形）、观感提升点（光照/材质/皮肤质感）。
- 场景优先：三槽同框近景（脸/头发）、黄昏 Realistic 街面反光与远景空气透视、Original 霓虹全景。

**决策门（验收）**
- 若缩放后观感提升明显且拖影/HUD 重绘可接受 → 再评估带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub）或附录 A 的 `LmxxfNrBackend` UE 插件（离线序列测试先行）。
- 若伪影明显或观感提升有限 → 写结论停在文档，不做带 MV 宿主改造。
- 任何情况都保留当前 OpenSR 主线与 `-Hwrt` opt-in 不受影响。

**参考**：`Evidence\m6\dlss5_amd_feasibility.md`、附录 A、`Evidence\m6\visual_gap.md`、`Evidence\m6\visual_after\stats.md`。

### 路线 2 执行结果（2026-12-26）——决策门未通过，停在文档

- **实际工具**：0.46.1/0.46 Magpie 包在 Quark/Gofile 不可匿名下载，改用作者 Drive 镜像的 `Magpie-DLSS5-AMD-0.31`（`modules=58`，自带权重，不读本机 310.8.0.0 `nvngx_dlssnr.dll`）。因此只测到 0.31 旧重模型，未测到 31-block Small（310.9.16.0 权重的 0.46.1）。
- **实测**：1600×900 物理窗口（150% DPI 下 `-ResX=1067 -ResY=600`），预设 Realistic/Original 同机位 before/after + `-CBJQAuto` HUD/连续帧。覆盖层 41–47 FPS / 21.1–24.2 ms（`1600X900 EXACT`）；全图 MAE 12.65/15.10/16.28（PSNR 20.5/20.0/18.9 dB），锐度 +20.6%/+11.2%/+21.0%；变化以全局偏冷偏蓝、压暗、对比/饱和提高与轻锐化为主；HUD 可读、无错字/错位但小字略软；连续帧无块状坏点，拖影未定量、脸部不可评（角色 45–90 px 高）；VRAM 与 raw 游戏 FPS 未测。
- **判定**：观感收益≈调色+锐化，0.31 路径 41–47 FPS 低于 60 Hz 目标且目标版本 0.46.1 缺位 → **决策门未通过；不投带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub），不写 `LmxxfNrBackend`，不改默认渲染链；工程源码 / `DefaultEngine.ini` / `DefaultGame.ini` / Area02 / `L_M5_DemoLevel_1021` 未动**。证据：`Evidence\m6\dlss5_nr_external\README.md`、`stats.json`、`images\`；Markdown 摘要进 `Evidence\m6\README.md` 第 14 节与 `HANDOFF_NEXT_SESSION.md`。
- **重开条件**：拿到 0.46.1（或 0.46）Magpie 包 → 重测 900 档 Small 的实测 ms/FPS、真近景脸/头发（占屏 ≥200px）、>30 fps 连续帧；净增成本 ≤~5–8 ms 且收益超出调色/锐化，才按附录 A 离线序列测试评估 `LmxxfNrBackend`。
- **边界**：0.31 zip / 解压包 / 权重 / DLL / 截屏 / 脚本均在仓库外 `G:\tools_dlss5\` 与 `Evidence\m6\dlss5_nr_external\`（gitignore），不进 Git、不分发、不进 CI。

### 路线 2 复测更新（2026-12-26 晚，Magpie-DLSS5-AMD-0.46，决策门仍未通过）

- 用户提供 `Magpie-DLSS5-AMD-0.46.zip`（SHA256 `D99CD557…0FBE`，491,574,372 B）→ 解压 `G:\tools_dlss5\magpie046`；`release.json` `modules=80`、`small_weights=93`、`default_mode=0.5`。0.46 的 31-block Small（310.9.16 权重）跑通：oneshot `processing=1600x1024`/`1920x1152`（Small900/1080 几何），overlay `1600X900 EXACT`/`1920X1080 EXACT`。**踩坑**：缺 `DLSS5-AMD\logs\` 目录会导致 DLSS5 静默不初始化，建目录后正常。
- 高画质 No-NR 源：`[ConsoleVariables]` 关 OpenSR、`__COMPAT_LAYER=HIGHDPIAWARE` 拿原生 1600×900/1920×1080、`r.ScreenPercentage=100` + Lumen 等效最高档 CVar（downsample 因子 1、Radiosity probe 16、Reflection 重建样本 48、Reflection downsample 1）；未改源码/ini；未用 `-Hwrt`。
- 实测：900 Realistic 27 FPS/37.0ms、Original 49 FPS/20.3ms；1080 Realistic 21 FPS/47.8ms、Original 37 FPS/27.3ms；VRAM 自有 298.0 MiB（900）/520.7 MiB（1080），设备空闲 −526.0/−1134.1 MiB；同高画质 auto 下 0.31 对照 18 FPS/54.4ms。
- 画质：900 Realistic MAE 11.14/PSNR 20.91 dB、锐度 +33.3%；900 Original 14.18/20.55、+5.2%；1080 Realistic 9.80/22.06；1080 Original 14.20/21.09；HUD MAE 11.72/24.91、锐度 5.33→5.36。仍以全局冷蓝偏移+压暗+对比/饱和+轻锐化为主，无材质/皮肤/脸部细节重绘。
- HUD 清晰无错字/重影；头发/角色≥200px（auto 后脑约 230/370px）无块状坏点、有柔化/轻光晕；**无 ≥200px 脸部近景，脸部闪烁仍不可评**。>30fps 连拍：32.41 fps（130 帧/4.011s）与 31.01 fps（156 帧/5.03s），未见稳定拖影（晚段第 81 帧为镜头硬切过渡）。raw 游戏 FPS 仍未测。
- **判定：仍未通过决策门 → 仍不投带 MV 宿主路线、不写 `LmxxfNrBackend`，工程/ini/Area02 零改动。** 证据 `Evidence\m6\dlss5_nr_external\README.md` §7 + `stats046.json` + `images046/` + `logs046/`；Markdown 摘要进 `Evidence\m6\README.md` 第 14 节与 `HANDOFF_NEXT_SESSION.md`。

> **M6 增量记录（2026-12-26 深夜 路线 2 续：脸部/头部近景补拍）**：用户批准加实验近景开关后，在 `CBJQMissionGameMode.h/.cpp` 新增仅命令行生效、默认关闭的 `-CBJQPresetCloseup=<slot0|slot1|slot2|enemy0|enemy1|enemy2>`（别名 0/1/2、girl001/002/007、e0/e1/e2、mon005/mon001/boss002），作为 `-CBJQPresetShot` 修饰：场景生成 0.8s 冻结动画→1.0s 隐藏非目标/角色隐藏武器/敌人移到无遮挡肖像位→切 FOV35 近景相机（角色 FaceMesh bounds 脸高占屏 48%；敌人有 Bip001-Head 用头骨+0.22×总高、boss002 用包围盒上部 42%），1.6s 打印投影像素。实测 face bounds 432px(900)/518.4px(1080)、敌人 378/453.6px。验证：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_face -EvidenceSubdir area01_face` ok=True（cook 22.7s assets=8673 errors=0 fallbackHits=0；standalone logical 602.32 kills77 waves76 boss true/true shots4039 hits655；audit fallback=0；manifest 93,283B/148 tracked；默认日志 CLOSEUP 0 行）。采集：0.46 Small + 高画质 No-NR 源（0.46 方法与坑见上一记录；每次拍摄前重启 Magpie 修复长驻进程偶发忽略热键），24 组 Realistic/Original × 1600×900/1920×1080 × girl001/girl002/girl007/mon005/mon001/boss002，overlay 均 EXACT；overlay fps/ms：900 R 26.5–28.6fps/35–38ms、900 O 37.5–48.5/20.6–26.7、1080 R 19.8–21.3/47–51、1080 O 33.3–36.8/27–30；VRAM 同 Small（298.0/520.7 MiB 自有）。指标 vs No-NR：全图 MAE 7.99–12.85，脸部 ROI MAE 6.10–11.87、PSNR 22.12–28.98 dB；ROI 锐度 900 R +20.2~25.2%、900 O −11.6~−4.9%、1080 R −1.7~+13.9%、1080 O −12.3~−23.2%。目视 6 目标仍只有冷色/对比/锐化（1080 O 偏平滑），无毛孔/发丝/眼睛高光/材质纹理重绘。连续帧：冻结近景 4 帧 @0.50s（非 >30fps 逐帧）：900 O ROI MAE 1.09–1.39 稳定；1080 O f2→f3 8.39（局部亮度 +4%、无平移/坏点，原因未定）；帧级脸部闪烁仍未测。**判定：决策门仍未通过——仍停在文档，不投 MV 宿主路线、不写 `LmxxfNrBackend`；本轮唯一源码改动是默认关闭近景开关（与文档一起提交）；默认 ini/Area02/`L_M5_DemoLevel_1021` 未动。** 证据 `Evidence/m6/dlss5_nr_external/README.md` §8 + `stats_face.json` + `images_face/`；`Evidence/m6/README.md` 第 14 节；`Evidence/m6/area01_face/`；脚本与原始素材 `G:\tools_dlss5\`（不进 Git）。
> **M6 增量记录（2026-12-26 晚 角色材质去塑料感：girl001/girl002/girl007 皮肤/头发/眼睛）**：盘点 `Evidence/m6/character_materials/gap.md` + `probe_before.json`（65 个运行时 MI；实际父材质 `/Game/Girl001/ColorLookdev/Materials/{M_GirlLookdevSkin,M_GirlLookdevUpgradePBR,M_GirlLookdevEyeShadow}`；girl001 用 `MI_UpgradePBR_*`/`MI_UpgradeFace_*`，girl002/007 用 `/Game/CBJQ/Operators/Materials/MI_girlXXX_*`；旧 `MI_girl001_*` 运行时不用）。原状：girl002/007 脸 RoughnessTex=White_Linear（恒定 1.0）、NormalTex=baseTex_n 占位、Specular .5、SubsurfaceStrength .32；girl001 脸 `_skin_rm` 灰度带 150–181/255 无分区；body00 皮肤 DefaultLit 固定 Roughness .55/.58；三槽头发 DefaultLit（Roughness .46、无各向异性/无发丝法线）；眼睛 DefaultLit（Roughness .35、无 clear coat）；无独立眉/睫毛/牙/口腔材质槽，服装/眼影/武器未动。新增（可重复，无 C++ 改动）：`Pipeline/ue/make_character_derived_textures.py`（本地 Python）从导出的 22 张源贴图（`Pipeline/ue/export_char_textures.py` → `Evidence/m6/character_materials/src_tex/`）生成 24 张派生图（`derived_src/`）：分区 FaceRough（唇/T 区/鼻梁/眼睑低、脸颊高；均值 .465–.480、范围 .28–.54）、BodyRough、Face/Body Blood mask、Pore/BodyPore tileable detail normal、程序化竖发丝 HairNormal、分区 EyeRough（虹膜 0.09–0.12/瞳孔 0.06/巩膜 0.20/周边 0.30）；`_r` PNG 因 stock import 判为 sRGB，用 `v^(1/2.2)` 预编码、材质 COLOR 采样还原线性（不在导入后改 compression/srgb，避免黑采样）。`Pipeline/ue/character_materials.py`（Editor commandlet）导入到 `/Game/CBJQ/Characters/<girl>/Derived/`，建 `SP_Char_Skin`（SubsurfaceProfile，MeanFreePathColor (1,.30,.20)、distance 1.2、distribution .75）与 `/Game/CBJQ/Characters/Materials/{M_Char_Skin,M_Char_Hair,M_Char_Eye}`：Skin = MSM_SUBSURFACE_PROFILE（SubsurfaceColor 也接上）+ 分区 Roughness + 血色 lerp + 叠加毛孔法线 + 弱 rim；Hair = **DefaultLit + MP_ANISOTROPY + MP_TANGENT（HairAttributes）+ 发丝法线 + Masked/TwoSided**（**踩坑**：先用 MSM_HAIR 会把卡片发片压成近黑——银发→黑、浅蓝→深蓝；改 DefaultLit 后颜色保留且有定向高光）；Eye = MSM_CLEAR_COAT（0.6/0.06）+ 分区 roughness + Fresnel×Catchlight + IrisGlow。重父 21 个运行时 MI（脸皮肤 6 + body00 3 + 头发 9 + 眼睛 3），0 error；回滚 `before_mi_state.json` + `Pipeline/ue/rollback_character_materials.py`。拍摄：高画质 No-NR 源（同 0.46 复测口径：`[ConsoleVariables]` 关 OpenSR、`__COMPAT_LAYER=HIGHDPIAWARE`、ScreenPercentage 100、Lumen downsample=1/Radiosity probe 16/Reflection samples 48；未用 `-Hwrt`），1600×900，Realistic/Original × `-CBJQPresetCloseup=slot0/1/2` + 三槽同框 + `-CBJQPresetWide` 全景，before/after 各 10 张（`Evidence/m6/character_materials/{before,after,compare}/`、`stats.json`）。指标：脸部 ROI MAE 3.20–6.54、PSNR 24.68–29.83 dB；ROI 亮度 +0.3~+1.0、RGB 变化 ≤1.5/255（无发灰/过红/压暗）；ROI 锐度 Realistic +3.4%/+9.7%/+13.2%、Original +5.8%/+13.8%/+11.8%；全图 team MAE 0.85(Realistic)/2.86(Original)、wide 0.58/1.85、亮度不变。目视：发片出现细密发丝纹理与收窄定向高光带（girl002 浅蓝发、girl007 黑发白挑染、girl001 银发），脸部光影更立体且肤色保持；10 个 after 日志无 Lumen 警告/编译错误。**限制**：三槽固定 `aim_stand` 低头 + 刘海/眼睑（girl001 护目镜）遮住虹膜 → 眼睛 clear coat/catchlight 目视验收在本批机位不可评（材质编译/连线/挂载已确认）；无 1:1 脸部毛孔专项特写。回归：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_mat -EvidenceSubdir area01_mat` → ok=True（cook 22.8s assets=8673 errors=0 fallbackHits=0；standalone wall 60.76s logical 601.84 kills77 waves76 boss true+dead shots4039 hits655 slots632 unique285 **fallback 0** visualChars3；full audit ok=True 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**；manifest 93,391B/148 tracked；默认启动 `CBJQ_M6_CLOSEUP` 0 行、OpenSR context READY 仍在）。`DefaultEngine.ini`/`DefaultGame.ini`/C++/Area02/`L_M5_DemoLevel_1021` 未改；提交范围仅 `Pipeline/ue/{make_character_derived_textures.py,character_materials.py,rollback_character_materials.py}` + 文档（`Evidence/m6/character_materials/README.md`、`Evidence/m6/README.md` 第 15 节、`HANDOFF_NEXT_SESSION.md`、master plan）；uasset/派生贴图/截图不入 Git。下一步（待用户确认另开）：用同一批近景机位 + Magpie 0.46 Small 对照升级后的材质，判断 DLSS5 NR 是否出现“超出调色/锐化”的收益，再决定是否走带 MV 宿主路线。
> **M6 增量记录（2026-12-26 深夜 路线 2 续：眼部诊断近景 + 升级材质 cc791e5 × 0.46 复测 + 帧级连拍；决策门仍未通过）**：源码仅加默认关闭实验开关 `-CBJQPresetCloseupEye=<非0>`（仅诊断：`GetMesh()->SetVisibility(false,false)` 隐藏 Body 保留 FaceMesh，使三槽低头/刘海/护目镜下的双眼可见；曾试整身后仰/低角度仰拍/旋转 FaceMesh 均失败）与 `-CBJQPresetFrameLog=<path>`（preset 每帧墙钟 ms 输出 + `CBJQ_M6_FRAME_LOG`）；修 `rollback_character_materials.py` 读 `before_mi_state.json` 的 BOM（`utf-8-sig`；回退 `ok=True restored=21`，重拍 before 后 `character_materials.py` 重新应用 `ok=True mis=21`）。眼部：3 槽 × Realistic/Original × before/after（1600×900 HQ No-NR，face ROI (584,234,1016,666)，双眼 ROI (670,380,930,520)）；图 `Evidence/m6/dlss5_nr_external/images_nr_mat/eye_*`、`stats_eye.json`：face MAE Realistic 3.45–3.53 / Original 6.41–7.07；eye ROI MAE 9.15–10.87 / 13.42–15.24，PSNR 21.3–25.0 dB，锐度 −2.2%…+11.2%；after 三槽可见白色角膜高光点+湿润反光，lum_max 221.5–228.8，无 >235 过曝。限制：Realistic girl001 before 眨眼闭眼 vs after 睁眼（动画相位差，不作材质归因）；girl001 游戏内仍被护目镜遮挡。新材质 × 0.46 Small：16 对（slot0/1/2/team × R/O × 900/1080，before=HQ No-NR，after=Magpie 0.46，覆盖层 `1600X900 EXACT` / `1920X1080 EXACT`）；全图 MAE 8.31–14.01 / PSNR 20.70–24.53，ROI MAE 6.45–17.37 / PSNR 22.06–29.11，ROI 锐度 R900 +18.0…+22.9%、R1080 +5.0…+19.5%、O900 −4.0…−7.7%、O1080 −2.0…−10.9%；对照 065f0ad+0.46（`stats_nr_mat.json.old_compare`）全图 MAE 差 ±0.96 内、ROI 有降有升、锐度方向量级相近；覆盖层 avg ms：900R 37.2–39.4（25.4–26.9fps）、900O 21.3–22.4（44.7–46.9）、1080R 47.5–50.5（19.8–21.1）、1080O 27.4–31.3（32.0–36.5）。No-NR 源已含新材质细发丝/毛孔；0.46 仍只是全局偏冷蓝+对比/饱和+锐化（Original 柔化），**没有超出调色+锐化的材质级重绘**；after 截屏偶见鼠标指针（采集伪影）。帧级：帧日志 900R slot1 HQ closeup raw 306 帧 p50 34.4ms（~29.1fps）/ Magpie 281 帧 p50 37.49ms（~26.7fps），覆盖层 37.55ms → 整链约 37.5ms/帧；连拍（覆盖层出现后抓 440×200 ROI）116 帧/4.031s=**28.78fps**（ImageGrab 上限约 29fps，未达 30），眼 ROI 帧间差 p50 1.08 / p95 1.63 / max 7.56（f56→f57 单次瞬态），无持续闪烁/拖影/撕裂/方块；高频脸部闪烁部分未验证。VRAM 沿用 §7.3 Small：900 owned 298.0 MiB / 1080 520.7 MiB。判定：**决策门仍未通过 → 路线 2 暂停：不投带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub）、不写 LmxxfNrBackend；保留 cc791e5 材质升级、OpenSR 主线与 `-Hwrt` opt-in**。回归：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_nr2 -EvidenceSubdir area01_nr2` ok=True（standalone wall 75.9s / logical 602.61 / kills 77 / waves 76 / boss true+dead / shots 3798 / hits 655 / navFallback 0；full audit ok：1493 actors / 1458 mesh / 1660 材质槽 / 43525 实例槽 / 523 unique / fallback 0）；gate 日志 CLOSEUP 0 行、OpenSR context READY=1；manifest 提交前 94,293 B / 153 tracked；证据 `Evidence/m6/dlss5_nr_external/README.md` §9、`images_nr_mat/`、`stats_nr_mat.json`、`stats_eye.json`、`Evidence/m6/area01_nr2/`；脚本/原始素材 `G:\tools_dlss5\`（不入 Git）。

---

## 附录 C：超分后端仲裁层 + AMD FSR 4.1.2 接入（Stage A，2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\upscale_backends\README.md`、`Evidence\m6\README.md` 第 17 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。

- **目标**：在不动默认渲染/玩法/地图的前提下，为 `CBJQUpscale` 增加可切换超分后端仲裁层，并实测 AMD FSR UE 插件在 UE 5.9 / RX 9070 XT 上能否作为 OpenSR 之外的备选。
- **调研结论**：`Friqhers/UpscalerSwitcherDocs` 仅 README、All Rights Reserved、无源码/二进制、不支持 OpenSR → 不采用，仅借鉴“PreDefault/首帧延迟/运行时 CVar 探测/互斥切换/FSR 前缀跨代解析”设计。DLSS 需 NVIDIA 插件模块，本机/工程均无。AMD FSR 4.1.2 包为 MIT；官方只支持 UE 5.3.2–5.8，包内仅 `FSR-530..580`。
- **实现**：`CBJQ/Plugins/CBJQUpscale/Source/CBJQUpscale/Private/CBJQUpscaleArbiter.h/.cpp` 新增 `r.CBJQ.Upscaler=auto|tsr|opensr|fsr|dlss`（默认 `opensr`；`-CBJQUpscaler=` 进程级覆盖）。`OnPostEngineInit` 先禁用所有外部后端并注册 OpenSR SceneViewExtension，首帧 core tick 执行选择：先全关 `r.CBJQ.OpenSR.Enabled`/`r.FidelityFX.FSR*.Enabled`/`r.NGX.DLSS.Enable`，再启用目标；`auto`=DLSS→FSR→OpenSR→TSR；显式不可用回退 TSR + Warning；日志 `CBJQ_UPSCALER backend=...`。`Pipeline/run_preset_shots.ps1` 支持 `-Upscaler`、`-EvidenceSubdir`、`-ExtraArgs` 并在 summary 记录 arbiter；新增 `Pipeline/compare_upscaler_shots.py`。
- **FSR UE 5.9 兼容**：把 5.8 源码装到仓库外 `Engine\Plugins\Marketplace\FSR`，改 `EngineVersion=5.9.0`、`Installed=false`；临时 `CBJQ/Plugins/FSR` 联接 + 临时启用 FSR 后由 UBT 重编（成功，7 模块）。补丁仅存于引擎 Marketplace 副本：补 `FSlateApplication_5_9_0.h`、`FRDGBuilder_5_9_0.h`（5.9 类体 + 版本守卫 5.10），并把 5.9 收紧的受保护/私有 FRDG 成员访问改为空实现/关闭分支。踩坑：对引擎类 `#define private public` 会改变 MSVC 成员修饰名导致 LNK2019，不可用。插件源码/二进制/2.7GB zip 不进 Git。
- **实测**（`Evidence/m6/upscale_backends/`，gitignore）：FSR 两图 ok、exit0、swap failed=0；`LogFSR ... 4.1.2`、`FSR Upscaling provider`、无 OpenSR context；对比 OpenSR 同机位 1423×889：R MAE 4.7559/PSNR 31.14/锐度 394.34 vs 540.61（0.729×）；O MAE 4.0866/PSNR 30.88/锐度 328.85 vs 474.81（0.693×），默认未调 Sharpness。`auto` 加载 FSR 选 `fsr`、未加载选 `opensr`；`fsr` 未安装回退 `tsr` 且无 OpenSR context。
- **回归**：C++ 21/21；`area01_ups` gate ok=True（cook 25.1s assets 8673 errors0 fallbackHits0；standalone step 74.35s logical 600.33 kills77 waves76 boss true/true shots4050 hits655 slots638 fallback0 visualChars3；full audit 1493 actors/1458 mesh/1660 slots/43525 instances/523 unique/fallback 0）；manifest 提交前 94,765 B/153 tracked。默认配置仍 OpenSR 预设 K + TSR 回退；`DefaultEngine.ini`/`DefaultGame.ini`/玩法/Area02/`L_M5_DemoLevel_1021` 未改。
- **后续**：FSR 5.9 补丁属本地实验（随引擎升级需复核）；`auto`/首帧一次性切换不保证完整运行期热切换；DLSS 未安装未测；NR 宿主路线仍维持暂停。



---

## 附录 D：方向 A「保留二次元辨识度的半写实」— 角色生命感 + 材质 V2 + HWRT 展示（2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_life\README.md`、`gap.md`、`Evidence/m6/README.md` 第 18 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。基线 HEAD `eefd4f3`。

- **目标**：让三槽主角和敌人从冻结站桩变成“活人”（待机/呼吸/微小重心晃动/眨眼），皮肤/布料/头发细节再提一档，并出 HWRT 展示机位；只做角色视觉和展示，不改玩法规则、默认灯光/ini、不碰 Area02 与 `L_M5_DemoLevel_1021`，不重导网格/骨架、不覆盖原贴图。
- **盘点结果**：三槽 body 200/331/213 骨、face 各 44 骨，含 16 个 `upperLidMain*`/`lowerLidMain*`/眼/眉/颌/唇骨；**全部 Mesh 无 MorphTarget/BlendShape**；现有动画仅播放 `aim_stand` 1.9667s + face `a_stand01` 2.0s（另有未用 `base_idle01` 4.97–5.37s / `show_idle01` 6.73–7.47s）；敌人 mon005 66 / mon001 67 / boss002 87 骨但无动画资产；服装 11 MI 为原版 diffuse+normal + 常量 roughness .52–.58，无独立鞋/手套/眉睫/口腔槽。
- **实现**：`Source/CBJQ/CBJQCharacterLife.h/.cpp` 提供纯 `EvaluateIdle`/`EvaluateBlink`/`BlinkInterval` + 应用；三槽呼吸周期 3.4/3.7/4.0s（Spine2 0.55°、Spine3 0.35°、Head pitch 0.25° + yaw 0.70°）、重心横向 0.65cm/周期 5.6–6.4s、垂直 1.5mm，t=0 全零；`ACBJQOperativeCharacter::UpdateCharacterLife` 在 Tick prerequisite 后修改已 finalize 的 component-space read buffer，Body 改动后 `UpdateChildTransforms(OnlyUpdateIfUsingSocket)` 让脸/武器跟随；`r.CBJQ.CharacterIdle`/`r.CBJQ.CharacterBlink` 默认 1，支持 `-CBJQCharacterIdle=0`/`-CBJQNoCharacterIdle`/`-CBJQCharacterBlink=0`/`-CBJQNoCharacterBlink`/`-CBJQCharacterIdleTime=<t>`/`-CBJQCharacterBlinkHold`；预设模式冻结相位并写 `CBJQ_CHARACTER_LIFE`。眨眼 3–6s 随机间隔、90ms 闭眼、眼睑骨 ±42°，不缩放眼球；敌人补 `BreathPhase/IdleSwayPhase`（ShieldElite 更慢更稳）。
- **材质 V2**：`Pipeline/ue/make_character_life_textures.py` 生成 18 张新派生图（FaceDetail 叠加/OilMask/PoreFine/BodyPoreFine/HairFine/共享 ClothWeave/LeatherGrain/ClothRough；原贴图/旧 derived_src 未改）；`Pipeline/ue/character_life_materials.py` 导入并建 `M_Char_Skin_V2`（保留 SP_Char_Skin，乘性 detail、油光 rough/spec、双尺度毛孔法线）、`M_Char_Hair_V2`（第二层发丝法线 + Fresnel backlight 0.06，保留 Anisotropy/Tangent）、`M_Char_Outfit_V2`（11 服装 MI 重父，weave/grain 法线 + DetailRough 变化；金属槽仅 rough 变化）；29 MI、0 error；`before_mi_state.json` + `rollback_character_life.py` 实测回滚 29/29 → 重启应用 29/29。
- **证据与指标**（`Evidence/m6/character_life/`，gitignore）：before=cc791e5、after=V2，同机位 1600×900 HQ No-NR 10 对；`metrics_v2.json`：全图 MAE Realistic 0.79–3.50 / PSNR 27.06–45.57，Original 1.79–4.98 / 27.11–40.26；脸 ROI MAE 2.43–4.44 / 4.36–6.08，PSNR 26.20–33.08；ROI RGB 变化 ≤1.32/255（R）、≤1.59/255（O）；ROI 锐度 R −1.7…−9.9%、O +0.3…+2.4%；目视发丝条纹/定向高光更清楚、服装近景细纹、脸部雀斑/油光克制。idle t=0/1/3/6 4 图 + `idle_t0_1_3_6_sheet.jpg`，3 槽 `faceAttached=1/weaponAttached=1`；眨眼 3 槽 open/closed `blink_slots_open_vs_closed.jpg`（ROI MAE 1.83/2.61/1.82、max 202/197/185）；HUD `hud/realtime_hud.png`（默认 OpenSR）+ `hud/realistic_hud.png`。
- **HWRT 展示**：`Pipeline/run_character_life_shots.ps1 -Hq -Hwrt`（进程级 `r.RayTracing=True` + `r.SkinCache.CompileShaders=1`，`-Hq` 用 `-CBJQUpscaler=tsr` 保持 No-NR 软件基线），10 张（2 风格 × slot0/1/2/team/wide）全部 exit0、wall 40.9–41.8s、`Ray tracing is enabled`、无黑屏/错误；vs 软件 Lumen MAE R 3.66–6.43 / PSNR 25.1–32.3，O 5.62–7.82 / 23.9–29.8；`hwrt_metrics.json`、`compare/*_sw_vs_hwrt.jpg`。保持 opt-in，不改默认 ini。
- **回归**：C++ 22/22（新增 `CBJQ.M6.Character.IdlePose`）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_life -EvidenceSubdir area01_life` ok=True（cook assets=8673/0 error/0 fallbackHits；standalone logical 600.32s/kills 77/waves 76/boss true+true/shots 4049/hits 655/materialSlots 639/fallback 0/visualChars 3；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**）；默认日志 3 条 `CBJQ_CHARACTER_LIFE ... preset_frozen=0 idle=1 blink=1`、`CLOSEUP` 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1；manifest 提交前 95,536 B/156 tracked。
- **边界/未做**：无 MorphTarget/专用 blink/breath 片段/敌人骨骼动画/鞋手套眉睫口腔槽；金属槽仅 roughness；`BlinkHold` 仅证据；未做 >30fps 脸部连续闪烁；未改默认 ini/玩法/HUD 逻辑/Area02/`L_M5_DemoLevel_1021`/原贴图/网格/骨架。复跑/回滚见 `Evidence/m6/character_life/README.md` §5。



---

## 附录 E：原版 44 骨面部表情 PSA 导入 + 三槽表情状态机（2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_expression\README.md`、`gap.md`、`Evidence/m6/README.md` 第 19 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。基线 HEAD `6e65bf7`。

- **目标**：导入只读 `G:\cbjq_recon` 中三槽对应的原版 44 骨面部表情 PSA，接入待机/战斗/Boss/受击/胜利状态机；不改玩法规则、默认灯光/ini、不碰 Area02 / `L_M5_DemoLevel_1021`、不重导网格/骨架、不覆盖原贴图。
- **盘点**：`probe_character_expressions.py` 核对 46 个 PSA 全部 44 骨、missing/extra=0；时长 1.93–20.30s；`rest_idle01` 无完整眨眼（girl001/007 0 动骨/0.04°；girl002 10 骨/2.45° 轻微）；`stand01`/多数表情自带眼睑运动（girl001 39.45°/girl002 29.13°/girl007 1.72° 等）；PSA 无 loop 标志，由运行时 `PlayAnimation(anim,bLoop)` 决定。girl002 gacha show02/03 实际路径为 `anims/girl002b/AnimPart00/girl002b_face_gacha_show02/03.psa`。
- **导入**：`Pipeline/ue/import_character_expressions.py`（UE Editor commandlet，沿用 `AnimSequenceFactory + controller.add_bone_curve/set_bone_track_keys`）导入 46/46（girl001 13 / girl002 16 / girl007 17）到 `/Game/CBJQ/Characters/<girl>/Anims/Face/<girl>_dlg_*` 与 `<girl>_gacha_show0N`；uasset 不进 Git。
- **状态机**：`Source/CBJQ/CBJQFaceExpr.h/.cpp`（纯 `DetermineState/Decide/ResolveForced`）+ `CBJQOperativeCharacter::UpdateFaceExpression/NotifyFaceHit` + `CBJQMissionGameMode::ApplyPlayerDamage` 仅视觉通知。默认 `r.CBJQ.FaceExpr=1`，`-CBJQFaceExpr=<name>` 强制，`-CBJQNoFaceExpr`/`off` 关闭。优先级：Preset/Forced > Hit > Victory > Opening > Boss > Combat > IdleLight > Idle。Opening/Preset=`a_stand01`；Idle=`rest_idle01`（blinkProg=1）+ 每 8–15s 随机 4.2s 轻表情（smile01/happy01/doubt01/stand01）；Combat=`serious01`；Boss=`angry01`；Hit=`complain01`/`doubt01` one-shot 2.1s；Victory=`happy01`/`smile01`。非待机全部 `blinkProg=0`，回待机恢复 `=1`（`ApplyToCharacter` 新增 `bAllowProceduralBlink`）。切换=`PlayAnimation` 直接切换（SingleNode，无 crossfade）。
- **证据**（`Evidence/m6/character_expression/`，gitignore）：`grid/` 30 张 Realistic 1600×900 近景（3 槽 × 10 表情）与 3 张 5×2 拼图；`eye_diag/` girl002 6 张 EyeDiag 与 3×2 拼图（无上睑翻转/穿模/高光丢失）；`dynamic/frame1..4.png`（1920×1080）+ `dynamic_frames_sheet.jpg` + `dynamic.log`（503 状态：opening2/combat232/hit41/idle222/boss3/victory3，blinkProg=1 222，无 missing/invalid）+ `dynamic.report.json`（cleared/kills77/logical600.29）。
- **回归**：C++ 23/23（新增 `CBJQ.M6.Character.FaceExpr`；`build_and_test_cpp.ps1` 默认 `ExpectedMinTests=23`）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_expr -EvidenceSubdir area01_expr` ok=True：cook 22.69s assets=8673/errors0/fallbackHits0；standalone 74.05s logical 600.32/kills77/waves76/boss true+true/shots4043/hits655/materialSlots639/fallback0/visualChars3/audioEvents4215/hudPaint6624/vfx24258；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**；默认日志 641 条表达式状态（combat232/idle218/idle_light142/hit41/boss3/victory3/opening2）、blinkProg=1 218、CLOSEUP 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1；manifest 提交前 97,039 B/165 tracked。
- **边界/未做**：表情为原版 44 骨驱动（无 MorphTarget），幅度偏克制；girl001 固定机位眼部被护目镜/刘海遮挡（用 girl002 EyeDiag 验证眼睑联动）；未做 Original 九宫格/动态特写视频；未做 crossfade；auto 10× 60s wall 503 行状态日志偏密；未改默认渲染/ini/玩法/HUD 逻辑/Area02/`L_M5_DemoLevel_1021`。复跑见 `Evidence/m6/character_expression/README.md` §5。



---

## 附录 F：原版 Body 动画导入 + 身体状态机（任务一，2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_bodyanim\README.md`、`gap.md`、`Evidence/m6/README.md` 第 20 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。基线 HEAD `ec89c9a`。

- **目标**：接入只读源中的原版身体 PSA，新增 `r.CBJQ.BodyAnim` 状态机；不改玩法数值/默认渲染/ini/HUD 逻辑/任务、不碰 Area02/`L_M5_DemoLevel_1021`、不重导网格/骨架/贴图。
- **盘点/导入**：`probe_character_body_anims.py` 盘点 main weapon 目录（girl001 127/girl002 120/girl007 107）并比对同槽旧 `aim_stand` 源骨集（全部一致：127/127、120/120、107/107）。源 PSA 携 229/300/232 tracks（含 hair/cloth/Bone_* 等额外骨），工程 Body 骨架 200/331/213；`import_character_body_anims.py` 只接受骨架内 track（added==tracked：109/242/99），导入选中 34 个（12/11/11）到 `/Game/CBJQ/Characters/<girl>/Anims/Body/<girl>_<anim>`，34/34 ok；缺 `ui_shy01`（002/007）、`aim_shoot_add`（002/007），girl001 有 ui_shy01 已导入。
- **状态机**：`CBJQBodyAnim.h/.cpp`（纯 `DetermineState/Decide/ResolveForced`）+ `ACBJQOperativeCharacter::UpdateBodyAnimation`；默认 `r.CBJQ.BodyAnim=1`，`-CBJQBodyAnim=<name>` 强制，`-CBJQNoBodyAnim`/`off|0` 关闭回旧 aim_stand。优先级 Preset/Forced > Reload > Shoot > Victory > Opening > Boss > Combat > Idle；Idle=base_idle01/02 交替（bodyProg=0）；Combat/Boss=新 aim_stand（bodyProg=1）；Shoot=开火 0.35s shoot_stand（bodyProg=0；不叠加 aim_shoot_add，SingleNode 无 additive 槽）；Reload=`bIsReloading`→reloadstand（玩法有换弹）；Victory=show_victory_stand（bodyProg=0）；Preset=旧 aim_stand 冻结（bodyProg=0）；Opening=旧 aim_stand（bodyProg=1）。`ApplyToCharacter` 新增 `bAllowBodyProcedural`，真实 Body 动画关闭程序化 Body idle，Combat/Boss 恢复；Face 状态机/眨眼规则不动。
- **证据**（`Evidence/m6/character_bodyanim/`，gitignore）：9 张 1600×900 近景帧（3 槽 × base_idle01/shoot_stand/show_victory_stand，`-CBJQPresetCloseup=slotN -CBJQBodyAnim=<state>`，全 `state=preset_forced bodyProg=0`，faceAttached=1/weaponAttached=1/handSocket=1）+ `body_states_girls_3x3.jpg`；`frames/preset_default_test` 验证默认 preset 旧 `aim_stand` bodyProg=0；`dynamic.log` 1055 行（idle347/shoot296/combat275/reload128/boss4/victory3/opening2；aim_stand281/base_idle01 164/base_idle02 183/shoot_stand296/reloadstand128/show_victory_stand3；bodyProg1 281；missing/invalid 0），report cleared/kills77/logical602.19；gate 日志 1064 行（idle367/shoot296/combat266/reload128/victory3/opening2/boss2；bodyProg1 270）。
- **回归**：C++ 24/24（新增 `CBJQ.M6.Character.BodyAnim`；`build_and_test_cpp.ps1` 默认 `ExpectedMinTests=24`）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_body -EvidenceSubdir area01_body` ok=True：cook 22.97s assets=8673/errors0/fallbackHits0；standalone 74.17s logical600.30/kills77/waves76/boss true+true/shots4041/hits655/materialSlots637/fallback0/visualChars3/audioEvents4213/hudPaint6626/vfx24246；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**；默认 ANIM_MISSING=0/INVALID=0、CLOSEUP 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1；manifest 提交前 97,693 B/169 tracked。
- **边界**：源骨集多于裁剪骨架（实际 track 109/242/99）；未导入其他武器/变体；bunker/run_pose 仅核对/导入未硬接；无 crossfade/移动技能 Body；10× auto 日志偏多未节流；girl002/007 无 ui_shy01。复跑见 `Evidence/m6/character_bodyanim/README.md` §4。



---

## 附录 G：眼部材质 V3 + 微扫视状态机（任务二，2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_eye_v3\README.md`、`gap.md`、`Evidence/m6/README.md` 第 21 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。基线 HEAD 335faa1。

- **目标**：原版眼骨/贴图基础上的眼部材质 V3（limbus/巩膜边缘/泪线湿润，抑制过强 Catchlight），并新增 `r.CBJQ.EyeSaccade` 微扫视；不改玩法/默认渲染/ini/HUD 逻辑/任务，不碰 Area02/`L_M5_DemoLevel_1021`，不重导网格/骨架/原贴图。
- **探针**：`probe_character_eye_v3.py` → `probe_eye.json`/`gap.md`：眼骨 `EyeJoint/IrisJoint/PupilJoint L/R` + 眼睑；eye 最大旋转 rest_idle01 0.036/0/0°，girl001 light 0.036°，girl002 happy01 0°（其余 light 2.921°），girl007 light 全 13.553°，legacy a_stand01 0.70–9.85°。白名单：girl001 四 light + rest；girl002 happy01 + rest；girl007 仅 rest。
- **贴图/材质**：`make_character_eye_v3_textures.py`（6 PNG：`T_Char_<girl>_EyeDetail_d`、`T_Char_<girl>_EyeWetMask_r`）→ `character_eye_v3_materials.py`：`M_Char_Eye_V3`（CLEAR_COAT；ClearCoat .6/.06；Specular .85+Wet×.10；IrisGlow .06；CatchlightStrength .10→.02；UV 视差 Fresnel×ParallaxStrength .5×.06；DetailStrength .65；WetStrength .35）；3 MI 重挂（6/6 导入，apply_report ok/errors=0）；`rollback_character_eye_v3.py` 回滚 ok/restored=3（before_mi_state.json）。修复：首版 UV 视差 `Subtract(float2,float3)` 编译错 → MI 回退默认灰材质；改 `AppendVector(0.5,0.5)` 后 master+3 MI 编译 0 报错。
- **微扫视**：`CBJQEyeV3.h/.cpp` + `CBJQCharacterLife::ApplyToCharacter`（新增 `bAllowEyeSaccade/EyeYawDeg/EyePitchDeg`，对 `EyeJoint_L/R` 子树施加同一世界轴 Delta：`FQuat(UpCS,yaw)*FQuat(RightCS,pitch)`）+ `ACBJQOperativeCharacter::UpdateCharacterLife` 调用/日志 `CBJQ_EYE_SACCADE`。yaw ≤±1.6°、pitch ≤±0.6°、1–4s 哈希间隔、index 0 与每 index%3==2 回零；状态/预设/强制/战斗/受击等一律关。
- **证据**（`Evidence/m6/character_eye_v3/`，gitignore）：before（rollback 后）/after（reapply 后）各 12 张（3 slot×2 style×2 res，`-Hq -EyeDiag -Closeup slotN`，全 ok）；眼 ROI MAE 1.15–7.52（1600）/1.24–5.00（1080），PSNR 25.13–42.87 dB；过曝 0→0；高光 3→0/6→2/3→2/7→4/1→0；lum_max 多数下降；face MAE 0.68–6.71；strip 对照与 stats_eye_v3.json。实时微扫视：saccade_live.log 148 行（en1 105：idle 93 + idle_light 12；en0 43）+ saccade_frames/frame_01..16.png（HUD ENEMIES 0 idle 帧）。
- **回归**：C++ 25/25（新增 `CBJQ.M6.Character.EyeSaccade`，`ExpectedMinTests` 25 同步 build_and_test_cpp.ps1/run_m6_gate.ps1）；gate `area01_eye` ok=True：cook 25.31s assets=8673/0 error/0 fallbackHits；standalone 74.47s logical 600.45s kills 77 waves 76 boss true+true shots 4041 hits 655 materialSlots 637 fallback 0 audio 4214 hudPaint 6576 vfx 24246；audit 1493 actors/1458 mesh/1660 槽/43525 实例/523 unique/fallback 0；日志 `CBJQ_EYE_SACCADE` 811 行（en1 586：idle 501 + idle_light 85；en0 225：combat 166/idle_light 52/boss 3/opening 2/hit 2；15 目标；interval 1.0–4.0；按槽 237/181/168）、FACE 631、BODY_ANIM 1058、LIFE 3、CLOSEUP 0、backend=opensr、OpenSR context 1、compile fail 0；manifest 提交前 98,619 B/173 tracked。
- **边界**：preset/强制表情恒 enable=0；只转 EyeJoint 子树；Detail/Wet 程序化派生非原版美术贴图；无折射/视差深度；saccade 阶跃无缓动；实时第三人称远景眼动不可目视（日志+单测确认）。复跑见 `Evidence/m6/character_eye_v3/README.md` §6。



---

## 附录 H：表情/身体动画 crossfade + 展示表情接入（任务一，2026-12-27）

> 详见 `Evidence/m6/character_blend/README.md`、`Evidence/m6/README.md` §22、`HANDOFF_NEXT_SESSION.md` 顶部。

- **方案**：UE 5.9 SingleNode 无 blend API，不引入 AnimBP；`CBJQAnimBlend`（Face/Body 0.20s；`r.CBJQ.AnimBlend` 默认 1、`-CBJQNoAnimBlend`）在角色 Tick 对 CS 逐骨 Slerp/Lerp 混合上一帧快照与新姿态；`ApplyAnimBlends` 在 `ApplyToCharacter` 前；结束自动清快照。
- **接入**：Face/Body 正常状态切换触发（含 Shoot→aim_stand）；预设/强制瞬间冻结；blinkProg/EyeSaccade/程序化 Body idle 不变；日志 `blend=` + `CBJQ_ANIM_BLEND`；探针 `-CBJQAnimBlendProbe` + `-CBJQFaceExprProbeFrom`/`-CBJQBodyAnimProbeFrom`（SetPosition 0.3s，仅证据）。
- **展示表情**：16 张静帧目视不可区分语义（遮眼/仅嘴眉微差）→ 全部 forced-only，不进随机池；缺口 gacha_show02/03 缺 girl001、sluggish_idle01 仅 girl002、satisfy/snacks_idle01 仅 girl007。
- **证据**：showcase 16 张 ok；transitions 26 张 1600×900 slot1 ok（before/0.25/0.5 + probe000/100），无 T-pose/撕裂。
- **回归**：C++ 26/26（`CBJQ.M6.Character.AnimBlend`）；gate `area01_blend` ok：cook 8673/0 error/0 fallbackHits；standalone 73.3s logical 600.30s kills 77 shots 4001 hits 655 fallback 0；audit 1660 槽/43525 实例/fallback 0；`CBJQ_ANIM_BLEND` 3288（begin 1694/end 1594）；ANIM_MISSING/INVALID=0；backend=opensr；manifest 99,732 B/181 tracked（提交前）。
- **边界**：CS 分量空间混合；旧姿态冻结插值；无 local/additive/curve/AnimBP；探针仅证据。



---

## 附录 I：服装材质 V3 — 织物 Cloth + 真金属（任务二，2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_outfit_v3\README.md`、`gap.md`、`Evidence/m6/README.md` 第 23 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。

- **分类**（`gap.md`）：织物 7 = girl001 body01/body02、girl002 body01/body02/body03、girl007 body01/body02；金属 2 = girl002/girl007 body01_metal；皮革 2 = girl001 part01_inst/part01_inst_2（保持 `M_Char_Outfit_V2` 不动）。
- **Cloth**：`M_Char_Outfit_Cloth`（MSM_CLOTH）：BaseColor=Diffuse×Tint；FuzzColor=BaseColor×FuzzBoost 1.15→`MP_SubsurfaceColor`；ClothWeight 0.45→`MP_CustomData0`；Roughness 0.55×lerp(1,2·DetailRoughTex.R,DetailRoughStrength 0.32)；Specular 0.45；Normal=normalize(NormalTex+tiled(DetailNormalTex,DetailTiling 4.2)×DetailNormalStrength 0.38)。源码确认：`ShadingModels.ush` FuzzColor=SubsurfaceData.rgb、Cloth=CustomData.a；`Material.cpp` MSM_Cloth 激活 SubsurfaceColor/CustomData0。
- **Metal**：`M_Char_Outfit_Metal`（DefaultLit）：Desaturate(Diffuse×Tint, DesatAmount 0.62)×Brightness 1.12；Metallic 0.95；Roughness=RoughMin 0.25 + MetalRoughTex.R×RoughSpan 0.20（派生 3 张 512 拉丝噪声 PNG，mean 0.5169/0.4977/0.5059，roughness 0.2537–0.4438）；Specular 0.50；Normal=原 NormalTex。
- **脚本**：`Pipeline/ue/make_outfit_v3_textures.py`、`Pipeline/ue/character_outfit_v3_materials.py`、`Pipeline/ue/rollback_character_outfit_v3.py`、`Pipeline/analyze_outfit_v3.py`。apply_report ok=true/errors=0/warnings=0/captured=11/updated=9/untouched_leather=2/imported=3；rollback ok/restored=11/errors=0；reapply ok/errors=0；`Failed to compile` 0。
- **证据/指标**：`Evidence/m6/character_outfit_v3/{before,after,compare}`，16 张 1600×900 HQ No-NR（Realistic/Original × slot0/1/2/team，ok=True wall 24.8–25.5s）。ROI（中央 50%×87%）MAE 1.03–7.19 / PSNR 23.18–40.64 dB；全图 MAE 1.01–5.19；ROI RGB 漂移 ≤2/255（slot1 蓝/绿 -2.18/-2.38/-2.43 略超）；过曝≥250 0→0（织物/team）与 0→30/185（R slot1/2）、0→18/120（O slot1/2）；目视织物高光更柔、金属有高光点、皮革不变、无黑面/fallback。
- **回归**：C++ 26/26；gate `area01_cloth` ok=True：cook 24.61s（8673/0/0）、standalone 74.12s logical 600.88s kills 77 waves 76 boss true+true shots 4041 hits 655 materialSlots 637 fallback 0 audio 4214 hudPaint 6624 vfx 24246、audit 1493 actors/1458 mesh/1660 槽/43525 实例/523 unique/fallback 0、`Failed to compile` 0、FACE 650、BODY_ANIM 1061、ANIM_BLEND 3306、LIFE 3、CLOSEUP 0、EYE_SACCADE 814、ANIM_MISSING/INVALID 0、backend=opensr、OpenSR context 1；gate manifest 100,124 B/184 tracked（提交后回填）。
- **边界**：Fuzz 无独立贴图；金属贴图每 girl 1 张；无金属刷纹法线/各向异性；皮革未另建 master；前后对比用 TSR（No-NR 口径）非 OpenSR；整幅视觉变化偏细微；未改网格/骨骼/键位/轮廓/原贴图/默认灯光/ini/OpenSR/FSR/玩法/HUD/任务/Area02/`L_M5_DemoLevel_1021`。



---

## 附录 J：展示图补全 — Original 九宫格 + 身体状态 + 两风格展示/HUD（任务三，2026-12-27）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_grid\README.md`、`Evidence/m6/README.md` 第 24 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。

- **产物**（`Evidence/m6/character_grid/`，gitignore）：`original_expr/girl00{1,2,7}_expressions_5x2_original.jpg`（30 张 1600×900，`-Style 1 -Hq -Closeup slotN -FaceExpr <expr>`，stand01/smile01/happy01/angry01/complain01 | doubt01/serious01/talk01/rest_idle01/amaze）；`original_body/body_states_girls_3x3_original.jpg`（9 张：idle/base_idle01、shoot/shoot_stand、victory/show_victory_stand）；`showcase/` 10 张（R/O × team_idle、team_victory、wide、gacha_show01 slot1/2）+ `_showcase_all.jpg`；`hud/hud_realistic_opensr.png`；`_verify_all_v1.jpg`；`stats.json`（ok=True、entries=55、shots=50、shotsOk=50、bad=[]）。
- **HUD**：非 preset auto 实机（`-CBJQAuto -CBJQTimeScale=10 -CBJQHudShot=`，默认 OpenSR）：report ok=true、logicalSeconds 602.70、kills 77、hudPaintCount 6112、materialFallbackCount 0、hudShotLog 1；日志 backend=opensr、OpenSR context READY 1、FACE 637、BODY_ANIM 1058、ANIM_BLEND 3263、ANIM_MISSING/INVALID 0、compile fail 0、默认表情/身体开。
- **检查**：50/50 ok、无黑面/fallback/缺失动画；身体三态差异清晰；Original 表情差异偏细微（girl001 护目镜、girl002/007 刘海遮眼）。
- **回归**：C++ 26/26（无改动）；gate `area01_grid` ok=True：cook 23.04s（8673/0/0）、standalone 74.17s logical 600.85s kills 77 waves 76 shots 4040 hits 655 materialSlots 635 fallback 0 audio 4213 hudPaint 6617 vfx 24240、audit 1493/1458/1660/43525/523/fallback 0、日志 FACE 636、BODY 1059、BLEND 3266、LIFE 3、CLOSEUP 0、EYE 793、ANIM_MISSING/INVALID 0、backend=opensr、OpenSR context 1；gate manifest 100,705 B/188 tracked。
- **缺口**：Original HUD 未拍；gacha 仅 slot1/2；team 为 preset 冻结姿态；展示表情 b_stand01/c_stand01/satisfy/snacks_idle01/sluggish_idle01 未入本轮拼图。新增 `Pipeline/build_character_grid.py`；未改 C++/玩法/默认灯光/ini/Area02/`L_M5_DemoLevel_1021`。



---

## 附录 K：girl002 Body 动画长发塌陷修复（2026-12-28）

> 详细记录见 `G:\CBJQ_UE5\Evidence\m6\character_hairfix\README.md`、`gap.md`、`Evidence/m6/README.md` 第 25 节、`HANDOFF_NEXT_SESSION.md` 顶部条目。基线 HEAD 438da26。

- **根因**：girl002 新导入 Body 资产（`girl002a_wp01a_*`，源 300 track）中 80 条头发骨 track（79 `Bone_lod0_hair*` + `hair_bone`）整段零位（pos=(0,0,0)、quat=(0,0,0,-1)），旧导入当合法本地变换写入 → 80 根长发骨塌到头骨。骨架 331（31 骨不在 PSA、58 track 未知、接受 242）；头发相关 106（79 lod0_hair + 26 `Bone_girl002_Head_*` + hair_bone）；`show_idle01/show_stand01` 与 `a_stand01/b_stand01/b1_stand01/001_base_reloadstand` 有真实 hair 值（pos mean 7.805–7.812、maxRot 40.07°/99.77°）；其他变体 332/357/217 骨与 `girl002b` 不匹配未用。preset 长发正常因用旧 FBX 路线 `girl002_wp01a_aim_stand`。girl001 零位 hair 33（base_run_pose_b_add）、girl007 35。
- **修法**：`Pipeline/ue/import_character_body_anims.py` 新增 `is_hair_track_name()` + `is_collapsed_hair_track()`（全帧零位才跳过）→ 塌陷 hair track 不写入，骨架保持 ref pose；重导 34/34 ok/errors 0：girl002 主 clip skippedHair=80 → added/tracked 162（原 242），show_idle01/show_stand01 skipped 1 → 241；girl001 base_run_pose_b_add 33→108；girl007 35→99。新增 `Pipeline/ue/probe_character_hair_fix.py`、`Pipeline/analyze_hairfix.py`。
- **验证**：21 张 1600×900 HQ 对照（Realistic 三槽×{aim_stand,base_idle01,shoot_stand,show_victory_stand} + team×2；Original 三槽×{aim_stand,base_idle01} + team）全 ok=True（3 张首次 D3D12 backbuffer 8×8 截屏崩重拍成功）。girl002 hair ROI 蓝色占比：aim 基线 0.4748；修前 idle/shoot/victory 0.4089/0.4154/0.4396 → 修后 0.4804/0.4801/0.4897；slot0 0.2908/0.2645/0.2964；slot2 0.3552/0.4000/0.3658；Original slot1 0.3748；`compare/girl002_old3_baseline_fixed3.jpg` 目视恢复。
- **回归**：C++ 26/26；gate `area01_hair` ok=True：cook 29.58s（8673/0/0）、standalone 77.28s logical 601.39s kills 77 waves 76 boss true+true shots 3880 hits 655 materialSlots 636 fallback 0 audio 4052 hudPaint 6409 vfx 23280、audit 1493/1458/1660/43525/523/fallback 0、`Failed to compile` 0、FACE 636、BODY_ANIM 1067、ANIM_BLEND 3284、LIFE 3、CLOSEUP 0、EYE_SACCADE 805、MISSING/INVALID 0、backend=opensr、OpenSR context 1；gate manifest 101,021 B/189 tracked。
- **边界**：头发在无真实 hair 动画的 clip 中保持 ref pose（无逐帧摆动）；未改网格/骨架/原贴图/玩法/默认灯光/ini/OpenSR/FSR/Area02/`L_M5_DemoLevel_1021`；旧 `character_bodyanim` 文档的 added 数未回改。
