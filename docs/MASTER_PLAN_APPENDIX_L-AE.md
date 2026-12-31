# Master Plan 附录 L–AE（2026-12-28 → 2026-12-31）

> 从本地 `C:\Users\曹力文\.opencode\plan\2026-12-24-cbjq-ue5-master-plan.md` 原样摘录附录 L 到 AE（源文件第 475–746 行，共 272 行）。正文未改动；仅保留源文件里的原有标题（包括重复的「附录 R」标题）。
> 最新状态以 `HANDOFF_NEXT_SESSION.md` 顶部与 `Evidence/m6/README.md` 为准。

## 附录 L：2026-12-28 三槽时装变体接入（任务一，HEAD e476b61 之后）

- **盘点**（`Evidence/m6/character_skins/gap.md`）：24 skin = 3 base + 21 变体；skin id ↔ 变体目录按 cardskin 顺序 + resource.json fashionNN 推断（无显式映射表）。所有变体为独立 body 骨架（157–334 骨），face01 除 girl001b(48)/girl001b_02(48/50) 外 44 骨，无武器 skm（沿用 base）。7 个不全变体（girl001_03、girl002_02/03/04、girl002a_04、girl002b_03、girl007a_04）的 `fight_base_idle0N.psa` 仅 1 骨 RootBone，无整身战斗动画。
- **导入**：`Pipeline/ue/import_character_skins.py`（`CBJQ_SKINS_FILTER` 局部重跑并合并报告；回滚 `Pipeline/ue/rollback_character_skins.py`）→ `/Game/CBJQ/Characters/<girl>/Skins/<variant>/{Meshes,Textures,Materials,Anims}`；21/21 ok、errors 0（全量 4 分 10 秒）；245 MI（母材质同三槽口径：Skin_V2/Hair_V2/Eye_V3/Outfit_Cloth|V2|Metal，shadow 槽以 base 同名 MI 为父）、305 贴图（仅 girl* 前缀，_d sRGB/_n normal/_a,_r masks）、body 6 片+face a_stand01/gacha_show0N/dlg_*（变体自有 Skeleton；PSA 沿用 30fps+塌陷 hair 跳过）。
- **运行时**：`CBJQ/Source/CBJQ/CBJQCharacterSkin.{h,cpp}`（21 条表）+ `CBJQOperativeCharacter.cpp`/`.h`：`r.CBJQ.Skin`（默认 0）/`-CBJQSkin=<0|base|索引1..N|skin id|变体名>`，无效/跨角色/越界 → 警告一次回退 base；`ApplyOperativeVisuals` 覆盖 Body/Face/BodyAnim/FaceAnim/MatDir/前缀（武器与 HeadConj 沿用 base），`UpdateCharacterLife` 每帧比对变化即重装并清 crossfade；缺片回退 body：变体 base_idle01→base，face：变体 a_stand01/stand01→base。新增 `-CBJQPresetBody` 全身机位；`run_character_life_shots.ps1` 增 `-Skin`/`-Body`。
- **展示**（`Evidence/m6/character_skins/`）：`Pipeline/run_skin_shots.ps1 -IncludeBase` 72 张 1600×900 HQ No-NR 全 ok；`Pipeline/build_skin_boards.py` → `girl001/002/007_skins_board.jpg`（每行一个 skin：Realistic 近景/Original 近景/Realistic 全身）与 `skins_all_girls.jpg` 总览。
- **回归**：C++ 28/28（+SkinResolve/SkinFallback）；gate `area01_skins` ok=True：cook 25.17s（8673/0）、standalone 74.12s logical 601.85s kills 77 waves 76 boss true+true shots 4039 hits 655 visual 3 audio 4211 hudPaint 6619 vfx 24234、audit 1493/1458/1660/43525/523/fallback 0；manifest 101,777 B/191 tracked。详见 `Evidence/m6/README.md` 第 26 节。

## 附录 M：2026-12-28 接入第 4 槽「卜卜」girl020（任务二）

- **盘点**（`Evidence/m6/character_girl020/gap.md`）：girl020 base = body 223 骨 + face 44 骨（`Bone_face020`/`Eye_uppereyelid*`/`Eye_lowereyelid*`/`EyeJoint_L/R` 等新命名）；16 贴图 + 170 PSA；无武器 skm（沿用 girl001 wp04a）；recon 无 SkillInfo → 技能 Placeholder 1008201/1008301/1008401；表情取自 `girl020_01/AnimPart00/girl020_01_house_dialogue_*.psa`（44 骨可绑 base 脸骨架）；girl020 时装变体未接入。
- **导入**：`Pipeline/ue/import_girl020.py`（回滚 `Pipeline/ue/rollback_girl020.py`）→ `Operators/girl020/Meshes/girl020_{Body,Face}`、`Textures` 16、`Characters/girl020/Derived` 7（`Pipeline/make_girl020_derived.py`，seed 2020/2202 同算法）、Body 6 + legacy aim_stand、Face 15（44/44 骨全命中）+ legacy a_stand01；`Pipeline/ue/character_girl020_materials.py` 12 MI `MI_girl020_*`（Skin_V2 / Outfit_Cloth / Hair_V2+shadow 继承 / Eye_V3+shadow 继承）；`Pipeline/make_girl020_hud.py` + `Pipeline/ue/import_girl020_ui.py` → `UI/T_Portrait_Girl020`（由近景裁剪）。
- **第 4 槽**：`CBJQTeamCore/CBJQTypes`（默认 4 槽、`-CBJQNoFourthSlot` 退回三槽、`Switch_D`→3）、`DefaultInput.ini` 键 4、`CBJQOperativeCharacter` `OnSwitchSlot3` + girl020 外观分支（HeadConj 同 girl001，武器沿用 girl001 wp04a）、`CBJQCharacterLife` 眨眼兼容 `Eye_uppereyelid*/Eye_lowereyelid*`、预设 4 人站位、`-CBJQPresetCloseup=slot3`、自动轮换按槽数、HUD 4 卡自适应 + 第 4 卡头像 + 提示 `1/2/3/4 switch`。
- **测试/展示**：C++ 29/29（+`FourthSlotGirl020AndNoFourthFallback`）；`Evidence/m6/character_girl020/raw/` 24 张 1600×900 HQ 全 ok（近景 s0/s1、team4×2、team3_nofourth、body aim/idle/shoot/reload/victory、8 表情、blinkhold、HUD 实机 4 卡）。
- **回归**：gate `area01_girl020` ok=True：cook 23.79s、standalone 74.0s logical 603.27s kills 77 waves 76 boss true+true shots 3631 hits 635 **visualCharactersApplied 4** audio 3805 hudPaint 6687 vfx 21786、audit 1493/1458/1660/43525/523/fallback 0、`Failed to compile` 0、FACE 866、BODY_ANIM 1174、ANIM_BLEND 3941、LIFE 4、EYE_SACCADE 1090、MISSING/INVALID 0；manifest 103,301 B/197 tracked。详见 `Evidence/m6/README.md` 第 27 节。

## 附录 N：2026-12-28 形态(Unit)/时装(Outfit) 两层拆分（10 unit / 30 outfit）

- **盘点**（`Evidence/m6/character_units/gap.md`）：cardskin form 即形态：安卡希雅/辉夜/时之重奏、里芙/狂猎/无限之视、琴诺/悖谬、卜卜-小天师/卜卜-灵鉴（skin20101=卜卜-小天师基础，20102-20104 三套时装，20201 灵鉴基础，20202 绮恋星灵）；girl020 家族补导 5 变体（girl020_02/03/04/girl020a/girl020a_02）→ 26 变体。
- **数据**：`Pipeline/make_unit_skills.py` → `CBJQ/Content/CBJQ/Config/unit_skills.json`（10×3 真实 SkillInfo：base 9 行原样，girl020 1020108/1020301/1020401；sangzhi_Shot 置 0 占位）；`Pipeline/ue/import_unit_ui.py` 导 20 图标 `T_Unit_<id>_E/_Q` + 10 头像 `T_UnitPortrait_<id>`（`make_unit_hud.py` 近景裁剪）。
- **运行时**：`CBJQCharacterUnit.{h,cpp}`（`r.CBJQ.Unit`/`-CBJQUnit=`；`r.CBJQ.Skin`/`-CBJQSkin=` 仅在 unit 内切换、跨 unit `CBJQ_SKIN_CROSS_UNIT` 回退基础 outfit、旧 skin id 自动选 unit、他槽 family 静默）；`CBJQCharacterSkin::GetVariantForGirl` 走 unit 解析；`CBJQTeamSubsystem::RefreshSlotUnit` 切技能/CD + `CBJQ_UNIT` 日志；`CBJQOperativeCharacter` unit 武器覆盖（仅 wp04a 可用，其余沿用槽 base）；HUD 显示 unit 名/时装名/头像/E/Q 图标。
- **展示**（`Evidence/m6/character_units/`）：10 unit×{R/O 近景+全身}=40 张 + girl020 时装 15 张 + `unit_girl001a_hud.png` + `units_overview.jpg` + `slot0..3_units_board.jpg`（30 outfit 行，缺格 0）。
- **测试/回归**：C++ 30/30（+`CBJQ.M6.Unit.UnitAndOutfitResolution`）；gate `area01_units` ok=True（首次 D3D12 瞬时崩重跑）：cook 22.96s assets=8746；standalone 74.07s logical 600.00s kills 76 waves 75 boss true+true shots 3626 hits 630 visual 4 audio 3833 hudPaint 6645 vfx 21756；audit 1493/1458/1660/43525/523/fallback 0；MISSING/INVALID 0，`Failed to compile` 0。详见 `Evidence/m6/README.md` 第 28 节。

## 附录 O：2026-12-28 时装变体自有派生贴图（26 变体）

- `Pipeline/make_skin_variant_derived.py`：26 变体用自身源贴图/seed 生成 166 张派生（life 5 张 + eye_v3 2 张）；UV 同构核对（glTF TEXCOORD_0 16×16 直方图余弦+均值差）：脸 UV 同构 20/26，8 个不同构（girl001b/001b_02/002b/002b_02/007a/007a_02/04/05）FaceDetail_d/OilMask_r 回退 base；body UV 仅 girl002_03/002_04 同构（其余用平铺噪声型变体自有）；眼派生 UV 无关全用变体自有；共享 ClothWeave/LeatherGrain 保持共享。
- `Pipeline/ue/apply_skin_variant_derived.py`：导 166 张到 `Characters/<girl>/Skins/<variant>/Derived/`，回写 159 个 MI（Skin_V2/Hair_V2/Eye_V3；shadow 继承型不改），ok/0 错；`rollback_skin_variant_derived.py` 还原 base 路径并删 Derived。
- 对比 `Evidence/m6/character_skins/derived_before_after/`：26 对 Realistic 近景 + 5 变体加拍 Original（31 张全 ok），指标 `metrics.json`、拼图 `compare_before_after.jpg`：|Δ亮度|均值 0.0248/最大 0.0711、|Δ饱和|最大 0.0815、ΔHF −0.0051~+0.0057、高光裁剪 0（无过曝/发灰）。详见 `Evidence/m6/README.md` 第 29 节、`character_skins/gap.md` 第 4 节。


## 附录 P（2026-12-28 8 个非同构脸 UV 变体自有脸面具）

- 根因：glTF 脸网格 3D 几何同族一致、TEXCOORD_0 图集布局不同（base 有负 u 折返，变体 0..1 干净图集）；余弦 0.7205–0.7678；脸 albedo 也为变体自有。
- 生成：`Pipeline/ue/make_variant_face_masks.py`（base 网格 6 区域 3D 高斯标定 → 变体网格逐顶点场 → 自身 UV 重心光栅化 → 自身 albedo 相对唇红/发暗加权 → base 同 seed_life fbm 公式 → FaceDetail_d/OilMask_r 1024²）；`make_skin_variant_derived.py` 不同构分支调用之，26 变体全 fallback []、182 张派生图（旧 166 张哈希不变，新增 16 张）。
- 回写：`Pipeline/ue/apply_skin_variant_face_masks.py` / `rollback_skin_variant_face_masks.py`；8 变体 Skin_V2 MI 的 DetailAlbedoTex/OilMaskTex → 自身 Derived（触 13 个 MI 文件，girl007a_02/04 脸用共享 girl007a MI 同步生效）；报告 ok/0/0。
- 验证：`Evidence/m6/skin_face_masks/`（8 变体 × Realistic/Original 1600×900 近景 before/after 16 对、`face_1to1/`、`compare/`、`metrics.json`、`gap.md`），近景 ROI |Δmean_lum| 最大 0.0709、|Δmean_sat| 最大 0.0766，无新过曝/发灰/错位。
- 回归：C++ 30/30；gate `area01_masks` ok=True；cook 8746/0/fallbackHits 0；standalone 74.1s logical 602.53s kills 77 waves 76 boss true+true shots 3335 hits 635 visual 4；audit fallback 0；manifest 106,507 B/218 tracked。README §30。

## 附录 Q（2026-12-28 house_girl001 宿舍场景交互）

- 清点：`Evidence/m6/character_house/gap.md`（house_girl001_rich.json 48 mesh/72 实例/46 材质；Girl001RM2 取 3 句台词；`anka_pack/animations/girl001_01/AnimPart00` 脸部 house_dialogue_* + `Anim/house` 身体 house_*；RingLock.girl001 ↔ 缘音回响 skin01302）。
- 导入：`Pipeline/ue/import_house_girl001.py` / `rollback_house_girl001.py` → `/Game/CBJQ/House/Girl001/`（48 SM、78 纹理、44 MIC + 2 回退 WorldOpaque）、`/Game/Maps/L_House_Girl001`、14 动画；`house_import_report.json` ok。
- 交互：`CBJQHouse.{h,cpp}` 纯状态机 + `CBJQHouseGameMode.{h,cpp}`（复用 unit/outfit/角色资产/动画/材质；E 交互、F QTE、Esc 返回；F5/5 或 `-CBJQHouse=girl001` 进入）；HUD house 分支；3 个 C++ 单测（共 33，脚本默认 ExpectedMinTests=33）。
- 展示：`Evidence/m6/character_house/shots/`（idle/locked/talk/qte/qteok，1600×900，全 ok）+ logs + gap.md。
- 回归：C++ 33/33；gate `area01_house` ok=True；cook 8746/0/fallbackHits 0；standalone 74.4s logical 600.64s kills 77 waves 76 boss true+true shots 3622 hits 639 visual 4；audit 1493/1458/1660/43525/523/fallback 0；manifest 107,901 B/222 tracked。README §31。


---

## 附录 R：半写实路线 + 可借鉴 GitHub 项目调研（2026-12-28）

> 依据：两个调研子代理（二游→写实方法 / GitHub 工具清单）+ 已核对的 README（Snowbreak-AnitAmend、ue5-zzz-shader）。约束：不改既有网格/骨架/44 根脸骨表情 PSA、无 MorphTarget、UE5.9、保留二次元辨识度。许可证未逐一核实，采用前先查仓库 LICENSE；游戏资产/权重/社区包不进 Git。

### R.1 三条路线与结论

- **路线 A（优先，唯一低风险）：UV 贴图层写实化 + 从 BaseColor 反推 PBR 派生图**
  - 局部 img2img：ComfyUI + ControlNet tile（锁结构）+ 低 denoise（0.25–0.4）+ 动漫转写实 LoRA（Flux.2 Klein Anime2Real v2、A2R_2509_Plus）；**只在皮肤 mask 上编辑**，发片/眉眼线稿/唇线/服装逐像素回贴；同 UV 同分辨率 PNG 回 UE，可在材质里做 lerp A/B 分支。
  - 3D 视图涂 mask 烘焙回 UV：ComfyUI_3D_Texture_Painter_Node（JKNXTR）、DiffusionTexturePainting（SIGGRAPH 2024 NVIDIA）。
  - PBR 反推：CHORD（Ubisoft，SIGGRAPH Asia 2025，**research-only**）、ComfyUI-Chord、Materialize（GPL-3.0）、MaterialAnything（MIT，多视角+UV refiner）。
  - 结论：不建议整脸“动漫→真人”全量转换（辨识度 70% 在眼型比例，贴图越写实越违和）；优先眼睛虹膜、皮肤微细节（毛孔/油光/血色/唇部）。
- **路线 B（不建议主投）：AI 生成新 3D 头/身体**——Hunyuan3D 2.1、TripoSG、TRELLIS、Step1X-3D、NOVA-3D、AniArtAvatar；新网格新拓扑，需重绑 44 脸骨 + 重调表情 PSA。MetaHuman From Custom Mesh（5.6/5.8+）官方明确强烈风格化/极端比例不一定能解、结果总趋近标准 MetaHuman；只做一次对照试探量化辨识度损失。真人比例半写实起步点应是 Character Creator 5 → UE，而非原网格硬转。
- **路线 C（引擎内，已做大半）：**
  - Substrate Toon BSDF（UE 5.8 起实验性）：Toon + rim/ramp，与 PBR 层按 mask 混合（轮廓卡通、高光/SSS 走 PBR）；需开 Substrate/Blendable GBuffer。
  - **眼睛单点写实化**（写实虹膜贴图 + 泪线折射 + limbal 加深）性价比最高，不降辨识度。
  - ue5-zzz-shader（UE5.8.4）：拆 **eye shader / hair stencil-shadow caster / outline / character LUT+rim post** 移植；它整体 Unlit + 关 Lumen/VSM，不整包切。
  - MooaToon 思路：Global Ramp Atlas、GI Directionality、Shadow Color Intensity、面部左右 SDF、Smooth Normal 烘焙、发影宽度。
  - UE_CelLit（MIT）：VSM 柔化面部自阴影 + 发影沿光方向投射。
  - QuickSDFTool / QuickSDFBlender（MIT）：网格上画亮/暗蒙版烘 SDF 阈值图。
  - ZZZ 数据纹理范式：明暗 3–5 档阈值 + 每档 shadow/rim/specular/matcap。
- **实验清单（都可单 worker 会话）：** ① 皮肤贴图局部 img2img 3 档 denoise；② 脸部/服装 BaseColor 反推 PBR 3 档法线强度；③ 眼睛单点写实化；④ MetaHuman From Custom Mesh 单次试探（对照，不产出）。
- **排期：** P（8 变体面部妆感）→ Q（house_girl001 场景）→ R1 眼睛单点写实化 → R2 Materialize/CHORD 派生对比 → R3 贴图局部 img2img（需本机 ComfyUI 模型）→ R4 UE_CelLit/发影/SDF → R5 Substrate 试点。

### R.2 GitHub 可借鉴清单（核查日期 2026-12-28）

- 场景/互动：FModel Aug 2026（World→USDA，仅参照/校验）；CUE4Parse `UsdWorldFormat.cs`（自写 actor 表模板）；Snowbreak-AnitAmend（Basic-Universal/ResourceAmend.lua + Scene-Universal/House-Universal 等 8 类补丁，看 house 互动资源与门控）；MikuSB（同版本客户端行为参照）；Gildor UEViewer 特定 build（单资产兜底）；CBUnpack3（Spine/atlas 脚本、音频中文名）；wwiser（Wwise bnk）。
- 角色引用：ue5-zzz-shader、MooaToon、UE_CelLit、QuickSDFTool/QuickSDFBlender、HJT_Shaders / sapphire 笔记（ZZZ 数据纹理范式）、VRM4U（表情命名映射思路）、TheHerta4（Blender 备用，不用于管线）。
- 来源链接见 2026-12-28 调研记录（FModel/CUE4Parse GitHub、AnitAmend、MikuSB、CBUnpack3、ue5-zzz-shader、MooaToon、UE_CelLit、QuickSDFTool、Ubisoft CHORD、Materialize、MaterialAnything、Hunyuan3D 2.1、MetaHuman 文档、ComfyUI PBR 教程）。

## 附录 R（2026-12-28 资产与 ID 总映射 asset_id_map）

- 生成器 `Pipeline/build_asset_id_map.py` → `Evidence/m6/asset_id_map/README.md + asset_id_map.json + gaps.md`（可重跑；输入 repo + G:\cbjq_recon 只读 + 仓库外 AnitAmend tree 快照）。
- 对账：10 unit / 30 outfit（已接 23、缺武器 7：girl001b/002b/020a 的 wp10a/wp07a）；26 变体；其他未接 18 角色/44 形态/144 时装；技能 30（verified 29、占位 1020301）；武器 4（wp04a/wp01a 已导）；动画 284 已导/源映射 284，未导可用源 PSA 5747（house_body 205、house_dialogue 92、manifestation 6、gacha 2、fight 138、other 5301）；house 地图实测 21（1 已导、RingLock 8、3DRoom 文本 8；与简报 23 的差异入 gaps）；girl001 场景 48 mesh/72 实例/78 贴图/44 MI/fallback 2/14 动画；音频 14、UI 40、icon_src 196；缺口 79 条。
- AnitAmend 只读交叉核对：House 子关卡 21=21；Model 87 目录匹配本地 21/36；Scene 8 目录；无资源 ID 表；PR17 tools/build_36227.py（289 行）。
- 回归：C++ 33/33 未变；gate `area01_map` ok=True、audit fallback 0；manifest 重生成；README §32。

## 附录 S（2026-12-28 按 gaps 补缺 A→E）

- A 武器：`Pipeline/export_weapon_models.py` + `Pipeline/ue/import_weapon_models.py` → `/Game/CBJQ/Weapons/WP07A,WP10A`（SM + 3 贴图 + MI + M_WP_Surface）；unit 表 girl001b→wp10a、girl002b/girl020a→wp07a；shots 4 张；30/30 已接、武器 4/4。
- B Support 图标：`Pipeline/ue/import_unit_support_icons.py` → 10 张 `T_Unit_<id>_Sup`；UI 40→50；HUD 槽位待定。
- C house 数据层：`build_asset_id_map.py` 双源 3DRoom → 21/21 文本；RingLock 8（13 推断默认解锁）；场景未导原因（仅 girl001 rich.json）入 gaps；gaps 79→46。
- D girl001：`fix_house_video_material.py` 替代视频贴图（residual WorldOpaque 0）；`import_house_extra_anims.py` +6 动画（thank01/controller_stand01/pub_idle01 ×2），QTE 成 body=house_thank01；动画 290。
- E 头像：未找到原版图，保留自渲染，原因入 gaps。
- 回归：C++ 33/33；gate `area01_gaps` ok=True、audit fallback 0；manifest 重生成；README §33。

## 附录 T（2026-12-28 写实化试点 R1：环境探针 + 眼睛 V4）

- 环境（`Evidence/m6/realism_pilot/env.md`）：ComfyUI9070 ROCm 可启动，RX 9070 XT 16GB；模型只有 anima-turbo/flux1-dev-fp8/MOSS/动漫 LoRA，无 SDXL 写实、无 controlnet/upscale，补齐需 ≥9GB >30 分钟 → 步骤 2 贴图 A/B 跳过，未下载/未做假图。
- 眼睛 V4：`Pipeline/make_eye_v4_textures.py` + `Pipeline/ue/character_eye_v4_pilot.py`（克隆 M_Char_Eye_V3 → M_Char_Eye_V4，3 个 V4 MI，6 张贴图，Catchlight 0、Detail 0.75、Wet 0.42、ParallaxStrength 1.67≈0.10）；C++ `r.CBJQ.PilotEye` / `-CBJQRealismPilot` 开关默认 0；`CBJQ_REALISM_PILOT` 日志。
- 验证：12 张前后 1600×900（3 槽×2 风格），eye ROI MAE 0.0067–0.0206、clip_hi 0 变化；对比板 `tex_compare/`、指标 `metrics_eye_v4.json`。
- 回归：C++ 33/33；gate `area01_realism` ok、audit fallback 0；默认表现/默认材质/玩法/灯光/OpenSR/FSR 未动。README §34。

## 附录 U（2026-12-28 R1 续：Eye V4 默认 + 贴图写实化下模型试点）

- A：`r.CBJQ.PilotEye` 默认 1（V4 默认；`-CBJQNoPilotEye`/`=0` 回退 V3，`-CBJQRealismPilot` 兼容）；`default_v4/` 12 张默认重拍日志 eye=1、无编译失败/灰格，metrics eye ROI MAE 0.0056–0.0189。
- B：RealVisXL_V5.0_fp16（SHA 6a35a785…）+ TTPLanet ControlNet Tile v1 fp16（SHA fa2a5f2f…）下载到 D:\ComfyUI9070\models（仓库外）；`make_realism_masks.py` skin-only mask（脸 0.8966/body 0.999）；`realism_tex_img2img.py` ComfyUI API 工作流（Tile 1.0、steps 28、CFG 4.5、seed 20261228、denoise 0.30/0.45、mask 外回贴）→ 4 张输出；`apply_realism_skin_pilot.py` 4 MI + 4 贴图，`r.CBJQ.PilotSkin`（默认 0/1/2）或 `-CBJQRealismPilot` 开启；`skin_shots/` 12 张 + `skin_metrics.json`；结论：默认关，可选 dn030，不扩 30 套。README §35。

## 附录 V（2026-12-28 R1-B2 身体皮肤第二档）

- UV 岛：`Pipeline/body_v2_uv_islands.py`（girl007a_04 body00 1024²）→ 18 岛/16 皮肤岛（mask 0.644）/11 唯一 crop（镜像 UV 合并），区域标签与 overlay/crops 在 `Evidence/m6/realism_pilot/body_v2/tex_src/`。
- img2img：`Pipeline/body_v2_img2img.py`（RealVisXL V5.0 + Tile 0.85、steps 28、CFG 4.5、dpmpp_2m/karras、seed 20261228、768²/岛、羽化 10px 拼回、岛外原图）→ dn055/dn065/noTile 整图 + workflows，33 次全 ok。
- PBR：Materialize（GitHub 仅 Unity 源/官方需 key 表单）未用、CHORD 未硬下 → 自制 numpy/Sobel `body_v2_pbr_derive.py` → `BodySkinDetail_{n,r,ao}`；AO×0.6 烘焙 dn065 albedo。
- UE：`apply_realism_body_pilot.py` → `/Game/CBJQ/RealismPilot/Body/` 7 贴图 + 4 MI；`r.CBJQ.PilotBody`（默认 0；1/2/3/4）或 `-CBJQRealismPilot2`；`-CBJQPresetCloseupArm` 只读机位。
- 验收：`body_v2/compare/` 10 张手臂近景+2 全身+1:1 裁切/板 + `metrics.json`（s0 MAE 0.0115–0.0288、PSNR 28.6–34.7、ΔSat +0.021~+0.033、无过曝；1:1 可见岛边界接缝）。结论：不默认、不扩时装；演示推荐 dn055，best 不推荐。README §36。

## 附录 W（2026-12-29 R1-B3 身体写实第三轮）

- 方案 2：`Pipeline/body_v3_img2img.py` 整张 girl007a_04 body00（1024²）一次过 img2img（RealVisXL V5.0 + Tile 0.85，steps 28/CFG 4.5/dpmpp_2m/karras/seed 20261228）→ tile085_dn055 / tile085_dn065 / noTile_dn055；整张无岛间接缝。
- 方案 3：复用 `body_v2/pbr_src/BodySkinDetail_{n,r,ao}`；`Pipeline/ue/apply_realism_body_v3.py` → `/Game/CBJQ/RealismPilot/Body/` v3_* 6 MI（PBR 弱/强等）；`r.CBJQ.PilotBody` 默认 0（1..5），`-CBJQRealismPilot2`=4。
- 机位/出图：只读 `-CBJQPresetBodyMid`；`body_v3/compare/shots_mid/` 12 张 1920×1080 No-NR HQ（before+m1..m5 × Realistic/Original）；`mid_board_s0/s1.png`（2400+ 宽）；`one_to_one/`；`metrics.json`（s0 MAE 0.0033–0.0061/PSNR 36.6–44.9，s1 MAE 0.0046–0.0158/PSNR 31.7–41.8，clipped_hi 0 增量）。
- 推荐：首选方案 3 PBR 强档（=4）；可见重绘选方案 2 dn065（=2）；默认关。README §37。

## 附录 X（2026-12-29 R1-C 皮肤材质试点：颗粒 + 干湿/油光 + SSS）

- 派生贴图：`Pipeline/make_skin_c_roughness.py` → 12 张 `T_Char_<g>_{Face,Body}RoughC_{weak,strong}_r.png`（脸 0.24–0.58/0.22–0.62，身体 0.34–0.54/0.30–0.58；低频 0.12/0.18 + 高频 0.04/0.06 + OilMask 油区 −0.10/−0.14 + 干燥 +0.03/+0.05）→ `Characters/<girl>/Derived/RealismC/`。
- 材质：`Pipeline/ue/apply_realism_skin_c.py` → `SP_Char_Skin_CWeak/CStrong`（1.6/2.0、0.80/0.85）、`M_Char_Skin_CWeak/CStrong`（克隆 M_Char_Skin_V2 换 SP）、18 个 MI 到 `/Game/CBJQ/RealismPilot/SkinC/{weak,strong}/`；`r.CBJQ.PilotSkinC` 默认 0（1 weak/2 strong），`-CBJQRealismPilotC`；日志 `CBJQ_REALISM_PILOT skinC=..`。
- 验收：`skin_c/shots/` 18 张 1920×1080（3 槽×before/weak/strong×Realistic/Original）；板 `board_s{0,1}_slot{0,1,2}.png`（2880 宽）；1:1 裁切；`metrics.json`（脸 MAE weak 0.008–0.023/strong 0.017–0.024；肩臂 0.008–0.034；Δlum/Δsat≈0；无新增过曝）。
- 结论：纯材质层零接缝；推荐弱档（=1），默认保持 0；README §38。

## 附录 Y（2026-12-29 当前材质 × FSR 4.1.2 冒烟与回归）

- 脚本：`Pipeline/run_standalone_m6.ps1` 新增 `-ExtraArgs`（默认空，行为不变），用于进程级传 `-EnablePlugins=FSR -CBJQUpscaler=fsr`；默认 ini/后端（OpenSR）未改。
- C++：`build_and_test_cpp.ps1 -ExpectedMinTests 33` 通过（33/33）。
- FSR standalone（`Evidence/m6/upscale_backends/fsr_regress/`，1280×720/TS10）：报告 ok/cleared、logical 602.078s、77 kills/76 waves、boss 完成、materialSlotsChecked=632、fallback 0、4 角色；日志 backend=fsr、FSR provider 4.1.2、无编译失败/Device lost；**但 1/3 进程 exit=777004**（退出阶段 EXCEPTION_ACCESS_VIOLATION 0x3d8，引擎栈，崩溃 `UECC-Windows-BAF121E14F28957D0D4B89BC5C5FF7AA_0000`）；`fsr_retry`(640×360/TS20) 与 `fsr2`(1280×720/TS10) 均 exit=0 干净退出 → 间歇退出崩溃为开放风险。
- Preset 对比（OpenSR vs FSR，1423×889，`compare_vs_opensr.json` + `crops/`）：Realistic MAE 2.484/PSNR 33.3845/锐度 0.7401×；Original MAE 4.078/PSNR 30.8333/锐度 0.68×；无视觉异常，FSR 略柔，未调锐度。
- 默认 OpenSR gate `area01_fsr` ok=True：cook 8766 assets/0 errors；standalone exit 0/backend=opensr/cleared/603.06s/77-76/boss 完成/fallback 0；audit 1660 slots+43525 inst/fallback 0；manifest 114326 B/262 files。未改玩法/灯光/Area02/1021。README §39。

### R.3 执行进展（2026-12-29）

- 用户认可 R1-C 皮肤材质「颗粒细节 + RoughC 干湿/油光 + SSS 透红」**弱档**（r.CBJQ.PilotSkinC=1 / -CBJQRealismPilotC）效果还好（提交 3a3b981）；强档=2 仅展示。默认仍 0，默认表现仅眼睛 V4（r.CBJQ.PilotEye=1）。铺到哪些时装待用户定：候选 base 三槽（已试点 18 MI）+ 露肤多的 girl007a_04、girl002a_03、girl001a_02 等；跨变体需扩展 C++ Skins MI 匹配并批量生成 RoughC。
- 贴图 img2img 路线（SDXL RealVisXL V5 + TTPLANET Tile）结论：脸 dn0.30/0.45 变化偏克制；身体整张一次过可消岛间接缝但差异小（MAE 0.003–0.006）；不设默认。

## 附录 Z（2026-12-29 FSR 宿主 × NeuralHub v0.9.0 DLSS-NR 外部实验）

- 工具：NeuralHub v0.9.0 setup（SHA256 a8923446…）装到 `%LOCALAPPDATA%\Danielblnc\NeuralHub`；复制本地 `nvngx_dlssnr.dll`（310.8.0.0，165,840,496 B，SHA256 8270B350…）到 `G:\tools_dlss5\NeuralHub\dll\` 导入；接受（153 tensors match，HT 网络；CC 需 310.9.16+，未下载）。
- 挂载：Add game=`D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64`（自动选 UnrealGame-Win64-Shipping.exe，提示无 DLSS/FSR/XeSS 输入），安装 loader=version.dll+neuralhub.ini；`UnrealEditor-Cmd.exe -game` 实际加载 stub+neuralhub_host 并挂钩 FFX。
- 两个进程级 workaround：`-ini:Engine:[ConsoleVariables]:r.FidelityFX.FI.Enabled=0`（否则首帧 `FFXD3D12Backend.cpp:888 GetInterpolationCommandList` 断言 `Code == FFX_API_RETURN_OK` 崩溃）；把引擎 FSR 插件 `amd_fidelityfx_{loader,upscaler,framegeneration}_dx12.dll`（4.1.2/4.0.2）复制到 `Engine\Binaries\Win64`（否则 NeuralHub 4001 文件夹扫描 CUT 预载自带 4.1.1/4.0.1）。
- 生效：交互 28s 未崩溃，`backend=fsr`、FSR provider 4.1.2、`NR model: HT`、`nrdx: pre-upscale copy 1067x601/949x534`（preset 共 913 次）、VRAM 预留 ours 478–497 MB（权重 140.8 MB）；交互日志 GPU work 2.856 ms/frame；End overlay 未采到（未得 FPS/VRAM 叠加图）。
- 同机位 preset（1423×889，`host_fsr/compare_nr_vs_fsr.json`）：Realistic MAE 8.0849/PSNR 26.81/锐度 386.04→364.32（0.9438×）；Original MAE 9.1713/PSNR 25.59/锐度 345.97→328.66（0.95×）；亮度 ±0.3；`host_fsr/crops/` 无花屏/拖影，差异以轻微色调/对比为主（含 idle 相位差），无显著材质重绘，NR 不更锐。
- 判定：对比 Magpie 0.46（§7–§9），NR 虽真实执行但可见收益有限；FSR-FG 兼容崩溃、overlay 性能缺口、310.8 仅 HT → **继续暂停，不接默认/CI**。实验后已清理 `Engine\Binaries\Win64`（version.dll/neuralhub.ini/logs/FSR DLL 副本），引擎恢复。证据 `Evidence\m6\dlss5_nr_external\host_fsr\`（README、preset_fsr_only/preset_fsr_nr、nr_preset.log、compare_nr_vs_fsr.json、crops、ingame_fsr_nr_run3.png）。

## 附录 AA 2026-12-29 M6 角色技能动画（10 unit × Normal/Burst/Support）
- 盘点：`Pipeline/ue/probe_skill_anims.py` → `Evidence/m6/skill_anim/probe_skill_anims.json` + `gap.md`；28/30 有技能 PSA，缺口 girl002b Normal 1202101 / girl020a Normal 1120101；决策：girl001 skill01_a(+_b)、girl001b 用 wp10a skill03（lv2 PSA 骨架不匹配）、girl007 Support 改 skill04（无 dodge PSA）、girl020 Normal 取 skill01_shoot_01（复合 montage）、子段独立导入、无 curtail(_skip)。
- 导入：`Pipeline/ue/import_skill_anims.py` 37 条 AnimSequence → `/Game/CBJQ/Characters/<girl>/Anims/Skill/<unit>_<role>_<src>`，0 错；头发塌陷 track 跳过（沿用 hair-fix 规则）。Montage：`Pipeline/ue/build_skill_montages.py` 28 个 `AM_<unit>_<role>`（1 section Default / slot DefaultSlot / 首段主序列；girl001 base 真实 montageLength 用 rate_scale 对齐 0.9667/4.2333/0.7808 s 误差 0）。均可 `CBJQ_SKILL_ROLLBACK=1`。
- C++：`CBJQSkillAnim.{h,cpp}`；CVar `r.CBJQ.SkillAnim` 默认 1（`-CBJQNoSkillAnim`/`-CBJQSkillAnim=0|off` 关）；`-CBJQPresetSkill/-CBJQPresetSkillTime` 只读诊断；`-CBJQHudShotOnSkill`；`CBJQOperativeCharacter::SyncSkillCastFromTeam` 轮询 Team 槽 LastCastWorldTime 播放单节点 montage（无 AnimBP），bCanMove=false 禁移动、FaceToSkillAim/FaceToAim 540°/s 转向、命中/切槽/隐藏/结束中断、缺失 warn 一次回退旧时间轴、结束后下一帧恢复 Idle/Combat；技能 VFX/伤害时间点不变。`UCBJQSkillAnimRepairLibrary::LinkMeshSkeleton` + `Pipeline/ue/fix_girl020_body_skeleton.py` 修复 `girl020_Body` Skeleton=null（原 girl020 base 动画全部无效）。
- 证据：`Evidence/m6/skill_anim/`（raw 33 张 1600×900 HQ 全 ok=True、boards 10+overview、hud_skill_shot.png、gap.md、import/montage/auto10 统计、fix 报告）。
- 回归：C++ 38/38（+5 测试，ExpectedMinTests 38）；gate `area01_skills` ok=True（cook 8766/0/0；standalone 602.78s 77 kills/76 waves/boss 完成/skillCasts 58/SKILL_ANIM 58/MISSING 0/fallback 0/4 角色；audit fallback 0；manifest 114,992 B/262 files）；10× auto（`area01_skills_auto10`）10/10 cleared、kills 77×9+76×1、SKILL_ANIM 573、MISSING 0、INTERRUPT 118、默认 4 人队自动只放 Normal/Burst（per unit×role 计数见 auto10_stats.json）。
- 边界：未改玩法数值/CD/消耗/任务/默认灯光/默认 ini/Area02/`L_M5_DemoLevel_1021`；未重新导入网格/骨骼/贴图（仅重挂 girl020 mesh skeleton 引用）；uasset/大图/probe 不入 Git。README §40。

## 附录 AB 2026-12-30 M6 技能动画 A 档（皮肤变体骨架兼容 + girl020 皮肤入口）
- 探测：`Pipeline/ue/probe_skill_variant_skins.py` → `Evidence/m6/skill_anim_variants/variant_skeleton_probe.{json,md}` + `gap.md`；26 变体：6 unit 变体同序同集，20 非 unit 服装变体骨架不一致（骨数/顺序不同，不可绑 unit 骨架 montage）。
- C++：`CBJQSkillAnim::CompareBones` + `CBJQOperativeCharacter::CheckSkillMontageSkeleton`（StartSkillAnim/ApplyPresetSkillDiag 前比较 mesh vs montage 骨架；兼容 `CBJQ_SKILL_ANIM_SKELETON`，不一致 `CBJQ_SKILL_ANIM_SKELETON_MISMATCH ... fallback=timeline`）；`FCBJQCharacterSkin::Entries()` 补 girl020 5 项 → 26 项；测试 40/40（+CompareBones、OutfitVariantStaysInOwningUnit）。
- 证据：`Pipeline/run_variant_shots.ps1` 20 张 1600×900 变体预设截图 + `Pipeline/build_variant_boards.py` 4 板 + 20 格总览；`Evidence/m6/area01_skillvar/` 换肤实战（-CBJQSkin=girl001a_02，cleared/77 kills/MISSING 0/fallback 0）。
- 回归：gate `area01_skills` ok=True（cook 8766/0/0；audit fallback 0；manifest 116,681 B/272 files）。未改资产/玩法/灯光/ini/Area02/1021。README §41 A 部分。

## 附录 AC 2026-12-30 M6 技能动画 B 档（30/30、多段 Montage、VFX 时机）
- 补缺：girl002b Normal `girl002b_wp07a_skill01_f`（playLength 2.3333）、girl020a Normal `girl020a_wp07a_skill01a`（3.3333）→ 30/30；`Pipeline/probe_skill_anims_v2.py` → `Evidence/m6/skill_anim_b/probe_skill_anims_v2.json`；`import_skill_anims.py` SELECT 扩到 47 条（含 girl002b/girl020a Burst 子段、girl020 Normal 5 段）→ `import_report_v2.json` 47/47。
- 多段：C++ `UCBJQSkillAnimRepairLibrary::SetMontageSegments` + `build_skill_montages.py` 重写（单 `DefaultSlot` `FAnimTrack` 顺序 FAnimSegment，StartPos 累计，`SetCompositeLength`，RateScale=Σ段长/真值）；30/30 montage ok、12 多段；girl001 N/B/S RateScale 2.0/1.03938/5.3791，effectiveLength 0.9667/4.2333/0.7808 误差 0；`montage_report_v2.json`；段边界 6 图 + `boundary_compare_board.jpg`（差异 58.3%/6.4%/29.3%）。
- VFX：`ComputeVfxTriggerTime(bMulti,lastStart,len)`（多段=最后一段起点，单段=50%，clamp [0.05,len-0.05]）；`SyncSkillCastFromTeam` 入队、Tick 到点触发一次 `CBJQ_SKILL_VFX ... mode=montage|immediate`；颜色/数量不变；玩法/伤害/CD/SkillInfo 未改。
- 证据：`Evidence/m6/skill_anim_b/`（raw 30 张 + boards 10 + overview + raw_b 6 + vfx_log_excerpt.txt + auto10_stats.json）；`area01_skills_b_auto10` 10×：10/10 cleared、kills 77×8+76×2、SKILL_ANIM 579、SKILL_VFX 579==skillCasts 579、MISSING 0、INTERRUPT 123。
- 回归：C++ 41/41（+VfxTriggerTime，ExpectedMinTests 41）；gate `area01_skills` ok=True（cook 8766/0/0；standalone 60 casts / 60 anim / 60 vfx / MISSING 0 / fallback 0；audit fallback 0；manifest 117,276 B/275 files）。README §41 B。边界：未改资产网格/骨架/贴图，uasset 不入 Git。

## 附录 AD 2026-12-30 M6 技能动画 C 档（技能文案对照审计）
- 数据：`skill_describe.txt`/`skill_tips.txt`（只读）→ `Pipeline/build_skill_text_table.py` → `Evidence/m6/skill_anim_c/{skill_text.json, skill_text.md}`；`audit.json`：A17 / B4（已修）/ C9 / D0。
- B 修（`import_skill_anims.py` 段表；`import_report_v3.json` 47/47；`montage_report_v3.json` 30/30 ok、多段 11）：girl020 Normal stand_start→stand_loop→stand_end（1.3s）；girl001 Support 单段 skill04（2.1s, rate 2.68955, eff 0.7808 err 0）；girl001a Support 单段 skill04（1.4s）；girl002a Normal skill01_01..05（3.5667s）。
- C gap：girl007 Support（无 dodge PSA，skill04 无位移）；girl001b Burst（12s 无法验证）；girl007a Normal（蓄力引爆段无证据）；7 条 CurtailMontage 的 `_skip` 在 recon 无任何 skip PSA（无法导入，未改 C++）。
- 证据：`skill_anim_c/changed/` 6 图 + `boards/changed_before_after_board.jpg`；auto10 `area01_skills_c_auto10`：10/10 cleared、kills 77×7+76×3、SKILL_ANIM 581==SKILL_VFX 581==casts 581、MISSING 0、fallback 0。
- 回归：C++ 41/41（无改动）；gate `area01_skills` ok=True（cook 8766/0；standalone 59 casts/59 anim/59 vfx；audit fallback 0；manifest 117,300 B/278 files）。README §42。提交：修复 `9683376` + 文档。未改玩法/灯光/ini/Area02/1021，uasset 不入 Git。

## 附录 AE 2026-12-30 M6 登录界面（离线复刻原版 Login 流程 + /Game/Maps/L_Login）
- 原版对照：`Evidence/m6/login/original_logic.md`（Login.lua/umg_login.lua/ui.txt/login.txt/loginscreen.txt 摘录 + 复刻/略去表）。
- C++：`CBJQLoginFlow.{h,cpp}`（EState/EAction 状态机、GenerateToken `Tgame_<Unix秒>`、`[CBJQ] LoginToken` ini 持久化、VersionText `W`+ProjectVersion、MainMapPath/LoginMapPath、`-CBJQNoLogin`/`r.CBJQ.Login` 解析）；`CBJQLoginWidget.{h,cpp}`（NativePaint 标题/版本/W1.0.0.0/服务器本地离线/账号框/开始游戏/切换账号/公告/退出游戏/公告/连接中/失败弹窗 + 鼠标键盘输入 Enter/Esc）；`CBJQLoginGameMode.{h,cpp}`（3D 场景 girl001/002/007 `<g>_ui_login01`，日志 CBJQ_LOGIN，Auto/PresetState/ConnectSec/Girl/Shot/PresetSwitch，OpenLevel L_M5_Mission）。测试 45/45（+4，ExpectedMinTests 45）。
- 地图：`Pipeline/ue/build_login_level.py` → `/Game/Maps/L_Login`（暗背景 + 3 彩色方向光 + PPV + PlayerStart + GameMode 覆盖；重跑加载清空重建）；`DefaultEngine.ini` GameDefaultMap=L_Login；`run_cook_m6.ps1` Maps/mapFiles 加 L_Login。
- 证据：`Evidence/m6/login/raw/` 6 张 1600×900 + `board.jpg` + `login_report.json` + `level_build.json` + `gate_summary.json` + `original_logic.md`；`Pipeline/run_login_shots.ps1`、`run_login_gate.ps1`、`build_login_board.py`。
- gate：登录 `run_login_gate.ps1` ok=True（Logined 0.802s/version W1.0.0.0/token Tgame_1798595804 → L_M5_Mission cleared 77 kills/76 waves/603.23s，56 casts==56 anim==56 vfx，MISSING 0，fallback 0，exit 777004 报告后 shutdown 崩溃记 exitCrashAfterReport）；`area01_skills` ok=True（显式 map，cook 含 L_Login 0 错，audit fallback 0，manifest 118,206 B/280 files）。README §43。未改玩法/灯光预设/FSR/OpenSR/area02/1021，uasset/umap 不入 Git。

### AE.1 登录界面追加（原版背景图）
- 原版美术来源：`Movies/login/login.mp4`（2400×1080 15.34s）+ `Startup/UI/Picture/pic_login_bg001`（APP_Game_Startup_0.pak，umodel 导出 PNG 2400×1080）。`Pipeline/ue/import_login_assets.py` → `/Game/CBJQ/Login/T_Login_BG`；`ACBJQLoginGameMode` 有贴图则显示原版背景（跳过 3D 场景），`UCBJQLoginWidget` 全屏铺图 + 左侧暗遮罩；缺贴图回退 3D `ui_login01` 场景。
- 证据：`Evidence/m6/login/orig/pic_login_bg001.png`、`raw/` 6 张重拍 + `board.jpg`；登录 gate ok=True（Logined 0.801s / cleared / anim 55==vfx 55==casts 55 / MISSING 0 / exit 777004 记 exitCrashAfterReport）。README §43.1。

### AE.2 登录界面追加二（原版 LOGO + login.mp4 动图 + 43 版原版登录图）
- 源：`Login.nLogoImage=1008000`→`resource.txt`→`gui_login_icon01_00_Mul`（LOGO）；`Movies/login/login.mp4`（原版登录动画 2400×1080/15.34s）；`Login_Plots/PoltAsset/Bg/*` 25 版本主图 + 17 DLC 图 + 2 PlotLogin 图 = 43 图；26 个 `CGSpineData` 场景缺 CGSpineLibrary 插件未接。
- 脚本：`Pipeline/export_login_assets.py`（umodel 81 PNG）→ `Pipeline/ue/import_login_assets.py`（`/Game/CBJQ/Login/T_Login_Logo|T_Login_LogoWide|BG/T_BG_<key>` 43 张）。
- C++：`CBJQLoginFlow::{LoginBGKeys,FindLoginBGIndex,NextLoginBGIndex,LoginBGAssetPath,GetLoginBGArg,GetLoginVideoPath}`；`CBJQLoginGameMode` MediaPlayer 循环播 login.mp4 + 版本切换 + 生成者；`UCBJQLoginWidget` 原版背景+LOGO+←/→ 切换；Build.cs MediaAssets，uproject WmfMedia；测试 46/46。
- 证据：`Evidence/m6/login/raw/` 9 张 + `board.jpg` 9 格 + `orig/art_sheet.jpg`；登录 gate ok=True（0.801s/cleared/57==57==57/MISSING 0）。README §43.2。

### AE.3 登录 Spine 动图（路线 A：spine-cpp 3.8 + UE5 Slate 自定义顶点）
- 解包：umodel `-export -spine -png` → `Pipeline/export_login_spine.py`，33 个 Spine 资源（atlas+skel(JSON 3.8.86)+png）→ `Evidence/m6/login/orig/spine/`；registry 26 版本（001/002/004..025/dlc01/dlc03），`login_bg021` Scene 导不出记 gap。
- 运行时：`CBJQ/Source/CBJQ/ThirdParty/spine`（spine-cpp 3.8 官方源码）+ `CBJQLoginSpine.{h,cpp}`（TextureLoader/SkeletonJson/AnimationState/Mesh+Region→FSlateVertex）+ `FSlateDrawElement::MakeCustomVerts`；GameMode `ApplyLoginBG` 优先 Spine，回退静态图/login.mp4/3D；Build.cs +ImageCore/ImageWrapper。
- 验证：C++ 46/46；5 版本实拍 spine001/002/005/012/020 + sheet；登录 gate ok=True；限制：无 screen/multiply 混合层、相机推拉近似、资源运行期读 Evidence。README §43.3。

### AE.4 登录 Spine fix1（原版底图 + 多层 + 渐变遮罩）
- registry v2（`Pipeline/make_login_spine_registry.py`）：26 版本 `bg` + 27 层（002 两层 01→02，底图实测选 `bg_Login_bg002_01.png`；001 用 `bg_PlotLogin_001.png`）；底图 `Evidence/.../Bg/` 运行期读盘。
- C++：`CBJQLoginFlow::ParseSpineRegistryJson`；GameMode bg PNG + 多层加载（日志 `source=spine layers=N/M bgimg=ok .. anims=..`）；`CBJQLoginSpine::AppendScreenVerts` 共享 2400×1080 画布 cover；Widget 底图→Spine 层→560+260px 渐变左遮罩。测试 47/47（+SpineRegistryBgAndLayers）。
- 证据：`Evidence/m6/login/fix1/`（raw 6 版本 + 002 候选 2 张 + 3 板 + report.json）；登录 gate ok=True（57==57==57、MISSING 0）。gap：blend 模式 153/5651 slot 未做、附加层未加、017 skel 异常、资源读 Evidence。README §43.4。

### AE.5 启动页简化为「原版美术 + 点击进入」 + Blender 稳定目录（2026-12-30）
- 默认 `L_Login` 去表单：仅原版美术 + 「点击进入游戏」提示（点击/Enter/Space 单次经 `OnEnterRequested` 进入，`CanEnterOnInput` 防双击；←/→ 切版本；Esc 退出）；`-CBJQFullLogin` 保留旧表单；`-CBJQLoginSimInput=click|key` 供 gate 模拟。
- 测试 48/48（+SimpleStartClickToEnter）；gate 默认 click 模拟：ok=True、cleared、57==57==57、MISSING 0；截图 `Evidence/m6/login/simple_start/`（start_default、start_005、report.json）。
- Blender 5.2.6 便携版 → `D:\tools\blender-5.2.6\`；`Pipeline/blender/run_blender.ps1` + `CBJQ_BLENDER_EXE`；冒烟 1920×1080 HIP 8.9s（stable_smoke.png）。**以后展示/效果图默认用 Blender 出图。** README §43.5。

### AE.6 登录后主界面 L_Main（大厅 v1 闭环）
- 流程：L_Login 点击进入 → `/Game/Maps/L_Main` → 作战 → `/Game/Maps/L_M5_Mission`；`-CBJQLoginToMission` 登录直进任务（login gate 用）；`-CBJQNoLogin` 进 L_Main。`CBJQLoginFlow::{LobbyMapPath,PostLoginMapPath,IsLoginToMission}`。
- 地图 `Pipeline/ue/build_main_level.py`（GameMode `/Script/CBJQ.CBJQMainMenuGameMode`，灯光同 L_Login，本地 umap 不入 Git，level_build ok=true）。
- C++：`CBJQMainMenu.{h,cpp}` 纯逻辑（10 角色/30 时装行归属/clamp/step/1600×900 布局命中/看板片段表）；`CBJQMainMenuGameMode`（3D 看板角色 ACBJQOperativeCharacter，站立 Z=96，镜头 Loc(360,40,150)→(0,70,95) FOV40，默认 girl001+skin01101，`CBJQ_MAIN` 日志，`-CBJQMainUnit/-CBJQMainOutfit/-CBJQMainPreset/-CBJQMainSim/-CBJQMainShot`）；`CBJQMainWidget`（顶部信息条、功能列、作战/宿舍、角色/时装面板、设置弹窗、未开放 toast、点角色互动、←/→↑/↓/Esc）。
- 测试 49/49（+`CBJQ.Main.LobbyLayoutAndSelection`，ExpectedMinTests 49）；`run_main_gate.ps1` ok=True（74.3s，57==57==57，MISSING 0）；`run_login_gate.ps1` ok=True（72.7s）。
- 证据 `Evidence/m6/mainmenu/`：4 张 1600×900（默认/换角色时装/角色面板/任务 HUD）+ report.json + gate 摘要。gap：原版 UMG 坐标与图标未导出、2D 背景 CG/Spine 未做、原版 8 互动动作未导出、其余功能入口未开放、宿舍回 L_M5_Mission、玩家信息占位。README §45。

### AE.7 主界面 v2：还原原版外观
- 导出/导入：`Pipeline/export_mainui_assets.py` + `Pipeline/cut_mainui_atlas.py`（Mainnew2 图集 Main.png → 28 命名 sprite）+ `Pipeline/ue/import_mainui_assets.py`（/Game/CBJQ/MainUI：T_Main_BG_001|002 + G001..G014、Icons/T_Main_*、Fonts F_Main*、M_MainBG Unlit）。原版 bg 003 不在 pak（gap）。
- 背景：L_Main 的 MainBGPlane（Plane，Rotator(roll=0,pitch=90,yaw=0)，scale (6,13.333,1)，loc (-262,104,58)）+ M_MainBG 参数 BG；GM 默认 T_Main_BG_001，B 键/-CBJQMainBg= 切换。注意 unreal Python Rotator 位置参数为 (roll,pitch,yaw)。
- UI：原版图标列/黄色作战条/蓝色宿舍横幅/头像框/钻石图标/原版关闭按钮/蓝紫横幅；未开放=置灰+黄X；名牌去重；看板角色全身上右 ~65%（相机 (430,40,148)→(0,80,92) FOV38）。字体 FontFace 中文豆腐块 → 引擎默认字体（gap）。
- 验证：49/49；main gate ok=True 74.2s；login gate ok=True 72.9s；raw 4 张 1600×900 + `board_v2.jpg` + `orig/` 导出清单；README §45.1。

### AE.8 主界面 v3：原版质感精修（字体 + 参考构图）
- 参考：TapTap 实机主界面 `Evidence/m6/mainmenu/ref/ref_taptap_cover.jpg` + `v3_orig_ref.md` 差异清单（MobyGames 403 / GameUI JS / Bing 无结果，仅此一张高清实机）。
- 字体修复：TTF 复制到 `CBJQ/Content/CBJQ/Fonts/`，C++ 以 `FCompositeFont` + `FFontData(FilePath, Default, LazyLoad)` 直接加载；标题 HYZhengYuan-55W、正文 HarmonyOS Sans SC Medium。
- 素材：Common/Riki/Props/FashionIcon/PlayerHead/Badge 图集导出 + 10 个新命名 sprite（CardFrame/Gear2/Cube/Emblem*/DiamondIcon/PlateBlack…），import 54 资产 38 图标。
- UI：资源胶囊、头像框+等级经验条、红点、齿轮、左侧高亮图标列、作战黄条 270×104+40px 美术字、角色面板标题牌/关闭/卡框/属性条/蓝横幅选中、设置同款、名牌贴脚边、小字提示；灯光 key2.9/rim2.4/warm1.5/front1.8/warmrim1.6。
- 验证：49/49；main gate ok=True 74.5s；login gate ok=True 72.9s；raw 6 张 1600×900 + `board_v3.jpg` + report.json v3；README §45.2。

### AE.9 主界面 v4（大厅角色渲染 + UI 细节）
- L_Main 6 灯 rig（KeyWarm/FillCool/FillWarm/RimCyan/RimWarm/Top）+ PPV（bloom 0.35、vignette 0.22、bias 0.75、min=max brightness 1.0、sat 1.12、contrast 1.06、white_temp 6000），只覆盖大厅。
- `ApplyLobbyMaterials`（SkinC/weak 按 MI 名替换，girl001 3 槽）+ Tick 呼吸/摆动；Widget 设置齿轮 T_Main_SettingGear、圆点红点、圆「+」、提示上移。
- 证据：raw 5 张 + board_v4.jpg + report.json v4；测试 49/49；main gate ok=True 74.3s 58==58 MISSING 0；login gate ok=True 72.7s。README §45.3。gap：SkinC 覆盖面、眨眼、缩略图、3D 房间/Spine 背景。

### AE.10 主界面 v5（原版 UMG 解包重建）
- CUE4Parse 探针 + analyze_umg.py → umg_main 1920×1080 布局树（dump_probe.md）；Frames/gui_* PaperSprite UV/尺寸裁 136 精灵 → Icons/<gui_name>。
- MakeMainLayout/Widget 改为原版坐标+sprite+文案；测试 49/49；5 张截图 + board_v5.jpg；main/login gate ok=True（58==58 / 57==57，MISSING 0）。README §45.4。gap：好友/编队/DLC/Banner/WidgetAnimation/3D房间/Spine背景/部分字体。

### AE.11 主界面 v6（角色中左 + 原版 sprite 对位 + 动画）
- 构图 GMainCharLoc(0,126,96)/GMainCamLoc(500,40,148) → 角色中心 0.36 屏宽全身；全部 Frames PaperSprite 裁 1252 张导入；Widget 按 TSV brush 贴原图；补齐好友/编队/DLC/Banner/归途道标；动画：红点呼吸/hover/面板滑入；字体 ZZGFjinghei + Titan（符号）。
- 测试 49/49；6 张截图 + board_v6.jpg；main gate ok=True 74.2s 58==58；login gate ok=True 72.6s 55==55；README §45.5。gap：umg_role/umg_setting 面板原版化、WidgetAnimation 关键帧、Banner 原图、2 精灵缺。

### AE.12 主界面 v7（lobby 修复 + 角色/设置按 UMG 重建）
- dump umg_role / umg_setup(真实设置页) / uw_role_rightlist / uw_role_rolelist_new 到 `Evidence/m6/mainmenu/v7/dump/`；27 张缺失 sprite 从图集裁剪导入。
- lobby：福利卡去马赛克、删 Banner 占位、活动横幅单文字、底栏图标原生深色剪影、触摸互动胶囊。
- 角色面板（umg_role）：不透明浅色背景 + 2×5 角色卡 + 时装行 + 大头像 + BtnFold 关闭；设置面板（umg_setup）：黑幕 0.7 + 左分类 + 右基础设置 + 返回登录/退出游戏 + 底部红条 + 右上关闭。测试 49/49，main/login gate ok=True 58==58。
- 证据 `Evidence/m6/mainmenu/{board_v7.jpg,board_v7_panels.jpg,raw/*,report.json v7}`；README §45.6。

### AE.13 登录遮罩 fix2（去竖线 + 提亮）
- DrawLeftShade 改单次 MakeGradient 水平渐变 0.34→0 @640px，底部条改 120px 渐变 0→0.20；共享于 Spine/静态/3D 回退/-CBJQFullLogin。
- 证据 `Evidence/m6/login/simple_start/`（013/001/005/025 修复后 + shade_fix_board.jpg + fix2_before/013 前图）；测试 49/49；login gate ok=True 57==57，main gate ok=True 58==58。README §43.6。

### AE.14 登录 Spine fix3（每帧重绘 + perf 日志 + skel 审计）
- 根因 NativeTick 空 → Slate 缓存不重绘（paints 0.0/s）。修：NativeTick `Invalidate(EInvalidateWidgetReason::Paint)`；perf/load_ms/switch 日志；`CBJQMainWidget.cpp` 本地辅助改名 `MW_*`；`run_login_simple_shots.ps1 -ShotDelay`。
- 结果：013 paints 0→475/s（tick 475fps）、advance 0.06ms、加载 78–149ms；26/26 版本 skel 动画均在运动（`Evidence/m6/login/fix3/skel_audit.tsv`）。测试 49/49；main gate ok=True 75.5s；login gate ok=True 74s 58==58。README §43.7。
- gap：切版本同步解码无缓存（78–149ms）；-game 未限帧；HUD 截图偶发丢失。

### AE.15 登录 fix4（缓存/预加载 + 帧率上限 + HUD 截图保护）
- LRU 缓存 5 版本 + 空闲帧预载邻版：命中切换 0.0–0.1ms，未缓存 110–152ms；`-CBJQLoginUncapped`；`t.MaxFPS=60` 登录页生效/离页恢复（cap 60.0fps p95 16.70ms；uncapped 499.5fps p95 2.70ms）；退出前 HUD 截图未落盘重发最多 3s；3 次 login gate 均 ok=True，测试 49/49；README §43.7.1。

### AE.16 登录 fix5（预载后台解码 + 两帧提交）
- ThreadPool 后台解码 PNG（bg_ms 72–182ms 移出主线程）；主线程 StepFinalize 两帧（底图纹理 / Spine+缓存），激活 0.3s 后预载 next/prev，切版本丢弃旧任务；命中切换 0.0ms；cap60 干净窗口 max 36.47ms（稳定 max 16.80ms），015 重版本 finalize 单帧 ~39ms gap。测试 49/49，login gate ok=True 74.7s。README §43.7.2。

### AE.17 原版 MI 全量 dump + R1-D 皮肤试点（v8 #3 补全）
- 506 个原版 MIC（30 角色/时装目录 + 5 CommonFace）→ `Evidence/m6/materials/{orig_mi_full.json,orig_mi_full.md,compare_full.md}`。
- R1-D SkinD 试点（默认关）：Specular 0.46→0.62、SubsurfaceStrength 0.70→0.82、OilSpecBoost_body 0.08→0.12；CVar `r.CBJQ.PilotSkinD` / `-CBJQPilotSkinD`；对比图 `after_skin_d.png`。README §45.7.2。

### AE.18 登录 fix7（Visible 点击修复 + 仅 Spine 版本）
- UUserWidget SelfHitTestInvisible → Login/Main NativeConstruct `SetVisibility(Visible)`；`CBJQSlateClick.h` 注入真实 Slate 点击（`-CBJQLoginSimInput=slate_click`、`-CBJQMainSim=slate_level`）；gate 校验 click_received。login gate ok=True 73.8s、main gate ok=True 76s。
- 版本保留 26 / 剔除 17（`SpineOnlyBGIndexes/NextSpineBGIndex`），dlc02 等回退 013；测试 50/50；README §43.7.4。
