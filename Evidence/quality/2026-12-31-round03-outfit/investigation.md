# Round 03 基线调查 — 服装和装备（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5` 基线 HEAD=`712b6e6`（本轮改动未 commit）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round03-outfit\`。

来源（均为实读/实测）：
- 源码：`CBJQ/Source/CBJQ/CBJQOperativeCharacter.cpp`（`ApplyOperativeVisuals` 第 202–564 行、材质绑定第 309–320 行、武器材质第 542–553 行）、`CBJQMainMenuGameMode.cpp`（`ApplyLobbyMaterials`）、`CBJQCharacterUnit.cpp`（unit/outfit 表第 24/65 行）。
- 资产探测（UE 5.9 Python，NullRHI）：`Pipeline/ue/probe_round03_outfit.py` → `outfit_probe.json`（`probe_report.json` ok=true，0 error）。依据 `ACBJQOperativeCharacter::ApplyOperativeVisuals` 实际使用的资产路径，读到 body/face/weapon 网格的材质槽、材质实例的 parent / overrides / 有效 scalar/vector/texture 值，不扫盘。
- 已有资料：`Evidence/m6/character_outfit_v3/README.md`、`gap.md`、`apply_report.json`；`docs/MASTER_PLAN_PART1.md` 附录 I；`Evidence/m6/materials/compare.md`、`skin_d_report.json`、`skin_d_pilot.json`、`after_skin_d.png`；`Pipeline/ue/character_outfit_v3_materials.py`（经 grep 确认）。
- 运行时：本轮 6 份日志（`A/B/A2 × full/half`）的 `CBJQ_MAIN` 行与 `log_check.json`。
- 未读/未核实的项在「Unknown」中单列。

## 1. Verified（已核实）

### 1.1 skin01101 走哪套材质（源码 + 探测）
- `girl001` 的 base outfit `skin01101`：`FCBJQCharacterUnit` 中 `{ skin01101, 安卡希雅, Acacia, "" }`，variant 为空（`CBJQCharacterUnit.cpp` 第 24 行；unit `girl001` 的 `OutfitBegin=0`、base outfit `skin01101`，第 65 行）。
- `ApplyOperativeVisuals()` 对 `girl001` 的固定 Spec（第 218–228 行）：`MatDir=/Game/Girl001/ColorLookdev/Materials`、`BodyPrefix=MI_UpgradePBR_`、`FacePrefix=MI_UpgradeFace_`、`WeaponMesh=/Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon`、`WeaponMat=/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst`。variant 为空 → 不替换 `Spec`，仍走这套目录与前缀。
- `BindMeshMaterials`（第 309–320 行）：对每个槽位按 `Prefix + SlotName` 拼资产名加载并 `SetMaterial`（Mesh 槽名是 `girl001_body01_inst` 这类，探测实测见 1.2；`ApplyLobbyMaterials` 里则是按当前 MI 的 `GetName()` 拼 `MI_...`）。

### 1.2 实际网格槽位（`outfit_probe.json` → `meshes`）
- body 网格 `/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary`（8 槽）：
  `girl001_body02_inst`、`girl001_part01_inst_2`、`girl001_body01_inst`、`girl001_body00_inst`、`girl001_part01_inst`、`girl001_hair01_inst`、`girl001_hair01_inst_2`、`girl001_hair01_shadow_inst`（默认引用为 `/Game/Girl001/Library/.../Materials/girl001_*`）。
- face 网格 `Girl001FaceUpgrade`（4 槽）：`girl001_face01_inst_2`、`girl001_eye01_inst`、`girl001_eye01_shadow_inst`、`girl001_face01_inst`。
- 武器静态网格 `SM_girl001_Weapon`（1 槽）：槽名 `wp04a_a001a_inst`，材质 `/Game/CBJQ/Operators/Materials/MI_wp04a_a001a_inst`。

### 1.3 girl001/skin01101 的服装/装备材质清单（探测有效值）
| 名称/用途 | 槽位（mesh） | 绑定后 MI | 父材质 | 有效标量（探测值） | 关键贴图 | 类别依据 |
|---|---|---|---|---|---|---|
| 服装 body01 | `girl001_body01_inst` | `MI_UpgradePBR_girl001_body01_inst` | `/Game/CBJQ/Characters/Materials/M_Char_Outfit_Cloth`（MSM_CLOTH） | Roughness 0.58、DetailRoughStrength 0.32、Specular 0.45、FuzzBoost 1.15、ClothWeight 0.45、DetailTiling 4.2、DetailNormalStrength 0.38 | Diffuse `T_girl001_body01_d`、Normal `T_girl001_body01_n`、DetailNormal `T_Char_ClothWeave_n`、DetailRough `T_Char_ClothRough_r` | **织物**：Outfit V3 分类 + Cloth 母材质（`character_outfit_v3/README.md` §2、`apply_report.json`） |
| 服装 body02 | `girl001_body02_inst` | `MI_UpgradePBR_girl001_body02_inst` | 同上 `M_Char_Outfit_Cloth` | 同上（0.58 / 0.32 / 0.45 / 1.15 / 0.45 / 4.2 / 0.38） | Diffuse/Normal 同 `T_girl001_body01_d/n`（探测如此）、weave/rough 同 body01 | **织物**（同上） |
| 皮革 part01 | `girl001_part01_inst` | `MI_UpgradePBR_girl001_part01_inst` | `/Game/CBJQ/Characters/Materials/M_Char_Outfit_V2`（MSM_DEFAULT_LIT） | Roughness 0.52、DetailRoughStrength 0.32、Specular 0.5、DetailTiling 3.0、DetailNormalStrength 0.32 | `T_girl001_part01_d/n`、DetailNormal `T_Char_LeatherGrain_n`、DetailRough `T_Char_ClothRough_r` | **皮革**：Outfit V3 分类为 leather/grain 且保持 V2（`apply_report.json` `untouched_leather=true`；`gap.md`） |
| 皮革 part01_2 | `girl001_part01_inst_2` | `MI_UpgradePBR_girl001_part01_inst_2` | 同上 `M_Char_Outfit_V2` | 同上（0.52 / 0.32 / 0.5 / 3.0 / 0.32） | 同上 | **皮革**（同上） |
| 皮肤 body00 | `girl001_body00_inst` | 大厅 `ApplyLobbyMaterials` 替换为 `/Game/CBJQ/RealismPilot/SkinC/weak/MI_UpgradePBR_girl001_body00_inst`（`lobby_mat applied=3 ... source=SkinC/weak`） | `M_Char_Skin_V2`（原 MI） | 原 MI：RoughnessScale 1.0、Specular 0.38、SubsurfaceStrength 0.38、OilStrength 0.077、OilSpecBoost 0.05、PoreStrength 0.65、FinePoreStrength 0.405 等 | 皮肤贴图 | 皮肤（非本轮对象） |
| 头发 ×2 + shadow | `girl001_hair01_inst`、`_2`、`_shadow` | `MI_UpgradePBR_girl001_hair01_inst*` | 未探测 | 未探测 | — | 头发（非本轮对象） |
| 脸/眼 | `girl001_face01_inst(_2)`、`girl001_eye01_inst`、`eye01_shadow_inst` | SkinC weak（face×2）+ Eye V4（eye，`r.CBJQ.PilotEye` 默认 1） | — | — | — | 皮肤/眼睛（非本轮对象） |
| **武器（装备）** | 武器槽 `wp04a_a001a_inst` | `MI_wp04a_a001a_inst` | `/Game/CBJQ/Generated/Materials/M_CBJQ_Character`（MSM_DEFAULT_LIT） | **Metallic 0.0**（未被 MI override，继承父默认）、Roughness 0.55、Specular 1.0（MI override）、NormalStrength 1.0 | DiffuseColor `wp04a_a001a_d`、NormalMap `wp04a_a001a_n`、RoughnessMap `T_CBJQ_White_Linear`、**MetallicMap `T_CBJQ_Black_Linear`**、AOMap `T_CBJQ_White_Linear` | **非金属**：父材质 `build_character`（`Pipeline/ue/material_builder.py` 第 258–262 行）`Metallic = MetallicMap.R + Metallic`，默认黑图 R=0 → 实测 Metallic=0.0 |

- `M_CBJQ_Character` 的 scalar 参数：`Roughness, Specular, Metallic, NormalStrength`；texture 参数：`DiffuseColor, RoughnessMap, MetallicMap, AOMap, NormalMap`（`outfit_probe.json` → `materials`）。
- `MI_wp04a_a001a_inst` 的 overrides：scalars 只有 `Specular`；textures `DiffuseColor`、`NormalMap`（其余 3 张走父默认：白/黑/白）。
- 已存在的大厅开关 `ApplyLobbyMaterials` 只匹配槽名含 `face01_inst` / `body00_inst` 且非 shadow 的槽（源码第 344 行）→ **只作用于皮肤**；`r.CBJQ.PilotSkinD` / `-CBJQPilotSkinD` 只是把 `SkinC/weak` 换成 `SkinD/weak`。

### 1.4 已有材质试点结论（直接引用）
- **R1-C / R1-D（皮肤）**：仅皮肤槽。R1-D `SkinD/weak` 在 SkinC 基础上改 3 个参数：`Specular 0.46→0.62`、`SubsurfaceStrength 0.70→0.82`、`OilSpecBoost_body 0.08→0.12`；9 个 MI 全是 `*_body00_inst` / `*_face01_inst*`（`Evidence/m6/materials/skin_d_report.json`、`skin_d_pilot.json`）。`after_skin_d.png` 是 R1-D SkinD weak 的大厅 before/after + 2x 放大对比图（`skin_d_report.json` → `shots`：`lobby_default.png` 对照 `raw_pilot/lobby_default.png`）。**不涉及服装/武器**，因此 SkinD 不可复用于本轮。
- **Outfit V3（`Evidence/m6/character_outfit_v3/README.md` §0–§2、`gap.md`、`apply_report.json`，2026-12-27）**：11 个服装 MI 分类为**织物 7 / 金属 2 / 皮革 2**：
  - 织物 7（含 girl001 `body01`、`body02`）→ 新母材质 `M_Char_Outfit_Cloth`（`MSM_CLOTH`：FuzzBoost 1.15、ClothWeight 0.45、Specular 0.45、Roughness 0.55×lerp(1, 2×DetailRoughTex.R, 0.32)、DetailTiling 4.2、DetailNormalStrength 0.38）。
  - 金属 2（**仅 girl002 `MI_girl002_body01_metal_inst`、girl007 `MI_girl007_body01_metal_inst`**）→ `M_Char_Outfit_Metal`（DesatAmount 0.62、Brightness 1.12、MetalAmount 0.95、RoughMin 0.25 + MetalRoughTex.R×RoughSpan 0.20、Specular 0.50；每 girl 1 张 512 拉丝噪声 `T_Char_<girl>_MetalRough_r`）。
  - 皮革 2（girl001 `MI_UpgradePBR_girl001_part01_inst`、`_inst_2`）→ **保持 `M_Char_Outfit_V2` 不动**；README §6 明确写「皮革未新建 `M_Char_Outfit_Leather`（V2 即 DefaultLit+grain）；皮革 2 槽仅在 girl001 part01」。
  - `apply_report.json`：ok=true / errors=0 / warnings=0 / captured=11 / updated=9 / untouched_leather=2 / imported=3。
- **RealismPilot 目录**（AssetRegistry 探测 `asset_lists`，69 个资产）：只有 `Body/ Eye/ Skin/ SkinC/ SkinD/`，没有服装/武器材质试点资产。

### 1.5 运行时（本轮 6 份日志）
- 全部 6 次 `lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak`。
- 武器是右手武器网格（`SM_girl001_Weapon`，槽 `wp04a_a001a_inst`），大厅 full/half 机位都入镜（审图 JPG 左上角手持枪；face 预设才隐藏武器）。

## 2. Derived（依据推断）

- **girl001 的 base outfit 没有任何金属材质槽**：Outfit V3 的 2 个金属 MI 只属于 girl002/girl007（Verified）；girl001 服装只有 cloth（body01/body02）+ leather（part01/part01_inst_2）（Verified）→ girl001 装备里唯一能承载「金属」区分的是武器。
- **武器当前是非金属外观**：`MI_wp04a_a001a_inst` 的 parent 是通用导出角色材质 `M_CBJQ_Character`，Metallic 标量 0.0、MetallicMap 是默认黑图（R=0），父图 `Metallic = MetallicMap.R + Metallic` → 金属度为 0（Metallic=0.0 实测）。即「更真实的金属材质区别」在 girl001 的装备（武器）上是缺失的，而不是调参多少的问题。
- **皮革 vs 织物区分目前较弱**：皮革 Roughness 0.52 vs 织物 0.58（差 0.06），二者同为 DefaultLit/Roughness × detail-rough（织物另有 Cloth Fuzz/Weight 与 weave 法线）。皮革有独立的 grain 法线和 Tiling 3.0，但粗糙度上几乎未与织物拉开。
- 大厅灯光只有 6 盏 Movable 方向光、0 SkyLight、PPV unbound、无反射捕获（Round 02 调查已核实）；金属（Metallic 高、无环境反射）主要靠方向光高光表现，预期会偏暗——这是本轮实测观察项，不是假设。

## 3. Unknown（未核实）

- **槽位 ↔ 可见部位的对应**：body01 vs body02、part01_inst vs part01_inst_2 分别对应画面里的哪件衣服/哪块皮革（枪套/腰带/护膝/靴子等）尚未用 UV/贴图/掩码确认；仅知类别（织物/皮革）。因此本轮审图裁剪切「躯干服装控制区」而不是宣称某个具体皮件。
- 头发 8 个槽中 hair01×2/shadow 的父材质与参数未探（非本轮对象）。
- `T_girl001_body02_inst` 与 `body01` 共用同一张 `T_girl001_body01_d/n` 贴图（探测如此）是否是资产原状，未追查来源。
- 其余 26 套时装的服装/武器材质状态未探测（只查了 girl001/skin01101 实际链路）。
- 武器 Metallic=0.9 后在正常玩法光照/其他机位/反射捕获下的观感未测（只测了 L_Main 大厅 full/half）。
- 武器 Mesh 的 `wp04a_a001a_d` 贴图 UV 是否适合真金属（高光是否会被黑色贴图/暗部吞掉）未做贴图级分析，仅看了渲染结果。

## 4. 选定的单一变量与实现

**选定变量**：武器（装备）槽 `wp04a_a001a_inst` / MI `MI_wp04a_a001a_inst` 的标量参数 **`Metallic`：0.0 → 0.9**（单参数、单槽位、运行时 MID，不改资产、不改默认预设）。

依据：上面 Verified 1.3 + Derived「武器 Metallic=0.0 且 MetallicMap 为黑图；Outfit V3 金属只覆盖 girl002/girl007，girl001 服装无金属槽」。这直接检验「装备的金属材质区别」这一个具体假设；布料/皮革本轮不动（作为对照 ROI，必须保持不变）。

- 开关：`-CBJQMainOutfitWeaponMetallic=<0..1>`；缺省或 `0` = 关闭（不创建 MID、不调用 `SetMaterial`，A/A2 画面与改动前一致）；解析后 clamp 到 [0, 1]。B 组传 `0.9`。
- 实现：`CBJQMainMenuGameMode.h/.cpp`，`BeginPlay` 解析开关；`ApplyLobbyMaterials()` 在皮肤槽替换之后（`ApplyOperativeVisuals` 已设置武器 MI，`ApplySelection` 先调 visuals 再调 `ApplyLobbyMaterials`）：取 `BoardChar->WeaponMesh->GetMaterial(0)`，用 `GetScalarParameterValue(FHashedMaterialParameterInfo("Metallic"))` 读 before，`UMaterialInstanceDynamic::Create` → `SetScalarParameterValue("Metallic", v)` → `SetMaterial(0, MID)`，读 after，记日志；MID 存入 `UPROPERTY OutfitWeaponMID` 防 GC。
- 日志：
  - B 组：`CBJQ_MAIN lookdev_outfit slot=wp04a_a001a_inst mi=MI_wp04a_a001a_inst param=Metallic before=0.000 after=0.900 runtime=mid applied=1 unit=girl001 outfit=skin01101`，随后 `CBJQ_MAIN lookdev_outfit arg=0.900 target=weapon_param_metallic on=1 applied=1 ...`。
  - A/A2：`CBJQ_MAIN lookdev_outfit arg=0.000 target=weapon_param_metallic on=0 applied=0 unit=girl001 outfit=skin01101`（无 MID 行）。

## 5. 编译 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → 输出 `CPP build and automation checks succeeded.`；`Evidence/cpp_tests_summary.json`：buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（`Evidence/automation/automation_run.log`）。

## 6. 拍摄（A/B/A2 × full/half，1920×1080 TSR 100，无 UI，freeze 0.8，未传 FaceClip/FillScale/ContactShadow）

- `shots_run.json`：6 次全部 `exit=0`、`timedOut=false`、`attempts=1`、`retryNote=""`、`shot=true`；单次 wall：A_full 18.8s、A_half 18.9s、B_full 18.6s、B_half 18.6s、A2_full 19.6s、A2_half 18.6s（范围 18.6–19.6 s）。
- 日志核对（`log_check.json`，`Pipeline/check_lookdev_round03_logs.py`）：`ok=true`；full 与 half 各自 A/B/A2 的 `lookdev_light`(6 行)、`lookdev_ppv`、`lookdev_scene`、`lookdev_space`、`lookdev_cam`（half 2 行）、`lobby_mat`、`apply`、`state=enter`、`lookdev_shot`、`bg`、`bg_plane`、`CBJQ_CHARACTER_LIFE`、`CBJQ_HOUSE_ANIM`、`CBJQ_REALISM_PILOT` 的归一化内容 **逐行一致（SHA1 相同）**；唯一不同的组是 `lookdev_outfit`（符合预期）。6 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`LogX: Error:`=0。
- 开关：A/A2 `arg=0.000 ... on=0 applied=0` 且无 MID 行；B `before=0.000 after=0.900 runtime=mid applied=1` 回读成功（`outfit_check.ok=true`，full/half 均同）。

## 7. 指标（`metrics.json`）

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | 全帧平均亮度 A→B / Δ |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.5467 | 35.81 | 0.432% | 0.242% | 199.198 → 199.014 / −0.183 |
| full | A vs A2 | 0.3372 | 51.37 | 0.052% | 0.001% | 199.198 → 199.197 / −0.001 |
| full | B vs A2 | 0.5527 | 35.81 | 0.427% | 0.242% | 199.014 → 199.197 / +0.183 |
| half | A vs B | 0.7402 | 32.64 | 0.579% | 0.492% | 198.575 → 198.180 / −0.396 |
| half | A vs A2 | 0.3612 | 50.33 | 0.151% | 0.002% | 198.575 → 198.582 / +0.006 |
| half | B vs A2 | 0.7613 | 32.62 | 0.657% | 0.493% | 198.180 → 198.582 / +0.402 |

- 差异框：结构化差异（|gray|≥12，行/列≥8 px）full `[538,131,799,566]`（含 TSR 边缘噪点），half `[675,162,797,430]`；提高阈值到 |gray|≥25 后 full 收敛到 **武器** `[538,131,623,312]`（85×181 px），half `[675,162,796,429]`（121×267 px）。武器以外无成块差异。
- 武器/装备区 ROI（thr25 武器框外扩 16 px）亮度：
  - full box `[522,115,639,328]`：A=184.103 / B=168.358 / A2=184.100 → **B−A = −15.745**，A2−A = −0.003；RGB 均值 A (179.72,185.01,191.29) → B (162.32,169.85,177.01)。
  - half box `[659,146,812,445]`：A=179.041 / B=161.081 / A2=179.040 → **B−A = −17.960**，A2−A = −0.001。
- 服装控制区 ROI（躯干服装：躯干+裙/短裤+腿部皮带区，目视裁切；布料 body01/body02 + 皮革 part01/part01_2 都在其中）亮度：
  - full box `[625,235,905,745]`：A=160.444 / B=160.482 / A2=160.440 → B−A = +0.038，A2−A = −0.004（不变）。
  - half box `[770,315,1225,905]`：A=149.677 / B=149.261 / A2=149.687 → B−A = −0.416，A2−A = +0.010（不变，差异来自 TSR 噪声）。
- 裁剪框依据：武器框 = A vs B 强差异框（|gray|≥25）+16 px，属于数据驱动；服装控制框 = 1920×1080 画面目视（full 角色躯干在 x≈625–905、y≈235–745；half 放大约 1.6×，躯干在 x≈770–1225、y≈315–905），用于验证「只改武器、服装不变」。

## 8. 审图结论（`review_full_AB.jpg`、`review_half_AB.jpg`，均 A | B | B−A×4 + 2× 裁切）

- 武器（审图 JPG 第 2 行 2× 武器放大）：A 为哑光沙色/卡其枪身；B 变为深灰/炭黑金属外观，边缘与槽线仍有高光，但**整体明显变暗**（half 2× 最清楚：枪身由浅卡其变成接近黑色的枪灰）。这是 `Metallic 0→0.9` 的正常物理结果（漫反射被金属度高时吸收，高光改由基础色染色；Roughness 仍 0.55，且大厅 0 SkyLight/无反射捕获，只靠 6 盏方向光）。
- 服装（第 3 行 2× 躯干对照）：A/B 的布料（紫/黑外套、裙摆、短裤）、皮带、枪套、护具肉眼看不出差异；控制区亮度差 ≤0.42/255，与 A/A2 噪声同量级。武器以外无变化。
- 单变量有效：full/half 都只有武器区域产生成块差异（changed>20 = 0.242% / 0.492%，约等于武器 bbox 面积占比量级），A2 回到基线（A vs A2 仅 TSR 噪声）。
- 局限：本轮只证明「武器 Metallic 0→0.9 能把装备从非金属变成清晰的深色金属，且不碰服装」；观感偏黑是否可接受、是否需要配合更低的粗糙度/反射环境/金属贴图，需要总控/美术决定。皮革与布料之间的区分（皮革 Roughness 0.52 vs 布料 0.58，未新建 Leather 母材质）本轮未动，是下一个可用的单变量候选（例如皮革槽位 Roughness 0.52→0.38 左右）。

## 9. 改动文件清单

- `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（Round 03 开关注释、`OutfitWeaponMetallic`、`OutfitWeaponMID`）
- `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainOutfitWeaponMetallic=`；`ApplyLobbyMaterials` 中武器 MID 覆盖与 `CBJQ_MAIN lookdev_outfit` 日志）
- `Pipeline/ue/probe_round03_outfit.py`（资产探测）
- `Pipeline/run_lookdev_round03.ps1`（A/B/A2 × full/half 拍摄）
- `Pipeline/make_lookdev_round03_board.py`（指标 + 审图 JPG）
- `Pipeline/check_lookdev_round03_logs.py`（日志不变量核对）
- `Evidence/quality/2026-12-31-round03-outfit/`：6×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`outfit_probe.json`、`probe_report.json`、`review_full_AB.jpg`、`review_half_AB.jpg`、`board_stdout.txt`、本文件。
- 未改 `docs/`、未改资产、未 git commit/push。
