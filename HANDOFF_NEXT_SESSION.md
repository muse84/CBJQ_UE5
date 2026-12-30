# 《尘白禁区》UE5 重建项目 — 新对话交接文档（2026-12-24）

> **2026-12-30 登录 fix7：鼠标点不进去（Visible 修复）+ 只保留 Spine 版本**
> - 根因：UUserWidget 默认 SelfHitTestInvisible；`UCBJQLoginWidget`/`UCBJQMainWidget` NativeConstruct 加 `SetVisibility(Visible)`；新增 `CBJQSlateClick.h` + `-CBJQLoginSimInput=slate_click` / `-CBJQMainSim=slate_level` 走真实 FSlateApplication 命中；日志 `CBJQ_LOGIN click_received` / `CBJQ_MAIN click_received`。login gate（默认 slate_click）ok=True 73.8s 57==57；main gate（slate_click+slate_level）ok=True 76s 59==59。
> - 版本：`SpineOnlyBGIndexes/NextSpineBGIndex` 过滤静态 key，保留 26 / 剔除 17（`Evidence/m6/login/fix7/versions.md`）；`-CBJQLoginBG=dlc02` → `bg_static_rejected fallback=013`；截图 001/013/025 均 source=spine。测试 50/50。README §43.7.4。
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
> **2026-12-30 M6 登录界面（离线复刻原版 Login + 3D 登录场景 /Game/Maps/L_Login）**
> - 原版对照 `Evidence/m6/login/original_logic.md`。C++ 新增 `CBJQLoginFlow.{h,cpp}`（状态机/GenerateToken/Token 持久化 GameUserSettings [CBJQ] LoginToken/VersionText W+ProjectVersion/MainMapPath/命令行解析）、`CBJQLoginWidget.{h,cpp}`（NativePaint + Slate 输入：账号输入/鼠标点击/Enter/Esc，按钮 开始游戏/切换账号/公告/退出游戏，公告/连接中/失败弹窗）、`CBJQLoginGameMode.{h,cpp}`（`r.CBJQ.Login` 默认 1，`-CBJQNoLogin`/`-CBJQLoginAuto`/`-CBJQLoginPresetState`/`-CBJQLoginPresetSwitch`/`-CBJQLoginConnectSec`/`-CBJQLoginGirl`/`-CBJQLoginShot`，日志 `CBJQ_LOGIN ...`，成功 OpenLevel `/Game/Maps/L_M5_Mission`）。
> - 地图 `Pipeline/ue/build_login_level.py` → `/Game/Maps/L_Login`（暗背景 + 3 彩色方向光 + PPV/PlayerStart + GameMode 覆盖；运行时生成 girl001/002/007 现有 mesh 播 `<g>_ui_login01` 循环动画 + face）。`DefaultEngine.ini` `GameDefaultMap=/Game/Maps/L_Login`（EditorStartupMap 仍 L_Dev_Lookdev）；`run_cook_m6.ps1` 地图列表含 L_Login。
> - 测试 **45/45**（+4 登录测试，ExpectedMinTests 45）。登录 gate `Pipeline/run_login_gate.ps1` ok=True：Logined 0.802s / token Tgame_1798595804 / W1.0.0.0 → L_M5_Mission cleared 77 kills / 56 casts==56 anim==56 vfx / MISSING 0；退出阶段 exit=777004（报告写完后 shutdown 崩溃，同 §39 同族，gate 记 exitCrashAfterReport=true）。
> - 证据 `Evidence/m6/login/`：raw 6 张 1600×900 + board.jpg + login_report.json + level_build.json + gate_summary.json + original_logic.md。
> - 回归 gate `area01_skills` ok=True（显式 map 不受 GameDefaultMap 影响；cook 含 L_Login 0 错；audit fallback 0；manifest 118,206 B/280 files）。README §43，plan 附录 AE。
> **2026-12-30 M6 技能动画 C 档：技能文案对照审计 + 4 项选段修复**
> - 对照表 `Pipeline/build_skill_text_table.py` → `Evidence/m6/skill_anim_c/{skill_text.json, skill_text.md}` 与 `audit.json`（A17/B4/C9/D0）、`gap.md`。
> - B 修（改 `Pipeline/ue/import_skill_anims.py` 段表，重建 30/30 `montage_report_v3.json` ok=True、多段 11）：girl020 Normal stand_start→**stand_loop**→stand_end（1.3s，去掉 shoot_01/02/03）；girl001 Support 去 prop 单段 skill04（2.1s, rate 2.68955, eff 0.7808 误差 0）；girl001a Support 去 prop 单段 skill04（1.4s）；girl002a Normal 连发 5 段 skill01_01..05（3.5667s）。
> - C gap（未改）：girl007 Support 无 dodge PSA 无位移；girl001b Burst 12s 无法验证；girl007a Normal 蓄力引爆段无证据；6 个 Burst curtail `_skip` 在 recon 无任何 skip PSA（未改 C++/未开 CVar）。
> - 证据：`skill_anim_c/changed/` 6 张 1600×900 + `boards/changed_before_after_board.jpg`；`auto10_stats.json`（`area01_skills_c_auto10`）：10/10 cleared、kills 77×7+76×3、SKILL_ANIM 581 == SKILL_VFX 581 == skillCasts 581、MISSING 0、fallback 0。
> - 测试/回归：无 C++ 改动 **41/41**；gate `area01_skills` ok=True（cook 8766/0；standalone 59/59/59；audit fallback 0；manifest 117,300 B/278 files）。README §42，plan 附录 AD。提交：修复 `9683376` + 文档。
> **2026-12-30 M6 技能动画 B 档：30/30 技能、多段 Montage、montage 时机 VFX**
> - 缺口补齐：girl002b Normal 主段 `skill01_f`（2.3333s）/ girl020a Normal 主段 `skill01a`（3.3333s）→ 30/30；脚本 `Pipeline/probe_skill_anims_v2.py`，报告 `Evidence/m6/skill_anim_b/{probe_skill_anims_v2,import_report_v2,montage_report_v2}.json` + `gap.md`；导入 47/47（`import_skill_anims.py` 支持 `CBJQ_SKILL_EVID_SUBDIR/CBJQ_SKILL_PROBE_FILE/CBJQ_SKILL_IMPORT_REPORT`）。
> - 多段 Montage：`UCBJQSkillAnimRepairLibrary::SetMontageSegments`（C++，单 slot track 顺序 FAnimSegment，Default section 覆盖全轨，SetCompositeLength）+ `build_skill_montages.py` 重写（复用已有 montage 原地重建）；30/30 ok，12 个多段；girl001 N/B/S RateScale=Σ段长/真值（2.0 / 1.03938 / 5.3791，effective 0.9667/4.2333/0.7808 误差 0）；段边界对比图 6 张 + `boundary_compare_board.jpg`（差异 58.3%/6.4%/29.3%）。
> - VFX 时机：`CBJQSkillAnim::ComputeVfxTriggerTime`（多段=最后一段起点，单段=50%，clamp）；`SyncSkillCastFromTeam` 入队（覆盖玩家与 GM auto），Tick 到点触发一次 `CBJQ_SKILL_VFX ... mode=montage|immediate t=.. len=..`；颜色/数量不变，玩法/伤害/CD/SkillInfo 未改。日志摘录 `skill_anim_b/vfx_log_excerpt.txt`。
> - 证据：`skill_anim_b/raw/` 30 张 1600×900（30/30 ok，MISSING 0）+ `boards/` 10 板 + overview + `raw_b/` 6 张；`auto10_stats.json`（`area01_skills_b_auto10`）：10/10 cleared、kills 77×8+76×2、SKILL_ANIM 579、SKILL_VFX 579 == skillCasts 579、MISSING 0、INTERRUPT 123。
> - 测试/回归：C++ **41/41**（+VfxTriggerTime，ExpectedMinTests 41）；gate `area01_skills` ok=True（cook 8766/0、anim 60 == VFX 60 == casts 60、fallback 0、audit fallback 0、manifest 117,276 B/275 files）。README §41 B 部分，plan 附录 AC。
> **2026-12-30 M6 技能动画 A 档：皮肤变体骨架检查 + girl020 皮肤入口 + 26 变体证据**
> - 探测 `Pipeline/ue/probe_skill_variant_skins.py` → `Evidence/m6/skill_anim_variants/variant_skeleton_probe.{json,md}` + `gap.md`：26 变体中 6 个 unit 变体与 owning unit 骨架同序同集，20 个非 unit 服装变体骨架不一致（骨数/顺序不同）。
> - C++：`CBJQSkillAnim::CompareBones` + `CBJQOperativeCharacter::CheckSkillMontageSkeleton`（`StartSkillAnim`/`ApplyPresetSkillDiag` 播放前比较 mesh/montage 骨架）；兼容打 `CBJQ_SKILL_ANIM_SKELETON`，不一致打 `CBJQ_SKILL_ANIM_SKELETON_MISMATCH ... fallback=timeline`（每 variant+role 一次）；`FCBJQCharacterSkin::Entries()` 补 girl020 族 5 项（总 26）；C++ **40/40**（`ExpectedMinTests` 40，+CompareBones/OutfitVariantStaysInOwningUnit，SkinResolve 26 项）。
> - 证据：`skill_anim_variants/raw/` 20 张 1600×900（非 unit 变体 Burst preset，全 ok；日志有 CBJQ_SKIN + MISMATCH，MISSING 0，姿态为变体 body 回退，无 T-pose）、`boards/*_variants_board.jpg` + `variant_overview.jpg`；换肤实战 `area01_skillvar/`（-CBJQSkin=girl001a_02：cleared/77 kills/MISSING 0/fallback 0）。
> - 回归：gate `area01_skills` ok=True（cook 8766/0、audit fallback 0、manifest 116,681 B/272 files）。README §41（A 部分），plan 附录 AB。
> **2026-12-29 M6 角色技能动画（10 unit × 3 技能 AnimMontage + C++ 播放 + girl020 skeleton 修复）**
> - 盘点/导入/合成：`Pipeline/ue/probe_skill_anims.py`（`Evidence/m6/skill_anim/probe_skill_anims.json` + `gap.md`，30 技能 28 可播，缺 girl002b Normal 1202101、girl020a Normal 1120101）→ `import_skill_anims.py` 37 条 AnimSequence `/Game/CBJQ/Characters/<girl>/Anims/Skill/<unit>_<role>_<src>`（0 错）→ `build_skill_montages.py` 28 个 Montage `/Game/CBJQ/Characters/<girl>/Montages/AM_<unit>_<role>`（1 section Default/slot DefaultSlot，挂首段主序列；girl001 base 用真实 montageLength 调 rate_scale，误差 0）。均可 `CBJQ_SKILL_ROLLBACK=1` 回滚。
> - C++：`CBJQSkillAnim.{h,cpp}`（CVar `r.CBJQ.SkillAnim` 默认 1，`-CBJQNoSkillAnim`/`-CBJQSkillAnim=0|off` 关闭；`-CBJQPresetSkill=<role> -CBJQPresetSkillTime=<t>` 只读诊断；`-CBJQHudShotOnSkill` 施放中 HUD 截图）；`CBJQOperativeCharacter` 通过 Team 槽 LastCastWorldTime 轮询触发单节点 `PlayAnimation(UAnimMontage)`；bCanMove=false 禁移动、FaceToSkillAim/FaceToAim 540°/s 转向、命中/切槽/隐藏/结束中断；缺失 warn 一次并回退旧时间轴；日志 `CBJQ_SKILL_ANIM ...` / `CBJQ_SKILL_ANIM_INTERRUPT` / `CBJQ_SKILL_ANIM_MISSING`；VFX/伤害时间点未改。
> - **修复**：`/Game/CBJQ/Operators/girl020/Meshes/girl020_Body` 的 Skeleton 原为 null（girl020 base 所有动画曾不生效）；新 `Pipeline/ue/fix_girl020_body_skeleton.py` + `UCBJQSkillAnimRepairLibrary::LinkMeshSkeleton` 重挂已有 `girl020_Body_Skeleton`（不重导网格/骨骼/贴图）；`fix_girl020_skeleton_report.json` saved=true，日志 `has no skeleton` 0。
> - 证据（`Evidence/m6/skill_anim/`）：`raw/` 33 张 1600×900（10 unit×3 Realistic + girl001×3 Original）、`boards/*_board.jpg` + `overview.jpg`、`hud_skill_shot.png`、`shots_run.json`（33 ok=True）、`import_report.json`、`montage_report.json`、`auto10_stats.json`。
> - 测试/回归：C++ **38/38**（新增 5 个技能动画测试，`ExpectedMinTests=38`）；gate `area01_skills` ok=True（cook 8766/0；standalone 602.78s/77 kills/76 waves/boss true+true/skillCasts 58/SKILL_ANIM 58/MISSING 0/fallback 0）；audit fallback 0；manifest 114,992 B/262 files。10× auto（`area01_skills_auto10`）：10/10 cleared，kills 77×9+76×1，SKILL_ANIM 573、MISSING 0、INTERRUPT 118。
> - 边界：未改玩法/灯光/默认 ini/Area02/1021；无复合多段 montage、无 curtail(_skip)、未导 face 技能 PSA。README §40，plan 附录 AA。
> 新对话请先完整读本文，再按“下一步执行顺序”干活。**最重要原则：先复用 DSH 已验证的现成资产，不要重新解包/导出安卡，不要重复踩已解决的坑。**

> **2026-12-29 FSR 宿主 × NeuralHub v0.9.0 DLSS-NR 外部实验（暂停，外部 opt-in，不改默认；dlss5_nr_external §10 + host_fsr/README.md、plan 附录 Z）**
> - DLL 310.8.0.0 被 NeuralHub 接受（153 tensors match，HT 网络；CC 需 310.9.16+，未下载）；工具装 `%LOCALAPPDATA%\Danielblnc\NeuralHub`，DLL 副本 `G:\tools_dlss5\NeuralHub\dll\`。
> - `UnrealEditor-Cmd -game` 实际加载 version.dll stub + neuralhub_host 并挂钩 FFX；但需两个进程级 workaround：`-ini:Engine:[ConsoleVariables]:r.FidelityFX.FI.Enabled=0`（否则首帧 `FFXD3D12Backend.cpp:888` 因 FSR-FG 被 hook 断言崩溃），以及把游戏 FSR 4.1.2/4.0.2 DLL 复制到 `Engine\Binaries\Win64`（否则 NeuralHub 4001 文件夹扫描 CUT 预载自带 4.1.1/4.0.1）。
> - 生效证据：日志 HT 权重 140.8 MB、`running at the upscaler (pre-upscale)`、`nrdx: pre-upscale copy 1067x601/949x534`（913 次）、VRAM 预留 ours 478–497 MB、交互日志 GPU work 2.856 ms/frame；`backend=fsr` + FSR provider 4.1.2。End overlay 截图未采到。
> - 同机位 preset（1423×889，FSR-only→FSR+NR）：Realistic MAE 8.08/PSNR 26.81/锐度 0.944×；Original MAE 9.17/PSNR 25.59/锐度 0.95×；无花屏/拖影，差异以轻微色调/对比为主（含 idle 相位差），无显著材质重绘，NR 不更锐 → 与 Magpie 0.46 对照后判定：继续暂停，不接默认/CI；引擎目录已清理恢复。

> **2026-12-29 当前材质 × FSR 4.1.2 冒烟/回归（默认后端仍 OpenSR；README §39、plan 附录 Y）**
> - `run_standalone_m6.ps1` 新增 `-ExtraArgs`（进程级传 `-EnablePlugins=FSR -CBJQUpscaler=fsr`，默认行为不变）；C++ 33/33。
> - FSR standalone（`upscale_backends/fsr_regress/`，1280×720 TS10）报告完整：cleared、logical 602.08s、77 kills/76 waves、boss 完成、fallback 0、4 角色，日志 `backend=fsr` + FSR provider 4.1.2，无编译失败/Device lost；但**进程 exit=777004**（任务结束/退出阶段 EXCEPTION_ACCESS_VIOLATION 0x3d8，引擎栈，崩溃 `UECC-Windows-BAF121E14F28957D0D4B89BC5C5FF7AA_0000`）；`fsr_retry`(640×360 TS20) 与 `fsr2`(1280×720 TS10) 均 exit=0 干净退出 → 间歇性退出崩溃 1/3，开放风险待定位。
> - Preset 对比（OpenSR vs FSR，1423×889，`compare_vs_opensr.json` + `crops/`）：Realistic MAE 2.484/PSNR 33.38/锐度 0.7401×；Original MAE 4.078/PSNR 30.83/锐度 0.68×；无花屏/伪影，FSR 略柔；未改锐度/默认 ini。
> - 默认 OpenSR gate `area01_fsr` ok=True：cook 8766 assets/0 err；standalone 603.06s/77-76/boss 完成/fallback 0；audit 1660 slots+43525 inst/fallback 0；manifest 114326 B/262 files。未改玩法/灯光/Area02/1021。

> **2026-12-29 R1-B3 身体写实第三轮（方案 2 整张 img2img / 方案 3 PBR-only，1920×1080 中近景，默认关）**
> - 方案 2：`Pipeline/body_v3_img2img.py` 整张 girl007a_04 body00 一次过（Tile 0.85，dn055/dn065/noTile）→ `body_v3/tex_src/` + workflow；无岛间接缝。
> - 方案 3：`apply_realism_body_v3.py` 建 PBR-only 弱/强（normal 1.0/1.15、1.4/1.3，pore 1.0/1.2，DiffuseTex 原图、AO 不烘 BaseColor）及组合 MI；`r.CBJQ.PilotBody` 默认 0（1 dn055/2 dn065/3 PBR 弱/4 PBR 强/5 dn055+PBR），`-CBJQRealismPilot2`=4；只作用 girl007a_04 body00。
> - 出图：新增只读 `-CBJQPresetBodyMid`；`body_v3/compare/shots_mid/` 12 张 1920×1080 No-NR HQ；对比板 `mid_board_s0/s1.png`；1:1 裁切 `one_to_one/`；`metrics.json`（s0 MAE 0.0033–0.0061、s1 0.0046–0.0158、无过曝）。
> - 结论：首选 PBR 强档（=4，零接缝零色偏可扩其他露肤时装）；要可见重绘选方案 2 dn065（=2）；默认全关。README §37、`body_v3/README.md`、plan 附录 W。

> **2026-12-29 R1-C 皮肤材质试点（颗粒 + 粗糙度破碎 + SSS 透红，默认关）**
> - 派生：`Pipeline/make_skin_c_roughness.py` → 12 张 RoughC（`skin_c/rough_src/`，脸 0.22–0.62/身体 0.30–0.58，低频/高频破碎+OilMask 油区/干燥区）；`Pipeline/ue/apply_realism_skin_c.py` → 新 SP `SP_Char_Skin_CWeak/CStrong`（distance 1.6/2.0、scattering 0.80/0.85）、母材质 `M_Char_Skin_CWeak/CStrong`、18 个 MI 到 `/Game/CBJQ/RealismPilot/SkinC/{weak,strong}/`。
> - 参数：PoreTiling 脸 12/16、身体 14/20；PoreStrength 1.20/1.55(脸)·1.20/1.50(身)；FinePoreStrength 0.75–1.0；Specular 0.46/0.50；SubsurfaceStrength 0.70/0.90；OilStrength/OilSpecBoost 提升；RoughnessTex=RoughC。
> - 开关：`r.CBJQ.PilotSkinC` 默认 0（1 weak/2 strong）或 `-CBJQRealismPilotC`；日志 `CBJQ_REALISM_PILOT skinC=..`；默认 MI/材质/贴图不动。
> - 图/指标：`skin_c/shots/` 18 张 1920×1080 No-NR HQ；板 `skin_c/compare/board_s{0,1}_slot{0,1,2}.png`（2880 宽）；`metrics.json`（脸 MAE 0.008–0.024、肩臂 0.008–0.034、Δlum/Δsat≈0、无新增过曝）。推荐弱档（=1）；默认保持 0；纯材质零接缝。README §38、plan 附录 X。

> **2026-12-28 R1-B2 身体皮肤第二档（UV 岛拆分 + dn055/dn065/noTile + 派生法线，默认关）**
> - UV 岛：`Pipeline/body_v2_uv_islands.py` → 18 岛/16 皮肤岛/11 唯一 crop（girl007a_04 body00，1024²，mask 0.644），overlay/crops 在 `Evidence/m6/realism_pilot/body_v2/tex_src/`。
> - img2img：`Pipeline/body_v2_img2img.py`（RealVisXL V5.0 + Tile 0.85，steps 28/CFG 4.5/dpmpp_2m/karras/seed 20261228）→ dn055/dn065/noTile 三档整图 + workflows；33 次全 ok；ComfyUI 用后已停。
> - PBR：Materialize 无独立 exe（仅 Unity 源/需 key 表单）、CHORD 未硬下 → 自制 numpy/Sobel（`body_v2_pbr_derive.py`）→ `BodySkinDetail_{n,r,ao}`；AO×0.6 烘焙 dn065 albedo。
> - UE 默认关：`apply_realism_body_pilot.py` → `/Game/CBJQ/RealismPilot/Body/` 7 贴图 + 4 MI；`r.CBJQ.PilotBody`（0 默认/1 dn055/2 dn065/3 noTile/4 best）或 `-CBJQRealismPilot2`；只读机位 `-CBJQPresetCloseupArm`。
> - 验收：`body_v2/compare/` 10 张手臂近景 + 2 全身 + 1:1 裁切/对比板 + `metrics.json`（MAE 0.0115–0.0325、PSNR 26.7–34.7、Tile ΔSat +0.009~+0.033、无过曝；1:1 可见岛边界接缝/best 更明显）；结论：不默认、不扩时装，演示选 dn055（保守）或 noTile（纹理强）；README §36、`body_v2/README.md`、plan 附录 V。

> **2026-12-28 R1 续：眼睛 V4 默认启用 + 贴图写实化模型试点（RealVisXL + Tile）**
> - **A**：`r.CBJQ.PilotEye` 默认改 **1**（V4 默认）；`r.CBJQ.PilotEye=0` 或 `-CBJQNoPilotEye` 回退 V3，`-CBJQRealismPilot` 兼容；默认 12 张重拍 `Evidence/m6/realism_pilot/default_v4/` 日志 eye=1、无编译失败/灰格，metrics eye ROI MAE 0.0056–0.0189。
> - **B 模型**：RealVisXL_V5.0_fp16 + TTPLanet ControlNet Tile Realistic v1 fp16 已下载到 `D:\ComfyUI9070\models\{checkpoints,controlnet}`（仓库外，SHA 见 `realism_pilot/models.md`）；ComfyUI 0.47.0 用 start-trf.bat 跑 API，生成后已停。
> - **输入/工作流**：`Pipeline/make_realism_masks.py`（skin-only mask，脸覆盖 0.8966 / body 0.999）；`Pipeline/realism_tex_img2img.py`（Tile 1.0、steps 28、CFG 4.5、dpmpp_2m/karras、seed 20261228、denoise 0.30/0.45、mask 外回贴）→ 4 张 `tex_src/` 输出 + workflow JSON。
> - **UE 试点（默认关）**：`Pipeline/ue/apply_realism_skin_pilot.py` → `/Game/CBJQ/RealismPilot/Skin/` 4 贴图 + 4 MI；`r.CBJQ.PilotSkin`（0 默认/1 dn030/2 dn045）或 `-CBJQRealismPilot` 开启；`skin_shots/` 12 张前后对比 + `skin_metrics.json`（face MAE 0.142、ΔSat +0.0125/+0.0169；body MAE 0.0027/0.0039；无新增过曝）。建议保持默认关、可选 dn030；不扩 30 套。README §35、realism_pilot README 第 5 节。

> **2026-12-28 写实化试点 R1（环境探针 + 眼睛 V4，默认关闭）**
> - 环境：`Evidence/m6/realism_pilot/env.md`（ComfyUI9070/ROCm 可用，但只有 Flux/Anima/MOSS 模型，无 SDXL 写实/ControlNet/upscale；30 分钟内跑不了，步骤 2 贴图 A/B 跳过未做假图）。
> - 眼睛 V4：`Pipeline/make_eye_v4_textures.py` + `Pipeline/ue/character_eye_v4_pilot.py` → `/Game/CBJQ/RealismPilot/Eye/M_Char_Eye_V4`（克隆 V3 母材质）+ 3 个 `MI_girl00X_eye01_V4_inst` + 6 张贴图；C++ `-CBJQRealismPilot` / `r.CBJQ.PilotEye=1` 才替换 eye01_inst 槽，默认 0 不变；`CBJQ_REALISM_PILOT` 日志。
> - 验证：`Evidence/m6/realism_pilot/{shots_before,shots_after,tex_compare,metrics_eye_v4.json}`（3 槽 × 2 风格前后 12 张 1600×900，全 ok；eye ROI MAE 0.0067–0.0206，无新增过曝/灰格/死眼）；README `realism_pilot/README.md` 有推荐。
> - 回归：C++ 33/33；gate `area01_realism` ok=True、audit fallback 0；README §34、plan 附录 T。

> **2026-12-28 按 asset_id_map gaps 补缺 A→E（武器/Support 图标/house 数据层/girl001 细节/头像核查）**
> - **A**：`Pipeline/export_weapon_models.py`（umodel-snowbreak 只读 PAK 导出）+ `Pipeline/ue/import_weapon_models.py` → `/Game/CBJQ/Weapons/WP07A`、`WP10A`（`SM_WP07A_Weapon`/`SM_WP10A_Weapon`+3 贴图+`MI_wp07a_a001a_inst`/`MI_wp10a_a001a_s_inst`+`M_WP_Surface`）；unit 表 girl001b→wp10a、girl002b/girl020a→wp07a；持枪图 `Evidence/m6/weapon_models/shots/` 4 张 ok；30/30 outfit 已接、武器 4/4。
> - **B**：`Pipeline/ue/import_unit_support_icons.py` 导入 10 张 `/Game/CBJQ/UI/T_Unit_<unit>_Sup`（10/10 ok）；HUD 仅 E/Q 槽，Support 已入库待定槽位。
> - **C**：`build_asset_id_map.py` 改双源扫描 3DRoom（dorm_pack 覆盖 21/21 girl，原 8）；RingLock 仍 8（其余 13 推断默认解锁）；其余 20 场景未导原因：dorm_unpack 仅 house_girl001_rich.json（需 DormGeoExtract 等逐场景产出）。gaps 79→46。
> - **D**：`fix_house_video_material.py` 替代视频屏贴图（T_house_girl001_wj002_video_d，residual WorldOpaque 0）；`import_house_extra_anims.py` 导入 3 条身体动画（house_thank01/controller_stand01/pub_idle01，base+variant 共 6 资产）；QTE 成 body=house_thank01；动画 284→290。
> - **E**：原版头像未找到（仅 Spine girl001b 贴图/icon_src 196 张为 skill 图标），保留自渲染，原因入 gaps。
> - **回归**：C++ 33/33；gate `area01_gaps` ok=True、audit fallback 0；README §33，plan 附录 S。

> **2026-12-28 资产与 ID 总映射（Evidence/m6/asset_id_map/）**
> - 新增 `Pipeline/build_asset_id_map.py`（可重跑）→ `Evidence/m6/asset_id_map/{README.md, asset_id_map.json, gaps.md}`：10 unit/30 outfit（已接 23/缺武器 7）、26 变体、其他 18 角色/44 形态/144 时装清单、30 技能（29 verified/1 占位 1020301）、4 武器族（wp04a/wp01a 已导）、284 已导动画（源映射 284/284）、5747 未导可用源 PSA 分类（house_*/manifestation/gacha/fight）、21 house 地图 + 8 RingLock + 8 个有 3DRoom 文本 + girl001 场景 48/72/78/44/fallback2/14、14 音频/40 UI/196 icon_src、79 条缺口。
> - 外部只读核对：AnitAmend tree（%TEMP%\anitamend，未进仓库）House 子关卡 21=21 一致，Model 目录局部匹配 21/36，无资源 ID 表（ResourceAmend.lua 只读 amend_*.txt CSV）；PR17 tools/build_36227.py 为 3.6.0.227 overlay 包构建脚本。
> - 实测 house_girlXXX 地图 = 21（非简报 23，已记入 gaps）；C++ 未动保持 33/33；gate `area01_map` ok=True、audit fallback 0；README §32，plan 附录 R。

> **2026-12-28 M6 house_girl001 宿舍场景交互（安卡希雅-时之重奏 + 缘音回响）**
> - **导入**：`Pipeline/ue/import_house_girl001.py`（回滚 `rollback_house_girl001.py`）由只读 `house_girl001_rich.json` 导入 `/Game/CBJQ/House/Girl001/`（48 mesh/72 实例/78 纹理/44 MI，2 材质回退 WorldOpaque，计数见 `house_import_report.json`）+ 地图 `/Game/Maps/L_House_Girl001`（默认 `CBJQHouseGameMode`）+ 14 条 house 脸部/身体动画（base girl001 与 variant girl001b_02）。
> - **交互**：新增 `CBJQHouse.{h,cpp}` + `CBJQHouseGameMode.{h,cpp}` + HUD house 分支：RingLock.girl001 ↔ 缘音回响（skin01302）；默认 unit girl001b + skin01302（variant girl001b_02），未解锁回退 base 并打 `needs unlock`；E 交互/下一句、F QTE、Esc 返回 L_M5_Mission；主场景 F5/5 或 `-CBJQHouse=girl001` 进入；展示阶段 `-CBJQHouseStage=<idle|talk|qte|qteok|locked> -CBJQHouseShot=<png>`。
> - **验证**：`Evidence/m6/character_house/`（`shots/` 5 张 1600×900：idle/locked/talk/qte/qteok、`logs/`、`gap.md`、report）；新增 3 单测（共 **33/33**，`ExpectedMinTests` 默认 33）。
> - **回归**：gate `area01_house` ok=True；cook 8746/0/fallbackHits 0；standalone 74.4s logical 600.64s kills 77 waves 76 boss true+true shots 3622 hits 639 visual 4；audit fallback 0；manifest 107,901 B/222 tracked。README §31，plan 附录 Q。

> **2026-12-28 M6 8 个非同构脸 UV 变体自有脸面具（`Snapshot`）**
> - **做法**：新增 `Pipeline/ue/make_variant_face_masks.py`（base 脸网格标定 6 区域 3D 高斯 → 变体自身脸网格逐顶点求场 → 按变体自身 UV 光栅化 → 变体自身 albedo 相对唇红/发暗加权 → 同 seed_life 的 fbm 雀斑/泛红/油光）→ `make_skin_variant_derived.py` 不同构分支改用生成器（不再回退 base）；26 变体全 fallback []，182 张派生图（旧 166 哈希未变）。
> - **回写**：`Pipeline/ue/apply_skin_variant_face_masks.py` 只改 8 变体（girl001b/001b_02/002b/002b_02/007a/007a_02/04/05）的 Skin_V2 `DetailAlbedoTex`/`OilMaskTex` 到自身 Derived；`rollback_skin_variant_face_masks.py` 按 `face_masks_before_state.json` 还原；`face_masks_apply_report.json` ok/0/0。007a_02/04 脸走共享 girl007a MI（同脸贴图，已更新）。
> - **验证**：`Evidence/m6/skin_face_masks/`（before/after 近景 16 对 1600×900、`face_1to1/`、`compare/`、`metrics.json`、`gap.md`）；近景 ROI |Δmean_lum| 最大 0.0709、|Δmean_sat| 最大 0.0766，无新过曝/发灰/错位。
> - **回归**：C++ **30/30**；gate `area01_masks` ok=True；cook 8746/0/fallbackHits 0；standalone 74.1s logical 602.53s kills 77 waves 76 boss true+true shots 3335 hits 635 visual 4；audit fallback 0；manifest 106,507 B/218 tracked。README §30，plan 附录 P。

> **2026-12-28 M6 形态/时装两层拆分 + 变体自有派生贴图（当前）**
> - **unit 拆分**（`Evidence/m6/character_units/gap.md`）：10 unit / 30 outfit（安卡希雅/辉夜/时之重奏、里芙/狂猎/无限之视、琴诺/悖谬、卜卜-小天师/卜卜-灵鉴）；cardskin 实测 skin20101=卜卜-小天师基础，20102-20104=元气愈养/畅饮狂欢/雨沁轻衫，20201 卜卜-灵鉴，20202 绮恋星灵；补导 girl020 家族 5 变体（26 变体）。
> - **数据/图标**：`Pipeline/make_unit_skills.py` → `Content/CBJQ/Config/unit_skills.json`（30 条真实 SkillInfo 数据；base 9 行原样保留；girl020 改真实 1020108/1020301/1020401，sangzhi_Shot 置 0 值守位）；`import_unit_ui.py` 导 20 张 E/Q 图标（icon_src）+ 10 张头像（近景裁剪 `make_unit_hud.py`）。
> - **运行时**：`CBJQCharacterUnit.{h,cpp}`（`r.CBJQ.Unit`/`-CBJQUnit=` 选形态；`r.CBJQ.Skin`/`-CBJQSkin=` 仅在当前 unit 内选时装；旧 skin id/变体名未显式 Unit 时自动选拥有 unit；跨 unit → `CBJQ_SKIN_CROSS_UNIT` 回退 unit 基础 outfit；其他槽 family token 静默忽略）；`CBJQTeamSubsystem::RefreshSlotUnit` 切技能/重置 CD + 打 `CBJQ_UNIT slot=.. unit=.. outfit=..`；`CBJQHUDWidget` unit 名/时装名/头像/E-Q 图标按 unit 切换；武器：仅 wp04a 可用，时之重奏/无限之视/灵鉴 沿用槽 base。
> - **展示**（`Evidence/m6/character_units/`）：40 张 unit 图（10×R/O×近景/全身）+ 15 张 girl020 时装图 + `unit_girl001a_hud.png`（HUD 实机非 base unit：安卡希雅-辉夜+辉夜图标头像）+ `units_overview.jpg`、`slot0..3_units_board.jpg`（30 outfit 行缺格 0）。
> - **变体派生贴图**（`Evidence/m6/character_skins/gap.md` 第 4 节）：`make_skin_variant_derived.py` 生成 166 张（26 变体×自有贴图/seed）；脸 UV 不同构 8 个变体（girl001b/001b_02/002b/002b_02/007a/007a_02/04/05）FaceDetail_d/OilMask_r 回退 base，其余用自有；`apply_skin_variant_derived.py` 回写 159 MI（ok/0 错）；回滚 `rollback_skin_variant_derived.py`；before/after 对比 `derived_before_after/`（26 对 + 5 加拍，|Δ亮度|均值 0.0248/最大 0.0711，无过曝，ΔHF ±0.006）。
> - **回归**：C++ **30/30**；gate `area01_units` ok=True（首次 D3D12 瞬时崩重跑通过）：cook 22.96s/8746/0；standalone 74.07s logical 600.00s kills 76 waves 75 boss true+true shots 3626 hits 630 visual 4（unit=girl001/2/7/20）；audit 1493/1458/1660/43525/523/fallback 0；MISSING/INVALID/SKILLS_MISSING 0，`Failed to compile` 0；manifest 105,020 B/205 tracked（提交后重生成）。

> **2026-12-28 M6 任务二 接入第 4 槽「卜卜」girl020**
> - **盘点**（`Evidence/m6/character_girl020/gap.md`）：girl020 base body 223 骨 + face 44 骨（命名体系不同：`Bone_face020`/`Eye_uppereyelid*`/`Eye_lowereyelid*`/`EyeJoint_L/R` 等）；16 贴图 + 170 PSA；无武器 skm；无 SkillInfo（第 4 槽技能为 Placeholder 1008201/1008301/1008401）；表情取自 `girl020_01/AnimPart00/girl020_01_house_dialogue_*.psa`（44 骨可绑 base 脸）；girl020 时装变体未接入。
> - **导入**：`Pipeline/ue/import_girl020.py`（回滚 `rollback_girl020.py`）→ `Operators/girl020/Meshes/girl020_{Body,Face}`、`Textures` 16、`Characters/girl020/Derived` 7（`Pipeline/make_girl020_derived.py`）、Body 6 条 + legacy aim_stand、Face 15 条（每条 44/44 骨命中）+ legacy a_stand01；`Pipeline/ue/character_girl020_materials.py` 12 MI `MI_girl020_*`（Skin_V2/Cloth/Hair_V2/Eye_V3，shadow 用父 MI 继承）；`make_girl020_hud.py` + `import_girl020_ui.py` → `UI/T_Portrait_Girl020`。
> - **第 4 槽**：默认 4 槽（`InitializeDefaultTeam(bool)`；`-CBJQNoFourthSlot` 退回三槽）；`Switch_D`=键 4（`DefaultInput.ini` + `OnSwitchSlot3`，Switch_D→3）；`CBJQOperativeCharacter` girl020 外观分支（武器沿用 girl001 wp04a，HeadConj 同 girl001）；眨眼兼容 `Eye_uppereyelid*/Eye_lowereyelid*`；预设 4 人站位 X=-330/-110/110/330；`-CBJQPresetCloseup=slot3`；HUD 4 卡自适应 + 头像 + 提示 `1/2/3/4 switch`。
> - **展示**（`Evidence/m6/character_girl020/raw/`，24 张全 ok）：s0/s1 近景、team4×2、team3_nofourth、body aim/idle/shoot/reload/victory、8 个表情、blinkhold、`girl020_hud.png`（HUD 实机 4 卡）。
> - **回归**：C++ **29/29**；gate `area01_girl020` ok=True：standalone 74.0s logical 603.27s kills 77 waves 76 boss true+true shots 3631 hits 635 visualCharactersApplied **4** audio 3805 hudPaint 6687 vfx 21786；audit 1493/1458/1660/43525/523/**fallback 0**；`Failed to compile` 0、FACE 866、BODY_ANIM 1174、ANIM_BLEND 3941、LIFE 4、EYE_SACCADE 1090、MISSING/INVALID 0；manifest 103,301 B/197 tracked。

> **2026-12-28 M6 任务一 接入选装（三槽 21 个时装变体 + 运行时切换 + 展示板）**
> - **盘点**（`Evidence/m6/character_skins/gap.md`）：24 skin = 3 base + 21 变体；skin id ↔ 变体目录为推断（skin 序 + resource.json `icon_<unit>_fashionNN`）；所有变体独立 body 骨架（157–334 骨）；face01 除 girl001b（48 骨）/girl001b_02 外均 44；变体无武器 skm（沿用 base）；7 个不全变体（girl001_03、girl002_02/03/04、girl002a_04、girl002b_03、girl007a_04）的 `fight_base_idle0N.psa` 仅 1 骨 `RootBone`，无整身动画。
> - **导入**：`Pipeline/ue/import_character_skins.py`（回滚 `Pipeline/ue/rollback_character_skins.py`；`CBJQ_SKINS_FILTER` 可局部重跑并合并报告）：21/21 ok、245 MI、305 贴图，落点 `/Game/CBJQ/Characters/<girl>/Skins/<variant>/{Meshes,Textures,Materials,Anims}`；MI 母材质同三槽口径（Skin_V2/Hair_V2/Eye_V3/Outfit_Cloth|V2|Metal，shadow 槽以 base 同名 MI 为父）；动画用变体自有 Skeleton（body 6 片 + face a_stand01/gacha_show0N/dlg_*）。
> - **运行时**：`CBJQCharacterSkin.{h,cpp}` + `CBJQOperativeCharacter` 改动：`r.CBJQ.Skin` / `-CBJQSkin=<0|base|索引1..N|skin id|变体名>`；无效/跨角色/越界警告一次回退 base；`UpdateCharacterLife` 每帧检测变化重装（不打断玩法）；缺片回退：body 变体 base_idle01→base，face 变体 a_stand01/stand01→base；新增 `-CBJQPresetBody` 全身机位，`run_character_life_shots.ps1` 增 `-Skin`/`-Body`。
> - **展示**（`Evidence/m6/character_skins/`）：`Pipeline/run_skin_shots.ps1 -IncludeBase` 72 张 1600×900 HQ 全 ok；`Pipeline/build_skin_boards.py` → `girl00X_skins_board.jpg`、`skins_all_girls.jpg`。
> - **回归**：C++ **28/28**；gate `area01_skins` ok=True：cook 25.17s assets=8673/0；standalone 74.12s logical 601.85s kills 77 waves 76 boss true+true shots 4039 hits 655 visual 3 audio 4211 hudPaint 6619 vfx 24234（三槽 skin=base）；audit 1493/1458/1660/43525/523/fallback 0；manifest 101,777 B/191 tracked。
> - **边界**：未改玩法/HUD/灯光/ini/OpenSR/FSR/Area02/`L_M5_DemoLevel_1021`；不全变体战斗中靠 base 动画回退。详见 `Evidence/m6/character_skins/gap.md`。

> **2026-12-28 M6 修复（girl002 Body 动画长发塌陷）**
> - **根因**：girl002 新导入 Body 资产（`girl002a_wp01a_*`，300 tracks）中 **80 条头发骨 track（79 `Bone_lod0_hair*` + `hair_bone`）整段零位**（pos=0、quat=(0,0,0,-1)）；旧导入把零位 track 写入 `AnimSequence` → 80 根长发骨被压到头骨 → 只剩短蓝发。preset 长发正常因 preset 用旧 FBX 路线 `girl002_wp01a_aim_stand`。骨架 331 vs 源 300（31 骨架骨不在 PSA、58 源 track 未知，仅接受 242）；头发相关 106（79 lod0_hair + 26 Head_* + hair_bone）；`show_idle01/show_stand01` 与 `a_stand01/b_stand01/b1_stand01/001_base_reloadstand` 的 hair track 有真实值；其他变体 `girl002_wp01a_*`(332)/`girl002a_02`(357)/`girl002a_03`(217)/`girl002b` 骨架不匹配未用。girl001 hair 名 41 仅 1 条在骨架、girl007 hair 名 106 未接受；两者 base_run_pose_b_add 33/35 条零位。
> - **修法**：`Pipeline/ue/import_character_body_anims.py` 新增 `is_hair_track_name()` + `is_collapsed_hair_track()`（全帧 pos≤0.01 且 |w|≥0.999、|x,y,z|≤0.01）→ 跳过塌陷 hair track 让骨架保持 ref pose；重导 34/34 ok/errors 0：girl002 主 clip skippedHair=80 → added/tracked 162（原 242）、show_idle01/show_stand01 241；girl001 base_run_pose_b_add 33→108；girl007 35→99。备份 `import_report_before.json`/`import_before.log`。新增 `probe_character_hair_fix.py`、`analyze_hairfix.py`。
> - **验证**（`Evidence/m6/character_hairfix/`）：21 张 1600×900 HQ 对照（Realistic 三槽×4 状态 + team×2；Original 三槽×{aim_stand,base_idle01} + team）全 ok=True；girl002 hair ROI 蓝色占比 aim 基线 **0.4748**、修前 **0.4089/0.4154/0.4396** → 修后 **0.4804/0.4801/0.4897**；slot0 0.2908/0.2645/0.2964、slot2 0.3552/0.4000/0.3658、Original slot1 0.3748；目视 `compare/girl002_old3_baseline_fixed3.jpg` 长发恢复与基线一致。
> - **回归**：C++ **26/26**；gate `area01_hair` ok=True：cook 29.58s assets=8673/0/0；standalone 77.28s logical 601.39s kills 77 waves 76 boss true+true shots 3880 hits 655 materialSlots 636 fallback 0 audio 4052 hudPaint 6409 vfx 23280；audit 1493/1458/1660/43525/523/fallback 0；`Failed to compile` 0、FACE 636、BODY_ANIM 1067、ANIM_BLEND 3284、LIFE 3、CLOSEUP 0、EYE_SACCADE 805、MISSING/INVALID 0、backend=opensr、OpenSR context 1；gate manifest 101,021 B/189 tracked。
> - **边界**：无逐帧头发摆动（ref pose）；未改网格/骨架/原贴图/玩法/默认灯光/ini/OpenSR/FSR/Area02；旧 bodyanim 文档 added 数未回改，以本节为准。详见 `Evidence/m6/character_hairfix/README.md`。
>
> **2026-12-27 M6 增量（任务三：展示图补全）**
> **2026-12-27 M6 增量（任务三：展示图补全 — Original 九宫格 + 身体状态 + 两风格展示/HUD，当前）**
> - **结论**：不改 C++/玩法/默认灯光/ini，仅用现有开关拍 **50 张 1600×900**（全 ok=True exit=0）+ 5 拼图 + 1 HUD 实机；`stats.json` ok=True entries=55 bad=[]。产物 `Evidence/m6/character_grid/`（gitignore），新脚本 `Pipeline/build_character_grid.py`。
> - **产物**：`original_expr/girl00{1,2,7}_expressions_5x2_original.jpg`（30 张：`-Style 1 -Hq -Closeup slotN -FaceExpr <expr>`，顺序 stand01/smile01/happy01/angry01/complain01 | doubt01/serious01/talk01/rest_idle01/amaze）；`original_body/body_states_girls_3x3_original.jpg`（9 张：idle=base_idle01、shoot=shoot_stand、victory=show_victory_stand）；`showcase/` 10 张（R/O × team_idle=base_idle01+rest_idle01、team_victory=show_victory_stand+happy01、wide=-Wide、gacha_show01 slot1/2）+ `_showcase_all.jpg`；`hud/hud_realistic_opensr.png`；`_verify_all_v1.jpg`、`stats.json`。
> - **HUD 实机**：`-CBJQAuto -CBJQTimeScale=10 -CBJQHudShot=...`（默认 OpenSR）：report ok=true、logicalSeconds 602.70、kills 77、hudPaintCount 6112、materialFallbackCount 0、hudShotLog 1；日志 backend=opensr、OpenSR context READY 1、FACE 637、BODY_ANIM 1058、ANIM_BLEND 3263、ANIM_MISSING/INVALID 0、`Failed to compile` 0、默认表情/身体开。
> - **检查**：50/50 ok；无黑面/fallback/缺失动画；身体三态差异清晰；Original 表情差异偏细微（girl001 护目镜遮眼、girl002/007 刘海遮眼，嘴/眉/微头部变化，同 Realistic 结论）。
> - **回归**：C++ 26/26（无改动）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_grid -EvidenceSubdir area01_grid` ok=True：cook 23.04s assets=8673/0 error/0 fallbackHits；standalone 74.17s logical 600.85s kills 77 waves 76 boss true+true shots 4040 hits 655 materialSlots 635 fallback 0 visualChars 3 audioEvents 4213 hudPaint 6617 vfx 24240；audit 1493 actors/1458 mesh/1660 槽/43525 实例/523 unique/fallback 0；日志 `Failed to compile` 0、FACE 636、BODY_ANIM 1059、ANIM_BLEND 3266、LIFE 3、CLOSEUP 0、EYE_SACCADE 793、ANIM_MISSING/INVALID 0、backend=opensr、OpenSR context 1；gate manifest 100,705 B/188 tracked。
> - **缺口**：Original HUD 未拍（只 Realistic）；gacha 仅 slot1/2（girl001 无资产）；team 为 preset 冻结姿态；展示表情 b_stand01/c_stand01/satisfy/snacks_idle01/sluggish_idle01 未入本轮拼图（见 character_blend/showcase）。详见 `Evidence/m6/character_grid/README.md`。
>
> **2026-12-27 M6 增量（任务二：服装材质 V3 — 织物 Cloth + 真金属）**
> **2026-12-27 M6 增量（任务二：服装材质 V3 — 织物 Cloth + 真金属，当前）**
> - **结论**：11 服装 MI 分类 **织物 7 / 金属 2 / 皮革 2**；织物 → `M_Char_Outfit_Cloth`（`MSM_CLOTH`，Fuzz Color→`MP_SubsurfaceColor`、Cloth→`MP_CustomData0`，`fuzz_link/cloth_link=True`，FuzzBoost 1.15、ClothWeight 0.45、Specular 0.45，保留 V2 Roughness/weave Normal 图）；金属 2（girl002/007 body01_metal）→ `M_Char_Outfit_Metal`（DefaultLit，Metallic 0.95、DesatAmount 0.62、Brightness 1.12、RoughMin 0.25+RoughSpan 0.20）；皮革 2（girl001 part01/part01_2）保持 `M_Char_Outfit_V2` 不动。未改网格/骨骼/键位/轮廓/原贴图/默认灯光/ini/OpenSR/FSR/玩法/HUD/任务/Area02/`L_M5_DemoLevel_1021`；uasset/大图/Evidence 不入 Git。
> - **脚本**：`Pipeline/ue/make_outfit_v3_textures.py`（3 张 512 金属粗糙度拉丝噪声 PNG，mean 0.5169/0.4977/0.5059，std 0.122/0.1224/0.124）→ `/Game/CBJQ/Characters/<girl>/Derived/OutfitV3/T_Char_<girl>_MetalRough_r`；`character_outfit_v3_materials.py` apply_report ok/errors=0/warnings=0/captured=11/updated=9/untouched_leather=2/imported=3、两 master `recompile_material` 0 错；`rollback_character_outfit_v3.py` ok/restored=11/errors=0，再 apply ok/errors=0；`Failed to compile` 0；`Pipeline/analyze_outfit_v3.py`。
> - **证据/指标**（`Evidence/m6/character_outfit_v3/`）：`before/`+`after/` 各 8 张 1600×900 HQ（Realistic/Original × slot0/1/2/team，16/16 ok=True wall 24.8–25.5s，after `backend=tsr`）；`compare/before_after_*.jpg`、`crop1to1_*.png`、`stats_outfit_v3.json`。ROI MAE 1.03–7.19 / PSNR 23.18–40.64 dB，全图 MAE 1.01–5.19；ROI RGB 漂移 ≤2/255（slot1 蓝/绿 -2.18/-2.38/-2.43 略超，Fuzz+Spec 高光再分配）；过曝≥250 0→0（织物/team）、0→30/185（R slot1/2）、0→18/120（O slot1/2，金属高光）；目视织物高光更柔、金属有高光点、皮革不变、无黑面/fallback。
> - **回归**：C++ 26/26（源码/测试未改）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_cloth -EvidenceSubdir area01_cloth` ok=True：cook 24.61s assets=8673/0 error/0 fallbackHits；standalone 74.12s logical 600.88s kills 77 waves 76 boss true+true shots 4041 hits 655 materialSlots 637 fallback 0 visualChars 3 audioEvents 4214 hudPaint 6624 vfx 24246；audit 1493 actors/1458 mesh/1660 槽/43525 实例/523 unique/**fallback 0**；`Failed to compile` 0、FACE 650、BODY_ANIM 1061、ANIM_BLEND 3306、LIFE 3、CLOSEUP 0、EYE_SACCADE 814、ANIM_MISSING/INVALID 0、backend=opensr、OpenSR context 1；gate manifest 100,124 B/184 tracked。
> - **缺口**：Fuzz 无独立贴图（BaseColor×1.15）；金属贴图每 girl 1 张非按槽；无刷纹法线/各向异性；皮革未另建 master；前后对比用 TSR（No-NR 口径）；视觉变化偏细微（以数值+1:1 裁剪为主）。详见 `Evidence/m6/character_outfit_v3/README.md`。
>
> **2026-12-27 M6 增量（任务一：动画 crossfade + 展示表情接入）**
> **2026-12-27 M6 增量（任务一：表情/身体动画 crossfade + 展示表情接入，当前）**
> - **结论**：新增 `CBJQAnimBlend.h/.cpp`（Face/Body 混合 0.20s；CVar `r.CBJQ.AnimBlend` 默认 1，`-CBJQNoAnimBlend`/`-CBJQAnimBlend=0|off` 关闭）；保持 AnimationSingleNode，在角色 Tick 对 ComponentSpaceTransforms 逐骨 Slerp/Lerp 混合上一帧快照与新姿态（`ApplyAnimBlends`），alpha>=1 结束；Face/Body 正常状态切换（含 Shoot→aim_stand）混合，预设/强制瞬间冻结（`blend=0.00`）；blinkProg/EyeSaccade/程序化 Body idle 规则不变；状态行加 `blend=`，新增 `CBJQ_ANIM_BLEND phase=begin|end`。未改玩法数值/HUD 逻辑/任务/默认灯光/ini OpenSR/FSR/Area02/`L_M5_DemoLevel_1021`；未改网格/骨架/贴图；uasset/大图/Evidence 不入 Git。
> - **展示表情**：16 张静帧（b_stand01/c_stand01/gacha_show01 三槽 + girl002 sluggish_idle01/gacha_show02/03 + girl007 satisfy/snacks_idle01）目视语义不可可靠区分 → 全部保持 `-CBJQFaceExpr` forced-only，不进 Idle 随机池/Victory 循环；缺口 gacha_show02/03 缺 girl001、sluggish_idle01 仅 girl002、satisfy/snacks_idle01 仅 girl007（回退 legacy a_stand01，不硬造）。
> - **证据**（`Evidence/m6/character_blend/`，gitignore）：`showcase/` 16 张 ok wall 24.7–40.7s；`transitions/` 26 张（face/body 各 4 组 × before/alpha0.25/alpha0.5 + probe000/probe100）1600×900 Realistic slot1 全 ok wall 24.8–25.2s + contact sheet，无 T-pose/撕裂。
> - **回归**：C++ **26/26**（新增 `CBJQ.M6.Character.AnimBlend`；`ExpectedMinTests` 25→26）；gate `area01_blend` ok=True：cook 8673/0 error/0 fallbackHits，standalone 73.3s logical 600.30s kills 77 waves 76 boss true+true shots 4001 hits 655 materialSlots 638 fallback 0 audio 4173 hudPaint 6590 vfx 24006，audit 1493 actors/1458 mesh/1660 槽/43525 实例/523 unique/fallback 0；日志 `CBJQ_ANIM_BLEND` 3288（begin 1694 face 638+body 1056 全 0.20；end 1594 face 589+body 1005）、FACE 641（blend 0.20×638/0.00×3）、BODY 1059（0.20×1056/0.00×3）、ANIM_MISSING/INVALID=0、EYE_SACCADE 821、LIFE 3、CLOSEUP 0、backend=opensr、OpenSR context 1、compile fail 0；manifest 99,732 B/181 tracked（提交前）。
> - **边界**：CS 分量空间混合非 local/additive/AnimBP；旧姿态冻结插值；探针 `-CBJQAnimBlendProbe`+`-CBJQ*ProbeFrom` 仅证据用（SetPosition 0.3s）；详见 `Evidence/m6/character_blend/README.md`。

> **2026-12-27 M6 增量（任务二：眼部材质 V3 + 微扫视状态机）**
> - **结论**：新增 `M_Char_Eye_V3`（MSM_CLEAR_COAT；ClearCoat .6/.06、Specular .85+Wet×.10、IrisGlow .06、CatchlightStrength .10→.02、UV 视差 Fresnel×0.5×.06、DetailStrength .65、WetStrength .35）+ 6 张派生贴图（每槽 `T_Char_<girl>_EyeDetail_d` / `T_Char_<girl>_EyeWetMask_r`）；三槽眼部 MI 重挂 V3，原 `M_Char_Eye` 保留（before_mi_state.json 可回滚）。新增 `r.CBJQ.EyeSaccade`（默认 1）：仅 idle/idle_light 且 suffix 经探针确认 eye 骨 ≤0.5° 时对 `EyeJoint_L/R` 子树共轭旋转（yaw ≤±1.6°、pitch ≤±0.6°、1–4s 哈希间隔、index 0 与每 index%3==2 回零）；preset/forced/combat/boss/hit/victory/opening 一律 enable=0；未改 Face 状态机/眨眼。未改默认灯光/ini/OpenSR/FSR/玩法数值/HUD 逻辑/任务/Area02/`L_M5_DemoLevel_1021`；uasset/截图/Evidence 不入 Git。
> - **探针/规则**：`probe_character_eye_v3.py` → `probe_eye.json`/`gap.md`：rest_idle01 eye 最大 0.036/0.0/0.0°；light 段 girl001 0.036°、girl002 happy01 0.0°（smile/doubt/stand01 2.921°）、girl007 全 13.553°；legacy 0.70–9.85°。白名单：girl001 四 light + rest；girl002 happy01 + rest；girl007 仅 rest。
> - **衍生/材质**：`make_character_eye_v3_textures.py` → 6 PNG；`character_eye_v3_materials.py` → apply_report ok/errors=0/mis=3/imported=6；`rollback_character_eye_v3.py` → ok/restored=3。修复：首版 UV 视差 float2-float3 编译错导致 MI 回退默认灰材质，改 AppendVector(0.5,0.5) 后 master+3 MI 编译 0 报错（`shots_reapply2.log`、12 张 after 日志 `Failed to compile` 0 行）。
> - **证据**（`Evidence/m6/character_eye_v3/`，gitignore）：before/after 各 12 张（3 slot × Realistic/Original × 1600×900/1920×1080，`-Hq -EyeDiag -Closeup slotN`，全 ok）+ strip + `stats_eye_v3.json`：眼 ROI MAE 1.15–7.52（1600）/1.24–5.00（1080），PSNR 25.13–42.87 dB；过曝（≥250）全 0→0；高光（≥230）3→0/6→2/3→2/7→4/1→0（其余 0→0）；lum_max 多数下降；face MAE 0.68–6.71；目视金色/灰棕虹膜保留、limbus 环更清晰、泪线湿润。实时：`saccade_live.log` 148 行（en1 105：idle 93 + idle_light 12；en0 43）+ `saccade_frames/frame_01..16.png`（1600×900，含 HUD ENEMIES 0 idle 帧；第三人称远景眼动靠日志确认）。
> - **回归**：C++ **25/25**（新增 `CBJQ.M6.Character.EyeSaccade`；`build_and_test_cpp.ps1`/`run_m6_gate.ps1` 默认 `ExpectedMinTests=25`）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_eye -EvidenceSubdir area01_eye` ok=True：cook 25.31s assets=8673/0 error/0 fallbackHits；standalone 74.47s logical 600.45s kills 77 waves 76 boss true+true shots 4041 hits 655 materialSlots 637 fallback 0 audio 4214 hudPaint 6576 vfx 24246；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/fallback 0；日志 `CBJQ_EYE_SACCADE` 811 行（en1 586：idle 501 + idle_light 85；en0 225：combat 166/idle_light 52/boss 3/opening 2/hit 2；yawMax 1.6/pitchMax 0.6/15 目标/interval 1.0–4.0；按槽 237/181/168）、FACE 631、BODY_ANIM 1058、LIFE 3、CLOSEUP 0、backend=opensr、OpenSR context 1、compile fail 0；manifest 提交前 98,619 B/173 tracked。
> - **边界**：preset/closeup/强制表情恒 enable=0（设计）；只转 EyeJoint 子树不驱动眼睑/眉骨；Detail/Wet 程序化派生非原版美术贴图；无折射/视差深度；saccade 阶跃无缓动。详见 `Evidence/m6/character_eye_v3/README.md`。

> **2026-12-27 M6 增量（任务一：原版 Body 动画状态机）**
> - **结论**：盘点并导入 **34 个选中 Body PSA**（girl001 12 / girl002 11 / girl007 11）到 `/Game/CBJQ/Characters/<girl>/Anims/Body/<girl>_<anim>`，34/34 成功；`CBJQBodyAnim.h/.cpp` + `ACBJQOperativeCharacter::UpdateBodyAnimation` 接入；默认开（`r.CBJQ.BodyAnim=1`），`-CBJQBodyAnim=<name>` 强制展示，`-CBJQNoBodyAnim`/`off|0` 回旧 `aim_stand`。未改默认灯光/ini/OpenSR/FSR/玩法数值/HUD 逻辑/任务/Area02/`L_M5_DemoLevel_1021`；未重导网格/骨架/原贴图；uasset/截图/Evidence 不进 Git。
> - **盘点/导入**：`probe_character_body_anims.py`（`probe_body.json`/`probe_body_all.json`/`gap.md`）：主目录 girl001 127 / girl002 120 / girl007 107 个 PSA，同槽骨集全部与旧 `aim_stand` 源一致；源操作 track 229/300/232 vs 现有骨架 200/331/213，`import_character_body_anims.py` 只接受骨架内 track（added==tracked：109/242/99），34/34 ok、0 error。缺口：girl002/007 无 `ui_shy01`/`aim_shoot_add`（girl001 有 ui_shy01；aim_shoot_add 不叠加，统一 `shoot_stand`）。
> - **状态映射**（`DetermineState`：Preset/Forced > Reload > Shoot > Victory > Opening > Boss > Combat > Idle）：Opening(Elapsed<2s)=旧 aim_stand loop bodyProg=1；Idle=`base_idle01/02`（12s+槽位交替，loop，bodyProg=0）；Combat/Boss=新 `aim_stand` loop bodyProg=1；Shoot=开火 0.35s `shoot_stand`（loop，bodyProg=0，结束回 aim_stand，`OnFire`/`FireAtTargetForTest` 扣弹后设 BodyShootUntil）；Reload=`bIsReloading`→`reloadstand` loop bodyProg=0（玩法有 R/空弹换弹）；Victory=`show_victory_stand` loop bodyProg=0；Preset=旧 `aim_stand` bodyProg=0；Forced/`-CBJQBodyAnim`→新 `<girl>_<name>`；Off=旧 aim_stand + bodyProg=1（preset 0）。`ApplyToCharacter` 新增 `bAllowBodyProcedural`：真实 Body 动画关程序化 Body idle，Combat/Boss 恢复；Face 状态机与 blink 规则未改。
> - **证据**（`Evidence/m6/character_bodyanim/`，gitignore）：`frames/girl00{1,2,7}_{base_idle01,shoot_stand,show_victory_stand}.png` 9 张 1600×900（`-CBJQPresetCloseup=slotN -CBJQBodyAnim=<state>`，全 `state=preset_forced bodyProg=0`，faceAttached=1/weaponAttached=1/handSocket=1）+ `body_states_girls_3x3.jpg`；`frames/preset_default_test` 验证默认 preset `state=preset anim=aim_stand bodyProg=0`。`dynamic.log` 1055 条：idle347/shoot296/combat275/reload128/boss4/victory3/opening2；anim shoot_stand296/aim_stand281/base_idle02 183/base_idle01 164/reloadstand128/show_victory_stand3；bodyProg1=281；ANIM_MISSING=0/INVALID=0；Face 行 641/life 3/CLOSEUP 0；`dynamic.report.json` cleared/kills77/logical602.19。gate 日志 1064 条（idle367/shoot296/combat266/reload128/victory3/opening2/boss2；aim_stand270/base_idle01 203/base_idle02 164/shoot296/reload128/victory3；bodyProg1=270）。
> - **回归**：C++ 24/24（新增 `CBJQ.M6.Character.BodyAnim`；`build_and_test_cpp.ps1` 默认 `ExpectedMinTests` 改 24）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_body -EvidenceSubdir area01_body` ok=True：cook 22.97s assets=8673/0 error/0 fallbackHits；standalone 74.17s logical600.30 kills77 waves76 boss true+true shots4041 hits655 materialSlots637 fallback0 visualChars3 audioEvents4213 hudPaint6626 vfx24246；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**；默认 ANIM_MISSING=0/INVALID=0、CLOSEUP 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1；manifest 提交前 97,693 B/169 tracked。
> - **边界**：源骨集大于裁剪骨架（只接受 109/242/99 track）；未导其他武器/变体；bunker/run_pose 仅导入未硬接；无 crossfade/移动技能 Body；auto 10× 60s wall 1055 行日志未节流；girl002/007 无 ui_shy01。复跑见 `Evidence/m6/character_bodyanim/README.md` §4。

> **2026-12-27 M6 增量（原版 44 骨面部表情 PSA 导入 + 三槽表情状态机，当前）**
> - **结论**：从只读 `G:\cbjq_recon` 核对并导入 **46 个原版 44 骨表情 PSA**（girl001 13 / girl002 16 / girl007 17，0 失败，全部 44/44 骨集合与现有 Face 骨架一致），目标 `/Game/CBJQ/Characters/<girl>/Anims/Face/<girl>_dlg_* / <girl>_gacha_show0N`；`CBJQFaceExpr.h/.cpp` 纯状态映射 + `ACBJQOperativeCharacter::UpdateFaceExpression` 接入；默认开（`r.CBJQ.FaceExpr=1`），`-CBJQFaceExpr=<name>` 强制、`-CBJQNoFaceExpr`/`off` 关闭回旧 `a_stand01`。**未改默认灯光/ini/OpenSR/FSR/玩法数值/HUD 逻辑/任务/Area02/`L_M5_DemoLevel_1021`；未重导网格/骨架、未覆盖原贴图；uasset/截图/Evidence 资产不进 Git。**
> - **盘点/导入**：`Pipeline/ue/probe_character_expressions.py` → `probe_psa.json`/`gap.md`；`import_character_expressions.py`（UE Editor commandlet，沿用 `AnimSequenceFactory + add_bone_curve/set_bone_track_keys`）→ `import_report.json` 46/46 ok、每资产 44 added/tracked。时长 1.93–20.30s；`rest_idle01` 无完整眨眼（girl001/007 0 动骨/0.04°；girl002 10 骨/2.45° 轻微），`stand01`/多数表情自带眼睑运动（girl001 39.45°/girl002 29.13°/girl007 1.72°）。girl002 gacha show02/03 取实际存在的 `anims/girl002b/AnimPart00/girl002b_face_gacha_show02/03.psa`（背景 `girl002b_02` 路径不存在），已 44 骨验证。
> - **状态机**（`DetermineState` 优先级 Preset/Forced > Hit > Victory > Opening > Boss > Combat > IdleLight > Idle）：Opening（Elapsed<2s）/Preset=`a_stand01`（loop，blinkProg=0）；Idle=`rest_idle01` loop blinkProg=1，每 8–15s 随机 4.2s 轻表情 `smile01/happy01/doubt01/stand01`（IdleLight，blinkProg=0）；Combat=`serious01`；Boss=`angry01`；Hit=`complain01`/`doubt01`（slot+hit 奇偶，one-shot 2.1s）；Victory=`happy01`/`smile01`（槽奇偶，loop）；全部非待机 `blinkProg=0`，回待机 `blinkProg=1`（`ApplyToCharacter` 新增 `bAllowProceduralBlink`）。切换=`PlayAnimation(...,bLoop)` 直接 SingleNode，无 crossfade；`ApplyPlayerDamage` 调活动槽 `NotifyFaceHit()`（仅视觉）；三槽各用本角色资产，单脸单表情。
> - **证据**（`Evidence/m6/character_expression/`，gitignore）：30 张 Realistic 1600×900 九宫格 `grid/girl00{1,2,7}_<expr>.png` + 三张 5×2 拼图（stand01/smile01/happy01/angry01/complain01；doubt01/serious01/talk01/rest_idle01/amaze），全部 ok=True、`state=preset_forced forced=1 blinkProg=0`；girl002 EyeDiag 6 张 `eye_diag/girl002_{angry01,happy01,serious01,amaze,doubt01,complain01}.png` + `girl002_eye_diag_3x2.jpg`（无上睑翻转/穿模/高光丢失）；`dynamic/frame1..4.png`（1920×1080，t=10.75/16.15/22.23/28.19s，亮度 122–127）+ `dynamic_frames_sheet.jpg`；`dynamic/dynamic.log` 503 条（opening 2/combat 232/hit 41/idle 222/boss 3/victory 3，blinkProg=1 222，ANIM_MISSING=0/INVALID=0），report cleared/kills77/logical600.29；`dynamic_frames.log` 157 条（combat 73/hit 16/idle 66/opening 2）。目视嘴/眉/眼睑变化，girl001 固定机位眼部被护目镜/刘海遮挡（既有近景限制）。
> - **回归**：C++ 23/23（新增 `CBJQ.M6.Character.FaceExpr`；`build_and_test_cpp.ps1` 默认 `ExpectedMinTests` 改为 23）；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_expr -EvidenceSubdir area01_expr` ok=True：cook 22.69s assets=8673 errors=0 fallbackHits=0；standalone 74.05s logical 600.32 kills77 waves76 boss true+true shots4043 hits655 materialSlots639 fallback0 visualChars3 audioEvents4215 hudPaint6624 vfx24258；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**；默认日志表达式 641 行（combat232/idle218/idle_light142/hit41/boss3/victory3/opening2）、blinkProg=1 218、CLOSEUP 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1、missing/invalid 0；manifest 提交前 97,039 B/165 tracked。
> - **边界**：仅 44 骨驱动（无 MorphTarget），二次元表情幅度有限；girl001 眼部被遮挡，用 girl002 EyeDiag 验证眼睑联动；未做 Original 九宫格/动态特写视频；无 crossfade；auto 10× 下 60s wall 503 行状态日志较密；详细记录/复跑见 `Evidence/m6/character_expression/README.md`。

> **2026-12-27 M6 增量（方向 A：角色生命感 + 皮肤/布料 V2 + HWRT 展示，当前）**
> - **结论**：三槽主角加程序化呼吸/重心/头微动 + 眼睑骨随机眨眼（3–6s 间隔、90ms 闭眼、42°）；敌人保留 bob/sway/受击并补静止呼吸（ShieldElite 更慢更稳）；皮肤/头发/服装 V2 派生层（18 张新图、3 个 V2 母材质、29 个 MI 重父，回滚 29/29 通过）；HWRT 展示 10/10 稳定。**不改默认灯光/ini/玩法/HUD 逻辑/Area02/`L_M5_DemoLevel_1021`，不重导网格/骨架、不覆盖原贴图**；大图/uasset/Evidence 资产不进 Git。
> - **盘点**：`Evidence/m6/character_life/gap.md` + `probe_life.json`（181 AnimSequence；实际播放 `aim_stand` 1.9667s + face `a_stand01` 2.0s；另有未用 `base_idle01` 4.97–5.37s / `show_idle01` 6.73–7.47s）+ `probe_bones.json`/`probe_bones_names.json`：三槽 body 200/331/213 骨、face 各 44 骨（各 16 个 `upperLidMain*`/`lowerLidMain*` 等眼睑/眼/眉/颌/唇骨），所有 Mesh **MorphTarget=[]**；敌人 mon005 66 / mon001 67 / boss002 87 骨但无动画资产；服装 11 MI 为原版 diffuse+normal + 常量 Roughness .52–.58，无鞋/手套/眉睫/口腔独立槽。
> - **实现**：`CBJQCharacterLife.h/.cpp`（纯 `EvaluateIdle`/`EvaluateBlink`/`BlinkInterval` + 应用）；`CBJQOperativeCharacter.cpp` 在 `PostInitializeComponents` 加 Tick prerequisite，`UpdateCharacterLife` 修改已 finalize 的 component-space read buffer（Body 改后 `UpdateChildTransforms(OnlyUpdateIfUsingSocket)` 带动脸/武器；暂停动画时不重复叠加）；`r.CBJQ.CharacterIdle`/`r.CBJQ.CharacterBlink` 默认 1，支持 `-CBJQCharacterIdle=0`/`-CBJQNoCharacterIdle`/`-CBJQCharacterBlink=0`/`-CBJQNoCharacterBlink`/`-CBJQCharacterIdleTime=<t>`/`-CBJQCharacterBlinkHold`；预设模式冻结相位（默认 t=0 全零）并写 `CBJQ_CHARACTER_LIFE`（普通玩法 `preset_frozen=0`，预设 `=1`）；`CBJQEnemy.cpp` 加 `BreathPhase/IdleSwayPhase`（Ranged/Melee 0.70/0.95，ShieldElite 0.42/0.55 且更慢）。
> - **证据**：`Evidence/m6/character_life/{idle,blink,hud}/`。idle t=0/1/3/6 team 4 张 `ok=True`、3 槽 `idle=1 blink=1`、`faceAttached=1/weaponAttached=1`；`idle_t0_1_3_6_sheet.jpg`（t0 vs t1/3/6 全图 MAE 0.87/0.70/0.80，体骨/脸/武器随动无脱挂）。眨眼 Realistic 3 槽 open/closed（`blink_slots_open_vs_closed.jpg`）：眼 ROI MAE 1.83/2.61/1.82、max 202/197/185，上睑下落遮住部分虹膜，不缩放眼球。HUD：`hud/realtime_hud.png`（`-CBJQAuto -CBJQTimeScale=1`，OpenSR 默认，`CBJQ_M6_HUD_SHOT`）+ `hud/realistic_hud.png`（10× 动态模糊）。
> - **材质 V2**：`Pipeline/ue/make_character_life_textures.py` 生成 18 张新派生图（`derived_src/`；`_r`/`_d` gamma 预编码，原贴图/旧 derived_src 未改）；`Pipeline/ue/character_life_materials.py` 导入并建 `M_Char_Skin_V2`（FaceDetail 乘性叠加/OilMask rough 降至 0/OilSpecBoost/双尺度毛孔法线，保留 SP_Char_Skin）、`M_Char_Hair_V2`（第二层细发丝法线 + Fresnel backlight 0.06，保留 Anisotropy/Tangent）、`M_Char_Outfit_V2`（11 服装 MI：weave 4.2×/leather grain 3.0× 法线 + DetailRough ±0.32；金属槽仍非金属仅 roughness 变化）；29 MI、0 error；`before_mi_state.json` + `rollback_character_life.py` 实测回滚 29/29 → 重新应用 29/29。
> - **指标**（`metrics_v2.json`，1600×900 HQ No-NR 10 对，`before/after/compare/`）：全图 MAE Realistic 0.79–3.50 / PSNR 27.06–45.57，Original 1.79–4.98 / 27.11–40.26；脸 ROI MAE 2.43–4.44(R)/4.36–6.08(O)，PSNR 26.20–33.08；ROI RGB 变化 Realistic ≤1.32/255、Original ≤1.59/255（≤±2）；ROI 锐度 Realistic −1.7…−9.9%、Original +0.3…+2.4%；全图亮度 +0.03…+0.10。目视 1:1：发丝层次/定向高光更清楚、服装近景有细纹、脸部雀斑/油光克制；非全面锐化。
> - **HWRT 展示**：`run_character_life_shots.ps1 -Hq -Hwrt` 进程级（`-CBJQHWRT -ini:...:r.RayTracing=True -ini:...:r.SkinCache.CompileShaders=1`；`-Hq` 以 `-CBJQUpscaler=tsr` 保持 No-NR 软件基线），10 张（2 风格 × slot0/1/2/team/wide）全部 ok、wall 40.9–41.8s、exit0、`Ray tracing is enabled`、无黑屏/错误；vs 软件 Lumen MAE Realistic 3.66–6.43 / PSNR 25.1–32.3，Original 5.62–7.82 / 23.9–29.8；`hwrt/`、`hwrt_metrics.json`、`compare/*_sw_vs_hwrt.jpg`。保持 opt-in，不改默认 ini。
> - **回归**：新增 C++ 测试 `CBJQ.M6.Character.IdlePose`（t=0 零位/三槽周期/幅度上限/blink 3–6s、90ms、确定性）；`build_and_test_cpp.ps1 -ExpectedMinTests 22` 通过 22/22；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_life -EvidenceSubdir area01_life` ok=True（cook 20.2s assets=8673 errors=0 fallbackHits=0；standalone step 73.9s logical 600.32 kills77 waves76 boss true+true shots4049 hits655 materialSlots639 fallback0 visualChars3 audioEvents4221 hudPaint6635 vfx24294；full audit 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**）；默认日志 3 条 `CBJQ_CHARACTER_LIFE ... preset_frozen=0 idle=1 blink=1`、`CLOSEUP` 0 行、`CBJQ_UPSCALER backend=opensr`、OpenSR context 1；manifest 提交前 95,536 B/156 tracked。
> - **边界**：无 MorphTarget/无专用 blink/breath 片段/敌人无骨骼动画/无鞋手套眉睫口腔槽；金属槽仅 roughness；`BlinkHold` 仅证据；未做 >30fps 脸部连拍；复跑/回滚见 `Evidence/m6/character_life/README.md` §5。

> **2026-12-27 M6 增量（超分后端仲裁层 + AMD FSR 4.1.2 UE 5.9 实机接入，Stage A，当前）**
> - **结论**：`CBJQUpscale` 新增 `r.CBJQ.Upscaler=auto|tsr|opensr|fsr|dlss`（默认 `opensr`，`-CBJQUpscaler=` 可进程覆盖），首帧 tick 仲裁、切换前先关全部外部后端，不引入厂商编译期依赖；默认仍 OpenSR 预设 K + TSR 回退，`DefaultEngine.ini` / `DefaultGame.ini` / 玩法 / Area02 / `L_M5_DemoLevel_1021` 未改。社区 `UpscalerSwitcher` 仅 README + All Rights Reserved → 不采用，只借设计。FSR 4.1.2（MIT）在 UE 5.9 用 5.8 源码本地重编 + 两个 5.9 版本头补丁跑通。
> - **仲裁层**：`CBJQ/Plugins/CBJQUpscale/Source/CBJQUpscale/Private/CBJQUpscaleArbiter.h/.cpp`；`OnPostEngineInit` 先 `HoldAllBackendsDisabled()` 再注册 OpenSR `SceneViewExtension`，首帧 tick `ApplyOnFirstFrame`；可用性只看 CVar 是否存在（DLSS `r.NGX.DLSS.Enable`；FSR `r.FidelityFX.FSR.Enabled`/`FSR3.Enabled`；OpenSR `IsRuntimeAvailable()`）。`auto`=DLSS→FSR→OpenSR→TSR；显式不可用回退 TSR+Warning；日志 `CBJQ_UPSCALER backend=... requested=... available_dlss=... available_fsr=... available_opensr=...`。`CBJQOpenSRRuntime` 新增 `IsRuntimeAvailable()`；`Pipeline/run_preset_shots.ps1` 支持 `-Upscaler`、`-EvidenceSubdir`、`-ExtraArgs` 并在 summary 记录 arbiter；新增 `Pipeline/compare_upscaler_shots.py`。
> - **FSR UE 5.9 兼容**：官方 zip 只有 `FSR-530..580`，5.8 预编译 DLL 被 5.9 BuildId 拒绝；把 `FSR-580/FSR` 装到 `D:\Epic Games\UE_5.9\UE_5.9\Engine\Plugins\Marketplace\FSR`（仓库外），改 `EngineVersion=5.9.0`、`Installed=false`，临时目录联接 `CBJQ/Plugins/FSR` + 临时 uproject 启用 FSR，用 `Toolchains/run_ue_build_with_autosdk.ps1` 编译成功，随后删联接、还原 uproject。补丁只改引擎 Marketplace 副本：新增 `FSlateApplication_5_9_0.h`、`FRDGBuilder_5_9_0.h`（从 UE 5.9 头抽取类体 + MIT 头），版本守卫 5.9→5.10；`FRDGBuilder_5_9_0.h` 中把 UE 5.9 收紧为 protected/private 的 `FRDGPass` barrier 辅助与 `FRDGBuffer::PendingCommitSize` 访问改为空实现/关闭分支。踩坑：不能对引擎类 `#define private public`（MSVC 成员修饰名变化 → LNK2019）。插件源码/二进制/2.7GB zip 不进 Git；工程 `CBJQ.uproject` 未启用 FSR，测试用 `-EnablePlugins=FSR` 进程级加载。
> - **实测**（`Evidence/m6/upscale_backends/`，gitignore）：`run_preset_shots.ps1 -Upscaler fsr -EvidenceSubdir upscale_backends\fsr -ExtraArgs "-EnablePlugins=FSR" -TimeoutSec 200` → 两图 ok=True、exit0、swap failed=0；日志 `CBJQ_UPSCALER backend=fsr ... available_fsr=1`、`LogFSR: Successfully initialized FSR Upscaling provider using version '4.1.2'`、`FSRSwapchainProvider`，无 `OpenSR context READY`。对比 OpenSR（同机位 1423×889，`compare_vs_opensr.json`）：Realistic MAE 4.7559 / PSNR 31.14 dB / 锐度 394.34 vs 540.61（0.729×）；Original MAE 4.0866 / PSNR 30.88 / 锐度 328.85 vs 474.81（0.693×）；默认 FSR QualityMode 未调 Sharpness，更柔属待调项，图目视正常。`auto` 加载 FSR 选 `fsr`、不加载选 `opensr`；`fsr` 未安装回退 `tsr` 且无 FSR/OpenSR context；默认 OpenSR 仲裁日志在 `OpenSR context READY` 之前。
> - **回归**：C++ `build_and_test_cpp.ps1 -ExpectedMinTests 21` 通过；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_ups -EvidenceSubdir area01_ups` → `gate_summary ok=True`：cook wall 25.1s assets=8673 errors=0 fallbackHits=0；standalone step 74.35s、report logical 600.33s、kills 77、waves 76、boss true/true、shots 4050、hits 655、materialSlots 638、fallback 0、visualChars 3；standalone 日志 `backend=opensr`、`OpenSR context READY preset=0`、无 FSR；full audit ok=True：1493 actors / 1458 mesh / 1660 材质槽 / 43525 实例槽 / 523 unique / **fallback 0**；manifest 提交前 94,765 B / 153 tracked。
> - **边界/未做**：FSR 5.9 为本地补丁支持（非 AMD 官方保证），引擎/插件升级需复核版本头与 RDG 改动；仲裁仅首帧一次，运行中改 CVar 不保证完整热切换；DLSS 未安装未实测；NR/MV 宿主路线仍暂停；`Evidence/m6/upscale_backends/README.md`、`Evidence/m6/README.md` §17、master plan 附录 C 已记录。

> **2026-12-26 深夜 M6 增量（路线 2 续：眼部诊断近景 + 升级材质 cc791e5 × Magpie 0.46 复测 + 帧级连拍；决策门仍未通过 → 路线 2 暂停，当前）**
> - 结论：**决策门仍未通过 → 路线 2 暂停；不投带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub），不写 `LmxxfNrBackend`；保留 cc791e5 角色材质升级、OpenSR 主线、`-Hwrt` opt-in**；默认灯光/ini/玩法、Area02、`L_M5_DemoLevel_1021` 未动。源码只加默认关闭实验开关：`-CBJQPresetCloseupEye=<非0>`（仅诊断：Body→隐藏，保留 FaceMesh 以露出眼睛）+ `-CBJQPresetFrameLog=<path>`（preset 帧时间日志）；另修 `rollback_character_materials.py` 读 `before_mi_state.json` 的 BOM（`utf-8-sig`；回退 `ok=True restored=21` → 重拍 → `character_materials.py` 重新应用 `ok=True mis=21`）。
> - 眼部近景：`-CBJQPresetCloseup=slotN -CBJQPresetCloseupEye=30`（Body 隐藏，头发/手/护目镜消失，FaceMesh 浮空，相机不变）拍 3 槽 × Realistic/Original × before/after（1600×900 HQ No-NR）。图 `Evidence/m6/dlss5_nr_external/images_nr_mat/eye_*`、`stats_eye.json`：face MAE R 3.45–3.53 / O 6.41–7.07；眼 ROI MAE R 9.15–10.87 / O 13.42–15.24，PSNR 21.3–25.0 dB，锐度 −2.2%…+11.2%；after 三槽均有白色角膜高光点+湿润反光，无死眼/过曝（lum_max 221.5–228.8）。限制：Realistic girl001 before 眨眼闭眼 vs after 睁眼（动画相位，不作材质归因）；girl001 游戏内仍被护目镜遮挡；浮空脸仅诊断。
> - 新材质 × 0.46 NR：16 对（slot0/1/2/team × Realistic/Original × 900/1080；before=HQ No-NR 源，after=Magpie 0.46 Small，覆盖层 `1600X900 EXACT`/`1920X1080 EXACT`）。全图 MAE 8.31–14.01 / PSNR 20.70–24.53；ROI MAE 6.45–17.37 / PSNR 22.06–29.11；ROI 锐度 Realistic 900 +18.0…+22.9%、1080 +5.0…+19.5%，Original 900 −4.0…−7.7%、1080 −2.0…−10.9%。对照 065f0ad 旧材质+0.46（`stats_nr_mat.json.old_compare`）：全图 MAE 差 ±0.96 内，ROI 有降有升，锐度方向/量级相近；覆盖层 avg ms：900R 37.2–39.4（25.4–26.9fps）、900O 21.3–22.4（44.7–46.9）、1080R 47.5–50.5（19.8–21.1）、1080O 27.4–31.3（32.0–36.5），与旧材质基本一致。No-NR 源已有新材质细发丝/毛孔；0.46 仍只是全局偏冷蓝+对比/饱和+锐化（Original 为柔化），**未出现超出调色+锐化的材质级重绘**。after 截图偶见鼠标指针（整屏抓取伪影）。
> - 帧级/分账：帧日志（900R slot1 closeup HQ）raw 306 帧 p50 34.4 ms（~29.1fps）/ Magpie 281 帧 p50 37.49 ms（~26.7fps），与覆盖层 37.55 ms 一致 → 整链约 37.5 ms/帧，DLSS5 与整链同速；HQ 源本身约 29fps。连拍（检测覆盖层后抓 440×200 ROI）**116 帧/4.031s = 28.78 fps**（PIL ImageGrab 上限约 29fps，未装 ffmpeg/OBS，未达 30）；眼 ROI 帧间差 p50 1.08 / p95 1.63 / max 7.56（单次瞬态 f56→f57），无持续闪烁/拖影/撕裂/方块；高频脸部闪烁仍部分未验证。VRAM 沿用 §7.3：Small 900 owned 298.0 MiB / 1080 520.7 MiB。
> - 收尾：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_nr2 -EvidenceSubdir area01_nr2` ok=True（standalone wall 75.9s / logical 602.61 / kills 77 / waves 76 / boss true+dead / shots 3798 / hits 655 / navFallback 0；full audit 1493 actors / 1660 slots / 43525 instance slots / 523 unique / fallback 0）；gate 日志 CLOSEUP 0 行；manifest 提交前 94,293 B / 153 tracked；提交仅源码开关+rollback 修复+文档（`Evidence/m6/README.md` §16、`HANDOFF_NEXT_SESSION.md`、master plan；`Evidence/m6/dlss5_nr_external/README.md` §9 及 images_nr_mat/stats_nr_mat/stats_eye 留在 gitignored Evidence 目录）。原始素材 `G:\tools_dlss5\runs046\`。

> **2026-12-26 晚 M6 增量（角色材质去塑料感：三槽 girl001/002/007 皮肤/头发/眼睛）**
> - 盘点：`Evidence/m6/character_materials/gap.md` + `probe_before.json`（65 个运行时 MI；实际父材质 `/Game/Girl001/ColorLookdev/Materials/{M_GirlLookdevSkin,M_GirlLookdevUpgradePBR,M_GirlLookdevEyeShadow}`；girl001 用 `MI_UpgradePBR_*`/`MI_UpgradeFace_*`，girl002/007 用 `MI_girlXXX_*`）。原状：girl002/007 脸 roughness=White_Linear（恒定 1.0）、normal=baseTex_n 占位、Specular .5、SubsurfaceStrength .32；girl001 脸 RM 灰度带 150–181/255 无分区；body00 皮肤 DefaultLit 固定 Roughness .55/.58；三槽头发 DefaultLit 无各向异性/法线；眼睛 DefaultLit 无 clear coat。
> - 新增（可重复生成，无 C++ 改动）：`Pipeline/ue/make_character_derived_textures.py`（本地）从 `Evidence/m6/character_materials/src_tex/` 22 张源贴图生成 24 张派生图到 `derived_src/`（分区 FaceRough/BodyRough、Face/BodyBlood mask、Pore/BodyPore tileable detail normal、程序化竖发丝 HairNormal、分区 EyeRough；`_r` PNG 用 `v^(1/2.2)` 预编码、材质以 COLOR 采样还原线性，避免导入后改 compression/srgb 黑采样）；`Pipeline/ue/character_materials.py` 导入到 `/Game/CBJQ/Characters/<girl>/Derived/`，建 `SP_Char_Skin`（SubsurfaceProfile，MeanFreePathColor (1,.30,.20)/dist 1.2/distribution .75）与 `/Game/CBJQ/Characters/Materials/{M_Char_Skin,M_Char_Hair,M_Char_Eye}`（分别 `MSM_SUBSURFACE_PROFILE` + 分区 roughness + 血色 mask + 毛孔法线；**DefaultLit + Anisotropy + Tangent(HairAttributes) + 发丝法线 + Masked/TwoSided**；`MSM_CLEAR_COAT` 0.6/0.06 + 分区 roughness + Fresnel catchlight + IrisGlow），重父 21 个运行时 MI（脸皮肤 6 + body00 3 + 头发 9 + 眼睛 3），0 error。**踩坑**：头发先用 `MSM_HAIR` 会把卡片发片压成近黑，改 DefaultLit+Anisotropy 后颜色保留且有定向高光。回滚：`before_mi_state.json` + `Pipeline/ue/rollback_character_materials.py`。
> - 拍摄：高画质 No-NR 源（同 0.46 复测口径：`[ConsoleVariables]` 关 OpenSR、`__COMPAT_LAYER=HIGHDPIAWARE`、ScreenPercentage 100、Lumen downsample=1/Radiosity probe 16/Reflection samples 48；未用 `-Hwrt`），1600×900，Realistic/Original × `-CBJQPresetCloseup=slot0/1/2` + 三槽同框 + `-CBJQPresetWide` 全景，before/after 各 10 张；`Evidence/m6/character_materials/{before,after,compare}/`、`stats.json`。
> - 指标：脸部 ROI MAE 3.20–6.54 / PSNR 24.68–29.83 dB；ROI 亮度 +0.3~+1.0、RGB 变化 ≤1.5/255（无发灰/过红/压暗）；ROI 锐度 Realistic +3.4/+9.7/+13.2%、Original +5.8/+13.8/+11.8%；全图 team MAE 0.85/2.86、wide 0.58/1.85、亮度不变。目视：发片新增细密发丝纹理与收窄定向高光带（浅蓝/黑+白挑染/银发），脸部光影更立体且肤色保持；10 个 after 日志无 Lumen 警告/编译错误。**限制**：三槽低头站姿 + 刘海/眼睑（girl001 护目镜）挡住虹膜，眼睛 clear coat/catchlight 在本批机位不可目视验收（材质编译/连线/挂载已确认）；无 1:1 脸部毛孔专项特写。
> - 回归：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_mat -EvidenceSubdir area01_mat` ok=True（cook 22.8s assets=8673 errors=0 fallbackHits=0；standalone wall 60.76s logical 601.84 kills77 waves76 boss true+dead shots4039 hits655 slots632 unique285 fallback0 visualChars3；full audit ok 1493 actors/1458 mesh/1660 槽/43525 实例槽/523 unique/**fallback 0**；manifest 93,391B/148 tracked；默认启动 `CBJQ_M6_CLOSEUP` 0 行、OpenSR context READY 仍在）。`DefaultEngine.ini`/`DefaultGame.ini`/C++/Area02/`L_M5_DemoLevel_1021` 未改；仅提交 3 个 Pipeline 脚本 + 文档，uasset/贴图/截图不入 Git。下一步（待用户确认另开）：同机位 + Magpie 0.46 Small 复拍升级后材质，判断 DLSS5 NR 是否出现超出调色/锐化的收益。

> **2026-12-26 深夜 M6 增量（路线 2 续：脸部/头部近景补拍，实验开关 `-CBJQPresetCloseup`；决策门仍未通过）**
> - 代码：仅在 `CBJQMissionGameMode.h/.cpp` 加默认关闭实验开关 `-CBJQPresetCloseup=<slot0|slot1|slot2|enemy0|enemy1|enemy2>`（别名 `0/1/2`、`girl001/002/007`、`e0/e1/e2`、`mon005/mon001/boss002`），作为 `-CBJQPresetShot` 的修饰；场景生成后 0.8s 冻结动画、1.0s 隐藏非目标/角色隐藏武器/敌人移到无遮挡肖像位并切近景相机（FOV 35；角色脸高占屏 48%、敌人 42%；角色用 FaceMesh bounds，敌人有 `Bip001-Head` 用骨骼、boss002 用包围盒上部），1.6s 打印实测像素；日志 `CBJQ_M6_CLOSEUP*`（`ARMED/ANIMS_FROZEN/HEAD/target/PIXELS`）。无开关时 preset/玩法与 1506282 一致。
> - 验证：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_face -EvidenceSubdir area01_face` ok=True（cook 22.7s assets=8673 errors=0 fallbackHits=0；standalone logical 602.32 / kills 77 / waves 76 / boss true+dead / shots 4039 / hits 655；full audit ok **fallback=0**；manifest 93,283 B / 148 tracked；默认 standalone 日志 CLOSEUP 行数 0）。
> - 采集：0.46 Small + 高画质 No-NR 源（方法同上轮；每轮重启 Magpie 避免热键失效），24 组 = 2 风格 × 2 分辨率（1600×900 / 1920×1080）× 6 目标（girl001/002/007 + mon005/mon001/boss002）；overlay 均 `1600X900 EXACT` / `1920X1080 EXACT`；脸部包围盒实测 432 px（900）/ 518.4 px（1080），敌人 378 / 453.6 px。overlay ms/fps：900 Realistic 35.0–37.8ms / 26.5–28.6fps、900 Original 20.6–26.7 / 37.5–48.5、1080 Realistic 46.9–50.6 / 19.8–21.3、1080 Original 27.2–30.0 / 33.3–36.8。
> - 指标（vs No-NR 基线，脸部 ROI=2560 中心 1100×1100 映射回源分辨率）：全图 MAE 7.99–12.85、脸部 ROI MAE 6.10–11.87、ROI PSNR 22.12–28.98 dB；ROI 锐度变化：900 Realistic +20.2%~+25.2%、900 Original −11.6%~−4.9%、1080 Realistic −1.7%~+13.9%、1080 Original −12.3%~−23.2% —— 与 0.46 老机位（全图 MAE 9.8–14.2、锐度 −0.8%~+33.3%）同量级。目视 6 目标近景（`grid_900_realistic_face_zoom.jpg` / `grid_1080_original_face_zoom.jpg`）：变化仍是冷色/对比/锐化（1080 Original 偏平滑），**没有毛孔/新发丝/眼睛高光/材质纹理重绘**。VRAM 同 Small（900 自有 298.0 MiB / 1080 520.7 MiB）。
> - 连续帧：冻结近景抓 4 帧，实测间隔 0.496–0.524s（PowerShell 读屏仅 ~2fps，**不是 >30fps 逐帧**）——900 Original ROI MAE 1.09–1.39 稳定；1080 Original 前两对 1.10/1.22，f2→f3 跳到 8.39（ROI 平均亮度 +4% 局部、最佳平移 0、无块状坏点，原因未定）；**帧级 >30fps 脸部闪烁/拖影仍未测**。
> - 判定：**决策门仍未通过 → 停在文档；不投带 MV 宿主路线、不写 `LmxxfNrBackend`**。理由：观感仍只是调色+锐化/平滑、无材质/皮肤/发丝重绘；1080 Realistic 输出仅 20–21fps、900 Realistic ~27fps 且 raw 游戏帧时间仍未分账；脸部帧级闪烁未验证。证据 `Evidence/m6/dlss5_nr_external/README.md` §8 + `stats_face.json` + `images_face/`（均 gitignore）；`Evidence/m6/README.md` 第 14 节已补；脚本/原始素材在 `G:\tools_dlss5\`。本轮唯一源码改动为实验开关（随文档一起提交），未动默认 ini / Area02 / 玩法。

> **2026-12-26 晚 M6 增量（路线 2 复测：Magpie-DLSS5-AMD-0.46 / 31-block Small / 高画质 No-NR 源；决策门仍未通过）**
> - 包：`C:\Users\曹力文\Downloads\Magpie-DLSS5-AMD-0.46.zip` 491,574,372 B，SHA256 `D99CD557…0FBE`（用户给的一致）→ 解压 `G:\tools_dlss5\magpie046`（878 文件；`modules=80`、`small_weights=93`、`default_mode=0.5`、`dlss5-amd.addon64` SHA `BA6746A6…93731`）。**坑**：包内无 `DLSS5-AMD\logs\` 目录，缺它时 addon 虽注册但 DLSS5 静默不初始化（无 overlay/无日志，只剩 FSR3→FSR4）；手动建目录后正常。custom-config 只留 `DLSS5_FRAME_STATS=2`、`DLSS5_HIP_MEMORY=1`（写 NOTICE/SHOW_FPS 会丢角标）。
> - 确认 Small 0.5x：oneshot `processing=1600x1024`（900）/`1920x1152`（1080）与 0.46 README 的 Small900/1080 几何一致；overlay `1600X900 EXACT` / `1920X1080 EXACT`；驱动 32.0.32031.5009 上无崩溃（#21 的 0.46 崩溃只在旧驱动 32.0.32015.7029）。
> - 高画质 No-NR 源（不改源码/ini）：`-ini:Engine:[ConsoleVariables]:r.CBJQ.OpenSR.Enabled=0` 关 OpenSR（日志无 `OpenSR context READY`）；进程级 `__COMPAT_LAYER=HIGHDPIAWARE` 使 `-ResX=1600 -ResY=900` / `1920x1080` 原生渲染（旧法 150% DPI 下 1067×600 被 DWM 拉到 1600×900）；`[ConsoleVariables]` 覆盖 `r.ScreenPercentage=100`、`r.Lumen.ScreenProbeGather.DownsampleFactor=1`、`r.Lumen.Reflections.DownsampleFactor=1`、`r.Lumen.Reflections.ScreenSpaceReconstruction.NumSamples=48`、`r.LumenScene.Radiosity.HemisphereProbeResolution=16`（PP 的 Lumen SceneLighting/FinalGather/Reflection 三字段在 `ApplyLightingPreset` 写死 1.5/1.0，不改源码改不了，用等效 CVar 超过 PP 上限 4.0）；未用 `-Hwrt`。基线较标准源：Realistic MAE 5.10/锐度 2.28→3.30，Original 6.95/2.51→3.82。
> - 0.46 实测：900 Realistic `27 FPS (37.0 MS)`（oneshot 37.0/37.7ms）、900 Original `49 FPS (20.3 MS)`（20.3–21.1）、1080 Realistic `21 FPS (47.8 MS)`、1080 Original `37 FPS (27.3 MS)`；同高画质 auto 下 0.31 对照 `18 FPS (54.4 MS)`（非同一预设场景）。VRAM：900 自有 298.0 MiB / 设备空闲 −526.0 MiB（总量 16304 MiB）；1080 自有 520.7 MiB / −1134.1 MiB。
> - 画质（vs No-NR 基线）：900 Realistic MAE 11.14/PSNR 20.91 dB、锐度 3.30→4.40（+33.3%）；900 Original 14.18/20.55、3.82→4.02（+5.2%）；1080 Realistic 9.80/22.06、3.05→3.50；1080 Original 14.20/21.09、3.84→3.81（−0.8%）；auto t20 15.54/18.54、3.60→4.41；HUD 面板 11.72/24.91、5.33→5.36（优于 0.31 的 15.20/22.75、4.05→4.20）。观感仍是全局冷蓝偏移+压暗+对比/饱和+轻锐化，无材质/皮肤/脸部重绘；Original 增量更小。
> - 伪影/近景：HUD 文字/图标清晰、无错字/重影/错位；auto 主角后脑/长发约 230px（1600 源）/约 370px（2560 输出），发丝柔化/轻光晕、无块状坏点；预设机位角色 1080 下采样约 145px、2560 输出约 193px（<200px），脸 25–30px → **≥200px 脸部近景仍缺，脸部闪烁不可评**。>30fps 连拍（中心 1100×990 1:1）：早段 130 帧/4.011s=32.41 fps（p50 30.3ms），f2/f3 无稳定拖影；晚段 156 帧/5.03s=31.01 fps，静止段后第 81 帧遇镜头硬切（单帧过渡，不算稳态拖影）。仍**无 raw 游戏 FPS 独立测量**，输出帧间隔不能直接当归 DLSS5 净成本。
> - 判定：工具链打通、比 0.31 更适合验证，但**决策门仍未通过 → 仍不投带 MV 宿主路线、不写 `LmxxfNrBackend`，工程/ini/Area02/`L_M5_DemoLevel_1021` 零改动**。证据 `Evidence/m6/dlss5_nr_external/README.md` §7 + `stats046.json` + `images046/` + `logs046/`（gitignore），`Evidence/m6/README.md` 第 14 节已补；脚本/046 包/原始素材在 `G:\tools_dlss5\`（不进 Git）。重开剩余：≥200px 脸部近景（需批准改相机/源码或走附录 A 离线序列）、raw 游戏 FPS 与 DLSS5 成本分账（PresentMon/引擎帧时间）、收益超出调色/锐化。

> **2026-12-26 M6 增量（路线 2 首测：DLSS 5 NR 外部成品帧试验，0.31，决策门未通过 → 停在文档）**
> - 结论：**不投带 MV 宿主路线（FSR/XeSS UE 插件 + NeuralHub），不写 `LmxxfNrBackend`，不改默认渲染链**；工程源码 / `DefaultEngine.ini` / `DefaultGame.ini` / Area02 / `L_M5_DemoLevel_1021` 未改动，只写文档。依据 `Evidence/m6/dlss5_nr_external/README.md`（含 `stats.json` 与 `images/`，目录被 gitignore 不提交）。
> - 版本缺口：0.46.1 Magpie 包（31-block Small，310.9.16.0 提权，900 档≈3.94ms）在 Quark（匿名需登录）/Gofile（`error-notPremium`）无法获取，作者 Drive 镜像只到 0.31；实际用 **`Magpie-DLSS5-AMD-0.31.zip`**（339,077,522 B，SHA256 `ACD8E64B…B558F`，解压 `G:\tools_dlss5\magpie031`；`release.json` modules=58，source_commit 1c3950c8…；包内自带权重，运行时不需要本机 `nvngx_dlssnr.dll`）。本轮只测到 0.31 旧重模型，不能代替 0.46.1。
> - 本机 DLL 只读核对：D:\cbjq、E:\007 First Light、dlss_inspect 三处 `nvngx_dlssnr.dll` 相同（165,840,496 B，310.8.0.0，SHA256 `8270B350…4CC206`）；CodeVein2 处不存在；无 310.9.16.0（未下载）。310.8 是否匹配 0.46.1 未实测，本轮不阻塞。
> - 实测：桌面 2560×1440/150% DPI，`-ResX=1067 -ResY=600` → 物理 1600×900；Magpie 0.31 DLSS5-AMD 链（FSR3_SR=DLSS5 1×+AMDOF → FSR4→2560×1440 → XeSS FG 零 MV），Alt+Shift+A 启用，默认 flags 未调。覆盖层：Realistic 预设 `42 FPS (23.9 MS)`、Original `47 FPS (21.1 MS)`、auto `41–42 FPS (24.1–24.2 MS)`，均 `1600X900 EXACT`，无崩溃/`INIT FAILED`。全图 MAE Realistic 12.65 / Original 15.10 / auto 16.28（PSNR 20.5/20.0/18.9 dB），锐度 +20.6/+11.2/+21.0% —— 变化是**全局冷蓝偏移 + 压暗 + 对比/饱和提高 + 轻锐化**，不是材质/皮肤/脸部重绘；HUD 文字仍可读、无错字/双影，小字略软；1s 连续帧发丝偏软/轻光晕、无块状坏点，拖影未定量、脸部不可评（角色仅 45–90px 高）；VRAM 与 raw 游戏 FPS 未测（只有网络自身 21–24ms/帧）。
> - 判定：收益≈调色+锐化、0.31 性能 41–47 FPS 不达标且目标版本 0.46.1 缺位 → 决策门未过。重开条件：拿到 0.46.1 Magpie 包重测 900 档 Small 的 ms/FPS + 脸/头发近景（≥200px）+ >30fps 连续帧，净增 ≤~5–8ms 且非单纯调色/锐化后再按附录 A 离线序列测试评估。原始素材/脚本在 `G:\tools_dlss5\`（不进 Git）。

> **2026-12-25 M6 增量（DLSS-on-AMD 调研 + OpenSR 0.1.5 升级 + HWRT 3 轮稳定化）**
> - 调研：`Evidence/m6/dlss5_amd_feasibility.md`。环境满足（Win11 26300、RX 9070 XT、Adrenalin 26.12.1、DXR 1.1）；UE 5.9/项目无 DLSS 5 / Streamline / NRD 插件；DLSS 5 NR 只需颜色帧+运动矢量（不要求光追缓冲）；社区 AMD 方案（NeuralHub/lmxxf/RedDukeDev/HexNeural）均 hook 现成游戏的 DLSS/FSR/XeSS 或 Present，不能在自研 UE5.9 工程直接“官方插件+NeuralHub”落地。路线：A 升级 OpenSR（已做）；B 稳定 HWRT 后再评估外部 NR（本轮只做 HWRT 稳定化，外部 NR 待用户确认 `nvngx_dlssnr.dll` 版本另开）；C 暂不可行。
> - OpenSR 0.1.5：`OpenSR-0.1.5.zip` 21,374,107 B / SHA256 `fce17938…f3bae` 校验通过；下载/解压到 `ReferenceCache/opensr/upstream_v0.1.5/`。header 仅 `OSR_RUNTIME_VERSION` 0.1.4→0.1.5（ABI 1/2 未变），DLL 唯一导出 `OsrGetApi`；旧 DLL SHA `27888431…3378` 备份在 `ReferenceCache/opensr/backup_runtime_v0.1.4/`；新 DLL SHA `C6BB7AAA…18D9`（1,054,208 B）已替换进 `CBJQ/Binaries/ThirdParty/OpenSR/Win64`（含 `opensr/`、新增 `opensr-gfx103/`、`opensr-gfx11/`、LICENSE/MIT-PERMISSION/THEAUTOMATIC-PERMISSION/THIRD_PARTY），插件头文件同步 0.1.5（路径 untracked；ABI 不需重编，仍全量重编 21/21 通过）。日志 `Loaded OpenSR runtime ... version macro 0.1.5`、`render=1250x781 output=1423x889`。0.1.4 vs 0.1.5 同机位 6 图 MAE：realistic 1.95 / original 3.33 / pano 2.38 / 3.13 / hwrt 2.48 / 3.76（均 none identical）。上游 notes：同网络、RX9000 K 约 +10%、L/M +3–6%、25 种颜色格式、动态分辨率/create-without-memory/RX6000 修复；**结论：性能/格式修复，画质不变**；保留 0.1.5。图比在 `Evidence/m6/opensr_upgrade/`。
> - HWRT 稳定化（`Evidence/m6/hwrt/README.md`）：3 轮连续 `run_preset_shots.ps1 -Hwrt` 全 exit0，整轮墙钟 84.1/85.5/84.7s，6/6 图正常（run1 目视无破图）；显存峰值 10,137/10,173/10,154 MB（~10.15/16 GB），无 OOM/Device lost/RHI Error。HWRT vs SW MAE：Realistic 5.04/4.32/5.28、Original 5.69/6.24/6.23；HWRT 轮间 MAE 1.87/1.28/2.20 与 3.85/3.85/2.72。首次 Realistic 破图最可能是冷 RTPSO 编译（0.1.4 首跑 4 个 Lumen RGS PSO 每个 10.3–17.8s）与 28s 固定截图窗口竞态；0.1.5 冷 PSO 108–320ms/个，之后 3 轮 0 新编译。已排除显存不足、设备丢失、Distance Fields 缺失。保持 `-CBJQHWRT`/`-Hwrt` opt-in，`DefaultEngine.ini` 默认未改；真实帧时间未测。对比图 `hwrt/compare/{realistic,original}_sw_vs_hwrt.png`。
> - 收尾：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_rt -EvidenceSubdir area01_rt` ok=True（cook 23.6s assets=8673 errors0 fallbackHits0；standalone logical 601.53/kills77/boss true/navFallback0/audio14-4012/hudPaint6232/materialSlots636/unique289/fallback0/vfx23040；full audit 4 图 1493 actors/1660 slots/43525 instance slots/523 unique/fallback0）；manifest 提交前 92799B/146 tracked（提交后再生成）；仅提交源码/脚本/文档，runtime/zip/DLL/大图/probe 不进 Git；Area02 未动。残留：HWRT 冷首跑需预热、真实帧耗时/录屏/性能/CI 后置；路线 2 外部 NR 未做。
>
> **上一轮：2026-12-25 M6 增量（Area01 画面逼真感收口：材质调参/贴图化 VFX/DSH 灯光/动作/HWRT 试点）**
> - 诊断：`Evidence/m6/visual_gap.md`（11 项差距清单）+ `area01_probe.json`/`area01_mi_probe.json`；贴图导入无系统性问题（955 张、mip 全开），发灰主因是运行时雾/曝光覆盖 DSH 基准。
> - 材质：`m5_build_assets.py::tune_area01_mis()` 调 416 个 MI（水坑半透明 opacity .34/.46、rough .10/.14、spec .84/.80；代理槽换真实混凝土/地砖贴图；terrain/foliage/mask/主 PBR 按类调 roughness/specular/normal）；`ar01_broken` 改赋专用 `MI_Real_/Orig_ar01_broken_T01_inst`（真实法线/粗糙度 + tint 1.25/0.85 + EmissiveStrength .22/.14 + two_sided），不再用纯色 WorldOpaque；`fix_weapon_nanite_usage()` 给 `MI_wp04a/wp01a_a001a_inst` 母材质 `M_CBJQ_Character` 开 `used_with_nanite=True`，运行时 `missing usage flag`=0。
> - VFX：`Pipeline/make_vfx_textures.py` 生成 4 张预乘 RGBA 贴图；`M_CBJQ_VFX`/`M_CBJQ_VFX_Smoke`/`M_CBJQ_VFX_Ring` 三套 Unlit 材质；`SpawnVFXSprite()` Plane 朝向相机 billboard（枪口火光/火花/烟、命中火花/光晕/烟、E/Q 技能环+火花）；修掉 `DrawDebugLine` 厚 2m 黄色光柱（`bDrawDebugBallistics=false`、厚度 0.05）；10× 主线 `vfxSpawned=24276`。
> - 灯光/大气：`ApplyLightingPreset` 对齐 DSH（Sun 5.0/4.4、Fill 1.3/.60、Sky 2.35/.80、Fog 0.0018/0.0024、max opacity .28/.60、EV -1.5..2.2 / -1.6..1.6、BloomThreshold .75/.35、Original film grain .18、SkyAtmosphere Mie/Rayleigh）；饱和度按机位条件回调：全景 1.34/1.65，近景+HUD 1.85/3.20。裁黑边后 realistic .487/.742/.183/sat .138、original .416/.725/.188/sat .294、pano .177/.290，均入 DSH 区间（详见 `visual_after/stats.md`）。
> - 角色/敌人：三槽主角换持枪 `aim_stand`（girl001 `...wp04a_aim_stand` + `FA_a_stand01`；girl002/007 `..._wp01a_aim_stand` + `*_a_stand01`）；敌人无骨骼动画资产，`CBJQEnemy` 加纯视觉 bob/sway 行走 + 受击 0.22s 倾斜/缩放弹动。
> - HWRT：RX 9070 XT 支持 DXR 1.1；`run_preset_shots.ps1 -Hwrt` 以进程级 `-ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True` + `r.SkinCache.CompileShaders=1` 开启（**DefaultEngine.ini 未改**）。首次试点 Realistic 破图、Original 正常；本轮收口复跑两图均正常；结论按“DXR 可用、Original 可用；Realistic 早期试点破图、复跑正常但不作默认；保持 opt-in”。
> - 验证：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_vis -EvidenceSubdir area01_vis` ok=True：cook 23.3s assets=8673 errors0 fallbackHits0；standalone wall 73.4s（logical 600.33、kills77、waves76、boss true/true、shots4046/hits655、navFallback0、audio14/4218、hudPaint6446、visualChars3、materialSlots638/unique291/fallback0、vfx24276、swap0/failed0）；full audit 18.5s（4 图 1493 actors/1458 mesh/1660 slots/43525 instance slots/523 unique/fallback0）；日志 warning 命中 0；demo 回归（Area02 未改）ok=True wall 33.1s；manifest 92305B/141 tracked（提交前）。图：`visual_after/after/*`（6 机位+HUD）、`visual_after/compare/*_compare.png`、before 在 `visual_after/before/`。
> - 残留：4 个真实掩体未移动、固定机位里贴墙；`ar01_broken_*` 已修但 Realistic 全景近景那堆黑色碎板不是 broken 命名网格（探针 75 个附近 ISM 无 broken，疑似废墟背光/法线），未定位到具体材质；敌人无骨骼动画；HWRT 仅 opt-in；录屏/性能/真实 CI 后置。
>
> **上一轮：2026-12-25 M6 增量（Area01 完整街区/敌人贴图/VFX）**
> - 完整 Area01 接入：`m5_build_assets.py::build_map` 保留全量 501 ISM / 14,400 实例（两图 kept=507/deleted=3/showcaseRemoved=3），不加假地板/裁剪；碰撞靠 Area01 ISM 真实 profile + 4 个真实掩体；PlayerStart 回到真实出生点 `(-6700,17500,108.3)`（沿用源 yaw），NavMeshBoundsVolume scale(60,60,15)；`M_CBJQ_WorldOpaque` 补 ISM/Nanite usage flag；5 个 DSH WorldGrid 代理槽位替换为 WorldOpaque。
> - 敌人原版贴图：导入 32 张 PNG 到 `/Game/CBJQ/Enemies/<key>/Textures`（d/n/r/a，保持默认导入设置）；新建 `M_Enemy_Textured`（d=COLOR、n=NORMAL、r/a=LINEAR_COLOR，EmissiveStrength=0）；11 个 `*_inst` MIC 改挂母材质并绑贴图；`CBJQEnemy` 不再覆写 `MonsterMesh` 槽位材质（仅空/默认回退）。`CBJQ_ENEMY_MATS` 确认三类槽位；截图确认 mon005/mon001/boss002 均带贴图（黄褐兜帽/棕红人形/深蓝机甲）。
> - VFX：`/Game/CBJQ/VFX/M_CBJQ_VFX` + `ACBJQOperativeCharacter::SpawnVFXBurst` 枪口/命中/E/Q 环形光球，报告 `vfxSpawned`（golden run 8086）。
> - Lumen：`DefaultEngine.ini` 加 `r.GenerateMeshDistanceFields=True`，HUD/全景图 Lumen “no ray tracing data” 警告消失；未开 HWRT（`r.Lumen.HardwareRayTracing=0`）。
> - 机位：`-CBJQPresetWide` 宽景 offset(7000,-9000,7200) FOV72；preset Tick 每帧强制 `SetViewTarget(PresetCamera)`（修三槽生成后视角回 pawn）；普通 preset 等 12s 冷编译；三槽 `SetSlotPresentationActive(true)` 同框。`run_preset_shots.ps1 -Wide` 输出 `panorama_*`；normal swap 0/599 failed=0，wide 同样；图 `Evidence/m6/preset_shots/{realistic,original,panorama_realistic,panorama_original}.png`（实际 1423×889），HUD 图 `Evidence/m6/hud_area01/hud.png`（1600×900）。
> - 玩法修复：完整街区下 auto-play 固定 flank 偏移全被街景遮挡，最后一只 Melee 卡住（76 kills 后 780s 超时）；改为绕被遮挡敌人 260/420cm 两圈×12 方向 `ProjectPointToNavigation` + LOS 搜索再传送（harness-only，失败回退旧偏移）。
> - 验证：C++ 21/21；`run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01 -EvidenceSubdir area01` ok=True（Area02 冻结用 -SkipDemo，文档写明）：cook 22.3s assets=8669 errors=0 fallbackHits=0、main standalone 73.1s（logical 600.30 kills77 waves76 boss true/true shots4043 hits655 navFallback0 audio 14/4216 hudPaint6758 slots625/unique277/fallback0 chars3 swap0 failed0 vfx8086）、full audit 17.2s（4 图 1493 actors/1458 mesh/1660 slots/43525 instance slots/521 unique/fallback0）、manifest 重生成；demo 回归单独跑 `area01_demo_regression` ok=True wall32.4s（logical207.23 kills23 waves22 fallback0 slots464 vfx458）；`area01` 首跑中 `demolevel_build` 已通过（429.86s，保留 L_M5_DemoLevel_1021）。证据 `Evidence/m6/{area01,area01_probe,area01_demo_regression,preset_shots,hud_area01,full_audit,map_build.json,cook}`。
> - 残留：武器 MI `MI_wp04a/wp01a_a001a_inst` 的 missing Nanite usage 警告（既有）；Realistic 街面深色水坑为 DSH 半透明近似材质（既有）；Area02 冻结未动；HWRT/录屏/性能/真实 CI 后置。
>
> **2026-12-25 M6 增量（上一轮：Area01 视觉/光照基准）**
> - 清理 showcase：`m5_build_assets.py::build_map` 删除 `SkeletalMeshActor`/label 含 `showcase`/`safetyfloor` 的 actor；两图各删 3 个（Girl001_Showcase_Body/Face + Realistic_/Original_SafetyFloor；原 SafetyFloor 顶面把角色抬到 z=185）。`map_build.json` 记录 `showcaseRemovedActors`，`fixedFallbackMaterialSlots=0`。
> - 真地板/掩体：碰撞仍为不可见 `CBJQFloor` Cube（隐藏，BlockAll）；视觉地板=2 块 Area01 `SM_dc005_07_sm`（scale2.6，NoCollision，MI_Real_/Orig_dc005_t01_inst）；4 个 `CBJQCover` 换成 `SM_ar01_wj010_08_sm`（scale 0.9/0.9/1.05，MI_Real_/Orig_ar01_wj010_t03_inst），位置不变。
> - 模型落点：`ACBJQOperativeCharacter::ApplyOperativeVisuals` 用资产 bounds minZ 将 body mesh 贴到胶囊底（三槽 -94.5/-96.1/-99.0），武器 `Bip001-R-Hand` 实测 weaponLoc==handLoc；`ACBJQEnemy::InitEnemy` 将 boss002 从 1.15 改为 ShieldElite 0.36 / Boss 0.55（原模型 7.3m×4.8m），MonsterMesh 材质统一用 `M_Enemy_Ranged/Melee/Shield`+`Accent`（glTF 材质无贴图）。`-CBJQPresetShot` 现在同机位同时生成三槽主角与三类敌人（冻结 Tick）并输出 `CBJQ_M6_PRESET_CHAR/ENEMY_BOUNDS`。
> - 光照：`ApplyLightingPreset` 区分 Sun/Fill 两盏 DirectionalLight（Fill 冷色弱补光、无阴影/体积散射）、SkyLight 1.5/0.65、Fog 密度/高度/体积雾参数、PP 设 Lumen GI/Reflections（SceneLightingQuality 1.5/1.0、FinalGatherQuality 1.5/1.0、ReflectionQuality 1.5/1.0、MaxTraceDistance 20000/15000）、AutoExposure Histogram EV -3..2 / -2.5..1.5、Bloom/Vignette/AO/WhiteTemp/ColorSaturation/Contrast；CVar `r.Lumen.*`/`r.Shadow.Virtual.*`/`r.VolumetricFog.*`。
> - 修复：OpenSR 默认开启导致编辑器保存资产缩略图断言 `SceneView.cpp:1204 TemporalAA requires the view to have a valid state`（所有编辑器 commandlet 保存资产 exit 3）——`CBJQOpenSRSceneViewExtension::SetupView/BeginRenderViewFamily` 增加 `CBJQOpenSRIsGameWorld` guard（仅 game world 生效）。Demo auto-play 阶段 teleport 时把上一阶段存活敌人搬到新阶段 spawn 点，解决残留 ShieldElite 在 124m 外无法击杀导致门禁超时。
> - 验证：C++ 21/21；`run_preset_shots.ps1` ok（realistic swap0、original swap38、failed0）；`run_m6_gate.ps1 -SkipBuild -TimeScale 10 ...` ok=True：demolevel_build 31.3s、cook 18.1s assets=2295 errors=0 fallbackHits=0、main standalone 70.5s（logical 600.22s kills77 waves76 shots4137 hits655 navFallback0 audio4311 materialSlots50 fallback0 visualChars3）、demo standalone 30.5s（logical 194.47s kills33 waves32 shots335 hits285 materialSlots460 fallback0 visualChars3）、full audit 16.1s（555 actors/520 mesh/524 slots/16361 instance slots/53 unique/fallback0）、manifest 40986B/141 tracked files。证据 `Evidence/m6/preset_shots/`、`gate_m6/`、`gate_m6_demo/`、`full_audit/`、`map_build.json`。
> - 仍未做：Area02 DemoLevel 深化（GeoExtract UV/切线/材质槽/贴图路径、重导 area02 网格/原版材质贴图替换白盒、任务逻辑与 preload 资产）、demo 图占位材质/方块掩体、敌人 glTF 无贴图、录屏/性能/真实 CI 后置。

> **2026-12-25 M6 增量（一）：真实武器命中音 / area02 原版几何 / Demo 三阶段 / 一键门禁**
> - 真实命中拟音：`Pipeline/ue/voice_src/SFX_Hit.wav` 改为 `Character_Common.bnk` 的 `Character_Common_Weapon_Hit_A`（mediaId 36590721，DIDX+DATA 切 WEM 经 vgmstream 解码，44.1k mono 0.531s / 46882B），`m5_build_assets.py` 重导 14 个音频；备用 Hit_B/C 已切出。
> - area02 原版几何：`GeoExtract` 从只读 PAK 提取 9 个 area02 流关卡（2059 actors / 12509 instances / 396 meshes / 264426 verts / 630405 indices / 2.18M placed tris / 0 errors，`Evidence/m6/area02_work/area02_world.sbgeo`）；`Pipeline/make_area02_glb.py` 输出 396 GLB + manifest；`Pipeline/ue/m6_import_area02_demolevel.py` 导入 `/Game/CBJQ/Areas/Area02/Meshes`、4 个占位材质 `M_Area02_*`，在 `L_M5_Mission` 基础上重建 `/Game/Maps/L_M5_DemoLevel_1021`（396 ISM actor / 12509 实例、原版 PlayerStart、50 个 CBJQCover、地板与 NavMesh）。视觉网格 `NoCollision`，碰撞靠地板 + 掩体；原版 cooked `.umap` 材质/贴图/Blueprint 逻辑未导入。
> - Demo 三阶段：`DemoLevel_1021_Slice.json` 新增 `spawnStages`（east courtyard 8 点 / north checkpoint 6 点 / mixed approach 3 点）与 `stageRule`；`CBJQMissionGameMode` 从 `slice` 读 `spawnPoints`/`spawnStages`，按 `WaveSpawns/12` 选阶段；auto-play 切阶段时 teleport 到阶段点簇中心 (0,-1000,10) 安全锚点并回满三槽 HP（仅 harness）；`FCBJQMissionRules::ShouldSpawnWave` 在 `Elapsed >= DurationSeconds` 后停刷怪。
> - 门禁：新增 `Pipeline/run_m6_demolevel_build.ps1`（修 Start-Process 引号丢 `py` 命令导致 600s 超时）；`Pipeline/run_m6_gate.ps1` 现依次 build → demolevel_build → cook → main standalone → demo standalone（`L_M5_DemoLevel_1021 -Demo DemoLevel_1021` 180s 10×）→ full_material_audit → manifest，支持 `-SkipDemo`/`-SkipAudit`。
> - 验证：C++ 21/21；Cook ok=True exit0 assets=2390 errors=0 fallbackHits=0；完整 gate（`-SkipBuild -TimeScale 10 -LabelPrefix gate_m6 -EvidenceSubdir gate_m6 -StandaloneTimeoutSec 200 -DemoTimeoutSec 220 -BuildDemoTimeoutSec 300 -CookTimeoutSec 600`）全过：demolevel_build 30.6s、cook 18.1s、main standalone 71.5s、demo1021 30.5s、full audit 16s、manifest 43741B/138 tracked files；`Evidence/m6/gate_m6/gate_summary.json` ok=True；证据 `Evidence/m6/gate_m6/`、`gate_m6_demo/`、`demolevel_area02/`。
> - 仍未做：preload 18 依赖逐个导入、原版蓝图任务逻辑、area02 真实贴图/碰撞、录屏/性能/真实 CI（后置）。

> **2026-12-25 M6 增量（真实音频 / 原版 HUD 图标 / Melee+Shield 原版模型 / DemoLevel_1021 布局切片）**
> - 真实音频：新增 `Pipeline/ue/voice_src` 10 条 WAV（`SFX_Hit.wav` 取自真实受击事件 `Play_Mo_jiaolang_N_male_hit02_01` 的 0.6s 片段；girl001/002/007 各 E/Q/语音，girl002/007 由 `anka_pack\voice\wem` 的 6 个媒体 wem 经 vgmstream 解码）。`m5_build_assets.py::import_audio()` 现在导入 14 个 `/Game/CBJQ/Audio` 资产（Fire/Hit/Skill/Burst/Voice + 9 个 `_Slot0/1/2`），`PlayCue` 对 Skill/Burst/Voice 按当前槽位选 `_SlotN`。`SFX_Hit` 是真实受击语音，不是武器命中拟音；`Character_Common.bnk`/`Weapon.bnk` 的媒体 ID 未解析成功。
> - 原版 HUD 图标：用 `ue4tool.exe cutsprite` 从 `PAK_Game_UI_80` 的 `UI/Icon/Skill/Skill/Frames` 导出 196 张 Paper2D 技能图标（`Evidence/m6/icon_src`）；将 girl001/002/007 的 `icon_skill_*_001`/`_003`（E/Q）覆盖到 `Pipeline/ue/hud_src/Skill_*_{E,Q}.png`。HUD 截图 `Evidence/m6/hud_visual_icons/hud.png` 已看图确认原版白色技能图标显示。
> - Melee/Shield 原版模型：用 `umodel_materials.exe -export -gltf -png` 导出 `mon001_body01_skm` 与 `boss002_body01_skm` 到 `Evidence/m6/enemy_melee|enemy_shield`；`m5_build_assets.py::import_enemy_models()` 导入 `/Game/CBJQ/Enemies/mon001` 与 `boss002`；`ACBJQEnemy` 现在 Ranged=mon005、Melee=mon001、ShieldElite=boss002（加载失败回退基本体；MonsterMesh scale Melee 0.85 / 其他 0.95 / Boss 1.15）。
> - DemoLevel_1021 布局切片：`MapProbe actors` 读取原版 `DemoLevel_1021`（115 actors、9 个 always-loaded area02 流关卡、PlayerStart (-26.4,12944.0,92.6)、50 个 BP_Blindage_C、12 个 NPCSpawnPoint），保存 `Pipeline/ue/demolevel_1021_layout.json`（113 个带变换 actor）；`Pipeline/ue/m6_build_demolevel.py` 在 `L_M5_Mission` 基础上生成 `/Game/Maps/L_M5_DemoLevel_1021`（真实 PlayerStart、50 个掩体、真实 NPCSpawnPoints 写回 `CBJQ/Config/DemoLevel_1021_Slice.json` 的 `spawnPoints`/`playerStart`）；`CBJQMissionGameMode` 读 `spawnPoints`，demo 波次按真实 NPC 点刷新。**原版 cooked `.umap`/`Demo_Girl1021` 蓝图类仍未导入执行**（UE 5.9 不能打开该 cooked Blueprint 类），当前是布局+流程切片而非原版资产全量导入。
> - 验证：C++ 21/21；`run_cook_m6.ps1` ok=True assets=746/errors=0/fallbackHits=0（含 L_M5_DemoLevel_1021）；10× Cooked Standalone `audio10`（L_M5_Mission）ok=True wall70.5s logical600.32s kills77 audioCues14 audioEvents4357；10× demo `demo1021_layout`（-Map /Game/Maps/L_M5_DemoLevel_1021 -Demo DemoLevel_1021 -MinLogicalSeconds 180）ok=True wall27.5s logical180.28s kills38 waves37 boss true/true fallback0 audioCues14/events1306 visualCharactersApplied3；`run_m6_full_audit.ps1` 4 图 ok=True（161 actors/126 mesh/150 material slots/3874 instance slots/61 unique/fallback0）。证据 `Evidence/m6/audio10`、`demo1021_layout`、`hud_visual_icons`、`full_audit/audit.json`。
> - 仍未做：原版地图静态网格/蓝图逻辑全量导入（当前为真实布局数据切片）、真实武器命中拟音（当前 SFX_Hit 为受击语音）、人工录屏、性能、真实 CI 调度。

> **2026-12-25 M6 增量（当前）：三槽主角真实外观、HUD 技能图标、真实语音、mon005 敌人模型。**
> - 主角外观：`ACBJQOperativeCharacter` 新增 `FaceMesh`/`WeaponMesh`/`ApplyOperativeVisuals()`；`CBJQMissionGameMode::ApplyTeamVisuals()` 在队伍生成后给三槽挂 body、材质、UI stand 动画、脸（attach `Bip001-Head` + 参考姿势共轭）与武器（attach `Bip001-R-Hand`）；`SetSlotPresentationActive` 同步显隐脸/武器，有 mesh 后不再画青色 debug Capsule；H 键 `OnHideAllUI` 翻转 `bHudVisible`。截图 `Evidence/m6/hud_visual/hud_visual2.png` 已看图确认：中心玩家为带武器的 girl001，槽1 头像=白发 girl001、槽3=棕发 girl007（修正了 `make_hud_portraits.py` 原先 001/007 裁切框互换的问题）。
> - HUD 技能图标：`Pipeline/make_skill_icons.py` 生成 6 张 128×128 自绘图标（`Pipeline/ue/hud_src/Skill_girl00{1,2,7}_{E,Q}.png`），`m5_build_assets.py::import_skill_icons()` 导入 `/Game/CBJQ/UI/T_Skill_*`；HUD 卡片 E/Q 位置显示图标+充能点/CD 文本，右下令牌提示 `1/2/3 switch E/Q skill T cover H hide UI`。
> - 真实语音：`m5_build_assets.py::import_audio()` 从只读 `G:\cbjq_recon\anka_pack\voice\wav` 取 girl001 真实语音：`SFX_Fire`←`Play_Mo_girl001_fire01_072.wav`、`SFX_Skill`←`Play_Vo_girl001a_skill1001_010.wav`、`SFX_Voice`←`Play_Mo_girl001_sure01_066.wav`；`SFX_Hit` 仍为合成占位。
> - mon005：`m5_build_assets.py::import_mon005()` 导入 `G:\cbjq_recon\work\asset_pilot_recon\enemy_mon005\...\mon005_skm.gltf` 到 `/Game/CBJQ/Enemies/mon005/mon005_skm/SkeletalMeshes/mon005_skm`；`ACBJQEnemy` 新增 `MonsterMesh`，Ranged 类型加载成功时显示（scale 0.95/Boss1.15）并隐藏基本体，失败回退；Melee/ShieldElite 仍基本体组合。
> - 验证：C++ 21/21；Cook ok=True、assets=688、0 error、0 fallback；10× Cooked Standalone `m6_visual10` ok=True、wall 70.4s、logical 600.26s、cleared、kills77、shots4136/hits655、materialSlotsChecked61/fallback0、audio cues 4/events 4310、hudPaint 19941、`visualCharactersApplied=3`、navFallback0；`run_standalone_m6.ps1` 新增 `teamVisuals` 检查。`Evidence/m6/README.md` 第 7 节记录细节。
> - 未做：最终 1× 实时 10 分钟回归（用户指示跳过）、真实 SFX_Hit/更多语音、原版 HUD 图标、Melee/Shield 原版模型、原版 DemoLevel 地图/蓝图导入、录屏/性能/CI 后置。
>
> **2026-12-24 M6 起步：Cook、3 次实时 10 分钟 Cooked Standalone、全图材质审计、一键门禁与构建清单均通过。**
> - Cook：`Pipeline/run_cook_m6.ps1` 按地图 Cook 三张图（`L_M5_Mission`、`L_M5_Mission_Original`、`L_Dev_Lookdev`）+ `-SkipZenStore`，`DefaultGame.ini` 加 `DirectoriesToAlwaysCook=/Game/CBJQ/Audio` 收集动态加载的 4 条 WAV；结果 645 资产/657 文件/日志 804 packages、0 error、0 fallback 命中（`Evidence/m6/cook/`）。
> - 修复：`CBJQMissionGameMode.h` 的 `Sounds` TMap 补 `UPROPERTY()`（否则约 60s GC 后 `PlaySound2D` 悬空崩溃，首次实时 73s 复现）；`m5_build_assets.py` 给 4 个掩体、隐藏 `SafetyFloor` 与 `L_Dev_Lookdev` 地板赋 `M_CBJQ_WorldOpaque`（每次重建各修 1 个隐藏/开发地板 fallback 槽）并重建三图。
> - 实时 Cooked Standalone：`-TimeScale=1`、1280×720、Realistic、**3 次**（`Evidence/m6/realtime/` + `realtime_batch2/`），均 exit0、墙钟 615.4/621.6/615.4s、逻辑 604.22/604.31/604.21s、`cleared=true`、Boss 540s 生成并击杀、77 kills/76 waves、4219 shots/655 hits、Nav 77/77（0 fallback）、HUD paint 204468–205485、audio 4394、运行时材质审计 48 slots/0 fallback；C++ 20/20。另有 10× 快速回归 `smoke10` 与一键门禁 `gate_smoke` 通过。
> - 全图材质审计：`Pipeline/run_m6_full_audit.ps1` 加载 3 张图全部 Actor（含隐藏）遍历全部 MeshComponent 槽位：`ok=true`、101 actors/75 mesh actors/99 slots/3823 instance slots/61 unique materials、`materialFallbackCount=0`、errors=0（`Evidence/m6/full_audit/audit.json`）。
> - 一键门禁/清单：`Pipeline/run_m6_gate.ps1` 串联 build_and_test → cook → standalone → `Pipeline/make_build_manifest.py`；10× 演练 `gate_smoke` 四步通过（build 23.1s、cook 15.1s、standalone 70.8s、manifest 写出成功、113 tracked files）。证据 `Evidence/m6/README.md`、`Evidence/m6/build_manifest.json`。
> - 仍未做：人工/录屏、FPS/P50/P95/1%Low、1440p live 性能、接入真实 CI 调度；原版 DemoLevel 视觉资产/蓝图仍未导入（当前为配置切片）。2026-12-25 增量已补：屋顶黑面根因、单图预设切换+固定机位图、HUD 头像/敌人外观、DemoLevel_1021 配置切片，见下。
>
> **2026-12-25 M6 增量（当前）：屋顶黑面根因、单图预设、HUD/敌人外观、DemoLevel_1021 切片。**
> - 屋顶黑面根因：`ar01_broken_01_sm`(3实例)/`ar01_broken_02_sm`(1实例) 共 4 个巨大破损屋顶碎块使用 `MI_{Real,Orig}_ar01_broken_T01_inst`；DSH 导入计划注明该材质 `single BaseColor bound; custom UV/crack shader not reconstructed`，在 hero 视图里呈近黑破面。项目副本 `/Game/Areas/Area01/Maps/Area01_{Realistic,Original}` 共 2 个 ISM 组件/2 槽位已改赋 `M_CBJQ_WorldOpaque`（源只读，不删几何）；`map_build.json` 记录 `roofBlack`。
> - 单图预设：`-CBJQLighting=0/1` 现在同时应用灯光与材质；`ApplyMaterialPreset` 按 `/Materials/Realistic/MI_Real_*` ↔ `/Materials/Original/MI_Orig_*` 全场景切换（`L_M5_Mission` 切 Original 实际替换 31 槽，失败 0）；并修正原 `bRealistic = Preset != 0` 语义反了（0=Realistic）。新增 `-CBJQPresetShot=<png>` 固定机位（`SetupPresetCamera`：(2800,-3200,2600) 看向 origin，FOV65，无 HUD）与 `Pipeline/run_preset_shots.ps1`，两图 `Evidence/m6/preset_shots/{realistic,original}.png`（1600×1000），`preset_shots_summary.json` ok=true、swap 0/31、failed 0。
> - HUD/敌人：3 张头像 `Pipeline/ue/hud_src/Portrait_Girl00{1,2,7}.png`（从 lineup 2560 截图裁切）导入 `/Game/CBJQ/UI/T_Portrait_*`，HUD 重写卡片画头像/HP条/E充能点/Q CD/冷却/HP%；`-CBJQHudShot=<png>` 截图 `Evidence/m6/hud_shot/hud.png` 已看图确认头像显示。敌人改为多部件（头/躯干/腿/武器/盾或背包/面罩）并用 `/Game/CBJQ/Enemies/M_Enemy_{Ranged,Melee,Shield,Accent}` 材质区分；`DefaultGame.ini` 增加 AlwaysCook `/Game/CBJQ/UI` 与 `/Game/CBJQ/Enemies`；Cook 662 资产、0 error/0 fallback。
> - DemoLevel 切片：原版 `DemoLevel_1021`/`Demo_Girl1021` 仅在 cooked PAK（无 UE5.9 可导入 uasset），本轮做数据驱动切片：`CBJQ/Config/DemoLevel_1021_Slice.json` 记录 map.txt row5000、gacha_try/level.txt row5000（TaskPath DemoTask/Demo_Girl1021）、preload-set 18 依赖亮点；`-CBJQDemo=DemoLevel_1021` 读取该 JSON 在 `L_M5_Mission` 上跑 180s/波次5s/上限4/Boss120s 同期精英压力；10× Cooked Standalone `demo1021` 通过：wall 28.7s、logical 180.28s、kills 38、waves 37、Boss true/true、shots 1262/hits 330、Nav 38/38/fallback0、HUD 6072、audio 4/1317、material 48/fallback0/preset swap0/failed0。
> - 回归：C++ 21/21（新增 `CBJQ.M6.Mission.ConfigureOverridesPacing`）；`style1_smoke` 10× `L_M5_Mission -CBJQLighting=1` 通过（60.3s wall、600.2 logical、swap31、fallback0）；全图审计仍通过 fallback0。证据 `Evidence/m6/README.md`、`Evidence/m6/demo1021/`、`style1_smoke/`、`preset_shots/`、`hud_shot/`、`map_build.json`。
> - 仍未做：真实 WAV（仅 Wwise bnk 无解码工具，仍合成 4 条占位）、HUD 技能图标仍为文字/色块、敌人仍是基本体组合无原版模型、原版 DemoLevel 地图/蓝图/资产未导入、人工/录屏/性能/真实 CI 仍后置。
>
> **2026-12-24 最新进度：M0–M4 完成，M5 最小闭环完成（Standalone 3×10 分钟逻辑通关 + 20 项 C++ 测试）。**
> - M5：`CBJQEnemy` 三原型（远程/近战/护盾精英，护盾先吸收、NavMesh 寻路、掩体 LOS）、`CBJQMissionGameMode`（600s 逻辑时长、8s 波次/上限 6、540s Boss 精英、Standalone `-CBJQAuto -CBJQTimeScale=10` 自动游玩 + JSON 报告）、`CBJQHUDWidget`（UMG NativePaint 超分后绘制三槽/弹药/能量/准星命中/任务信息）、4 条临时 WAV；`/Game/Maps/L_M5_Mission` 与 `L_M5_Mission_Original` 从 Area01 副本裁剪，仅保留 29/501 ISM Actor 作背景环（清空 18m 战场、铺地板、4 掩体、PlayerStart、NavMeshBoundsVolume）；3 次 Realistic + 1 次 Original Standalone 均 exit0、600.2–600.3 逻辑秒、77 kills、Boss dead、4176–4177 shots/655 hits、Nav 77/77、HUD paint ~19000、audio ~4350；20/20 C++ 测试通过。证据 `Evidence\m5\README.md`。**Caveat**：10 分钟为加速逻辑时间（墙钟约 70s/次），敌人数值/音频为占位，HUD 无头像，Cook 后 fallback=0 与屋顶破面专项留 M6。
>
> **历史（M0–M4）：M0–M4 部分完成（Git `5fc54d4`→`05f9c5c`→`7c29982`→`ac9ba83`→`9c184db`→`532efed`→`e1305f9`）。**
> - M0：选择性 Git 快照已提交，工作区干净。
> - M1：`Girl001` 282 个 uasset / 334 MB 已复制到 `CBJQ\Content\Girl001`；脸 bounds 9.002 cm；19/19 `FA_*` 正常；5 个 DSH 母材质已补 `used_with_skeletal_mesh`；安卡正脸特写/全身基准图真图确认正常。
> - M2：`UCBJQTeamSubsystem` 增加每槽 body/face 视觉 Actor 绑定与显隐；girl002/girl007 用 UModel `.gltf` 重导脸（bounds 9.02/9.21 cm）和 44 骨 PSA 脸动画；各自参考姿势 Head 四元数共轭已算出；23 个旧 `MI_girl002/007_*` 重挂到 DSH 母材质并迁移贴图参数；PIE 三人阵容/特写验证通过，16 项 C++ 测试仍过。
> - M3：真实技能时间轴（E 0.9667s、Q 4.2333s，按 SkillInfo Montage；CastSuccess 结束才起 CD，MarkedRunning 结束才解锁）；真实武器参数（girl001 6发/0.8s/1.5s，girl002/007 40发/0.0632s/1.8s，Damage 22）；T 掩体贴靠+瞄准探头；训练靶 C++ 类；灰盒训练场 4 掩体 4 靶；30s/900s 加速 soak 通过（1484 发/892 命中/449 切换/0 负能量/0 归属错，slomo10 非人工实时）。
> - M4（部分完成，`9c184db` + `532efed`）：OpenSR 0.1.4 实机接入（LoadingPhase=PostConfigInit、Runtime 初始化延后、velocity UNORM→RG16F decode shader、RDG SRVCompute + Compute|NeverParallel、RHI 执行期 EnqueueLambda 延迟）；TSR/OpenSR K 1280×720 与 2560×1440 固定序列均通过（`logFailures=[]`，无 Assertion/OpenSR failure）；Rig 改中性站姿+冻结动画（`set_play_rate(0)`/`set_position(0.2)`），closeup 相机改正脸（已真看图）；1280 证据在 `tsr_1280x720/`、`opensr_1280x720/`；2560 证据在 canonical `tsr/`、`opensr/`，6 对截图 PSNR 36.07–40.13、gt32≤0.23%、identical=false（`analysis_2560_screens.json`）。**仍阻塞**：真实 1440p 实时性能未测（PIE 实时视口始终 653x367→978x550，即便设 NewWindowWidth/Height 与 r.SetRes；CSV 中 2560 临时上下文 24 帧 gpu_ms=0）；现有有效 GPU 样本仅 978x550 输出组（1280 run 587 非零样本 mean 0.3552/P50 0.3332/P95 0.4348/max 1.0547 ms）；还缺 1440p 实时性能/平均90FPS/1%Low 与录屏矩阵。
> - **M4 新窗口补完（`e1305f9`）**：新增 `CBJQPythonBridge::EditorRequestPlayInNewWindow(Width,Height)`（editor-only，`CBJQ.Build.cs` 加 UnrealEd 依赖：CDO 设 `LastExecutedPlayModeType=PlayMode_InEditorFloating`、`NewWindowWidth/Height`、SaveConfig，`FRequestPlaySessionParams{WorldType=PlayInEditor, EditorPlaySettings=Settings}` 不设 `DestinationSlateViewport` 调 `GUnrealEd->RequestPlaySession`；根因 `EditorRequestBeginPlayWithSettings` 无条件设 ActiveLevelViewport）。`m4_opensr_verify.py` 的 `request_pie()` 优先调 helper。独立 PIE 新窗口已真正生效但 live 视口输出为 `1037x583→1554x874`（K, 66.67%），OpenSR live CSV 699 行 live 组 672 行/623 非零：mean **0.9176 ms** / P50 **1.0052** / P95 **1.1404** / max **1.5814**（另一轮 619 非零 mean0.8922/P50 0.9760/P95 1.1503/max1.9377）；`eval_rc` 全 0、无 failure。请求 2560×1440、补偿 4216×2372、`-nohighdpi`+comp1.0 均仍被桌面 1707×960 逻辑@150% DPI（物理 2560×1440）钳到 client 1554×874；HighResShot 2560 上下文仍仅 24 帧全 0；真实 live 2560×1440/90FPS/1%Low 与录屏矩阵仍受环境阻塞未测。最新 2560 六对（`analysis_2560_screens.json`，全 2560×1440、identical=false）：lineup MAE1.653/PSNR37.437/gt8 2.90%/gt32 0.12%；closeup 0.918/40.256/1.12%/0.09%；pan 1.769/35.585/3.98%/0.27%；switch0 1.250/38.719/1.99%/0.10%；switch1 1.323/38.989/2.18%/0.05%；switch2 1.340/38.264/2.52%/0.10%。默认仍 `bEnableOpenSR=false`、TSR 回退；1280 备份 `tsr_1280x720/`/`opensr_1280x720/`，2560 canonical `tsr/`/`opensr/`。
> - 证据：`Evidence\girl001_reuse\README.md`、`Evidence\team3_rig\README.md`、`Evidence\training_ground\README.md`、`Evidence\m4_opensr\README.md`、`Evidence\m4_opensr\{analysis.json,analysis_2560_screens.json,compare_2560.py}`、`Evidence\m4_opensr\tsr_1280x720\`/`opensr_1280x720\` 及各自 `shots\`；重导 `Evidence\team3_faces\report.json`。
> - M5 已完成最小闭环（见顶部与 `Evidence\m5\README.md`）；原版体验关卡地图定位（`DemoLevel/DemoLevel_1021` 等 58 张）仍未导入，可在后续 M5 迭代/M6 做真实体验关卡切片。
> - 下一步：M6（Cook/CI 自动验收、材质 fallback=0 审计、屋顶黑色破面专项、两套预设固定角度图、真实实时性能/录屏、迁移）。先读 `Evidence\m5\README.md`、`Evidence\training_ground\README.md`、`Evidence\m4_opensr\README.md` 与 master plan M6。

---

## 0. 用户的明确目标与红线

1. **原作的 3 人轮换是核心，必须从底层做**，不是最后再加。
2. **以和谐后的官方基础资源为基线**（排除反和谐 mods，按 ResourceAmend 官方替换语义），但**画面/材质往极限做**。
3. 本机 **AMD Ryzen 7 7800X3D + RX 9070 XT（16GB）**，用户希望靠**自研 UE 开发跑 DLSS**（已实现并实测 OpenSR，见下文）。
4. **新工程/工具/中间物先放 G 盘**，用户过两天买新硬盘后再迁移（迁移约定见计划文件）。
5. 用户刚指出：当前推进重复了 DSH 已做过的事。经核对属实，**用户要求先停、查 DSH 现成成果**。新对话必须吸取：做任何安卡模型/材质/动作/场景前，先查 DSH 现成资产和脚本。
6. 边界：
   - `D:\cbjq` 原游戏与本地服文件**只读，绝不修改**。
   - `G:\cbjq_recon\ue5_rebuild_resource_pack` 是已封存、通过全量 SHA256 校验的资源包，**保持只读，不往里面加文件**（它的清单仍有效）。

---

## 1. 关键计划与资料位置

- 完整执行计划文档（本对话已写入）：
  `C:\Users\曹力文\.opencode\plan\2026-12-24-cbjq-ue5-master-plan.md`（活动总计划）
- 旧详细计划已归档：
  `C:\Users\曹力文\.opencode\plan\archive\2026-12-24-cbjq-ue5-rebuild-plan.md`
  （注意：计划里写“前期放 G 的 `G:\CBJQ_UE5`”已按用户最新要求落实；后续迁移到新硬盘时以文档约定改环境变量。）
- 新 UE 项目根目录：`G:\CBJQ_UE5`
  - UE 工程：`G:\CBJQ_UE5\CBJQ\CBJQ.uproject`（UE 5.9.0，安装根 `D:\Epic Games\UE_5.9\UE_5.9`）
  - 当前 `CBJQ.uproject`：
    - 模块：`CBJQ`（C++ 模块已能编译链接，不需要再用临时脚本删 Modules 跑 Python）。
    - 插件：`PythonScriptPlugin`、`EditorScriptingUtilities`、`CBJQUpscale`（Enabled=true，自研 OpenSR 插件）。
  - 地图 `/Game/Maps/L_Dev_Lookdev` 已建并设为启动/默认图（Key_Sun + SkyAtmosphere + SkyLight + PP 曝光范围 -10..20 + 地板 + PlayerSpawn，AxisRef 已去掉）。
  - 7 个母材质已在 UE 真实编译通过（compileErrors=0、fallback=0，已加 `used_with_skeletal_mesh=True` 并刷新了 MI）：位于 `/Game/CBJQ/Generated/Materials/`：`M_CBJQ_Skin`（PreintegratedSkin 近似，较简陋）、`M_CBJQ_Character`、`M_CBJQ_Hair`、`M_CBJQ_Eye`、`M_CBJQ_FaceDecal`、`M_CBJQ_WorldOpaque`、`M_CBJQ_WorldMasked`。
- Git：
  - 在 `G:\CBJQ_UE5` 已 `git init`，有一次根提交 `de541e9`（只含早期 bootstrap/Pipeline/OpenSRProbe）。**后续大量源码与工具改动尚未提交，接手第一步先检查 `git status` 并提交一次快照。** `.gitignore` 已忽略 Generated/Evidence/DDC/Binaries/Intermediate/Saved 等。

### 现有只读资料包与报告

- 综合资源包：`G:\cbjq_recon\ue5_rebuild_resource_pack`（只读）
  - 4,554 个客户端 PAK Settings txt 全量（100% 路径覆盖）、5,008 份解密 Lua、59 个 PAK 原生 INI、Miku 服务端 4,579 JSON 参考、Preload 依赖清单。
  - 查询索引在 `indexes/`：`config_index.sqlite`、`preload_index.sqlite`、`asset_path_index.sqlite`、`server_reference_index.sqlite`。命令行工具 `tools/query_pack.py`。
- 安卡包：`G:\cbjq_recon\anka_pack`（模型 glTF、PSA、贴图、语音、材质 props 等，但其 glTF 是基础 PBR 简化版，最终皮肤材质应走 DSH 的 `M_GirlLookdevSkin` / 完整 MI 参数）。
- 战斗参数报告：`G:\cbjq_recon\work\combat_config_probe\REPORT.md`，原始 `SkillInfo` DataTable JSON 在同级 `sample3`（**6,787 行 RowMap**）、`BulletInfo`（1,018 行）在 sample4。
- 本地配置与小游戏/资源报告：`G:\cbjq_recon\work\local_configs_probe\REPORT.md`。
- 本地服务端调查报告：`G:\cbjq_recon\work\local_server_review\REPORT.md`（109 个 CallGSApi、背包/任务/抽卡/结算参考，SourceLink commit `e2943c980a5e41f607f397f725e244be1a881250`）。

---

## 2. 【最重要】DSH 已经做好、可直接整套复用的安卡 UE 资产

### 2.1 自包含目录（直接复制，不重新导模型）

**源目录：**
`G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001`

实测统计：
- **282 个 `.uasset`，共 334.47 MB**。
- 二进制字符串扫描：除 `/Game/Maps` 外，**没有指向 `/Game/Girl001` 以外的 `/Game/` 外部包引用**。复制到任何 UE 5.9 工程的 `/Game/Girl001` 下路径完全不变（建议复制后在 UE AssetRegistry 再确认一次依赖全部解析）。

包含的关键资产（脚本里验证过的精确路径）：
- 身体库网格：
  `/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary`
  （对应 `_Skeleton`，及大量已导好的身体 AnimSequence，同目录前缀 `Girl001AnimLibrary...`）。
- 示例待机动作：
  `.../Girl001AnimLibrarygirl001_ui_sayhello01`
  以及 `base_idle01`、`base_run_loop`、`aim_stand`、`shoot_stand`、翻滚/换弹/技能等。
- **安卡脸网格 + 独立 44 骨 Skeleton**：
  - `/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade`
  - `/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade_Skeleton`
- **19 条已验证的原生 face44 动画**：
  `/Game/Girl001/Upgrade/Face/Animations/FA_*`（含 `FA_show_idle01`，每条 44 轨、之前验证 19/19 骨骼有变化）。
- 皮肤材质与槽位 MI：
  - `M_GirlLookdevSkin`：`/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevSkin`（Preintegrated Skin，SSS 0.32，专用 skin_rm 1024² 粗糙度贴图 + 微法线）。
  - 身体 8 槽名（顺序固定，见 `ue_add_girl_showcase.py`）：
    `['girl001_body02_inst','girl001_part01_inst_2','girl001_body01_inst','girl001_body00_inst','girl001_part01_inst','girl001_hair01_inst','girl001_hair01_inst_2','girl001_hair01_shadow_inst']`
    对应材质：`/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_<slot>`。
  - 脸 4 槽名（顺序固定）：
    `['girl001_face01_inst_2','girl001_eye01_inst','girl001_eye01_shadow_inst','girl001_face01_inst']`
    对应材质：`/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_<slot>`。

DSH 原文提醒（在 session-45aa3fcc 的 turns 第527行、summary 第599/1482行）：
> “AREA01 里已经有 Girl001 展示演员、材质绑定和 face44 面部动画，缺的是把她接成玩家并跑状态机，不必重新导入或解包。”

### 2.2 DSH 的脸跟头部精确接法（照抄思路，别再手算每帧世界旋转）

参考脚本：`G:\cbjq_recon\work\ue_area01\Area01\Tools\ue_add_girl_showcase.py`

- **身体用普通 `SkeletalMeshActor`，脸用普通 `SkeletalMeshActor`**（不是带胶囊中心偏移问题的自定义 ACharacter Mesh 去硬拼展示），身体放地面。
- **朝向**：设身体 yaw = 相机/玩家 yaw + 180 即面向玩家（安卡模型默认在 yaw0 时朝向 +Y/背对 -Y 侧观察者的坑 DSH 已处理）。
- 动画播放：
  - `set_animation_mode(ANIMATION_SINGLE_NODE)`、`set_play_rate(1.0)`、`set_animation(anim)`、`set_position(...)`、`play(True)`；
  - 同时写 `animation_data` 的 `anim_to_play / saved_looping / saved_playing / saved_position / saved_play_rate` 并 save，保证编辑器/重载不丢动作。
- **头部绑定（关键）**：
  ```python
  face.attach_to_actor(body, 'Bip001-Head',
      unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE,
      unreal.AttachmentRule.KEEP_RELATIVE, False)
  face.set_actor_relative_location(unreal.Vector(0, 0, 0), False, False)
  face.set_actor_relative_rotation(unreal.Rotator(0, 0, 0), False, False)
  face.set_actor_relative_scale3d(unreal.Vector(1, 1, 1))
  REST_Q_CONJ = unreal.Quat(x=0.530714775365583, y=-0.46710620082509924,
                            z=0.4662691934821965, w=-0.5317392815740274)
  face.root_component.set_editor_property('relative_rotation', REST_Q_CONJ.rotator())
  ```
  注意：`REST_Q_CONJ` 是 **girl001 的 `Girl001AnimLibrary` 参考姿势 Head 四元数的共轭**。给 girl002/007 用时不能盲抄这个数，要从各自参考姿势 Head 四元数算共轭。

### 2.3 为什么 DSH 脸能导、我们后导的脸 bounds=0（根因已完全查明）

- **DSH 脸源文件**（UModel 导出的 `.gltf`）：
  `G:\cbjq_recon\umodel_test\mesh_girl001_face01\Game\Characters\Girl\girl001\girl001_face01_skm.gltf`
  已实测 4 个 primitive 的 **`targets` 数量全为 0（无 morph targets）**。
- **我们新写的 C# CharacterExporter 导的脸 GLB**：每个 primitive 带了 **23 个 morph targets**，且 POSITION 是 **glTF sparse 稀疏 accessor（没有 `bufferView`）**；UE 5.9 的 Interchange glTF 导入器导入这种 GLB 后生成的 SkeletalMesh **`bounds.box_extent = [0,0,0]`（连全新隔离导入也一样）**，导致脸完全不可见（视角里只剩头发黑腔）。
- 所以我们项目中 `Operators/<girl>/Meshes/*_Face`（girl001/002/007）和 `/Game/CBJQ/Generated/_FaceDiag`、`_ProbeImport`（若未清）里的这些 face mesh **都是坏的 0-bounds 资产，禁止使用**。安卡脸直接用 DSH 现成的 `Girl001FaceUpgrade`。

### 2.4 girl002 / girl007 以后怎么导脸（走 DSH 的已验证管线）

参考脚本：`G:\cbjq_recon\work\ue_area01\Area01\Tools\ue_import_face_anims.py`

- 模型：用 **UModel 导 `.gltf`**（UModel 出的没有 sparse morph targets），不要用 CUE4Parse 带 morph target 的 GLB。备选才用修改 `CharacterExporter` 关闭 `exportMorphTargets` 再导，且必须 **导入后立即断言 bounds >5cm**。
- 动画：用 UModel `.psa` + `AnimSequenceFactory(target_skeleton=face_skel)` + `seq.controller` 写轨道（参考 `ue_import_face_anims.py` 第75–116行）：
  - `FrameRate(30,1)`，`set_number_of_frames(round(nf*30/rate))`；
  - 每个骨骼 `add_bone_curve` + `set_bone_track_keys`；
  - **Y 轴取负修正**：位置 `(x, -y, z)`、四元数 `(x, -y, z, w)`（这是独立 44 骨 face 骨架的坐标约定）。

---

## 3. 这轮新做、已经验证通过、应该保留的成果（DSH 没做）

### 3.1 便携 MSVC 工具链与 UE C++ 编译/测试已打通

因为机器最初没有 MSVC（VS 安装器多次卡 UAC 或卡在 x86 VC_redist 老 MSI 源缺失），我们从微软官方 vsman 直接提取包，做成**无需注册表、不污染系统的便携 AutoSDK**：

- 便携工具链位置：`G:\CBJQ_UE5\Toolchains\AutoSDK`
  - MSVC 14.44.35207（cl 文件版本 14.44.35230），Windows SDK `10.0.26100.0`。
  - UBT 识别原理：给子进程环境变量 `UE_SDKS_ROOT` 指向该 AutoSDK 根，UBT 会自动寻找 `HostWin64/Win64/VS2022/...` 和 `Windows Kits`。
- 复现脚本：`G:\CBJQ_UE5\Pipeline\setup_portable_autosdk.py`（已实跑通过，幂等），辅助 `fix_msvc_enu_res.py`。
- **构建脚本（直接用这两个，已多次成功）**：
  - 包装 Build.bat：`G:\CBJQ_UE5\Toolchains\run_ue_build_with_autosdk.ps1`
  - 一键编译 + 跑自动化测试：`G:\CBJQ_UE5\Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 16`
    - 要求测试前没有运行中的 `UnrealEditor`（脚本会检查防止撞工程）。
    - 权威测试报告读 `G:\CBJQ_UE5\Evidence\automation\index.json`。
    - 最近一次实跑：`CPP build and automation checks succeeded.`，**16 succeeded / 0 failed**。
- 不要再运行 VS BuildTools 安装器（卡死/UAC/Redist 问题）。卡死的旧 VS 安装残留进程已清理（最后一次管理员检查 remaining=0）。

### 3.2 三人轮换与技能规则 C++（已编译、16 项自动化测试通过、PIE 数值验证通过）

位置：`G:\CBJQ_UE5\CBJQ\Source\CBJQ\`
核心文件：`CBJQTypes.h/.cpp`、`CBJQTeamCore.cpp`、`CBJQTeamSubsystem.h/.cpp`、`CBJQOperativeCharacter.h/.cpp`、`CBJQTests.cpp`、`CBJQPythonBridge.h/.cpp`、`CBJQ.Build.cs`。
配置 JSON：`CBJQ/Content/CBJQ/Config/three_operator_skills.json`，键位：`CBJQ/Config/DefaultInput.ini`。

已在 UE 自动化测试与 PIE 验证的行为：
- 3 个槽位隔离与切人保持各自 HP / 自身能量；
- 后台 CD 用绝对 `ReadyWorldTime` 计算，切人后继续流逝；
- 充能次数（安卡常规 3 充能）与按时间逐个恢复；
- `CastSuccess` 只有收到成功通知才起 CD，取消不计时；
- `MarkedRunning` **绝不把 CDTimes=100 当 100 秒 CD**，只有收到 `NotifyMarkedRunningFinished` 后才开始计时；
- 已发射技能/投射物归属快照不随切人变化；
- 负 SkillCost 是扣费，不会负负得正加能量；
- 后台键索引 `BackSkill1/2/3` 与槽位索引分开（测试 `KeyIndexIsDistinctFromSlotIndex`）。

**Python 可调用的桥接口**（`unreal.CBJQPythonBridge`）：
- `get_team_subsystem(world)`
- `spawn_mesh_actor(world, skm, location)`
- `spawn_prop_actor(world, sm, location)`
- `spawn_camera_actor(world, location, rotation)`
- `spawn_scene_capture(world, render_target_2d, location, rotation)`（返回 `ASceneCapture2D*`，已设 TextureTarget、`SCS_FinalColorLDR`、FOV38、不自动每帧抓）

`UCBJQTeamSubsystem` Python 可调方法（已加 UFUNCTION）：
- `initialize_default_team()`、`spawn_and_bind_slot_actors(actor_class)`（Python 传入 `unreal.load_class(None,'/Script/CBJQ.CBJQOperativeCharacter')` 已可用）、`get_active_slot()`、`switch_to_slot_by_index(slot_index)`（返回 bool）；
- 测试辅助（明确标注 Sandbox/Dev）：`debug_grant_resources(normal_delta, burst_delta)`、`debug_get_resource(slot, kind_str)`、`debug_cast_skill(slot, 'Normal'|'Burst', level)`。

**PIE 实测通过的规则数值**：
- 槽 0 NormalEnergy 50 → 46（安卡常规技 `1001101` 扣 4）；
- 团队共享 CharacterEnergy 100 → 0（爆发 `1001301` 扣 100）；
- 再次注入 100 后立刻再放爆发：返回 `Success=0; Marked=1`（被 `MarkedRunning` 拒绝）；
- 切人 1→2→0 后槽 0 NormalEnergy 仍保持 46；`SwitchToSlotByIndex` 切 1/2/0 与 Possess 控制权转移全部通过。

### 3.3 三名首切片成员与精确技能/武器（可省掉重新查表）

默认 3 人：**槽0 `girl001`（安卡）、槽1 `girl002`、槽2 `girl007`**。
队友筛选报告：`G:\CBJQ_UE5\Generated\team_selection\candidate_ranking.md`（girl002 86 分第1、girl007 85.58 分第2；girl009/019 是空号）。综合规格 JSON：同目录 `default_three_operator_spec.json`（注意其中的中文 `name` 字段尾部可能带 `\t0` 分隔符，需 strip）。

已从 `item/card/skill.txt` 与 `SkillInfo` 双核对：
| 角色 | E 常规（SlotSkill） | Q 爆发（SupperSkill） | 支援候选（原 PC 键为 None，别乱绑） |
|---|---|---|---|
| girl001 | `1001101` 轮回剃刀：耗 NormalEnergy 4→3（按等级），3充能，CD 4→3，`CastSuccess` | `1001301` 月夜观众生：耗团队 CharacterEnergy -100，`MarkedRunning`，bCanMove=false | `1001401`：NormalEnergy -25，CD25，`Begin` |
| girl002 | `1002201` 渡鸦指令：NormalEnergy -30，CD25，`Begin`（首级已核，数组看JSON） | `1002301` 于九夜狂风倒悬：CharacterEnergy -60，`MarkedRunning` | `1002401` 永恒之枪：NormalEnergy -35，`Begin` |
| girl007 | `1007201` 防御心理：NormalEnergy -20，`CastSuccess` | `1007301` 整齐又空虚的白昼：CharacterEnergy -80，`MarkedRunning` | `1007401` 黑暗蔓延：NormalEnergy -30，CDType 原表 `End`（当前代码 Unknown 拒绝盲放，需后续查 `End` 语义） |

- `CharacterEnergy` 与 `CharacterEnergyMax` 的资产 `AttachType = Team`（上限100、初始0）已证；`Health / FightPower / NormalEnergy` 的 AttachType 在资产里未序列化（null，别声称读到了 C++ 默认），当前代码里默认可配置为 Self 并标 `assumed_self`。
- 键位与槽位（已核 `DefaultInput.ini` 和 Lua）：
  - `1 / 2 / 3` = `Switch_F / Switch_B / Switch_C` = 切换 1/2/3 号位队友（内部槽索引 0/1/2，不是 `Member1` UI 变量）；
  - `Z / X / C` = `BackSkill1/2/3` → 后台技能 `UseBackSkill(0/1/2, ...)`；
  - `Alt+1/2/3` = 后台快捷大招；支援技 `SupportSkillL/R` 的 PC 键确实是 `None`、`bAllowKeyboard=false`（手柄 LB/RB）；QTE 走 `QTESwitchPlayerCharacter`，不是长按 Q/E。
  - 通用战斗键：`LMB`射击、`RMB`瞄准、**`Space` 闪避、`LeftCtrl` 跳跃**、`LeftShift` 冲刺、`R` 换弹、**`E` 常规技、`Q` 爆发**（E=`TxtKeySkill1→Skill2`，Q=`TxtKeySkill2→Skill3→SupperSkill`）、`T` 掩体交互（`BunkerInteract`）、`F` 场景交互、`G` 地图、`H` 隐藏 UI（不是受击键！）、`Esc` 暂停。

### 3.4 武器与身体资产（我们用 CharacterExporter 导的部分中可用的）

- **默认武器映射已查表验证**（card `DefaultWeaponGPDL` 四元组 join `weapon.txt`，再用 `BP_Wp...` 蓝图 CookedPropertyList 验证网格）：
  - girl001 → 武器外观 `41300` → 网格 `Game/Content/Characters/Weapon/wp04a_001a/wp04a_a001a_sm`，材质 `.../wp04a_a001a_inst`；
  - girl002 和 girl007 基础默认 → 都是 `11300` → 网格 `Game/Content/Characters/Weapon/wp01a_001a/wp01a_a001a_sm`，材质 `.../wp01a_a001a_inst`。
  - `Characters/Weapon` 的枪本体是 **`_sm` StaticMesh（不是 `_skm` SkeletalMesh）**，这是资产形态，不是缺枪。
- 已导入到 `/Game/CBJQ/Operators/` 下的 **身体 SkeletalMesh 是可用的**：身体动作已用 FBX 往返导入并绑定到各自正片 Skeleton（girl001 13条、girl002 16条、girl007 15条），身体材质槽已绑定无 None（详见导入报告 `Evidence/team3_import/report.json` `ok=true`）。**只有其中的 `*_Face` 脸网格是 0-bounds 坏的**。安卡身体可以直接换用 DSH 的 `Girl001AnimLibrary`（含完整 111 条动作和 `MI_UpgradePBR`）；girl002/007 身体可继续用我们导好的 `/Game/CBJQ/Operators/<girl>/Meshes/*_Body`。
- 材质参数完整导出工具（很有价值）：
  - 源码/可执行：`G:\CBJQ_UE5\Tools\MaterialPipeline\publish\MaterialPipeline.exe`
  - 输出：`Generated/materials`（安卡组 312 个 MI 全参数）、`Generated/materials_team3`（59 个 MI）、`Generated/materials_weapons`（2 个武器 MI）；
  - 引用贴图 PNG 解码工具：`G:\CBJQ_UE5\Tools\TextureExporter`（56 个贴图 56/56 导出成功，映射在 `Generated/material_textures/textures_map.json`）。
  - 注意参数映射：原皮肤/服装 `resolved.textures` 里 **`Ramp` 就是 Ramp_skin / Ramp_equip 贴图**，映射到母材质的 `Ramp_skin` 合理；`LightingCurves` 指向 `Light_Curve` 特殊曲线图，`IDMap` 不是 RoughnessMap 不要乱接。

### 3.5 和谐基线结果（已实跑 21 项单测通过）

- 解析脚本：`G:\CBJQ_UE5\Pipeline\harmonize_baseline.py`（测试同目录 `test_harmonize_baseline.py`，21/21 通过）。
- 输出：`G:\CBJQ_UE5\Generated\baseline\`（`baseline_config.json`、`resolved_paths_baseline.jsonl`、`baseline_3d_policy.json`、`mods_exclusion_check.json`、`skin_part_harmony_team3_decision.json`）。
- 关键结论：
  - `amend_3D` 表没有 `18ban_path`，`IsFix3DPath` 只返回布尔值；3D 和谐主体走部件/开关参数。
  - 查到真正的部件替换表 `Blueprints/Character/CharacterSkinPartTemplate`（29 行），只影响 **9 套其他特定皮肤**；**girl001 / girl002 / girl007 的基础皮肤匹配 0 行**，因此这三人的基础模型/材质在和谐 `AllAges` 基线下**不需要换 SKM 或基础材质**。
  - 反和谐 `mods` 包正好 10 个，全部排除。

### 3.6 A 卡真跑 DLSS：OpenSR 已实测跑通，UE 插件已编译加载

1. **OpenSR 独立运行验证（已完成，100% 真实在本机 GPU 跑通）**
   - 上游官方包 `OpenNeuralRendering/OpenSR` **v0.1.4** 已下载校验 SHA256 并解压：
     `G:\CBJQ_UE5\ReferenceCache\opensr\upstream_v0.1.4\extracted`（`OpenSrRuntime.dll` + `opensr/` SPIR-V 资源目录）。
   - 本机用 MinGW g++（加 `-static`）写的离屏 D3D12 测试台：
     源码 `G:\CBJQ_UE5\Tools\OpenSRProbe\probe.cpp`，可执行 `opensr_probe.exe`，一键脚本 `run_probe.ps1`。
   - 报告：`G:\CBJQ_UE5\Evidence\opensr\report.json`（`ok=true`）。
   - 实测：
     - 读取本机游戏目录 `nvngx_dlss.dll` **310.8.0.0** 中的权重成功（`Check` 通过；运行时提示 "other build of 310.9.16" 但 K/L/M 全部正常推理运行）。
     - K / L / M 三档在 **1280×720→1920×1080** 与 1080p 输入下均通过：32 帧积累 + 1 帧 reset 全 rc=0、无设备丢失、无 NaN、图像清晰。
     - **K 档 1280×720→1080p P50 = 0.856 ms（P95 0.869）**，热缓存 Create 约 59 ms（冷缓存首次编译约 4.8 秒）；L 档同输入 P50 3.01 ms；M 档 2.18 ms。
     - 边界：本次独立测试 motion=0；游戏内真实运动向量、深度符号、jitter、pre-exposure 和头发半透明还没在 UE 内验收。
2. **UE 自研超分插件 `CBJQUpscale`（源码已实现、编译链接通过、运行库已加载）**
   - 位置：`G:\CBJQ_UE5\CBJQ\Plugins\CBJQUpscale`
   - 接入方式：正式第三方时域超分入口 `FSceneViewExtensionBase + ITemporalUpscaler + FLegacyScreenPercentageDriver`（真正在 TAA/TSR 阶段接管低分辨率输入→高分辨率输出，而非全分辨率后处理冒充）。
   - RDG 用 `Compute | NeverParallel | NeverMerge`（不用 SkipRenderPass，因其只对 Raster 合法），`Evaluate` 录进同一 UE D3D12 command list，调用后紧邻 `RHIFinishExternalComputeWork` 恢复引擎 RootSignature/Descriptor Heaps。
   - `CBJQ/Binaries/ThirdParty/OpenSR/Win64/` 下已经放好 `OpenSrRuntime.dll` 和 `opensr/`。在编辑器日志里已确认 **`Loaded OpenSR runtime ... version macro 0.1.4`**。
   - 默认关闭（`bEnableOpenSR=false`），CVar：`r.CBJQ.OpenSR.Enabled`、`r.CBJQ.OpenSR.Preset`、`r.CBJQ.OpenSR.ScreenPercentage`、`r.CBJQ.OpenSR.MvScaleX/Y`、`r.CBJQ.OpenSR.MvFlipX/Y`、`r.CBJQ.OpenSR.Reset` 等。
   - **下一步实机开启时先单独验证渲染序列与头发鬼影**，确认不影响游戏基础帧再调参数。
   - 许可：OpenSR 普通第三方适用 **GPL-3.0-or-later**（`MIT-PERMISSION.md` 只授予三个指定人）；NVIDIA 权重 DLL 不随包分发，本地个人开发可，未来对外商业发行需换 FSR/自有后端。

LMxxf 的 DLSS5 Neural Rendering（质感/皮肤网络，非超分）后续实验保留参考：它 C ABI 干净但非时域、不吃 depth/MV，需要 D3D12→HIP→D3D12 三段提交与 2–3 帧 in-flight；本机 `amdhip64_7.dll` 具备，但本机 `nvngx_dlssnr.dll` 为 310.8.0.0，而 Small 模型按 310.9.16 提权重，未核对前不要直接上主线。

---

## 4. 当前哪些状态是“乱的/半成品”，接手不要误以为已完成

1. **`Operators` 下的脸网格全部 0-bounds 坏**（girl001/2/7），不要再调角度去救它们，直接换 DSH `Girl001FaceUpgrade`（安卡）或 UModel 重导 girl002/007 的脸。
2. **旧的 PIE 视觉脚本很乱，不要继续在上面叠补丁**：
   - `Pipeline/ue/pie_team3_visual_verify.py` 已被多轮局部替换搞乱，弃用；
   - 新写的 `Pipeline/ue/pie_team3_scene_capture_verify.py` 状态机和数值断言是好的（SceneCapture2D + `primitive_render_mode = PRM_UseShowOnlyList` + `show_only_actors` 白名单，**彻底排除了编辑器预览相机模型灯泡**），脚本能 `pieExit=0` 跑通切人/扣能/技能断言和骨骼位移验证（`frontDots=[1,1,1]`），但它当前的取景和脸同步是在救坏脸，**建议新对话基于 DSH 的展示 Rig（body SkeletalMeshActor + face attach）另写干净的展示脚本**，可参考新脚本里 `queue_shot` 的 ShowOnly 白名单逻辑。
3. **曾遇到“PIE 里骨骼一开始完全不动”**：原因是 `play_animation` 在 PIE world 刚出现、`BeginPlay`/AnimInstance 未完全初始化时调用太早。**进入 PIE 后预热 ≥0.4 秒再调 `play_animation` / `set_play_rate(1.0)` 就会正常动**，并开启 `visibility_based_anim_tick_option` 或让相机朝向目标，同时记录 `is_playing()` 和骨骼角度/位置变化断言。
4. **截图经验**：
   - 用普通 `HighResShot` 会拍到角色 Camera 组件的编辑器预览网格 `MatineeCam_SM`（一个大灰球+小提手），以及它是 `CameraProxyMeshComponent` 时不一定被 `Actor.get_components_by_class` 直接找到；用 SceneCapture 时**最可靠的办法就是 `PRM_UseShowOnlyList` 白名单只放角色/武器/灯/大气/PP/地板**，预览球就进不来。
   - `RenderingLibrary.export_render_target(world, rt, dir, name)` 会按 `name` 原样落盘**不加扩展名**（无扩展名文件内容也是有效 PNG）；要生成 `.png` 文件名时 `name` 里自己带上 `.png`（或用 `HighResShot 1280x720` 并在完成后检查 `Saved/Screenshots/WindowsEditor` 新文件）。用 PIL 验色时确认 `meanChroma > 0.02` 防止全灰 Default Material。
5. **材质灰图根因已解决**：之前 `LogMaterial` 报 `missing usage flag SkeletalMesh! Default Material will be used in game.` 把所有人物变成灰 Default Material，母材质补了 `used_with_skeletal_mesh=True` 后日志中该 warning 为 0，颜色恢复正常。
6. **C 盘空间曾掉到 11.65 GiB**：主要是 VS 安装下载临时文件与旧的 DSH Temp 快照（其中快照删不掉是对象硬链接/只读属性 AccessDenied），后来删 WSL crash dump 释放了约 **3.09 GiB**（C 可用约 14.7 GiB），原 VS 临时下载在后台安装进程退出后不要再去手动删系统目录。G 盘清理了用户同意删除的 Qwen4-35B 三个权重文件（释放 **21.78 GiB**），G 盘目前可用约 **78 GiB**，新工程完全放得下。
7. Git 只有初始提交 `de541e9`，后续源码、Portable 脚本、新 PIE 脚本都未提交——**动手复制大资产前先做一次 Git 提交快照**（只提交代码/配置/脚本，别把 `Generated`、已下载 zip 或大二进制提交进去）。

---

## 5. 下一步建议执行顺序（按这个做，避免再返工）

### 第 1 步：提交快照 + 把 DSH 的安卡自包含资产搬进新工程
1. 确认没有 UnrealEditor 进程运行；在 `G:\CBJQ_UE5` 里提交当前代码/脚本快照（可用 `git add Pipeline CBJQ/Source CBJQ/Plugins CBJQ/Config CBJQ/CBJQ.uproject Tools` 等选择性添加源码，检查不包含大二进制或 Generated）。
2. 把 `G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001` **整个目录**复制到：
   `G:\CBJQ_UE5\CBJQ\Content\Girl001`（虚拟包路径仍是 `/Game/Girl001/...`，与新项目 `/Game/CBJQ/...` 完全不冲突；**不修改原 DSH 目录**）。
3. 写一个干净的 UE 验证脚本（直接通过 `Pipeline/run_ue.ps1 -PythonScript <脚本> -ReportName <报告>.json` 运行，不需要删 C++ Modules）验证：
   - `Girl001AnimLibrary`、`Girl001FaceUpgrade`、`Girl001FaceUpgrade_Skeleton`、`FA_show_idle01`、`M_GirlLookdevSkin`、8 个 `MI_UpgradePBR_*` 和 4 个 `MI_UpgradeFace_*` 全部加载成功；
   - **脸 `get_bounds().box_extent` 非零**（约几厘米到十几厘米量级，绝不是0）；
   - 19 条 `FA_*` 的 `skeleton` 都指向 `Girl001FaceUpgrade_Skeleton`，`play_length>0`；
   - 用 `unreal.AssetRegistryHelpers.get_asset_registry()` 查询已加载 `/Game/Girl001` 资产的依赖，确认没有缺失的外部 `/Game` 包（如果有，按报告从旧工程补齐到相同 `/Game` 路径）。

### 第 2 步：先用 DSH 原版方案出一张“安卡正脸特写 + 三人正脸阵容”基准图
- 不要再用我们那个 0-bounds 脸。
- 按 `ue_add_girl_showcase.py` 的精确逻辑生成展示演员：身体 `SkeletalMeshActor`（`Girl001AnimLibrary`）+ 8 槽 `MI_UpgradePBR_*` + 脸 `SkeletalMeshActor`（`Girl001FaceUpgrade`）+ 4 槽 `MI_UpgradeFace_*`，脸 `attach_to_actor(body,'Bip001-Head')` + 相对位置0 + `REST_Q_CONJ`，身体/脸分别播已核动作（先 `ui_sayhello01`/`base_idle01` 配 `FA_show_idle01` 对齐原验证效果）。
- 用 **SceneCapture + ShowOnly 白名单** 渲染导出 PNG（或普通 HighResShot 并检查无 MatineeCam 预览球），然后**真的用 read 看图确认脸的皮肤、眼睛、头发与参考角度正常**，不要只看 `ok:true`。

### 第 3 步：把三人视觉 Rig 接到已经通过测试的 `UCBJQTeamSubsystem`
- 推荐每个槽的视觉 Rig = **一个主身体 Actor（平时可用 `ACBJQOperativeCharacter` 但把它的 Mesh 隐藏只当移动/碰撞逻辑载体，或者直接用身体 `SkeletalMeshActor` 由控制脚本同步位置） + 对应脸 Actor 原生 attach 到其 `Bip001-Head`**。优先简单稳定：切人时由 `TeamSubsystem` 决定激活槽和状态，展示脚本根据 `active_slot` 控制三具身体 Rig 的位置与控制权。
- girl002/007 的脸单独补：
  - 用 **UModel `.gltf`（确认 targets=0）** 导脸网格、UModel `.psa` 用 `ue_import_face_anims.py` 的 Y 取负逻辑导几条基础面部动作；
  - 脸部材质复用 `M_GirlLookdevSkin` 或我们导出的对应 `MI` 参数，眼睛用已导的眼贴图，眼部阴影层用半透明材质（参考 `M_GirlLookdevEyeShadow` / `MI_UpgradeFace_girl001_eye01_shadow_inst`）；
  - 各自从参考姿势 Head 计算自己的 `REST_Q_CONJ`（不要硬套 girl001 的常数）。
- 验收：三人都显示真实五官/眼睛、贴地、朝向一致，1/2/3 切人后激活脸/身体跟随切换，切走再切回状态保持；原有 16 项 C++ Automation 测试仍全过。

### 第 4 步：再接战斗与技能时间轴，最后开 OpenSR 实机验收
- 先把 E/Q 常规与爆发技能的 Montage（用真实 `SkillInfo` 里的 montage 路径映射到对应动作）、CD、能量/充能跑起来，补查 `Trap.LifeTime`（爆发领域持续时间）、真实 FireSpeed/ReloadTime 和闪避无敌帧（标记来源，不猜）。
- 再打开 `r.CBJQ.OpenSR.Enabled 1`，用同一段固定序列对 TSR 与 OpenSR K 档截图/录制对比，测 `OsrInfo` 的 `gpu_ms`、运动向量方向（必要时调 `MvFlipX/Y`）和头发/透明特效鬼影。OpenSR 默认关闭保底 TSR。

---

## 6. 一句话交接提示词（可以直接粘贴到新对话第一句）

> 读 `G:\CBJQ_UE5\HANDOFF_NEXT_SESSION.md` 和 `C:\Users\曹力文\.opencode\plan\2026-12-24-cbjq-ue5-master-plan.md` 接着做 UE5 尘白重建。注意不要再重复导出安卡：先把 DSH 现成的 `G:\cbjq_recon\work\ue_area01\Area01\Content\Girl001` 整套自包含资产复制到新工程 `/Game/Girl001`，验证脸非零 bounds 后按 DSH `ue_add_girl_showcase.py` 的 attach+REST_Q_CONJ 做出正脸基准图，再接我们已经编译测试通过的 C++ 三人轮换 `UCBJQTeamSubsystem`。`D:\cbjq` 和 `ue5_rebuild_resource_pack` 只读不要改。
