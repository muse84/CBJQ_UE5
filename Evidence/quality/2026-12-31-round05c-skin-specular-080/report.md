# Round 05c 皮肤 — Specular 0.80 单变量对照（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，HEAD=`4c310c2`（工作区干净；本轮只新增 05c 管线脚本与证据，未改 C++/docs/资产，未 commit/push）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round05c-skin-specular-080\`。

## 1. 变量与实现

- 复用现有开关 `-CBJQMainSkinSpecular=<0..1>`（Round 05b 已加入，默认关），**无需改 C++**；B 组传 `-CBJQMainSkinSpecular=0.8`。
- 变量：3 个大厅皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`；SkinC/weak MI `MI_UpgradeFace_girl001_face01_inst`、`MI_UpgradeFace_girl001_face01_inst_2`、`MI_UpgradePBR_girl001_body00_inst`，父 `M_Char_Skin_CWeak`）标量 `Specular`：0.460 → **0.800**（运行时 MID，只改 Specular）。
- 新增脚本（旧 05b 脚本未改，默认 0.62 行为不变）：
  - `Pipeline/run_lookdev_round05c.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-round05c-skin-specular-080`、`-SkinSpecular 0.8`）
  - `Pipeline/check_lookdev_round05c_logs.py`（默认 out-dir 05c、`--specular 0.8`）
  - `Pipeline/make_lookdev_round05c_board.py`（默认 out-dir 05c、`--b-specular 0.8`；新增全图与 ROI 的 `luma>=245 / >=250` 占比与 ROI `luma_max` 统计）

## 2. 拍摄（A/B/A2 × full/half/face，共 9 张，公共参数与 Round 05b 完全一致）

- 1920×1080、TSR 100、无 UI、freeze 0.8、girl001/skin01101/bg 001、FaceClip=dlg_stand01、ShotDelay 8、`__COMPAT_LAYER=HIGHDPIAWARE`；未传 FillScale / ContactShadow / OutfitWeaponMetallic / OutfitLeatherRoughness / OutfitHairRoughness / MainSkinSubsurface。
- `shots_run.json`：9 次全部 `exit=0`、`timedOut=false`、`attempts=1`、`retryNote=""`、`shot=true`；wall：A_full 18.6s、A_half 18.6s、A_face 18.8s、**B_full 29.3s**、B_half 18.6s、B_face 18.8s、A2_full 18.9s、A2_half 18.6s、A2_face 18.7s（除 B_full 外 18.6–18.9s；B_full 偏慢但 exit=0/shot=true，无重试）。
- 注：本轮未改 C++（二进制与 Round 05b 相同，上一轮 build/test 50/50 通过），未重复跑 build_and_test。

## 3. 日志核对（`log_check.json`，`Pipeline/check_lookdev_round05c_logs.py`，ok=true）

- 每个 preset 内 A/B/A2 全部不变量组（灯光 6、PPV 1、scene 1、space 1、cam full0/half2/face2、faceclip 1、lobby_mat 1、apply 1、state=enter 1、shot 1、bg 1、bg_plane 1、outfit 2、hair 1、character_life 1、house_anim 2、realism_pilot 1）逐行一致（SHA1 相同）；唯一不同组 `lookdev_skin`；`lobby_mat` SHA1 `b43be82776dc`，内容 `applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak`。
- B（full/half/face 同）：3 槽 `CBJQ_MAIN lookdev_skin slot=... mi=... param=Specular before=0.460 after=0.800 runtime=mid applied=1 unit=girl001 outfit=skin01101` + `arg=0.800 target=skin_param_specular on=1 applied=3`，无 `applied=0`。
- A/A2：`arg=0.000 target=skin_param_specular on=0 applied=0`，无 `param=Specular` 行；Subsurface 开关在 A/B/A2 均 off（无 `param=SubsurfaceStrength`）；hair/leather/weapon 均 off。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 4. 指标（`metrics.json`，完整输出 `board_stdout.txt`）

全图差异：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | 全图 luma≥245 a→b | 全图 luma≥250 a→b |
|---|---|---:|---:|---:|---:|---|---|
| full | A vs B | 0.3697 | 49.27 | 0.259% | 0.006% | 0.007%→0.008% | 0→0% |
| full | A vs A2 | 0.3421 | 50.74 | 0.122% | 0.003% | 0.007%→0.008% | 0→0% |
| full | B vs A2 | 0.2597 | 49.98 | 0.238% | 0.009% | 0.008%→0.008% | 0→0% |
| half | A vs B | 0.3794 | 49.25 | 0.241% | 0.005% | 0.018%→0.020% | 0→0.001% |
| half | A vs A2 | 0.3040 | 51.15 | 0.125% | 0.003% | 0.018%→0.019% | 0→0% |
| half | B vs A2 | 0.3812 | 49.29 | 0.239% | 0.004% | 0.020%→0.019% | 0.001%→0% |
| face | A vs B | 0.3558 | 49.16 | 0.263% | 0.009% | 0.018%→0.022% | 0.002%→0.005% |
| face | A vs A2 | 0.3594 | 49.95 | 0.195% | 0.004% | 0.018%→0.018% | 0.002%→0.002% |
| face | B vs A2 | 0.3523 | 49.86 | 0.222% | 0.005% | 0.022%→0.018% | 0.005%→0.002% |

- 强差异框 `|gray|≥25`：三机位 A vs B、A vs A2、B vs A2 均 **无**。
- 24px 噪声门控块（`|B−A|≥1.0` 且 `|A2−A|<0.5`）：
  - full：23 块，主连通分量 `[648,600,696,840]`（11 块），峰值 (648,720) 平均 +2.035 —— 位于左腿皮肤；
  - half：39 块，主连通分量 `[816,840,888,1080]`（19 块），峰值 (816,1032) 平均 +2.946 —— 位于左大腿皮肤；
  - face：6 块，主连通分量 `[840,552,888,600]`（3 块），峰值 (864,552) 平均 +5.247 —— 位于左眼上眼睑/眼窝皮肤褶皱（`tmp/face_block_864_552.jpg` 8× 实看：是眼睑皮肤褶皱变亮，非 Eye 槽材质；块内 A/B mean RGB (180.9,129.2,97.3)→(182.4,131.9,99.7)）。

ROI（框与 Round 05/05b 相同；机位姿势未变）：

| 预设 | ROI | luma A / B / A2 | Δluma B−A | Δluma A2−A | MAE A-B / A-A2 / B-A2 | max|gray| A-B | ROI luma≥245 A/B/A2 | ROI luma≥250 A/B/A2 | luma max A/B |
|---|---|---|---:|---:|---|---:|---|---|---|
| full | face_skin [722,215,750,238] | 225.384 / 225.967 / 225.349 | **+0.583** | −0.035 | 1.251 / 0.856 / 1.266 | 9 | 0 / 0 / 0% | 0 / 0 / 0% | 240 / 244 |
| full | body_skin [630,600,700,740] | 217.352 / 218.314 / 217.357 | **+0.962** | +0.005 | 1.628 / 0.893 / 1.626 | 26 | 0 / 0 / 0% | 0 / 0 / 0% | 239 / 239 |
| full | outfit_control [660,300,760,420] | 100.967 / 101.060 / 100.922 | +0.093 | −0.045 | 0.797 / 0.616 / 0.799 | 37 | 0.158 / 0.150 / 0.150% | 0 / 0 / 0% | 247 / 247 |
| half | face_skin [930,310,1005,338] | 186.210 / 186.681 / 186.210 | **+0.471** | 0.000 | 1.325 / 0.668 / 1.324 | 34 | 1.143 / 2.190 / 1.143% | 0.048 / 0.619 / 0.048% | 250 / 253 |
| half | body_skin [800,900,875,1060] | 216.336 / 217.565 / 216.352 | **+1.229** | +0.016 | 1.889 / 0.715 / 1.920 | 19 | 0 / 0 / 0% | 0 / 0 / 0% | 238 / 238 |
| half | outfit_control [840,500,1000,640] | 100.576 / 100.561 / 100.582 | −0.015 | +0.006 | 0.477 / 0.344 / 0.480 | 25 | 0.286 / 0.304 / 0.308% | 0 / 0 / 0% | 246 / 246 |
| face | face_skin [895,622,992,690] | 224.471 / 225.000 / 224.426 | **+0.529** | −0.045 | 1.263 / 0.919 / 1.148 | 18 | 1.759 / 2.638 / 1.743% | 0.424 / 1.273 / 0.485% | 252 / 255 |
| face | outfit_control [1040,760,1200,900] | 109.850 / 109.763 / 109.821 | −0.087 | −0.029 | 0.548 / 0.501 / 0.475 | 49 | 0.103 / 0.103 / 0.103% | 0 / 0 / 0% | 248 / 248 |

- 皮肤 ROI：5 个皮肤 ROI 的 Δluma 全部为正且方向一致：**+0.471 ~ +1.229 / 255**（≈ 0.18–0.48%），同 ROI A2−A ≤ ±0.045；ROI MAE A-B / A-A2 = 1.46×（full face）/ 1.82×（full body）/ 1.98×（half face）/ 2.64×（half body）/ 1.37×（face face），均高于噪声。
- 与 05b（Specular 0.62）对比：Δluma 约 **1.7–2.1 倍**（full face 0.301→0.583；full body 0.485→0.962；half face 0.247→0.471；half body 0.590→1.229；face face 0.313→0.529）；ROI MAE A-B 也约 1.3–1.9 倍（如 half body 0.980→1.889）。
- 服装控制区：三机位 Δluma 与 MAE 均无系统变化 → 差异只在皮肤槽。
- 过曝/油光风险（luma≥245 / ≥250）：全图占比仅微增（≥245：full 0.007→0.008%、half 0.018→0.020%、face 0.018→0.022%；≥250：half 0→0.001%、face 0.002→0.005%，full 0→0%），无成片过曝；但**脸部皮肤 ROI 高亮像素明显加倍**：half face_skin ≥245 1.143→2.190%（+1.05pp）、≥250 0.048→0.619%；face face_skin ≥245 1.759→2.638%（+0.88pp）、≥250 0.424→1.273%（+0.85pp），luma_max 250→253 / 252→255（下巴/鼻梁高光边缘开始触白）；大腿 ROI 无 ≥245 像素（max 238–239）。
- 结论：**Specular 0.80 产生一致的、约为 0.62 两倍的可测正向信号（皮肤略亮、高光略强），但绝对幅度仍小（≤1.23/255 ≈ 0.48%），全图 MAE 与 A/A2 噪声同量级（0.85–1.30×）**；脸部局部高光开始接近/触到白场（≥250 占比加倍，绝对值 ≤1.3%）。

## 5. 审图（`review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg`：A | B | B−A×4 + 3×/6× 放大）

- `review_face_AB.jpg`（3× 脸部皮肤）：**B 肉眼可见地略亮、脸颊/鼻梁/下巴高光更亮更润**（对比 05b 的几乎一致，0.80 下 3× 能看出）；`B−A×4` 面板在脸颊、鼻梁、下巴与上眼睑出现成片柔和亮斑（非仅边缘噪声）；**未出现明显油光/塑料感/蜡像感/过锐**，皮肤纹理仍在；下巴高光带边缘最亮处接近白场（与 ROI ≥250 加倍一致，局部轻微过曝风险）。2× 服装控制区 A/B 相同（差值仅边线细线）。
- `review_half_AB.jpg`：3× 脸部 B 略亮；3× 大腿 B 略亮、边缘更"润"（+1.23/255，仍较微弱，但差值面板沿腿缘有可见浅色带）；3× 服装控制区 A/B 相同（差值几乎全黑）。
- `review_full_AB.jpg`：全身距离仍不可辨（±0.6/255 级），仅 B−A×4 面板左腿有极弱亮带；6× 脸部 B 略亮。
- 综合：无退化、无塑料感/油光/蜡像感/过锐；3× 脸部可见"略亮略润"，普通距离收益仍弱；高光端开始触白（轻微过曝风险），是否可接受需总控审美判断。

## 6. 改动 / 新增文件

- 新增：`Pipeline/run_lookdev_round05c.ps1`、`Pipeline/check_lookdev_round05c_logs.py`、`Pipeline/make_lookdev_round05c_board.py`（05b 同名脚本未改）。
- 证据：`Evidence/quality/2026-12-31-round05c-skin-specular-080/`：9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`log_check_stdout.txt`、`board_stdout.txt`、`review_full_AB.jpg`(298KB)、`review_half_AB.jpg`(339KB)、`review_face_AB.jpg`(276KB)、`tmp/face_block_864_552.jpg`、本文件。
- 未改 C++、未改 `docs/`、未改资产、未覆盖旧证据目录、未 commit/push。

## 7. 异常 / 未测项 / 下一步建议

- 异常：B_full 单次耗时 29.3s（其余 18.6–18.9s），exit=0、shot=true、无重试；本轮未跑 build/test（无 C++ 改动）。
- 未测：`OilSpecBoost body 0.08→0.12`；`-CBJQPilotSkinD` 预设级 A/B；Specular >0.8 或 0.62–0.80 间取值；另一光线/另一角色复查；与其它开关叠加（Subsurface 已证惰性）。
- 建议（供总控决定）：0.80 是当前第一个 3× 裁切下肉眼可辨的皮肤变量，但普通距离仍不可辨且脸部高光开始触白；若按"普通距离看得出收益"标准，建议停止继续单加 Specular 数值，转 (a) `-CBJQPilotSkinD` 预设级 A/B 初筛看 Specular+OilSpecBoost 组合是否在 half/full 可见，或 (b) 换一盏主光/换角色复查 0.80 是否仍正向且无油光；若用户偏好在 3× 裁切展示候选，可保留 `-CBJQMainSkinSpecular=0.8` 为可选展示开关（默认关）。
