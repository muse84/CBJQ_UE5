# Round 07-2 环境光强度 4 — 追加对照（L_Main / girl001 / skin01101）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，HEAD=`d6bf364`（C++ 工作区为 Round07 修改，本轮未再改代码/未重建）。证据目录：`Evidence\quality\2026-12-31-round07-envlight-4x\`。

## 1. 条件与唯一变量

- 唯一变量：`-CBJQMainEnvLight=4`（复用 Round07 开关，clamp 上限 4；A/A2 不传）。其余条件、脚本、二进制与 Round07 完全相同（未改 C++、未重新构建；Round07 那次的 50/50 测试结果继续适用）。
- 复用脚本+参数（默认值保持 Round07 intensity=1 与 round07 目录不变）：`run_lookdev_round07.ps1 -OutDir ... -EnvIntensity 4`、`make_lookdev_round07_board.py --out-dir ... --b-env 4`、`check_lookdev_round07_logs.py --out-dir ... --env 4`。
- 公共参数：与 Round07 相同（`L_Main -game -windowed -ResX=1920 -ResY=1080 ... -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<full|half|face>`，`__COMPAT_LAYER=HIGHDPIAWARE`，无其他实验开关）。

## 2. 九次运行（`shots_run.json`）

| 运行 | exit | timeout | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 18.9 | 1 | true | "" |
| A_half | 0 | false | 18.6 | 1 | true | "" |
| A_face | 0 | false | 18.8 | 1 | true | "" |
| B_full | 0 | false | 18.6 | 1 | true | "" |
| B_half | 0 | false | 18.7 | 1 | true | "" |
| B_face | 0 | false | 18.7 | 1 | true | "" |
| A2_full | 0 | false | 19.5 | 1 | true | "" |
| A2_half | 0 | false | 18.9 | 1 | true | "" |
| A2_face | 0 | false | 18.6 | 1 | true | "" |

9/9 exit=0、shot=true、attempts=1（无 exit=3 重试），wall 18.6–19.5s。

## 3. 日志核对（`log_check.json` / `log_check_stdout.txt`，`ok=true`）

- 不变量组逐行一致（A=B=A2 SHA1 相同）：lookdev_light×6、lookdev_ppv×1、lookdev_scene（屏蔽 sky_lights/viewport 后）、lookdev_space×1、lookdev_cam（full 0/half 2/face 2）、lookdev_faceclip×1、lobby_mat×1、apply×1、state=enter×1、lookdev_shot（屏蔽 env_* 后）×1、bg×1、bg_plane×1、lookdev_outfit×2、lookdev_hair×1、lookdev_skin×2、character_life×1、house_anim×2、realism_pilot×1。
- B（三机位一致）：`lookdev_env arg=4.000 ... on=1 applied=1 phase=apply ... intensity=4.000 ... sky_distance=5.0 lower_hemi_black=0 capture_calls=1 cubemap_valid=0 irr_l0=0.00000 ... mobility=2 visible=1 scene_sky_lights=1` → `lookdev_scene ... sky_lights=1 viewport=1920x1080` → `phase=shot ... cubemap_valid=1 irr_l0=0.11261 ...`；`lookdev_shot ... env_arg=4.000 env_on=1 env_cubemap_valid=1`。
- A/A2：`lookdev_env arg=0.000 ... on=0 applied=0 phase=idle skylight=none ... scene_sky_lights=0`；`lookdev_scene` 仅 `sky_lights=0`；`lookdev_shot ... env_arg=0.000 env_on=0 env_cubemap_valid=0`。
- 其他开关均关闭（outfit/hair/skin 全 `arg=0.000 ... on=0 applied=0`）；9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。
- 强度证据：日志 `intensity=4.000`（apply 与 shot）；`irr_l0=0.11261` 与 1x **相同**是预期的（该 SH 存捕获场景辐照度、不含 intensity 乘数，Intensity 在渲染端计算）；图像 Δluma 相对 1x 放大 ~2.7–4.9 倍（§4），证明强度 4 生效。

## 4. 指标（`metrics.json`，`board_stdout.txt`）

全图差异（对比 Round07 1x）：

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | Δluma | Round07 1x A_vs_B MAE / ch>4 |
|---|---|---:|---:|---:|---:|---:|---|
| full | A vs B | 0.4685 | 43.09 | 0.769% | 0.139% | +0.131 | 0.3547 / 0.354% |
| full | A vs A2 | 0.3710 | 49.93 | 0.190% | 0.003% | +0.010 | — |
| full | B vs A2 | 0.3503 | 43.45 | 0.772% | 0.134% | −0.121 | — |
| half | A vs B | 0.5523 | 41.00 | 1.263% | 0.235% | +0.209 | 0.3934 / 0.471% |
| half | A vs A2 | 0.3816 | 49.05 | 0.266% | 0.011% | +0.010 | — |
| half | B vs A2 | 0.5429 | 41.17 | 1.257% | 0.225% | −0.199 | — |
| face | A vs B | 0.6192 | 39.89 | 1.643% | 0.385% | +0.306 | 0.4282 / 0.729% |
| face | A vs A2 | 0.3502 | 49.47 | 0.225% | 0.010% | −0.015 | — |
| face | B vs A2 | 0.6461 | 39.49 | 1.791% | 0.413% | −0.322 | — |

（diff_bbox 三机位均 [0,0,1920,1080]；A_vs_B MAE ≈ 噪声的 1.26×/1.45×/1.77×，changed>4 ≈ 噪声的 4.0×/4.7×/7.3×，B_vs_A2 ≈ A_vs_B，说明差异可在新进程复现。）

ROI（与 Round07 同坐标；Δluma=B−A，括号内为 1x 的 Δluma 与倍数）：

| 预设 | ROI | luma A / B / A2 | Δluma B−A (1x) | 倍率 | Δluma A2−A | std A→B | p05Δ / p95Δ | MAE A−B / A−A2 | changed>4 / >20 |
|---|---|---|---:|---:|---:|---|---|---|---:|
| full | face | 225.40 / 225.45 / 225.38 | +0.051 (+0.050) | 1.0× | −0.017 | 9.62→9.56 | −1.00 / 0.00 | 0.980 / 0.896 | 0.5% / 0.00% |
| full | hair | 207.80 / 208.26 / 207.86 | +0.461 (+0.174) | 2.7× | +0.060 | 35.57→34.78 | +2.00 / 0.00 | 0.920 / 0.735 | 3.6% / 0.11% |
| full | eye | 215.31 / 216.02 / 215.28 | +0.708 (+0.192) | 3.7× | −0.016 | 40.48→38.84 | +7.70 / 0.00 | 1.760 / 1.140 | 5.2% / 0.85% |
| full | skin | 218.74 / 219.60 / 218.76 | +0.853 (+0.227) | 3.8× | +0.032 | 13.58→11.45 | +3.00 / 0.00 | 1.503 / 0.770 | 5.4% / 0.97% |
| full | outfit | 100.90 / 102.41 / 101.02 | +1.503 (+0.418) | 3.6× | +0.113 | 70.94→70.24 | +3.00 / 0.00 | 1.811 / 0.799 | 10.1% / 0.49% |
| full | metal | 194.66 / 195.05 / 194.68 | +0.384 (+0.111) | 3.5× | +0.028 | 45.03→44.15 | +2.00 / 0.00 | 0.760 / 0.526 | 2.3% / 0.27% |
| half | face | 186.20 / 187.79 / 186.25 | +1.587 (+0.322) | 4.9× | +0.060 | 81.78→80.69 | 0.00 / −0.05 | 2.699 / 1.204 | 10.6% / 2.57% |
| half | hair | 207.54 / 208.04 / 207.62 | +0.501 (+0.075) | 6.7× | +0.110 | 37.62→36.77 | +3.00 / 0.00 | 1.001 / 0.775 | 4.7% / 0.15% |
| half | eye | 199.07 / 199.75 / 199.09 | +0.684 (+0.143) | 4.8× | +0.103 | 52.35→51.80 | +1.95 / 0.00 | 1.964 / 1.405 | 7.6% / 1.06% |
| half | skin | 216.34 / 217.30 / 216.35 | +0.959 (+0.244) | 3.9× | +0.030 | 15.69→13.91 | +4.00 / 0.00 | 1.957 / 1.145 | 6.9% / 1.01% |
| half | outfit | 100.59 / 102.00 / 100.63 | +1.416 (+0.299) | 4.7× | +0.047 | 78.26→77.46 | +4.00 / +1.00 | 1.698 / 0.542 | 8.5% / 0.97% |
| half | metal | 190.30 / 190.80 / 190.34 | +0.498 (+0.112) | 4.5× | +0.039 | 51.57→50.51 | +2.00 / 0.00 | 0.861 / 0.498 | 2.7% / 0.38% |
| face | face | 224.47 / 224.63 / 224.43 | +0.156 (+0.055) | 2.8× | −0.045 | 33.52→33.36 | +1.25 / −0.25 | 1.022 / 0.781 | 1.5% / 0.04% |
| face | hair | 213.18 / 213.66 / 213.15 | +0.480 (+0.181) | 2.7× | −0.060 | 32.19→31.04 | +4.00 / 0.00 | 0.784 / 0.464 | 3.5% / 0.09% |
| face | eye | 200.43 / 200.98 / 200.43 | +0.547 (+0.172) | 3.2× | −0.089 | 45.18→44.45 | +1.00 / 0.00 | 1.667 / 1.041 | 5.8% / 0.28% |
| face | outfit | 109.85 / 111.67 / 109.84 | +1.813 (+0.503) | 3.6× | −0.085 | 80.79→79.56 | +5.00 / 0.00 | 2.029 / 0.505 | 9.0% / 2.45% |

（face 机位 skin/metal 未取，同 Round07。）

- 与 Round07（intensity=1）对比：16 个 ROI 里 15 个 Δluma 同向且放大 2.7–6.7×（多数 3.5–4.9×，与强度 4× 基本线性）；full 脸 ROI 仍仅 +0.051（已接近 225 白场，p95 不变）。A2−A 均 ≤ ±0.113。
- 对比度：所有 ROI std 略降（−0.06 ~ −2.13，例如 full skin 13.58→11.45、half skin 15.69→13.91、face hair 32.19→31.04），p95 除 half outfit +1.00 外均 0 或 −0.25/−0.05 → 环境光主要是均匀提亮暗部（p05 上升 +1~+7.7）、略压平对比，未见高光端层次增强。
- 峰值差异：changed>20 全图 0.139%/0.235%/0.385%（1x 为 0.011%/0.007%/0.023%），仍集中在轮廓边缘与暗部衣料。

## 5. 主观观察（仅记录，判定留给总控）

- 查看 `review_half_AB.jpg` / `review_face_AB.jpg`：全图 A/B 仍几乎不可辨；`B−A×4` 面板的轮廓/边缘带比 1x 更明显（角色轮廓、肩带/腰带、发缘、枪身边线、背景板与角色交界），半身 3× 脸部与 2× 服装/金属上 B 略暖亮一点点。未见过曝/偏色/糊化；是否构成“明暗层次改善”需总控看三张 `review_*_AB.jpg` 判定。

## 6. 文件与缺口

- 新增（仅证据，无脚本/代码改动）：`Evidence\quality\2026-12-31-round07-envlight-4x\`：9×(png+log)、`shots_run.json`、`metrics.json`、`log_check.json`、`log_check_stdout.txt`、`board_stdout.txt`、`review_full_AB.jpg`(378KB)、`review_half_AB.jpg`(442KB)、`review_face_AB.jpg`(374KB)、`investigation.md`、本文件。
- 未改 C++、未重构建、未改 docs/资产/默认预设，未 commit/push。
- 缺口：① 只测 intensity=4（clamp 上限），未测其他强度；② `irr_l0` 日志值不含 intensity（见 §3），强度生效证据是 `intensity=4.000` + 图像 Δluma ≈ 4×；③ 幅度虽线性放大但绝对值仍 ≤1.81/255，full 脸 ROI 几乎不变（+0.05）。
