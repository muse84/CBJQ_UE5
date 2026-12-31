# ROADMAP — 现状、缺口与候选方向（2026-12-31）

> 依据：`HANDOFF_NEXT_SESSION.md` 顶部、`Evidence/m6/README.md` §26–§45、`Evidence/m6/asset_id_map/gaps.md`。
> 数值口径：C++ 单测 50/50；gate 通过（login / main / area01_skills）；auto10 10/10 cleared。

## 已完成（M1–M6，按时间）

- **M1–M5（基线）**：10 角色 26 时装、Area01 任务可通关、武器 4 族、五官派生 182 张贴图、house_girl001 已接入。
- **M6 资产与数据**：30 个技能 SkillInfo 对齐（29 verified + 1 占位 1020301 已由技能 C 修复）、Support 图标 10 张、动画 290 条、UI 资产 50、icon_src 196。
- **M6 技能动画**：30/30 技能 AnimMontage（10 角色 × N/B/S），多段复合 montage（12 个多段），girl001 真值时长对齐（0.9667 / 4.2333 / 0.7808s），技能 VFX 时间点跟 montage 对齐；20 套时装骨架与角色不同 → 自动回退时间轴（`CBJQ_SKILL_ANIM_SKELETON_MISMATCH`）。
- **M6 技能 C 档（对照技能文案表）**：audit 30 条 → A 一致 17 / B 修复 4 / C 数据缺 9；修复 girl020 Normal 蓄法三段、girl001 Support、girl001a Support、girl002a Normal 五段连发。
- **M6 登录/启动页**：原版 LOGO、底图、26 个版本 Spine 3.8 动画（内嵌 spine-cpp 3.8），点击进入、←/→ 切版本；离线登录表单已降级到 `-CBJQFullLogin`；26 版本底图垫底；fix3–fix7 修了重绘、缓存生命周期崩溃、切版本不播、鼠标命中（SetVisibility Visible）、去静态版本。
- **M6 主界面 v1→v8**：`L_Main` 从占位框到还原原版：umg_main 控件树 dump（543 行坐标/brush/文本）、136 张原版 Frames sprite、原版背景、原版图标与字体（TTF 以 FCompositeFont 加载）、umg_role/umg_setup 面板重建、PaperSprite 精确 UV 切图（15577 条，131/131 像素一致）、MainMap Entry_01/Entry_06 场景数据驱动 PPV/灯色、3D 看板角色全身入画。
- **M6 材质/渲染**：Eye V4 默认开；R1-C 皮肤弱档（默认关）；506 个原版 MIC 全量 dump + 对照；R1-D SkinD 试点（默认关）。
- **M6 工具链**：CUE4Parse 探针（`Pipeline/v5_probe`）；Blender 无头管线（`D:\tools\blender-5.2.6`，PSK/PSA 导入 + Cycles HIP，2K 128spp ~12s）；`run_main_gate.ps1` 等 gate。

## 已知缺口

### 玩法/内容
- 20 套时装没有专属技能动作（骨架不一致），放技能回退旧时间轴；要补齐需重定向/按时装骨架重导。
- 技能 C 档未修 9 项：6 个 Burst 的 Curtail `_skip` PSA 在 recon 中不存在；girl007 Support「黑暗蔓延」无位移/dodge 源；girl001b Burst 12.0s 偏长无真值；girl007a Normal 缺蓄力段判定。
- house 场景：21 个场景数据层齐，仅 girl001 导入；20 个 house 场景未导（G020）。
- 原版 UI 缺口：原版头像（G039，需 PAK_Game_UI cutsprite）、HUD（G040）；主界面好友/编队/DLC 卡/Banner 卡/小标记未接；WidgetAnimation 关键帧只做了近似（0.16s 滑入）；设置面板部分为静态信息行。
- 其它 asset gaps（共 46 条，详见 `Evidence/m6/asset_id_map/gaps.md`）：other_character 18、house_unlock 13、anim 3（G041–G043）、audio 2、ref 1（G044）、skill 1（已修）。
- 主界面未开放入口（任务/背包/图鉴/商城/抽卡/公告/邮件等）仍是占位；货币/昵称/等级占位；house/任务返回未回 L_Main。

### 渲染/场景
- 大厅仍是 2D 背景平面 + 3D 看板，不是原版 MainMap 的 26 子关卡 3D 房间；子关卡激活逻辑/MID/Sequence 未 dump；FOV 保持 38（原版 15 未套用）。
- 原版材质完整体系（toon shading、描边、头发各向异性、Ramp/SSS）未全部落地；R1-B/C/D 仍是试点开关；MainGirl 2D CG 自带人物与 3D 看板冲突未启用。
- 登录页：Spine 特殊混合模式（additive/multiply/screen ~2.7% slot）未实现；相机动画为近似推拉；Spine 数据/图集从 `Evidence/` 本地读盘，未打包进 Content。
- FSR 退出期偶发 `EXCEPTION_ACCESS_VIOLATION 0x3d8`（3 次中 1 次），默认后端 OpenSR 无此问题；DLSS-NR 外部实验暂停（附录 Z，引擎目录已清理）。

### 工程/资料
- master plan 附录 L–AE 已收录在 `docs/MASTER_PLAN_APPENDIX_L-AE.md`；更早的附录 A–K 与正文不在本仓库内。
- 二进制资产与截图不在 Git（见 `LOCAL_ENV.md`），克隆仓库不能直接运行。

## 候选下一步（按建议优先级）

1. **登录页收尾/发布化**：Spine 资源搬进 Content 可打包路径、补特殊混合模式、相机动画从原版数据取；修 FSR 退出崩溃（fsr_retry 复跑收集 dump）。
2. **主界面继续还原**：3D 大厅房间（MainMap 子关卡/灯光 dump 重建）、未开放入口接真实功能或原版提示、WidgetAnimation 关键帧实现、好友/编队/DLC 卡补齐。
3. **UI 缺口**：HUD 原版化、原版头像 cutsprite（G039）、Support 图标 HUD 槽、公告/邮件底板。
4. **时装技能动作**：20 套时装重定向（UE IK Retargeter 或 Blender 辅助）或接受回退；技能 C 档 9 项在拿到原版 montage 数据后再修。
5. **house 场景批量**：20 个 house 场景（G020）按 girl001 流程导入。
6. **渲染提升**：把 506 MIC 对照结果逐项落地（描边/头发/SSS/Emissive）、Lumen/后处理、用 Blender 出展板与 QA 接触表。
7. **验收与发布**：自动 gate 全覆盖、打包（当前仅 `-game` 模式）、README/文档同步。

## 关键文件索引

- 最新状态：`HANDOFF_NEXT_SESSION.md` 顶部
- 进展日志：`Evidence/m6/README.md`（§40 技能动画、§41 A/B、§42 C、§43 登录、§44 Blender、§45 主界面）
- 缺口表：`Evidence/m6/asset_id_map/gaps.md`
- 技能审计：`Evidence/m6/skill_anim_c/audit.json`、`gap.md`
- 登录：`Evidence/m6/login/fix7/{versions.md,report.json}`、`fix6/report.json`
- 主界面：`Evidence/m6/mainmenu/v8/{orig_scene.md,sprite_uv_report.json}`、`v5/dump_probe.md`
- 材质：`Evidence/m6/materials/{compare_full.md,orig_mi.json}`
- 测试：`CBJQ/Source/CBJQ/CBJQTests.cpp`（`ExpectedMinTests=50`）
