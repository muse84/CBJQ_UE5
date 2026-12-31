# Round 05b 皮肤 — 单变量 Specular 0.46→0.62（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`547f230`（本轮改动未 commit）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round05b-skin-specular\`。

> 环境异常记录（如实）：任务单称 Round 05 已提交推送且工作区应干净，但本会话所在工作树实测 `git rev-parse --short HEAD` = `547f230`（"Round04-2 ..."）、`git status` 显示 Round 05 的 `CBJQMainMenuGameMode.h/.cpp` 修改与 4 个 round05 管线脚本仍未提交（untracked）。本轮直接在其上继续，未 revert、未 commit/push。

## 1. 变量与实现

**选定变量**（Round 05 调查结论：SubsurfaceStrength 惰性；SkinD 相对 SkinC 的 3 槽主差异之一）：3 个大厅皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`；SkinC/weak MI：`MI_UpgradeFace_girl001_face01_inst`、`MI_UpgradeFace_girl001_face01_inst_2`、`MI_UpgradePBR_girl001_body00_inst`，父 `M_Char_Skin_CWeak`）的标量 **`Specular`：0.460 → 0.620**（运行时 MID，不改资产/默认预设）。

- 开关：`-CBJQMainSkinSpecular=<0..1>`；缺省或 `0` = 关闭（不创建 MID、不调用 `SetMaterial`）；解析后 clamp 到 [0,1]。B 组传 `0.62`。
- 实现：`CBJQMainMenuGameMode.h/.cpp`
  - `.h`：Round 05b 注释；`OutfitSkinSpecular`、`UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinSpecularMIDs`。
  - `.cpp` `BeginPlay`：`FParse::Value(..., TEXT("CBJQMainSkinSpecular="), OutfitSkinSpecular)` + clamp；Round 05 的 `CBJQMainSkinSubsurface` 解析保留。
  - `.cpp` `ApplyLobbyMaterials()` 末尾（皮肤 SkinC/weak 绑定与 Round 05 subsurface 块之后）：遍历 `BoardChar->GetMesh()` 与 `BoardChar->FaceMesh` 的材质，按与皮肤替换相同的槽名规则（含 `face01_inst` 或 `body00_inst` 且不含 `shadow`）匹配；`GetScalarParameterValue(FHashedMaterialParameterInfo("Specular"))` 读 before；`UMaterialInstanceDynamic::Create` → `SetScalarParameterValue("Specular", v)` → `SetMaterial(i, MID)` → 回读 after；MID 存入 `OutfitSkinSpecularMIDs` 防 GC；只改 `Specular`，不动其它参数。
- 日志：
  - B：`CBJQ_MAIN lookdev_skin slot=<slot> mi=<MI> param=Specular before=0.460 after=0.620 runtime=mid applied=1 unit=girl001 outfit=skin01101` ×3 + `CBJQ_MAIN lookdev_skin arg=0.620 target=skin_param_specular on=1 applied=3 unit=girl001 outfit=skin01101`。
  - A/A2：`CBJQ_MAIN lookdev_skin arg=0.000 target=skin_param_specular on=0 applied=0 unit=girl001 outfit=skin01101`（无 `param=Specular` 行）；旧 Subsurface 开关日志 `arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0` 仍在（默认关，本轮不传）。

## 2. 编译 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → 输出 `CPP build and automation checks succeeded.`；`Evidence/cpp_tests_summary.json`：buildOk=true、buildExitCode=0、passedMatches=**50**、failedMatches=0、ok=true（startedAt 12:05:13 / finishedAt 12:05:41）。

## 3. 拍摄（A/B/A2 × full/half/face，共 9 张，参数与 Round 05 完全一致）

- 脚本 `Pipeline/run_lookdev_round05b.ps1`；公共参数同 Round 05（1920×1080 TSR 100、无 UI、freeze 0.8、FaceClip=dlg_stand01、`__COMPAT_LAYER=HIGHDPIAWARE`）；**未传** FillScale / ContactShadow / OutfitWeaponMetallic / OutfitLeatherRoughness / OutfitHairRoughness / MainSkinSubsurface。
- `shots_run.json`：9 次全部 `exit=0`、`timedOut=false`、`attempts=1`、`retryNote=""`、`shot=true`；单次 wall：A_full 18.7s、A_half 18.6s、A_face 18.5s、B_full 18.5s、B_half 18.6s、B_face 18.7s、A2_full 18.7s、A2_half 18.6s、A2_face 18.6s（范围 18.5–18.7s）。

## 4. 日志核对（`log_check.json`，`Pipeline/check_lookdev_round05b_logs.py`，ok=true）

- 每个 preset 内 A/B/A2 的全部不变量组（灯光 6、PPV 1、scene 1、space 1、cam full0/half2/face2、faceclip 1、lobby_mat 1、apply 1、state=enter 1、shot 1、bg 1、bg_plane 1、outfit 2、hair 1、character_life 1、house_anim 2、realism_pilot 1）逐行一致（SHA1 相同）；唯一不同组 `lookdev_skin`（符合预期）；`lobby_mat` SHA1 `b43be82776dc` 三组相同、内容 `applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak`。
- 皮肤开关检查（full/half/face 全部 True）：A/A2 specular off 且无 `param=Specular` 行；B 3 槽 `before=0.460 after=0.620 runtime=mid applied=1` 全命中；B 汇总 `arg=0.620 target=skin_param_specular on=1 applied=3`；B 无 `applied=0`；A/B/A2 的 subsurface（`arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0`，无 `param=SubsurfaceStrength`）、hair、leather、weapon 全部 off。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 5. 指标与 ROI（`metrics.json`，完整输出 `board_stdout.txt`）

全图差异（MAE 0–255）：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 |
|---|---|---:|---:|---:|---:|
| full | A vs B | 0.3535 | 49.93 | 0.201% | 0.006% |
| full | A vs A2 | 0.3354 | 50.49 | 0.163% | 0.005% |
| full | B vs A2 | 0.3308 | 50.73 | 0.157% | 0.002% |
| half | A vs B | 0.1290 | 55.39 | 0.017% | 0.000% |
| half | A vs A2 | 0.1303 | 55.66 | 0.013% | 0.000% |
| half | B vs A2 | 0.1411 | 54.97 | 0.018% | 0.000% |
| face | A vs B | 0.3381 | 49.65 | 0.230% | 0.011% |
| face | A vs A2 | 0.3581 | 49.46 | 0.234% | 0.010% |
| face | B vs A2 | 0.3310 | 50.63 | 0.165% | 0.003% |

- 强差异框 `|gray|≥25`：三机位 A vs B、A vs A2、B vs A2 均 **无**。
- 24px 噪声门控块（`|B−A|≥1.0` 且 `|A2−A|<0.5`）：full 0 块；half 5 块（主连通分量 `[816,1008,840,1080]`，峰值块 (816,1032) 平均 +1.476，位于左大腿皮肤下部）；face 4 块（主连通分量 `[840,552,888,600]`，峰值 (864,552) +2.589，位于左眼/刘海交界高对比边缘，非皮肤区，属 TSR 边缘噪声）。
- ROI 框沿用 Round 05（`tmp/roi_check.jpg` 复核：框在新 A 图上仍为纯脸皮/纯大腿/服装控制区，机位姿势未变）：

| 预设 | ROI | 框 | luma A / B / A2 | Δluma B−A | Δluma A2−A | MAE A-B / A-A2 / B-A2 | max|gray| A-B |
|---|---|---|---|---:|---:|---|---:|
| full | face_skin | [722,215,750,238] | 225.399 / 225.700 / 225.402 | **+0.301** | +0.003 | 0.885 / 0.725 / 0.829 | 6 |
| full | body_skin | [630,600,700,740] | 217.342 / 217.827 / 217.352 | **+0.485** | +0.010 | 1.065 / 0.742 / 0.990 | 15 |
| full | outfit_control | [660,300,760,420] | 100.907 / 100.995 / 100.897 | +0.088 | −0.010 | 0.732 / 0.646 / 0.621 | 30 |
| half | face_skin | [930,310,1005,338] | 186.216 / 186.463 / 186.217 | **+0.247** | +0.001 | 0.530 / 0.312 / 0.551 | 6 |
| half | body_skin | [800,900,875,1060] | 216.339 / 216.929 / 216.339 | **+0.590** | +0.000 | 0.980 / 0.491 / 0.971 | 9 |
| half | outfit_control | [840,500,1000,640] | 100.576 / 100.579 / 100.574 | +0.003 | −0.002 | 0.035 / 0.057 / 0.057 | 5 |
| face | face_skin | [895,622,992,690] | 224.430 / 224.743 / 224.426 | **+0.313** | −0.004 | 0.857 / 0.836 / 0.870 | 27 |
| face | body_skin | —（face 机位无可见裸露身体皮肤） | — | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.770 / 109.827 / 109.818 | +0.057 | +0.048 | 0.451 / 0.503 / 0.405 | 35 |

- 皮肤 ROI：5 个皮肤 ROI 的 Δluma **全部为正且方向一致**：+0.247 ~ +0.590 / 255（约为同 ROI A/A2 噪声 ±0.01 的 25–600 倍）；ROI MAE A-B 高于 A-A2 的有 full face（1.22×）、full body（1.44×）、half face（1.70×）、half body（2.00×），face 的 face_skin 的 ROI MAE 与噪声接近（1.03×，但 Δluma +0.313 vs A2 −0.004 仍显著）；`max|gray|` 6–27 表明无成片强差异。
- 服装控制区：Δluma 与 MAE 均无系统性变化（half 几乎为 0；full/face 与 A2 同量级）→ 差异确实只在皮肤槽。
- 结论：**Specular 0.46→0.62 产生了方向一致的可测信号（皮肤略变亮/高光增强，+0.25~+0.59/255 ≈ 0.06–0.27%），但绝对幅度小、全图 MAE 与 A/A2 噪声同量级（0.94–1.05×）** —— 与 Round 04 头发 Roughness 的"可测但微弱"量级相近。

## 6. 审图（`review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg`：A | B | B−A×4 + 3×/6× 放大）

- `review_face_AB.jpg`（最清晰，3× 脸部皮肤）：A/B 肉眼几乎一致；B 脸颊/下巴的既有高光带与下巴高光略亮（差值图可见极弱片状亮区），无新增高光点、无油光/塑料感、无蜡像感、无过锐、无过曝（ROI 亮度 224–225/255 几乎不变）。2× 服装控制区 A/B 相同，差值为边线细线噪声。
- `review_half_AB.jpg`：3× 脸部皮肤 A/B 几乎一致（B 略亮）；3× 大腿皮肤 B 略亮、肤色略更"润"（+0.59/255，仍属极微弱）；差值面板为极弱细点/边缘线与大腿处极弱梯度；3× 服装控制区 A/B 相同（差值几乎全黑）。
- `review_full_AB.jpg`：全身距离完全不可辨；6× 脸部与 3× 大腿 A/B 几乎一致；差值面板仅轮廓边缘极弱细线与皮肤区极弱噪声。
- 综合：无退化（无塑料感/油光/蜡像感/过锐/过亮），但**收益也非常微弱**——普通距离（full/half 全图）看不出变化，仅 3× 皮肤裁切下可感到 B 略亮/略润；仅在放大可见的改善，按 QUALITY 速查只能留作展示选项。

## 7. 改动 / 新增文件

- 修改：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（Round 05b 注释、`OutfitSkinSpecular`、`OutfitSkinSpecularMIDs`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinSpecular=`；`ApplyLobbyMaterials` 末尾皮肤 3 槽 Specular MID 覆盖 + `CBJQ_MAIN lookdev_skin ... param=Specular` 日志）。注：这两个文件里同时包含上一轮（Round 05）未提交的 Subsurface 改动。
- 新增：`Pipeline/run_lookdev_round05b.ps1`、`Pipeline/make_lookdev_round05b_board.py`、`Pipeline/check_lookdev_round05b_logs.py`。
- 证据：`Evidence/quality/2026-12-31-round05b-skin-specular/`：9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`log_check_stdout.txt`、`board_stdout.txt`、`review_full_AB.jpg`(296KB)、`review_half_AB.jpg`(314KB)、`review_face_AB.jpg`(272KB)、`tmp/roi_check.jpg`、本文件。
- 未改 `docs/`、未改资产、未覆盖旧证据目录、未 git commit/push。

## 8. 异常 / 未测项 / 下一步建议

- 异常：本工作树 HEAD 仍为 `547f230`、工作区不干净（见开头环境异常记录）；本轮无编译/拍摄异常（9/9 exit=0、无重试）。
- 未测：`OilSpecBoost body 0.08→0.12`；`-CBJQPilotSkinD` 预设级 A/B；Specular 更强值（如 0.80）；其他灯光/角色复查；`Specular` 与 `SubsurfaceStrength` 0.82 组合（已验证后者惰性，无意义）。
- 下一步建议（供总控决定）：
  1. 若目标"普通距离看得出收益"：Specular 0.46→0.62 仅放大可见，力度不足；可考虑 `-CBJQPilotSkinD` 预设级 A/B 初筛（SkinC weak vs SkinD weak：Specular+OilSpecBoost 叠加）或 Specular 单变量更强试验值（如 0.8，注意油光/塑料感风险）再评。
  2. `OilSpecBoost body 0.08→0.12` 仅 body 单槽、幅度 +0.04，预期比 Specular 更弱，优先级低于上一条。
  3. 也可按 QUALITY"在另一光线/角色复查"：换一盏主光或换 girl007/girl002 皮肤槽复查 Specular 0.62 是否仍为一致微正向；若无更可见收益，按"仅放大可见"归为展示选项、不改默认。
