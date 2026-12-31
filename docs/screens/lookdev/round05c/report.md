# Round 05c 皮肤 — Specular 0.80 单变量对照（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，HEAD=`4c310c2`（本轮只新增 05c 管线脚本与证据，未改 C++/docs/资产）。证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round05c-skin-specular-080\`。

## 1. 唯一变量与实现

- 复用现有开关 `-CBJQMainSkinSpecular=<0..1>`（Round 05b 加入，默认关）；B 组传 `-CBJQMainSkinSpecular=0.8`，无需改 C++。
- 变量：3 个大厅皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`；SkinC/weak MI `MI_UpgradeFace_girl001_face01_inst`、`MI_UpgradeFace_girl001_face01_inst_2`、`MI_UpgradePBR_girl001_body00_inst`，父 `M_Char_Skin_CWeak`）标量 `Specular`：**0.460 → 0.800**（运行时 MID，只改 Specular；日志回读 `after=0.800 applied=3`）。
- 新增脚本（05b 脚本未改，默认 0.62 行为不变）：`Pipeline/run_lookdev_round05c.ps1`、`Pipeline/check_lookdev_round05c_logs.py`、`Pipeline/make_lookdev_round05c_board.py`（新增全图/ROI `luma≥245`、`≥250` 占比与 ROI `luma_max`）。

## 2. 固定拍摄条件

- 1920×1080、TSR 100、无 UI、freeze 0.8、`girl001` / `skin01101` / `bg 001`、`-CBJQMainFaceClip=dlg_stand01`（睁眼）、ShotDelay 8、`__COMPAT_LAYER=HIGHDPIAWARE`；未传 FillScale / ContactShadow / OutfitWeaponMetallic / OutfitLeatherRoughness / OutfitHairRoughness / MainSkinSubsurface。
- 机位与 Round 05/05b 完全一致（full / half / face 三机位，参数见 round04 报告相机表）。
- A = 默认（无开关）、B = `-CBJQMainSkinSpecular=0.8`、A2 = 默认（恢复对照）。

## 3. 运行与日志

- 9 次运行（A/B/A2 × full/half/face）：全部 `exit=0`、`shot=true`、`attempts=1`、无重试；耗时 A 18.6/18.6/18.8s、B **29.3**/18.6/18.8s、A2 18.9/18.6/18.7s（B_full 偏慢但正常退出）。本轮无 C++ 改动，未重跑 build/test（沿用 05b 的 50/50）。
- `log_check.json` ok=true：每机位内 A/B/A2 全部不变量组（灯光 6、PPV、scene、space、cam、faceclip、lobby_mat、apply、state=enter、shot、bg、bg_plane、outfit、hair、character_life、house_anim、realism_pilot）SHA1 一致；唯一不同组 `lookdev_skin`；`lobby_mat` 全为 `applied=3 ... source=SkinC/weak`。
- B：3 槽 `param=Specular before=0.460 after=0.800 runtime=mid applied=1` + `arg=0.800 target=skin_param_specular on=1 applied=3`；A/A2 `on=0 applied=0` 无 MID；其余实验开关全关；9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0。

## 4. 客观结果（`metrics.json`）

| 预设 | A vs B MAE / PSNR | A vs A2 MAE / PSNR | changed>4 (A-B) | changed>20 (A-B) | |gray|≥25 强差异框 |
|---|---|---|---|---|---|
| full | 0.3697 / 49.27 | 0.3421 / 50.74 | 0.259% | 0.006% | 无 |
| half | 0.3794 / 49.25 | 0.3040 / 51.15 | 0.241% | 0.005% | 无 |
| face | 0.3558 / 49.16 | 0.3594 / 49.95 | 0.263% | 0.009% | 无 |

24px 噪声门控块（`|B−A|≥1.0` 且 `|A2−A|<0.5`）：full 主块 `[648,600,696,840]` 峰 +2.035（左腿皮肤）；half 主块 `[816,840,888,1080]` 峰 +2.946（左大腿皮肤）；face 主块 `[840,552,888,600]` 峰 +5.247（左眼上眼睑皮肤褶皱，8× 实看为眼睑皮肤非 Eye 材质）。

皮肤 ROI（框同 Round 05/05b）：

| 预设 | ROI | Δluma B−A（0.62 → 0.80） | Δluma A2−A | ROI MAE A-B / A-A2 | luma≥250 A→B |
|---|---|---|---:|---|---|
| full | face_skin [722,215,750,238] | +0.583（0.301→） | −0.035 | 1.251 / 0.856 | 0→0% |
| full | body_skin [630,600,700,740] | +0.962（0.485→） | +0.005 | 1.628 / 0.893 | 0→0% |
| half | face_skin [930,310,1005,338] | +0.471（0.247→） | 0.000 | 1.325 / 0.668 | 0.048→0.619% |
| half | body_skin [800,900,875,1060] | +1.229（0.590→） | +0.016 | 1.889 / 0.715 | 0→0% |
| face | face_skin [895,622,992,690] | +0.529（0.313→） | −0.045 | 1.263 / 0.919 | 0.424→1.273% |

- 5 个皮肤 ROI Δluma 全部同向为正，幅度为 0.62 档的 **1.7–2.1 倍**（+0.47～+1.23/255 ≈ 0.18–0.48%），A2−A ≤ ±0.045；ROI MAE A-B 为 A-A2 的 1.37–2.64 倍。
- 服装控制区三机位 Δluma +0.09/−0.02/−0.09、无系统变化 → 差异只在皮肤槽。
- 过曝风险：全图 luma≥245 仅微增（0.007→0.008% / 0.018→0.020% / 0.018→0.022%）；但**脸部皮肤 ROI 高亮像素明显增加**：half ≥250 0.048→0.619%、face ≥250 0.424→1.273%，`luma_max` 250→253 / 252→255（下巴/鼻梁高光边缘开始触白）；大腿 ROI 无 ≥245 像素。

## 5. 总控审图（`review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg`，A | B | B−A×4 + 放大）

- **face 3×**：B 脸颊/鼻梁/下巴高光略亮、略润，差值面板在脸颊、鼻梁、下巴、上眼睑呈成片柔和亮斑（非边缘噪声）；无油光/塑料感/蜡像感/过锐，皮肤纹理仍在；下巴高光带边缘接近白场（与 ROI ≥250 翻倍一致，轻微过曝风险）。
- **half**：3× 脸部与大腿 B 略亮更润，服装控制区 A/B 相同（差值几乎全黑）。
- **full**：全身距离仍不可辨，仅差值面板左腿有极弱亮带。
- 综合：0.80 是皮肤方向首个 3× 裁切下肉眼可辨的变量，但**普通距离收益仍不可见**且脸部高光开始触白。

## 6. 判断

- Specular 0.62（Round 05b）与 0.80（Round 05c）连续两轮：普通距离（full/half）无可见收益，0.80 还带来脸部高光触白风险（≥250 占比翻倍）→ **停止皮肤 Specular 方向，不保留候选**；`-CBJQMainSkinSpecular` 保持默认关闭。
- 皮肤方向小结：SubsurfaceStrength 惰性（Round 05，含 0.01↔1.00 极端诊断）；Specular 0.62/0.80 弱正向不可见/触白（Round 05b/05c）→ 皮肤单标量调参方向关闭。未测：OilSpecBoost body 0.08→0.12、`-CBJQPilotSkinD` 预设级 A/B（记入 BACKLOG，非当前轮）。

## 7. 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译/测试） | PASS（沿用 05b 50/50） | 本轮无 C++ 改动 |
| 资源完整 | PASS | 9 PNG + 9 log + 脚本/指标齐全 |
| 正常退出 | PASS 9/9 | 全 exit=0，无重试 |
| 唯一变量 | PASS | 日志核对仅 lookdev_skin 不同；3 槽 Specular 0.460→0.800 回读一致 |
| 恢复默认（A2） | PASS | A2 on=0 applied=0，ROI A2−A ≤ ±0.045 |
| 普通距离可见收益 | FAIL | full/half 不可辨，3× 才略可见 |
| 无过曝风险 | FAIL（轻微） | 脸部 ROI ≥250 占比 0.42→1.27%，luma_max 252→255 |
| 帧时间 | SKIP | 未测（待 Round 06） |
| OilSpecBoost / SkinD 预设 | SKIP | 未测，记入 BACKLOG |

QUALITY 一行记录：`4c310c2 / 1920×1080 TSR100 / 皮肤 Specular 0.460→0.800（-CBJQMainSkinSpecular=0.8）/ A、B 证据 Evidence/quality/2026-12-31-round05c-skin-specular-080/ / 帧时未测 / exit 9/9=0 / 不保留：普通距离不可见且脸部高光触白`

## 8. 文件

- 本报告、`review_full_AB.jpg`（298,462 B）、`review_half_AB.jpg`（338,836 B）、`review_face_AB.jpg`（275,814 B）、`metrics.json`（36,240 B）、`log_check.json`（34,038 B）。
- 本地原始证据（不入 Git）：`Evidence/quality/2026-12-31-round05c-skin-specular-080/`（9×(png+log)、shots_run.json、metrics.json、log_check.json、review JPG、tmp/face_block_864_552.jpg、report.md）。
- 新增脚本：`Pipeline/run_lookdev_round05c.ps1`、`Pipeline/check_lookdev_round05c_logs.py`、`Pipeline/make_lookdev_round05c_board.py`。

## 9. 安全 / 隐私

- 本轮无密钥、token、账号信息；图片均为项目自制场景/角色截图；未引入外部素材。
