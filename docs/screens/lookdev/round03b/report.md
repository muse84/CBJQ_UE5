# Lookdev Round 03b — 服装和装备：皮革 vs 织物（Roughness 0.52→0.38）

- 日期：2026-12-31
- 代码版本：`e9ac194` + 本轮提交（大厅运行时开关与对照脚本；不改地图/默认资产）
- 方向：`docs/LOOKDEV.md` 后续顺序第 2 步「服装和装备」第二个单变量
- 问题：`girl001/skin01101` 服装只有织物（Roughness 0.58）和皮革（Roughness 0.52）两类槽位；把皮革槽 Roughness 降到 0.38，能否在画面里形成可辨的「皮革 vs 织物」材质区分？
- **结论：弱正向，暂不保留为最终候选。** 两个皮革槽 `Roughness 0.520→0.380` 运行时生效（日志回读一致），变化可测但很弱：A/B 全图 MAE 0.357/0.360（A/A2 噪声 0.337/0.389），差异集中在髋侧挂包（ROI 亮度 −0.52/−0.82，ROI MAE 1.05/1.18 vs 噪声 0.51/0.67）；总控审图正常距离几乎无感，2× 放大仅见挂包略暗、高光略收紧，无塑料感/过亮；织物控制区不变。本轮有新证据（槽位→画面区域定位、方向正确），按计划只再做一次更强值（Roughness 0.20）单变量对照；若无明显可见区分则停止皮革方向，转 Round 04「头发与眼睛」。（0.20 对照结果见文末补充：仍无可见区分，皮革方向停止。）

## 基线调查（Verified，详见 `docs/screens/lookdev/round03/investigation.md`）

- 样本 `girl001` / `skin01101`，大厅 `lobby_mat applied=3 source=SkinC/weak`（只覆盖 face01/body00 皮肤槽）。
- 织物槽：`girl001_body01_inst`、`girl001_body02_inst` → `MI_UpgradePBR_girl001_body01_inst` / `_body02_inst`，父 `M_Char_Outfit_Cloth`：Roughness 0.58、DetailRoughStrength 0.32、Specular 0.45、FuzzBoost 1.15、ClothWeight 0.45。
- 皮革槽：`girl001_part01_inst`、`girl001_part01_inst_2` → `MI_UpgradePBR_girl001_part01_inst` / `_part01_inst_2`，父 `M_Char_Outfit_V2`：**Roughness 0.52**、Specular 0.5、DetailRoughStrength 0.32、leather grain 法线。
- 槽位 ↔ 具体服装部位映射：**Unknown**（仅由本轮 B−A 差异定位到髋侧挂包/机械盒区域；弱信号还出现在大腿带、胸带附近，未用 UV/掩码确认）。

## 固定条件（Verified，来自本轮运行日志与 `log_check.json`）

| 项 | 值 |
|---|---|
| 关卡 / 样本 | `L_Main` 大厅，`girl001` / `skin01101`，背景 `bg=001` |
| 实际材质 | `lobby_mat applied=3 source=SkinC/weak` |
| 输出 / 内部尺寸 | 1920×1080 原生 PNG；viewport `1920x1080`；`r.ScreenPercentage=100`；`-CBJQUpscaler=tsr` |
| UI | 隐藏（`-CBJQMainShotNoUI`） |
| 姿势 | 冻结 t=0.8s：body `girl001_show_stand01`，face `girl001_dlg_rest_idle01`；`preset_frozen=1 frozen_t=0.800` |
| 曝光 / 后处理 | PPV unbound：bloom 0.10/阈值 0.75，vignette 0.30，exposure bias 0.25，min=max 1.0，saturation 1.12，contrast 1.29，white temp 6000，indirect 0.8；0 个 SkyLight |
| 灯光（6 盏 Movable 方向光） | MainKeyWarm 4.4 @(420,−40,260) p3；MainFillCool 1.9 @(360,260,180) p0；MainFillWarm 1.5 @(380,−320,160) p1；MainRimCyan 4.2 @(−340,180,250) p2；MainRimWarm 2.8 @(−300,−220,230) p4；MainTop 1.5 @(0,0,400) p5 |
| 其他开关 | 未传 FaceClip / FillScale / ContactShadow / OutfitWeaponMetallic（均保持默认关闭） |

机位（A/B/A2 三组日志一致）：

| 机位 | 相机 | 参数 |
|---|---|---|
| full（默认机位） | loc (500, 40, 148)，rot P=−6.370 Y=175.426，FOV 38 | 与主界面大厅默认相机一致 |
| half（半身） | 运行时 bounds 自动：center (5.135,119.702,119.643)，height 95.7064，frac 0.72，FOV 35，dist 374.74 | loc (374.455, 56.179, 119.643)，rot Y=170.241 |

## 唯一变量（Verified，B 组日志）

`-CBJQMainOutfitLeatherRoughness=0.38` 运行时覆盖（仅场景实例，不写回资产）：

- `ApplyLobbyMaterials()` 遍历 Body 网格材质，按名称含 `part01_inst` 匹配两个皮革槽，读 `Roughness` before=0.520 → `UMaterialInstanceDynamic::Create` → 只 `SetScalarParameterValue("Roughness", 0.38)` → `SetMaterial` → 回读 after=0.380；MID 存 `UPROPERTY` 防 GC；织物/武器/皮肤/Specular/Detail/灯光/相机均未动。
- 日志（full/half 各 2 行）：
  - `lookdev_outfit slot=girl001_part01_inst mi=MI_UpgradePBR_girl001_part01_inst param=Roughness before=0.520 after=0.380 runtime=mid applied=1`
  - `lookdev_outfit slot=girl001_part01_inst_2 mi=MI_UpgradePBR_girl001_part01_inst_2 param=Roughness before=0.520 after=0.380 runtime=mid applied=1`
  - 汇总：`arg=0.380 target=leather_param_roughness on=1 applied=2`；A/A2：`arg=0.000 ... on=0 applied=0`，无 MID 行。
- 不变量核对（`log_check.json`，`ok=true`）：full 与 half 各自 A/B/A2 的 `lookdev_light`×6、`lookdev_ppv`、`lookdev_scene`、`lookdev_space`、`lookdev_cam`、`lobby_mat`、`apply`、`state=enter`、`lookdev_shot`、`bg`、`bg_plane`、`CBJQ_CHARACTER_LIFE`、`CBJQ_HOUSE_ANIM`、`CBJQ_REALISM_PILOT` 逐行 SHA1 一致；唯一不同组为 `lookdev_outfit`。6 份日志 `Failed to compile`=0、`LogMaterial Error`=0、`Log\w+: Error:`=0。

## 客观结果

全图差异（MAE 0–255；A2 = 关闭开关后同条件重拍，作为噪声下限）：

| 机位 | A vs B MAE | A vs A2 MAE | A vs B PSNR | A vs B changed>4 | A vs B changed>20 |
|---|---|---|---|---|---|
| full | 0.3568 | 0.3372 | 50.00 dB | 0.197% | 0.005% |
| half | 0.3597 | 0.3887 | 50.08 dB | 0.202% | 0.003% |

- 强差异框（|gray|≥25）为空：A_vs_B 中 |gray|≥25 像素 full 47px / half 19px（A_vs_A2 噪声 9px / 104px），满足行/列≥8px 的框为 0～1 行 → 0.52→0.38 只产生弥散高光变化，被 TSR 噪声淹没。
- 改用噪声门控相干定位（24px 块均值 |B−A|≥0.6 且 |A2−A|<0.35，最大连通块 +16px pad）：
  - full：块框 `[792,432,864,528]` → 审图框 `[776,416,880,544]`（髋侧挂包/机械盒区域；峰值块 (816,456) 均值差 −2.047；另有弱块大腿带 (600,576)/(600,600) +0.65/+0.83）。
  - half：块框 `[1056,600,1128,744]` → 审图框 `[1040,584,1144,760]`（14 块，峰值块 (1104,696) 均值差 −2.719；无其他块）。
- 皮革 ROI 亮度：full Δ(B−A)=−0.523、Δ(A2−A)=+0.012，ROI MAE A_vs_B 1.046 / A_vs_A2 0.509；half Δ(B−A)=−0.820、Δ(A2−A)=−0.057，ROI MAE A_vs_B 1.175 / A_vs_A2 0.669。
- 织物控制区 ROI（避开皮革框，按网格图标定）：full `[625,405,715,465]` 浅紫外套下摆 Δ(B−A)=+0.032；half `[965,505,1035,615]` 深色外裙面板 Δ(B−A)=−0.064；无 >20 变化（最大 18/19），MAE 0.493/0.487，与 A/A2 噪声同量级。
- 运行：6/6 exit=0、attempts=1、无重试、单次 18.5–19.3 s；6 张 1920×1080 PNG。

## 主观评价（总控实际看图）

审图文件：`review_full_AB.jpg`、`review_half_AB.jpg`（A | B | B−A×4 + 皮革区/织物控制区 2× 放大）。

- **全身距离**：A/B 正常观看几乎无差别；差异面板接近全黑；角色、织物、武器、背景均无可感变化。
- **半身距离**：同样几乎无差别；B−A×4 面板仅角色轮廓附近极弱信号。
- **2× 皮革裁切（髋侧挂包）**：B 组挂包整体略暗、表面高光略收紧，A/B 差异需并排细看才能分辨；没有过亮、没有塑料感。
- **2× 织物控制区**：A/B 无可见差异（与数值一致）。
- **整体**：方向正确（粗糙度下降使皮革高光略收），但 0.38 这一档幅度太小，不足以形成明显的皮革 vs 织物材质对比。

## 判断（按 docs/LOOKDEV.md 判据）

- 皮革 vs 织物区分：B 有可测的弱正向变化，但**未达到可见区分** → **不保留为最终候选**（开关保持默认关闭）。
- 本轮有新证据（皮革槽作用于髋侧挂包区域、方向正确），允许同一单变量做一次更强值对照：`-CBJQMainOutfitLeatherRoughness=0.2`（Roughness 0.52→0.20，其余不变）。若仍无可见区分或出现过亮/塑料感，则停止皮革方向，转 Round 04「头发与眼睛」。
- 未测 / 局限：槽位 ↔ 具体部位映射仅由差异推断（Unknown）；只测 1 个角色/时装/场景；帧时未测；0.38 仅一档；DetailRoughStrength/Specular 未动。

## 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译 + 50 C++ 测试） | PASS | `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 50` 输出 `CPP build and automation checks succeeded.`，50/50 |
| 资源完整 | PASS | 6/6 PNG 1920×1080（A/B/A2 × full/half） |
| 正常退出 | PASS | 6/6 exit=0，attempts=1，无重试，18.5–19.3 s |
| 唯一变量 | PASS | 仅 B 组 `-CBJQMainOutfitLeatherRoughness=0.38`（两皮革槽 MID 仅 Roughness）；日志不变量 SHA1 三组一致 |
| 恢复默认 | PASS | A2 `on=0 applied=0`，无 MID；A vs A2 MAE 0.3372（full）/0.3887（half） |
| 织物控制区不变 | PASS | full +0.032、half −0.064，无 >20 变化 |
| 强差异框定位（|gray|≥25） | FAIL | 框为空（47px/19px 弥散像素），改用噪声门控块定位并在报告中说明 |
| 皮革可见区分 | FAIL（弱正向） | 仅髋侧挂包略暗/高光略收紧（ROI −0.52/−0.82），未达明显区分 → 不保留，追加 0.20 对照 |
| 换样本复查 | SKIP | 待强度确定后再做 |
| BLOCKED / Unknown | — | 槽位↔部位映射未确认；帧时未测；仅 1 个角色/时装/场景 |

## QUALITY.md 一行记录

2026-12-31 / e9ac194+本轮 / 1920×1080 原生 TSR 100% / 唯一变量：运行时两皮革槽 `MI_UpgradePBR_girl001_part01_inst`、`_part01_inst_2` Roughness 0.52→0.38（`-CBJQMainOutfitLeatherRoughness=0.38`） / A、B 原始图 `Evidence/quality/2026-12-31-round03b-leather/`（本地），对比图 `docs/screens/lookdev/round03b/` / 帧时未测 / 退出 6/6 exit=0 / 弱正向不保留，追加 0.20 单变量对照。

## 补充：Roughness 0.20 对照（Round 03b-2）

- 目的：0.38 为弱正向；用同一开关更强值 0.20 做单变量对照，其余条件与上表完全一致（同机位、同冻结姿势、同灯光/曝光/材质，仅 `-CBJQMainOutfitLeatherRoughness=0.2`）。
- 运行：6/6 exit=0、attempts=1、无重试、18.7–19.5 s；6 张 1920×1080 PNG。
- 唯一变量（Verified，B 组日志）：两皮革槽 `girl001_part01_inst` / `_inst_2` 的 `Roughness` before=0.520 → after=0.200，`runtime=mid applied=1`，汇总 `arg=0.200 target=leather_param_roughness on=1 applied=2`；A/A2 `arg=0.000 on=0 applied=0`，无 MID 行。15 组不变量 SHA1 三组一致，仅 `lookdev_outfit` 不同；`Failed to compile`=0、`LogMaterial Error`=0（`log_check_020.json`）。
- 全图差异（括号内为 0.38 对照值）：

| 机位 | A vs B MAE | A vs A2 MAE | B vs A2 MAE |
|---|---|---|---|
| full | 0.3542（0.3568） | 0.2986（0.3372） | 0.3576（0.3354） |
| half | 0.3602（0.3597） | 0.3882（0.3887） | 0.3612（0.3609） |

- 强差异框（|gray|≥25）：full/half 仍为空（70px / 185px 弥散像素，qualifying rows 0/3、cols 0）。
- 噪声门控块定位：full 主块 `[792,408,840,456]`（3 块，峰值块 (792,432) 均值差 +2.052），另有 4 块；审图框 `[776,392,856,472]`。half 主块 `[1032,600,1128,672]`（5 块，峰值块 (1080,600) +6.792），另有 2 块；审图框 `[1016,584,1144,688]`。
- 皮革 ROI：full Δluma B−A **+0.550**（0.38 为 −0.523）、Δ(A2−A) +0.101，ROI MAE A_vs_B **1.524**（0.38 为 1.046）vs 噪声 0.478；half Δluma B−A **+0.463**（0.38 为 −0.820）、Δ(A2−A) −0.061，ROI MAE A_vs_B **1.698**（0.38 为 1.175）vs 噪声 0.701；ROI changed>4 7.20% / 8.29%（0.38 为 3.19% / 3.59%）。相对 0.38 增强约 1.45–1.5×，亮度方向由变暗翻转为变亮（低粗糙度下高光更集中）。
- 织物控制区：full Δluma B−A +0.001（A2 +0.032）；half −0.116（A2 −0.111）；无 >20 变化，噪声内。
- 高光截断：皮革 ROI 内 luma≥245 占比 0%（A/B/A2 均 0%），无过曝。
- 主观评价（总控实际看图 `review_020_full_AB.jpg`、`review_020_half_AB.jpg`）：正常距离 A/B 仍几乎一样；2× 放大髋侧挂包 B 高光略亮、略收紧，无塑料感；织物控制区无变化；差异面板仅挂包处极弱信号。
- 判断：0.20 把可测信号增强到噪声约 3×，但正常距离仍看不出「皮革 vs 织物」的材质区分；皮革方向已连续两轮（0.38、0.20）无明确可见收益 → **停止皮革方向，不保留候选**（开关保持默认关闭，供后续复用）。转 Round 04「头发与眼睛」。

补充验收：

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（脚本参数化） | PASS | `make_lookdev_round03b_board.py` / `check_lookdev_round03b_logs.py` 新增 `--out-dir`、`--b-roughness`/`--roughness` 参数，默认 0.38 行为不变；未改 C++ |
| 资源完整 | PASS | 6/6 PNG 1920×1080 |
| 正常退出 | PASS | 6/6 exit=0，attempts=1，无重试，18.7–19.5 s |
| 唯一变量 | PASS | 仅 B 组 `-CBJQMainOutfitLeatherRoughness=0.2`（两皮革槽仅 Roughness 0.52→0.20）；日志不变量 SHA1 三组一致 |
| 恢复默认 | PASS | A2 `on=0 applied=0`，无 MID；A vs A2 MAE 0.2986（full）/0.3882（half） |
| 织物控制区不变 | PASS | full +0.001、half −0.116，噪声内 |
| 强差异框定位（|gray|≥25） | FAIL | 框仍为空，变化为弥散光泽，用噪声门控块定位 |
| 皮革可见区分 | FAIL（弱正向） | 正常距离无可见区分，仅 2× 局部高光略变 → 连续两轮无明确收益，停止皮革方向，不保留 |
| 换样本复查 | SKIP | 方向停止，不复查 |

补充 QUALITY.md 一行记录：

2026-12-31 / dd00e7d+本轮 / 1920×1080 原生 TSR 100% / 唯一变量：运行时两皮革槽 `MI_UpgradePBR_girl001_part01_inst`、`_part01_inst_2` Roughness 0.52→0.20（`-CBJQMainOutfitLeatherRoughness=0.2`） / A、B 原始图 `Evidence/quality/2026-12-31-round03b-leather-020/`（本地），对比图 `docs/screens/lookdev/round03b/` / 帧时未测 / 退出 6/6 exit=0 / 弱正向（ROI MAE 约 1.45×，正常距离无可见区分）→ 停止皮革方向，不保留。

## 文件

- 本目录：`report.md`、`review_full_AB.jpg`、`review_half_AB.jpg`、`metrics.json`、`log_check.json`、`review_020_full_AB.jpg`、`review_020_half_AB.jpg`、`metrics_020.json`、`log_check_020.json`
- 本地原始（不入 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round03b-leather\`、`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round03b-leather-020\`（A/B/A2 × full/half 的 PNG + `.log`、`shots_run.json`、`metrics.json`、`log_check.json`、`review_*_AB.jpg`）
- 脚本：`Pipeline/run_lookdev_round03b.ps1`、`Pipeline/make_lookdev_round03b_board.py`、`Pipeline/check_lookdev_round03b_logs.py`

## 安全 / 隐私

仅使用项目既有素材（角色与现有材质实例；MID 仅运行时生成，不落盘）；无新增外部素材；无密钥、token、密码或个人信息；未改地图/默认预设。
