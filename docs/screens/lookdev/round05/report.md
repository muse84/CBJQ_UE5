# Round 05「皮肤」实验报告：SubsurfaceStrength 0.70 → 0.82

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`547f230`。本轮只验证一个变量，结论：**该标量在当前皮肤材质上惰性（无可测/可见效果），不保留，SubsurfaceStrength 方向排除**。

## 1. 基线调查（Verified，详见 `investigation.md`）

- 大厅 `girl001/skin01101` 默认 `SkinC/weak` 3 个皮肤槽：
  - `girl001_face01_inst` → `MI_UpgradeFace_girl001_face01_inst`
  - `girl001_face01_inst_2` → `MI_UpgradeFace_girl001_face01_inst_2`
  - `girl001_body00_inst` → `MI_UpgradePBR_girl001_body00_inst`
- 父材质 `M_Char_Skin_CWeak`：`MSM_SUBSURFACE_PROFILE`（真实 SSS，`SP_Char_Skin_CWeak`）/ `BLEND_OPAQUE`，非 Unlit；参数均为普通 MaterialInstance 标量/向量/贴图。
- SkinD/weak 与 SkinC/weak 同父、同贴图、同向量，仅 3 个有效标量不同：
  | 参数 | 槽 | SkinC weak | SkinD weak |
  |---|---|---:|---:|
  | Specular | 3 槽 | 0.46 | 0.62 |
  | SubsurfaceStrength | 3 槽 | 0.70 | 0.82 |
  | OilSpecBoost | 仅 body00 | 0.08 | 0.12 |
- 选定本轮单变量：`SubsurfaceStrength 0.700 → 0.820`（3 槽，SkinD 已核实值）。

## 2. 固定条件与唯一变量

- 拍摄：1920×1080、TSR、`r.ScreenPercentage=100`、`-CBJQMainShotNoUI`、`-CBJQMainFreezePose=0.8`、`-CBJQCharacterFreezePose=0.8`、`-CBJQMainFaceClip=dlg_stand01`（睁眼）、`-CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001`、`-CBJQMainShotDelay=8`；其余实验开关均不传（默认关闭）。
- 场景（9 份日志 SHA1 一致）：6 盏 Movable 方向光（KeyWarm 4.4 / FillCool 1.9 / FillWarm 1.5 / RimCyan 4.2 / RimWarm 2.8 / Top 1.5）、0 SkyLight、PPV unbound（bloom 0.10/thr 0.75、vignette 0.30、exp_bias 0.25、min=max 1.0、sat 1.12、contrast 1.29、white_temp 6000、indirect 0.8）、`lobby_mat applied=3 source=SkinC/weak`、眼睛默认 `MI_girl001_eye01_V4_inst`。
- 唯一变量：运行时开关 `-CBJQMainSkinSubsurface=<0..1>`（默认 0 关闭，不创建 MID、不改资产）；B 组传 `0.82`，3 个皮肤槽用 MID 只覆盖 `SubsurfaceStrength`，日志回读 `before=0.700 after=0.820 runtime=mid applied=1` ×3，汇总 `on=1 applied=3`；A/A2 不传（`on=0 applied=0`，无 MID）。
- 机位（A/B/A2 日志一致）：
  | 机位 | 相机位置 | 旋转 | FOV | 说明 |
  |---|---|---|---:|---|
  | full | (500, 40, 148) | P=-6.370311 Y=175.426079 | 38 | 默认全身 |
  | half | (374.455, 56.179, 119.643) | Y=170.240619 | 35 | 自动取景 center(5.135,119.702,119.643) height 95.7064 frac 0.72 dist 374.74 |
  | face | (173.200, 91.093, 153.337) | Y=170.240619 | 35 | 自动取景 center(-0.025,120.888,153.337) height 29.9266 frac 0.48 dist 175.77，隐藏武器 |

## 3. 编译 / 运行 / 日志

- `Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`（50/50，buildOk=true）。
- 9 次运行（A/B/A2 × full/half/face）全部 `exit=0`、`attempts=1`、无重试、`shot=true`；单次 18.5–19.5s；1920×1080 PNG 2.43–2.50MB。
- 诊断补拍 2 张（face 机位，同参数极端值）：`diag_face_sub0p01`（after=0.010）、`diag_face_sub1p00`（after=1.000），均 exit=0。
- 日志核对 `log_check.json` ok=true：灯光/PPV/场景/相机/faceclip/lobby_mat/角色/动画/冻结/眼睛试点等 16 组不变量 A/B/A2 SHA1 一致，唯一不同组 `lookdev_skin`；9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error`=0。

## 4. 客观结果

全图差异（A vs B 与同参数重跑 A vs A2 同量级）：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 |
|---|---|---:|---:|---:|---:|
| full | A vs B | 0.2914 | 51.67 | 0.092% | 0.002% |
| full | A vs A2 | 0.3376 | 50.12 | 0.195% | 0.007% |
| half | A vs B | 0.3653 | 49.23 | 0.272% | 0.009% |
| half | A vs A2 | 0.3346 | 50.48 | 0.167% | 0.004% |
| face | A vs B | 0.3288 | 50.21 | 0.196% | 0.006% |
| face | A vs A2 | 0.3391 | 50.27 | 0.195% | 0.003% |

- 强差异框 `|gray|≥25`：三机位均无；24px 噪声门控块：0 个。
- ROI（亮度/255，B−A 与 A2−A 同量级）：face 脸颊 `[895,622,992,690]` 224.443/224.436/224.436 → Δ −0.007 / −0.007，MAE A-B 0.709 vs A-A2 0.762；full 大腿 `[630,600,700,740]` Δ −0.001 / −0.052；half 大腿 `[800,900,875,1060]` Δ +0.055 / +0.002；服装控制区三机位噪声级。
- 极端值诊断：`0.01` vs `1.00` 全图 MAE 0.353、face 皮肤 ROI Δluma −0.001 —— 覆盖与回读生效（applied=3），但画面无任何变化。
- 未测：帧时间（未测）；Specular / OilSpecBoost / `-CBJQPilotSkinD` 预设（未测）；母材质节点图未导（根因 Unknown）。

## 5. 主观评价（总控实看 `review_full_AB.jpg` / `review_half_AB.jpg` / `review_face_AB.jpg`）

- face 3× 脸部皮肤裁切 A/B 完全一致：脸颊高光、下颌、嘴唇无任何色差/润度/透红变化；`B−A×4` 面板只有黑底 TSR 细噪点与发丝边缘极细虚线。
- full 6× 脸部与 3× 大腿、half 3× 脸部/大腿/服装控制区均无可辨差异。
- 无过亮、无塑料感、无蜡像感、无过度锐化；同时也没有可见改善。

## 6. 判断

`SubsurfaceStrength` 在 `M_Char_Skin_V2` / `M_Char_Skin_CWeak` 上可被 MID 覆盖并回读，但对当前渲染输出无作用（0.01 与 1.00 画面差 = 噪声）。**不保留 B，SubsurfaceStrength 不再作为调参方向**。SkinD 预设已记录的“略亮、润”更可能来自 `Specular 0.46→0.62`（Derived，未单独验证），下一步做该单变量。

## 7. 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译+测试） | PASS | 50/50 |
| 资源完整 | PASS | 9/9 PNG+log、2 诊断图 |
| 正常退出 | PASS | 9/9 exit=0，attempts=1 |
| 唯一变量 | PASS | 仅 lookdev_skin 组不同，回读 0.700→0.820 |
| 恢复默认（A2） | PASS | A2 无 MID，与 A 噪声级 |
| 参数生效回读 | PASS | 3 槽 applied=1，汇总 applied=3 |
| 可见改善 | FAIL | A/B 肉眼一致，指标与重跑噪声同量级 |
| 极端值诊断 | PASS | 0.01 vs 1.00 无差异，确认惰性 |
| 帧时间 | SKIP | 本轮未测 |
| Specular / OilSpecBoost / SkinD 预设 | SKIP | 下一轮单变量 |
| 母材质节点图根因 | BLOCKED | 未导节点图，原因 Unknown |

## 8. QUALITY 一行记录

`547f230 | 1920×1080 TSR100 | SubsurfaceStrength 0.70→0.82（-CBJQMainSkinSubsurface=0.82，3 皮肤槽 MID） | A/B: Evidence/quality/2026-12-31-round05-skin/ | 帧时未测 | 9/9 exit=0 | 保留 A（无效果，不保留 B）`

## 9. 文件

- 本报告：`docs/screens/lookdev/round05/report.md`
- 审图：`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`
- 指标/日志/调查：`metrics.json`、`log_check.json`、`investigation.md`
- 本机原始：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round05-skin\`（A/B/A2 × full/half/face PNG+log、诊断 2 张、shots_run.json、skin_probe.json 等）

## 10. 安全 / 隐私

本目录与报告不含密钥、token、个人信息或未授权素材；仅使用项目自制/已有资产与运行时开关，未改资产默认值、未改 docs 以外内容（报告目录除外）。
