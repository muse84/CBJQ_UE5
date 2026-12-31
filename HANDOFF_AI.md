# CBJQ_UE5 项目交接总览（给下一个 AI）

> 生成日期：2026-12-31。仓库：`G:\CBJQ_UE5`（GitHub `https://github.com/muse84/CBJQ_UE5`，分支 `main`，HEAD `b0fa551`，已推送，工作区干净）。
> 本文件完整总结 2026-12-31 全天的工作、当前状态、已验证结论、缺口与下一步建议；细节以仓库内各轮 report / evidence 为准（路径见 §9）。

---

## 0. 30 秒版本

- **项目**：基于 UE 5.9 的《尘白禁区》风格大厅/主界面复刻与**半写实二次元（Stylized Realism）画质研究**（本地项目，非公开分发）。用户最终目标：接近《剑星》（Stellar Blade）的观感。
- **今天完成**：
  1. 工作规则升级（全局 + 仓库 AGENTS 合并，建立 CURRENT / DECISIONS / BACKLOG 分层文档）。
  2. `docs/LOOKDEV.md` 五步画质实验全部完成（Round 01–06：补光、接触阴影、服装武器金属、头发、皮肤、性能 TSR）+ Round 07 环境光 SkyLight 方向。
  3. 皮肤材质专项：Blender `skin_v2`（8 层贴图 + Random Walk SSS + Coat）审图 PASS；UE 侧查清 3 个根因（蒙版 sRGB 误采样、SubsurfaceStrength 接错引脚、高调过曝/无 GI），完成 sRGB 资产修正（永久生效）、WarmTint 候选、PPV 曝光、方向光 ×0.7（v2f）、毛孔频率、Blender AI 贴图放大 2 轮。
  4. **用户确认「还不错设置成默认吧」→ v2f（6 盏方向光 ×0.7）已设为 `L_Main` 大厅默认**（提交 `b0fa551`）。
- **当前默认画面**：大厅 `L_Main` 方向光 ×0.7（背景 2D 板 Unlit 不变）；皮肤 `SkinC/weak` + 5 张蒙版贴图 sRGB=False（永久修正）；其余实验开关全部默认关闭。
- **保留候选（默认关闭）**：脚底接触阴影 `-CBJQMainContactShadow=1`、武器金属 `-CBJQMainOutfitWeaponMetallic=0.9`、皮肤血色 `-CBJQMainSkinWarmTint=1`、性能 TSR 67%、Blender `skin_v2`。
- **已停止方向**：补光 ×0.5、皮革 Roughness 0.38/0.20、头发 Roughness 0.52/0.20、皮肤 SubsurfaceStrength（惰性）/Specular 0.62/0.80、环境光 SkyLight 1x/4x、UE 皮肤运行时 RoughnessScale/SkinV2、PoreTiling ×0.5、PPV 曝光 −0.25、Blender AI 贴图 4× 放大（albedo / 全部 14 张）。
- **最大缺口**：UE 大厅仍是 6 盏硬方向光 + 无 SkyLight/反射捕获 + 无地面 + 2D 背景板 + 简化 SkinC/weak（无 Coat、SSS 弱）+ 1080p 脸部仅 120–190px。Blender 好看是因为 `skin_v2` 材质 + Cycles 路径追踪 GI + 面光 + 2K 输出。
- **推荐下一步**：① 先在「灯光 ×0.7 已默认」基线上补测 `WarmTint=1` 组合与换角色复查；② 做 UE 皮肤母材质级升级（Coat/油光层、SP_Char_Skin_CWeak 参数/SSS、法线合成），目标对齐 Blender skin_v2；③ 之后是头发/眼睛材质；④ 3D 大厅 + 反射捕获 + 灯光重平衡（需用户决定，属美术/架构方向）；⑤ 性能 TSR 默认/75/85 与动态测试；⑥ ROADMAP 其他项。

---

## 1. 环境、工具与命令

| 项 | 值 |
|---|---|
| 仓库 | `G:\CBJQ_UE5`（origin `https://github.com/muse84/CBJQ_UE5.git`，分支 `main`） |
| 会话工作目录（非项目） | `C:\Users\曹力文\Documents\默认项目`（审图页放其 `lookdev_review\`，因为 browser 只能打开 session workspace 内文件） |
| UE | 5.9，`D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe` / `UnrealEditor.exe`；项目 `G:\CBJQ_UE5\CBJQ\CBJQ.uproject` |
| Blender | 5.2.6 LTS，`D:\tools\blender-5.2.6\blender.exe`（RX 9070 XT HIP，2560×1440 128spp 约 12–17s/张） |
| Real-ESRGAN | `D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe`（v0.2.5.0，模型 `realesrgan-x4plus-anime`，仓库外） |
| 硬件 | Ryzen 7 7800X3D、RX 9070 XT 16GB、47.6GB RAM、2560×1440@240Hz（`docs/LOCAL_HARDWARE.md`） |
| 构建 + 测试 | `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → 通过输出 `CPP build and automation checks succeeded.`（50/50；`Evidence/cpp_tests_summary.json`） |
| UE Python | `Pipeline\run_ue.ps1 -PythonScript <py>` |
| Blender 渲染入口 | `Pipeline/blender/run_blender.ps1`；皮肤对照 `Pipeline/blender/render_skin_v2_ab.py`；灯光对照 `Pipeline/blender/render_v2f_ab.py` |
| 证据 | `Evidence/quality/<日期>-<轮次>/`（**已入 Git**；round01 `shots_run.json` 用 `.gz`）；`Evidence/m6/...` 历史；`docs/screens/` 入 Git；`CBJQ/Content/**/*.uasset` 被 `.gitignore` 排除（本地资产不入库） |

**画质实验公共拍摄参数**（除变量外保持一致）：

```
<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash
-DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr
-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100
-CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001
-CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI
-CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8
-CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<full|half|face>
```

环境变量 `__COMPAT_LAYER=HIGHDPIAWARE`（否则 DPI 虚拟化拿不到 1920×1080）。A/B/A2 三轮对照：A=基线，B=唯一变量，A2=恢复默认后的复核。

---

## 2. 当前默认状态（HEAD `b0fa551`）

### 2.1 `L_Main` 大厅默认

- **方向光 ×0.7（v2f，已默认）**：`CBJQMainMenuGameMode` 的 `LightScale` 默认 `0.7`，Tick 1.5s 对 6 盏 `ADirectionalLight` 执行 `SetIntensity(before×0.7)`；日志 `lookdev_lightscale_summary arg=0.700 target=light_scale on=1 applied=6 default=1`。传 `-CBJQMainLightScale=1` 不改灯、恢复旧亮度（`on=0 applied=0 default=0`）；其他值 clamp [0.05,4] 可调。**生效范围仅 `ACBJQMainMenuGameMode` 的 `L_Main` 大厅，不影响战斗关卡。**
- 6 灯默认值 → 实际值：KeyWarm 4.4→3.08、FillCool 1.9→1.33、FillWarm 1.5→1.05、RimCyan 4.2→2.94、RimWarm 2.8→1.96、Top 1.5→1.05。
- **皮肤 sRGB 修正（永久生效）**：5 张 SkinC/weak 蒙版贴图 `T_Char_girl001_FaceRoughC_weak_r`、`BodyRoughC_weak_r`、`FaceBlood_r`、`BodyBlood_r`、`OilMask_r` 已 `srgb=False` 保存（uasset 本地，不入 Git；备份 `Evidence/quality/2026-12-31-ue-skin-asset/backup/`）。
- 其余实验开关全部默认关闭（见 §2.3）。

### 2.2 保留候选（默认关闭，用户尚未决定是否启用）

| 候选 | 开关 / 入口 | 轮次 | 效果摘要 |
|---|---|---|---|
| 脚底接触阴影 | `-CBJQMainContactShadow=1`（0..2，opacity=0.55×strength） | Round02（`b0ef912`/`712b6e6`） | 脚底 120×95cm 软椭圆阴影，脚部 ROI luma −18.5，girl002a 复查 PASS |
| 武器金属 | `-CBJQMainOutfitWeaponMetallic=0.9` | Round03（`aa8d5e3`/`e9ac194`） | 武器 Metallic 0.0→0.9，卡其→深炭黑金属；武器 ROI luma −15.75；偏暗属美术决策 |
| 皮肤血色 | `-CBJQMainSkinWarmTint=1` | v2c（`d22d355`/`ec8b163`） | WarmTint (0.990,0.900,0.860)→(1.000,0.450,0.380)，Δ(R−G) +1.4~+2.3，3× 可辨但克制；**在 ×0.7 默认灯上未重测** |
| 性能 TSR 67% | `-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=67` | Round06（`f05028e`/`9ac498f`） | full 240.0→292.9fps（1.222×，+22.03%），p95 1.156×，face 1.252×；发丝区锐度 0.894/0.878，略软；默认仍 100 |
| Blender 皮肤 `skin_v2` | `render_skin_v2_ab.py --skin-v2`（`Pipeline/blender/pilot_common.py::build_skin_material_v2`） | `746022c`/`568a2b5` | 8 层贴图 + RANDOM_WALK_SKIN + Coat，去塑料/毛孔/血色/唇部湿润可见；Blender 候选（默认关闭） |

### 2.3 运行时画质开关全表（均在 `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h/.cpp`，另 `CBJQOperativeCharacter.cpp` 的 `-CBJQCharacterFreezePose`）

| 开关 | 默认 | 作用 |
|---|---|---|
| `-CBJQMainShotNoUI` | off | 截图隐藏 UI |
| `-CBJQMainCamPreset=full\|half\|face` | full | 半身/脸部自动机位（face 隐藏武器） |
| `-CBJQMainFreezePose=<t>` / `-CBJQCharacterFreezePose=<t>` | -1 | 冻结呼吸/摇摆/角色 idle 于时间 t（0.8） |
| `-CBJQMainFaceClip=<suffix>` | 空 | 覆盖脸部动画（`dlg_stand01` = 睁眼） |
| `-CBJQMainLightScale=<float>` | **0.7（已默认生效）** | 6 盏方向光强度缩放；`1` 恢复旧亮度；clamp [0.05,4] |
| `-CBJQMainFillScale=<f>` | 1 | 补光组（FillCool/FillWarm）缩放（Round01，已停） |
| `-CBJQMainContactShadow=<0..2>` | 0 | 脚底接触阴影（Round02 候选） |
| `-CBJQMainOutfitWeaponMetallic=<0..1>` | 0 | 武器槽 Metallic（Round03 候选） |
| `-CBJQMainOutfitLeatherRoughness=<0..1>` | 0 | 皮革槽 Roughness（Round03b 已停） |
| `-CBJQMainOutfitHairRoughness=<0..1>` | 0 | 头发槽 Roughness（Round04 已停） |
| `-CBJQMainSkinSubsurface=<0..1>` | 0 | 皮肤 SubsurfaceStrength（惰性，已排除） |
| `-CBJQMainSkinSpecular=<0..1>` | 0 | 皮肤 Specular（已停） |
| `-CBJQMainSkinRoughnessScale=<0..4>` | 0 | 皮肤 RoughnessScale（v2，已停） |
| `-CBJQMainSkinV2=<0..1>` | 0 | 皮肤 RoughnessScale+Blood+Oil 组合（v2b，已停） |
| `-CBJQMainSkinWarmTint=<0..1>` | 0 | 皮肤 WarmTint 血色（v2c 候选） |
| `-CBJQMainSkinPoreTiling=<0..1>` | 0 | PoreTiling/FinePoreTiling ×0.5（v2d 已停） |
| `-CBJQMainPpvExposureBias=<float>` | 未设置 | 改 PPV AutoExposureBias（v2e 已停） |
| `-CBJQMainEnvLight=<0..4>` | 0 | 运行时 SkyLight（Round07 已停） |
| `-CBJQMainPerfLog` | off | 输出帧时统计（Round06） |

---

## 3. 关键场景与资产事实（Verified）

### 3.1 `L_Main` 大厅

- 6 盏 Movable 方向光（actor 名 / 位置 / 强度 / 色 / 优先级）：
  - KeyWarm `DirectionalLight_3` @(420,-40,260) 4.4 (1.0,0.815,0.658) p3
  - FillCool `DirectionalLight_4` @(360,260,180) 1.9 (0.831,0.896,1.0) p0
  - FillWarm `DirectionalLight_5` @(380,-320,160) 1.5 (1.0,0.784,0.687) p1
  - RimCyan `DirectionalLight_6` @(-340,180,250) 4.2 (0.72,0.90,1.0) p2
  - RimWarm `DirectionalLight_9` @(-300,-220,230) 2.8 (1.0,0.82,0.58) p4
  - Top `DirectionalLight_10` @(0,0,400) 1.5 (0.90,0.95,1.0) p5
- 0 SkyLight / 0 点光 / 0 聚光 / 0 矩形光；无地面网格。
- 1 个 unbound PPV `PostProcessVolume_1`：bloom 0.10 / threshold 0.75、vignette 0.30、AutoExposureBias 0.25、min=max 1.0、saturation 1.12、contrast 1.29、white_temp 6000、indirect 0.8。
- 背景 `MainBGPlane`：`/Engine/BasicShapes/Plane`，loc (-262,104,58)、rot pitch 90、scale (6,13.333,1) → 约 600×1333cm 竖直 2D 板；材质 `/Game/CBJQ/MainUI/M_MainBG`（Surface/Opaque/**Unlit**），贴图 `T_Main_BG_001`（2400×1080），`cast_shadow=false` → **不受方向光/PPV 曝光以外灯光影响，是 v2f 背景不变的原因**。
- 角色：`girl001`，默认时装 `skin01101`，站位 (0,126,96)，朝向相机；`lobby_mat applied=3 source=SkinC/weak`（只覆盖 face01/body00 皮肤槽）；body bounds origin (5.135,119.702,89.941)、extent (38.044,38.692,82.505) → 身高 165.01cm，**脚底 z=7.44**，foot_xy (5.13,119.70)。
- 默认动画：face `girl001_dlg_rest_idle01`（**闭眼**）、body `girl001_show_stand01`；睁眼用 `-CBJQMainFaceClip=dlg_stand01`。呼吸/摇摆由 GameMode Tick 驱动。
- 机位（各轮一致）：full loc(500,40,148) look(0,80,92) FOV38；half center(5.135,119.702,119.643) height 95.7064 frac 0.72 FOV35 dist 374.74 loc(374.455,56.179,119.643) rot Y=170.240619；face center(-0.025,120.888,153.337) height 29.9266 frac 0.48 FOV35 dist 175.77 loc(173.200,91.093,153.337)（隐藏武器）。
- 眼睛：大厅默认已启用 Eye V4 试点（`r.CBJQ.PilotEye=1` → `MI_girl001_eye01_V4_inst`，ClearCoat，10 个标量相对 V3 调整）。

### 3.2 材质槽与参数（girl001 / skin01101）

- **皮肤 3 槽**：`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst` → `MI_UpgradeFace_girl001_face01_inst` / `_inst_2` / `MI_UpgradePBR_girl001_body00_inst`，父材质 **`M_Char_Skin_CWeak`**（`MSM_SUBSURFACE_PROFILE`，`SP_Char_Skin_CWeak`）。
  - 8 张贴图：Diffuse、BloodMask、DetailAlbedo、RoughnessTex（`T_Char_girl001_{Face,Body}RoughC_weak_r`）、OilMask、皮肤法线（`T_girl001_face01_skin_n` / `T_girl001_body00_n`）、PoreNormal、FinePoreNormal。
  - MI 标量：face BloodStrength 0.16、DetailStrength 0.42、RoughnessScale 1.0、OilStrength 0.20、Specular 0.46、OilSpecBoost 0.14、PoreTiling 12、PoreStrength 1.2、FinePoreStrength 0.80、FinePoreTiling 14、SubsurfaceStrength 0.70、RimStrength 0.02；body DetailStrength 0.231、OilStrength 0.12、OilSpecBoost 0.08、PoreTiling 14、FinePoreStrength 0.75、FinePoreTiling 16、RimStrength 0.015。
  - 向量：Tint(1,0.965,0.935)、**WarmTint 有效值 (0.990,0.900,0.860)**（母材质默认 (0.93,0.72,0.66) 非有效值）、SubsurfaceTint(0.72,0.36,0.28)、RimTint(1,0.58,0.42)。
  - `SP_Char_Skin_CWeak`：mfp 1.6、world_unit_scale 0.1、color (1,0.28,0.18)、scatter 0.8、normal_scale 0.08、roughness0 0.75 / roughness1 1.3、lobe_mix 0.85、ior 1.55、surface_albedo (0.9106,0.3383,0.2718)。
  - **重要**：`SubsurfaceStrength` 只接 `MP_SUBSURFACE_COLOR`，`MSM_SUBSURFACE_PROFILE` 的 `SubsurfaceProfileBxDF` 不读该引脚 → Round05 标量调它惰性（根因 Verified）。
  - SkinD/weak 相对 SkinC/weak 只差 3 个标量：Specular 0.46→0.62、SubsurfaceStrength 0.70→0.82、OilSpecBoost body 0.08→0.12。
  - **sRGB 根因（Verified）**：母材质按线性 `SAMPLERTYPE_MASKS` 采样 RoughC/Blood/OilMask，但资产 sRGB=True 被解码（face RoughC 均值 0.722→0.484、body 0.694→0.442、face blood 0.229→0.068、oilmask 0.163→0.063）→ 有效粗糙度偏低、血色/油膜权重压到 ~0.3/0.4 倍。5 张蒙版贴图已永久改 sRGB=False。
- **服装**：织物 `body01/body02` → `MI_UpgradePBR_girl001_body01_inst` / `_body02_inst`，父 `M_Char_Outfit_Cloth`（Roughness 0.58、DetailRoughStrength 0.32、Specular 0.45、FuzzBoost 1.15、ClothWeight 0.45、DetailTiling 4.2、DetailNormalStrength 0.38）；皮革 `part01/part01_inst_2` → `MI_UpgradePBR_girl001_part01_inst` / `_inst_2`，父 `M_Char_Outfit_V2`（Roughness 0.52、Specular 0.5、DetailRoughStrength 0.32、DetailTiling 3.0、DetailNormalStrength 0.32）；无金属服装槽。
- **武器**：槽 `wp04a_a001a_inst` → `MI_wp04a_a001a_inst`，父 `M_CBJQ_Character`（MSM_DEFAULT_LIT）：Metallic 0.0（MetallicMap=T_CBJQ_Black_Linear）、Roughness 0.55、Specular 1.0、NormalStrength 1.0。
- **头发 3 槽**：`girl001_hair01_inst`、`_inst_2`、`girl001_hair01_shadow_inst` → `MI_UpgradePBR_girl001_hair01_inst` / `_inst_2` / `_shadow_inst`，父 `M_Char_Hair_V2`（DefaultLit / Masked / two-sided）：Roughness 0.36、Specular 0.6、Anisotropy 0.7、BacklightStrength 0.06、HairFineStrength 0.45；`hair01_shadow` 对应部位 Unknown。
- **RealismPilot** 资产目录只有 Body/Eye/Skin/SkinC/SkinD（69 资产）。

### 3.3 Blender skin_v2（`Pipeline/blender/pilot_common.py::build_skin_material_v2`）

- 仅 3 个皮肤槽（face01_inst/face01_inst_2/body00_inst）→ 78 节点 `RANDOM_WALK_SKIN`：
  - Base = Diffuse(sRGB) + BloodMask×WarmTint(0.93,0.72,0.66) lerp(face 0.14/body 0.05) + Detail×2 lerp(face 0.24/body 0.16)
  - Roughness = RoughC_weak×1.0 clamp 0.18–0.75，OilMask 权重 clamp(Oil×0.75,0,0.60) 向 0.22 lerp
  - Coat Weight=clamp(Oil×0.32,0,0.22)、Coat Rough 0.14、Coat IOR 1.36
  - Normal = 皮肤法线 0.80 + Pore(UV×5.0, 0.40) + FinePore(UV×9.0, 0.26)（DirectX 翻绿）
  - SSS Weight face 0.90/body 0.85、Radius (1.0,0.35,0.2)、Scale face 0.004/body 0.0035m、SSS IOR 1.40、Subsurface Anisotropy 0.80、IOR 1.40、Specular IOR Level 0.46
- 贴图目录：`Evidence/quality/2026-12-31-blender-skin-v2/textures/`（15 PNG + manifest）。
- 场景：girl001 PSK + face01 + outfit + wp07a；PSA `G:\cbjq_recon\anka_pack\animations\legacy_raw\rep_girl001__girl001_ui_login01.psa` frame 60；World 0.55；4 盏 AREA 灯 Key 420 / Fill 150 / Rim 520 / Top 160；地面 z=0；AgX Medium High Contrast；2560×1440 128spp HIP；相机 face 85mm d=1.25m az14 el1、bust 50mm d=1.25m az18 el2、hero 55mm d=5.0228m az28 el5 fill 0.86。
- 已知坑：`TextureLibrary` 同名 PNG 冲突——pilot 的 `girl001_body00_d.png` 实际命中 `girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png`（mean 199/163/153），UE MI 用 `T_girl001_body00_d`（228/173/157，存 `textures/body00_d_ue_girl001.png`）；是否修正 pilot 基线待决策。

---

## 4. 已完成工作（时间线 + 判定）

| 轮次 | 唯一变量 | 提交（代码/文档） | 关键结果 | 判定 |
|---|---|---|---|---|
| 规则升级 | — | `7ca1a30` | 全局 `C:\Users\曹力文\.config\opencode\AGENTS.md`（备份 `AGENTS.md.bak-20261231`）+ 仓库 `docs/opencode/AGENTS.md` 合并；建 CURRENT/DECISIONS/BACKLOG | 完成 |
| Round01 补光 | 补光组 ×0.5 | `25e3c00` / `6276fcd` | 角色区亮度仅 −1.7~−2.7%，白发高光/脸颊/暗衣无可见层次改善；睁眼复查（`48789d1`）眼窝无改善 | 保留 A，方向关闭 |
| Round02 接触阴影 | `-CBJQMainContactShadow=1` | `b0ef912` / `712b6e6` | full MAE 0.7997、脚部 luma −18.5、A2 +0.009；girl002a 复查 −18.08 PASS | **保留 B 候选** |
| Round03 武器金属 | `-CBJQMainOutfitWeaponMetallic=0.9` | `aa8d5e3` / `e9ac194` | full MAE 0.5467、武器 ROI −15.75；half 0.7402/−17.96；服装控制区噪声级；哑光卡其→深炭黑金属 | **保留 B 候选**（偏暗待美术决定） |
| Round03b 皮革 | Roughness 0.38 / 0.20 | `0787d8b` `dd00e7d` `255aa86` | 0.38 ROI −0.52/−0.82；0.20 +0.55/+0.46；两轮均不可见 | 方向停止 |
| Round04 头发 | Roughness 0.52 / 0.20 | `9d325c4` `2bbba25` `547f230` | 0.52 头发 ROI +0.62/+0.40/+0.32；0.20 −0.18/−0.20/−0.16；均不可见；眼睛已是 V4 对照不变 | 方向停止 |
| Round05 皮肤 | SubsurfaceStrength 0.82 / Specular 0.62 / 0.80 | `4c310c2` / `183aa4e` | Subsurface 0.01–1.00 全无差异（惰性，根因接错引脚）；Specular 0.62 弱正向不可见；0.80 不可见且脸部 luma≥250 占比翻倍（触白） | 方向停止 |
| Round06 性能 | TSR ScreenPercentage 100→67 | `f05028e` / `9ac498f` | full 4.17→3.413ms（240.0→292.9fps，1.222×/+22.03%），p95 4.85→4.20ms（1.156×），face 1.252×；MAE 0.5433/0.5615；发丝区 grad 0.894/lap 0.878 | 保留 A 默认；**TSR 67 性能候选**；新增 `-CBJQMainPerfLog` |
| 证据入库 | — | `d6bf364` | Evidence/quality 全部入 Git（round01 `shots_run.json.gz`） | 完成 |
| Round07 环境光 | `-CBJQMainEnvLight=1` / `=4` | `ce4a01a` / `8e61ae3` | SkyLight SLS_CapturedScene（sky_distance=5.0）irr_l0=0.11261；1x/4x 均无可见收益（4x 仅均匀提亮暗部+略压平对比） | 方向停止（开关默认关） |
| Blender 皮肤 v2 | `skin_v2` 材质路径 | `746022c` / `568a2b5` | face/bust/hero 三张审图 PASS：去塑料/蜡像、毛孔/血色/SSS/唇部湿润可见；face 皮肤 ROI Δluma +1.31、Δsat +0.0142、std 36.29→35.84 | **保留 Blender 候选** |
| UE 皮肤 v2/v2b | RoughnessScale 1.5 / SkinV2 组合 | `959a75b` / `9de91ea` | 身体 ROI 可测改善（full MAE 2.29 vs 噪声 0.69、Δluma +1.26、std −1.96），脸部仅细微；v2b 与 v2 几乎同值、血色不可辨 | 两轮无明确可见改善，停止 |
| UE 皮肤 sRGB 修正 | 5 张蒙版 sRGB=False | `2c26085` | face 脸部 MAE 1.750 vs 噪声 0.880、luma≥250 0.394%→0%、p99 −8；身体 Δluma +1.1/+1.2、std −1.9~−2.4；血色未增（WarmTint R/G 反了）、无油光 | **保留为永久新基线** |
| UE 皮肤 v2c | `-CBJQMainSkinWarmTint=1` | `d22d355` / `ec8b163` | WarmTint 有效 before (0.990,0.900,0.860)→(1.000,0.450,0.380)；Δ(R−G) +1.39~+2.33（A2 噪声 ≤0.064）；Δluma −0.63~−1.24；服装控制区不变 | **保留 B 候选** |
| UE 皮肤 v2d | `-CBJQMainSkinPoreTiling=1` | `a35c54f` / `58477f3` | 6 行读回生效；face 脸部 Δgrad +0.22%/Δhp +0.79%（<1%）；无可见毛孔 | 方向停止 |
| UE 皮肤 v2e | `-CBJQMainPpvExposureBias=-0.25` | `75ba020` | 脸部 225→211、sat +0.073、Δ(R−G)+9.44；但全图 −20 luma、背景 −21~−25、服装 −18 | 不保留（整帧灰） |
| UE 皮肤 v2f | `-CBJQMainLightScale=0.7` | `9800d71` / `dd527a2` | face 脸部 225.0→210.6、sat +0.0753、Δ(R−G)+9.75、grad +13.54%；**背景 ROI Δluma −0.007/+0.004/+0.001**；服装/头发/眼睛 −15~−19 | **保留 B 候选 → 用户决定设默认** |
| Blender AI 放大 1 | albedo 4K（Real-ESRGAN） | `9cb0b5c` | 脸部高频 1.104、bust 1.057、hero 1.000；2K 下不可见 | 暂不保留，追加第 2 轮 |
| Blender AI 放大 2 | 全部 14 张皮肤贴图 4× | `2c3a692` / `dd527a2` | 脸部高频 1.080、hero 0.992；法线副作用（Pore XY 方差 −10~−20%、face_skin_n 被抹平） | 方向停止 |
| Blender v2f 灯光 | 4 盏 AREA 灯 ×0.7（World 不变） | `81b60ec` | face 脸部 182.82→166.67（−16.15）、Δsat +0.0274、高频 1.002；背景 ROI Δluma +0.001 | PASS（展示对照） |
| **v2f 设默认** | `LightScale` 默认 1.0→0.7 | `b0fa551` | 5/5 exit=0：default vs v2f B MAE 0.335/0.390/0.382；override1 vs v2f A 0.349/0.366；背景 Δ≈0；log_check ok | **PASS，已生效** |

> 说明：Round01–07 的原始截图/日志在 `Evidence/quality/2026-12-31-round0X-*/`；各轮压缩审图板与报告在 `docs/screens/lookdev/round0X/`、`ue-skin-*/`、`blender-*/`。

---

## 5. 数字速查（关键指标）

- **v2f 设默认验证（`b0fa551`）**：default_{full,half,face} vs v2f B MAE 0.3354/0.3902/0.3820、PSNR 51.37/49.17/49.26、changed>4 0.066/0.284/0.288%、changed>20 ≤0.006%（TSR 重跑噪声带 0.31–0.39）；override1（`-CBJQMainLightScale=1`）vs v2f A full MAE 0.3491/50.03dB、face 0.3655/49.78dB；背景 ROI Δluma default 0.000/−0.005/−0.005、override1 −0.014/−0.011。
- **UE v2f 相对旧默认（×1.0）**：face 脸部 ROI luma 225.0→210.6（−14.39）、p05 −22、max −9、sat +0.0753、Δ(R−G)+9.75、grad +13.54%；full 脸部 −16.67/grad +42.58%；half 身体 −18.33/grad +50.19%/hp +60.53%；服装控制区 −19.38/−18.48/−15.20；皮肤 luma≥250 全 0%。**仍比 Blender v2 脸部 181.5 亮 ~29。**
- **Blender skin_v2**：face 全图 MAE 0.3107/PSNR 43.97；face 皮肤 ROI Δluma +1.31、Δsat +0.0142、std 36.29→35.84；bust +2.06；hero 大腿 +1.04；皮肤 ROI luma≥250 0%。
- **Blender v2f（灯 ×0.7）**：face 脸部 182.82→166.67（−16.15）、Δsat +0.0274、p05/p95 108.2/208.3→87.0/194.7、高频 1.002；bust 脸部 −15.46/高频 0.882；hero 脸 −13.22/大腿 −15.47/高频 0.923·0.896；全图 luma≥250 face 0.2255%→0.0464%；背景 ROI Δluma +0.001、changed>4 0%。
- **TSR 67**：full A 3 次 avg 4.17ms/240.0fps（p95 4.853、p99 5.14）→ B 3 次 avg 3.413ms/292.9fps（p95 4.197、p99 4.653）；face A 4.17→B 3.33ms（1.252×）。注意：A 240fps 恰为显示器 240Hz 周期但 B 293fps >240，已确认 r.VSync=0、无全局上限；指标口径是 game-thread tick 墙钟间隔（非 GPU 硬件时间戳）。
- **UE sRGB 修正**：face 脸部 MAE 1.750 vs 噪声 0.880、Δluma +0.545、p99 −8、max −11、luma≥250 0.394%→0%；half 脸部 2.039 vs 1.224、≥250 归零；身体 full 2.361 vs 0.955、half 2.778 vs 1.140、Δluma +1.1/+1.2、p05 +5~+8、std −1.9~−2.4；门控块覆盖整脸 + 大腿；服装控制区同噪声；Δ(R−G) face −0.551/half −0.984/body −1.28~−1.33（略降）。
- **UE WarmTint v2c**：Δ(R−G) face 脸部 +1.562、half 脸部 +1.615、half 身体 +2.328、full 脸部 +1.391、full 身体 +1.664；Δ(G−B) +0.41~+1.06；Δluma −0.63~−1.24；ROI MAE 为噪声 2.0–2.6×。

---

## 6. 缺口 / 未知 / 已知问题

1. **其他大厅角色未在默认 ×0.7 下重拍**（girl002a、girl007 等）；girl002a 仅 Round02 接触阴影复查过（lobby_mat applied=0，默认材质）。默认压光对全员生效，是否偏暗需复查。
2. **WarmTint=1 与默认 ×0.7 组合未测**（WarmTint 是在 ×1.0 灯下测的）。
3. **UE 皮肤仍无 Coat/油光层、SSS 仅 SP 默认、毛孔在 1080p 被 mip 抹平**（v2d 证明 512px 毛孔贴图 6–7 次/UV 在脸宽 120–190px 下仍被平均）；脸部 210.6 vs Blender v2 181.5；SSS 根因（SubsurfaceStrength 引脚不读）已查清但未改母材质/SP。
4. **UE 大厅环境**：无 SkyLight/反射捕获/地面/3D 背景；SkyLight SLS_CapturedScene 1x/4x 无效（irr_l0 低、6 灯主导）；Round07 指出要接近原版需 3D 大厅 + 反射捕获 + 灯光重平衡（美术/架构方向，需用户决定）。
5. **头发/眼睛材质**：头发仅 Roughness 测过（停止）；Specular 0.6→0.4、BacklightStrength 0.06→0.15、Anisotropy 调整、眼睛 ClearCoatRoughness/WetStrength 未测；`hair01_shadow` 槽部位 Unknown。
6. **接触阴影**：仅 strength=1 一档，无真实地面网格投影；半身机位脚底不在框内（只能 full 判断）。
7. **武器金属**：偏暗（无反射捕获/SkyLight），是否降 roughness（0.55→?）或加反射捕获需美术决定。
8. **TSR 67**：仅静态冻结帧；未测 75/85 折中、运动拖影/发丝闪烁、VRAM、UI 文字、插帧、FSR/OpenSR/DLSS 对照（FSR 偶发 exit=3 RHI 崩溃，1/3 概率）；未测 GPU 硬件时间戳/PresentMon。
9. **Blender pilot**：仅 studio 4 灯 + frame 60 + girl001；`girl001_body00_d` 同名冲突（pilot 命中 girl001_01 副本 vs UE 较亮版）是否修正未决；AI 贴图放大已停（2K 下 1K 贴图已超采样，通用 RGB 超分不适合法线）。
10. **显式 `-CBJQMainLightScale=0.8` 等档位未实拍**（代码 clamp 路径保证，未验证图像）；旧 v2f 证据日志无 `default=` 字段（历史语义，`check_lookdev_ue_skin_v2f_logs.py` 仅用于旧证据）。
11. **其他 ROADMAP 项**：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 验收发布 / FSR 崩溃排查。
12. **uassets 不入 Git**：5 张 sRGB 修正、任何资产改动都在本机 `CBJQ/Content/...`；换机/克隆需重做（备份在 `Evidence/quality/2026-12-31-ue-skin-asset/backup/`，但资产文件本身 gitignored）。

---

## 7. 建议下一步（按优先级，含验证方法）

> 每轮遵守：**一个主要目标 + 唯一变量**；A/B/A2 三轮；先构建 50/50；日志核对不变量；总控/审图者必须实际看图；连续两轮无可见收益就停止方向；改默认前先问用户（除非用户已明确授权）。

### P0（低风险，建议马上做）
1. **默认基线上的组合与复查**
   - `-CBJQMainSkinWarmTint=1` 叠加默认 ×0.7（新基线）拍 A/B/A2 × full/half/face，看是否仍克制、无脏色；若好，问用户是否也设默认。
   - 换 `girl002a` / `skin02202`（或 girl007）在默认 ×0.7 下拍 full/half/face 各 1 张，确认其他角色不过暗；记录 `lobby_mat` 差异（girl002a applied=0）。
   - 复用 `Pipeline/run_lookdev_ue_skin_v2f_default.ps1` / `run_mainmenu_shots.ps1` 模板；输出 `Evidence/quality/2026-12-31-v2f-default-*`。
2. **候选是否默认（问用户或用户授权后）**
   - 接触阴影 `-CBJQMainContactShadow=1`、武器金属 `-CBJQMainOutfitWeaponMetallic=0.9` 已在 ×1.0 灯下审图通过，可在默认 ×0.7 下各拍 1 组 full/half 复核后询问是否并入默认。

### P1（皮肤材质继续对齐 Blender skin_v2）
3. **UE 皮肤母材质/SP 级升级**（建议下一条主线；当前 Blender 好看的核心）
   - 目标：在 UE 实时复现 Blender skin_v2 的三项核心——① Coat/油光层（由 OilMask 驱动，类似 Blender Coat Weight=Oil×0.32、Rough 0.14；现 UE 仅 roughness lerp + OilSpecBoost）；② SP_Char_Skin_CWeak 参数/SSS 强度（mfp/color/scatter/lobe_mix 等，改资产需备份+恢复流程）；③ 毛孔法线合成（基础法线 + Pore/FinePore 的合成/归一化，或更近机位/更高分辨率验证）。
   - 注意：`M_Char_Skin_CWeak` 是母材质资产（uasset 不入 Git），改动前备份到 `Evidence/quality/.../backup/`；优先做运行时开关 + MID 能测的部分，母材质改动需用户授权并记录恢复方式。
   - 验证：A/B/A2 × full/half/face；face 脸部 ROI 目标 luma ~185–195、Δsat、Δ(R−G)、grad/hp 提升；对照 `docs/screens/lookdev/blender-skin-v2/` 审图板。
4. **头发/眼睛材质**（可并行规划，但 UE 编译/拍摄串行）
   - 头发：Specular 0.6→0.4、BacklightStrength 0.06→0.15、Anisotropy 调整（逐项单变量）；眼睛：ClearCoatRoughness/WetStrength（需新增运行时开关）；`hair01_shadow` 槽先确认部位。

### P2（架构/美术方向，需用户拍板）
5. **3D 大厅 + 反射捕获 + 灯光重平衡**：最大观感差距来源（无 GI/无环境反射/2D 背景板/无地面）；建议用户决定是否投入（3D 场景 + 真实地面/环境反弹 + Reflection Capture 或指定 cubemap + 主光/顶部光/曝光重平衡）。派生估算：只改运行时灯光 50–60% → 3D 大厅+反射 70–80% → 材质升级 85–95%（静态展示档）→ 高模脸/发丝+高清贴图才谈得上剑星同档（游戏内动态约为静态 8–9 折）。成本估算（Assumed，未外包验证）：方案 A 材质/贴图/灯光 1–2 周 ~0–1 万元 → 70–80%；方案 B 4K PBR 贴图 2–4 周 ~1.5–4 万元 → 80–85%；方案 C 高模脸/发丝 4–8 周 ~4–10 万元 → 90%+；方案 D 整套管线每角色 2–3 月 10 万+。

### P3（性能与收尾）
6. **TSR**：是否把 67% 设默认，或测 75/85 折中；补测运动拖影/发丝闪烁（录屏/连续帧）、VRAM、UI 文字清晰度（去掉 NoUI）。
7. **ROADMAP**：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 验收发布；FSR 退出崩溃排查。

---

## 8. 给下一个 AI 的操作须知（Do / Don't）

**必读**：`AGENTS.md`、`docs/opencode/AGENTS.md`（工作纪律）、`CURRENT.md`、`DECISIONS.md`、`BACKLOG.md`、`docs/LOOKDEV.md`、`docs/QUALITY.md`、`ROADMAP.md`、`docs/LOCAL_HARDWARE.md`；历史 `HANDOFF_NEXT_SESSION.md` 很大（171KB），只看顶部最新。

**规则要点**：
- 中文回答，先结论后细节；事实分 **Verified / Derived / Assumed / Unknown**；不把推测写成已验证。
- 实现类任务（写代码/拍摄/改文件）默认**派 worker**；总控只做规划、派单、审图与验收；**视觉任务必须总控实际看图片**；PASS / FAIL / SKIP / BLOCKED 分开记录；功能/资源/正常退出分别判断；连续两轮无新证据或可见收益就停。
- 每轮一个主要目标；重要架构变更和美术方向由**用户**决定；用户问句/讨论 ≠ 开工（「你看着往下做就行」仅指已授权的连续任务，不覆盖新方向）。
- 改默认值/改资产/删文件/git push 前确认（本轮用户已授权 push 的除外；push 用 `git push origin main`，别把 token 写进 remote/文件）。
- 截图/拍摄任务**串行**（共用 UE 输出目录/GPU）；worker 任务单写清目标、可观察通过条件、证据路径、预算、触发条款（完成后 `tools.opencode.session.prompt` 给总控 `ses_d3654b110ffdQJEU91uWXBzmfB` 发 3–6 行摘要 +「请总控审图并决定下一轮修改」；不可用则回复首行 `[TRIGGER:总控]` + 写 `DONE.flag`）。
- 每轮结束：更新 `CURRENT.md`（状态/本轮/下一步）、`DECISIONS.md`（技术结论 bullet）、`BACKLOG.md`、`docs/screens/README.md`，写 `docs/screens/lookdev/<round>/report.md` + review JPG + metrics/log_check/investigation，原始证据放 `Evidence/quality/<日期>-<轮次>/`（入 Git，注意体积），提交推送（代码/脚本、证据/文档可分开提交）。

**环境坑（都踩过）**：
- PowerShell 控制台 GBK：读中文文件用 read 工具或 UTF-8，写脚本落盘 UTF-8；不要用 shell 输出中文长文判断内容。
- **不要从 `%TEMP%\opencode` 运行 python**（里面的 `struct.py` 会遮蔽 stdlib 破坏 PIL）；脚本放 `Pipeline/` 或项目目录。
- UE 截图：**相机不能在拍照帧才切**（会被 TSR/运动模糊拖成糊图）；自定义机位在 `Now>=1.5s` 应用并保持静止；`FreezePose` 同。
- UE_LOG 格式串对 `TCHAR` 数组不要加 `*`（编译错误）。
- 偶发 `exit=3` D3D12 RHI 崩溃（`Source width out of bounds for BackBuffer0`）：同参数重试 1 次并在 `shots_run.json` 记 `retryNote`。
- 构建前确认 `UnrealEditor.exe` / `UnrealEditor-Cmd.exe` 未运行（脚本会拒绝）；默认 50 tests，不能降标准。
- 公开仓库敏感扫描：确认 report/脚本不含 token/key/隐私；不把 API key/token/密码写进文件或聊天。
- 审图页给用户看：browser 只能打开 session workspace（`C:\Users\曹力文\Documents\默认项目`）内文件 → 把 review JPG 复制到 `lookdev_review\` 再写 HTML 用 `tools.browser.tabs.open({path:"lookdev_review/xxx.html"})`；若标签页失效（ERR_CONNECTION_RESET）重开即可。
- 每轮 screenshot 参数模板见 §1；默认灯已 ×0.7，**新实验的 A 基线就是 ×0.7 画面**（传 `-CBJQMainLightScale=1` 才是旧 A）。
- Blender：`D:\tools\blender-5.2.6\blender.exe`；`Pipeline/blender/run_blender.ps1`；皮肤 v2 贴图在 `Evidence/quality/2026-12-31-blender-skin-v2/textures/`；v2f 灯光对照脚本 `Pipeline/blender/render_v2f_ab.py`（4 盏 AREA 灯 Key/Fill/Rim/Top = 420/150/520/160，World 0.55）；新脚本不要改旧脚本默认行为。

---

## 9. 文件索引

- **根文档**：`AGENTS.md`（Codex 项目规则）、`docs/opencode/AGENTS.md`（总控规则）、`CURRENT.md`、`DECISIONS.md`、`BACKLOG.md`、`ROADMAP.md`、`HANDOFF_NEXT_SESSION.md`、`PLAN_BRIEF.md`、`docs/LOOKDEV.md`、`docs/QUALITY.md`、`docs/LOCAL_HARDWARE.md`。
- **代码**：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h/.cpp`（大厅 GameMode、全部运行时画质开关、Lookdev 函数、PerfLog）、`CBJQ/Source/CBJQ/CBJQOperativeCharacter.cpp`（`-CBJQCharacterFreezePose`、角色动画/材质）、`CBJQ/Source/CBJQ/CBJQTests.cpp`（50 tests）。
- **Pipeline 脚本（UE 画质）**：`run_lookdev_round01.ps1`、`run_lookdev_round01_openeye.ps1`、`run_lookdev_round02.ps1`、`run_lookdev_round02_recheck.ps1`、`run_lookdev_round03.ps1`、`run_lookdev_round03b.ps1`、`run_lookdev_round04.ps1`、`run_lookdev_round05.ps1`、`run_lookdev_round05b.ps1`、`run_lookdev_round05c.ps1`、`run_lookdev_round06.ps1`、`run_lookdev_round07.ps1`、`run_lookdev_ue_skin_v2.ps1`、`run_lookdev_ue_skin_v2b.ps1`、`run_lookdev_ue_skin_asset.ps1`、`run_lookdev_ue_skin_v2c.ps1`、`run_lookdev_ue_skin_v2d.ps1`、`run_lookdev_ue_skin_v2e.ps1`、`run_lookdev_ue_skin_v2f.ps1`、`run_lookdev_ue_skin_v2f_default.ps1`，以及对应的 `make_*_board.py` / `check_*_logs.py` / `Pipeline/ue/probe_*.py`。
- **Pipeline 脚本（Blender）**：`Pipeline/blender/pilot_common.py`、`pilot_import.py`、`pilot_render.py`、`render_closeups.py`、`render_skin_v2_ab.py`、`render_ai_upscale_ab.py`、`render_v2f_ab.py`、`run_blender.ps1`；`Pipeline/make_blender_skin_v2_board.py`、`make_blender_ai_upscale_board.py`、`make_blender_ai_upscale2_board.py`、`make_blender_v2f_board.py`。
- **报告/审图板**（`docs/screens/lookdev/`）：`round01`…`round07`、`blender-skin-v2`、`ue-skin-v2`、`ue-skin-v2b`、`ue-skin-asset`、`ue-skin-v2c`、`ue-skin-v2d`、`ue-skin-v2e`、`ue-skin-v2f`、`ue-skin-v2f-default`、`blender-ai-upscale`、`blender-ai-upscale-2`、`blender-v2f`；索引 `docs/screens/README.md`。
- **本地原始证据**（`Evidence/quality/`）：`2026-12-31-round01`（含 openeye）、`round02-contact`（含 recheck）、`round03-outfit`、`round03b-leather`（含 -020）、`round04-hair-eye`（含 -020）、`round05-skin`、`round05b-skin-specular`、`round05c-skin-specular-080`、`round06-perf`、`round07-envlight`（含 -4x）、`blender-skin-v2`、`ue-skin-v2`、`ue-skin-v2b`、`ue-skin-asset`（含 backup）、`ue-skin-v2c`、`ue-skin-v2d`、`ue-skin-v2e`、`ue-skin-v2f`、`ue-skin-v2f-default`、`blender-ai-upscale`、`blender-ai-upscale-2`、`blender-v2f`、`blender-look`。
- **审图页（workspace）**：`C:\Users\曹力文\Documents\默认项目\lookdev_review\`（`index.html`、`blender.html`、`ai_upscale.html`、`skin_rounds.html`、`v2f_blender.html` 及对应 JPG）。

---

## 10. 用户偏好与决策记录（供理解上下文）

- 美术方向：**半写实二次元（Stylized Realism）**——保留二次元脸型/五官比例/角色辨识度，追求更自然皮肤光照、头发眼睛层次、布料/皮革/金属区分、可信环境光照与空间关系、近景与游戏距离都好看；避免过度真人化、塑料感、蜡像感、过度锐化；**基础画面不依赖神经渲染**（DLSS-NR 暂停）。
- 用户对画质实验的要求：严格按 `docs/LOOKDEV.md`：固定拍摄条件、最小变量、A/B 对照、总控实际审图、恢复默认、记录客观+主观、缺图标部分完成、不提交大图/不改默认预设/不自动开始下一轮（除明确授权）。
- 用户关于工作方式：总控 + worker 自动协作，自主连续推进；减少猜测/重复劳动；证据分级；验收分开记录；视觉任务必须实际看图；上下文分层；实现类任务默认派 worker；讨论/问句先讨论，别直接开工。
- 用户关于目标与成本：想要剑星那种效果；当前 Blender 渲染腿不错、脸有点塑料；认同「先在 Blender 渲染里改材质拿到好效果，再接回 UE 实景」；对 AI 4K 贴图升级感兴趣（两轮验证在 2K 下不可见，已停）；询问过重做成本（估算见 §7 P2）。
- 用户最近一次决策：「还不错设置成默认吧」→ v2f 灯光 ×0.7 已设为大厅默认（`b0fa551`）。

---

*本文件由总控 AI 于 2026-12-31 生成；如需更新，请同步 `CURRENT.md` / `DECISIONS.md` 并提交推送。*
