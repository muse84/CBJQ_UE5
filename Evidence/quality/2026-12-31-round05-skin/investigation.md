# Round 05 基线调查与单变量实验 — 皮肤（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`547f230`（本轮改动未 commit）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round05-skin\`。

来源（均为实读/实测）：
- 源码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h/.cpp`（`ApplyLobbyMaterials` 第 329–506 行改动前；`BeginPlay` 开关解析）、`CBJQOperativeCharacter.cpp`（`ApplyOperativeVisuals` 第 504–540 行 R1-C SkinC 试点）。
- 资产探测（UE 5.9 Python，NullRHI）：`Pipeline/ue/probe_round05_skin.py` → `skin_probe.json`（`probe_report.json`：ok=true / errors=[]）。
- 已有资料：`Pipeline/ue/apply_realism_skin_c.py`、`apply_realism_skin_d.py`；`Evidence/m6/materials/skin_d_pilot.json`、`compare_full.md`；`docs/LOOKDEV.md`、`docs/QUALITY.md`、`docs/MASTER_PLAN_APPENDIX_L-AE.md` 附录 X；`docs/screens/lookdev/round03/investigation.md`；`docs/screens/lookdev/round04/investigation.md`。
- 运行时：本轮 9 份日志（A/B/A2 × full/half/face）、2 份诊断日志（`diag_face_sub0p01.log` / `diag_face_sub1p00.log`）、`log_check.json`、`metrics.json`、3 张审图板。

## 1. Verified（已核实）

### 1.1 皮肤槽位与大默认材质链路（探测 `meshes` + 源码 + 日志）
- girl001 body 网格 `Girl001AnimLibrary` 的皮肤槽：`girl001_body00_inst`（默认引用 `/Game/Girl001/Library/girl001_anim_library/Materials/girl001_body00_inst`）。
- girl001 face 网格 `Girl001FaceUpgrade` 的皮肤槽：`girl001_face01_inst`、`girl001_face01_inst_2`（另有 `girl001_eye01_inst`、`girl001_eye01_shadow_inst` 非皮肤）。
- `ApplyLobbyMaterials()`（`CBJQMainMenuGameMode.cpp` 第 333–366 行）只对槽名含 `face01_inst` / `body00_inst` 且不含 `shadow` 的槽，按当前 MI 名加载 `/Game/CBJQ/RealismPilot/{SkinC/weak|SkinD/weak}/<MI名>` 替换；默认 `SkinFolder=SkinC/weak`（`r.CBJQ.PilotSkinD=0` 且未传 `-CBJQPilotSkinD`）。
- 本轮 9 份日志全部为 `CBJQ_MAIN lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak`（SHA1 `b43be82776dc` A/B/A2 一致）→ 大厅默认实际加载的 3 个槽/资产：
  - `girl001_body00_inst` → `/Game/CBJQ/RealismPilot/SkinC/weak/MI_UpgradePBR_girl001_body00_inst`
  - `girl001_face01_inst` → `/Game/CBJQ/RealismPilot/SkinC/weak/MI_UpgradeFace_girl001_face01_inst`
  - `girl001_face01_inst_2` → `/Game/CBJQ/RealismPilot/SkinC/weak/MI_UpgradeFace_girl001_face01_inst_2`

### 1.2 母材质与着色模型（探测 `materials`）
| 材质 | 类型 | shading_model | blend_mode | SubsurfaceProfile | 参数（标量/向量/贴图） |
|---|---|---|---|---|---|
| `M_Char_Skin_V2`（原 MI 父） | Material | `MSM_SUBSURFACE_PROFILE` (5) | `BLEND_OPAQUE` (0)，two_sided=false | `SP_Char_Skin` | 12 标量 / 4 向量 / 8 贴图 |
| `M_Char_Skin_CWeak`（SkinC weak 父） | Material | `MSM_SUBSURFACE_PROFILE` (5) | `BLEND_OPAQUE` (0)，two_sided=false | `SP_Char_Skin_CWeak` | 同上 |
| `M_Char_Skin_CStrong`（SkinC strong 父） | Material | `MSM_SUBSURFACE_PROFILE` (5) | `BLEND_OPAQUE` (0)，two_sided=false | `SP_Char_Skin_CStrong` | 同上 |

- 三者标量默认值与向量默认值完全一致：`BloodStrength 0.16, DetailStrength 0.4, RoughnessScale 1.0, OilStrength 0.14, Specular 0.42, OilSpecBoost 0.1, PoreTiling 5.0, PoreStrength 0.7, FinePoreStrength 0.45, FinePoreTiling 9.0, SubsurfaceStrength 0.45, RimStrength 0.02`；向量 `Tint (1,0.965,0.935,1)`、`WarmTint (0.93,0.72,0.66,1)`、`SubsurfaceTint (0.72,0.36,0.28,1)`、`RimTint (1,0.58,0.42,1)`；贴图槽 `DiffuseTex, BloodMaskTex, DetailAlbedoTex, RoughnessTex, OilMaskTex, NormalTex, PoreNormalTex, FinePoreNormalTex`。
- 结论：皮肤材质是 **真实 SSS 着色模型（MSM_SUBSURFACE_PROFILE + SubsurfaceProfile）**，不是 Unlit/Lit 特例；所有标量都是普通 MaterialInstance 参数，MID 可覆盖并回读，但"可覆盖≠一定有画面效果"（见 1.5/3）。
- 注：探测 `SP_Char_Skin_CWeak/CStrong` 只拿到资产类型 `SubsurfaceProfile`（该类无 shading_model 等属性）；其 mfp distance/scattering 数值来自 `apply_realism_skin_c.py`（weak 1.6 / color (1,0.28,0.18) / dist 0.80；strong 2.0 / (1,0.25,0.16) / 0.85），本轮未从资产重新读取 SP 字段（Derived，见 Unknown）。

### 1.3 SkinC vs SkinD 参数差异（探测 `mis`，逐项对比；向量/贴图/override 列表逐一比对）
SkinD/weak 三个 girl001 MI 的父材质仍是 `M_Char_Skin_CWeak` / `M_Char_Skin_CWeak` / `M_Char_Skin_CWeak`（与 SkinC/weak 同父、同 SP），向量、贴图、override 键列表均与 SkinC/weak 完全一致（`vectors equal=True`，`textures diff=[]`）。有效标量差异只有：

| 参数 | 槽/MI | 原版 MI（ColorLookdev） | SkinC weak | SkinC strong | **SkinD weak** | 备注 |
|---|---|---:|---:|---:|---:|---|
| **Specular** | face01_inst / face01_inst_2 | 0.40 | 0.46 | 0.50 | **0.62** | 3 槽都改（+0.16） |
| **SubsurfaceStrength** | face01_inst / face01_inst_2 | 0.45 | 0.70 | 0.90 | **0.82** | 3 槽都改（+0.12） |
| **OilSpecBoost**（仅 body） | body00_inst | 0.05 | 0.08 | 0.10 | **0.12** | body 单槽（+0.04） |

其余有效标量在 SkinC weak / SkinD weak 完全相同（SkinC vs 原 MI 的差异）：
- `PoreStrength` 1.2（原 0.7 face / 0.65 body）；`PoreTiling` face 12（原 5）/ body 14（原 8）；`FinePoreStrength` face 0.80（原 0.45）/ body 0.75（原 0.405）；`FinePoreTiling` face 14（原 9）/ body 16（原 11）；
- `OilStrength` face 0.20（原 0.14）/ body 0.12（原 0.077）；`OilSpecBoost` face 0.14（原 0.10）；`BloodStrength` face 0.16 / body 0.14；`DetailStrength` face 0.42 / body 0.231；`RimStrength` face 0.02 / body 0.015；`RoughnessScale` 1.0。
- 贴图：SkinC/weak 的 `RoughnessTex` = `T_Char_girl001_{Face,Body}RoughC_weak_r`（原 MI 为 `T_Char_girl001_{Face,Body}Rough_r`）；其余 7 张贴图相同（`DiffuseTex T_girl001_face01_d / T_girl001_body00_d`、`NormalTex T_girl001_face01_skin_n / T_girl001_body00_n`、`BloodMaskTex`、`DetailAlbedoTex`、`OilMaskTex`、`PoreNormalTex`、`FinePoreNormalTex`）。
- MI override 里还有 `Roughness / NormalStrength / Metallic`（face）等标量名，但不在 `get_scalar_parameter_names` 有效标量里（不被当前母材质当作标量参数读取）→ 是否在图中被消费记 Unknown。
- 资产清单（AssetRegistry 探测 `asset_lists`）：`RealismPilot/SkinC` 22（`M_Char_Skin_CWeak/CStrong`、`SP_Char_Skin_CWeak/CStrong` + weak/strong 各 9 MI）；`RealismPilot/SkinD` 9（仅 `weak/` 9 MI）；`RealismPilot/Skin` 8（R1 PilotSkin dn030/dn045 4 MI + 4 贴图）；`RealismPilot/Body` 20（仅 girl007a_04）；`RealismPilot/Eye` 10；`Girl001/Derived/RealismC` 4（RoughC weak/strong Face/Body 贴图）。合计 69 资产（10+8+20+22+9），与既有记录一致。

### 1.4 运行时开关与日志（9 份日志 + `log_check.json`，ok=true）
- B 组传 `-CBJQMainSkinSubsurface=0.82`：3 槽各 1 行 `CBJQ_MAIN lookdev_skin slot=... mi=... param=SubsurfaceStrength before=0.700 after=0.820 runtime=mid applied=1 unit=girl001 outfit=skin01101`，汇总 `CBJQ_MAIN lookdev_skin arg=0.820 target=skin_param_subsurfacestrength on=1 applied=3 unit=girl001 outfit=skin01101`（full/half/face 均同）。
- A/A2 不传：仅 `CBJQ_MAIN lookdev_skin arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0 ...`，无 MID 行、无 `param=SubsurfaceStrength` 行。
- 旧开关全部默认关闭（9 份日志）：`lookdev_outfit` 2 行（weapon/leather 均 `arg=0.000 ... on=0 applied=0`）、`lookdev_hair` 1 行（`arg=0.000 target=hair_param_roughness on=0 applied=0`）；全部 `lobby_mat ... source=SkinC/weak`。
- 不变量组（灯光 6、PPV 1、scene 1、space 1、cam full0/half2/face2、faceclip 1、lobby_mat 1、apply 1、state=enter 1、shot 1、bg 1、bg_plane 1、outfit 2、hair 1、character_life 1、house_anim 2、realism_pilot 1（eye=1））：A/B/A2 组内容逐行一致（SHA1 相同）；唯一不同组 `lookdev_skin`。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

### 1.5 单变量实测结果：`SubsurfaceStrength 0.70 → 0.82` **无可测画面效果**（Verified）
- 全图（MAE/PSNR/changed>4/>20）：三机位 A vs B 与 A vs A2（同参数重跑噪声）同量级：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 |
|---|---|---:|---:|---:|---:|
| full | A vs B | 0.2914 | 51.67 | 0.092% | 0.002% |
| full | A vs A2 | 0.3376 | 50.12 | 0.195% | 0.007% |
| full | B vs A2 | 0.3564 | 49.75 | 0.214% | 0.006% |
| half | A vs B | 0.3653 | 49.23 | 0.272% | 0.009% |
| half | A vs A2 | 0.3346 | 50.48 | 0.167% | 0.004% |
| half | B vs A2 | 0.3607 | 49.58 | 0.231% | 0.010% |
| face | A vs B | 0.3288 | 50.21 | 0.196% | 0.006% |
| face | A vs A2 | 0.3391 | 50.27 | 0.195% | 0.003% |
| face | B vs A2 | 0.3024 | 51.12 | 0.124% | 0.005% |

- 强差异框 `|gray|≥25`：三机位 A vs B、A vs A2、B vs A2 均 **无**（`structured_bbox_thr25 = null`）。
- 24px 噪声门控块（`|B−A|≥1.0` 且 `|A2−A|<0.5`）：三机位 `qualifying_blocks=0`、无连通分量。
- 诊断（同一变量取极端值，face 机位、其余参数同 A_face，`diag_face_sub0p01` / `diag_face_sub1p00`，日志均 `applied=3 after=0.010 / 1.000`）：0.01 vs A_face 全图 MAE 0.2454 / Δluma −0.000，face ROI MAE 0.9051 / Δluma −0.021；1.00 vs A_face 全图 0.3608 / −0.008，ROI 0.9692 / −0.022；**0.01 vs 1.00 全图 MAE 0.353 / Δluma −0.008，ROI 0.8875 / Δluma −0.001** —— 与 A/A2 噪声同量级，无任何可见差异。
- 结论：`SubsurfaceStrength` 在 `M_Char_Skin_V2` / `M_Char_Skin_CWeak` 上**可被 MID 覆盖并回读（0.700→0.820/0.010/1.000）但对当前渲染输出无作用**（0.01 与 1.00 的画面差 = 噪声）。这属于"皮肤材质特殊 Shader（MSM_SUBSURFACE_PROFILE）下该标量无效/未接线"类情况，如实记录。

## 2. Derived（依据推断）

- **变量选择依据**（改动前）：LOOKDEV 皮肤采纳项要求"按 QUALITY 分离高光、粗糙度与散射变量"。SkinD 相对 SkinC 是多参数预设（3 项，见 1.3），其中 `Specular` 与 `SubsurfaceStrength` 都作用于 3 槽；选择 `SubsurfaceStrength 0.70→0.82` 是因为它直接对应"散射/皮肤光照响应"（LOOKDEV 目标"更自然的皮肤光照响应，避免塑料感/蜡像感"），且 0.82 位于 R1-C weak 0.70 与 strong 0.90 之间、等于已核实的 SkinD 值；而 `Specular 0.46→0.62` 在 6 盏方向光下更可能带来油光/塑料感风险。`OilSpecBoost` 仅 body 单槽（+0.04），覆盖面最小，不作首选。
- **本轮实测结论**：SubsurfaceStrength 在本材质上视觉惰性（1.5 Verified）。因此 R1-D `after_skin_d.png` 记录的"右图皮肤略亮、润一些"**不可能归因于 SubsurfaceStrength**，更可能来自同预设里的 `Specular 0.46→0.62`（以及 body 的 `OilSpecBoost 0.08→0.12`）；R1-C 弱/强档差异主要来自 SP 资产 + 毛孔/油/粗糙度贴图与 Specular 等，而非该标量。以上为 Derived（本轮未重拍 `-CBJQPilotSkinD` 预设，未单独验证 Specular/OilSpecBoost）。
- 当前大厅皮肤很亮（face ROI 平均亮度 224.4/255、mean RGB (245,219,199)；half 大腿 216.3、(249,207,180)），高调照明可能压缩细微 SSS 色调变化；但 0.01 vs 1.00 差为 0 说明主因不是压缩而是参数未生效。
- `SubsurfaceStrength` 可能未接入母材质图，或只接到在 `MSM_SUBSURFACE_PROFILE`（SSS 实际由 SubsurfaceProfile + SubsurfaceColor 引脚驱动）下不起作用的项——黑盒证据充分，具体原因 Unknown（未导节点图）。

## 3. Unknown（未核实）

- 母材质 `M_Char_Skin_V2/CWeak` 的节点图：`SubsurfaceStrength` 是否接线、接到哪里（负结果只证明"覆盖它不改变画面"）。
- `Specular 0.46→0.62`、`OilSpecBoost body 0.08→0.12` 单独在 L_Main 6 灯下的可见性与观感（未测；下一轮候选）。`-CBJQPilotSkinD` 预设整体也未在本轮重拍。
- SP 资产 `SP_Char_Skin_CWeak/CStrong` 的 mfp/scattering 字段未从资产实体重新读取（数值引自 `apply_realism_skin_c.py`）。
- MI override 中的 `Roughness / NormalStrength / Metallic`（face）不在有效标量列表中，是否在材质图中消费未核实。
- 本轮结论只在 L_Main 6 方向光 + 现有 PPV 下成立，未在其他灯光/机位/角色上复查。

## 4. 候选单变量清单

| 参数 | 槽/MI | 当前值（SkinC weak） | 候选值 | 依据 | 预期可见影响 | 状态 |
|---|---|---|---:|---|---|---|
| SubsurfaceStrength | 3 槽 `MI_UpgradeFace_girl001_face01_inst/_inst_2`、`MI_UpgradePBR_girl001_body00_inst` | 0.70 | 0.82 | SkinD 值；R1-C weak→strong 0.70→0.90；散射主参数 | 理论上增加 SSS 透红/柔和光照响应 | **本轮已测：无任何可见/可测效果（0.01 vs 1.00 亦无）→ 排除** |
| Specular | 同上 3 槽 | 0.46 | 0.62 | SkinD 值；原版 MI 0.40→更高，SkinD "略亮、润"更可能源于此 | 直射高光增强、皮肤更"润"；过量有油光/塑料感风险 | 未测；下一轮首选单变量 |
| OilSpecBoost | 仅 `body00_inst` | 0.08（face 0.14） | 0.12 | SkinD body 值 | 仅身体油光增强，脸不参与 | 未测；覆盖小 |
| OilStrength / RoughnessTex(RoughC) | 3 槽 | face 0.20 / body 0.12；RoughC weak | 原版 / strong | R1-C 体系 | 干湿/粗糙度变化（非"光照响应"） | 未测；优先级低 |
| Specular（预设对比） | `-CBJQPilotSkinD` 预设（3 参数） | SkinC weak | SkinD weak | 已有预设；可一次性回答 Specular+SSS+Oil 组合是否可见 | 预设级多参数，不可归因单参数 | 未测；可作初筛参照 |

## 5. 选定的单一变量与实现

**选定变量（按调查执行）**：3 个皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`，默认 SkinC/weak MI：`MI_UpgradeFace_girl001_face01_inst`、`MI_UpgradeFace_girl001_face01_inst_2`、`MI_UpgradePBR_girl001_body00_inst`，父 `M_Char_Skin_CWeak`）的标量 **`SubsurfaceStrength`：0.700 → 0.820**（运行时 MID，不改资产/默认预设）。

- 开关：`-CBJQMainSkinSubsurface=<0..1>`（`BeginPlay` 解析，clamp 0..1）；缺省或 `0` = 关闭（不创建 MID、不调用 `SetMaterial`）。B 组传 `0.82`。
- 实现：`CBJQMainMenuGameMode.h/.cpp`
  - `.h`：Round 05 注释；`OutfitSkinSubsurface`、`UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinMIDs`。
  - `.cpp` `BeginPlay`：`FParse::Value(..., TEXT("CBJQMainSkinSubsurface="), OutfitSkinSubsurface)` + clamp。
  - `.cpp` `ApplyLobbyMaterials()` 末尾（皮肤替换、武器/皮革/头发块之后）：遍历 `BoardChar->GetMesh()` 与 `BoardChar->FaceMesh` 的材质，按与皮肤替换相同的槽名规则（含 `face01_inst` 或 `body00_inst` 且不含 `shadow`）匹配；`GetScalarParameterValue(FHashedMaterialParameterInfo("SubsurfaceStrength"))` 读 before；`UMaterialInstanceDynamic::Create` → `SetScalarParameterValue` → `SetMaterial(i, MID)` → 读 after；MID 存入 `OutfitSkinMIDs` 防 GC；逐槽 + 汇总日志。
- 日志格式：
  - B：`CBJQ_MAIN lookdev_skin slot=<slot> mi=<MI> param=SubsurfaceStrength before=0.700 after=0.820 runtime=mid applied=1 unit=girl001 outfit=skin01101`（3 行）+ `CBJQ_MAIN lookdev_skin arg=0.820 target=skin_param_subsurfacestrength on=1 applied=3 unit=girl001 outfit=skin01101`。
  - A/A2：`CBJQ_MAIN lookdev_skin arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0 unit=girl001 outfit=skin01101`（无 MID 行）。
- 未改皮肤以外材质；未改资产；未改 `docs/`。

## 6. 编译 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → 输出 `CPP build and automation checks succeeded.`；`Evidence/cpp_tests_summary.json`：buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（startedAt 11:55:48 / finishedAt 11:56:16）。

## 7. 拍摄（A/B/A2 × full/half/face，共 9 张，1920×1080 TSR 100，无 UI，freeze 0.8，FaceClip=dlg_stand01，其余 lookdev 开关不传）

- 脚本 `Pipeline/run_lookdev_round05.ps1`，`shots_run.json`：9 次全部 `exit=0`、`timedOut=false`、`attempts=1`、`retryNote=""`、`shot=true`；单次 wall：A_full 19.1s、A_half 19.0s、A_face 18.6s、B_full 19.5s、B_half 18.6s、B_face 18.7s、A2_full 18.5s、A2_half 18.6s、A2_face 18.5s（范围 18.5–19.5s）。
- 诊断补拍（不在 shots_run.json）：`diag_face_sub0p01`（19s 左右，exit=0）、`diag_face_sub1p00`（exit=0，wall 18.7s / 18.6s，见 1.5）。

## 8. 日志核对（`log_check.json`，`Pipeline/check_lookdev_round05_logs.py`，ok=true）

- 每个 preset 内 A/B/A2 的全部不变量组逐行一致（SHA1 相同）；唯一不同组 `lookdev_skin`（符合预期）。
- 皮肤开关检查（full/half/face 均 True）：A/A2 off 且无 `param=SubsurfaceStrength` 行；B 3 槽 `before=0.700 after=0.820 runtime=mid applied=1` 全命中；B 汇总 `on=1 applied=3`；B 无 `applied=0`；hair/leather/weapon 开关 A/B 均 off；A/B/A2 `lobby_mat applied=3 ... source=SkinC/weak`。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 9. 指标与 ROI（`metrics.json`，完整输出 `board_stdout.txt`）

全图差异见 1.5 表。ROI（框从 `tmp/grid_*.jpg` 100px 网格与 `tmp/roi_check*.jpg` 裁切实拍选定；`face_skin`=脸颊/嘴/下巴，避开眼睛、刘海与侧发；`body_skin`=干净大腿皮肤；`outfit_control`=服装/背带控制区；face 机位无可见裸露身体皮肤——颈被领口遮住、手戴手套，故 body_skin=null）：

| 预设 | ROI | 框 | luma A / B / A2 | Δluma B−A | Δluma A2−A | MAE A-B / A-A2 / B-A2 | max|gray| A-B |
|---|---|---|---|---:|---:|---|---:|
| full | face_skin | [722,215,750,238] | 225.380 / 225.374 / 225.398 | −0.006 | +0.018 | 0.543 / 0.697 / 0.797 | 4 |
| full | body_skin | [630,600,700,740] | 217.388 / 217.387 / 217.336 | −0.001 | −0.052 | 0.555 / 0.732 / 0.750 | 19 |
| full | outfit_control | [660,300,760,420] | 101.008 / 101.070 / 100.915 | +0.062 | −0.093 | 0.470 / 0.684 / 0.751 | 24 |
| half | face_skin | [930,310,1005,338] | 186.213 / 186.227 / 186.216 | +0.014 | +0.003 | 1.175 / 0.917 / 1.088 | 20 |
| half | body_skin | [800,900,875,1060] | 216.336 / 216.391 / 216.338 | +0.055 | +0.002 | 1.046 / 0.784 / 0.985 | 19 |
| half | outfit_control | [840,500,1000,640] | 100.595 / 100.658 / 100.595 | +0.063 | +0.000 | 0.541 / 0.419 / 0.500 | 45 |
| face | face_skin | [895,622,992,690] | 224.443 / 224.436 / 224.436 | −0.007 | −0.007 | 0.709 / 0.762 / 0.599 | 19 |
| face | body_skin | —（不可见） | — | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.793 / 109.768 / 109.769 | −0.025 | −0.024 | 0.428 / 0.448 / 0.362 | 37 |

- 枚举所有 ROI：B−A 的 Δluma 在 ±0.07/255 内，与 A2−A（±0.09）同量级；MAE A-B 与 A-A2 之比 0.78–1.28（面颊 0.93/1.04/0.93），即**B 组在皮肤 ROI 也没有超出重跑噪声的差异**；服装控制区同样无差异（符合预期）。
- 全图 `|gray|≥25` 结构化框：无；24px 门控块：0 个。

## 10. 审图结论（`review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg`：A | B | B−A×4 全图 + 3×/6× 裁切：脸部皮肤、身体皮肤、服装控制区）

- `review_face_AB.jpg`（最清晰）：3× 脸部皮肤裁切 A/B 肉眼完全一致——脸颊高光、下颌、嘴唇区域无任何色差/润度/透红变化；`B−A×4` 面板仅黑底上的 TSR 细噪点与刘海/发丝边缘极细虚线，无皮肤区域成片变化。2× 服装控制区 A/B 相同。
- `review_half_AB.jpg`：3× 脸部、3× 大腿、3× 服装控制区 A/B 无可辨区别；差值面板同噪声级。
- `review_full_AB.jpg`：6× 脸部（含刘海/眼睛）与 3× 大腿 A/B 相同；差值面板仅轮廓边缘极弱细线。
- 无过亮、无塑料感、无蜡像感、无过度锐化；但**也没有任何可见改善**。与 1.5 指标一致：`SubsurfaceStrength` 0.70→0.82 在本材质/灯光下是惰性变量（0.01 vs 1.00 亦无差异）。

## 11. 改动文件清单

- `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（Round 05 开关注释、`OutfitSkinSubsurface`、`OutfitSkinMIDs`）
- `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinSubsurface=`；`ApplyLobbyMaterials` 中皮肤 3 槽 `SubsurfaceStrength` MID 覆盖与 `CBJQ_MAIN lookdev_skin` 日志）
- `Pipeline/ue/probe_round05_skin.py`（皮肤槽/材质/资产探测）
- `Pipeline/run_lookdev_round05.ps1`（A/B/A2 × full/half/face 拍摄 + 诊断参数支持）
- `Pipeline/make_lookdev_round05_board.py`（指标 + ROI + 审图 JPG）
- `Pipeline/check_lookdev_round05_logs.py`（日志不变量核对）
- `Evidence/quality/2026-12-31-round05-skin/`：9×(png+log)、`diag_face_sub0p01/1p00.(png|log)`、`shots_run.json`、`metrics.json`、`log_check.json`、`skin_probe.json`、`probe_report.json`、`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`、`board_stdout.txt`、`log_check_stdout.txt`、`tmp/grid_*.jpg`、`tmp/roi_check*.jpg`、本文件。
- 未改 `docs/`、未改资产、未 git commit/push。所有旧开关默认关闭且本轮未传。

## 12. 建议下一步（交总控决定）

1. 同一 3 槽的 **`Specular 0.46 → 0.62`**（SkinD 已核实值）单变量 A/B/A2：Specular 已确认是普通可覆盖标量，且 SkinD 预设可见的"略亮/润"最可能来自它；可同时留意是否出现油光/塑料感。
2. 若想先做预设级初筛：A（SkinC weak）vs `-CBJQPilotSkinD`（SkinD weak，3 参数预设）一拍即可判断 SkinD 观感是否值得单参数追查（预设级，不可归因）。
3. `SubsurfaceStrength` 在本母材质上不要再作为调参方向（0.01↔1.00 零效果）；若要真正调散射，需改 SP 资产或母材质 SubsurfaceColor 路径（属于资产/材质改动，需总控立项）。
