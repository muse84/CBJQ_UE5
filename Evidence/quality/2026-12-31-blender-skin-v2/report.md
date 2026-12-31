# Blender girl001 皮肤材质 v2：A/B 对照报告（face + body 皮肤槽）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（基线 HEAD `8e61ae3`，本轮未 commit/push）。
证据目录：`Evidence\quality\2026-12-31-blender-skin-v2\`（总控会话 `ses_d3654b110ffdQJEU91uWXBzmfB`）。
目标：在 Blender Cycles 里把 girl001 皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`）由当前简化材质升级为分层皮肤着色；同场景/灯光/机位/姿势/采样渲染 A（旧）与 B（新），供总控审图决定是否继续。眼睛/头发不动。**只记录观察，判定留总控。**

## 1. 最终结果摘要

- 新材质路径默认关闭（`skin_v2=False`）；A 组用原路径重渲，与旧 `2026-12-31-blender-look` 三张参考图一致（MAE 0.0001、PSNR 88.1–90.4 dB、changed>4 = 0%），旧路径未受影响。
- B 组（`skin_v2=True`）三张 2K 全部渲染成功（face 16.56s / bust 14.39s / hero 11.91s，GPU HIP 128spp 2560×1440 frame 60，与 A 同条件），无崩溃、无超 120s。
- 材质分层生效范围仅皮肤槽：B 的 3 个皮肤材质为 78 节点 `RANDOM_WALK_SKIN`；eye/hair/outfit/shadow 材质节点数与 A 完全相同（eye 8、hair 8、shadow 2 等）。
- 全图 A/B 差异集中在皮肤区域（差值图仅脸/腿亮起，服装/头发/眼睛无差异）：face 全图 MAE 0.3107 / PSNR 43.97 dB / changed>20 0.055%；bust MAE 0.1351 / 48.12 dB；hero MAE 0.0616 / 52.87 dB。
- 脸部皮肤 ROI（face 特写）：Δluma **+1.31**（181.51→182.82），Δsat **+0.0142**（0.1144→0.1286），std 36.29→35.84，p05/p95 107.0/209.9→108.3/208.3，luma≥250 占比 0%→0%（无高光触白）；ROI MAE 3.25 / PSNR 34.83 dB / changed>4 24.86% / >20 0.19%。
- 大腿皮肤 ROI（hero）：Δluma **+1.04**（168.15→169.19），Δsat **+0.0036**（0.1882→0.1918），std 48.01→47.80，p05/p95 54.7/199.0→55.5/199.0，luma≥250 0%→0%；ROI MAE 2.21 / PSNR 37.30 dB。
- 主观（记录）：B 明显去掉旧版“塑料/蜡像”平滑感——2K 特写可见真实皮肤微起伏（皮肤法线+毛孔+细毛孔）、脸颊/唇周血色更自然、明暗过渡更柔（SSS）、唇部有轻微湿润高光而无全脸油光；肤色仍保持原淡粉基调（仅略暖/略饱和）。详见 §4。

## 2. 贴图清单与导出方式

全部 14 张来自 `Evidence/m6/` 现有本地 PNG 源（对应 UE 资产 `/Game/CBJQ/Characters/girl001/Derived/*` 与 `/Game/Girl001/ColorLookdev/Textures/*`，映射与 `round05-skin/skin_probe.json` 中 SkinC/weak girl001 MI 完全一致），**无需新跑 UE 导出**；由 `_probe/copy_textures.py` 复制到 `textures/`，sha256/尺寸/通道统计见 `textures/manifest.json`。

| `textures/` 文件名 | UE 槽位 | 用于 | 尺寸/模式 | 源 PNG | 通道语义（Blender 用法） |
|---|---|---|---|---|---|
| `face01_d.png` | DiffuseTex | face | 1024 RGBA | `m6/character_materials/src_tex/T_girl001_face01_d.png`（与 A 用的 `girl001_face01_d.png` 像素相同） | sRGB Base Color |
| `body00_d.png` | DiffuseTex | body | 1024 RGBA | `m6/blender_pilot/src/psk/girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png`（**与 A 实际命中同一文件**，见 §6） | sRGB Base Color |
| `body00_d_ue_girl001.png` | （参考，不参与 B） | — | 1024 RGBA | `m6/character_materials/src_tex/T_girl001_body00_d.png` | UE body MI 的 T_girl001_body00_d（较亮），留作下一轮备选 |
| `face_skin_n.png` | NormalTex | face | 1024 RGBA | `src_tex/T_girl001_face01_skin_n.png` | Non-Color，DirectX 翻绿，强度 0.80 |
| `body00_n.png` | NormalTex | body | 1024 RGBA | `src_tex/T_girl001_body00_n.png`（与 A 的 `girl001_body00_n.png` 像素相同） | 同上 |
| `face_blood_r.png` | BloodMaskTex | face | 1024 L | `character_materials/derived_src/T_Char_girl001_FaceBlood_r.png` | Non-Color + pow2.2；R 通道 × BloodStrength 驱动向 WarmTint 的 lerp |
| `body_blood_r.png` | BloodMaskTex | body | 512 L | `character_materials/derived_src/T_Char_girl001_BodyBlood_r.png` | 同上 |
| `face_detail_d.png` | DetailAlbedoTex | face+body | 1024 RGB | `character_life/derived_src/T_Char_girl001_FaceDetail_d.png`（UE 两槽共用同一张） | Non-Color + pow2.2 → 线性中心 0.5；×2 后乘底色并 lerp |
| `face_roughc_weak_r.png` | RoughnessTex | face | 1024 L | `realism_pilot/skin_c/rough_src/T_Char_girl001_FaceRoughC_weak_r.png` | Non-Color + pow2.2 → 线性 0.24–0.58（均值 0.493） |
| `body_roughc_weak_r.png` | RoughnessTex | body | 512 L | `realism_pilot/skin_c/rough_src/T_Char_girl001_BodyRoughC_weak_r.png` | 线性 0.34–0.54（均值 0.45） |
| `oilmask_r.png` | OilMaskTex | face+body | 1024 L | `character_life/derived_src/T_Char_girl001_OilMask_r.png`（UE 两槽共用） | Non-Color + pow2.2 → 线性 0–0.723（均值 0.063，T 区/鼻/唇/眼睑） |
| `face_pore_n.png` | PoreNormalTex | face | 512 RGB | `character_materials/derived_src/T_Char_girl001_Pore_n.png` | Non-Color，UV×5.0，翻绿，强度 0.40 |
| `body_pore_n.png` | PoreNormalTex | body | 512 RGB | `character_materials/derived_src/T_Char_girl001_BodyPore_n.png` | 同上 |
| `face_porefine_n.png` | FinePoreNormalTex | face | 512 RGB | `character_life/derived_src/T_Char_girl001_PoreFine_n.png` | Non-Color，UV×9.0，翻绿，强度 0.26 |
| `body_porefine_n.png` | FinePoreNormalTex | body | 512 RGB | `character_life/derived_src/T_Char_girl001_BodyPoreFine_n.png` | 同上 |

无贴图缺失、无程序化替代（fallback 代码保留但未触发）。`_r` 与 `FaceDetail_d` 的 gamma 2.2 预编码与 UE 端 sRGB 解码对应（见 `investigation.md` §1.3）。

## 3. v2 材质节点与最终参数（`Pipeline/blender/pilot_common.py::build_skin_material_v2`）

命中条件 `is_skin_v2_slot()`：槽名含 `face01_inst` 或 `body00_inst`，且不含 `shadow`/`eye`（→ `girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`）。入口：`build_material(..., skin_v2=False, skin_tex_dir=None, skin_params=None)` / `build_materials_for_mesh(..., skin_v2=..., skin_tex_dir=..., skin_params=...)`；`skin_v2=False` 时走原代码不变。默认贴图目录 `Evidence/quality/2026-12-31-blender-skin-v2/textures`。

节点图（78 节点/材质，全部皮肤槽共用同一构造器，face/body 仅贴图与 4 个标量不同）：
- **Base Color**：`DiffuseTex`(sRGB) → `MixRGB(MULTIPLY, ×WarmTint(0.93,0.72,0.66))` → `MixRGB(MIX, fac=Blood_linear×BloodStrength, Color1=Diffuse, Color2=暖色)` → `MixRGB(MULTIPLY, ×Tint(1,1,1))` → 与 `Detail_linear×2` 相乘 → `MixRGB(MIX, fac=DetailStrength)` → BSDF Base Color。
- **Roughness**：`RoughC_weak_lin`(pow2.2) × `RoughnessScale` → clamp [0.18, 0.75] → 以 `w = clamp(Oil_lin × 0.75, 0, 0.60)` 向 `0.22` 做 lerp → 再 clamp [0.18, 0.75] → BSDF Roughness。
- **Coat Weight**：`clamp(Oil_lin × 0.32, 0, 0.22)` → BSDF Coat Weight（只给 T 区/鼻/唇湿润高光）。
- **Normal**：`base_xy(0.80) + pore_xy(UV×5.0, 0.40) + fine_xy(UV×9.0, 0.26)`（每张图 `2R−1, 2G′−1` 且 G′ = 1−G DirectX→OpenGL，只缩放 XY）→ 加 (0,0,1) → normalize → ×0.5+0.5 → `NormalMap(Strength=1.0, TANGENT)` → BSDF Normal。
- **BSDF**：`subsurface_method="RANDOM_WALK_SKIN"`（节点属性），其余见下表。

| 参数 | face 最终值 | body 最终值 | 说明 / 相对首轮 |
|---|---|---|---|
| Tint | (1.0, 1.0, 1.0) | (1.0, 1.0, 1.0) | UE MI Tint (1.015,0.975,0.945) 未施加，保持 A 底色基准 |
| WarmTint | (0.93, 0.72, 0.66) | 同 | UE 原值 |
| BloodStrength | 0.14 | 0.05 | r1 0.16/0.14 → r2 降到 0.14/0.05（body 0.14 在腿部过红；brief 0.05–0.15） |
| DetailStrength | 0.24 | 0.16 | r1 0.28/0.18 → r2 微降；brief 0.15–0.3（UE weak 0.42/0.231） |
| RoughnessScale | 1.0 | 1.0 | UE 原值 |
| Roughness clamp | 0.18–0.75 | 0.18–0.75 | brief 0.18–0.75 |
| OilMixScale / OilMixMax / OilRoughTarget | 0.75 / 0.60 / 0.22 | 同 | 油区粗糙度向 0.22 收敛（T 区峰值：0.49→约 0.36） |
| NormalStrength（基础皮肤法线） | 0.80 | 0.80 | r1 0.90 → r2 0.80（r1 2× 裁切偏粗） |
| PoreTiling / PoreStrength | 5.0 / 0.40 | 5.0 / 0.40 | r1 0.60 → 0.40 |
| FinePoreTiling / FinePoreStrength | 9.0 / 0.26 | 9.0 / 0.26 | r1 0.38 → 0.26 |
| DirectX→OpenGL 翻绿 | True | True | 含 Pore/FinePore |
| Subsurface Method | RANDOM_WALK_SKIN | RANDOM_WALK_SKIN | 节点属性，实测生效 |
| Subsurface Weight | 0.90 | **0.85** | r1/r2 均 0.90 → r3 body 0.85（brief 0.85–1.0） |
| Subsurface Radius (m ratio) | (1.0, 0.35, 0.2) | 同 | 红>绿>蓝 |
| Subsurface Scale | 0.004 m | **0.0035 m** | r1/r2 0.0045 → r3 0.0035（brief 0.003–0.006） |
| Subsurface IOR | 1.40 | 1.40 | |
| Subsurface Anisotropy | 0.80 | 0.80 | 对应任务单 “Anisotropy 0.8”，见 §6 说明 |
| IOR | 1.40 | 1.40 | |
| Specular IOR Level | 0.46 | 0.46 | brief 0.45–0.5（对齐 UE SkinC 0.46） |
| Anisotropic（高光各向异性） | 0.0 | 0.0 | 无切线输入，保持 0 |
| Coat Weight | clamp(Oil_lin×0.32, 0, 0.22) | 同 | 峰值 0.22 |
| Coat Roughness / Coat IOR | 0.14 / 1.36 | 同 | brief 0.10–0.20 / 1.33–1.40 |
| Metallic / Sheen / Emission / Alpha | 0 / 0 / 0 / 1 | 同 | |

调参记录（每次均全量重渲 B 三张；参数与本次相同条件）：
1. `B_r1/`：首版（blood 0.16/0.14、detail 0.28/0.18、法线 0.90/0.60/0.38、body SSS 0.90/0.0045、body 底色用 UE 较亮版）→ 2× 脸裁切毛孔偏粗（橙皮感），hero 大腿 Δluma −3.96 / Δsat +0.030。
2. `B_r2/`：降毛孔/细化法线（0.80/0.40/0.26）、降 blood/detail（0.14/0.05、0.24/0.16）→ 脸部纹理更细；大腿仍 Δluma −3.49 / +0.027。
3. `B_r3/`：body SSS 0.90→0.85、0.0045→0.0035 → 大腿仍 −3.65 / +0.027。随后 `_probe/diag/T1–T4` 单层开关（SSS 回近 A / 法线置平 / 关 oil+coat / 关 blood+detail）大腿 Δluma 全部仍 −3.4～−3.7 → 定位到底色贴图不同（`investigation.md` §1.4：A 的 body00_d 命中 girl001_01 副本）。
4. **最终 `B/`**：参数同 r3，把 `textures/body00_d.png` 对齐为 A 实际命中的 girl001_01 像素 → 大腿 Δluma **+1.04** / Δsat +0.0036，色块/晒伤感消失；face 指标与 r2/r3 相同。历史三版保留在 `B_r1/ B_r2/ B_r3/`。

## 4. A/B 渲染条件与耗时

- Blender `5.2.6 LTS`，Cycles，HIP → `device_used=GPU`（AMD Radeon RX 9070 XT），128 spp，adaptive 0.02，OIDN denoise，bounces 6/3/3/4，2560×1440，PNG RGB 8-bit，AgX + Medium High Contrast，frame 60；同一 `render_skin_v2_ab.py` 分别以 `--variant A`（旧材质）与 `--variant B --skin-v2`（新材质）独立进程渲染，场景/灯光/world(0.55)/ground/机位/pose 与 `render_closeups.py` + `pilot_render.py` hero 完全一致。
- 相机（A/B `render_log.json` 完全一致）：face 85mm d=1.25 az14° el1° z_frac 0.09746；bust 50mm d=1.25 az18° el2° z_frac 0.21378；hero 55mm d=5.0228 az28° el5° fill 0.86 target (0.0281,−0.0023,0.8135)。bbox 均为 [−0.259,−0.346,−0.014]～[0.315,0.341,1.577]。
- 皮肤材质节点：A `girl001_*` 8 节点 `RANDOM_WALK`；B 三个皮肤槽 78 节点 `RANDOM_WALK_SKIN`，其余槽节点数 A=B。

| 图 | A 耗时 / 大小 / 路径 | B 耗时 / 大小 / 路径 |
|---|---|---|
| face 特写 2560×1440 | 14.63 s / 3,151,700 B / `A/closeup_face_2k.png` | 16.56 s / 3,198,311 B / `B/closeup_face_2k.png` |
| bust 特写 2560×1440 | 13.54 s / 3,607,957 B / `A/closeup_bust_2k.png` | 14.39 s / 3,631,532 B / `B/closeup_bust_2k.png` |
| hero 2K 2560×1440 | 11.45 s / 3,116,086 B / `A/hero_girl001_2k.png` | 11.91 s / 3,133,014 B / `B/hero_girl001_2k.png` |
| 合计（含导入/建材质） | 40.48 s | 43.83 s |

B 比 A 慢 6–13%（SSS + 8 张贴图）。日志：`A/render_log.json`、`B/render_log.json`、`A/render_stdout.txt`、`B/render_stdout.txt`。审图板：`review_face_AB.jpg`（3536×1498）、`review_bust_AB.jpg`（3128×1298）、`review_hero_AB.jpg`（3128×1856），均为 A | B | (B−A)×4（有符号，+128 中灰）全图 + 2× 脸裁切（hero 另加 2× 大腿皮肤裁切）。

## 5. 指标（`metrics.json`，由 `Pipeline/make_blender_skin_v2_board.py` 生成；单位 0–255）

全图（A vs B）：

| 图 | MAE | PSNR dB | changed>4 | changed>20 | max|Δchannel| | A→B 全图 Δluma |
|---|---:|---:|---:|---:|---:|---:|
| face | 0.3107 | 43.972 | 2.369% | 0.0549% | 88 | +0.104 |
| bust | 0.1351 | 48.118 | 0.987% | 0.0175% | 73 | +0.040 |
| hero | 0.0616 | 52.865 | 0.342% | 0.0027% | 52 | +0.013 |

ROI（框为 2560×1440 像素坐标，已在网格图核对；含少量发丝/暗边，绝对 std/p05 受其影响，A/B 同框可比）：

| 图 / ROI | 框 [x0,y0,x1,y1] | luma A→B（Δ） | std A→B（Δ） | p05 A→B | p95 A→B | luma≥250 % A→B | 饱和度均值 A→B（Δ） | ROI MAE / PSNR / >4% / >20% |
|---|---|---|---|---|---|---|---|---|
| face / `face_skin` | [640,940,1180,1280] | 181.51→182.82 (**+1.31**) | 36.29→35.84 (−0.45) | 107.0→108.3 (+1.29) | 209.9→208.3 (−1.58) | 0.000→0.000 | 0.1144→0.1286 (**+0.0142**) | 3.246 / 34.83 dB / 24.86% / 0.185% |
| face / `face_wide` | [560,820,1260,1320] | 150.81→151.77 (+0.96) | 63.59→63.87 (+0.28) | 9.15→9.65 (+0.50) | 206.75→206.75 (0.00) | 0.000→0.000 | 0.1652→0.1755 (+0.0103) | 2.811 / 34.32 dB / 21.87% / 0.518% |
| bust / `face_skin` | [800,250,1080,435] | 154.60→156.66 (**+2.06**) | 61.32→61.52 (+0.20) | 10.57→10.50 (−0.07) | 206.97→207.17 (+0.20) | 0.000→0.000 | 0.1543→0.1641 (+0.0098) | 3.149 / 34.46 dB / 23.92% / 0.280% |
| hero / `face_skin` | [1120,220,1260,340] | 130.88→131.36 (+0.47) | 75.90→76.00 (+0.09) | 7.64→7.51 (−0.13) | 209.57→209.36 (−0.21) | 0.000→0.000 | 0.1824→0.1872 (+0.0049) | 1.445 / 37.57 dB / 11.11% / 0.185% |
| hero / `thigh_skin` | [1165,840,1235,995] | 168.15→169.19 (**+1.04**) | 48.01→47.80 (−0.21) | 54.75→55.46 (+0.72) | 199.02→199.02 (0.00) | 0.000→0.000 | 0.1882→0.1918 (+0.0036) | 2.212 / 37.30 dB / 13.06% / 0.083% |

- 高光触白：所有皮肤 ROI `luma≥250` 均为 0%；全图 luma≥250 占比 A/B 相同（face 0.2255%、bust 0.116/0.116%、hero 0.0257%），来自头发/服装高光而非皮肤，无新增过曝。
- 参考核对：A vs 旧 blender-look 参考 MAE 0.0001、PSNR 88.13/90.45/89.44 dB、changed>4 0%、max|Δ| 1–5；B vs 旧参考 face MAE 0.3107 / bust 0.1351 / hero 0.0616。

## 6. 主观观察（只记录，判定留总控）

- **face 特写**：A 为均一平滑的浅粉（旧简化材质+占位法线+弱 SSS，塑料感明显）；B 脸颊/鼻/下巴出现细密皮肤纹理与正常毛孔起伏（2× 裁切可见，非 r1 的粗橙皮），明暗交界更柔、带血色（脸颊微红、唇色更饱和且有轻微湿润高光），鼻翼/唇线立体感增强；脸部整体提亮约 +1.3 luma、饱和度 +0.014，仍为白皙肤色，未出现油亮、蜡感或过曝。暗部/发丝遮挡区与 A 无明显色偏。
- **bust 特写**：差值仅落在脸部皮肤；B 脸比 A 更红润、有立体感，服装/护甲/头发/眼睛与 A 完全一致（对照干净）。
- **hero**：B 脸部在远景略暖；大腿皮肤在底色对齐后与 A 同调（Δluma +1.04、Δsat +0.0036），2× 裁切可见细微皮肤质感/毛孔，无 r1 的晒伤样红斑；护膝、袜、服装不变。
- **与 r1 对比**：r1 的脸部毛孔在 2× 裁切下偏粗（橙皮）；r2/r3 降法线强度后更接近真实皮肤；r2/r3 期间大腿发红发暗是 A/B 底色贴图不一致所致（已修正），不是 SSS 层问题（`_probe/diag` T1–T4 证实）。
- **遗留观感**：眼睛、头发仍是旧简化材质，与升级后的皮肤同框时反差更明显（按要求未改）；脸部亮度整体 +1.3～+2.1（特写/bust）与脸颊红润度是否合适，请总控审图定夺。

## 7. 缺口 / 未知 / 建议下一步

1. **底色贴图怪癖（需总控决策）**：`pilot_common.TextureLibrary.png('girl001_body00_d')` 因同名排序命中 `girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png`（mean RGB 199/163/153），基线 A 与旧 blender-look 参考一直用这张；而 UE SkinC/weak body MI 用 `T_girl001_body00_d`（mean RGB 228/173/157，已存 `textures/body00_d_ue_girl001.png`）。本轮 B 对齐 A 以便只测材质；是否修正 pilot 基线/改用 UE 底色（会整体提亮/暖化腿部，改变旧参考）是独立变量，未做。
2. **未接回 UE**：本轮只在 Blender Cycles 验证观感方向；UE 侧 `M_Char_Skin_CWeak` 已有同类节点与全部 8 张贴图，但 Blender pilot 之前未接；接回 UE 需另开实景 A/B（L_Main 灯光/PPV），参数映射需注意 Blender 版法线强度/油混合并非与 UE 标量一一对应。
3. **眼睛/头发未改**：仍基线，建议后续单独立项（眼睛 clear coat / 头发各向异性），不与本轮皮肤混测。
4. **参数取舍待确认**：`Tint` 未施加（保持 A 底色）；`Anisotropic=0.0`、`Subsurface Anisotropy=0.8`（任务单 “Anisotropy 0.8” 按 SSS 语境实现）；body SSS 0.85/0.0035、BloodStrength 0.05、Detail 0.24/0.16 为观感保守值，可按总控意见回调。
5. **body 上的 OilMask**：hero 大腿 ROI 对关闭 oil/coat 几乎无反应（诊断 MAE 5.00 vs 4.99），说明 OilMask 峰值基本不在大腿；肩/手臂等其它裸露部位未单独测。
6. 只测了 studio 3 点光 + 一个姿势/帧（frame 60）；未测其它光照/机位/角色/变体。

## 8. 改动文件与验证

- 代码（未 commit/push）：
  - `Pipeline/blender/pilot_common.py`：新增 `SKIN_V2_TEX_DIR / SKIN_V2_TEXTURES / SKIN_V2_PARAMS / is_skin_v2_slot() / build_skin_material_v2()`；`build_material()` 与 `build_materials_for_mesh()` 增加可选 kwargs（默认 `skin_v2=False`，旧路径不变）。
  - `Pipeline/blender/render_skin_v2_ab.py`（新）：A/B 单变体渲染脚本（场景同 `render_closeups.py` + hero 同 `pilot_render.py`；输出 PNG + `render_log.json`；支持 `--variant/--skin-v2/--tex-dir/--params-json/--params-file/--only/--device/--samples/--res`）。
  - `Pipeline/make_blender_skin_v2_board.py`（新）：`metrics.json` + `review_*_AB.jpg`。
- 证据（`Evidence/quality/2026-12-31-blender-skin-v2/`）：`A/`、`B/` 各 3 张 2560×1440 PNG + `render_log.json` + `render_stdout.txt`；`B_r1/ B_r2/ B_r3/` 调参历史；`textures/`（15 PNG + `manifest.json`）；`review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`；`metrics.json`；`board_stdout.txt`；`investigation.md`；本文件；`_probe/`（探针、网格图、ROI 裁切、诊断渲染 T1–T4、`metrics_dump.txt`）。
- 未改 `docs/`、未改 UE C++/资产、未 commit/push。
- 验证：`_probe/test_build.py` 干跑三皮肤槽 78 节点/8 贴图/`RANDOM_WALK_SKIN`，eye/hair/shadow 不命中；A 重渲对旧参考 MAE 0.0001；B 渲染日志中 3 皮肤槽 `RANDOM_WALK_SKIN`、其余槽节点数与 A 相同；三张审图板与 ROI 裁切已人工查看。
