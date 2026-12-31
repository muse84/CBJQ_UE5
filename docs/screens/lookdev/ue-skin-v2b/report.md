# Round UE-skin-v2b：皮肤 v2 补偿预设（`-CBJQMainSkinV2=1`）A/B/A2 对照

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`568a2b5`；本轮代码/脚本/证据提交 `959a75b`（未改资产；本轮未传 `-CBJQMainSkinRoughnessScale`）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2b\`。调查依据沿用 `Evidence/quality/2026-12-31-ue-skin-v2/investigation.md`（蒙版贴图 sRGB=True 误采样 + `SubsurfaceStrength` 接在 `MSM_SUBSURFACE_PROFILE` 忽略的 `SubsurfaceColor` 引脚 + 6 灯过曝/1080p 毛孔 mip）。

## 1. 补偿比例推导与常量（基于实测蒙版均值）

实测方法：读取 `Evidence/quality/2026-12-31-blender-skin-v2/textures/` 源 PNG（1024/512，与 UE 贴图同源）灰度均值 `raw`（8-bit/255，Blender v2 当作线性值使用）与按 sRGB EOTF 解码后的线性均值 `lin`；`ratio = lin / raw`，补偿 = 原值 / ratio = 原值 × (raw/lin)。

| 蒙版贴图 | raw mean（意图线性值） | sRGB 解码后 lin mean | ratio = lin/raw | 1/ratio | 原参数（face / body） | 补偿后 |
|---|---:|---:|---:|---:|---|---|
| `face_roughc_weak_r` | 0.7218 | 0.4845 | 0.6712 | 1.4899 | RoughnessScale 1.000（3 槽） | **1.490**（取 1.49；face 均值 0.4845×1.49=0.722≈0.7218） |
| `body_roughc_weak_r` | 0.6944 | 0.4420 | 0.6365 | 1.5712 | 同上（同一 3 槽预设共用 1.49） | 0.4420×1.49=0.659（≈0.694 的 95%） |
| `face_blood_r` | 0.2288 | 0.0684 | 0.2990 | 3.3440 | BloodStrength 0.160 | **0.535**（0.160/0.2990=0.5350） |
| `body_blood_r` | 0.6029 | 0.3384 | 0.5613 | 1.7816 | BloodStrength 0.140 | **0.249**（0.140/0.5613=0.2494） |
| `oilmask_r`（face/body 共用） | 0.1628 | 0.0633 | 0.3889 | 2.5713 | OilStrength face 0.200 / body 0.120 | **face 0.514**（0.200/0.3889=0.5143）/ **body 0.309**（0.120/0.3889=0.3086） |

- 常量写死在 `CBJQMainMenuGameMode.cpp` 的 v2 预设块：`V2RoughnessScale=1.49f`、`V2BloodFace=0.535f`、`V2BloodBody=0.249f`、`V2OilFace=0.514f`、`V2OilBody=0.309f`。
- **只改 3 类参数**（RoughnessScale / BloodStrength / OilStrength）；`OilSpecBoost` 保持原值（0.14 face / 0.08 body，非贴图权重），`Specular`、`SubsurfaceStrength`、其余标量与贴图不动。

## 2. 开关与实现

- 开关：`-CBJQMainSkinV2=<0..1>`（`BeginPlay` 解析，`FMath::Clamp(0,1)`；0/缺省=关闭，不建 MID、不 SetMaterial）。B 组传 `1`。A/A2 不传。
- 保留 `-CBJQMainSkinRoughnessScale=<0..4>`（上一轮开关，默认关闭，本轮未传）；9 份日志均为 `arg=0.000 target=skin_param_roughnessscale on=0 applied=0`，A/A2 无 `param=RoughnessScale` 行。
- 实现：`CBJQMainMenuGameMode.h/.cpp` 新增 `OutfitSkinV2`、`OutfitSkinV2MIDs`；`ApplyLobbyMaterials()` 末尾对 `BoardChar->GetMesh()` / `FaceMesh` 按皮肤槽规则（含 `face01_inst` 或 `body00_inst` 且不含 `shadow`）为 3 槽各建 1 个 MID，face/body 按槽名选对应常量（face01_inst / face01_inst_2 → face 常量；body00_inst → body 常量），依次读 before → `SetScalarParameterValue` ×3 → `SetMaterial` → 逐参数读 after，逐槽逐参数日志 + 1 行汇总；MID 存入数组防 GC。
- B 组日志实录（`B_face.log`，其余 8 份同；3 槽 × 3 参数 = 9 行 + 汇总）：
  - `CBJQ_MAIN lookdev_skin slot=girl001_body00_inst mi=MI_UpgradePBR_girl001_body00_inst param=RoughnessScale before=1.000 after=1.490 runtime=mid applied=1 unit=girl001 outfit=skin01101`
  - `... slot=girl001_body00_inst ... param=BloodStrength before=0.140 after=0.249 runtime=mid applied=1 ...`
  - `... slot=girl001_body00_inst ... param=OilStrength before=0.120 after=0.309 runtime=mid applied=1 ...`
  - `... slot=girl001_face01_inst_2 mi=MI_UpgradeFace_girl001_face01_inst_2 param=RoughnessScale before=1.000 after=1.490 ... / BloodStrength before=0.160 after=0.535 ... / OilStrength before=0.200 after=0.514 ...`
  - `... slot=girl001_face01_inst mi=MI_UpgradeFace_girl001_face01_inst param=RoughnessScale before=1.000 after=1.490 ... / BloodStrength before=0.160 after=0.535 ... / OilStrength before=0.200 after=0.514 ...`
  - 汇总：`CBJQ_MAIN lookdev_skin arg=1.000 target=skin_v2_comp on=1 applied=3 unit=girl001 outfit=skin01101`
  - 旧皮肤开关行：`arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0`、`arg=0.000 target=skin_param_specular on=0 applied=0`、`arg=0.000 target=skin_param_roughnessscale on=0 applied=0`。
- A/A2：仅 `arg=0.000 target=skin_v2_comp on=0 applied=0`，无 MID 行、无 `param=RoughnessScale/BloodStrength/OilStrength`。

## 3. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 2026-12-31T14:38:53 / finishedAt 14:39:20，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（`build_stdout.txt`）。

## 4. 实景拍摄（9 次，无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2b.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2b`、`-SkinV2 1`）。公共参数与上一轮完全相同：`uproject /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`；仅 B 追加 `-CBJQMainSkinV2=1`，无其他实验开关。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 18.8 | 1 | true | — |
| A_half | 0 | false | 18.8 | 1 | true | — |
| A_face | 0 | false | 18.6 | 1 | true | — |
| B_full | 0 | false | 18.7 | 1 | true | — |
| B_half | 0 | false | 18.6 | 1 | true | — |
| B_face | 0 | false | 18.7 | 1 | true | — |
| A2_full | 0 | false | 18.7 | 1 | true | — |
| A2_half | 0 | false | 18.6 | 1 | true | — |
| A2_face | 0 | false | 18.8 | 1 | true | — |

9 张 PNG 均 1920×1080（2,434,742–2,505,916 B）；总 wall 168.3 s；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines。

## 5. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2b_logs.py`，ok=true）

- 每 preset 内 A/B/A2 不变量组逐行一致、SHA1 相同：`lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4，r.SSS.*)、`cmdline`/`upscaler`（剥离输出路径与 `-CBJQMainSkinV2=1` 后逐行一致）。
- 唯一不同组：`lookdev_skin`（符合预期）；每 preset 4 行汇总（subsurfacestrength/specular/roughnessscale 关、skin_v2_comp B on）。
- `skin_check`（full/half/face 全 True，ok=True）：A/A2 新开关 off 且无三参数 MID 行；B_summary `arg=1.000 target=skin_v2_comp on=1 applied=3`；B_no_failure（10 行、无 applied=0）；B 3 槽 × 3 参数 before/after 全命中（face RoughnessScale 1.000→1.490、BloodStrength 0.160→0.535、OilStrength 0.200→0.514；body 1.000→1.490、0.140→0.249、0.120→0.309）；A/B/A2 旧皮肤开关（Subsurface/Specular/RoughnessScale）与 hair/leather/weapon 全 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组均命中。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 6. 指标（`metrics.json`，0–255）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.3594 | 48.83 | 0.317% | 0.007% | null |
| full | A vs A2 | 0.2893 | 51.95 | 0.078% | 0.001% | null |
| full | B vs A2 | 0.3713 | 48.43 | 0.342% | 0.010% | null |
| half | A vs B | 0.3859 | 48.03 | 0.427% | 0.005% | null |
| half | A vs A2 | 0.3588 | 50.44 | 0.157% | 0.002% | null |
| half | B vs A2 | 0.3251 | 49.06 | 0.310% | 0.002% | null |
| face | A vs B | 0.3573 | 49.55 | 0.271% | 0.006% | null |
| face | A vs A2 | 0.3390 | 50.20 | 0.194% | 0.003% | null |
| face | B vs A2 | 0.3476 | 49.69 | 0.265% | 0.005% | null |

### 6.2 皮肤 ROI 与服装控制区（含 luma≥250 占比、血色 R−G、高光 p95/p99/max）

| 预设 | ROI | 框 | A luma / std / p05 / p95 / p99 / ≥250% / R−G | B−A Δluma / Δstd / Δp05 / Δp95 / Δp99 / Δ≥250% / Δ(R−G) | A2−A Δluma | MAE A-B / A-A2 / B-A2 | ROI chg>4 A-B / max\|gray\| |
|---|---|---|---|---:|---|---|---|
| full | face_skin | [722,215,750,238] | 225.410 / 9.543 / 202 / 232 / 235 / 0% / 26.661 | +0.084 / +0.093 / −1 / 0 / −1 / 0 / +0.105 | −0.034 | 0.926 / 0.517 / 0.908 | 0.31% / 6 |
| full | body_skin | [630,600,700,740] | 217.353 / 21.915 / 177 / 236 / 238 / 0% / 32.142 | **+1.191 / −1.949 / +8 / −2 / 0 / 0 / −1.398** | −0.029 | **2.295 / 0.605 / 2.339** | 11.87% / 38 |
| full | outfit_control | [660,300,760,420] | 100.955 / 70.900 / 16 / 226 / 240 / 0% / 4.127 | +0.053 / −0.040 / 0 / 0 / 0 / 0 / +0.009 | −0.052 | 0.706 / 0.416 / 0.779 | 2.78% / 27 |
| half | face_skin | [930,310,1005,338] | 186.200 / 81.821 / 0 / 235 / 245 / 0.048% / 27.351 | +0.576 / −0.051 / 0 / +1 / −1 / −0.048 / −0.339 | +0.013 | 1.466 / 1.026 / 1.207 | 5.24% / 19 |
| half | body_skin | [800,900,875,1060] | 216.358 / 15.647 / 184 / 233 / 234 / 0% / 41.724 | **+1.171 / −2.230 / +6 / −1 / −1 / 0 / −1.255** | +0.003 | **2.633 / 1.034 / 2.505** | 13.31% / 25 |
| half | outfit_control | [840,500,1000,640] | 100.603 / 78.243 / 12 / 225 / 240 / 0% / 4.617 | +0.036 / −0.034 / 0 / 0 / 0 / 0 / +0.007 | +0.034 | 0.485 / 0.453 / 0.281 | 1.25% / 23 |
| face | face_skin | [895,622,992,690] | 224.434 / 33.700 / 207 / 236 / 247 / **0.455%** / 26.144 | **+0.203 / +0.103 / +1 / +1 / −2 / −0.455 / −0.061** | +0.013 | **1.174 / 0.764 / 1.092** | 1.77% / 37 |
| face | body_skin | — | 不可见（领口/手套遮住） | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.761 / 80.864 / 8 / 229 / 237 / 0% / 2.204 | +0.021 / −0.025 / 0 / 0 / 0 / 0 / +0.009 | +0.030 | 0.502 / 0.450 / 0.458 | 1.48% / 36 |

- 与上一轮 v2（仅 `RoughnessScale 1.5`）对比：身体/脸部指标几乎同值（full body MAE 2.295 vs 2.289、Δluma +1.191 vs +1.261、std −1.949 vs −1.962；half body 2.633 vs 2.742、+1.171 vs +1.360；face 机位脸部 MAE 1.174 vs 1.276、Δluma +0.203 vs +0.469、≥250 −0.455% vs −0.47%）→ 预设的观感变化依旧由 **RoughnessScale** 主导。
- **血色观察点（Δ(R−G)）**：face 机位脸部 Δ(R−G) = −0.061（A2−A 噪声 −0.022，B−A2 +0.038；相当于 0.2% 的色差），full face ROI +0.105 vs 噪声 +0.070，半身脸 −0.339 vs +0.034；身体 −1.398/−1.255（≈−1.3 点，偏向色温/亮度混合而非明显泛红）。即 BloodStrength 按实测 ratio 补偿后**没有带来可测量的红润提升**（提升 < 1/255 量级），肉眼不可辨。
- **油光/高光观察点**：face 机位 p95 236→237、p99 247→245、max −3、luma≥250 0.455%→0%（下巴触白消除，A2 仅 −0.031%）；full face p99 −1/Δmax −4；身体 p95 −1~−2（高光峰值略降）、p05 +6~+8（暗部抬亮）、std −2（更柔和的哑光漫反射）。未出现新增油亮/高光触白；OilStrength 补偿没有产生可见"湿润高光"（油膜解码后 p95 仅 0.37，×0.514 权重上限约 0.19，作用仍是局部降粗糙度，观感被 RoughnessScale 主导）。
- 服装控制区：B−A Δluma ≤0.053、MAE 与 A−A2 同量级（比 0.76–1.70），唯一大 max|gray| 26–36 来自边缘/发丝 TSR 噪声，三参数只落在皮肤槽。

### 6.3 24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5）

| 预设 | qualifying blocks | components | main bbox (px) | peak block xy | peak mean signed gray diff |
|---|---:|---:|---|---|---:|
| full | 23 | 4 | [672,600,696,840] | (672,624) | +3.887（大腿皮肤） |
| half | 52 | 3 | [792,768,1008,1080] | (864,888) | +5.663（大腿皮肤） |
| face | 8 | 2 | [1008,552,1080,672] | (1032,624) | +2.233（脸部右侧邻接皮肤/发缘区） |

`structured_bbox_thr25` 三机位 A-B 均 null；全图 changed>20 ≤0.010%。

## 7. 审图板目视（已实际查看 3 张 JPG）

- `review_face_AB.jpg`：A/B 3× 脸部观感几乎一致；B 下巴白色高光斑略收/略软（≥250 0.455%→0%）、肤色/唇色无可见变化（Δ(R−G) −0.061）；B−A×4 在脸颊/唇/下颌为低强度散点（max 37），无成片变化、无新增油光或过曝；2× 服装控制区无差异。
- `review_half_AB.jpg`：3× 大腿 B 更亮、暗侧更通透、高光更柔（Δluma +1.171、p05 +6、std −2.23），与 v2 单变量轮一致；3× 脸部仅微弱变化（B 略亮 +0.576、下巴高光略柔）；未见血色增强或油光；3× 服装控制区无差异。
- `review_full_AB.jpg`：6× 脸部 A/B 近同；3× 大腿 B−A×4 出现成片青绿色皮肤差异；全身 A/B 观感接近（克制）；服装控制区差值板仅噪声/边线。
- 综合：**预设生效、只作用于皮肤、方向正确（更哑光、下巴触白消除），但相比 v2 单变量无新增可见血色/油光**；距离 Blender v2 的"毛孔+血色+SSS+微湿"仍远。

## 8. 缺口 / Unknown

1. **BloodStrength 补偿无可见收益**：face 血蒙版解码后权重上限 ~0.205，即使 BloodStrength ×3.34 到 0.535，ps95 权重 ~0.11，混合后的色偏 <1/255 且被 6 灯高调照明冲淡；body Δ(R−G) 反而 −1.3（与亮度/粗糙度耦合）。若继续血色方向，需要同时改 `WarmTint`（当前 0.93,0.72,0.66）或直接修贴图 sRGB（资产），单纯加 BloodStrength 不划算。
2. **OilStrength 补偿无可见油光**：face 油膜均值 0.063、p95 0.371，×0.514 权重均值 0.032、p95 0.19；`lerp(0, rough, oil*strength)` 只局部降粗糙度，且没有 Blender v2 的 Coat 层（clearcoat）；需要材质图加 Coat 或资产修 sRGB 才可能出"唇部湿润"。
3. **脸部仍克制**：6 方向光合计 16.3 + PPV exp_bias 0.25 使 face ROI luma 224（Blender 181.5）；1080p 机位毛孔被 mip 抹平；SSS 由 SP 资产 mfp 1.6 驱动且不能 MID 调；这些非皮肤预设能修。
4. 根因治本：3 类蒙版贴图（RoughC_weak/Blood/OilMask）改 `sRGB=False`（或改母材质采样/补偿节点）属资产修改，本轮禁止、未测；若资产修正，本预设的 3 个补偿常量应撤回。
5. 本结论仅 L_Main / girl001 / skin01101 / 现有 PPV；对比 v2 单变量只能跨目录比较（同机位同参数），未在同一进程叠测两个开关（按要求未同时启用）。

## 9. 改动 / 产出文件

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`OutfitSkinV2`、`OutfitSkinV2MIDs`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinV2=`；`ApplyLobbyMaterials()` v2 补偿预设块 + 日志）。保留上一轮 `-CBJQMainSkinRoughnessScale` 开关默认关闭。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2b.ps1`、`Pipeline/make_lookdev_ue_skin_v2b_board.py`、`Pipeline/check_lookdev_ue_skin_v2b_logs.py`（沿用 v2 的 `run/make/check` 并改名）。
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2b/`：
  - `report.md`、`DONE.flag`
  - 9×(png+log)：`A_{full,half,face}`、`B_{full,half,face}`、`A2_{full,half,face}`
  - `shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`
  - `metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`
  - `review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`
- 未改 docs/、未改 UE 资产、未 commit/push。

## 10. 验收记录

| 项 | 结果 | 依据 |
|---|---|---|
| 补偿比例推导 + 常量依据 | PASS | §1；实测 PNG 均值 raw/lin/ratio；日志 after 值一致 |
| 新开关默认关闭 · 只 3 类参数 · 旧开关关闭 | PASS | `-CBJQMainSkinV2` clamp[0,1]；9 行读回 + 汇总；A/A2 无 MID；log_check 旧开关全 off |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0 |
| 9 次实景 exit=0 | PASS | 9/9 exit=0、attempts=1、无 timeout、wall 18.6–18.8s |
| A/B/A2 日志不变量一致、唯一不同组 | PASS | `log_check.json` ok=true；唯一 `lookdev_skin`；错误计数全 0 |
| 9 张 1920×1080 PNG + metrics.json + log_check.json + 3 review JPG | PASS | §6/§9 |
| 视觉：比 v2 新增血色/油光 | FAIL（无可见收益） | face Δ(R−G) −0.061、无新增湿润高光；身体/脸部改善仍由 RoughnessScale 主导（与 v2 同量级） |
| 视觉：整体去塑料/下巴触白 | PASS（与 v2 同级） | 身体 p05 +6~+8/std −2；face ≥250 0.455%→0%；审图板已看 |
| 治本 sRGB 资产修复 / SSS / 曝光 / 毛孔 | SKIP / 资产改动 | 见 §8 |

## 11. 总控审图与判定（2026-12-31，已实际查看 3 张 review JPG）

- 3× 脸部 A/B 几乎一致（B 下巴触白消除，Δ(R−G) −0.061 不可辨、无新增油光）；3× 大腿与 v2 单变量同量级（略亮/哑光）；全身与服装控制区无差。
- 判定：**BloodStrength/OilStrength 按 sRGB 比例补偿无可见收益，两轮（v2、v2b）正常距离均无明确改善 → UE 皮肤运行时标量微调方向停止，不保留候选**；根因已查清（3 张蒙版贴图 sRGB=True 误采样 + SubsurfaceStrength 接在 SubsurfaceProfile 不读的引脚 + 6 灯高调曝光 + 1080p 毛孔 mip）。治本需资产级修正（蒙版贴图 sRGB=False 或改母材质/SP）或灯光/PPV 重平衡，属资产/美术决策，交用户决定。
