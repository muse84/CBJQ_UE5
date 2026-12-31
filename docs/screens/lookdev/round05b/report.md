# Round 05b「皮肤」实验报告：Specular 0.46 → 0.62

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，代码基线 HEAD=`547f230`（Round 05 代码/脚本与本轮一并提交）。本轮只验证一个变量，结论：**方向一致的可测信号但幅度很小（皮肤 ROI 亮度 +0.25～+0.59/255），普通距离不可辨，暂不保留为候选；追加更强值 0.80 单变量对照（Round 05c）**。

## 1. 基线调查（复用 Round 05，Verified）

- 大厅 `girl001/skin01101` 默认 `SkinC/weak` 3 个皮肤槽：`girl001_face01_inst` → `MI_UpgradeFace_girl001_face01_inst`、`girl001_face01_inst_2` → `MI_UpgradeFace_girl001_face01_inst_2`、`girl001_body00_inst` → `MI_UpgradePBR_girl001_body00_inst`；父材质 `M_Char_Skin_CWeak`（`MSM_SUBSURFACE_PROFILE` / `SP_Char_Skin_CWeak`）。
- SkinD/weak 相对 SkinC/weak 只有 3 个标量差：`Specular` 0.46→0.62（3 槽）、`SubsurfaceStrength` 0.70→0.82（3 槽，Round 05 已证惰性）、`OilSpecBoost` 0.08→0.12（仅 body）。
- 选定本轮单变量：`Specular 0.460 → 0.620`（3 个皮肤槽，取 SkinD 已核实值）。

## 2. 固定条件与唯一变量

- 拍摄：1920×1080、TSR、`r.ScreenPercentage=100`、`-CBJQMainShotNoUI`、`-CBJQMainFreezePose=0.8`、`-CBJQCharacterFreezePose=0.8`、`-CBJQMainFaceClip=dlg_stand01`（睁眼）、`-CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001`、`-CBJQMainShotDelay=8`；其余实验开关均不传（默认关闭）。
- 场景（9 份日志 SHA1 一致）：6 盏 Movable 方向光（KeyWarm 4.4 / FillCool 1.9 / FillWarm 1.5 / RimCyan 4.2 / RimWarm 2.8 / Top 1.5）、0 SkyLight、PPV unbound（bloom 0.10/thr 0.75、vignette 0.30、exp_bias 0.25、min=max 1.0、sat 1.12、contrast 1.29、white_temp 6000、indirect 0.8）、`lobby_mat applied=3 source=SkinC/weak`、眼睛默认 `MI_girl001_eye01_V4_inst`。
- 唯一变量：运行时开关 `-CBJQMainSkinSpecular=<0..1>`（默认 0 关闭，不创建 MID、不改资产）；B 组传 `0.62`，3 个皮肤槽用 MID 只覆盖 `Specular`，日志回读 `before=0.460 after=0.620 runtime=mid applied=1` ×3，汇总 `arg=0.620 target=skin_param_specular on=1 applied=3`；A/A2 不传（`on=0 applied=0`，无 MID）。
- 机位（A/B/A2 日志一致）：

  | 机位 | 相机位置 | 旋转 | FOV | 说明 |
  |---|---|---|---:|---|
  | full | (500, 40, 148) | P=-6.370311 Y=175.426079 | 38 | 默认全身 |
  | half | (374.455, 56.179, 119.643) | Y=170.240619 | 35 | 自动取景 center(5.135,119.702,119.643) height 95.7064 frac 0.72 dist 374.74 |
  | face | (173.200, 91.093, 153.337) | Y=170.240619 | 35 | 自动取景 center(-0.025,120.888,153.337) height 29.9266 frac 0.48 dist 175.77，隐藏武器 |

## 3. 编译 / 运行 / 日志

- `Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`（50/50，buildOk=true）。
- 9 次运行（A/B/A2 × full/half/face）全部 `exit=0`、`attempts=1`、无重试、`shot=true`；单次 18.5–18.7s；1920×1080 PNG 2.43–2.50MB。
- 日志核对 `log_check.json` ok=true：灯光/PPV/场景/相机/faceclip/lobby_mat/角色/动画/冻结/眼睛试点等 16 组不变量 A/B/A2 SHA1 一致，唯一不同组 `lookdev_skin`；B 3 槽回读一致、无 `applied=0`；A/A2 off；Subsurface/hair/leather/weapon 全部 off；9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error`=0。

## 4. 客观结果

全图差异（MAE 0–255）：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 |
|---|---|---:|---:|---:|---:|
| full | A vs B | 0.3535 | 49.93 | 0.201% | 0.006% |
| full | A vs A2 | 0.3354 | 50.49 | 0.163% | 0.005% |
| half | A vs B | 0.1290 | 55.39 | 0.017% | 0.000% |
| half | A vs A2 | 0.1303 | 55.66 | 0.013% | 0.000% |
| face | A vs B | 0.3381 | 49.65 | 0.230% | 0.011% |
| face | A vs A2 | 0.3581 | 49.46 | 0.234% | 0.010% |

- 强差异框 `|gray|≥25`：三机位 A vs B、A vs A2、B vs A2 均无。
- 24px 噪声门控块（`|B−A|≥1.0` 且 `|A2−A|<0.5`）：full 0 块；half 5 块（主连通分量 `[816,1008,840,1080]`，峰值 +1.48，位于左大腿皮肤下部）；face 4 块（主连通分量 `[840,552,888,600]`，峰值 +2.59，位于左眼/刘海高对比边缘，非皮肤，属 TSR 边缘噪声）。
- ROI（框沿用 Round 05，`tmp/roi_check.jpg` 复核）：

| 预设 | ROI | 框 | luma A / B / A2 | Δluma B−A | Δluma A2−A | MAE A-B / A-A2 |
|---|---|---|---:|---:|---:|---|
| full | face_skin | [722,215,750,238] | 225.399 / 225.700 / 225.402 | **+0.301** | +0.003 | 0.885 / 0.725 |
| full | body_skin | [630,600,700,740] | 217.342 / 217.827 / 217.352 | **+0.485** | +0.010 | 1.065 / 0.742 |
| half | face_skin | [930,310,1005,338] | 186.216 / 186.463 / 186.217 | **+0.247** | +0.001 | 0.530 / 0.312 |
| half | body_skin | [800,900,875,1060] | 216.339 / 216.929 / 216.339 | **+0.590** | +0.000 | 0.980 / 0.491 |
| face | face_skin | [895,622,992,690] | 224.430 / 224.743 / 224.426 | **+0.313** | −0.004 | 0.857 / 0.836 |

- 服装控制区：full Δluma +0.088 / A2 −0.010；half +0.003 / −0.002；face +0.057 / +0.048（与 A2 同量级，无系统性变化）。
- 结论：5 个皮肤 ROI 亮度全部同向上升（+0.25～+0.59/255 ≈ 0.06–0.27%，为 A/A2 噪声 ±0.01 的 25–600 倍），但全图 MAE 与 A/A2 噪声同量级（0.94–1.05×），无成片强差异。

## 5. 主观评价（总控实看 `review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg` + `tmp/roi_check.jpg`）

- face 3× 脸部皮肤：A/B 肉眼几乎一致，B 脸颊/下巴既有高光带略亮，差值图仅极弱片状亮区；无新增高光点、无油光/塑料感/蜡像感/过锐/过曝。
- half 3× 脸部与大腿：A/B 几乎一致，B 略亮、肤色略润（+0.59/255，仍极微弱）；服装控制区 A/B 相同。
- full 全身距离完全不可辨；6× 脸部与 3× 大腿几乎一致，差值面板仅极弱轮廓细线。
- 无退化，但收益也非常微弱：普通距离看不出变化，仅 3× 皮肤裁切下略亮/略润。

## 6. 判断

`Specular 0.46→0.62` 在皮肤材质上有效、方向一致（略提亮/高光增强），幅度约为 Round 04 头发 Roughness 同量级；仅放大可见，不足以保留。按既定模式追加一次更强值单变量对照：`Specular 0.80`（Round 05c）；若仍不可见或出现油光/塑料感，则停止皮肤方向、不改默认，进入 Round 06「性能与增强」。

## 7. 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译+测试） | PASS | 50/50 |
| 资源完整 | PASS | 9/9 PNG+log、shots_run.json、metrics.json、log_check.json、审图 JPG×3 |
| 正常退出 | PASS | 9/9 exit=0，attempts=1，无重试 |
| 唯一变量 | PASS | 仅 lookdev_skin 组不同，3 槽回读 0.460→0.620 |
| 恢复默认（A2） | PASS | A2 无 MID，A/A2 同量级 |
| 参数生效回读 | PASS | 3 槽 applied=1，汇总 applied=3 |
| 可见改善（普通距离） | FAIL | 仅 3× 裁切略亮略润，full/half 不可辨 |
| 无退化（塑料/油光/过曝） | PASS | 未见 |
| 帧时间 | SKIP | 未测 |
| OilSpecBoost / SkinD 预设 | SKIP | 未测；本轮追加 Specular 0.80 对照 |

## 8. QUALITY 一行记录

`7477232（代码基线 547f230+本轮） | 1920×1080 TSR100 | Specular 0.46→0.62（-CBJQMainSkinSpecular=0.62，3 皮肤槽 MID） | A/B: Evidence/quality/2026-12-31-round05b-skin-specular/ | 帧时未测 | 9/9 exit=0 | 弱正向不可见，暂不保留，追加 0.80`

## 9. 文件

- 本报告：`docs/screens/lookdev/round05b/report.md`
- 审图：`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`
- 指标/日志：`metrics.json`、`log_check.json`
- 本机原始：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round05b-skin-specular\`（9×(png+log)、shots_run.json、metrics.json、log_check.json、review JPG×3、tmp/roi_check.jpg、report.md）

## 10. 安全 / 隐私

本目录与报告不含密钥、token、个人信息或未授权素材；仅使用项目自制/已有资产与运行时开关，未改资产默认值。
