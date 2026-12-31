# Blender AI 放大皮肤贴图 4K 对照报告（A=当前 v2 1K vs B=AI 4× 4K，均 skin_v2）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（基线 HEAD `58477f3`；代码 `Pipeline/blender/render_ai_upscale_ab.py`、`Pipeline/blender/make_blender_ai_upscale_board.py`，证据 `Evidence\quality\2026-12-31-blender-ai-upscale\`，本报告随文档提交推送）。
总控会话：`ses_d3654b110ffdQJEU91uWXBzmfB`；worker：`ses_d3553e1acffeiv43b028z6jVtn`。
问题：用户想看「AI 把皮肤贴图放大到 4K 后在 Blender 渲染里效果如何」。唯一变量 = 皮肤 albedo 贴图（A 当前 v2 1K vs B AI 4× 4K）；材质/场景/灯光/机位/pose/frame/采样完全相同，A/B 都用 skin_v2 材质。

## 1. 结果摘要

- 工具：**Real-ESRGAN ncnn Vulkan Windows（release v0.2.5.0 / 20220424）**，仓库外安装 `D:\tools\realesrgan-ncnn-vulkan\`；模型 **`realesrgan-x4plus-anime`**；GPU = AMD Radeon RX 9070 XT（Vulkan）。face/body albedo 1024×1024 → **4096×4096**，单张 wall 2.16 s / 2.24 s，exit 0。
- B 确实加载 AI 4K 贴图：`B/render_log.json` 记录三个皮肤槽 `SK2 DiffuseTex` 尺寸 **[4096, 4096]**（路径 `ai-upscale/B_textures/…`）；A 为 **[1024, 1024]**（路径 `skin-v2/textures/…`）。其余 12 张 v2 贴图 A/B 字节级相同；材质节点/相机/bbox 完全一致。
- 6 张 2K 渲染全部成功（exit 0）：A 总 44.47 s（face 16.58 / bust 14.55 / hero 12.26）；B 总 46.09 s（face 17.13 / bust 15.16 / hero 12.35），2560×1440 128spp HIP frame 60。
- 渲染差异**很小但可测**：全图 face MAE 0.0512 / PSNR 56.70 dB（changed>4 = 0.063%）；bust 0.0219 / 61.32 dB；hero 0.0114 / 66.08 dB。差异集中在脸部皮肤（差值图仅唇线/鼻孔/脸颊微亮）。
- 脸部纯皮肤 ROI（face 特写 `[700,1060,1160,1270]`）：MAE 0.658 / PSNR 44.13 dB / changed>4 1.28%；**高频能量 B/A = 1.104**（hp_rms σ=2：3.421→3.778；Laplacian RMS 比值 1.076）；Δluma +0.093；**Δsat −0.0045**（0.1326→0.1281，约 −3.4% 相对值，略微去饱和）；luma≥250 0%→0%。bust 纯皮肤 ROI 高频 B/A = 1.057；hero 大腿/脸部高频 B/A = 1.000 / 0.998（基本无变化）。
- **结论（记录，判定留总控）**：AI 4× albedo 在 2K 渲染里带来可测但轻微的皮肤高频锐化（纯皮肤 ROI +10.4% 脸特写 / +5.7% bust）与唇线/鼻孔边缘更清晰，同时因 AI 重建有轻微去饱和；在 hero 全身景别几乎不可见（大腿 changed>4 = 0%）。贴图层面的 AI 4K 提升远大于渲染层面的可见收益（4K 贴图在 2K 画面中被缩小采样）。
- 一致性：A（重渲）与上一轮 skin-v2 `B/` 参考：face MAE 0.0002 / PSNR 82.8 dB、bust 0.0002 / 79.2 dB、hero 0.0001 / 89.9 dB（changed>4 = 0 / 0.0005 / 0%）。

## 2. 工具 / 模型 / 命令

| 项 | 值 |
|---|---|
| 工具 | Real-ESRGAN ncnn Vulkan，release `v0.2.5.0`，资产 `realesrgan-ncnn-vulkan-20220424-windows.zip`（45,474,481 B，下载 37.3 s，zip SHA256 `ABC02804E17982A3BE33675E4D471E91EA374E65B70167ABC09E31ACB412802D`） |
| 安装位置（仓库外） | `D:\tools\realesrgan-ncnn-vulkan\`（`realesrgan-ncnn-vulkan.exe` 6,161,408 B；models：`realesrgan-x4plus-anime` 8,943,500 B、`realesrgan-x4plus`、`realesr-animevideov3` x2/x3/x4） |
| GPU / Vulkan | AMD Radeon RX 9070 XT，Vulkan apiVersion 1.4.367（`vulkaninfo --summary`） |
| 模型选择 | 256×256 两块裁切（脸颊/唇、眼睑/睫毛）对比 `x4plus-anime` vs `x4plus`：两者均 exit 0（~2.2–2.3 s）、无块状伪影；anime 边缘更锐、渐变更干净 → 选 **`realesrgan-x4plus-anime`**（`x4plus` 仅试跑） |
| 正式命令（face） | `realesrgan-ncnn-vulkan.exe -i <skin-v2/textures>\face01_d.png -o _work\full_face.png -n realesrgan-x4plus-anime -s 4 -f png` → 2.16 s，exit 0 |
| 正式命令（body） | `realesrgan-ncnn-vulkan.exe -i <skin-v2/textures>\body00_d.png -o _work\full_body.png -n realesrgan-x4plus-anime -s 4 -f png` → 2.24 s，exit 0 |
| 备选方案 | 未启用（本机无 torch/onnxruntime/realesrgan；ncnn Vulkan 一次成功） |

## 3. 贴图（`textures/` + `B_textures/`）

| 文件 | 尺寸 | 模式 | 字节 | SHA256 | 说明 |
|---|---|---:|---:|---|---|
| `textures/ai4x_face01_d.png` | 4096×4096 | RGBA | 4,895,623 | `66a89d14705c1c452262af9743cb8813921df70e1d8b6c57ba8f824635f404c5` | 源 `skin-v2/textures/face01_d.png`（1024²，SHA `0cc98ac5…`）= A 实际加载文件 |
| `textures/ai4x_body00_d.png` | 4096×4096 | RGBA | 4,729,972 | `0ad33e9af20bf5fab6b6d518f94bdbfc384a757a04abca1f896f1b03a8fb1794` | 源 `skin-v2/textures/body00_d.png`（1024²，SHA `2d601502…`，= girl001_01 副本，v2 材质实际加载版） |
| `B_textures/face01_d.png` | 4096×4096 | RGBA | 4,895,623 | 同 `ai4x_face01_d.png` | B 渲染 albedo |
| `B_textures/body00_d.png` | 4096×4096 | RGBA | 4,729,972 | 同 `ai4x_body00_d.png` | B 渲染 albedo |
| `B_textures/` 其余 12 张 | 同 v2 | — | — | A==B 逐字节相同 | `B_textures/manifest.json` 断言通过 |

- albedo 源选择依据：`pilot_common.build_skin_material_v2()` 固定读 `skin-v2/textures/{face01_d,body00_d}.png`（见 `investigation.md` §1.2）；`body00_d_ue_girl001.png`（UE 原 MI 较亮版）不被 v2 材质加载，未放大。
- AI 输出缩回 1024 与源比较（`textures/ai_upscale_manifest.json`）：face MAE 1.254、mean RGB 173.61/128.57/118.25 → 172.53/128.93/119.03；body MAE 1.449、199.01/162.72/153.34 → 198.26/163.27/154.59（AI 重建略去饱和，未做手工调色）；alpha 254–255（材质未接 Alpha）。
- 4K 1:1 目视（`_work/face_4k_1to1_compare.jpg`）：AI 4× 的睫毛线/眼睑边缘比 Bicubic 4× 明显更锐利，无块状伪影。

## 4. 渲染条件与耗时（`A/`、`B/` 各 3 张 2560×1440 PNG + `render_log.json` + `render_stdout.txt`）

条件：Blender 5.2.6 LTS，Cycles HIP → GPU（RX 9070 XT），128 spp，adaptive 0.02，OIDN，2560×1440，frame 60，AgX + Medium High Contrast；world 0.55、hero 3 点光 + top、ground z=0、girl001_body `rot_z=−90°`、pose `girl001_ui_login01` frame 60；相机 face 85mm d=1.25 az14 el1 z_frac 0.09746、bust 50mm d=1.25 az18 el2 z_frac 0.21378、hero 55mm d=5.0228 az28 el5 fill 0.86；A/B 的 bbox、相机、材质节点逐项一致（`metrics.json.condition_check`）。

| 图 | A（v2 1K albedo）耗时 / 字节 | B（AI 4× 4K albedo）耗时 / 字节 | exit |
|---|---|---|---:|
| face 特写 `A|B/closeup_face_2k.png` | 16.58 s / 3,198,008 B | 17.13 s / 3,198,124 B | 0 / 0 |
| bust 特写 `A|B/closeup_bust_2k.png` | 14.55 s / 3,632,058 B | 15.16 s / 3,631,455 B | 0 / 0 |
| hero `A|B/hero_girl001_2k.png` | 12.26 s / 3,132,895 B | 12.35 s / 3,132,868 B | 0 / 0 |
| 合计（含导入/建材质） | 44.47 s | 46.09 s | 0 / 0 |

审图板：`review_face_AB.jpg`（3656×2376，814,212 B；A|B|(B−A)×4 全图 + face 2× + cheek/nose/lips 3×）、`review_bust_AB.jpg`（3128×1916，632,859 B；+ face 2× / 3×）、`review_hero_AB.jpg`（3128×2942，646,029 B；+ face 2× / 3× + thigh skin 2× / 3×）。

## 5. 指标（`metrics.json`，0–255；B−A 有符号 ×4 差分板中灰=128）

全图：

| 图 | MAE | PSNR dB | changed>4 | changed>20 | max|Δch| | 全图 Δluma | 全图 Δsat | 全图 luma≥250 A→B |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| face | 0.0512 | 56.703 | 0.0627% | 0.0028% | 57 | +0.005 | −0.00048 | 0.2255%→0.2255% |
| bust | 0.0219 | 61.316 | 0.0228% | 0.0006% | 41 | +0.002 | −0.00021 | 0.1158%→0.1158% |
| hero | 0.0114 | 66.081 | 0.0021% | 0.0000% | 22 | +0.003 | −0.00007 | 0.0257%→0.0257% |

皮肤 ROI（框 2560×1440 像素坐标；`*_pure` 为避开头发/暗边的纯皮肤框，用于高频与色彩统计）：

| 图 / ROI | 框 | luma A→B（Δ） | std A→B（Δ） | p05→p95 A→B | 饱和度 A→B（Δ） | luma≥250 | MAE / PSNR / >4% / >20% | 高频 hp_rms(σ2) A→B（B/A） | Laplacian RMS B/A |
|---|---|---|---|---|---|---|---|---|---|
| face / face_skin | [640,940,1180,1280] | 182.82→182.87 (+0.052) | 35.84→35.92 (+0.075) | 108.3/208.3 → 108.0/208.3 | 0.1286→0.1248 (−0.0038) | 0%→0% | 0.535 / 45.58 dB / 0.81% / 0.056% | 4.839→5.011 (**1.036**) | 1.033 |
| face / face_wide | [560,820,1260,1320] | 151.77→151.81 (+0.038) | 63.87→63.89 (+0.021) | 9.65/206.75 → 9.57/206.74 | 0.1755→0.1719 (−0.0036) | 0%→0% | 0.434 / 47.33 dB / 0.49% / 0.029% | 6.406→6.477 (1.011) | 1.009 |
| face / **face_skin_pure** | [700,1060,1160,1270] | 188.95→189.04 (+0.093) | 32.15→32.31 (+0.155) | 130.2/207.9 → 129.5/207.8 | 0.1326→0.1281 (**−0.0045**) | 0%→0% | **0.658 / 44.13 dB / 1.28% / 0.079%** | 3.421→3.778 (**1.104**) | **1.076** |
| bust / face_skin | [800,250,1080,435] | 156.67→156.71 (+0.046) | 61.52→61.56 (+0.048) | 10.64/207.17 → 10.44/207.03 | 0.1641→0.1605 (−0.0036) | 0%→0% | 0.492 / 47.27 dB / 0.69% / 0.017% | 7.025→7.193 (1.024) | 1.023 |
| bust / **face_skin_pure** | [850,275,1050,420] | 177.91→178.00 (+0.089) | 37.83→37.92 (+0.086) | 107.0/206.7 → 107.0/206.7 | 0.1421→0.1376 (**−0.0045**) | 0%→0% | **0.643 / 45.65 dB / 1.18% / 0.024%** | 5.903→6.239 (**1.057**) | 1.055 |
| hero / face_skin | [1120,220,1260,340] | 131.36→131.40 (+0.043) | 76.00→75.98 (−0.023) | 7.51/209.36 → 7.65/209.39 | 0.1872→0.1853 (−0.0020) | 0%→0% | 0.259 / 50.80 dB / 0.29% / 0% | 18.112→18.080 (0.998) | 0.996 |
| hero / thigh_skin | [1165,840,1235,995] | 169.19→169.27 (+0.083) | 47.80→47.81 (+0.016) | 55.46/199.02 → 55.50/198.67 | 0.1918→0.1866 (−0.0052) | 0%→0% | **0.569 / 49.73 dB / 0.00% / 0%** | 7.150→7.149 (1.000) | 1.000 |

- 高光触白：所有 ROI luma≥250 均为 0%；全图占比 A=B，无新增过曝。max|Δch| 在皮肤 ROI：face 50、bust 40、hero face 22、hero thigh **4**（大腿最大通道差仅 4/255，无 >4 像素）。
- 一致性：A vs 上一轮 skin-v2 `B/`：face 0.0002/82.82 dB、bust 0.0002/79.24 dB、hero 0.0001/89.90 dB（changed>4 0 / 0.0005 / 0%）；B vs 上一轮 `B/`：face 0.0513/56.69 dB、bust 0.0218/61.38 dB、hero 0.0114/66.08 dB。

## 6. 主观观察（只记录，判定留总控）

- **face 特写 3× 裁切（cheek/nose/lips）**：A 的唇线、鼻孔边缘略糊（1K albedo）；B 唇线/鼻孔边缘更清晰利落，唇色略更实，脸颊肤色略冷/略去饱和（与 Δsat −0.0045 一致）；皮肤微起伏（来自法线/粗糙度/毛孔层，未改）两者一致。差值 ×4 板仅在唇线、鼻孔、脸颊边缘出现细线/淡色块，无成片变化、未见块状拼接缝。
- **bust 特写 2×/3×**：同方向，B 嘴唇与鼻尖轮廓略锐、肤色略冷；脸部以外（头发/服装/眼睛）差值板全灰（无变化）。
- **hero**：整图与 2×/3× 脸部、大腿裁切 A/B 几乎不可分辨；大腿 ROI 最大通道差 4/255、changed>4 = 0%、高频比 1.000（body 贴图细节在远景被缩掉）。
- **贴图本身**：AI 4K 在 1:1 下明显比 Bicubic 更锐（睫毛线/眼睑边缘）；缩回 1024 后与源相比略去饱和（face MAE 1.25、body 1.45）。

## 7. 验收表（PASS / FAIL / SKIP / BLOCKED）

| 项 | 结果 | 证据 |
|---|---|---|
| 找到并跑通 AI 放大工具（≤10 步） | **PASS** | Real-ESRGAN ncnn Vulkan v0.2.5.0，Vulkan RX 9070 XT，试跑 + 全图 exit 0（§2） |
| AI 4× albedo 输出（face + body 各 4096×4096，唯一文件名） | **PASS** | `textures/ai4x_face01_d.png`、`ai4x_body00_d.png`、`ai_upscale_manifest.json` |
| albedo 源为 v2 实际加载版本并记录 | **PASS** | `investigation.md` §1.2；`B/render_log.json::diffuse_images` 4096² vs A 1024² |
| 唯一变量（仅 albedo 替换；其余 12 贴图字节相同） | **PASS** | `B_textures/manifest.json`（12 same / 2 swap）；`metrics.json.condition_check` |
| A/B 三机位 2K 渲染（同场景/相机/pose/frame/128spp HIP） | **PASS** | 6/6 PNG 2560×1440，exit 0；耗时 A 44.47 s / B 46.09 s（§4） |
| A 与上一轮 v2 B 参考一致 | **PASS** | MAE 0.0001–0.0002、PSNR 79.2–89.9 dB（§5） |
| 审图板 3 张（A|B|B−A×4 + 2×/3× 裁切）与 metrics.json | **PASS** | `review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`、`metrics.json`、`board_stdout.txt` |
| 4K albedo 在 2K 渲染中有可见大改观 | **记录：差异轻微** | face 纯皮肤高频 +10.4%，hero 大腿 0%>4；判定留总控 |
| 法线/粗糙度/Detail/Blood/Oil/Pore 也 AI 放大 | **SKIP** | 本轮按任务只换 albedo |
| UE 底色 `body00_d_ue_girl001.png` 放大 / 接回 UE / 改 docs | **SKIP / BLOCKED（按约束）** | 未做；未 commit/push |
| 仓库外工具目录 | **PASS** | `D:\tools\realesrgan-ncnn-vulkan\`（不入库） |

## 8. 缺口 / 建议下一步

1. 本轮只放大 albedo：Normal/RoughC/Blood/Detail/OilMask/Pore/FinePore 仍是 1K/512 原图。从结果看，皮肤观感的大头在法线/粗糙度层（v2 已接线），如果目标是「AI 放大让皮肤更精细」，下一步应放大 **NormalTex（face/body）+ Pore/FinePore（512→2048）+ RoughC/Detail/Blood/Oil**，而不是只放大 albedo。
2. `body00_d_ue_girl001.png`（UE MI 底色，较亮）未放大；若后续接 UE 或用 UE 底色，需要单独放大并在 B 中替换（本轮 A/B 只对 v2 实际加载版）。
3. 4K 贴图在 2K 渲染中被缩小采样，收益被压缩；若目标工况是 4K 输出或脸部特写更近的机位，AI albedo 的收益可能更明显（未测）。
4. 未测 ncnn 分块接缝量化、未做 x4plus 整图对照；未测 UE 侧导入/BC 压缩/流送；未做 4K 贴图显存/加载耗时单独拆分（B 总耗时 +1.6 s 含读图）。
5. 未做任何调色/锐化后处理以凑效果；AI 重建带来的轻微去饱和（Δsat ≈ −0.004）原样保留并记录。

## 9. 改动文件与验证

- 代码（仓库内新增，未 commit/push）：
  - `Pipeline/blender/render_ai_upscale_ab.py`：A/B 渲染脚本（双端 `skin_v2=True`，`--variant/--outdir/--tex-dir/--device/--samples/--res/--frame/--only`，记录 `diffuse_images` 实际加载路径/尺寸）。
  - `Pipeline/make_blender_ai_upscale_board.py`：生成 `metrics.json` + 3 张 `review_*_AB.jpg`。
- 证据（`Evidence/quality/2026-12-31-blender-ai-upscale/`）：
  - `A/`、`B/`：各 3 张 2560×1440 PNG + `render_log.json` + `render_stdout.txt`；
  - `textures/ai4x_face01_d.png`、`textures/ai4x_body00_d.png`、`textures/ai_upscale_manifest.json`；
  - `B_textures/`（14 贴图 + `manifest.json`）；
  - `review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`、`metrics.json`、`board_stdout.txt`；
  - `investigation.md`、`report.md`；
  - `_work/`（工具试跑裁切与对比图、`full_face/full_body.png`、`prep_b_textures.py`、`dump_metrics.py`、`metrics_dump.txt`）。
- 仓库外：`D:\tools\realesrgan-ncnn-vulkan\`（工具+模型，未入仓库）。
- 未改 `docs/`、未改 UE C++/资产、未 commit/push；工作区原有未提交的 UE v2d 改动保持原样。
- 验证：`render_ai_upscale_ab.py` 两次 exit 0；`render_log.json` 实证 A 载入 1024² / B 载入 4096² albedo 且节点/相机/bbox 一致；`B_textures/manifest.json` 12 张非 albedo 贴图 A/B sha256 相同；三张审图板已人工查看。

## 10. 总控审图与判定（2026-12-31）

- 总控实际查看了 `review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`：A/B 全图几乎相同；2×/3× 脸部 B 唇线、鼻孔边缘略锐、肤色略去饱和，diff 面板仅鼻/唇/眼周边缘细线；hero 全身几乎不可见；无过曝、破图、块状拼接。
- 判定：**轻微可测正向，但 2K 渲染/游戏距离下不可见 → 暂不单独保留为候选**；AI 贴图放大方向允许再做 1 轮对照（放大 NormalTex + Pore/FinePore + RoughC/Detail/Blood/OilMask，其余不变），若仍不可见则停止该方向，说明 AI 4K 只能作为方案 A 的补充而非主要提升手段。
- 未测/缺口：法线/粗糙度/Detail/Blood/Oil/Pore 未放大；`body00_d_ue_girl001.png`（UE 底色）未放大；未测 4K 输出机位；未接 UE；未测 UE 导入/BC 压缩/流送；未量化 ncnn 分块接缝；未做任何调色/锐化后处理。

### QUALITY 一行记录

`Blender skin_v2 + AI 4× albedo | 2560×1440 128spp HIP frame60 | 唯一变量 albedo 1024²→4096² | A/B: Evidence/quality/2026-12-31-blender-ai-upscale/ | A 44.47s / B 46.09s，6/6 exit 0 | face MAE 0.0512/PSNR 56.70dB，皮肤 ROI 高频 +10.4% / bust +5.7% / hero 1.000，总控审图仅边缘略锐、全身不可见 → 暂不保留候选，允许放大法线/粗糙度层再对照 1 轮`
