# 重要技术结论（DECISIONS）

> 只记影响后续决策的结论，每条标证据等级（Verified / Derived / Assumed / Unknown）和日期。

## 2026-12-31

- 长期美术方向定为半写实二次元（Stylized Realism）；基础画面不依赖神经渲染（用户决定）。
- 工作规则升级：自主连续工作、证据分级、允许必要自查/回归、验收 PASS/FAIL/SKIP/BLOCKED 分开、视觉任务总控实际看图、上下文分层 AGENTS/CURRENT/BACKLOG/DECISIONS（用户决定）。
- L_Main 大厅正面补光组：MainFillCool loc(360,260,180) intensity 1.9、MainFillWarm loc(380,-320,160) intensity 1.5（Verified：`Pipeline/ue/build_main_level.py` 与 `Evidence/m6/mainmenu/level_build.json` 2026-12-30 23:22:29）。
- 大厅默认加载材质预设为 SkinC/weak（Verified：`Evidence/m6/mainmenu/raw/lobby_default.log` 中 `lobby_mat ... source=SkinC/weak`）。
- 首轮补光实验结果（Verified，2026-12-31，`docs/screens/lookdev/round01/report.md`）：正面补光组 MainFillCool 1.9→0.95、MainFillWarm 1.5→0.75 运行时生效（日志回读一致，A/B 差异为 A/A2 噪声 2.5～4.9 倍），但只让角色区域平均亮度下降 1.7%～2.7%（暗色胸甲 −7.8%），无可见层次改善 → **保留 A（基线）**，B 不保留。
- 大厅默认面部待机动画 `girl001_dlg_rest_idle01` 为闭眼（Verified）；睁眼复查改用 `girl001_dlg_stand01`（Verified，2026-12-31，`docs/screens/lookdev/round01/report.md` 补充节）：A/B/A2 三张 exit=0，A vs B MAE 1.8556、A vs A2 0.3644，补光 0.95/0.75 matched=2；眼窝/眼睑层次 B 无可见改善 → 补光线关闭，**保留 A（基线）**。
- 大厅运行时画质开关（默认关闭、不改资产）：`-CBJQMainShotNoUI`、`-CBJQMainCamPreset=full|half|face`、`-CBJQMainFillScale=<f>`、`-CBJQMainFreezePose=<t>`、`-CBJQCharacterFreezePose=<t>`（Verified，提交 `25e3c00`）；`-CBJQMainFaceClip=<suffix>`（Verified，2026-12-31 补光收尾，仅覆盖脸部动画，默认空行为不变）。
- 注：face 机位相机由 FaceMesh bounds 自动计算；本轮 round01 与睁眼补测的 face 日志一致（loc 173.200,91.093,153.337，center −0.025,120.888,153.337，FOV 35）——报告初版 face 行曾误抄为 173.114/90.592/154.305，已按实际日志更正（Verified）。
- Round02 基线（Verified，2026-12-31，`Evidence/quality/2026-12-31-round02-contact/investigation.md`）：L_Main 无地面网格、无 SkyLight/点光/聚光/矩形光（运行时 `other_static_mesh=0`）；`MainBGPlane` 为约 600×1333cm 竖直 2D 背景板（`/Game/CBJQ/MainUI/M_MainBG` Surface/Opaque/Unlit）；`girl001/skin01101` 运行时 Body bounds `foot_z=7.44`（更正 round01 用 Center/Height 换算的 72.7 误读）。
- Round02 材质结论（Verified）：`/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke` 为 Surface/Translucent/Unlit，可用 `Color/Intensity/Opacity/Tex` 做世界空间半透明暗影；`M_CBJQ_VFX*` 为 Additive 不能压暗；`DefaultDeferredDecalMaterial` 需要受影表面（无地面）不可用。
- Round02 结果（Verified，2026-12-31，`docs/screens/lookdev/round02/report.md`）：运行时开关 `-CBJQMainContactShadow=<strength>`（默认 0；B=1→opacity 0.55，120×95cm 径向半透明平面 + 运行时 256 径向纹理）→ full A vs B MAE 0.7997、接触区平均亮度 −18.50，总控审图确认脚底接触感改善 → **保留 B 候选**；换 `girl002a/skin02202` 复查（full）A vs B MAE 0.8228、接触区 −18.08、定位正确 → PASS（该样本 `lobby_mat applied=0`，使用默认材质；girl001 为 `applied=3 SkinC/weak`）。
- 大厅运行时画质开关补充：`-CBJQMainContactShadow=<strength>`（Verified，提交 `b0ef912`）。Round02 起呼吸/摇摆也冻结在 `-CBJQMainFreezePose` 指定时间，half 自动机位数值与 round01 略有差异（Derived：round01 half center z=120.611 → round02 119.643，loc 374.368,55.678 → 374.455,56.179）。
- Round03 调查（Verified，2026-12-31，`Evidence/quality/2026-12-31-round03-outfit/investigation.md`）：`girl001/skin01101` 服装 = 织物 body01/body02（父 `M_Char_Outfit_Cloth`：Roughness 0.58、FuzzBoost 1.15、ClothWeight 0.45、weave 法线）+ 皮革 part01/part01_inst_2（父 `M_Char_Outfit_V2`：Roughness 0.52、leather grain 法线），**无金属服装槽**（Outfit V3 金属仅 girl002/girl007）；武器槽 `wp04a_a001a_inst` / `MI_wp04a_a001a_inst` 父 `M_CBJQ_Character`，Metallic 0.0（MetallicMap=黑图）、Roughness 0.55、Specular 1.0；大厅 SkinC/SkinD 只覆盖 face01/body00 皮肤槽。
- Round03 结果（Verified，2026-12-31，`docs/screens/lookdev/round03/report.md`）：运行时开关 `-CBJQMainOutfitWeaponMetallic=<0..1>`（默认 0；B=0.9，仅武器槽 MID Metallic 0.0→0.9，日志回读 after=0.900）→ full A vs B MAE 0.5467、武器 ROI 亮度 −15.75、服装控制区 +0.04；half A vs B MAE 0.7402、武器 ROI −17.96、服装控制区 −0.42；A vs A2 MAE 0.3372/0.3612；灯光/PPV/相机/材质/冻结日志 SHA1 三组一致 → 总控审图：武器由哑光卡其变为深炭黑金属、边缘高光保留，服装不变 → **保留 B 候选**（默认关闭；武器偏暗是否需反射捕获/降 roughness 待美术决定）。
- 大厅运行时画质开关补充：`-CBJQMainOutfitWeaponMetallic=<0..1>`（Verified，2026-12-31 Round03，默认 0 关闭）。
- Round03b 结果（Verified，2026-12-31，`docs/screens/lookdev/round03b/report.md`）：运行时开关 `-CBJQMainOutfitLeatherRoughness=<0..1>`（默认 0；B=0.38，两皮革槽 `MI_UpgradePBR_girl001_part01_inst` / `_part01_inst_2` 仅 Roughness 0.520→0.380，回读一致 applied=2）→ full A vs B MAE 0.3568（A vs A2 0.3372）、half 0.3597（A vs A2 0.3887）；|gray|≥25 强差异框为空（47px/19px）；噪声门控 24px 块定位到髋侧挂包（full 框 [776,416,880,544]、half [1040,584,1144,760]），ROI 亮度 −0.52/−0.82，织物控制区 +0.03/−0.06 → 总控审图：正常距离几乎无感，2× 仅挂包略暗/高光略收紧，无塑料感 → **弱正向，不保留为最终候选**，追加 0.20 单变量对照。
- 大厅运行时画质开关补充：`-CBJQMainOutfitLeatherRoughness=<0..1>`（Verified，2026-12-31 Round03b，默认 0 关闭；MID 数组 `OutfitLeatherMIDs` 防 GC）。
- Round03b-2 结果（Verified，2026-12-31，`docs/screens/lookdev/round03b/report.md` 补充节）：同开关 `-CBJQMainOutfitLeatherRoughness=0.2`（两皮革槽 Roughness 0.520→0.200，回读一致 applied=2）→ full A vs B MAE 0.3542（A vs A2 0.2986）、half 0.3602（A vs A2 0.3882）；强差异框仍为空；皮革 ROI Δluma +0.55/+0.46（0.38 为 −0.52/−0.82，方向翻转），ROI MAE 1.524/1.698（噪声 0.478/0.701，约 1.45× 0.38）；织物控制区不变；无过曝截断；总控审图正常距离仍几乎无差别 → 皮革方向连续两轮无明确可见收益，**停止，不保留候选**（开关默认关闭保留）。
- 脚本参数化（Verified，本轮）：`make_lookdev_round03b_board.py` 增 `--out-dir/--b-roughness`、`check_lookdev_round03b_logs.py` 增 `--out-dir/--roughness`，默认 0.38 行为不变；`run_lookdev_round03b.ps1` 未改（复用 `-OutDir/-LeatherRoughness`）。
