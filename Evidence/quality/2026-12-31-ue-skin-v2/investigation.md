# UE skin v2 调查：UE 实景皮肤为什么没有 Blender v2 质感，以及本轮单变量选择

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`568a2b5`（本轮改动未 commit）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2\`。

来源（均为实读/实测）：
- 资产探测（UE 5.9 Python，NullRHI）：`Pipeline/ue/probe_ue_skin_v2_graph.py` → `skin_graph_probe.json`；`Pipeline/ue/probe_ue_skin_v2_consts.py` → `skin_graph_probe2.json`；报告 `Evidence/quality/ue_skin_v2_probe_report.json` / `ue_skin_v2_probe2_report.json`（均 ok=true / errors=[]）。
- 引擎着色器源码：`D:\Epic Games\UE_5.9\UE_5.9\Engine\Shaders\Private\ShadingModels.ush`（SubsurfaceProfileBxDF 第 593 行起）；`Engine\Source\Runtime\Engine\Private\Materials\HLSLMaterialTranslator.cpp`（SAMPLERTYPE_Masks 第 7018 行附近）。
- 材质构建脚本：`Pipeline/ue/character_materials.py` 第 330 行注释（"subsurface colour (used by Preintegrated Skin / Subsurface; ignored by Profile)"）。
- Round05 证据：`Evidence/quality/2026-12-31-round05-skin/investigation.md`、`skin_probe.json`、9 份日志、`metrics.json`；Round05b/05c 报告与日志（`Evidence/quality/2026-12-31-round05b-skin-specular/`、`.../2026-12-31-round05c-skin-specular-080/`）。
- Blender v2：`Evidence/quality/2026-12-31-blender-skin-v2/textures/`（14 张源 PNG + `manifest.json`）、`docs/screens/lookdev/blender-skin-v2/report.md`、`Evidence/quality/2026-12-31-blender-skin-v2/review_face_AB.jpg`。
- 图像像素：Round05 `A_face.png/A_half.png/A_full.png`、`review_face_AB.jpg`；Blender v2 `B/closeup_face_2k.png`、`review_face_AB.jpg`。

## 1. Verified（已核实）

### 1.1 母线：`M_Char_Skin_CWeak` 节点图完整、所有参数/贴图都接线（`skin_graph_probe.json`）
52 个表达式全部从输出可达（`reachable_from_outputs=52`，`unreachable_nodes=[]`），`error_expressions=[]`。MI 的 8 张贴图与 12 标量均为有效覆盖（`mis` 重读一致，父 `M_Char_Skin_CWeak`）：

| 输出引脚 | 接线（经 `get_material_expression_input_names` / `get_inputs_for_material_expression` 实读） | 关键常量 / 参数 |
|---|---|---|
| BASE_COLOR | `LinearInterpolate_4( Multiply_18, Multiply_20, DetailStrength )`；`LinearInterpolate_3( DiffuseTex, DiffuseTex*WarmTint, BloodMaskTex*BloodStrength )`；`Multiply_18 = LinearInterpolate_3*Tint`；`Multiply_20 = Multiply_18 * (DetailAlbedoTex * Constant_2)` | `Constant_2=2.0` |
| ROUGHNESS | `LinearInterpolate_5( Constant_3, RoughnessTex*RoughnessScale, OilMaskTex*OilStrength )` | `Constant_3=0.0`（即 lerp(0, rough*scale, oil*strength)） |
| NORMAL | `Normalize( NormalTex + PoreNormalTex*PoreStrength + FinePoreNormalTex*FinePoreStrength )`，Pore/FinePore UV = TextureCoordinate(0) × PoreTiling / FinePoreTiling | — |
| SPECULAR | `Add_3( Specular, OilMaskTex*OilSpecBoost )` | — |
| SUBSURFACE_COLOR | `Multiply_29( DiffuseTex*SubsurfaceTint, SubsurfaceStrength )` | `SubsurfaceStrength` 只接到这里 |
| EMISSIVE_COLOR | `Fresnel(exponent 5.0, base 0.04) * RimStrength * RimTint` | — |

8 张贴图在 MI 中的对象与 Round05 探测一致：`DiffuseTex T_girl001_face01_d`、`NormalTex T_girl001_face01_skin_n`、`BloodMaskTex T_Char_girl001_FaceBlood_r`、`DetailAlbedoTex T_Char_girl001_FaceDetail_d`、`RoughnessTex T_Char_girl001_FaceRoughC_weak_r`、`OilMaskTex T_Char_girl001_OilMask_r`、`PoreNormalTex T_Char_girl001_Pore_n`、`FinePoreNormalTex T_Char_girl001_PoreFine_n`；采样器类型分别为 COLOR / NORMAL / MASKS / MASKS / MASKS / MASKS / NORMAL / NORMAL（`skin_graph_probe.json`）。材质默认 shading=`MSM_SUBSURFACE_PROFILE`，`subsurface_profile=/Game/CBJQ/RealismPilot/SkinC/SP_Char_Skin_CWeak`，blend=OPAQUE，无编译错误（0 条 `error_expressions`；Round05/05b/05c 日志 `Failed to compile`=0、`LogMaterial: Error`=0）。

### 1.2 `SubsurfaceStrength` 惰性的根因（Verified）
- 材质里 `SubsurfaceStrength` **只**驱动 `MP_SUBSURFACE_COLOR`（Multiply_29）；`BaseColor/Roughness/Normal/Specular/Emissive` 都不经过它。
- 引擎 `ShadingModels.ush` `SubsurfaceProfileBxDF`（第 593–660 行）在 `SHADINGMODELID_SUBSURFACE_PROFILE` 下只使用 `GBuffer.DiffuseColor/SpecularColor/Roughness` 与 `SubsurfaceProfile` LUT，**不读取 `ExtractSubsurfaceColor(GBuffer)`**；`BasePassPixelShader.usf` 第 1366/1409/2054/2086 行的 `SubsurfaceColor` 只用于 `SHADINGMODELID_SUBSURFACE`/PREINTEGRATED 等。构建脚本 `character_materials.py` 第 330 行注释同样写明 "ignored by Profile"。
- 因此 Round05 的 `SubsurfaceStrength 0.01↔1.00` 零差异（ROI Δluma −0.001）是**接线到被着色模型忽略的引脚**，不是采样/渲染问题。SSS 真实由 SP 资产驱动（见 1.3），MID 标量无法改。

### 1.3 SP 资产实体字段（`skin_graph_probe.json`，Verified）
`SP_Char_Skin_CWeak`（SubsurfaceProfile）`settings`：`mean_free_path_distance=1.6`、`world_unit_scale=0.1`、`mean_free_path_color=(1.0,0.28,0.18)`、`scattering_distribution=0.8`、`normal_scale=0.08`、`roughness0=0.75`、`roughness1=1.3`、`lobe_mix=0.85`、`ior=1.55`、`surface_albedo=(0.9106,0.3383,0.2718)`、`enable_burley=True`、`implementation=SIH_AFIS`。`CStrong` 为 `mfp=2.0`、`color=(1.0,0.25,0.16)`、`scattering=0.85`。→ SP 存在且非空；但有效散射尺度（1.6×0.1=0.16 世界单位换算）明显小于 Blender v2 的 `RANDOM_WALK_SKIN` radius 4 mm、SSS weight 0.90，且 `SubsurfaceStrength` 无法调它。

### 1.4 关键缺陷：蒙版贴图 sRGB=True 但按线性 MASKS 采样（`skin_graph_probe2.json`，Verified 资产字段 + Derived 采样行为）
MI 引用的贴图导入设置（`unreal.Texture2D` 实读）：

| 贴图 | 尺寸 | sRGB | compression | 材质采样器 | 用途 | 判定 |
|---|---:|---|---|---|---|---|
| `T_girl001_face01_d` | 1024 | True | TC_DEFAULT | COLOR | BaseColor | 正确 |
| `T_Char_girl001_FaceDetail_d` | 1024 | True | TC_DEFAULT | COLOR | BaseColor detail | 正确 |
| `T_girl001_face01_skin_n` | 1024 | False | TC_NORMALMAP | NORMAL | 基础法线 | 正确 |
| `T_Char_girl001_Pore_n` | 512 | False | TC_NORMALMAP | NORMAL | 毛孔法线 | 正确 |
| `T_Char_girl001_PoreFine_n` | 512 | False | TC_NORMALMAP | NORMAL | 细毛孔法线 | 正确 |
| **`T_Char_girl001_FaceRoughC_weak_r`** | 1024 | **True** | **TC_DEFAULT** | **MASKS (线性)** | Roughness | **错：被 sRGB 解码** |
| **`T_Char_girl001_OilMask_r`** | 1024 | **True** | **TC_DEFAULT** | **MASKS (线性)** | Rough/Oil/Specular 权重 | **错：被 sRGB 解码** |
| **`T_Char_girl001_FaceBlood_r`** | 1024 | **True** | **TC_DEFAULT** | **MASKS (线性)** | 血色混合权重 | **错：被 sRGB 解码** |

- `HLSLMaterialTranslator.cpp` 第 7018 行附近：`SAMPLERTYPE_Masks` 不做任何反解（直接 `DstSampleCode = InSampleCode`），sRGB 解码由贴图资产 `sRGB=True`（sRGB SRV/像素格式）决定 → MASKS 采样得到的是把 0–255 当 sRGB 解码后的线性值（Derived，基于 UE 纹理资源行为；无资产改动可反转）。
- 量化（PNG 源与 Blender v2 的 `textures/` 对应，`face_roughc_weak_r.png` 等实测）：

| 贴图 | 原始 8-bit 值（Blender v2 当线性用）mean / p05 / p95 | UE sRGB 解码后 mean / p05 / p95 | 影响 |
|---|---|---|---|
| `face_roughc_weak_r` | 0.722 / 0.569 / 0.780 | **0.484 / 0.283 / 0.571** | 粗糙度均值被压到 0.48，皮肤整体比 Blender v2 光亮/塑料；局部低至 0.28 → 下巴硬白高光 |
| `body_roughc_weak_r` | 0.694 / 0.624 / 0.753 | **0.442 / 0.347 / 0.527** | 身体同样更光亮 |
| `face_blood_r` | 0.229 / 0.0 / 0.490 | **0.068 / 0.0 / 0.205** | `×BloodStrength 0.16` 后权重峰值 ~0.03 → 血色几乎不可见（脸发白） |
| `oilmask_r` | 0.163 / 0.0 / 0.643 | **0.063 / 0.0 / 0.371** | `×OilStrength 0.20` 后权重峰值 ~0.07、均值 ~0.01 → 油膜/湿润几乎失效 |
| `body_blood_r` | 0.603 / 0.439 / 0.796 | 0.338 / 0.162 / 0.597 | 身体血色同样衰减（×0.14） |

- Blender v2 侧材质参数（`docs/screens/lookdev/blender-skin-v2/report.md` §2）：Roughness = `RoughC_weak` 线性 ×1.0 → clamp 0.18–0.75 → OilMask 权重 `clamp(Oil×0.75,0,0.60)` 向 0.22 lerp。即 Blender 用的就是 0.722 的原始值。
- 该缺陷同时作用于 3 个皮肤槽（face/body 共用 `OilMask`，各自 RoughC_weak/Blood），是全屏皮肤"塑料高光 + 苍白无血色 + 无油光"的直接数值原因之一。

### 1.5 法线合成与 Blender v2 等效性（Derived，数值）
- 法线图实测 XY 标准差：`face_skin_n` 0.054、`face_pore_n` 0.151、`face_porefine_n` 0.158（Z 均值 ~0.98–1.0）。
- UE：`normalize(NormalTex + 1.2*Pore + 0.8*FinePore)` → Z 和 ≈ 1 + 1.2×0.976 + 0.8×0.974 = 2.95，等效 XY 权重 = 0.054/2.95=0.018、1.2×0.151/2.95=0.061、0.8×0.158/2.95=0.043，总 XY std ≈ 0.077。
- Blender v2：基础法线 0.80×0.054=0.043 + Pore 0.40×0.151=0.060 + FinePore 0.26×0.158=0.041，Z 重建 ≈ 0.994，总 XY std ≈ 0.083。
- 结论：MI 的 1.2/0.8 强度恰好补偿了加法归一化的 ~1/3 稀释，法线幅度与 Blender v2 基本一致；**不是**"法线没采样"缺陷。但 1080p 大厅机位脸部只有 ~120px（full）/ ~190px（face preset，`review_face_AB.jpg` 3× 裁切 190×180 像素对应整张脸）宽，而 PoreTiling face=12、FinePoreTiling=14 意味着毛孔贴图每 UV 重复 12/14 次（512² 源，屏幕像素密度远低于 1 texel/px），mip 平均后毛孔法线趋平；基础法线贡献被稀释到 0.018 也难见。这是"毛孔在实景看不见"的次要原因（分辨率/频率问题，非参数缺失）。

### 1.6 实景图对比（Verified 像素统计 + 目视）
- `review_face_AB.jpg`（Round05，A/B 相同）3× 裁切：脸部几乎均一浅桃白、无毛孔/皮纹；下巴/鼻尖有硬白块状高光；眼周有橙色块，但面中血色很弱；整体是"过亮瓷娃娃/塑料"感，与 Blender v2 `review_face_AB.jpg`（B：2× 可见细密毛孔与皮纹、脸颊/唇周血色、嘴唇微湿、无硬高光块）差距明显。
- 像素统计（Round05 `A_face.png`）：
  - face ROI [895,622,992,690]：mean luma **224.44**/255，p05 206.75，p95 237，max 252，luma≥250 占比 0.47%，mean RGB (245.0, 218.8, 199.4) —— 接近顶端的低对比高调。
  - full face ROI [722,215,750,238]：luma mean 225.38，std 9.58，p05 201，p95 232，≥250 0%。
  - Blender v2 face ROI：luma 181.51→182.82，p05 107→108.3，p95 209.9→208.3（mean 低 ~42 luma、动态范围大得多）；B 有毛孔/血色/SSS。
- 大厅灯光（Round05 日志实读）：6 盏 Movable 方向光 intensity 4.4/1.9/1.5/4.2/2.8/1.5（合计 16.3，含正面暖光与左侧青色光），无 SkyLight/反射捕获；PPV `exp_bias=0.25, exp_min=max=1.0, sat=1.12, contrast=1.29, white_temp=6000, bloom=0.1, vignette=0.3, indirect=0.8`。高调多向照明把本就白皙的皮肤推到 224+ luma，进一步压扁微对比与血色（Derived：过曝/高调是 Blender 差异的环境侧原因，且不在皮肤材质开关能完全修复的范围内）。
- 皮肤 cvar（Round05 日志 `LogConfig: Set CVar` 实读）：`r.SSS.Scale=1`、`r.SSS.SampleSet=2`、`r.SSS.Quality=1`、`r.SSS.HalfRes=0`（默认开启，非 0），未见 `r.Skin*` 项目覆盖；配置文件 `CBJQ/Config/*.ini` 无 SSS/Skin 相关覆盖项。

### 1.7 既有实验回顾（Verified）
- Round05：`SubsurfaceStrength 0.70→0.82` 无差异；极端 0.01 vs 1.00 ROI MAE 0.8875、Δluma −0.001（=重跑噪声）→ 与 1.2 根因一致。
- Round05b：`Specular 0.46→0.62` 全图/皮肤 ROI Δluma +0.25~+0.59/255（与 A/A2 噪声同量级），仅 face 3× 可见微弱"高光增强"，不可见。
- Round05c：`Specular 0.46→0.80` face 3× 高光增强但下巴触白（`luma≥250` ROI 0.42%→1.27%，max 252→255），full/half 不可见 → 已停。
- 旧开关（Round03/03b/04/05/05b/07）全部默认关闭，本轮不传。

## 2. Derived（推断）

1. UE 实景皮肤缺少 Blender v2 质感由三方面叠加：
   - **材质数值缺陷（可运行时补偿）**：RoughC_weak/OilMask/BloodMask 蒙版贴图 sRGB=True 被当线性采样 → 有效粗糙度 0.48（目标 0.72）、血色权重 ×~0.3、油膜权重 ×~0.4 → 画面表现为"更亮更滑的塑料皮 + 硬白高光 + 苍白无血色 + 无油光"。
   - **SSS 不可调且弱**：`SubsurfaceStrength` 接到被 `MSM_SUBSURFACE_PROFILE` 忽略的 `SubsurfaceColor`；真实 SSS 由 SP 资产 mfp 1.6 驱动，比 Blender v2 的 4 mm RANDOM_WALK 弱得多，MID 无法改。
   - **环境/分辨率**：6 方向光合计 16.3 + PPV exp_bias 0.25 使脸部 mean luma 224（Blender 181.5），高光调压扁细节；1080p 机位下毛孔频率远高于 Nyquist 被 mip 抹平；基础法线被加法归一化稀释。
2. 单个运行时标量不能修复全部问题；按"证据最充分、最可能补足 Blender v2 质感"排序：
   - **RoughnessScale（首选）**：`RoughnessTex` sRGB 解码是 Verified 数值缺陷；`RoughnessScale 1.0→1.5` 把 face 有效粗糙度均值 0.484→0.727（≈Blender v2 的 0.722），p95 0.571→0.857（上限饱和，接近全哑光），body 0.442→0.663（Blender 0.694）。预期直接消掉"镜面/塑料"硬高光、恢复皮肤漫反射层次，且不影响其它部位。与 Round05b/05c 的 Specular 不同，它改的是宽高光瓣的粗糙度（DualSpecularGGX + Burley diffuse），理论可见性更高。
   - **BloodStrength 补偿**：需 ×~3–5（0.16→~0.5–0.8）才抵消 sRGB 解码，范围大、可能过红且不能解决塑料高光；单一变量不选。
   - **OilStrength 补偿**：需大幅提高且油膜只覆盖局部（`oilmask` p95 解码后 0.37），`lerp(0, rough, oil*strength)` 只降粗糙度；解决不了整体塑料感。
   - **PoreTiling/FinePoreTiling 降频**：可让毛孔在 1080p 稍可见（Blender v2 用 5/9，UE SkinC 用 12/14），但即使降到 5/9 在 190px 脸上仍处 mip 过滤区（推算 ~1.4px 毛孔，TSR 会抹平），且属于"把毛孔放大"而非修复数值错误；证据弱于 RoughnessScale。
   - **SubsurfaceStrength / Specular**：已被 Round05/05b/05c 证伪（惰性/不可见或触白）。
   - **Tint 变暗**：能缓解过曝但属向量参数、Blender v2 未施加 Tint，不解决粗糙度缺陷。
   - **SP 资产**：属资产修改，本轮禁止。

## 3. Unknown（未核实）

- `RoughnessScale 1.5` 在 L_Main 6 灯 + PPV 下的实际可见幅度与观感（本轮 A/B/A2 待测）；是否过哑光/是否需要 1.35~1.45 微调。
- 贴图 sRGB 解码在运行时实际数值：Derived 依据是 UE 纹理资源 sRGB SRV 行为与 MASKS 采样器不做反解（未在 GPU 端直接采样验证）；即使 sRGB 不生效，RoughnessScale 1.5 也只是让皮肤更哑光（有效 roughness 0.72→1.0+ 饱和，可能过度），A/B 对照会给出黑盒结论。
- SP 系数的世界单位换算（world_unit_scale=0.1 的确切含义）与 UE SSS 在实景中的可见量；未测 SP 资产替换（禁止改资产）。
- 1080p 下 PoreTiling/FinePoreTiling 修改后的毛孔可见性（本轮未选，未测）。
- 高调灯光/曝光（6 方向光 + exp_bias 0.25）本身是否应作为后续独立变量；本轮皮肤开关不能改灯。
- 本结论仅在 L_Main / girl001 / skin01101 / 现有 PPV 下成立。

## 4. 本轮选定变量与实现

- **唯一变量**：3 个皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`，SkinC/weak MI `MI_UpgradeFace_girl001_face01_inst` / `_inst_2` / `MI_UpgradePBR_girl001_body00_inst`，父 `M_Char_Skin_CWeak`）的标量 **`RoughnessScale`：1.000 → 1.500**（运行时 MID，不改资产/默认预设）。
- **开关**：`-CBJQMainSkinRoughnessScale=<0..4>`（`BeginPlay` 解析，clamp 0..4；缺省/0=关闭，不建 MID、不 SetMaterial）。B 组传 `1.5`。
- **依据**：1.4 的 sRGB 蒙版解码缺陷 + 1.5 的 Blender v2 目标粗糙度 0.722；1.5 使 face 有效均值 0.484×1.5=0.727。预期改善：去除硬白高光/塑料光滑感，恢复皮肤漫反射层次。
