# Round 04 基线调查与单变量实验 — 头发与眼睛（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`255aa86`（本轮改动未 commit）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round04-hair-eye\`。

来源（均为实读/实测）：
- 源码：`CBJQ/Source/CBJQ/CBJQOperativeCharacter.cpp`（`ApplyOperativeVisuals` 第 202–564 行；材质绑定第 309–320 行；PilotEye 第 352–387 行）、`CBJQMainMenuGameMode.h/.cpp`（`ApplyLobbyMaterials`、`BeginPlay` 开关解析）。
- 资产探测（UE 5.9 Python，NullRHI）：`Pipeline/ue/probe_round04_hair_eye.py` → `hair_eye_probe.json`（`Evidence/quality/round04_probe_report.json` ok=true / errors=[]）。
- 已有资料：`docs/screens/lookdev/round03/investigation.md`、`round01/report.md`；`Pipeline/ue/character_eye_v4_pilot.py`、`character_eye_v3_materials.py`；`Evidence/m6/realism_pilot/default_v4/`（README/HANDOFF 摘要提及）。
- 运行时：本轮 9 份日志（A/B/A2 × full/half/face）与 `log_check.json`。

## 1. Verified（已核实）

### 1.1 头发槽位与材质（探测 `meshes.girl001_body` + `mis`）
- body 网格 `/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary` 的头发槽共 3 个：
  `girl001_hair01_inst`、`girl001_hair01_inst_2`、`girl001_hair01_shadow_inst`（默认引用 `/Game/Girl001/Library/girl001_anim_library/Materials/girl001_hair01*`）。
- 运行时 `BindMeshMaterials`（前缀 `MI_UpgradePBR_`，目录 `/Game/Girl001/ColorLookdev/Materials`）绑定为：
  `MI_UpgradePBR_girl001_hair01_inst`、`MI_UpgradePBR_girl001_hair01_inst_2`、`MI_UpgradePBR_girl001_hair01_shadow_inst`（三者在资产目录中均存在，本轮 B 组日志回读确认 3 槽全部命中）。
- 父材质：`/Game/CBJQ/Characters/Materials/M_Char_Hair_V2`，**MSM_DEFAULT_LIT，BLEND_MASKED，two_sided=true**（不是 Unlit/专用 Hair 着色模型；Roughness/Specular/Anisotropy 均为普通标量参数，可被 MID 覆盖）。
- 三个头发 MI 的有效标量完全一致：

| 参数 | 值 |
|---|---:|
| Roughness | 0.36 |
| Specular | 0.60 |
| Anisotropy | 0.70 |
| OpacityMask | 1.00 |
| HairFineTiling | 1.00 |
| HairFineStrength | 0.45 |
| BacklightStrength | 0.06 |

  向量 `Tint = (1,1,1,1)`；贴图：`DiffuseTex=/Game/Girl001/ColorLookdev/Textures/T_girl001_hair01_d`、`NormalTex=/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_HairNormal_n`、`FineNormalTex=/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_HairFine_n`。
- 父材质 `M_Char_Hair`（旧版，DefaultLit/Masked）也有 `OpacityMask/Roughness/Specular/Anisotropy`；当前用的是 V2。

### 1.2 眼睛槽位与 PilotEye（探测 + 源码 + 运行时日志）
- face 网格 `Girl001FaceUpgrade` 的 4 槽：`girl001_face01_inst_2`、`girl001_eye01_inst`、`girl001_eye01_shadow_inst`、`girl001_face01_inst`。眼睛是 face 网格上的独立材质槽 `girl001_eye01_inst`（不是独立网格）；`eye01_shadow_inst` 走 `MI_UpgradeFace_girl001_eye01_shadow_inst` → 父材质 `M_GirlLookdevEyeShadow`（MSM_UNLIT / BLEND_TRANSLUCENT，只有 `ShadowTex`）。
- 源码 `CBJQOperativeCharacter.cpp` 第 352–387 行：`r.CBJQ.PilotEye` **默认值 1**；`-CBJQNoPilotEye` 可关闭；条件满足时把槽名含 `eye01_inst` 且不含 `shadow` 的槽替换为 `/Game/CBJQ/RealismPilot/Eye/MI_<girl>_eye01_V4_inst`（`girl001` → `MI_girl001_eye01_V4_inst`）。`-CBJQRealismPilot` 也会置位（兼容旧开关）。
- **大厅生效（本轮 9 份日志均有）**：`CBJQ_REALISM_PILOT eye=1 slot=0 id=girl001 slot_name=girl001_eye01_inst mi=/Game/CBJQ/RealismPilot/Eye/MI_girl001_eye01_V4_inst`。即大厅默认就已经是 Eye V4，不是 V3。
- V3 回退路径：`/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_eye01_inst`，父材质 `M_Char_Eye_V3`（MSM_CLEAR_COAT / OPAQUE）。
- V4 资产目录 `/Game/CBJQ/RealismPilot/Eye` 共 10 个资产：`M_Char_Eye_V4`、`MI_girl001/girl002/girl007_eye01_V4_inst`、`Textures/T_<girl>_EyeDetailV4_d` 与 `T_<girl>_EyeWetMaskV4_r` ×3；**没有 V3 的 RealismPilot MI**（探测路径 `MI_girl001_eye01_V3_inst` = not_found）。
- V4 MI（`MI_girl001_eye01_V4_inst`，父 `M_Char_Eye_V4`，MSM_CLEAR_COAT / OPAQUE）有效标量：`ParallaxStrength 1.67`、`DetailStrength 0.75`、`RoughnessScale 1.0`、`WetStrength 0.42`、`Specular 0.88`、`WetSpecBoost 0.12`、`IrisGlow 0.04`、`CatchlightStrength 0.0`、`ClearCoat 0.65`、`ClearCoatRoughness 0.045`；`Tint (1,1,1,1)`、`CatchlightColor (1,0.97,0.9,1)`；贴图 `DiffuseTex T_girl001_eye01_d`、`DetailAlbedoTex T_girl001_EyeDetailV4_d`、`RoughnessTex T_Char_girl001_EyeRough_r`、`WetMaskTex T_girl001_EyeWetMaskV4_r`（无 NormalTex）。
- 对比 V3 MI（`MI_UpgradeFace_girl001_eye01_inst`，父 `M_Char_Eye_V3`）：`ParallaxStrength 0.5`、`DetailStrength 0.65`、`WetStrength 0.35`、`Specular 0.85`、`WetSpecBoost 0.10`、`IrisGlow 0.06`、`CatchlightStrength 0.02`、`ClearCoat 0.6`、`ClearCoatRoughness 0.06`、`RoughnessScale 1.0`。V4 = 更强视差/细节/湿润/ClearCoat，关掉 Fresnel 假高光（Catchlight 0），贴合原版 `character_eye_v4_pilot.py` 第 121–123 行。
- Eye V4 已有对比证据（仓库既有记录，未重拍）：README/HANDOFF/plan 记 `Evidence/m6/realism_pilot/default_v4/` 12 张默认重拍日志 eye=1、metrics eye ROI MAE 0.0056–0.0189；V4 已设为默认 1，属"已落地默认"而非候选开关。
- 眼睛参数全部是 ClearCoat 母材质的普通标量（RoughnessScale/WetStrength/Specular/ClearCoat/ClearCoatRoughness/DetailStrength/ParallaxStrength/IrisGlow），可由 MID 覆盖；但在默认已开 V4 的前提下再调属叠加实验，且眼睛只占画面很小区域（full/half），本轮不选。

### 1.3 其它
- SkinC/weak 大厅替换只命中 `face01_inst`/`body00_inst`（本轮日志 `lobby_mat applied=3 ... source=SkinC/weak`），不碰头发/眼睛槽。
- 原版（`Evidence/m6/materials/compare_full.md` 记录，经 HANDOFF 摘要引用）：原版头发父材质 `Character_hair_mat`，Specular 1.0 / SpecularRawScale 1.0 / SpecularNormalIntensity 0.4 / Roughness 1.0；与当前项目的 `M_Char_Hair_V2`（DefaultLit + Masked）不是同一 shader，数值不可直接照搬（Derived 限制，数值本身未在本轮重新读取原版资产）。

## 2. Derived（依据推断）

- 头发在本轮所有机位中都占显著画面（白发 + 高调亮背景，round01 记录白发高光接近白场、发束分层不可辨）；3 个头发槽共用同一组 MI 参数（Verified），是单变量实验成本最低、画面占比最大的部位。
- 当前头发 Roughness=0.36、Specular=0.60、Anisotropy=0.70：Roughness 偏低 + 各向异性高光，在 6 盏方向光下高光瓣较窄；提高 Roughness 会加宽高光瓣、压低峰值、让更多发束同时承接部分高光，预期可减少白场溢出、增加发束间的明暗层次（同时可能让整体略微发灰/变亮）。这是标准 DefaultLit 材质行为，参数真实有效（非 Unlit）。
- 眼睛虽也是候选，但：大厅默认已是 V4（Verified 日志 eye=1）；V4 参数是 `character_eye_v4_pilot.py` 已调优的结果（已改 10 个标量）；眼睛像素面积小、本轮 3 机位里 full/half 仅几十像素；且更"有层次的眼睛"的既有机制（视差/湿润/ClearCoat）都已在 V4 中启用。因此本轮不选眼睛。

## 3. Unknown（未核实）

- 头发 `girl001_hair01_shadow_inst` 槽在画面中对应的具体网格/用途（推测为发内层或阴影代理；与另两槽同父材质同参数，本轮一并覆盖并单独记日志）。
- `MI_UpgradePBR_girl001_hair01_inst_colored` / `MI_PBR_girl001_hair01*` 等变体未被大厅 `BindMeshMaterials` 使用（按 `MI_UpgradePBR_<slot>` 精确拼名加载），其参数未探测。
- 原版 `Character_hair_mat` 的节点图/实际渲染观感未重测（只引用仓库既有 compare 摘要）。
- Anisotropy / Specular / BacklightStrength / HairFineStrength 方向在 UE5.9 该 shader 中的实际视觉收益未测（本轮只测 Roughness 一个变量）。

## 4. 选定的单一变量与实现

**选定变量**：头发 3 槽（`girl001_hair01_inst`、`girl001_hair01_inst_2`、`girl001_hair01_shadow_inst`，MI `MI_UpgradePBR_girl001_hair01_inst*`，父 `M_Char_Hair_V2`）的标量参数 **`Roughness`：0.360 → 0.520**（单参数；运行时 MID；不改资产/默认预设）。

- 开关：`-CBJQMainOutfitHairRoughness=<0..1>`；缺省或 `0` = 关闭（不创建 MID、不调用 `SetMaterial`，A/A2 与改动前完全一致）；解析后 clamp 到 [0,1]。B 组传 `0.52`。
- 实现：`CBJQMainMenuGameMode.h/.cpp`
  - `BeginPlay` 解析 `-CBJQMainOutfitHairRoughness=` → `OutfitHairRoughness`。
  - `ApplyLobbyMaterials()` 末尾（皮肤替换、武器/皮革 switch 之后）：遍历 `BoardChar->GetMesh()` 的材质，按材质名含 `hair01` 匹配 3 槽；用 `GetScalarParameterValue(FHashedMaterialParameterInfo("Roughness"))` 读 before；`UMaterialInstanceDynamic::Create` → `SetScalarParameterValue("Roughness", v)` → `SetMaterial(i, MID)` → 读 after；MID 存入 `UPROPERTY TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitHairMIDs` 防 GC；逐槽 + 汇总日志。
- 日志格式：
  - B：`CBJQ_MAIN lookdev_hair slot=<slot> mi=<MI> param=Roughness before=0.360 after=0.520 runtime=mid applied=1 unit=girl001 outfit=skin01101`（3 行）+ `CBJQ_MAIN lookdev_hair arg=0.520 target=hair_param_roughness on=1 applied=3 unit=girl001 outfit=skin01101`。
  - A/A2：`CBJQ_MAIN lookdev_hair arg=0.000 target=hair_param_roughness on=0 applied=0 unit=girl001 outfit=skin01101`（无 MID 行）。
- B 值依据：0.36→0.52 抬升 +0.16（与 round03b 皮革 0.52→0.38 的步长同量级），把白发从偏光泽（0.36）推到缎面漫反射区间（~0.5），预期加宽高光瓣、降低白场高光峰值而不引入金属/塑料感；仍远低于完全哑光。

## 5. 编译 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → 输出 `CPP build and automation checks succeeded.`；`Evidence/cpp_tests_summary.json`：buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true。

## 6. 拍摄（A/B/A2 × full/half/face，共 9 张，1920×1080 TSR 100，无 UI，freeze 0.8，FaceClip=dlg_stand01，无其它 lookdev 开关）

- `shots_run.json`：9 次全部 `exit=0`、`timedOut=false`、`attempts=1`、`retryNote=""`、`shot=true`；单次 wall：A_full 18.9s、A_half 18.9s、A_face 18.8s、B_full 18.9s、B_half 19.1s、B_face 19.5s、A2_full 19.3s、A2_half 19.1s、A2_face 18.8s（范围 18.8–19.5s）。
- 日志核对（`log_check.json`，`Pipeline/check_lookdev_round04_logs.py`）：`ok=true`；每个 preset 内 A/B/A2 的 `lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`（full 0 / half 2 / face 2）、`lookdev_faceclip`(1)、`lobby_mat`(1)、`apply`(1)、`state=enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2，全 0 关闭)、`CBJQ_CHARACTER_LIFE`(1)、`CBJQ_HOUSE_ANIM`(2)、`CBJQ_REALISM_PILOT`(1，eye=1) 归一化内容 **逐行一致（SHA1 相同）**；唯一不同组是 `lookdev_hair`（符合预期）。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。
- 开关：A/A2 `arg=0.000 ... on=0 applied=0` 且无 MID 行；B 3 槽 `before=0.360 after=0.520 runtime=mid applied=1` + 汇总 `on=1 applied=3` 回读成功（full/half/face 均同）。

## 7. 指标（`metrics.json`；`board_stdout.txt` 为完整输出）

全图差异（MAE 0–255）：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 |
|---|---|---:|---:|---:|---:|
| full | A vs B | 0.3646 | 49.14 | 0.284% | 0.009% |
| full | A vs A2 | 0.3522 | 49.70 | 0.212% | 0.008% |
| full | B vs A2 | 0.2966 | 51.29 | 0.126% | 0.003% |
| half | A vs B | 0.3438 | 49.72 | 0.258% | 0.008% |
| half | A vs A2 | 0.3642 | 49.60 | 0.242% | 0.007% |
| half | B vs A2 | 0.3684 | 49.05 | 0.289% | 0.012% |
| face | A vs B | 0.3931 | 47.42 | 0.576% | 0.026% |
| face | A vs A2 | 0.3439 | 49.94 | 0.214% | 0.005% |
| face | B vs A2 | 0.3450 | 48.29 | 0.444% | 0.019% |

- 全图 A vs B 与 A vs A2 噪声同量级（1.04× / 0.94× / 1.14×）；严格 `|gray|≥25` 结构化差异框三机位均为空（A vs A2 也为空）。
- 噪声门控块定位（24px 块均值 |B−A|≥1.0 且 |A2−A|<0.5，最大连通分量 +16px）：full `[744,192,816,264]`、half `[960,240,1080,360]`、face `[960,504,1224,720]` —— 都落在头部右侧（主光 KeyWarm 来自 +X 侧）的受光发丝/刘海与右脸边缘，说明差异真实存在但只集中在受光侧、幅度小。

ROI 亮度（L 0–255）与 ROI 差异（框依据：1920×1080 画面上从 `tmp/grid_*.jpg` 100px 网格目视裁切；hair=眼线以上纯头发/刘海；eye=双眼含刘海边缘；skin=未被头发槽作用的皮肤控制区：full/half 大腿、face 脸颊/下巴）：

| 预设 | ROI | 框 | luma A / B / A2 | Δluma B−A | Δluma A2−A | MAE A-B / A-A2 / B-A2 | changed>20 A-B / A-A2 |
|---|---|---|---:|---:|---:|---|---|
| full | hair | [680,120,800,214] | 207.804 / 208.423 / 207.907 | **+0.619** | +0.103 | 1.071 / 0.741 / 0.810 | 0.115% / 0.080% |
| full | eye | [710,216,764,242] | 215.289 / 215.490 / 215.307 | +0.201 | +0.018 | 1.160 / 1.033 / 0.739 | 0.000% / 0.000% |
| full | skin | [630,620,740,760] | 218.748 / 218.777 / 218.784 | +0.029 | +0.036 | 0.675 / 0.687 / 0.462 | 0.006% / 0.006% |
| half | hair | [875,170,1060,285] | 207.606 / 208.008 / 207.643 | **+0.402** | +0.037 | 0.912 / 0.656 / 0.981 | 0.075% / 0.019% |
| half | eye | [905,285,1020,325] | 199.113 / 199.776 / 199.154 | +0.663 | +0.041 | 1.555 / 1.195 / 1.647 | 0.565% / 0.065% |
| half | skin | [900,940,1000,1060] | 213.437 / 213.421 / 213.452 | −0.016 | +0.015 | 0.399 / 0.433 / 0.415 | 0.000% / 0.000% |
| face | hair | [745,300,1195,555] | 213.187 / 213.504 / 213.163 | **+0.317** | −0.024 | 0.690 / 0.433 / 0.587 | 0.055% / 0.019% |
| face | eye | [870,560,1075,625] | 200.400 / 201.017 / 200.363 | +0.617 | −0.037 | 1.568 / 1.082 / 1.296 | 0.390% / 0.008% |
| face | skin | [880,640,1030,730] | 139.724 / 139.977 / 139.722 | +0.253 | −0.002 | 0.881 / 0.717 / 0.713 | 0.096% / 0.067% |

- 头发 ROI：三机位 B 一致略变亮（+0.32 ~ +0.62/255，约为同 ROI A/A2 噪声的 6–11 倍），ROI MAE A-B 为 A-A2 的 1.4–1.6 倍 → **方向一致的可测信号，但绝对幅度 <0.7/255（<0.3%）**。
- 眼睛 ROI：Δluma +0.2 ~ +0.66，但该框内包含覆盖眼睛的刘海；eye ROI 的 A-A2 噪声本身较高（MAE 1.03–1.20），B-A2 MAE 接近 A-B → 属于刘海边缘变化 + 眼部高对比边缘的 TSR 抖动，眼睛槽未被覆盖（日志已证 eye 槽仍是 Eye V4）。
- 皮肤控制区：三机位 Δluma 与 MAE A-B / A-A2 基本同量级（full/half 完全不变；face 脸颊 MAE +0.16、Δluma +0.25，可能来自刘海投影/TSR 噪声），无成块变化。

## 8. 审图结论（`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`：A | B | B−A×4 全图 + 2×/4× 裁切：头发、眼睛、皮肤控制）

- `review_face_AB.jpg`（最清晰）：2× 头发裁切 A/B 肉眼几乎完全一致，发束高光仍接近白场，刘海/侧发明暗层次无可见变化；`B−A×4` 2× 头发图仅在发丝边缘/轮廓出现极细的暗线（TSR 边缘抖动级别），没有成片高光收缩或扩张。2× 眼睛裁切（睁眼 dlg_stand01）A/B 相同；2× 脸颊/下巴对照 A/B 相同。
- `review_half_AB.jpg`：2× 头发/4× 眼睛/2× 大腿对照同上，A/B 无可辨区别，差值面板近乎全黑（仅轮廓边缘细点）。
- `review_full_AB.jpg`：全身距离完全不可辨；差值面板仅角色轮廓极弱边缘。
- 无过亮、无塑料感、无发丝发灰/不自然；但**也没有出现肉眼可见的"更有层次"变化**。Roughness 0.36→0.52 属于可测但不可见的弱正向（头发整体略微变亮、受光侧轮廓块有极小幅度变化）。
- 若下一轮继续头发方向，候选（未测，仅 Derived）：更强 Roughness（如 0.65–0.75）、降低 Specular 0.6→0.4（压白发高光过曝）、提高 BacklightStrength 0.06→0.15（边缘透光分层）、或调整 Anisotropy 0.7；或转入眼睛（在 V4 默认上试 ClearCoatRoughness/WetStrength 单变量，但画面占比小）。

## 9. 改动文件清单

- `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（Round 04 开关注释、`OutfitHairRoughness`、`OutfitHairMIDs`）
- `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainOutfitHairRoughness=`；`ApplyLobbyMaterials` 中头发 3 槽 MID 覆盖与 `CBJQ_MAIN lookdev_hair` 日志）
- `Pipeline/ue/probe_round04_hair_eye.py`（头发/眼睛资产探测）
- `Pipeline/run_lookdev_round04.ps1`（A/B/A2 × full/half/face 拍摄）
- `Pipeline/make_lookdev_round04_board.py`（指标 + 审图 JPG）
- `Pipeline/check_lookdev_round04_logs.py`（日志不变量核对）
- `Evidence/quality/2026-12-31-round04-hair-eye/`：9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`hair_eye_probe.json`、`probe_report`（在 `Evidence/quality/round04_probe_report.json`）、`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`、`board_stdout.txt`、`tmp/grid_*.jpg`、本文件。
- 未改 `docs/`、未改资产、未 git commit/push。所有旧开关默认关闭且本轮未传。
