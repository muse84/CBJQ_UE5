# Blender 皮肤材质 v2 — 调查与取证（girl001 / face + body 皮肤槽）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（基线 HEAD `8e61ae3`，本轮改动未 commit）。
证据目录：`Evidence\quality\2026-12-31-blender-skin-v2\`。总控会话 `ses_d3654b110ffdQJEU91uWXBzmfB`。

## 1. Verified（均已实读/实测）

### 1.1 Blender 5.2.6 LTS Principled BSDF 的 socket / 属性（探针 `_probe/probe_api.py` + `_probe/test_build.py`）
- `bpy.app.version_string = 5.2.6 LTS`，`ShaderNodeBsdfPrincipled` 输入共 32 个（按索引）：
  `0 Base Color, 1 Metallic, 2 Roughness, 3 IOR, 4 Alpha, 5 Thin Wall, 6 Normal, 7 Weight, 8 Diffuse Roughness, 9 Subsurface Weight, 10 Subsurface Radius, 11 Subsurface Scale, 12 Subsurface IOR, 13 Subsurface Anisotropy, 14 Specular IOR Level, 15 Specular Tint, 16 Anisotropic, 17 Anisotropic Rotation, 18 Tangent, 19 Transmission Weight, 20 Coat Weight, 21 Coat Roughness, 22 Coat IOR, 23 Coat Tint, 24 Coat Normal, 25 Sheen Weight, 26 Sheen Roughness, 27 Sheen Tint, 28 Emission Color, 29 Emission Strength, 30 Thin Film Thickness, 31 Thin Film IOR`。
  - 注意：各向异性 socket 名是 **`Anisotropic`**（不是 `Anisotropy`）；SSS 各向异性是 **`Subsurface Anisotropy`**。
  - `Normal` 是 VECTOR（默认 (0,0,0)），`Subsurface Radius` 是 VECTOR（默认 (1.0, 0.2, 0.1)），可直接赋 3 元组。
- Subsurface Method 不是 socket，是节点属性 **`bsdf.subsurface_method`**（枚举 `BURLEY / RANDOM_WALK / RANDOM_WALK_SKIN / RANDOM_WALK_LEGACY`，默认 `RANDOM_WALK`）；`mat.subsurface_method` 不存在。设置 `bsdf.subsurface_method = "RANDOM_WALK_SKIN"` 成功，实测读回一致。
- `ShaderNodeNormalMap` 在 5.2.6 只有 `Strength`、`Color` 两个输入（**没有** Normal 输入），不能像 Bump 那样串接；因此多层法线在切线空间做 XY 加权和 → 补 Z=1 → 归一化 → 编码回 RGB → 单个 NormalMap(Strength=1.0) 节点。
- `ShaderNodeMapping` 输入 `Vector/Location/Rotation/Scale`；`ShaderNodeTexCoord` 输出含 `UV`；`ShaderNodeMixRGB`（`Fac/Color1/Color2`，`blend_type`）与 `ShaderNodeVectorMath`（`ADD/MULTIPLY/NORMALIZE` 等）可用；图像节点默认插值 Linear、extension REPEAT，色彩空间名 `sRGB` / `Non-Color` 可用。
- `configure_cycles` 环境实测：HIP → `device_used=GPU`（AMD Radeon RX 9070 XT），128 spp + adaptive 0.02 + OIDN denoise（GPU 关）。

### 1.2 SkinC/weak girl001 MI 的 8 张贴图映射（`Evidence/quality/2026-12-31-round05-skin/skin_probe.json` 实读）
| 槽 | face（face01_inst / face01_inst_2） | body（body00_inst） |
|---|---|---|
| DiffuseTex | `/Game/Girl001/ColorLookdev/Textures/T_girl001_face01_d` | `/Game/Girl001/ColorLookdev/Textures/T_girl001_body00_d` |
| BloodMaskTex | Derived `T_Char_girl001_FaceBlood_r` | Derived `T_Char_girl001_BodyBlood_r` |
| DetailAlbedoTex | Derived `T_Char_girl001_FaceDetail_d` | Derived **同一个** `T_Char_girl001_FaceDetail_d` |
| RoughnessTex | Derived/RealismC `T_Char_girl001_FaceRoughC_weak_r` | Derived/RealismC `T_Char_girl001_BodyRoughC_weak_r` |
| OilMaskTex | Derived `T_Char_girl001_OilMask_r` | Derived **同一个** `T_Char_girl001_OilMask_r` |
| NormalTex | ColorLookdev `T_girl001_face01_skin_n` | ColorLookdev `T_girl001_body00_n` |
| PoreNormalTex | Derived `T_Char_girl001_Pore_n` | Derived `T_Char_girl001_BodyPore_n` |
| FinePoreNormalTex | Derived `T_Char_girl001_PoreFine_n` | Derived `T_Char_girl001_BodyPoreFine_n` |

- 14 张不可缺的贴图在 `Evidence/m6/` 本地 PNG 源中全部已存在（无需再跑 UE 导出）：`character_materials/src_tex`（Diffuse/Normal）、`character_materials/derived_src`（Blood/Pore）、`character_life/derived_src`（Detail/Oil/FinePore）、`realism_pilot/skin_c/rough_src`（RoughC weak）。均复制到 `textures/`，清单+sha256+通道统计见 `textures/manifest.json`（`_probe/copy_textures.py`）。
- 额外留一张对照参考 `textures/body00_d_ue_girl001.png`（UE body MI 的 T_girl001_body00_d），**未接入 B**，见 1.3。

### 1.3 通道语义（生成脚本实读：`Pipeline/ue/character_life_materials.py::build_skin_v2`、`make_character_life_textures.py`、`make_character_derived_textures.py`、`make_skin_c_roughness.py`）
- UE 母材质图（`M_Char_Skin_V2`，SkinC 克隆继承）：
  - Base = `lerp(Diffuse, Diffuse*WarmTint, BloodMask.R * BloodStrength) * Tint`，再 `lerp(base, base*(Detail*2), DetailStrength)`。`Detail` 线性通道以 0.5 为中点（`2*detail` 中性=1.0）。
  - Rough = `RoughnessTex.R * RoughnessScale`，再 `lerp(rough, 0, OilMask.R * OilStrength)`；Specular = `Specular + OilMask.R * OilSpecBoost`。
  - Normal = `normalize(NormalTex + PoreNormalTex(UV*PoreTiling)*PoreStrength + FinePoreNormalTex(UV*FinePoreTiling)*FinePoreStrength)`。
  - SSS 走 SubsurfaceProfile（`MSM_SUBSURFACE_PROFILE`），SSS 色 = `Diffuse * SubsurfaceTint * SubsurfaceStrength`。
- 贴图编码：`_r` 掩码（Blood/Rough/RoughC/Oil）由生成脚本先 `v^(1/2.2)` 预编码再存 8-bit（UE 按 sRGB 采样解码）；`FaceDetail_d` 也是 gamma 预编码（线性值 = 0.5+diff，范围约 0.43–0.55）；`*_n` 法线为普通 RGB、UE/DirectX 约定（G=Y-）。
- 实测线性范围（PNG enc^2.2）：FaceRoughC_weak 0.289–0.58（均值 0.493）；BodyRoughC_weak 0.354–0.542（均值 0.45）；OilMask 0–0.723（均值 0.063，p95 0.379，仅 T 区/唇/鼻）；FaceBlood 0–0.384（均值 0.067）；BodyBlood 0.164–0.805（均值 0.344）；FaceDetail 0.448–0.519；Pore/FinePore 为 512² 可平铺法线。
- SkinC weak MI 覆盖值（round05 investigation §1.3）：BloodStrength face 0.16 / body 0.14；DetailStrength face 0.42 / body 0.231；OilStrength face 0.20 / body 0.12；PoreStrength 1.2 / Tiling face 12 body 14；FinePoreStrength face 0.80 body 0.75 / Tiling 14 / 16；Specular 0.46；Tint (1.015,0.975,0.945)；Body WarmTint/SubsurfaceTint 同母材质；Body OilMaskTex 与 Face 共用同一张。

### 1.4 关键发现：Blender 基线 A 的 body00_inst Diffuse 实际命中了 girl001_01 的副本
- `pilot_common.TextureLibrary` 按 `sorted(rglob("*.png"), key=str.lower)` 建索引并 `setdefault` 首个；`src/psk` 下有两张同名 `girl001_body00_d.png`：
  1. `girl001_01_body01_skm/Game/Characters/Girl/girl001_01/girl001_body00_d.png`（mean RGB ≈ 199.0/162.7/153.3，偏暗/偏灰）
  2. `girl001_body01_skm/Game/Characters/Girl/girl001/girl001_body00_d.png`（mean RGB ≈ 228.4/173.0/157.4，与 `src_tex/T_girl001_body00_d.png` 像素完全相同）
  `'girl001_01_...' < 'girl001_body01_...'`，所以**基线 A（以及旧 blender-look 参考图）body00_inst 的 Diffuse 用的是 girl001_01 那张**；body 法线只有一张 `girl001_body00_n.png`（girl001 目录），face 贴图只有一张，无冲突。
- 因此 B 若用 `src_tex/T_girl001_body00_d.png` 会同时换掉底色：r1–r3 的 B 就是如此，导致 hero 大腿 ROI 出现 Δluma ≈ −3.5～−4.0、Δsat ≈ +0.027～+0.030、发红发暗斑块；单层开关诊断（`_probe/diag/T1–T4`：分别把 body SSS 调回近 A、法线置平、关闭 oil/coat、关闭 blood/detail）大腿 Δluma 仍为 −3.4～−3.7、ΔRGB ≈ (+0.7, −4.7, −5.1)，证明不是单一着色层，而是底色贴图不同。
- 处理：最终 B 的 `textures/body00_d.png` 改用**与 A 同一像素**的 girl001_01 副本，使 A/B 只差材质分层；UE 真实 MI 用的较亮 `T_girl001_body00_d` 留在 `textures/body00_d_ue_girl001.png` 作参考，是否在 pilot 里改用/修正 TextureLibrary 排序属于另一个变量，交总控决定（见 report 缺口）。
- 说明：旧 `Evidence/quality/2026-12-31-blender-look/render_report.json` 只记文件名 `girl001_body00_d.png`，看不出命中哪一份；本次 `manifest.json` 的 `a_path_src_check` 记录了像素相等核对。

### 1.5 基线 A 可复现性
- 本次重渲 A（同场景/机位/灯光/采样）与旧 `2026-12-31-blender-look` 三张图比较：MAE 0.0001、PSNR 88.1–90.4 dB、changed>4 = 0%、max|Δ| 1–5（8-bit）→ 基线路径未变、场景可复现（差异仅为 Cycles 细微非确定性）。

## 2. Derived（依据推断）

- Blender Principled 没有 `SubsurfaceProfile`/预积分皮肤模型，用 `RANDOM_WALK_SKIN` + 红>绿>蓝半径 `(1.0, 0.35, 0.2)` + 毫米级 Scale 是 Blender 内最接近 UE `MSM_SUBSURFACE_PROFILE` 的对应；A 的旧设置（Weight 0.12、Scale 0.012、默认 RANDOM_WALK）皮下散射过弱且过长，是“塑料感”的一部分来源。
- 任务单里的 “IOR 1.4，Anisotropy 0.8” 按 Principled 语境实现为 `IOR=1.4`、`Subsurface IOR=1.4`、`Subsurface Anisotropy=0.8`；高光各向异性 `Anisotropic` 保持 0.0（无切线输入时给皮肤 0.8 会产生非物理高光）。若总控原意是高光各向异性，只需改 `SKIN_V2_PARAMS["anisotropic"]`。
- `Tint (1.015,0.975,0.945)` 未施加（保持 (1,1,1)），使 B 的底色基准与 A 一致、只由 BloodMask 做局部暖色偏移；这是“保持原肤色不大改色”的取舍。
- UE 的 `PoreStrength` 是整向量（含 Z）相加后归一化，等效强度非线性；Blender 版改为只缩放 XY、Z 重建为 1 再归一化，强度含义线性可控，因此数值不能与 UE 标量一一对应（按任务单区间给 0.40/0.26）。
- 法线全部按 DirectX→OpenGL 翻绿（含程序化 Pore/FinePore，虽为各向同性噪声，翻不翻无视觉差异）。

## 3. Unknown（未核实）

- UE 母材质 `M_Char_Skin_CWeak` 节点图未导出，1.3 的 UE 图结构来自生成脚本 `character_life_materials.py`（M_Char_Skin_V2），SkinC 是克隆；如后续 UE 母材质被手改过，需重新核对。
- `T_girl001_body00_d`（UE 原 MI 底色，较亮）接到 Blender/UE 实景的效果与“塑料感”的贡献未测试。
- 眼睛/头发未动（按任务单保持基线），仍是简化材质；未接回 UE，Blender v2 节点无法直接导入 UE（UE 侧对应是 M_Char_Skin_CWeak 已有节点，缺的是 Blender pilot 的贴图接线）。
- OilMask 在 body UV 上的落点/峰值未单独可视化（本轮 hero 大腿 ROI 诊断显示 oil/coat 开关对大腿几乎无影响：ROI MAE 5.00 vs 4.99，Δluma 相同）。
