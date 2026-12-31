# Round 04-2 头发 Roughness 0.20 对照（L_Main / girl001 / skin01101）

日期：2026-12-31。基线 HEAD=`2bbba25`（工作区干净，未改代码；复用 Round 04 已参数化脚本，未改 docs/，未 commit/push）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round04-hair-eye-020\`。

## 设置
- 开关：`-CBJQMainOutfitHairRoughness=0.2`（Round 04 新增开关注解不变；无需改 C++）。
- 命令：`Pipeline\run_lookdev_round04.ps1 -OutDir 'Evidence\quality\2026-12-31-round04-hair-eye-020' -HairRoughness '0.2'`，随后 `check_lookdev_round04_logs.py --out-dir ... --roughness 0.2`、`make_lookdev_round04_board.py --out-dir ... --b-roughness 0.2`。
- 公共参数与 Round 04 完全一致：L_Main、girl001/skin01101、bg001、1920×1080、TSR 100、`-CBJQMainShotNoUI`、freeze 0.8、`-CBJQMainFaceClip=dlg_stand01`、ShotDelay 8、`__COMPAT_LAYER=HIGHDPIAWARE`；未传 FillScale / ContactShadow / OutfitWeaponMetallic / OutfitLeatherRoughness。

## 拍摄（shots_run.json）
9/9 `exit=0`、`timedOut=false`、`attempts=1`、无重试、9/9 PNG 1920×1080；耗时：A_full 18.9s、A_half 18.6s、A_face 19.4s、B_full 18.7s、B_half 18.5s、B_face 19.5s、A2_full 19.0s、A2_half 18.6s、A2_face 18.9s（18.5–19.5s）。

## 日志核对（log_check.json）
`ok=true`。A/B/A2 除 `lookdev_hair` 外全部组（lookdev_light/ppv/scene/space/cam/faceclip、lobby_mat、apply、state_enter、lookdev_shot、bg、bg_plane、lookdev_outfit(2，全 0)、character_life、house_anim、realism_pilot）归一化逐行一致（SHA1 同），唯一不同组 `lookdev_hair`。A/A2 `arg=0.000 target=hair_param_roughness on=0 applied=0` 且无 MID 行；B 3 槽 `before=0.360 after=0.200 runtime=mid applied=1` + 汇总 `arg=0.200 target=hair_param_roughness on=1 applied=3`（full/half/face 均同）。9 份日志 Failed to compile=0、LogMaterial: Error=0、Log\w+: Error:=0。

## 指标（metrics.json）
| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 |
|---|---|---:|---:|---:|---:|
| full | A-B | 0.3497 | 49.74 | 0.222% | 0.009% |
| full | A-A2 | 0.2394 | 51.64 | 0.148% | 0.002% |
| half | A-B | 0.3837 | 49.07 | 0.276% | 0.009% |
| half | A-A2 | 0.3488 | 49.74 | 0.209% | 0.006% |
| face | A-B | 0.1874 | 47.97 | 0.393% | 0.029% |
| face | A-A2 | 0.3570 | 49.65 | 0.247% | 0.007% |

- 严格 `|gray|≥25` 结构化差分框：三机位 A-B 与 A-A2 均为空。
- 24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5，最大连通分量）：full `[720,192,816,240]`、half `[888,264,912,360]`、face `[1056,552,1224,720]`（头部/侧发小片，幅度弱）。

ROI（框与 Round 04 完全相同）：
| 预设 | ROI | 亮度 A / B / A2 | Δluma B−A | Δluma A2−A | MAE A-B / A-A2 / B-A2 |
|---|---|---|---:|---:|---|
| full | hair | 207.837 / 207.657 / 207.867 | −0.180 | +0.030 | 0.951 / 0.575 / 0.863 |
| full | eye | 215.289 / 215.316 / 215.329 | +0.027 | +0.040 | 1.012 / 0.949 / 0.972 |
| full | skin | 218.749 / 218.782 / 218.767 | +0.033 | +0.018 | 0.644 / 0.601 / 0.555 |
| half | hair | 207.554 / 207.358 / 207.644 | −0.196 | +0.090 | 0.958 / 0.561 / 1.063 |
| half | eye | 199.068 / 198.823 / 199.150 | −0.245 | +0.082 | 1.792 / 0.953 / 1.859 |
| half | skin | 213.427 / 213.425 / 213.452 | −0.002 | +0.025 | 0.485 / 0.385 / 0.483 |
| face | hair | 213.140 / 212.979 / 213.164 | −0.161 | +0.024 | 0.431 / 0.450 / 0.686 |
| face | eye | 200.341 / 199.852 / 200.403 | −0.489 | +0.062 | 1.087 / 1.164 / 1.729 |
| face | skin | 139.710 / 139.618 / 139.710 | −0.092 | 0.000 | 0.717 / 0.770 / 1.137 |

对比 0.52：0.52 头发 ROI 变亮（+0.62/+0.40/+0.32），0.20 反向略暗（−0.18/−0.20/−0.16），幅度均 <0.3%；0.20 头发 ROI MAE A-B 为 A-A2 的 1.66×/1.71×/0.96×（face 落在噪声内）。全图 A-B 与 A-A2 同量级（1.46×/1.10×/0.52×）。

## 审图（review_full_AB.jpg / review_half_AB.jpg / review_face_AB.jpg）
- face 2× 头发：A/B 肉眼一致，高光仍近白场，无可见发束层次变化；B−A×4 2× 差值面板出现比 0.52 稍多的发丝轮廓细线（粗糙度降低使高光更窄），但只为边缘级差异，无成片高光变化。
- half/full：1× 与 2× 裁切 A/B 无可辨区别，差值面板近乎全黑；无过亮、无塑料感、无不自然。
- 眼睛（睁眼 dlg_stand01，Eye V4 默认）与皮肤控制区 A/B 一致（差值仅边缘 TSR 噪声）。
- 结论：头发 Roughness 0.20 与 0.52 一样属可测但不可见的弱变化，未带来可见层次提升；头发 Roughness 单变量方向（0.52 与 0.20 两端）均无明确可见收益，建议停止该参数，由总控/用户决定是否试 Specular/BacklightStrength/Anisotropy 或转其它方向。

## 文件
- 本目录：A/B/A2 × full/half/face 的 PNG+LOG（9 对）、`shots_run.json`、`metrics.json`、`log_check.json`、`board_stdout.txt`、`review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`、本文件。
- 无代码改动、无 docs/ 改动、无 commit/push。
