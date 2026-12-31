# Blender v2f 灯光 A/B 报告（skin_v2 场景，角色灯 ×0.7，World/背景不变）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（基线 HEAD `dd527a2`；未 commit/push、未改 docs/UE，未触碰其他 worker 文件）。
证据目录：`Evidence\quality\2026-12-31-blender-v2f\`；审图 JPG 已复制到 `C:\Users\曹力文\Documents\默认项目\lookdev_review\v2f_blender_{face,bust,hero}.jpg`。总控 `ses_d3654b110ffdQJEU91uWXBzmfB`。
需求：在 Blender skin_v2 场景里复现 UE v2f 的灯光变化（角色受光降到 0.7×，背景/世界不变），看效果。

## 1. 变量与唯一性核对

- **A** = skin_v2 基线（`render_skin_v2_ab.py` 同一场景/材质/贴图/灯光）。
- **B** = skin_v2 + **全部影棚灯 Energy ×0.7**；World 背景强度、AgX/曝光、相机、材质（`skin_v2=True`，`SKIN_V2_TEX_DIR` 原 v2 贴图）、pose、frame 60、2560×1440、128spp HIP 全部相同。
- 灯 before/after（`A/render_log.json`、`B/render_log.json::lights`）：Blender 影棚由 `pilot_common.build_lights()` 建 4 盏 AREA 灯（UE v2f 是 6 盏方向光；Blender 对应把**所有灯**按 0.7 缩放）：

| 灯 | 对象 | A Energy（before→after） | B Energy（before→after） | 比值 B/A |
|---|---|---:|---:|---:|
| key | Key | 420 → 420 | 420 → **294** | 0.7 |
| fill | Fill | 150 → 150 | 150 → **105** | 0.7 |
| rim | Rim | 520 → 520 | 520 → **364** | 0.7 |
| top | Top | 160 → 160 | 160 → **112** | 0.7 |

- World：`PilotWorld` Background Strength 0.55 → 0.55（A/B 均未变；`render_log.json::world.background_strength_after = 0.550000011920929`）。
- View：`AgX` / `AgX - Medium High Contrast` / exposure 0.0 / gamma 1.0（A=B）；`same_cameras=true, same_bbox=true, same_material_nodes=true`（`metrics.json.condition_check`）；场景内 LIGHT 对象仅这 4 盏（`all_light_objects` 4 项）。
- 背景不变证明：三机位背景 ROI（天空区域，避开受灯的地面）Δluma **+0.001**、ROI MAE 0.0015–0.0017、changed>4 = 0%、max|Δch|=1（8-bit 量化/采样噪声级）→ 灯光变化只影响被灯照亮的角色（及地面），World 背景完全不变。

## 2. 渲染条件 / 耗时 / exit

Blender 5.2.6 LTS，Cycles HIP → GPU（RX 9070 XT），128 spp，adaptive 0.02，OIDN，2560×1440，frame 60，AgX Medium High Contrast；world 0.55、hero 3 点光 + top、ground z=0、girl001_body `rot_z=−90°`、`girl001_ui_login01` frame 60；相机 face 85mm d=1.25 az14 el1 z_frac 0.09746、bust 50mm d=1.25 az18 el2 z_frac 0.21378、hero 55mm d=5.0228 az28 el5 fill 0.86（日志逐项一致）。

| 图 | A（基线灯）耗时 / 字节 | B（灯 ×0.7）耗时 / 字节 | exit |
|---|---|---|---:|
| face `A|B/closeup_face_2k.png` | 16.59 s / 3,198,032 B | 16.51 s / 3,211,069 B | 0 / 0 |
| bust `A|B/closeup_bust_2k.png` | 14.43 s / 3,631,058 B | 14.26 s / 3,595,731 B | 0 / 0 |
| hero `A|B/hero_girl001_2k.png` | 11.93 s / 3,132,963 B | 11.80 s / 3,111,738 B | 0 / 0 |
| 合计（含导入/建材质） | 43.92 s | 43.54 s | 0 / 0 |

6 张全部 exit 0；日志 `{A,B}/render_log.json`、`{A,B}/render_stdout.txt`。审图板（A | B | (B−A)×4 全图 + 2×/3× 脸裁切，hero 另加 1.3× 全身与 2× 大腿裁切）：
`review_face_AB.jpg`（3656×2376，888,138 B）、`review_bust_AB.jpg`（3128×1916，721,314 B）、`review_hero_AB.jpg`（3128×3906，1,157,270 B）。
已复制到 `C:\Users\曹力文\Documents\默认项目\lookdev_review\`：`v2f_blender_face.jpg`（888,138 B）、`v2f_blender_bust.jpg`（721,314 B）、`v2f_blender_hero.jpg`（1,157,270 B），字节数与源一致。

## 3. 指标（`metrics.json`，0–255；ROI 与 skin_v2 报告相同 + 背景 ROI）

全图：

| 图 | MAE | PSNR dB | changed>4 | changed>20 | max\|Δch\| | 全图 luma A→B（Δ） | 全图 sat A→B | 全图 luma≥250 % A→B |
|---|---:|---:|---:|---:|---:|---|---|---|
| face | 6.3046 | 28.193 | 43.56% | 4.76% | 66 | 97.66→91.37（−6.30） | 0.4108→0.4179 | 0.2255→0.0464 |
| bust | 6.1844 | 28.064 | 39.89% | 8.50% | 61 | 64.43→58.32（−6.12） | 0.4803→0.4944 | 0.1158→0.0666 |
| hero | 7.4567 | 26.972 | 43.94% | 12.17% | 68 | 65.54→58.16（−7.38） | 0.4853→0.5050 | 0.0257→0.0144 |

皮肤 / 背景 ROI：

| 图 / ROI | 框 | luma A→B（Δ） | std A→B（Δ） | p05/p95 A→B | 饱和度 A→B（Δ） | luma≥250 | MAE / PSNR / >4% / >20% | 高频 hp_rms A→B（B/A） | Laplacian B/A |
|---|---|---|---|---|---|---|---|---|---|
| face / face_skin | [640,940,1180,1280] | 182.82→166.67 (**−16.15**) | 35.84→36.06 (+0.22) | 108.25/208.32 → 87.03/194.74 | 0.1286→0.1560 (**+0.0274**) | 0%→0% | 15.95 / 23.86 dB / 98.82% / 10.30% | 4.839→4.847 (**1.002**) | 0.990 |
| face / face_wide | [560,820,1260,1320] | 151.77→136.28 (−15.49) | 63.87→61.26 (−2.62) | 9.65/206.75 → 5.79/192.81 | 0.1755→0.1988 (+0.0233) | 0%→0% | 15.35 / 23.93 dB / 94.27% / 14.57% | 6.406→5.977 (0.933) | 0.924 |
| face / **background** | [2050,80,2500,520] | 39.928→39.929 (**+0.001**) | 1.453→1.454 | 37.91/42.05 不变 | 0.65033→0.65032 | 0%→0% | 0.0015 / 76.38 dB / **0%** / 0% | 0.807→0.807 (1.000) | 1.000 |
| bust / face_skin | [800,250,1080,435] | 156.67→141.21 (**−15.46**) | 61.52→59.22 (−2.29) | 10.64/207.17 → 6.29/193.53 | 0.1641→0.1880 (**+0.0239**) | 0%→0% | 15.35 / 23.91 dB / 93.35% / 17.13% | 7.025→6.196 (0.882) | 0.870 |
| bust / **background** | [2120,80,2500,520] | 42.419→42.420 (**+0.001**) | 3.052→3.052 | 38.19/47.63 不变 | 0.63589→0.63588 | 0%→0% | 0.0016 / 76.01 dB / **0%** / 0% | 0.819→0.819 (1.000) | 1.000 |
| hero / face_skin | [1120,220,1260,340] | 131.36→118.14 (**−13.22**) | 76.00→71.92 (−4.08) | 7.51/209.36 → 4.43/196.29 | 0.1873→0.2031 (+0.0158) | 0%→0% | 13.18 / 24.85 dB / 87.89% / 11.49% | 18.112→16.720 (0.923) | 0.916 |
| hero / thigh_skin | [1165,840,1235,995] | 169.19→153.72 (**−15.47**) | 47.80→45.54 (−2.26) | 55.46/199.02 → 46.68/183.87 | 0.1918→0.2269 (**+0.0351**) | 0%→0% | 15.38 / 24.17 dB / 99.83% / 1.00% | 7.150→6.402 (0.896) | 0.884 |
| hero / **background** | [1800,80,2450,420] | 38.864→38.865 (**+0.001**) | 1.279→1.279 | 37.12/41.05 不变 | 0.65589→0.65587 | 0%→0% | 0.0017 / 75.79 dB / **0%** / 0% | 0.806→0.806 (1.000) | 1.000 |

- 一致性：A（重渲）与 skin_v2 参考 `Evidence/quality/2026-12-31-blender-skin-v2/B/`：face MAE 0.0004 / PSNR 74.91 dB、bust 0.0003 / 78.96 dB、hero 0.0001 / 88.22 dB（changed>4 0.0014 / 0.0005 / 0%）。B vs skin_v2 参考：face 6.3047 / 28.19 dB、bust 6.1843 / 28.07 dB、hero 7.4567 / 26.97 dB（与 A-B 全图差一致，符合"唯一变量=灯 ×0.7"）。
- 高光：所有皮肤 ROI luma≥250 仍为 0%；全图 luma≥250 占比下降（face 0.2255%→0.0464%，bust 0.1158%→0.0666%，hero 0.0257%→0.0144%）→ 角色过曝/触白减少，背景不变。

## 4. 主观观察（只记录，判定留总控）

- **face 特写**：B 角色整体明显压暗——脸部 ROI luma −16.15（182.8→166.7，约 −8.8%），阴影端下降更多（p05 −21.2、p95 −13.6），暗部更沉、肤色饱和度上升（sat 0.1286→0.1560，≈ +21% 相对），脸颊/唇色更浓更红润；皮肤微起伏与高频细节保留（hp_rms 比 1.002、Laplacian 0.990，仅随亮度略降）；鼻梁/唇部高光变柔、眼白与衣物高光变暗但不脏；背景、头发高光区与 A 肉眼一致（差值板背景为纯中灰）。
- **bust 特写**：B 脸部/服装整体压暗约 15–16 luma，肤色更暖更饱和（sat +0.024），高光收敛；背景无变化；差值板仅角色区域有色差（蓝/黄成对，反映通道差异化变暗）。
- **hero**：B 全身角色明显变暗（face −13.2、thigh −15.5，thigh sat 0.1918→0.2269 ≈ +18% 相对），腿部/脸部肤色更浓、地面反光变暗；背景天空 ROI Δluma +0.001 完全不变；1.3× 全身裁切可见服装/发色随之变暗但未见色偏或新伪影；HF 比 0.92/0.90 属亮度下降导致的绝对高频降低。
- **与 UE v2f 语义对照**：Blender 结果符合"只降角色受光、背景不动"——背景 ROI Δluma ≈ 0，角色 ROI 全图 PSNR 27–28 dB 的大差异基本来自整体亮度下降 + AgX 下的饱和度上升；是否视为"效果好"留总控审图判定。

## 5. 验收表（PASS / FAIL / SKIP / BLOCKED）

| 项 | 结果 | 证据 |
|---|---|---|
| 读脚本确认灯光对象/energy 与流程可复用 | **PASS** | `pilot_common.build_lights`（Key 420/Fill 150/Rim 520/Top 160，4 盏 AREA）、`build_world(0.55)`、`render_still`；复用 `render_skin_v2_ab.py` 场景/相机结构 |
| 新建 `render_v2f_ab.py`（A 基线 / B 全灯 ×0.7，记录每盏灯 before/after） | **PASS** | `Pipeline/blender/render_v2f_ab.py`；`{A,B}/render_log.json::lights`（420→294、150→105、520→364、160→112，比值均 0.7） |
| World/背景、相机、材质、pose、采样相同（唯一变量=灯） | **PASS** | `metrics.json.condition_check`：world 0.55→0.55、view AgX/Medium High Contrast/exposure 0、same_cameras/bbox/material_nodes=true；背景 ROI Δluma +0.001、changed>4 0% |
| A/B 各 3 张 2560×1440 128spp HIP frame 60 PNG，6 张 exit 0 | **PASS** | A 43.92 s / B 43.54 s；`{A,B}/render_stdout.txt`（EXIT=0） |
| `make_blender_v2f_board.py` 生成 metrics.json + 3 张 review JPG | **PASS** | `Pipeline/make_blender_v2f_board.py`、`metrics.json`、`review_{face,bust,hero}_AB.jpg`、`board_stdout.txt` |
| 审图 JPG 复制到 `lookdev_review\v2f_blender_*.jpg` | **PASS** | `v2f_blender_face.jpg` 888,138 B、`v2f_blender_bust.jpg` 721,314 B、`v2f_blender_hero.jpg` 1,157,270 B（字节数与源一致） |
| A 与 skin_v2 参考一致性 | **PASS** | MAE 0.0001–0.0004、PSNR 74.9–88.2 dB |
| 未改 docs / UE / 其他 worker 文件 / 未 commit | **SKIP（按约束未做）** | `git status` 仅本目录 + 2 个新脚本 |

## 6. 缺口 / 说明

- Blender 影棚只有 4 盏 AREA 灯（Key/Fill/Rim/Top），UE v2f 是 6 盏方向光 ×0.7；本轮按"所有灯 ×0.7"实现（4/4 缩放），灯光数量/方向/阴影软化方式与 UE 不同，属跨渲染器复现而非逐灯一一对应。
- 地面（PilotGround）受灯照亮，B 中地面反光也一起变暗；背景天空由 World shader 决定不受灯影响（Δluma +0.001）。若希望"只有角色变暗、地面不动"需另做（例如单独排除地面/给地面补光），本轮未做。
- 未做 B 与 UE v2f 实拍图的逐像素对齐（跨渲染器）；未测其他灯光倍率（如 0.85）或只降 key/rim 的组合。
- 未改材质/贴图/albedo；`render_skin_v2_ab.py` 默认行为未改（新脚本单独存在）。

## 7. 改动文件与验证

- 新代码：`Pipeline/blender/render_v2f_ab.py`、`Pipeline/make_blender_v2f_board.py`。
- 证据（`Evidence/quality/2026-12-31-blender-v2f/`）：`A/`、`B/`（各 3 张 2560×1440 PNG + `render_log.json` + `render_stdout.txt`）；`review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`；`metrics.json`；`board_stdout.txt`；`report.md`；`_work/dump_v2f_metrics.py`、`_work/metrics_dump.txt`。
- 复制产出：`C:\Users\曹力文\Documents\默认项目\lookdev_review\v2f_blender_face.jpg`、`v2f_blender_bust.jpg`、`v2f_blender_hero.jpg`。
- 未改 `docs/`、未改 UE C++/资产、未触碰 `Pipeline/run_lookdev_ue_skin_*` / `Evidence/quality/2026-12-31-ue-skin-*`、未 commit/push。
- 验证：6 张渲染 exit 0；`condition_check` 全 true（灯比 0.7、world 0.55 不变、相机/bbox/材质节点一致）；背景 ROI Δluma +0.001、changed>4 0%；三张审图板已人工查看。

## 8. 总控审图与判定（2026-12-31）

- 总控实看 `review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`：B 角色整体压暗约 15–16 luma、肤色更暖红饱和（Δsat +0.0274 / 相对约 +21%）、高光更柔、脸部过曝面积下降（全图 luma≥250 face 0.2255%→0.0464%）；皮肤质感全部保留——毛孔/血色/唇部湿润/SSS 过渡可见，脸部高频 hp_rms B/A 1.002；背景与 A 肉眼一致（背景 ROI Δluma +0.001、changed>4 0%）；地面随灯略暗、服装/头发随灯略暗（与 UE v2f 同副作用）；无脏色/过曝/破图。
- 判定：**PASS**——v2f 灯光（角色受光 ×0.7、背景不变）叠加在 Blender `skin_v2` 好效果上仍成立：保留材质质感，同时提升肤色浓度与高光层次；作为「v2f 灯光用在 Blender 好效果上」的展示对照与 UE v2f 佐证（不新增 Blender 默认设置，离线渲染非实时候选）。
- 对应 UE v2f：`-CBJQMainLightScale=0.7`（face 脸部 luma 225.0→210.6、背景 Δ≈0、服装 −15~−19 luma），是否设为大厅默认或试 0.8/0.85 仍待用户决定。
- 验收：渲染 6/6 exit 0 PASS；唯一变量 PASS（4 盏 AREA 灯 Energy ×0.7、World/相机/材质/pose/采样相同）；背景不变 PASS；证据 `Evidence/quality/2026-12-31-blender-v2f/`；脚本 `Pipeline/blender/render_v2f_ab.py`、`Pipeline/make_blender_v2f_board.py`。
