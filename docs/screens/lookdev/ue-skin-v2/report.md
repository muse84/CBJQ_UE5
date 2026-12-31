# UE 实景皮肤 v2 调查 + `RoughnessScale` 单变量 A/B/A2（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`568a2b5`；本轮代码/脚本/证据提交 `959a75b`（文档提交见 git log；未改资产）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2\`。调查细节见同目录 `investigation.md`。
探测 JSON：`skin_graph_probe.json`（材质图/SP/MI）、`skin_graph_probe2.json`（常量/贴图导入设置）；报告 `Evidence/quality/ue_skin_v2_probe_report.json`、`ue_skin_v2_probe2_report.json`（均 ok=true / errors=[]）。

## 1. 结论（先给结果）

- **UE 实景皮肤为什么没有 Blender v2 质感（Verified 缺陷 + Derived 成因）**
  1. **蒙版贴图 sRGB 解码缺陷（本轮找到的实质数值 bug）**：`M_Char_Skin_CWeak` 的流程图把 `RoughnessTex / OilMaskTex / BloodMaskTex` 接成线性 `SAMPLERTYPE_MASKS`，但这 3 张贴图资产（face/body 的 `RoughC_weak`、`Blood`、`OilMask`）导入设置是 **sRGB=True / TC_DEFAULT**，采样时被 sRGB 解码：`face_roughc_weak` 均值 0.722→**0.484**（p05 0.569→0.283、p95 0.780→0.571），`body_roughc_weak` 0.694→**0.442**；`face_blood` 0.229→**0.068**；`oilmask` 0.163→**0.063**。结果：皮肤有效粗糙度远低于 Blender v2（用原始线性 0.722），更光亮/塑料、下巴硬白高光；血色和油膜权重各被压到 ~0.3/0.4 倍，脸发白无血色、无油光。
  2. **`SubsurfaceStrength` 惰性根因（Verified）**：材质里它只接到 `MP_SUBSURFACE_COLOR`（`Normalize` 之后的 `Multiply_29 = DiffuseTex*SubsurfaceTint*SubsurfaceStrength`）；引擎 `ShadingModels.ush` 的 `SubsurfaceProfileBxDF` 在 `MSM_SUBSURFACE_PROFILE` 下只用 `GBuffer.DiffuseColor/SpecularColor/Roughness` 与 SP LUT，**不读 SubsurfaceColor**（`character_materials.py` 第 330 行注释同）→ Round05 的 0.01↔1.00 零差异由此解释。真实 SSS 由 `SP_Char_Skin_CWeak` 驱动（`mfp=1.6, world_unit_scale=0.1, color=(1,0.28,0.18), scattering=0.8, normal_scale=0.08`），MID 标量无法改。
  3. **法线不是缺失**：8 张贴图全部接线（采样器 COLOR/NORMAL/MASKS 正确对应），MI 法线强度 `1.2/0.8` 恰好补偿 `normalize(Base+1.2*Pore+0.8*FinePore)` 的 Z 和（≈2.95）稀释，等效 XY std ≈0.077 vs Blender v2 ≈0.083；毛孔在 1080p 大厅机位（脸宽 ~120–190px，PoreTiling 12/FinePoreTiling 14）被 mip 抹平，且基础法线贡献被稀释到 0.018。
  4. **环境**：6 盏方向光合计 intensity 16.3 + PPV exp_bias 0.25 使 face ROI mean luma **224.4**/255（RGB 245/218.8/199.4；Blender v2 face ROI 181.5），高调低对比压扁微细节；SSS cvar 默认开启（`r.SSS.Scale=1/SampleSet=2/Quality=1/HalfRes=0`），无 `r.Skin*` 覆盖。
- **本轮唯一变量**：3 个皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`，SkinC/weak MI）的标量 **`RoughnessScale`：1.000 → 1.500**，运行时 MID 开关 `-CBJQMainSkinRoughnessScale=1.5`（默认关闭）。依据：补偿 sRGB 解码，face 均值 0.484×1.5=0.727 ≈ Blender v2 线性值 0.722；直接针对"塑料高光"这一最显著差距（Round05b/05c 的 Specular 已证伪）。
- **实测结果**：9/9 exit=0；B 组 3 槽 `before=1.000 after=1.500 runtime=mid applied=1`；A/A2 `on=0 applied=0` 无 MID；日志不变量 SHA1 一致、唯一不同组 `lookdev_skin`。**画面有可测、一致的皮肤效应但幅度克制**：身体（大腿）ROI 最明显（full MAE 2.29 vs 噪声 0.69、Δluma +1.26、p05 +9（暗部抬亮）、std −1.96；half MAE 2.74 vs 1.13、Δluma +1.36、p05 +6、std −2.34、changed>4 14.6% vs 噪声 ~0.9%），24px 噪声门控块定位在腿部（peak +3.99 / +6.04）；face 机位脸部 ROI MAE 1.28 vs 噪声 0.77、Δluma +0.47 vs −0.02、**luma≥250 0.47%→0.0%**（下巴触白消除）、max|gray| 38；full/half 脸部有同向但更小差异（MAE 0.98 vs 0.63 / 1.81 vs 1.27），服装控制区与噪声同量级（Δluma ≤0.03）。观感：B 皮肤漫反射层更亮、暗部抬升、硬/镜面高光减弱（更哑光/少塑料），未出现发黑或过曝；脸部在 full/half 仍远不到 Blender v2 的毛孔可见度（见 §9 缺口）。

## 2. 调查发现摘要（详见 `investigation.md`）

### Verified
- `M_Char_Skin_CWeak`：52 个表达式全部从输出可达、`error_expressions=[]`；shading `MSM_SUBSURFACE_PROFILE`，SP=`SP_Char_Skin_CWeak`，3 个 MI 重读一致（face：`BloodStrength 0.16, DetailStrength 0.42, RoughnessScale 1.0, OilStrength 0.20, Specular 0.46, OilSpecBoost 0.14, PoreTiling 12, PoreStrength 1.2, FinePoreStrength 0.80, FinePoreTiling 14, SubsurfaceStrength 0.70, RimStrength 0.02`；body：`DetailStrength 0.231, OilStrength 0.12, OilSpecBoost 0.08, PoreTiling 14, FinePoreStrength 0.75, FinePoreTiling 16, RimStrength 0.015`）。
- 节点图：BaseColor=`lerp(lerp(Diffuse, Diffuse*WarmTint, BloodMask*BloodStrength)*Tint, ×(DetailAlbedo*2), DetailStrength)`；Roughness=`lerp(0, RoughnessTex*RoughnessScale, OilMask*OilStrength)`（Constant_3=0）；Normal=`normalize(NormalTex + PoreStrength*PoreTex(tc*PoreTiling) + FinePoreStrength*FinePoreTex(tc*FinePoreTiling))`；Specular=`Specular + OilMask*OilSpecBoost`；SubsurfaceColor=`Diffuse*SubsurfaceTint*SubsurfaceStrength`（在 Profile 机型被忽略）；Emissive=`Fresnel(exp 5, base 0.04)*RimStrength*RimTint`。
- 贴图导入：Diffuse/Detail sRGB=True+COLOR（正确）；Normal/Pore/FinePore sRGB=False+TC_NORMALMAP（正确）；**RoughC_weak、OilMask、Blood（face/body 及共用 OilMask）sRGB=True+TC_DEFAULT 但按 MASKS 线性采样（缺陷）**。`HLSLMaterialTranslator.cpp` 第 7018 行附近 SAMPLERTYPE_Masks 直接输出采样值，sRGB 解码由纹理资产 sRGB 格式决定。
- SP 实读：`SP_Char_Skin_CWeak` settings `mfp=1.6, world_unit_scale=0.1, mean_free_path_color=(1,0.28,0.18), scattering_distribution=0.8, normal_scale=0.08, roughness0=0.75, roughness1=1.3, lobe_mix=0.85, ior=1.55, surface_albedo=(0.9106,0.3383,0.2718), SIH_AFIS`；`CStrong mfp=2.0/color(1,0.25,0.16)/scatter 0.85`。
- UE 实景（Round05 A）：face ROI luma mean 224.44 / p05 206.75 / p95 237 / max 252 / luma≥250 0.47% / RGB (245.0,218.8,199.4)；full face ROI mean 225.38/std 9.58/p05 201/p95 232；3× 裁切目视无毛孔、下巴硬白块高光、肤色苍白。Blender v2 face ROI luma 181.51→182.82，2× 裁切可见毛孔/血色/微湿唇。
- 灯光（日志）：6 方向光 intensity 4.4/1.9/1.5/4.2/2.8/1.5（合计 16.3），无 SkyLight/点光/聚光/矩形光；PPV `exp_bias=0.25 min=max=1.0 sat=1.12 contrast=1.29 white_temp=6000 bloom=0.1 vignette=0.3 indirect=0.8`。cvar `r.SSS.Scale=1, SampleSet=2, Quality=1, HalfRes=0`，项目 ini 无皮肤/SSS 覆盖。
- 已证伪：`SubsurfaceStrength 0.01↔1.00` 零差异（Round05）；`Specular 0.62` 不可见 / `0.80` 触白（Round05b/05c）。

### Derived
- 效果链：RoughC_weak 被 sRGB 解码 → 有效 roughness 偏低（face 0.484/body 0.442，局部 0.28）→ 宽高光瓣收窄、镜面亮斑硬白、塑料感；Blood/Oil 蒙版解码后权重过小 → 苍白、无油光；再叠加高调 6 灯照明与 1080p 毛孔欠采样，构成与 Blender v2 的差距。单一标量无法全修，`RoughnessScale` 是数值上有精确目标（0.727≈0.722）且最直接对应"塑料感"的杠杆。
- 备选（未选）：`BloodStrength` 需 ×3–5 才能抵消解码，易过红；`OilStrength` 仅局部且不解决整体塑料感；`PoreTiling/FinePoreTiling` 降频证据弱（即使 5/9 在 190px 脸上仍处 mip 区）；`Tint` 是向量且 Blender v2 未施加；SP 资产属于资产修改（禁止）。

### Unknown
- sRGB 解码的 GPU 端数值未直接采样验证（依据资产字段 + 引擎采样器代码 + 黑盒结果）；若实际未解码，`RoughnessScale 1.5` 等价于把 roughness 推高 ~1.5×（仍可能只是更哑光）。
- 实际幅度是否达到总控期望、1.5 是否最优（可能 1.3–1.4 更自然）；毛孔可见度（未改 tiling）、SSS 观感（SP 资产/Profile 不能由 MID 改）、高调曝光是否应另立灯光/PPV 变量。

## 3. 选定的单一变量、开关与读回

- 开关：`-CBJQMainSkinRoughnessScale=<0..4>`（`CBJQMainMenuGameMode.h/.cpp` `BeginPlay` 解析，`FMath::Clamp(0,4)`；缺省/0 关闭，不建 MID、不 SetMaterial）。B 组传 `1.5`。
- 实现：`ApplyLobbyMaterials()` 末尾（Subsurface/Specular 块之后）对 `BoardChar->GetMesh()` 与 `BoardChar->FaceMesh` 按皮肤槽规则（含 `face01_inst`/`body00_inst` 且不含 `shadow`）建 MID，读 before → `SetScalarParameterValue("RoughnessScale", arg)` → `SetMaterial` → 读 after，MID 存 `OutfitSkinRoughnessScaleMIDs` 防 GC；逐槽 + 汇总日志。
- B 组日志实录（`B_face.log`，其余 8 份同）：
  - `CBJQ_MAIN lookdev_skin slot=girl001_body00_inst mi=MI_UpgradePBR_girl001_body00_inst param=RoughnessScale before=1.000 after=1.500 runtime=mid applied=1 unit=girl001 outfit=skin01101`
  - `... slot=girl001_face01_inst_2 mi=MI_UpgradeFace_girl001_face01_inst_2 param=RoughnessScale before=1.000 after=1.500 ...`
  - `... slot=girl001_face01_inst mi=MI_UpgradeFace_girl001_face01_inst param=RoughnessScale before=1.000 after=1.500 ...`
  - `CBJQ_MAIN lookdev_skin arg=1.500 target=skin_param_roughnessscale on=1 applied=3 unit=girl001 outfit=skin01101`
  - 旧皮肤开关行：`arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0`、`arg=0.000 target=skin_param_specular on=0 applied=0`。
- A/A2：`arg=0.000 target=skin_param_roughnessscale on=0 applied=0`，无 MID 行、无 `param=RoughnessScale`。
- 未改资产/默认预设/其他材质；旧开关（Round02–07，包括 SkinSubsurface/SkinSpecular）全部默认关闭且本轮未传。

## 4. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 14:31:18 / finishedAt 14:31:46，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true。（`build_stdout.txt`）

## 5. 实景拍摄 A/B/A2（9 次，无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2.ps1`（`-OutDir` 默认 `Evidence\quality\2026-12-31-ue-skin-v2`，`-SkinRoughnessScale 1.5`）。公共参数同 Round05：`L_Main / -game -windowed -ResX=1920 -ResY=1080 -nop4 -nosplash -DDC=NoZenLocalFallback -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`，不传其他实验开关。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 18.8 | 1 | true | — |
| A_half | 0 | false | 18.8 | 1 | true | — |
| A_face | 0 | false | 18.7 | 1 | true | — |
| B_full | 0 | false | 19.0 | 1 | true | — |
| B_half | 0 | false | 18.6 | 1 | true | — |
| B_face | 0 | false | 18.7 | 1 | true | — |
| A2_full | 0 | false | 18.7 | 1 | true | — |
| A2_half | 0 | false | 18.7 | 1 | true | — |
| A2_face | 0 | false | 18.6 | 1 | true | — |

9 张 PNG 均 1920×1080（大小 2,434,854–2,504,318 B）；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines。总 wall 166.6 s。

## 6. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2_logs.py`，ok=true）

- 每 preset 内 A/B/A2 的不变量组逐行一致、SHA1 相同：`lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4，r.SSS.*)、`cmdline`/`upscaler`（剥掉输出路径与新开关后逐行一致）。
- 唯一不同组：`lookdev_skin`（符合预期）。A/B/A2 每个 preset 均 3 行汇总（subsurfacestrength/specular 关、roughnessscale B on）。
- `skin_check`（full/half/face 全 True）：A/A2 新开关 off 且无 `param=RoughnessScale`；B 3 槽 `before=1.000 after=1.500 runtime=mid applied=1` 全命中、`B_summary`、`B_no_failure`（4 行且无 applied=0）；旧皮肤开关（Subsurface/Specular）、hair/leather/weapon 均 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组均命中。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 7. 指标（`metrics.json`，0–255）

### 7.1 全图（A vs B / A vs A2 / B vs A2）

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.3426 | 49.22 | 0.282% | 0.005% | null |
| full | A vs A2 | 0.3213 | 50.87 | 0.140% | 0.003% | null |
| full | B vs A2 | 0.1339 | 52.25 | 0.150% | 0.002% | null |
| half | A vs B | 0.3970 | 47.93 | 0.405% | 0.007% | null |
| half | A vs A2 | 0.3707 | 49.46 | 0.245% | 0.007% | null |
| half | B vs A2 | 0.3711 | 48.06 | 0.418% | 0.007% | null |
| face | A vs B | 0.3041 | 50.63 | 0.168% | 0.004% | null |
| face | A vs A2 | 0.3393 | 50.22 | 0.197% | 0.003% | null |
| face | B vs A2 | 0.3391 | 49.98 | 0.233% | 0.005% | null |

全图指标被大面积背景/服装稀释；ROI 与门控块更说明问题（7.2/7.3）。

### 7.2 皮肤 ROI 与服装控制区

| 预设 | ROI | 框 | A luma / std / p05 / p95 / ≥250% | B−A Δluma / Δstd / Δp05 / Δp95 / Δ≥250% | A2−A Δluma | MAE A-B / A-A2 / B-A2 | ROI changed>4 A-B / max\|gray\| |
|---|---|---|---|---:|---|---|---|
| full | face_skin | [722,215,750,238] | 225.388 / 9.641 / 201 / 232 / 0% | +0.334 / +0.001 / 0 / +1 / 0 | +0.008 | 0.976 / 0.629 / 0.866 | 0.78% / 6 |
| full | body_skin | [630,600,700,740] | 217.346 / 21.948 / 176 / 236 / 0% | **+1.261 / −1.962 / +9 / −1.95 / 0** | −0.004 | **2.289 / 0.690 / 2.205** | 12.35% / 34 |
| full | outfit_control | [660,300,760,420] | 100.916 / 70.933 / 15 / 226 / 0% | +0.004 / −0.023 / +1 / 0 / 0 | +0.004 | 0.603 / 0.599 / 0.017 | 2.14% / 26（仅边缘） |
| half | face_skin | [930,310,1005,338] | 186.175 / 81.762 / 0 / 235 / 0.048% | +0.826 / +0.192 / 0 / +1 / −0.048 | +0.076 | 1.809 / 1.275 / 1.624 | 7.05% / 21 |
| half | body_skin | [800,900,875,1060] | 216.346 / 15.684 / 184 / 233 / 0% | **+1.360 / −2.339 / +6 / −1 / 0** | +0.003 | **2.742 / 1.126 / 2.654** | 14.59% / 24 |
| half | outfit_control | [840,500,1000,640] | 100.588 / 78.259 / 12 / 225 / 0% | +0.012 / +0.004 / 0 / 0 / 0 | +0.008 | 0.450 / 0.532 / 0.420 | 0.89% / 31（仅边缘） |
| face | face_skin | [895,622,992,690] | 224.443 / 33.611 / 206.75 / 237 / **0.47%** | **+0.469 / +0.118 / +0.25 / 0 / −0.47** | −0.022 | **1.276 / 0.772 / 1.334** | 2.64% / 38 |
| face | body_skin | — | 不可见（领口/手套遮住） | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.793 / 80.837 / 8 / 229 / 0% | −0.027 / +0.036 / 0 / 0 / 0 | −0.031 | 0.343 / 0.452 / 0.435 | 0.78% / 30（仅边缘） |

- 脸部 ROI B−A 的 MAE 为噪声 A−A2 的 1.55×（full）/1.42×（half）/1.65×（face），Δluma 同向为正且大于噪声；face 机位 p95 不变（237）但 ≥250 从 0.47%→0%（下巴触白消失），Δstd +0.118（动态范围略增）。
- 身体 ROI B−A 的 MAE 是噪声 3.3×/2.4×；Δluma +1.26/+1.36（漫反射层变亮）、p05 +9/+6（暗缘/阴影被抬亮）、p95 −1.95/−1（高光峰值下降）、std −1.96/−2.34（更柔和的漫反射梯度）——与"粗糙度增大 → 镜面能量转漫反射、硬高光变软"一致。
- 服装控制区 B−A 与 A−A2 同量级（Δluma ≤0.031，MAE 比 0.76–1.15），说明只动了皮肤槽；`max|gray|` 26–31 来自轮廓/发丝边缘 TSR 噪声。

### 7.3 24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5）

| 预设 | qualifying blocks | components | main bbox (px) | peak block xy | peak mean signed gray diff |
|---|---:|---:|---|---|---:|
| full | 25 | 4 | [672,576,696,840] | (672,600) | +3.991（大腿皮肤） |
| half | 53 | 3 | [792,768,1056,1080] | (864,888) | +6.040（大腿皮肤） |
| face | 8 | 2 | [1008,576,1080,672] | (1032,624) | +2.465（脸部右侧邻接皮肤/发缘区） |

`structured_bbox_thr25` 三机位 A-B 均 null（无全图级强差异块）；`changed>20` 全图 ≤0.007%。

## 8. 审图板目视（已实际查看 3 张 JPG）

- `review_full_AB.jpg`（A|B|B−A×4 全图 + 6× 脸 + 3× 大腿 + 3× 服装）：B−A×4 差值板大腿两条腿出现成片青绿色轮廓（皮肤亮部/漫反射变化），脸部 6× 只有极弱细点，服装控制区差值板只有暗噪声/边缘细线；A/B 并排全身观感接近（变化克制）。
- `review_half_AB.jpg`：3× 大腿 A/B 可辨差异——B 大腿更亮、暗侧更通透、高光条更柔（Δluma +1.36、p05 +6、std −2.34）；3× 脸部 A/B 变化很弱（B 略亮、下巴高光略柔）；3× 服装控制区无差异。
- `review_face_AB.jpg`：3× 脸部 A/B 观感基本一致，B 下巴白色高光斑略收/略软（luma≥250 0.47%→0%），脸颊/唇区极微变化；B−A×4 在脸颊、唇、下颌呈散点状低强度（max 38），无成片过曝或色偏；2× 服装控制区无差异。
- 结论：变量生效且只作用于皮肤（身体最明显、脸部克制），方向符合"降低塑料/镜面感、增加漫反射肤色"；未达到 Blender v2 的毛孔/血色/SSS 观感（见 §9）。

## 9. 缺口 / Unknown / 建议下一步（交总控）

1. **幅度偏克制**：full/half 脸部、face 机位脸部视觉上"细微"；身体改善明确但脸部仍缺 Blender v2 的毛孔与血色。是否接受该方向继续（如 `RoughnessScale 1.3/1.4` 微调、或改为"皮肤 v2 预设"同时补偿 `BloodStrength`（×3–5）+ `OilStrength`）由总控决定。
2. **sRGB 根因修复**：治本办法是把 3 类蒙版贴图资产改为 sRGB=False（或材质改接线性采样/预乘补偿），属于资产修改（本轮禁止，需单独立项 + 重新探测 MI/材质效果）。
3. **SSS**：`SubsurfaceStrength` 已证伪且 Profile 机型忽略 SubsurfaceColor；要接近 Blender v2 SSS 需改 SP 资产参数或母材质（资产改动）。`r.SSS.*` cvar 虽开启，但未单独验证其对当前 Profile 的可见量。
4. **毛孔**：1080p 大厅机位下 Pore/FinePore 频率被 mip 抹平、基础法线被加法归一化稀释到 ~1/3；若要实景毛孔可见需改材质图（法线缩放基法线）或大幅降 PoreTiling/FinePoreTiling（未测）。
5. **环境侧**：6 方向光合计 16.3 + PPV exp_bias 0.25 使 face ROI 224 luma（Blender 181.5）；皮肤材质开关无法修曝光/高调，是否立灯光/PPV 变量由总控决定。
6. 仅在 L_Main / girl001 / skin01101 / 现有 PPV 下验证；其他角色/灯光/机位未测。

## 10. 改动/产出文件

- 代码：
  - `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`OutfitSkinRoughnessScale`、`OutfitSkinRoughnessScaleMIDs`）
  - `CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinRoughnessScale=`；`ApplyLobbyMaterials()` 皮肤 3 槽 `RoughnessScale` MID 覆盖与 `lookdev_skin` 日志）
- 脚本：
  - `Pipeline/ue/probe_ue_skin_v2_graph.py`（材质图/SP/MI 探测）
  - `Pipeline/ue/probe_ue_skin_v2_consts.py`（常量/贴图导入设置探测）
  - `Pipeline/run_lookdev_ue_skin_v2.ps1`（A/B/A2 × full/half/face 拍摄）
  - `Pipeline/make_lookdev_ue_skin_v2_board.py`（metrics.json + 3 张审图 JPG）
  - `Pipeline/check_lookdev_ue_skin_v2_logs.py`（日志不变量/开关核对 → log_check.json）
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2/`：
  - `investigation.md`、`report.md`
  - 9×(png+log)：`A_{full,half,face}`、`B_{full,half,face}`、`A2_{full,half,face}`
  - `shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`
  - `metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`
  - `review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`
  - `skin_graph_probe.json`、`skin_graph_probe2.json`
  - 辅助裁切：`tmp_ue_face_zoom.png`（Round05 A_face 3× 放大）、`tmp_face_diff_region_AB.jpg`
- 另：`Evidence/quality/ue_skin_v2_probe_report.json`、`Evidence/quality/ue_skin_v2_probe2_report.json`、`Evidence/cpp_tests_summary.json`、`Logs/cpp_build_latest.log`、`Evidence/automation/automation_run.log`。
- 未改 `docs/`、未改 UE 资产、未 commit/push；旧开关默认关闭，未传时行为不变。

## 11. 验收记录

| 项 | 结果 | 依据 |
|---|---|---|
| 书面调查结论（UE vs Blender v2 差距证据） | PASS | `investigation.md`；`skin_graph_probe*.json`；引擎源码行号；像素统计；收到 8 张探针/脚本证据 |
| 唯一变量明确 · 默认关闭 · 运行时 only | PASS | `-CBJQMainSkinRoughnessScale=1.5`，0=off；未改资产/默认预设 |
| 读回值确认生效 | PASS | B 3 槽 `before=1.000 after=1.500 runtime=mid applied=1`；A/A2 `on=0 applied=0` 无 MID |
| 9 次实景运行 exit=0 | PASS | 9/9 exit=0、attempts=1、无 timeout；`shots_run.json` |
| A/B/A2 日志不变量一致、唯一不同组 | PASS | `log_check.json` ok=true；唯一 `lookdev_skin`；错误计数全 0 |
| 9 张 1920×1080 PNG | PASS | 尺寸/大小见 §5 |
| metrics.json / log_check.json / 3 review JPG | PASS | 本目录文件清单 §10 |
| 构建 + 50/50 自动化测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` |
| "补足 Blender v2 质感" | 部分 / 交总控 | 身体 ROI 可测明显、脸部细微且消除触白；毛孔/血色/SSS 未达 Blender v2（§9） |
| docs/ 未改 / 未 commit | PASS | git 仅工作区代码/脚本/证据（见下） |

## 12. 总控审图与判定（2026-12-31，已实际查看 3 张 review JPG）

- 3× 脸部：A/B 几乎一致，B 下巴白斑略收（luma≥250 0.47%→0%），无可见毛孔/血色/SSS 增强；3× 大腿：B 更亮、暗侧更通透、高光更柔（更哑光/少塑料），差值板成片青绿；6× 全身脸与服装控制区无差。
- 判定：**可测的正向但幅度克制（身体 > 脸部），未达 Blender v2 质感**；不单独保留 RoughnessScale 候选，继续一轮「v2 补偿预设」尝试补血色/油光（见 `docs/screens/lookdev/ue-skin-v2b/report.md`）。
