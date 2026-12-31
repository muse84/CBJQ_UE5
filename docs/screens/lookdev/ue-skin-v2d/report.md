# Round UE-skin-v2d：毛孔贴图频率减半（PoreTiling/FinePoreTiling ×0.5）A/B/A2

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`ec8b163`（v2c：sRGB 修正永久保留 + WarmTint 候选）。代码/脚本/证据提交 `a35c54f`（本报告随后提交）。未改资产（5 张蒙版贴图保持永久 srgb=False）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2d\`。

## 1. 变量与推导

- 基线：sRGB 蒙版修正永久生效 + 默认 WarmTint (0.990,0.900,0.860)。
- 毛孔法线接线（`Evidence/quality/2026-12-31-ue-skin-v2/skin_graph_probe.json`）：`Normal = normalize(NormalTex + PoreStrength * PoreNormalTex(UV*PoreTiling) + FinePoreStrength * FinePoreNormalTex(UV*FinePoreTiling))`；PoreNormal/FinePore 源 512×512，`PoreStrength` face 1.2 / body 1.2，`FinePoreStrength` face 0.80 / body 0.75。
- 现状频率：face `PoreTiling=12`、`FinePoreTiling=14`；body `PoreTiling=14`、`FinePoreTiling=16`。1080p 大厅机位脸宽约 120 px（full）/190 px（face 机位），512 px 毛孔贴图 12–16 次/UV 平铺后三线性 mip 把毛孔法线平均趋平（叠加基础法线被加法归一化稀释、6 灯高调曝光、TSR 软化）。
- 本轮唯一变量：`PoreTiling` 与 `FinePoreTiling` 各乘 0.5（同一概念：毛孔 UV 频率减半）→ face 12→6 / 14→7；body 14→7 / 16→8（代码以运行时 before 值 ×0.5）。只改这两个标量，其他参数/贴图/开关不变。
- 预期：UV 频率减半让毛孔特征在屏幕上放大 2×，使 mip 后仍保留部分法线细节 → 1080p 脸部/身体高频指标可测增加、3× 脸部裁切可见毛孔。

## 2. 开关与实现

- 开关：`-CBJQMainSkinPoreTiling=<0..1>`（`BeginPlay` 解析，clamp [0,1]；0/缺省=关闭，不建 MID/不 SetMaterial）。B 组传 `1`。
- 实现：`CBJQMainMenuGameMode.h/.cpp` 新增 `OutfitSkinPoreTiling`、`UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> OutfitSkinPoreTilingMIDs`；`ApplyLobbyMaterials()` 末尾对 3 个皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`）按槽名建 MID，读 before `PoreTiling`/`FinePoreTiling` → `SetScalarParameterValue(..., before*0.5f)` → `SetMaterial` → 读 after；每槽 2 行日志 + 1 行汇总；MID 入数组防 GC。
- 日志实录：body `param=PoreTiling before=14.000 after=7.000`、`param=FinePoreTiling before=16.000 after=8.000`；face 两槽 `PoreTiling 12.000→6.000`、`FinePoreTiling 14.000→7.000`；汇总 `CBJQ_MAIN lookdev_skin arg=1.000 target=skin_poretiling on=1 applied=3 unit=girl001 outfit=skin01101`。A/A2 仅 `arg=0.000 ... on=0 applied=0`，无 MID 行。
- 旧开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint）全部 `on=0 applied=0`，本轮未传。

## 3. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true。

## 4. 拍摄（A/B/A2 × full/half/face，9 次全 exit=0，无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2d.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2d`、`-SkinPoreTiling 1`）。公共参数与 v2c 一致：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，`__COMPAT_LAYER=HIGHDPIAWARE`；仅 B 追加 `-CBJQMainSkinPoreTiling=1`；无其他实验开关。

| 运行 | exit | wall(s) | attempts | shot |
|---|---:|---:|---:|---|
| A_full / A_half / A_face | 0 / 0 / 0 | 19.1 / 19.3 / 19.8 | 1 / 1 / 1 | true |
| B_full / B_half / B_face | 0 / 0 / 0 | 19.4 / 18.8 / 18.8 | 1 / 1 / 1 | true |
| A2_full / A2_half / A2_face | 0 / 0 / 0 | 18.8 / 19.3 / 18.9 | 1 / 1 / 1 | true |

9 张 PNG 均 1920×1080（2,432,057–2,495,709 B）；总 wall 172.2 s；无 exit=3 崩溃/重试。

## 5. 日志核对（`log_check.json`，ok=true）

- 每 preset 内 A/B/A2 不变量组逐行一致、SHA1 相同：`lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`、`lookdev_faceclip`(1)、`lobby_mat`(1)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4, r.SSS.*)、`cmdline`/`upscaler`（剥离输出路径与 `-CBJQMainSkinPoreTiling=1` 后逐行一致）。
- 唯一不同组：`lookdev_skin`（A/A2 6 行汇总；B 6 行汇总 + 6 行 MID）。
- `skin_check` 全 True：B 动态解析 6 行 MID 的 before 与预期一致且 `after == before*0.5`；A/A2 新开关 off 且无 MID；旧开关全 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组命中；错误计数全 0。

## 6. 指标（`metrics.json`，0–255）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.3472 | 50.26 | 0.181% | 0.003% | null |
| full | A vs A2 | 0.3348 | 50.69 | 0.162% | 0.002% | null |
| half | A vs B | 0.3669 | 50.26 | 0.118% | 0.003% | null |
| half | A vs A2 | 0.3573 | 49.54 | 0.235% | 0.010% | null |
| face | A vs B | 0.2958 | 51.35 | 0.111% | 0.003% | null |
| face | A vs A2 | 0.1220 | 56.17 | 0.007% | 0.000% | null |

### 6.2 皮肤 ROI（局部对比度：grad_mean_abs / highpass_std）

| 预设 | ROI | A luma / grad / hp | B−A Δluma / Δgrad% / Δhp% | A2−A Δgrad% / Δhp% | MAE A-B / A-A2 |
|---|---|---|---:|---:|---:|
| full | face_skin | 225.739 / 3.8018 / 5.3832 | +0.110 / **−3.25% / −7.03%** | −1.98% / −4.37% | 0.792 / 0.684 |
| full | body_skin | 218.514 / 2.7332 / 4.6192 | −0.040 / +0.11% / −0.13% | −0.01% / +0.21% | 0.862 / 0.712 |
| half | face_skin | 187.129 / 10.4244 / 15.2651 | +0.062 / −0.07% / +0.36% | −0.73% / −1.90% | 1.092 / 1.010 |
| half | body_skin | 217.512 / 1.5230 / 1.8992 | −0.070 / +1.17% / +5.35% | −2.18% / −4.10% | 1.156 / 0.989 |
| face | face_skin | 225.008 / 3.7115 / 8.4634 | −0.029 / **+0.22% / +0.79%** | +0.05% / −0.08% | **0.732 / 0.377** |

- 脸部：face 机位 Δgrad +0.22%/Δhp +0.79%（A2 噪声 +0.05%/−0.08%）方向为正但幅度 <1%；full 脸部与噪声同量级且为负；half 脸部在噪声内。Δluma/std/p05/p95 变化 ≤0.27 luma，`luma≥250` 全 0%。
- 身体：full 与噪声同量级；half body Δhp +5.35% 略高于噪声（−4.10%）但 ROI MAE 1.156 vs 噪声 0.989（1.17×），3× 裁切无可见毛孔，判为 TSR 细噪波动。
- 服装控制区与噪声同量级。
- 24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5）：full **0 块**、half **0 块**、face 仅 **1 块** `[936,1056,960,1080]`（画面下缘，非脸部皮肤）；`structured_bbox_thr25` 三机位均 null。

## 7. 总控审图（已实际查看 review_face_AB.jpg、review_half_AB.jpg）

- 3× 脸部 A/B 完全一致：脸颊、鼻、嘴、下巴看不到毛孔或法线微起伏；B−A×4 面板仅均匀 TSR 细噪与刘海边缘极细线（max 15）。
- 3× 大腿 A/B 看不到毛孔/皮纹变化；2× 服装控制区无差异。
- 结论：**变量生效（6 行读回 12→6/14→7、14→7/16→8，applied=3）且只动皮肤，但 PoreTiling/FinePoreTiling 减半在 1080p 实景下无可测/可见的毛孔改善**；假设"频率减半即可见"被证伪（至少 ×0.5 这一步不够）。

## 8. 判断

- **不保留候选；毛孔贴图频率方向停止**：结合 1080p 脸宽 120–190px、512px 毛孔贴图在 6–7 次/UV 下仍处 mip 平均区，叠加基础法线被加法归一化稀释、6 灯过曝（face luma ≈225）与 TSR 软化；继续 ×0.25 预期收益更低，按"无可见收益即停"原则不再追加频率档。开关 `-CBJQMainSkinPoreTiling` 保留默认关闭（仅作工具）。
- 下一步方向：优先处理过曝/高调（PPV 曝光偏置 0.25，face luma ≈225 vs Blender v2 181.5）——运行时覆盖 PPV `AutoExposureBias` 单变量对照，预期恢复高光层次、让血色/明暗更可读；毛孔治本需母材质法线合成或更近机位/更高分辨率（待后续立项）。

## 9. 验收记录

| 项 | 结果 | 依据 |
|---|---|---|
| 开关/实现：默认关闭、只改 PoreTiling/FinePoreTiling、MID 防 GC、读回 before/after | PASS | B 6 行 before/after + 汇总 `arg=1.000 target=skin_poretiling on=1 applied=3`；A/A2 on=0 无 MID |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0 |
| 9 次拍摄 exit=0（无重试） | PASS | 9/9 exit=0、attempts=1、wall 18.8–19.8 s、总 172.2 s |
| 日志不变量一致、仅 lookdev_skin 不同、错误 0、旧开关全 off | PASS | `log_check.json` ok=true；`skin_check` 全 True；错误 0 |
| B 相对 A 皮肤 ROI 明确可测变化（毛孔可见） | **FAIL** | 门控块 full 0 / half 0 / face 1（非皮肤）；脸部 grad/hp ≤0.79%；ROI MAE ≈ 噪声；审图板无可见毛孔 |
| 无过曝/无服装污染 | PASS | 皮肤 ROI luma≥250 全 0%；服装控制区 MAE 与噪声同量级 |
| 资产 sRGB 修正保持永久 | PASS | 本轮未改资产 |
| 帧时 | SKIP | 本轮未测 |
| 其他角色/服装/关卡 | BLOCKED（未测） | 仅 L_Main / girl001 / skin01101 |

## 10. QUALITY 一行记录

UE-skin-v2d / 1920×1080（TSR 100%）/ 唯一变量：3 皮肤槽 `PoreTiling`/`FinePoreTiling` ×0.5（`-CBJQMainSkinPoreTiling=1`）/ A、B 证据：`Evidence/quality/2026-12-31-ue-skin-v2d/`、`docs/screens/lookdev/ue-skin-v2d/` / 9/9 exit=0（18.8–19.8s）/ 不保留：变量生效但 1080p 无可见毛孔改善（门控块 0/0/1 非皮肤），方向停止。

## 11. 文件

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`OutfitSkinPoreTiling`、`OutfitSkinPoreTilingMIDs`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinPoreTiling=`；`ApplyLobbyMaterials()` PoreTiling/FinePoreTiling ×0.5 MID 块与日志）。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2d.ps1`、`Pipeline/make_lookdev_ue_skin_v2d_board.py`、`Pipeline/check_lookdev_ue_skin_v2d_logs.py`。
- 证据（`Evidence/quality/2026-12-31-ue-skin-v2d/`）：9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`review_{full,half,face}_AB.jpg`、`report.md`。

## 12. 安全 / 隐私

- 未包含密钥、token、账号、本机用户名路径；素材均为项目内已有自制/用户提供资产；未新增外部素材。
