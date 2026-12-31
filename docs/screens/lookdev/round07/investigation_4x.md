# Round 07-2 调查 — 环境光强度拉满（-CBJQMainEnvLight=4）

日期：2026-12-31。证据目录：`Evidence\quality\2026-12-31-round07-envlight-4x\`（本地，不入 git）。

## 条件

- 复用 Round07 的同一开关与同一实现（未改 C++、未重新构建；二进制与 Round07 相同：50/50 测试通过的那次构建）。
- 复用脚本，仅传参数：`Pipeline\run_lookdev_round07.ps1 -OutDir Evidence\quality\2026-12-31-round07-envlight-4x -EnvIntensity 4`；`make_lookdev_round07_board.py --out-dir ... --b-env 4`；`check_lookdev_round07_logs.py --out-dir ... --env 4`。Round07 目录/默认值（intensity 1、round07-envlight）未改。
- 9 次：A（不传）/ B（`-CBJQMainEnvLight=4`，clamp 上限）/ A2（不传）× full/half/face；公共参数与 Round07 完全一致（1920×1080、TSR 100、noUI、freeze 0.8、girl001/skin01101/bg001、`-CBJQMainFaceClip=dlg_stand01`、ShotDelay 8、无其他实验开关）。

## 强度 4 的日志实际值（full/half/face 三份 B 日志完全一致）

- `lookdev_env arg=4.000 target=env_skylight on=1 applied=1 phase=apply skylight=SkyLight_0 source_type=0 realtime=0 intensity=4.000 cubemap_res=128 sky_distance=5.0 lower_hemi_black=0 capture_calls=1 cubemap_valid=0 irr_l0=0.00000 loc=X=500.000 Y=40.000 Z=148.000 mobility=2 visible=1 scene_sky_lights=1`
- `lookdev_env arg=4.000 ... phase=shot ... intensity=4.000 ... cubemap_valid=1 irr_l0=0.11261 ... scene_sky_lights=1`
- `lookdev_shot ... env_arg=4.000 env_on=1 env_cubemap_valid=1`
- `lookdev_scene`：B 两行 `sky_lights=0`（BeginPlay）→ `sky_lights=1`（1.5s 后）；A/A2 仅 `sky_lights=0`。
- 说明：`irr_l0=0.11261` 与强度 1 时相同——`IrradianceEnvironmentMap` 存的是**捕获到的场景辐照度（未乘 intensity）**，`Intensity` 在渲染端由 sky light proxy 乘上去（所以日志里 `intensity=4.000` 才是强度证据）。图像侧 ROI Δluma 相对 1x 放大约 2.7–6.7 倍（多数 3.5–4.9 倍，full 脸 ROI 因接近白场仅 1.0×），证明强度 4 确实生效；不是靠改 SH 值凑数。

## 结论

- SkyLight 生效且强度 4 生效：9/9 exit=0，log_check ok=true（不变量 SHA1 A=B=A2，仅 lookdev_env/sky_lights/lookdev_shot env 字段不同，错误计数全 0）。
- 效果随强度近似线性放大（ROI Δluma 1x→4x 约 ×3.5–4），但绝对值仍小（最大 +1.813/255，face 机位 outfit；皮肤 +0.85~+0.96；半身脸 ROI +1.587；full 脸 ROI 仅 +0.051）；局部 std 略降（−0.06 ~ −2.1），即轻微提亮/略压平对比，未增加高光层次。视觉判定留给总控。
