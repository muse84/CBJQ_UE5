# 规划简报：UE5《尘白禁区》单机复刻工程（G:\CBJQ_UE5）

你是外部规划顾问（GPT）。请先通读本简报，再按文末「输出要求」给出规划。工程由另一个 AI 代理（总控+worker）在本机执行，你只需输出规划/任务单草案，不要假设能访问本机文件。

## 0. 项目一句话
用 UE 5.9 C++ 复刻《尘白禁区》（Snowbreak: Containment Zone）的单机离线体验：自有 UE 工程 G:\CBJQ_UE5，资产从本机只读的官方客户端解包（G:\cbjq_recon、D:\cbjq 只读）后导入；不连接官方服务器。

## 1. 硬规则（必须遵守，规划不能违背）
- 不改玩法数值/SkillInfo 真值、默认灯光、默认 ini、OpenSR/FSR 配置；不碰 area02 / L_M5_DemoLevel_1021。
- 源材料 G:\cbjq_recon、D:\cbjq 只读，不重导已有网格/骨架/贴图（除非明确新任务）。
- uasset / 大图 / probe dump 不入 Git；Git 只存源码/脚本/配置/文档。
- 术语：**角色 = UnitId**（10 个：girl001 安卡希雅 / girl001a 辉夜 / girl001b 时之重奏 / girl002 里芙 / girl002a 狂猎 / girl002b 无限之视 / girl007 琴诺 / girl007a 悖谬 / girl020 卜卜-小天师 / girl020a 卜卜-灵鉴）；**时装 = outfit**（26 套）。不写“皮肤/变体/换肤”。
- 效果类任务（视觉/UI/渲染/动画/场景）需要多轮看图迭代；worker 完成后发摘要给总控审图再决定下一轮。
- 每个任务前先给 3–6 步计划；有步数预算；以自动化 gate（UE 无头 -game 跑完任务并检日志/截图）+ C++ 单测（当前 49 项）保底。
- 当前可用的 worker：UE 工程会话（可跑 UE、Blender、Python、CUE4Parse 解包）。

## 2. 当前状态（2026-12-30 深夜）
- HEAD = 6d10072（master，工作区干净；另有 1 个进行中任务：登录页点击修复 + 剔除静态登录版本，未提交）。
- 已完成能力（详见下方 README §40–45 与 HANDOFF）：
  1) 10 角色 × 26 时装可换装、3D 身体/脸/头发/武器 4 族；Area01 主线关卡 L_M5_Mission 可自动通关（77 kills / 76 waves，-CBJQAuto/-CBJQTimeScale 10）。
  2) 30 项技能动画：37 条 AnimSequence + 30 个 AnimMontage（Normal/Burst/Support），C++ 播放（r.CBJQ.SkillAnim=1），多段拼接、VFX 时机对齐 montage；20 套非 unit 时装因骨架不同放技能回退旧时间轴（检测+保护）。
  3) 启动页：原版美术（原版底图 + Spine 3.8 动画 26 版本 + 原版 LOGO，←/→ 切换）+ 点击进入游戏；fix7 正在做（点击命中 bug + 去静态版本）。
  4) 主界面 L_Main（v8）：原版 UI 布局/图集图标/背景、角色多角色多时装看板、角色面板/设置面板按原版 UMG dump 重建、原版场景 PPV/灯色数据驱动、SkinD 试点（默认关）。
  5) 写实皮肤/眼睛：R1 系列（Eye V4 默认开，SkinC 弱档默认关，SkinD 试点默认关）。
  6) 工具：Blender 5.2.6 无头渲染（D:\tools\blender-5.2.6，HIP 2K ~12s）；CUE4Parse 探针（D:\cbjq pak）；G:\cbjq_recon 全量解包数据（脚本/文本/PSA/PSK）。
  7) 2 个自动化 gate：area01_skills（技能+任务）、run_login_gate / run_main_gate。

## 3. 未完成/缺口清单（规划的主要输入）
- 技能动画 C 档 9 项 gap：6 个 Burst 的 Curtail skip PSA 缺失；girl007 Support「黑暗蔓延」无 dodge PSA；girl001b Burst 12s 偏长无真值；girl007a Normal 仅放置段缺蓄力段。
- 20 套时装技能动作缺失（骨架不一致，需要重定向/重导方案）。
- 主界面/大厅：原版子关卡激活逻辑、MID、Sequence 未 dump；FOV 仍 38（原版 15）；WidgetAnimation 仅近似；角色面板无 3D 预览；公告/邮件底板偏白；未开放入口（任务/背包/图鉴/商城/抽卡/新任务/公告/邮件等）无功能；MainGirl CG 备用背景；玩家昵称/等级/货币占位。
- 材质 B 类未做：waterStains 湿身、SkinMap 粗糙度、Emissive/SpecularRawScale 8.0、描边曲线、头发各向异性等；R1-C/R1-D 默认关。
- 登录：原版 Spine 特殊混合模式（additive/multiply/screen 153/5651 slot）未做；Spine 数据运行时从 Evidence 磁盘读（发布需打包）；相机推拉近似。
- House：21 个 house 场景仅 girl001 已导，20 个未导（G020，需 DormGeoExtract+DormMatExtract+DormTexExport 逐场景）；house 动画（G041）未导。
- 资产缺口（asset_id_map gaps.md）：原版头像 G039（需 PAK_Game_UI cutsprite）、HUD G040、音频 2 条、技能 1020301 占位、G042 PSA 5743 条、G043 montage、G045 光照、G046 21/23 张、girl001 视频贴图 G021–23。
- 其他：FSR 退出阶段偶发 EXCEPTION_ACCESS_VIOLATION 0x3d8（每 3 次约 1 次，默认后端 OpenSR）；1× 实时性能实测未做；战斗/任务演出（剧情/台词/镜头）未做；主菜单各系统（抽卡/商城/背包等）未做。

## 4. 工程规则与协作方式（供你写任务单时用）
- 总控（规划窗口）只读盘、审图、发任务；worker 执行并提交；每轮 commit + 文档（Evidence/m6/README.md 新节、HANDOFF_NEXT_SESSION.md 顶部、master plan 附录）。
- 任务单格式：目标/背景事实→步骤（含先给 3–6 步计划）→验证数字（测试/gate/截图）→文档/commit→约束→（多轮类）触发条款。

## 5. 附：git 最近提交
6d10072 Materials v8 #3 full: 506 original MIC dump (10 units + 26 outfits + CommonFace) with summary/compare_full; R1-D SkinD lobby skin pilot (Specular 0.62, SSS 0.82, OilSpecBoost_body 0.12) behind default-off r.CBJQ.PilotSkinD / -CBJQPilotSkinD, before/after after_skin_d.png; README 45.7.2
5971e50 Main UI v8 #4: PaperSprite exact UV sprite table + cut_mainui_uv.py (exact BakedSourceUV/Dimension cuts from Mainnew2 atlas; legacy connected-component kept as fallback); README 45.8 docs
3c32759 Materials v8 #3: dump original character/outfit MaterialInstanceConstant params (orig_mi.json, compare.md) and compare with R1 series/Eye V4; README 45.7.1 docs
90cbd19 Main menu v8: L_Main lighting/PPV data-driven from original MainMap/Entry_01/Entry_06 dumps (bias 0.25, vignette 0.30, bloom 0.10/threshold 0.75, contrast 1.29, indirect lighting, warm sun/cool sky light colours); README 45.7 docs
5a1a981 Login fix6: fix switch crash (PreparedLoader moved into FEntity/FImpl, Atlas dtor valid loader) + frozen cached versions (Restart() resets animation on cache hit); generation-checked async finalize; cancel in-flight on switch; LRU protects active/finalizing; switch interval/repeats hook; README 43.7.3 docs
a1ae69e Login fix5 docs: README 43.7.2, HANDOFF, plan AE.16
8506772 Login fix5: move preload decode off game thread (ThreadPool PNG decode via DecompressImage, FCBJQSpinePrepared/LoadPrepared), game-thread finalize split over 2 frames (bg texture, then Spine+cache), perf frame_max_ms
88e1f13 Login fix4 docs: README 43.7.1, HANDOFF, plan AE.15
b9c5476 Login fix4: LRU cache + neighbor preload (cached switch 0-0.1ms), 60fps cap on login screen (-CBJQLoginUncapped) restored on leave, HUD screenshot retry before quit, -CBJQLoginSwitchSeq test hook
054b82d Login fix3 docs: README 43.7, HANDOFF, plan AE.14
42ccc64 Login fix3: per-frame Paint invalidation in NativeTick (Spine was only repainted on input events), perf/load/switch logging, rename MainWidget local helpers to avoid unity-build clash, login shots -ShotDelay
d00153c Login shade fix2 docs: README 43.6, HANDOFF, plan AE.13
e23ade6 Login shade fix2: single MakeGradient horizontal shade (0.34->0 at 640px) replaces 28 stepped boxes; bottom bar becomes 120px gradient (0->0.20); removes vertical banding and brightens the original art
16d5dd8 Main menu v7 docs: README 45.6, HANDOFF, plan AE.12
65561ec Main menu v7: fix lobby defects (gacha mosaic, banner placeholder, activity double text, bottom row icons, touch pill); rebuild role panel from umg_role and settings from umg_setup; import 27 missing PaperSprite crops; tests 49/49
f21acdd M6: lobby v6 docs (README 45.5, HANDOFF, plan AE.11, dump_probe v6 addendum)
b5224f6 M6: lobby v6 - centre-left full-body character, original PaperSprite brushes per umg_main dump, Friend/Formation/DLC/Banner/Return buttons, red-dot pulse/hover/panel slide animations, ZZGFjinghei+Titan fonts, tests 49/49
5a62716 M6: lobby v5 docs (README 45.4, HANDOFF, plan AE.10, dump_probe.md)
b809bb1 M6: lobby v5 - original umg_main 1920x1080 layout + 136 original Frames PaperSprite crops imported, original sprites/texts in widget, tests 49/49
c11b0f8 M6: lobby docs addendum v4 (README 45.3, HANDOFF, plan AE.9)
c8f83c1 M6: lobby v4 - 6-light anime rig + lobby-only PPV grade, SkinC weak lobby materials, breathing/sway idle life, gear icon + round red dots/plus + lifted hint
f7fff1e chore: ignore local CBJQ font files (Content/CBJQ/Fonts)
5f016c2 M6: main lobby v3 docs (README 45.2, v3_orig_ref.md, HANDOFF, plan AE.8)
66784f2 M6: main lobby v3 - loose TTF fonts via FCompositeFont (HarmonyOS body / HYZhengYuan title), extra Common/Riki/Props sprites (CardFrame, Gear2, Cube, Emblems, DiamondIcon...), reference-style top chips/avatar/EXP/red dots, icon column highlight, battle bar + art title, role/settings panel restyle, foot name plate, small hint, stronger warm lighting; 49 tests, gates ok
9246014 M6: main lobby v2 docs (README 45.1, HANDOFF, plan AE.7)


## 6. 附：HANDOFF 顶部（最近交接）
# 《尘白禁区》UE5 重建项目 — 新对话交接文档（2026-12-24）

> **2026-12-30 原版 MI 全量 dump + R1-D 皮肤试点（v8 #3 补全）**
> - 全量：30 目录（10 默认 + 26 时装，6 套共用）+ 5 CommonFace，553 key → 506 MaterialInstanceConstant 解析到 `Evidence/m6/materials/orig_mi_full.json`（96 标量/20 向量/15 贴图），汇总 `orig_mi_full.md`（30/30 目录覆盖）、对照 `compare_full.md`（差异分 A 可低成本改 / B 需新机制 / C 忽略）。
> - 落地：`apply_realism_skin_d.py` 克隆 SkinC/weak → SkinD/weak（Specular 0.46→0.62、SubsurfaceStrength 0.70→0.82、OilSpecBoost_body 0.08→0.12）；C++ 新增 `r.CBJQ.PilotSkinD`（默认 0）/`-CBJQPilotSkinD`；before/after `Evidence/m6/materials/after_skin_d.png`。默认不变；测试 49/49、main gate ok=True。README §45.7.2。
> **2026-12-30 PaperSprite 精确 UV 切图（v8 #4）**：PaperSprite BakedSourceUV/Dimension → `Evidence/m6/mainmenu/v8/sprite_uv.json`（15577 条，Main 图集 131 张）；新增 `Pipeline/cut_mainui_uv.py`（UV 精确裁剪，连通域 `cut_mainui_atlas.py` 留作回退）；UV 产物与现有 Icons 的 131 张帧图逐像素一致（无回归）；对比板 `sprite_uv_compare.jpg`。README §45.8。
> **2026-12-30 材质 MI 对照（v8 #3）**：dump 原版 MaterialInstanceConstant **13** 个 → `Evidence/m6/materials/orig_mi.json` + `compare.md`（标量/向量/贴图槽聚合 + 与 R1-B/R1-C/Eye V4 等对照）。未改默认材质/CVar；gap：10 角色默认 + 26 时装未全量 dump。README §45.7.1。
> **2026-12-30 主界面 v8：L_Main 场景数据驱动（MainMap/Entry_01/Entry_06 dump）**
> - 链路 Map.Open(2) → `Game/Content/Maps/MainMap.umap`（流式 hub，26 个子关卡）；灯光/PPV 在 Entry_01/06：Entry_01 PPV bias 0.25/vignette 0.3/bloomThreshold 0.75/indirect (0.665,0.701,1.0)x0.8/gammaMidtones 0.98/0.98/1.0；Entry_06 太阳 2.0 (255,233,213)、天光 (235,243,255)、contrast 1.2927、bloom 0.1。
> - `Pipeline/ue/build_main_level.py` 应用上述 PPV + 灯色，L_Main 重建 ok=True；证据 `Evidence/m6/mainmenu/v8/{orig_scene.json,orig_scene.md,dump/}`、`board_v8.jpg`、report v8；main gate ok=True 75.5s、login gate ok=True 72.6s、测试 49/49；README §45.7。gap：激活子关卡逻辑/MID/Sequence 未 dump，FOV 保持 38。
> **2026-12-30 登录 fix6：版本切换崩溃（Atlas loader 悬空）+ 不播放修复**
> - 崩溃根因：`LoadPrepared` 用栈上 `FCBJQSpinePreparedLoader` 构造 `spine::Atlas`，`~Atlas` 回调 `loader->unload` → UAF；改为 `FImpl` 成员。不播放根因：缓存实例再激活未重置动画；新增 `Restart()`（由 `Load/LoadPrepared` 记录 Open/Stand 名，`clearTracks` 后重播 `_open -> _stand`），缓存命中必调。另有 `BGGeneration/FinalizeGen` 校验、切版本取消在途任务、`EvictCacheLRU()` 保护激活/正在 finalize 的版本。
> - 压测：0.12s 间隔 30 次切换无崩溃（命中 max 2.7ms，未命中 26 次同步合计 2709ms）；0.5s 间隔 15 次无崩溃（命中 max 1.6ms）；回切截图 `fix6/shot013/start_013_cached.png`、`fix6/shot025/start_025_cached.png`；测试 49/49。钩子 `-CBJQLoginSwitchInterval=`, `-CBJQLoginSwitchRepeats=`。证据 `Evidence/m6/login/fix6/`；README §43.7.3。
> **2026-12-30 登录 fix5：预载后台解码 + 游戏线程两帧上传**
> - `CBJQLoginSpine`: `FCBJQSpinePrepared` / `PrepareFromDisk`（线程安全：读文件+`DecompressImage` 成 BGRA）/ `LoadPrepared`（CreateTransient+memcpy+UpdateResource + spine 解析）；`CBJQLoginGameMode`: `StartPreloadTask`（ThreadPool Async）+ `StepFinalize`（帧 A 底图纹理、帧 B Spine + 缓存提交），激活 0.3s 后预载 next/prev，切版本丢弃旧任务。
> - 数字：后台 bg_ms 72–182ms；主线程 finalize 两帧合计 42–79ms（单帧约 22–39ms）；缓存命中切换 0.0ms，未缓存 025 153.7ms / 001 79.1ms；cap60 窗口 p95 16.72ms / max 36.47ms（稳定 max 16.80ms），快速切换窗口 p95 16.82 / max 60.33ms（含 015）。测试 49/49；login gate ok=True 74.7s 57==57。证据 `Evidence/m6/login/fix5/`；README §43.7.2。
> - gap：最重版本 015 finalize 单帧约 39ms、切换窗口 max 60ms 仍略超 33ms（骨架 JSON 解析仍在主线程）；未预载版本首切仍同步 79–154ms。
> **2026-12-30 登录 fix4：版本 LRU 缓存/邻版预加载 + 登录帧率上限 60 + HUD 截图落盘保护**
> - 缓存：LRU 5 个已加载版本，命中切换 **0.0–0.1ms**（未缓存 110–152ms）；激活 1s 后空闲 Tick 预载 next/prev（单次 92–194ms，游戏线程）。日志 `preload key=.. ms=.. cached=N`、`switch key=.. ms=.. cached=1`；钩子 `-CBJQLoginSwitchSeq=013,025,013,005`。
> - 帧率：`t.MaxFPS=60`（`-CBJQLoginUncapped` 关闭），`OpenMainMap/EndPlay` 恢复。013 cap 后 60.0fps / paints 60.0/s / p95 16.70ms（未限 499.5fps / p95 2.70ms）。
> - HUD 截图：退出前若未落盘每 0.4s 重发、最多等 3s。连续 3 次 login gate **ok=True**（74.0/74.6/74.8s，anim==vfx，MISSING 0，hudShotExists 均 True）。测试 49/49；`run_login_simple_shots.ps1 -ExtraArgs`。证据 `Evidence/m6/login/fix4/`；README §43.7.1。
> **2026-12-30 登录 Spine fix3：每帧重绘 + 性能日志 + skel 审计**
> - 根因：`UCBJQLoginWidget::NativeTick` 空，Slate 缓存不重绘（paints 0.0/s）→ 卡顿/部分不动。修：NativeTick 每帧 `Invalidate(EInvalidateWidgetReason::Paint)`；`CBJQMainWidget.cpp` 本地辅助改名 `MW_DrawBox/MW_DrawText/MW_DrawCenteredText`（unity 冲突）；`run_login_simple_shots.ps1` 加 `-ShotDelay`。
> - 日志：`CBJQ_LOGIN perf fps=.. paints=.. advance_ms=..`（5s 一次）、`load_ms=`、`switch key=.. ms=..`。数字：013 paints 0.0/s → 475/s（tick 475fps），advance 0.06ms，加载 78–149ms（001/005/013/025）。26 版本 skel 全都有运动动画（`fix3/skel_audit.tsv`）。
> - 测试 49/49；main gate ok=True 75.5s；login gate ok=True 74s（第 3 次，前两次仅 hudShotExists=False 退出崩溃偶发，玩法 ok）。截图 `simple_start/start_{013,001,005,025}_fix3.png`；证据 `Evidence/m6/login/fix3/`；README §43.7。
> - gap：切版本同步解码 78–149ms 无缓存；-game 窗口未限帧；login gate HUD 截图偶发丢失。
> **2026-12-30 登录遮罩 fix2：单次渐变去竖线 + 提亮**
> - `CBJQLoginWidget.cpp DrawLeftShade`：删 28 段重叠 DrawBox，改单次 `MakeGradient`（水平：0.34@0→0.28@190→0.13@410→0 @640px）；底部 150px 0.35 黑条改 120px 渐变 0→0.20；Spine/静态/3D 回退与 -CBJQFullLogin 共用。
> - 证据 `Evidence/m6/login/simple_start/{start_013_013_fix,start_001_fix,start_005_fix,start_025_fix}.png`、`shade_fix_board.jpg`、`fix2_before/start_013_013.png`、report.json shadeFix2。测试 49/49；login gate ok=True 72.5s（57==57，首跑 cleared=False 时序抖动，重跑 ok）；main gate ok=True 74.1s。README §43.6。
> **2026-12-30 主界面 v7：lobby 瑕疵修复 + 角色/设置面板按原版 UMG 重建**
> - dump：`Evidence/m6/mainmenu/v7/dump/`（umg_role、umg_setup=真实设置页、uw_role_rightlist、uw_role_rolelist_new；umg_setting 只是保存按钮）；新 sprite 27 张（Role/Fashion/Login 等图集裁剪）导入 `/Game/CBJQ/MainUI/Icons/`（1335 资源 / 1281 帧图标）。
> - lobby：福利卡去马赛克（只留 btn002_01 + btn002_03 原生 88）、删 Banner 占位、活动横幅单文字、底栏图标原生 52×44 深色剪影无白条、触摸互动改胶囊。
> - 面板：角色面板=不透明浅色全屏（2×5 角色卡、时装行 bg005_03、大头像预览、BtnFold 关闭/相机/收藏）；设置面板=黑幕 0.7+左分类+右基础设置+返回登录/退出游戏两行+底部红条+右上关闭；命中区更新（测试 49/49）。
> - 门禁：main ok=True 74.9s、login ok=True 72.7s（58==58，MISSING 0）。证据 `board_v7.jpg` / `board_v7_panels.jpg` / raw 6 张 / report.json v7 / README §45.6。
> - gap：WidgetAnimation 关键帧未解析；uw_main_banner 无离线美术；角色预览用头像代替 3D 角色；设置项为静态行。
> **2026-12-30 主界面 v6：角色中左 + 原版 sprite 对位 + 补齐元素 + 动画**
> - 构图：`GMainCharLoc(0,126,96)` `GMainCamLoc(500,40,148)` FOV38 → 角色中心 x≈0.36、全身入画、右侧面板不遮挡；TouchZone/名牌同步 0.36。
> - 精灵：探针 `allframes` dump 全部 Frames PaperSprite，裁 1252 张新图 → `v6/frames/` 导入 Icons（1309 成功/1 失败）；Widget 按 umg_main_tree.tsv brush 贴图（顶栏/公告/邮件/好友/活动/DLC/战斗/福利/基地/角色/底排/设置/小标记/气泡/归途道标）。
> - 新增按钮 Friend/Formation/DLCCard/Banner/ReturnAct（`CBJQMainMenu.h` enum + 布局）；动画：红点呼吸、hover 高亮、面板 0.16s 滑入；字体 ZZGFjinghei（数字）+ Project_Snow_Titan_Font（仅符号）。测试 49/49；6 张截图 + `board_v6.jpg` + report.json v6；main gate ok=True 74.2s 58==58 MISSING0；login gate ok=True 72.6s 55==55。README §45.5。gap：umg_role/umg_setting 原版面板未 dump 重建、WidgetAnimation 关键帧未解析、Banner 原图未导、2 张精灵缺。
> **2026-12-30 主界面 v5：按原版 UMG 解包重建大厅布局**
> - CUE4Parse 探针 `Pipeline/v5_probe/Program.cs`（find/dump/dumpmany/tex）+ `analyze_umg.py` 解出 umg_main（3541 exports、543 行布局树，见 `Evidence/m6/mainmenu/v5/dump_probe.md`）；原版精灵为 `Frames/gui_*_png` PaperSprite（UV/Dimension 指向图集），按元数据裁 136 张 → `v5/frames/` → 导入 `/Game/CBJQ/MainUI/Icons/<gui_name>`。
> - `CBJQMain::MakeMainLayout` 改 1920×1080 原版坐标（公告/邮件 28/199,361；活动 43,632,472,88；任务 1235,176,631,98；战斗 1402,365,455,140；福利 1345,580,512,128；基地/角色 1411/1651,736；图鉴/背包/商城 1263/1461/1656,983,194,65；设置 1788,5,110,84）；Widget 用原版 sprite+文案；底部按钮宽 194 防重叠。测试 49/49；截图 5 张 + `board_v5.jpg`（ref/v4/v5）+ report.json v5；main gate ok=True 74.4s 58==58 MISSING0；login gate ok=True 72.7s 57==57。README §45.4。gap：好友/编队/DLC/Banner/小标记未接、WidgetAnimation 未做、3D 房间/Spine 背景未做、部分字体未导。
> **2026-12-30 主界面 v4：大厅角色渲染对齐原版 + UI 细节**
> - L_Main 灯光换 6 灯（KeyWarm 4.4 / FillCool 1.9 / FillWarm 1.5 / RimCyan 4.2 / RimWarm 2.8 / Top 1.5），PPV 改 bloom 0.35 / vignette 0.22 / bias 0.75 / min=max brightness 1.0（锁曝光）/ saturation 1.12 / contrast 1.06 / white_temp 6000（仅大厅，不影响 L_M5_Mission）。`Pipeline/ue/build_main_level.py` 重建 L_Main。
> - `CBJQMainMenuGameMode::ApplyLobbyMaterials`：看板角色 face/body 皮肤槽换 `/Game/CBJQ/RealismPilot/SkinC/weak/<MI名>`（girl001 基础套 3 个命中；不改全局资产）；`Tick` 加呼吸 ±1.2cm/4.2s + ≤1.3° 摆动。Widget：设置按钮换齿轮 `T_Main_SettingGear`（Common s036，cut+import 重导）、红点/「+」改 `FSlateRoundedBoxBrush` 圆形、左下提示上移。
> - 证据 `Evidence/m6/mainmenu/raw/` 5 张重拍 + `board_v4.jpg`（ref/v3/v4）+ report.json v4 节。测试 49/49；main gate ok=True（74.3s，58==58，MISSING 0）；login gate ok=True（72.7s）。README §45.3。gap：SkinC 只有 001/002/007 基础套、无程序化眨眼、时装缩略图缺、3D 房间/Spine 背景未做。
> **2026-12-30 主界面 v3：原版质感精修（字体修复 + 参考图构图）**
> - 参考 `Evidence/m6/mainmenu/ref/ref_taptap_cover.jpg`（TapTap 657326895993457669）+ `v3_orig_ref.md`（元素位置比例 + v2→v3 差异）。
> - 字体：TTF 复制到 `CBJQ/Content/CBJQ/Fonts/`（HarmonyOS Sans SC Medium 正文 / HYZhengYuan-55W 标题），`CBJQMainWidget.cpp` 用 `FCompositeFont`+`FFontData(file)` 直接加载（修复 FontFace 豆腐块），标题/正文/数字截图正常。
> - 素材：export_mainui_assets.py 增导 Common/Riki/Props130/200/FashionIcon130/PlayerHead130/Badge130；cut_mainui_atlas.py `copy_extra()` 增 10 个命名 sprite；import 54 资产 38 图标。
> - UI：顶部资源胶囊+头像框+等级经验条+红点+齿轮；左侧图标列高亮/置灰+黄X；作战黄条+40px 标题字；角色面板原版标题牌/关闭按钮/卡框/属性条/蓝横幅选中；设置同款；名牌贴脚边；提示改左下小字半透明；灯光加强（key 2.9/冷蓝rim 2.4/暖补 1.5/前补 1.8/暖rim 1.6）。
> - 验证：49/49；main gate ok=True 74.5s（57==57==57 MISSING 0）；login gate ok=True 72.9s（56==56 MISSING 0）；raw 6 张 1600×900（+setting_panel、lobby_bg002）；board_v3.jpg；report.json v3；README §45.2。gap：参考为新版布局、占位数值/红点/货币图标近似、面板无滚动、003 bg 缺、TTF 本地不入 Git。
> **2026-12-30 主界面 v2：还原原版外观（功能/开关/gate 不变）**
> - 原版资源：`Pipeline/export_mainui_assets.py`（umodel 只读 pak：Mainnew2 图集 `Mainnew2/Textures/Main.png`、`Picture/Main/icon_main_bg001|002_1080`、`Picture/MainGirl/icon_maingirl_bg001..014_1080`；003 不在 pak）→ `Pipeline/cut_mainui_atlas.py` 切 47 sprite 命名 28 → `Pipeline/ue/import_mainui_assets.py` 导入 `/Game/CBJQ/MainUI/{T_Main_BG_*, Icons/T_Main_*, Fonts/F_Main*, M_MainBG}`（ok 44 资产）。产物 `Evidence/m6/mainmenu/orig/`。
> - 背景：`L_Main` 加 `MainBGPlane`（Plane，`Rotator(roll=0,pitch=90,yaw=0)`——注意 UE Python Rotator 位置参数顺序是 roll,pitch,yaw；scale (6,13.333,1)，loc (-262,104,58)）+ `M_MainBG`（参数 BG→Emissive，Unlit 双面），GM 绑定 `T_Main_BG_001` 默认，`B` 键 / `-CBJQMainBg=` 切 001/002/G001..G014。灯光加强 + 前补光。
> - UI：`CBJQMainWidget` 重写为原版 sprite 图标/横幅/头像框/作战黄条/名牌；未开放=置灰+黄X角标；名牌去重；角色面板/设置用原版关闭按钮+蓝紫横幅。字体：原版 FontFace 直接 FSlateFontInfo 中文变豆腐块 → 用引擎默认 CJK 字体（gap）。看板角色相机 (430,40,148)→(0,80,92) FOV38 全身右侧 ~65%。
> - 验证：测试 49/49；main gate ok=True（74.2s，57==57==57，MISSING 0）；login gate ok=True（72.9s）；截图 raw 4 张 1600×900 重拍（mission_hud_1600 沿用 v1）；对比 `board_v2.jpg`（v1 存 `v1/lobby_default_v1.png`）；`report.json` v2 段；README §45.1。
> **2026-12-30 主界面（L_Main 大厅 v1 闭环）**
> - 流程：`L_Login` 点击进入 → `/Game/Maps/L_Main` → 点「作战」→ `/Game/Maps/L_M5_Mission`。`-CBJQLoginToMission` 登录直进任务（`run_login_gate.ps1` 用它，仍 ok=True）；`-CBJQNoLogin` 直接进 L_Main；`-CBJQLoginAuto` 不变。`OpenMainMap` 走 `CBJQLogin::PostLoginMapPath`。
> - 新地图：`Pipeline/ue/build_main_level.py` → `L_Main`（GameMode `CBJQMainMenuGameMode`，灯光同 L_Login，5 actors，ok=true；umap 本地不入 Git）。C++：`CBJQMainMenu.h/.cpp`（布局/命中/10 角色/时装归属计算）、`CBJQMainMenuGameMode.h/.cpp`、`CBJQMainWidget.h/.cpp`（透明底画 UI，3D 看板 ACBJQOperativeCharacter 站立 Z=96，镜头 Loc(360,40,150)→LookAt(0,70,95) FOV40；默认 girl001 skin01101 播 show_stand01/dlg_rest_idle01；←/→ 换 10 角色、↑/↓ 换归属时装、点角色循环现有待机片段、点「作战」进 L_M5_Mission、角色面板 10 卡+归属时装、设置面板 返回登录/退出游戏、宿舍→现有 L_House_Girl001、其余按钮「未开放」toast；Esc 关面板/开设置）。
> - 测试 **49/49**（+`CBJQ.Main.LobbyLayoutAndSelection`，ExpectedMinTests 49）。Gate：`run_main_gate.ps1` ok=True（L_Login→L_Main→作战→L_M5_Mission cleared，57==57==57，MISSING 0，wall 74.3s）；`run_login_gate.ps1` ok=True（-CBJQLoginToMission，72.7s）。
> - 证据 `Evidence/m6/mainmenu/`：raw 1600×900 `lobby_default.png`/`lobby_unit_outfit.png`(girl002a+skin02202)/`role_panel.png`/`mission_hud_1600.png` + gate `main_gate_summary.json` + `report.json` + `level_build.json`。README §45。gap：原版 UMG 坐标/图标未导出（功能分组摆位+文字/单位头像占位）、2D 背景 CG/Spine 背景未做、原版 8 看板互动动作未导出、任务/背包/图鉴/商城/抽卡/邮件/公告/新任务未开放、宿舍回 L_M5_Mission、玩家信息占位。
> **2026-12-30 启动页简化（原版美术 + 点击进入）+ Blender 稳定目录**
> - 默认 `L_Login` = 原版底图/Spine（或 login.mp4）+ LOGO + 左侧渐变 + 居中「点击进入游戏」提示；无账号/切换/服务器/公告/退出表单。点击任意处 / Enter / Space 单次进入（`OnEnterRequested`→`StartConnecting`，token 路径不变）；←/→ 切版本，点击不切；Esc 退出；`-CBJQFullLogin` 恢复旧表单（`run_login_shots.ps1` 自动带）。`-CBJQLoginSimInput=click|key` 供 gate 模拟输入。
> - 测试 **48/48**（+`CBJQ.Login.SimpleStartClickToEnter`）；`run_login_gate.ps1` 默认模拟点击：ok=True、simple=True、enterReq=True、cleared、anim 57==vfx 57==casts 57、MISSING 0、exit 777004（已知）。截图 `Evidence/m6/login/simple_start/`（start_default / start_005 + report.json）。
> - **Blender 便携版已迁到 `D:\tools\blender-5.2.6\`**（含 portable + io_scene_psk_psa，旧临时目录已删）。`Pipeline/blender/run_blender.ps1` 支持 `CBJQ_BLENDER_EXE` / 默认 `D:\tools\blender-5.2.6\blender.exe`。冒烟 1920×1080 HIP 8.9s → `Evidence/m6/blender_pilot/stable_smoke.png`。
> - **约定：以后给用户看效果图/展示图（渲染图、展板、转台）默认用 Blender 出图。** README §43.5。
> **2026-12-30 Blender 试点：Blender 5.2.6 LTS 便携版 + io_scene_psk_psa 10.0.1 无头导入/渲染/接触表**
> - 安装：`C:\Users\曹力文\AppData\Local\Temp\opencode\blender\extract\blender-5.2.6-windows-x64\`（portable/，zip 405,737,032 B；扩展 10.0.1 自 extensions.blender.org，`--command extension install-file -r user_default`，模块 `bl_ext.user_default.io_scene_psk_psa`）；下载 68.9 s / 解压 4.1 s / 装扩展 4.3 s。
> - 资产：UModel 导出 girl001 body（200 骨 / 33,511 顶点 / 37,918 三角 / 8 槽）+ girl001_01 时装（168 骨 / 14,875 / 24,906 / 6 槽）+ wp07a 武器（0 骨 / 3,261 / 3,209 / 2 槽）+ 独立 `face01_skm`（44 骨，必须导否则脸是黑洞；挂 `Bip001-Head`，**别挂 socket_face01**，outfit 挂脸 yaw 180°）。PSA：girl001 用 `legacy_raw/rep_girl001__girl001_ui_login01.psa`（200 骨 / 166 帧 / 2000 fcurve），时装用 `girl001_01/Anim/girl001_01_spine_stand.psa`（168 骨 / 80 帧；该目录 96 个 PSA 有 61 个兼容）；`legacy_raw` 34 个 girl001 PSA 只有 3 个 200 骨完整。骨架：outfit 200→168，公共 86，仅 outfit 82（`Bone_*` 辅助骨+Prop2），50 根公共骨头位置差>1 cm；**outfit 网格静止朝 -X**（girl001 朝 +X）。
> - 渲染（Cycles GPU HIP，RX 9070 XT）：2K 主图 2560×1440 / 128 采样 **11.96 s** → `Evidence/m6/blender_pilot/hero_girl001_2k.png`；接触表 2000×1500 / 64 采样 **8.19 s** → `contact_sheet.png`；全套 `pilot_render.py` 21.6 s、导入 0.89 s、23 张贴图 0 缺失。材质靠 `.props.txt` 手接（`_d` / `_n` 翻 G / `_r` R 金属 G 粗糙 B 发光），ID Map 未接、表情未驱动、`*_shadow_inst` 改透明。**结论：值得继续用**于离线 QA 接触表（26 套时装约 3–4 分钟机器时间）与精选宣传渲染；不做 UE 材质 1:1 / 全量精修。脚本 `Pipeline/blender/{pilot_common,pilot_import,pilot_render}.py` + README；报告 `Evidence/m6/blender_pilot/report.md`（Evidence gitignore）。README §44。

> **2026-12-30 登录 fix1：原版底图垫底 + 多层 Spine + 左侧渐变遮罩**
> - `Pipeline/make_login_spine_registry.py` → registry v2（26 版本全有 `bg`，共 27 层；002 两层 `sp_login_bg002_01`+`_02`；002 底图实测选 `bg_Login_bg002_01.png`；001 用 `bg_PlotLogin_001.png`；底图在 `Evidence/m6/login/orig/exported/.../Bg/` 运行期读盘）。
> - C++：`CBJQLoginFlow::ParseSpineRegistryJson`；GameMode 加载 bg PNG + 多层 Spine（日志 `CBJQ_LOGIN bg=.. source=spine layers=N/M bgimg=ok (file) anims=..`）；`CBJQLoginSpine::AppendScreenVerts` 共享 2400×1080 虚拟画布 cover 对齐；Widget 顺序 底图→Spine 层→左侧渐变遮罩（560px 实底+260px 28 段衰减，无硬边）。测试 **47/47**（+`CBJQ.Login.SpineRegistryBgAndLayers`，ExpectedMinTests 47）。
> - 证据 `Evidence/m6/login/fix1/`：raw 6 版本（001/002/005/012/020/025）+ 002 候选/层序 2 张 + `before_after_board.jpg`、`board_002_candidates.jpg`、`after_overview_board.jpg`、`report.json`。登录 gate ok=True（cleared、anim 57==vfx 57==casts 57、MISSING 0、exit 777004 报告后）。
> - 未做 gap：screen/multiply/additive 混合（153/5651 slot=2.7%，020/022/025 特效层）；附加层 025_02/022_02/009_02/016_02 顺序未知未加；017 skel 解析异常回退静态图；资源仍读 Evidence 路径。README §43.4。
> **2026-12-30 登录界面追加三：路线 A 落地——原版 Spine 3.8 动图实时播放（spine-cpp + Slate 自定义顶点）**
> - `Pipeline/export_login_spine.py`（umodel `-export -spine -png`）导出 33 个登录 Spine 资源（`.atlas`+`.skel`=JSON 3.8.86+图集 `.png`，`orig/spine/`，manifest `login_spine_manifest.json`）；`login_spine_registry.json` 映射 **26 个版本**（001/002/004..025、dlc01、dlc03；`login_bg021` Scene 导不出为 gap；其余 17 版本无 Spine 用静态主图）。
> - 运行时：`CBJQ/Source/CBJQ/ThirdParty/spine/{include,src}`（spine-cpp 3.8 官方源码，61 cpp/81 h，Spine Runtimes License）+ 新 `CBJQLoginSpine.{h,cpp}`（TextureLoader PNG→UTexture2D；SkeletonJson；AnimationState `_open→_stand`/`_stand` loop；Mesh/Region 附件→FSlateVertex）；`UCBJQLoginWidget` 用 `FSlateDrawElement::MakeCustomVerts` 全屏绘制；`ACBJQLoginGameMode::ApplyLoginBG` 对注册表版本优先 Spine（`CBJQ_LOGIN bg=.. source=spine`，Tick Advance，切版本释放），失败回退静态图/login.mp4/3D 场景；`←/→` 或 `-CBJQLoginBG=<key>` 切换。Build.cs +ImageCore/ImageWrapper + ThirdParty include。
> - 验证：C++ 46/46；5 版本实拍 `raw/login_login_spine{001,002,005,012,020}.png` + `orig/spine_shots_sheet.jpg`（5 套不同原版 Spine 动图正常）；`board.jpg` 11 格；登录 gate ok=True（0.801s/cleared/56==56==56/MISSING 0/exit 777004 报告后）。
> - 限制：自定义渲染只做 alpha 混合，缺 screen/multiply 背景氛围层（001 缺雪原远景）；相机推拉近似；Spine 资源运行期从 Evidence 读盘；打包需随包携带。
> **2026-12-30 登录界面追加二：原版 LOGO + 原版登录动画 login.mp4 + 43 版原版登录图（←/→ 切换）**
> - 挖出原版 LOGO：`Login.nLogoImage=1008000` → `resource.txt` → `gui_login_icon01_00_Mul`（`/Game/CBJQ/Login/T_Login_Logo`，`T_Login_LogoWide`）。
> - 原版登录「动图」= `Movies/login/login.mp4`（2400×1080/15.34s，`samples_media/login.mp4`）：`CBJQLoginGameMode` 用 MediaPlayer/MediaTexture 循环播放作默认背景（Build.cs +MediaAssets，uproject +WmfMedia）；26 个 `CGSpineData` 登录场景需原版 CGSpineLibrary 插件，未接（图集 `e_login_bg002/011_*` 已导出留档）。
> - `Pipeline/export_login_assets.py`（umodel 只读导出 81 PNG）→ `Pipeline/ue/import_login_assets.py` 导入 `/Game/CBJQ/Login/BG/T_BG_<key>` **43 张**（001..025、dlc01..24 可选、plotlogin_1/2）；`-CBJQLoginBG=<key>` 或界面 ←/→ 切换；`UCBJQLoginWidget` 画原版背景+LOGO，缺视频/图才回退 3D 场景。测试 **46/46**（+BackgroundVersionsAndLogo，ExpectedMinTests 46）。
> - 证据 `Evidence/m6/login/raw/` 9 张（video+logo、5 状态、bg002/bg012/dlc24、HUD）+ `board.jpg` 9 格 + `orig/`（exported/art_sheet.jpg/manifest）；登录 gate ok=True（0.801s/cleared/anim 57==vfx 57==casts 57/MISSING 0/exit 777004 报告后）。README §43.2，plan AE.2。
> **2026-12-30 登录界面追加：改用原版登录背景图 `pic_login_bg001`（umodel 从只读 pak 导出 → `/Game/CBJQ/Login/T_Login_BG`）**
> - `Pipeline/ue/import_login_assets.py` 导入 2400×1080 原版图；`ACBJQLoginGameMode` 有该贴图时不生成 3D 角色场景、`UCBJQLoginWidget` 全屏铺图+左侧暗遮罩（缺贴图回退 3D `ui_login01` 场景）。原版 `login.mp4` 动态视频仍在只读 `samples_media/login.mp4`（未接，可选后续 MediaPlayer）。
> - 6 张 1600×900 重拍 + `board.jpg` 更新；登录 gate ok=True（Logined 0.801s / 任务 cleared / anim 55==vfx 55==casts 55 / MISSING 0 / exit 777004 报告后崩溃）。README §43.1。


## 7. 附：Evidence/m6/README.md §40 起（最近交付记录）

## 40. 2026-12-29 角色技能动画（10 unit × Normal/Burst/Support：AnimSequence + AnimMontage + C++ 播放）
- **盘点**（`Evidence/m6/skill_anim/gap.md` + `probe_skill_anims.json`，脚本 `Pipeline/ue/probe_skill_anims.py`）：30 技能 = 10 unit × 3；28 个有可用技能 PSA，**2 个缺口**（girl002b Normal 1202101、girl020a Normal 1120101：unit_skills/SkillInfo 均无 montage 且无对应 PSA，不伪造）。另有 4 个空 montage 路径但按角色找到 PSA（girl001a Normal、girl001b Support、girl002b/020a 除外）；girl001 base 无 `skill01.psa` 主文件 → 取 skill01_a(+_b)；girl020 Normal 为复合 montage → 取 `skill01_shoot_01` 为主；girl007 Support 原 montage 为 `base_dodge_f` 但无任何 dodge PSA → 改用 skill04；girl001b Burst 的 lv2 PSA 与 base 骨架只匹配 116/188 → 用同长度 wp10a skill03。
- **骨骼/头发**：逐 unit 读骨架 raw FName 匹配；头发塌陷 track 沿用 `is_hair_track_name/is_collapsed_hair_track` 跳过（girl001a 40、girl002 80、girl020 40、girl020a 22、girl001b 22、girl002b 1、girl007a 1 条）。
- **导入**（`Pipeline/ue/import_skill_anims.py`，可重跑，`CBJQ_SKILL_ROLLBACK=1` 回滚）：37 条 AnimSequence 全 ok（0 错）→ `/Game/CBJQ/Characters/<girl>/Anims/Skill/<unit>_<role>_<src>`；报告 `import_report.json`。
- **Montage**（`Pipeline/ue/build_skill_montages.py`）：28 个全 ok（0 错）→ `/Game/CBJQ/Characters/<girl>/Montages/AM_<unit>_<role>`，1 section `Default` + slot `DefaultSlot`，仅挂首段主序列（子段作为独立序列已导入，未做复合拼接）；girl001 base 三技能按真实 montageLength 设 `rate_scale` 对齐有效时长（0.9667/4.2333/0.7808 s，误差 0）；其余用序列时长（SkillInfo/unit_skills 无真实 montageLength）。报告 `montage_report.json`；不可播 2 个（girl002b Normal、girl020a Normal）。
- **C++**：新增 `CBJQSkillAnim.{h,cpp}`（纯函数 + 决策）；CVar `r.CBJQ.SkillAnim` 默认 1，`-CBJQNoSkillAnim` / `-CBJQSkillAnim=0/off` 关闭；只读诊断 `-CBJQPresetSkill=<Normal|Burst|Support> -CBJQPresetSkillTime=<t>`（仅 preset shot 模式生效）、`-CBJQHudShotOnSkill`（施放中截 HUD）。`CBJQOperativeCharacter` 在 `SyncSkillCastFromTeam`（Team 槽 LastCastWorldTime 变化触发，GM DebugCastSkill 与玩家输入都覆盖）播放 montage（项目无 AnimBP，单节点 `PlayAnimation(UAnimMontage)` 直接走 montage；日志 `CBJQ_SKILL_ANIM slot=.. unit=.. role=.. id=.. montage=.. len=.. actual=.. src=.. canmove=.. turn=..`）；播放中暂停 Idle/Aim/Shoot 状态机，`bCanMove=false` 禁移动，FaceToSkillAim/FaceToAim 以 540°/s 转向，命中/切槽/隐藏/结束中断（`CBJQ_SKILL_ANIM_INTERRUPT`），缺失只警告一次（`CBJQ_SKILL_ANIM_MISSING ... fallback=timeline`）并回退旧时间轴；结束/中断后下一帧恢复当前任务态（Idle/Combat）；技能 VFX/伤害时间点未改。
- **girl020 base 网格修复（新发现）**：`Operators/girl020/Meshes/girl020_Body` 的 Skeleton 为 null（日志 `SkeletalMesh ... has no skeleton`），girl020 base 所有单节点动画此前都不生效（旧 body 展示图实为参考姿态）。新增 `Pipeline/ue/fix_girl020_body_skeleton.py` + C++ `UCBJQSkillAnimRepairLibrary::LinkMeshSkeleton`，仅把已有 `girl020_Body_Skeleton` 重新挂回 mesh 并保存（报告 `fix_girl020_skeleton_report.json`：before=null → after=girl020_Body_Skeleton，saved=true）；未重导网格/骨骼/贴图；重拍 girl020 三技能图，姿态各不相同。日志 `has no skeleton` 0 条。
- **自检图**（`Evidence/m6/skill_anim/`，gitignore）：`Pipeline/run_skill_shots.ps1` 33 张 1600×900 HQ（10 unit × 3 角色 Realistic + girl001 × 3 Original；`-CBJQPresetSkill` t=0.35/1.5/0.6），`shots_run.json` 33/33 ok=True；`Pipeline/build_skill_boards.py` → `boards/<unit>_board.jpg`（10 张）+ `boards/overview.jpg`。目视：姿态合理、无 T-pose/明显穿模、脸与武器随动正常（girl007 Burst t=1.5s 为 `skill03r` 后仰/倒立中段，属原动画）。HUD 实机：`Pipeline/run_skill_hud_shot.ps1` → `hud_skill_shot.png`（01:21、kills 11、4 号位 girl020 施放 Burst 技能光效中，日志有对应 `CBJQ_SKILL_ANIM slot=3 unit=girl020 role=Burst`）。
- **长度误差**：girl001 base 3 技能有效时长误差 0（rate_scale 对齐）；其余 25 个 montage 序列时长即 montage 时长（无外部真值可对）；指标见 `montage_report.json`。
- **10× 自动通关统计**（`Evidence/m6/area01_skills_auto10/`，`auto10_skills1..10`，`Pipeline/skill_anim_log_stats.py` → `auto10_stats.json`）：10/10 cleared=true、boss 生成且击杀；kills 77×9 + 76×1（该次 logical 600.0s 收尾）；`CBJQ_SKILL_ANIM` 573、`MISSING` 0、`INTERRUPT` 118；per unit×role（默认 4 人队自动只放 Normal/Burst，Support 走 preset 截图+单测）：girl001 N10/B10、girl002 N189/B10、girl007 N10/B10、girl020 N10/B324；无 MISSING/INVALID 刷屏，Teleport/寻路正常（navFallbackEnemies 0）。
- **测试/回归**：C++ 新增 5 个测试（路径/决策/移动转向/中断/转向步进），`build_and_test_cpp.ps1 -ExpectedMinTests 38` 通过（**38/38**）；gate `area01_skills` ok=True（`Evidence/m6/area01_skills/gate_summary.json`）：cook exit 0（8766 assets / 0 errors / fallbackHits 0）、standalone exit 0（logical 602.78s、kills 77、waves 76、boss true/true、skillCasts 58、switches 149、materialFallbackCount 0、visualCharactersApplied 4、`CBJQ_SKILL_ANIM` 58、MISSING 0）、full_material_audit exit 0（fallback 0）、manifest 114,992 B / 262 tracked files。
- **未改动**：玩法数值/冷却/消耗/任务/默认灯光/`DefaultEngine.ini`/`DefaultGame.ini`（OpenSR/FSR 默认未动）/Area02/`L_M5_DemoLevel_1021`；未导入/替换网格、骨骼、贴图（仅修复 girl020 mesh 的 skeleton 引用）；uasset/大图/probe json 不入 Git。限制：无多段复合 montage、无 curtail(_skip) montage、未导入 AnimPart00 face 技能动画、单节点非 AnimBP montage 槽（仅 `DefaultGroup.DefaultSlot`）。

## 41. 2026-12-30 皮肤变体技能兼容（A）＋ 30/30 技能补全 / 多段 Montage / VFX 时机（B）
### A. 皮肤变体技能动画兼容（26 变体骨架检查 + girl020 皮肤入口）
- **骨架探测**（`Pipeline/ue/probe_skill_variant_skins.py` → `Evidence/m6/skill_anim_variants/{variant_skeleton_probe.json, .md}`）：26 皮肤变体中 **6 个 unit 变体**（girl001a/girl001b/girl002a/girl002b/girl007a/girl020a）网格骨架与 owning unit 骨架**同序同集**（228/188/300/172/198/196 骨）；**20 个非 unit 服装变体骨架不一致**（骨数/顺序不同，如 girl001a_02 262 骨仅 221 匹配、girl002a_02 334/151、girl007a_05 201/66、girl020_02 150/110）。技能 montage 建在 unit 骨架上，这些变体无法正确绑定 → 不播 montage。
- **C++**：`CBJQSkillAnim::{FCBJQBoneCompareResult, CompareBones(MeshBones, AnimBones)}` 纯函数；`CBJQOperativeCharacter::CheckSkillMontageSkeleton` 在 `StartSkillAnim` 与 `ApplyPresetSkillDiag` 播放前比较 BodyMesh skeleton vs Montage skeleton，每个 `(variant,role)` 打一次日志：兼容 `CBJQ_SKILL_ANIM_SKELETON slot=.. unit=.. variant=.. role=.. same=1 order=1 matched=../..`；不一致 `CBJQ_SKILL_ANIM_SKELETON_MISMATCH ... same=0 order=0 matched=221/262; fallback=timeline`（回退旧时间轴，玩法/CD/伤害不变）。
- **皮肤入口**：`FCBJQCharacterSkin::Entries()` 补齐 girl020 族 5 项（skin20102→girl020_02、skin20103→girl020_03、skin20104→girl020_04、skin20201→girl020a、skin20202→girl020a_02），总 **26** 项（girl001 7 / girl002 10 / girl007 4 / girl020 5），索引按 girl 内计数原有语义不变；`r.CBJQ.Skin`/`-CBJQSkin` 此前走不到 girl020 5 个变体，现全部可选中。unit 解析不变（skin01202 → unit girl001a / outfit girl001a_02 → `AM_girl001a_*`）。
- **测试**：新增 `CBJQ.SkillAnim.CompareBones`（同序/乱序/缺骨/多骨/空/部分重叠）、`CBJQ.SkillAnim.OutfitVariantStaysInOwningUnit`（girl001a_02→unit girl001a→AM_girl001a_Burst；girl020a_02→AM_girl020a_Support）；SkinResolve 更新为 26 项 + girl020 断言；**C++ 40/40**（`ExpectedMinTests` 38→40）。
- **证据**（`Evidence/m6/skill_anim_variants/`，gitignore）：`Pipeline/run_variant_shots.ps1` → `raw/<variant>_Burst_s0.png` **20 张** 1600×900 HQ（`-CBJQUnit=<owning unit> -CBJQSkin=<variant> -CBJQPresetSkill=Burst -CBJQPresetSkillTime=0.6`）全 ok=True；每张日志含 `CBJQ_SKIN slot=0 ... variant=<variant>` 与 `CBJQ_SKILL_ANIM_SKELETON_MISMATCH ... fallback=timeline`，`MISSING` 0；预设回退到变体自身 body 姿态（非 T-pose/静止/错位，overview 目视 20 格正常）；`boards/girl{001,002,007,020}_variants_board.jpg`（5/8/3/4 格）+ `boards/variant_overview.jpg`（20 格），脚本 `Pipeline/build_variant_boards.py`；`gap.md`。
- **换肤实战**（`Evidence/m6/area01_skillvar/`，`-CBJQSkin=girl001a_02`，unit girl001a）：ok=True/cleared=True，77 kills/76 waves，logical 602.51s，skillCasts 57，`CBJQ_SKIN slot=0 ... variant=girl001a_02` 1 条，`SKELETON_MISMATCH slot=0 ... fallback=timeline` 1 条，`CBJQ_SKILL_ANIM` 56（其余 3 槽），MISSING 0，fallback 0。
- **回归**：gate `area01_skills` ok=True（cook 8766/0/fallbackHits 0；standalone exit 0；audit fallback 0；manifest 116,681 B / 272 tracked）。未改玩法/灯光/默认 ini/Area02/1021/资产（A 未动任何 uasset）。
### B. 30/30 技能补全、多段复合 Montage、VFX 时机（2026-12-30）
- **两缺口 resolved（28/30 → 30/30）**：girl002b Normal 1202101 主段 `girl002b_wp07a_skill01_f`（191 tracks / 172 inSkel / 171 importable，dur 2.300s，rootD 700；`_b/_l/_r/_r_all` 为方向变体未拼）；girl020a Normal 1120101 主段 `girl020a_wp07a_skill01a`（196/195，dur 3.300s，rootD 0；`skill01b` 3.8s 与四向 shoot 子段未拼，标注视觉重建/待核实）。probe v2/import v2/montage v2 报告在 `Evidence/m6/skill_anim_b/{probe_skill_anims_v2.json, import_report_v2.json, montage_report_v2.json, gap_v2.md, gap.md}`；导入 47/47 条序列 0 错。
- **多段复合 Montage（30/30，其中 12 个多段）**：`UCBJQSkillAnimRepairLibrary::SetMontageSegments` 把计划内全部 clips 顺序写入同一 `DefaultSlot` 的 `FAnimTrack`（StartPos=前段累计，PlayRate=1，Loop=1），`Default` section 覆盖全轨，`RateScale = Σ段长/真值`（仅 girl001 base 3 技能有真值；其余 1）；`Pipeline/ue/build_skill_montages.py` 改为复用已有 montage 原地重建（同会话 delete+create 返回 None）；`CBJQ_SKILL_ROLLBACK=1` 仍可回滚。
  - girl001：Normal skill01_a+_b Σ1.9333 rate 2.0 eff 0.9667 误差 0；Burst skill03_01+03_02 Σ4.4 rate 1.03938 eff 4.2333 误差 0；Support skill04+04_prop Σ4.2 rate 5.3791 eff 0.7808 误差 0。

## 42. 2026-12-30 技能文案对照审计（C 档：10 角色 × 3 技能 = 30；A17 / B4 / C9 / D0）
- **对照表**（只读 `skill_describe.txt` / `skill_tips.txt`、本地 `unit_skills.json`、`skill_anim_b/*_v2.json`）：`Pipeline/build_skill_text_table.py` → `Evidence/m6/skill_anim_c/{skill_text.json, skill_text.md}`（每技能 zh_CN `_des/_brief/_value` 去 `<span>` + en_US + 现 montage 段表：源 PSA/段长/startPos/rate/eff）。描述 `{N}` 只是占位符非时长真值；`unit_skills.json` 真值未改。
- **审计**：`audit.json` — **A 一致 17 / B 可修(已修) 4 / C 数据缺(未改) 9 / D 仅玩法数值记录 0**（D 无条目：cd/费用/伤害等只在报告记录，未改）。
- **B 修复 4 项**（改 `Pipeline/ue/import_skill_anims.py` 段表，重建 30/30 montage，`montage_report_v3.json` ok=True、多段 11 个；导入 `import_report_v3.json` 47/47）：
  - **girl020 Normal 签香三段**：文案「长按进入【蓄法】，每{1}秒回能，满时自动结束」；v2 `stand_start→shoot_01→shoot_02→shoot_03→stand_end`(5 段 2.4333s) → v3 **`stand_start`(0.3)→`stand_loop`(0.6333)→`stand_end`(0.3333)**(3 段 1.3s)。证据：seam stand_loop→stand_end 0.67°、stand_start→stand_loop 7.8°；shoot_0X→shoot_0X_end 0.36–0.59°（shoot_0X_end 是各开火动作收尾，shoot 系列是射击动作非蓄法循环）。未拼 run_*（移动蓄法无引擎切换）、shoot_0X(+_end)、specialreload（Burst【灭邪】态特殊换弹）。
  - **girl001 Support 0.5倍速**：文案投小型匕首+迟缓 5 秒（无其他形态）；v2 `skill04`+`skill04_prop`(4.2s, rate 5.3791) → v3 **`skill04` 单段**(2.1s, rate 2.68955, effective 0.7808 误差 0)。prop 为 64f 投掷物配套片段，非时序第二段；真值 0.7808 未改。
  - **girl001a Support 月晕**：v2 `skill04`+`skill04_prop`(3.5s) → v3 **`skill04` 单段**(1.4s)。
  - **girl002a Normal 群狼踏雪**：文案「持续发射冰牙…可手动停止发射」；v2 单段 `skill01_01`(0.6667s) → v3 **`skill01_01..05` 5 段首尾相接**(0.635/1.134/0.502/0.502/0.635s = 3.5667s; 03→04 seam 0.03°)。
- **C 数据缺 9 项**（详见 `Evidence/m6/skill_anim_c/gap.md`）：girl007 Support（无 dodge/base_dodge PSA，现 skill04 无位移）；girl001b Burst（12.0s 偏长，无法验证 skill03_02 是否属原 montage，未删段）；girl007a Normal（长按蓄力引爆无对应段证据）；6 个 Burst 的 Curtail `_skip`（girl001a 1101301、girl002a 1102301、girl002b 1202301 文案明确可提前结束、girl007a 1107301、girl020 1020301、girl020a 1120301 可再按结束；recon 全量无任何 `*skip*.psa` → 无法导入，C++ 打断仍 StopSkillAnim，未改 C++/未开新 CVar）。
- **证据**：`Evidence/m6/skill_anim_c/`（`changed/` 4 改项 1600×900 重拍 + girl020 t=0.7 / girl002a t=1.2 追加 2 张；`boards/changed_before_after_board.jpg` 4×2 前后对比；`skill_text.*`、`audit.json`、`gap.md`、`montage_report_v3.json`、`import_report_v3.json`、`auto10_stats.json`、`_audit_checks*.json`）。
- **测试/回归**：无 C++ 改动，`build_and_test_cpp.ps1 -ExpectedMinTests 41` **41/41**；gate `area01_skills` ok=True（cook 8766/0 fallbackHits 0；standalone cleared 77 kills/76 waves/602.86s，skillCasts 59 == `CBJQ_SKILL_ANIM` 59 == `CBJQ_SKILL_VFX` 59（全 montage）、MISSING 0、fallback 0；audit fallback 0；manifest 117,300 B/278 tracked）；**auto10**（`area01_skills_c_auto10`，`auto10_skillsc1..10`）：**10/10 cleared**、kills 77×7+76×3（waves 76×7/75×3）、`CBJQ_SKILL_ANIM` 581 == `CBJQ_SKILL_VFX` 581 == `skillCasts` 581、MISSING 0、INTERRUPT 131、material fallback 0。
- **边界**：未改玩法数值/伤害/CD/SkillInfo 真值/任务/灯光/默认 ini/OpenSR/FSR/Area02/1021；未重导网格/骨架/贴图（仅补导 5 条 AnimSequence + 重建 montage）；uasset/大图不入 Git。提交：修复 `9683376`，文档本 commit。

## 43. 2026-12-30 M6 登录界面（离线复刻原版 Login 流程 + 3D 登录场景 /Game/Maps/L_Login）
- **原版对照**：`Evidence/m6/login/original_logic.md`（摘录 `Login.lua`/`umg_login.lua`/`ui.txt`/`login.txt`/`loginscreen.txt` 出处 + 复刻/略去对照；略去 XGSDK/防沉迷/扫码/海外区服/语言/版本更新下载/改名引导/无网提示/音乐）。对照表 `skill_text` 由 C 档脚本生成，登录无关。
- **C++（新增，风格同 CBJQ*.h/cpp）**：
  - `CBJQLoginFlow.{h,cpp}`：纯逻辑 `EState {Login,Connecting,Logined,Notice,ConnectFail}` + `EAction` 状态机 `Transition`；`GenerateToken(Unix秒)`→`Tgame_<秒>`；`NormalizeAccount`；Token 持久化 `GameUserSettings [CBJQ] LoginToken`（自实现 ini 读写 `ReadIniString/WriteIniString/LoadSavedToken/SaveSavedToken`，往返测试）；`VersionText()` = "W"+`[/Script/EngineSettings.GeneralProjectSettings] ProjectVersion`（缺省 "W0"，实测 `W1.0.0.0`）；`MainMapPath()=/Game/Maps/L_M5_Mission`、`LoginMapPath()`；`IsLoginRequired/ParseLoginCVarArg`（`-CBJQNoLogin`、`r.CBJQ.Login` 默认 1、`-CBJQLogin=0|off`）；`-CBJQLoginConnectSec`（默认 0.8）、`-CBJQLoginPresetState`、`-CBJQLoginGirl`、`-CBJQLoginShot[/Delay]`、`-CBJQLoginAuto`。
  - `UCBJQLoginWidget`（UUserWidget，`NativePaint` 画全部 UI + Slate 输入事件）：标题「尘白禁区」+ `SNOWBREAK: CONTAINMENT ZONE` + `OFFLINE LOGIN · 离线复刻`、左下 `W<版本>` 与「服务器：本地离线」、账号输入框（预填已存 token / 占位「留空则自动生成账号」/闪烁光标）、按钮「开始游戏」「切换账号」「公告」「退出游戏」、公告弹窗、连接中遮罩「正在连接…」、连接失败弹窗；鼠标点击命中检测（`NativeOnMouseButtonDown`）+ 键盘输入（`NativeOnKeyChar`/Backspace）+ Enter 提交 + Esc 关弹窗 + hover 高亮。原版 logo 贴图未导，用文字标题。
  - `ACBJQLoginGameMode`（`/Script/CBJQ.CBJQLoginGameMode`）：跳过逻辑（no-login 直接 OpenLevel 主关卡）；运行时生成 3D 场景（girl001 默认，`-CBJQLoginGirl=girl001|girl002|girl007`：现有 `Operators/<g>/Meshes/<g>_Body`+`<g>_Face`，播放现有 `<g>_ui_login01` 循环动画，face 挂 `Bip001-Head` 用 rest-pose 共轭四元数；girl001 自动按 anim/mesh skeleton 匹配 `Operators/girl001` 或 `Girl001AnimLibrary` 资产）；相机 3/4 前右构图（角色在右侧，左侧 620px 给面板）；开始游戏→空 token 自动生成 `Tgame_<Unix秒>`+保存→Connecting（默认 0.8s）→`Logined` 日志→`OpenLevel('/Game/Maps/L_M5_Mission')`（命令行参数保留）；切换账号→新 `Tgame_` 写框+保存；退出→QuitGame。日志 `CBJQ_LOGIN state=.. token=.. version=.. elapsed=.. why=..` / `CBJQ_LOGIN logined ...` / `CBJQ_LOGIN open_level map=..` / `switch_account` / `shot=..`。
- **地图**：`Pipeline/ue/build_login_level.py` 可复建 `/Game/Maps/L_Login`（本地 umap 不入 git）：新关卡（无天空→暗背景）+ WorldSettings GameMode = `CBJQLoginGameMode` + 3 盏不同 ForwardShadingPriority 的彩色方向光（青 key/蓝 rim/品红 fill）+ 非绑定 PostProcess + PlayerStart；重跑时加载已有地图清空 actor 重建（同会话 delete+new_level 会失败）；不新增/不修改材质（现有 M_CBJQ_WorldOpaque 在彩光下过亮已弃用墙体/地板，改为暗色虚空舞台）。`DefaultEngine.ini`：`GameDefaultMap=/Game/Maps/L_Login`（`EditorStartupMap=/Game/Maps/L_Dev_Lookdev` 不变）；`run_cook_m6.ps1` 地图列表补 `/Game/Maps/L_Login`。
- **测试**：新增 4 个纯逻辑测试（`CBJQ.Login.StateMachineAndFlags`、`TokenGenerateAndNormalize`、`TokenPersistenceRoundTrip`、`VersionMapAndPreset`），`ExpectedMinTests` 45，**45/45** 通过。
- **证据**（`Evidence/m6/login/`，gitignore）：`raw/` 6 张 1600×900（`login_login`、`login_switch`（切换账号后 Tgame_ token）、`login_notice`、`login_connecting`、`login_connectfail`、`main_hud_after_login`（登录后 L_M5_Mission HUD 实机））；`board.jpg`（6 格，`Pipeline/build_login_board.py`）；`original_logic.md`；`login_report.json`（shots 6 / stateSequence / token `Tgame_1798595804` / elapsed 0.801s / version `W1.0.0.0`）；`level_build.json`；`gate_summary.json`。
- **登录 gate**（`Pipeline/run_login_gate.ps1`，`/Game/Maps/L_Login -game -CBJQLoginAuto -CBJQLoginConnectSec=0.8 -CBJQAuto -CBJQTimeScale=10`）：**ok=True** — `Login(token saved/生成)→Connecting→Logined(elapsed 0.802s, W1.0.0.0)→open_level L_M5_Mission→任务 cleared 77 kills/76 waves/603.23s`，`CBJQ_SKILL_ANIM 56 == CBJQ_SKILL_VFX 56 == skillCasts 56`，MISSING 0，fallback 0，HUD 截图存在。**退出阶段 exit=777004**（`CBJQ_M5_REPORT` 之后进程关闭时 EXCEPTION_ACCESS_VIOLATION，与 §39 记录的间歇性退出崩溃同族；gate 仅在完整流程+报告 cleared 时接受并单列 `exitCrashAfterReport=true`）。
- **回归**：既有 gate `area01_skills`（显式传 `/Game/Maps/L_M5_Mission`，`-SkipBuild -SkipDemo -TimeScale 10`）**ok=True**：standalone 72.2s cleared、audit fallback 0、cook 含 L_Login 0 错、manifest 118,206 B / 280 tracked files。
- **边界**：未改玩法数值/任务/默认灯光预设/FSR/OpenSR/area02/`L_M5_DemoLevel_1021`；未重导网格/骨架/贴图；uasset/umap/大图/日志不入 Git。
### 43.1 改用原版登录背景图（2026-12-30 追加）

## 45. 2026-12-30 登录后主界面（L_Main 大厅 v1 闭环）
- **依据**：原版 `Login.lua`（Event.Logined → GoToMainLevel → Map.Open(2)）与 `UMG/Main/umg_main.lua`（3D 看板 PreviewSkinMain/PanelRoomPre、BtnTouch1..8 互动、LevelBtn→Dungeons、QuickBtn、BtnMission/BtnDorm/BtnRole/BtnShop/BtnBag/BtnHandbook/BtnGacha/BtnSetting/BtnMail/BtnNotice/BtnNewTask）。原版 UMG 坐标/图标在软著范围内只有 Slate PNG 导出，**按钮位置按功能分组复原、图标用文字 + 现有 `/Game/CBJQ/UI/T_UnitPortrait_<unit>`**。
- **流程**：`L_Login`（默认简化启动页 点击进入）→ `CBJQ_LOGIN open_level map=/Game/Maps/L_Main` → `L_Main`（`CBJQMainMenuGameMode` + `CBJQMainWidget`）→ 点「作战」→ `/Game/Maps/L_M5_Mission`（任务玩法照旧）。`-CBJQLoginToMission` 登录后直进任务（`run_login_gate.ps1` 用它保持原 gate 判定）；`-CBJQNoLogin` 跳过登录页直接进 `L_Main`；`-CBJQLoginAuto` 等开关不变。
- **新地图**：`Pipeline/ue/build_main_level.py` → `/Game/Maps/L_Main`（WorldSettings GameMode=`/Script/CBJQ.CBJQMainMenuGameMode`，三色 key/rim/fill 灯与 L_Login 同参数、PPV、PlayerStart；无静态几何，本地 umap 不入 Git），报告 `Evidence/m6/mainmenu/level_build.json`（ok=true，5 actors，0 errors）。
- **C++**：
  - `CBJQMainMenu.h/.cpp`（纯逻辑）：地图路径（`LobbyMapPath`/`LoginMapPath`/`MissionMapPath`/`HouseMapPath`）、角色/时装表运算（`NumUnits=10`、`WrapIndex`、`FindUnitIndex`、`FindOutfitIndex` 跨角色 token 回落到角色基础时装、`ClampOutfitIndex`、`StepOutfitIndex` 只在归属单位内循环）、1600×900 布局与命中测试（`MakeMainLayout`/`HitTestMain`/`HitTestRolePanel`/`HitTestSettings`，12 个主按钮互不重叠）、看板动作后缀表（`BodyIdleSuffixFor`/`FaceIdleSuffixFor`/`TouchAnimSuffixesFor`）。
  - `CBJQMainMenuGameMode`：3D 看板角色 `ACBJQOperativeCharacter`（出生 Z=96 胶囊中心使脚落地；高端相机 Loc(360,40,150) LookAt(0,70,95) FOV40 使角色在右侧）；切换角色/时装通过 `r.CBJQ.Unit` / `r.CBJQ.Skin` + `ApplyOperativeVisuals` + `SetHouseAnimOverride`（默认 `show_stand01`/`base_idle01` + 脸 `dlg_rest_idle01`/girl020 `a_stand01`）。日志 `CBJQ_MAIN state=enter|apply|rolepanel|setting|open_level|touch_anim|unit_switch|outfit_switch|shot|sim`。开关：`-CBJQMainUnit=`、`-CBJQMainOutfit=`、`-CBJQMainPreset=rolepanel|setting`、`-CBJQMainSim=level|role|setting|touch|dorm|unit|outfit`（`-CBJQMainSimDelay=` 默认 1.5s）、`-CBJQMainShot=`+`-CBJQMainShotDelay=`。
  - `CBJQMainWidget`：透明底（3D 场景在 Widget 后面可见）；顶部玩家信息条（头像=当前看板角色头像、指挥官、Lv.60、钻石/金币 0、版本 W1.0.0.0、公告/邮件/设置）；左侧功能列 任务/角色/背包/图鉴/商城/抽卡/新任务；右下 宿舍 + 作战；角色/时装面板（10 张角色卡 + 仅当前角色归属的时装行，选中高亮，点击立即应用；面板层高于按钮文字层）；设置弹窗（返回登录 / 退出游戏 / 关闭）；未开放按钮 toast「未开放」。键鼠：点击按钮路由、点看板角色（右侧触摸区）循环现有待机/互动片段、←/→ 换角色、↑/↓ 换时装、Esc 关面板/开设置（不直接退出）。
  - `CBJQLoginFlow`：新增 `LobbyMapPath()/PostLoginMapPath(bool)/IsLoginToMission()`；`CBJQLoginGameMode::OpenMainMap` 按 `PostLoginMapPath(IsLoginToMission())` 开地图，日志 `CBJQ_LOGIN open_level map=.. to_mission=..`。
- **测试**：新增 `CBJQ.Main.LobbyLayoutAndSelection`（地图路由、10 角色/30 行时装表一致性、角色索引/中文名/越界、跨角色时装回落、clamp/step 单位内边界含单时装单位、1600×900 与 1280×720 按钮命中、按钮互不重叠、角色面板 10 卡 + 时装行、设置弹窗 0/1/2/-1），`ExpectedMinTests` 48→**49**，**49/49 通过**。
- **Gate**：新增 `Pipeline/run_main_gate.ps1`（L_Login 模拟点击进入 → L_Main → 1.5s 后 `-CBJQMainSim=level` 点作战 → L_M5_Mission 任务跑完）：**ok=True**，`hasLogined/hasOpenLobby/hasMainEnter/hasMainApply/hasMainOpenLevel/cleared` 全真，`anim 57 == vfx 57 == casts 57`，`MISSING 0`，exit 777004（报告后 shutdown 崩溃，已知），wall 74.3s。`run_login_gate.ps1` 加 `-CBJQLoginToMission` 后仍 **ok=True**（wall 72.7s，57==57==57，MISSING 0）。
- **截图（1600×900）** `Pipeline/run_mainmenu_shots.ps1` → `Evidence/m6/mainmenu/raw/`：`lobby_default.png`（girl001+skin01101 默认主界面）、`lobby_unit_outfit.png`（`-CBJQMainUnit=girl002a -CBJQMainOutfit=skin02202` 换角色/时装）、`role_panel.png`（`-CBJQMainPreset=rolepanel` 角色面板）、`mission_hud_1600.png`（直接 L_M5_Mission 的 `-CBJQHudShot` 1600×900，另有 gate 的 1280×720 `main_hud_after_level.png`）；`Evidence/m6/mainmenu/report.json`。
- **未做 / gap**：原版 UMG 精确坐标与图标（导出里无）→ 按功能分组复原、文字+现成单位头像占位；看板 2D 背景 CG/Spine 背景（Bg_Cg/uw_mainbgcg）未做（L_Main 为暗色空场景 + 与登录同灯光）；原版 8 个看板互动动作未导出，点角色只循环现有 show_stand01/show_idle01/base_idle01（girl001 另 house_stand01/ui_shy01）；任务/背包/图鉴/商城/抽卡/邮件/公告/新任务 摆位但未开放；宿舍接现有 `L_House_Girl001`（结束后仍回 L_M5_Mission）；玩家头像/昵称/Lv/货币为占位（无存档）；`L_Main.umap` 不入 Git。

## 8. 附：asset_id_map gaps（节选）
# 缺口清单（asset_id_map gaps）

自动生成，共 46 条（按 area 分组）。


## anim

- **G041** `variant_house_*` — girl001 之外的 house 身体/对话动画未导入；girl001 已导 3+3 条身体（stand/knee/watchtv + thank/controller_stand/pub_idle）+ 4 条对话脸，QTE 成功用 house_thank01  
  后续：从 anka_pack/animations/<girl>_01/Anim/house 与 characters_unpack/anims/<variant>/AnimPart00 按需导入；名字见 animations 节点
- **G042** `manifestation_ikbsface / ul_shy / gacha` — 源里可用但未导入（见 animations.notableUnimportedSamples，共 7 类 5743 条未导源 PSA）  
  后续：做对应 unit 演出/技能/展示时，从 characters_unpack/anims/<variant>/AnimPart00 或 anka_pack/animations/<variant>/AnimPart00 导入对应 PSA
- **G043** `montage` — SkillInfo 的 AM_girlXXX_skill/NN 蒙太奇未导入，C++ 使用 MontageLength 时间轴  
  后续：如要真实动作演出，解包 Montage+对应 Sequence 资产后绑定

## audio

- **G037** `voice_src wem<->Vo_wav` — 6 个 wem 与 6 个 Vo_girl002/007_{burst,enter,skill}.wav 只有组级对应，逐条文件对应未落盘  
  后续：重新用 vgmstream 解码时输出 hash/name 映射表或读原 bnk 事件表
- **G038** `SFX_Hit` — 是受击人声不是武器命中拟音；Weapon.bnk/Character_Common.bnk 媒体 ID 未解析  
  后续：解析 bnk media id 或从 anka_pack/voice/wav 找武器命中音

## house_scene

- **G020** `girl002..girl023 (20 maps)` — 数据层已补齐（21/21 有 3DRoom 文本来源 dorm_pack；env/interact/solo/wj 目录与动画数量入表），但仍未导入场景：dorm_unpack 只导出了 house_girl001_rich.json，其余 20 个场景没有 rich.json（需用 DormGeoExtract + DormMatExtract + DormTexExport 逐场景重跑，且缺各自灯光/机位标定）  
  后续：先对 girl002/girl007 运行 DormGeoExtract（读 D:/cbjq/game paks）产出 rich geometry，再用 import_house_scene 参数化导入；当前 C++ CBJQHouseGameMode 已支持 -CBJQHouse=<girl>（缺该场景地图会落回 girl001 逻辑）
- **G021** `girl001` — 原纹理缺失：house_girl001_wj002_video_d（只读源 raw_textures 无 house_girl001_wj002_video_d.png）  
  后续：已导入替代贴图 house_girl001_wj002_t01_d 并建 MI_House_house_girl001_wj002_video_inst / MI_House_BasicShapeMaterial；地图实际引用 WorldOpaque 槽位 0（见 video_material_fix_report），原视频贴图需从原版视频屏/PAK 另取
- **G022** `girl001` — 导入报告计材质回退 WorldOpaque：BasicShapeMaterial（rich.json 中无 mesh slot 引用；地图实际引用 0 槽位）  
  后续：如需真实画面：替换替代贴图为原版视频屏贴图；BasicShape 占位可不处理
- **G023** `girl001` — 导入报告计材质回退 WorldOpaque：house_girl001_wj002_video_inst（rich.json 中无 mesh slot 引用；地图实际引用 0 槽位）  
  后续：如需真实画面：替换替代贴图为原版视频屏贴图；BasicShape 占位可不处理
- **G045** `lighting` — girl001 场景用自建简化日光+4 点光，非原 house 光照/后处理  
  后续：若要还原原版氛围，从 house_girl001.umap / house001_light 导出灯光与 postprocess 参数
- **G046** `house_map_count discrepancy` — 任务简报称 23 个 house_girlXXX，但 raw Maps/House 实际 21 个（girl001-008,010-018,020-023）；Environment/09House 另有 girl000 公共家具 7 个目录  
  后续：以实测 21 个为准；若新版游戏新增 girl019/girl009，请重新解包对照

## house_unlock

- **G024** `girl003` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl003 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G025** `girl004` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl004 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G026** `girl006` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl006 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G027** `girl007` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl007 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G028** `girl011` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl011 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G029** `girl012` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl012 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G030** `girl013` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl013 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G031** `girl016` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl016 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G032** `girl018` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl018 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G033** `girl020` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl020 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G034** `girl021` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl021 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G035** `girl022` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl022 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G036** `girl023` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl023 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件

## other_character

- **G002** `girl003` — 未接角色（妮塔）：2 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G003** `girl004` — 未接角色（芙提雅）：4 形态 / 14 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G004** `girl005` — 未接角色（茉莉安）：4 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G005** `girl006` — 未接角色（晴）：3 形态 / 8 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G006** `girl008` — 未接角色（芬妮）：4 形态 / 18 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G007** `girl010` — 未接角色（肴）：3 形态 / 12 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G008** `girl011` — 未接角色（恩雅）：3 形态 / 11 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G009** `girl012` — 未接角色（猫汐尔）：3 形态 / 8 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G010** `girl013` — 未接角色（瑟瑞斯）：3 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G011** `girl014` — 未接角色（辰星）：3 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G012** `girl015` — 未接角色（凯茜娅）：3 形态 / 13 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G013** `girl016` — 未接角色（伊切尔）：1 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G014** `girl017` — 未接角色（苔丝）：2 形态 / 5 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G015** `girl018` — 未接角色（薇蒂雅）：2 形态 / 6 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G016** `girl021` — 未接角色（奈莉德）：1 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G017** `girl022` — 未接角色（克罗瑞娜）：1 形态 / 2 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G018** `girl023` — 未接角色（米娅）：1 形态 / 3 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G019** `girl024` — 未接角色（）：1 形态 / 2 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补

## ref

- **G044** `AnitAmend resource ID table` — AnitAmend 仓库只有 ResourceAmend.lua + 模型/House/Scene 局部资产，没有资源 ID→路径表；无法用它核对 skin/skill ID  
  后续：需要时用资源 ID 表可从 Riki-Universal 的 resource.txt（PR17 中已移除）或官方配置表另取；当前以本地 cardskin/resource/SkillInfo 为准

## skill

- **G001** `1020301` — girl020 / 印承三宝 标记 placeholder_cost_mapping: unsupported_cost_attribute_sangzhi_Shot_mapped_to_0_placeholder  
  后续：核对 SkillInfo costKind=sangzhi_Shot 对应的真实资源类型；若为占位需补 CBJQTypes 资源枚举与 HUD 显示

## ui

- **G039** `portraits` — 10 个 T_UnitPortrait_* 与 4 个 T_Portrait_Girl* 仍为自渲染占位；只读源里只有 anka_pack/images/Game/Spine/Hero/Girl001b 的 Spine 贴图（Live2D），icon_src 196 张仅 skill 图标 + 1 张战斗背景，无原版 FashionHead/Portrait 图；ue4tool cutsprite 批量导出需另起 PAK_UI 流程  
  后续：如需原版头像：对 PAK_Game_UI_* 用 ue4tool cutsprite 导出 Icon/FashionHead 与 Icon/FashionIcon 图集后替换（参考 icon_src 导出流程）
- **G040** `T_Skill_girl00X_E/Q` — 早期自绘后被原版 skill 图标裁切替换，仍非完整 HUD 布局/等级框  
  后续：如需原版 HUD 外观从 PAK_UI 解完整图集，当前 HUD 视觉已够用


## 9. 输出要求（请按此格式回答，中文）
1) 对现状的判断与最大风险（5 条以内，直白）。
2) 未来路线图：分 3 个阶段（近期 1–2 周 / 中期 / 长期），每阶段 3–5 个里程碑，标注依赖关系与价值（玩家可感知 vs 技术债）。
3) 下一轮最推荐做的 **3 个任务**（排序），每个给出：标题、为什么现在做、目标与验收（可量化：截图/gate/测试数字）、涉及文件/资产、估计复杂度（S/M/L）、风险与回退。
4) 你认为总控没列到但重要的事（至多 5 条）。
5) 一句话总评：现在最该干什么。
注意：不要编造本工程没提到的资产/工具；不确定的地方写明“需总控核实”。
