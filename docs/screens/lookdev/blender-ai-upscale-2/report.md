# Round AI-upscale-2 报告：全部皮肤贴图 AI 4× 放大后的 Blender A/B 对照

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（基线 HEAD `75ba020`；脚本提交 `2c3a692`；本报告/审图/证据随文档提交入库）。证据目录 `Evidence\quality\2026-12-31-blender-ai-upscale-2\`。总控 `ses_d3654b110ffdQJEU91uWXBzmfB`。
背景：第 1 轮只放大 albedo（face 皮肤 ROI 高频 B/A 1.104、bust 1.057、hero 1.000），总控审图认为仅唇/鼻孔略锐、全身不可见，允许再做 1 轮：放大 Normal / Pore / FinePore / RoughC / Detail / Blood / OilMask 后再对照，仍不可见则停止该方向。

## 1. 结果摘要

- 本轮用同一工具（`D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe`，模型 `realesrgan-x4plus-anime`，`-s 4 -f png`）把**除 albedo 外全部 12 张**皮肤贴图放大 4×（1024→4096、512→2048），全部 exit 0（单张 1.06–2.55 s，合计 21.23 s）；albedo 复用第 1 轮 AI 4K（SHA 不变）。法线 6 张按 DirectX 解码→单位长度归一化→重编码（RGBA/RGB 模式与原名不变）；灰度蒙版 5 张保持 L；Detail 保持 RGB。
- B 贴图目录 `B_textures/` 的 14 张全部为 AI 版（`B_textures/manifest.json`：14/14 changed；与 A 仅这 14 张贴图不同，材质参数/场景/相机/pose/采样全同）；`A|B/render_log.json::diffuse_images` 实证 A 载入 1024²/512²、B 载入 **4096²/2048²**（8 个 `SK2 *` 节点逐项列出）。
- 6 张 2560×1440 128spp HIP frame 60 渲染全部 **exit 0**：A 总 49.28 s（face 18.51 / bust 15.64 / hero 13.92）；B 总 51.76 s（face 19.53 / bust 16.68 / hero 12.52）。
- **全部皮肤贴图 AI 4× 后，2K 渲染差异仍然轻微**：全图 face MAE 0.1087 / PSNR 52.36 dB（changed>4 0.347%）；bust 0.0525 / 55.27 dB；hero 0.0196 / 61.90 dB。脸部纯皮肤 ROI：MAE 1.20 / PSNR 41.32 dB / changed>4 3.75%，Δluma **−0.455**，Δsat **−0.0026**，高频 hp_rms B/A **1.080**（Laplacian 1.033）——与第 1 轮只换 albedo（1.104 / 1.076）同量级甚至略低；bust 纯皮肤高频 1.047（第 1 轮 1.057）；**hero 大腿 MAE 0.92 / changed>4 0.055% / 高频 0.992（略降）**，脸部高频 1.001。所有 ROI luma≥250 占比 0%→0%，无新增过曝。
- 法线贴图 AI 放大本身有副作用（已记录、未修正）：Pore/FinePore 归一化后 XY 方差下降 10–20%、平均 G 上移 +2.5～+4/255；`face_skin_n`（源近平坦）XY 方差 0.0537→0.0068、99.4% 像素 G>128（几乎被 AI 抹平）。蒙版/Detail 缩回源尺寸后平均漂移均 <3/255（最大 face_detail +2.41）。
- A 重渲与上一轮 skin-v2 `B/` 参考：face MAE 0.0001 / PSNR 88.14 dB、bust 0.0003 / 78.80 dB、hero 0.0001 / 90.37 dB（changed>4 = 0 / 0.0005 / 0%）。
- **结论（记录，判定留总控）**：两轮合并看，把 albedo + Normal + Pore/FinePore + RoughC + Detail + Blood + OilMask 全部 AI 4× 后，2K 渲染仍无实质可见提升（脸部纯皮肤高频 +8.0%，低于第 1 轮 +10.4%；hero 大腿高频 −0.8%、仅极微弱变暗变冷）；同时法线 AI 放大还引入方差下降/G 偏置。按「仍不可见则停止该方向」口径，建议**停止 AI 贴图放大方向**。

## 2. 工具 / 模型 / 命令

| 项 | 值 |
|---|---|
| 工具 | Real-ESRGAN ncnn Vulkan Windows（`D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe`，release v0.2.5.0 / 20220424 包，第 1 轮已装） |
| 模型 / 参数 | `realesrgan-x4plus-anime`，`-s 4 -f png` |
| 命令（每张非 albedo 贴图） | `realesrgan-ncnn-vulkan.exe -i <skin-v2/textures>\<name>.png -o _work\ai_raw\<name>_raw.png -n realesrgan-x4plus-anime -s 4 -f png`（`_work/upscale_all.py` 批量执行，exit 0 × 12） |
| 后处理 | 法线：DirectX `v=u8/255*2−1` → `v/|v|` → `(v*0.5+0.5)*255` round，alpha=255，不翻绿，保持 RGBA/RGB；灰度蒙版：raw RGBA→L，保持 L；Detail：raw RGBA→RGB |
| albedo | 复用第 1 轮 `ai4x_face01_d.png`（SHA `66a89d14…`）、`ai4x_body00_d.png`（SHA `0ad33e9a…`），拷入本轮 `textures/`，SHA 不变 |

## 3. 贴图清单（`textures/` 14 张 35,151,400 B；`manifest.json` 含完整 SHA256/尺寸/字节/处理）

| 源文件（v2） | AI 输出（textures/） | 尺寸 / 模式 | 字节 | 输出 SHA256 | 处理 |
|---|---|---|---:|---|---|
| `face01_d.png` | `ai4x_face01_d.png` | 4096² RGBA | 4,895,623 | `66a89d14705c1c452262af9743cb8813921df70e1d8b6c57ba8f824635f404c5` | 复用第 1 轮 AI 4K |
| `body00_d.png` | `ai4x_body00_d.png` | 4096² RGBA | 4,729,972 | `0ad33e9af20bf5fab6b6d518f94bdbfc384a757a04abca1f896f1b03a8fb1794` | 复用第 1 轮 AI 4K |
| `face_skin_n.png` | `ai4x_face_skin_n.png` | 4096² RGBA | 2,005,004 | `a86829d27b4d297cd067f674ea78c246e13c98d0ef77059d16be7c0e272c7416` | AI 4× + 法线归一化（2.03 s） |
| `body00_n.png` | `ai4x_body00_n.png` | 4096² RGBA | 3,422,195 | `9ac14166be64e02d72407d69aa1c2ca669eed880b83ef9090c615033b091894a` | AI 4× + 法线归一化（2.16 s） |
| `face_blood_r.png` | `ai4x_face_blood_r.png` | 4096² L | 1,044,403 | `766ed2fe73fdb65dd36a229870fd5a5ce9945bc26f8d4cc40ca3dc4c3dfee92c` | AI 4× → L（2.55 s） |
| `body_blood_r.png` | `ai4x_body_blood_r.png` | 2048² L | 406,202 | `fc8986e498d8223a55b8baea1780e783a79cfc05baa63c8a129a7ddf32533b5b` | AI 4× → L（1.38 s） |
| `face_detail_d.png` | `ai4x_face_detail_d.png` | 4096² RGB | 950,627 | `2d022713e75d9806517e1860f5a18ce9d77098069d4f2f0abb4ff7adc5baae04` | AI 4× → RGB（2.11 s） |
| `face_roughc_weak_r.png` | `ai4x_face_roughc_weak_r.png` | 4096² L | 814,042 | `678cc6a035f7e0ce5ed4cb163415a3a5a253510b5c980d5e3bc796266e7a746f` | AI 4× → L（2.18 s） |
| `body_roughc_weak_r.png` | `ai4x_body_roughc_weak_r.png` | 2048² L | 275,300 | `b2d9ad9379423b22486ba72256adb436e6109d52ba5a043fe6fdffed53130c71` | AI 4× → L（1.06 s） |
| `oilmask_r.png` | `ai4x_oilmask_r.png` | 4096² L | 688,017 | `c61dfef16137e79da7af0fc57078e8c37ba722a120cc53d2714c9c0ebfaff8cf` | AI 4× → L（2.02 s） |
| `face_pore_n.png` | `ai4x_face_pore_n.png` | 2048² RGB | 4,108,670 | `b77d6d84890743135a901fa8f8452b085f788dd5df9349a358d671a6f7ab7a0e` | AI 4× + 法线归一化（1.22 s） |
| `body_pore_n.png` | `ai4x_body_pore_n.png` | 2048² RGB | 3,122,373 | `936277d6395c2459f72ebd0a900181003f1b278d46d968fa1ed24da8ad958a42` | AI 4× + 法线归一化（1.64 s） |
| `face_porefine_n.png` | `ai4x_face_porefine_n.png` | 2048² RGB | 4,802,390 | `611001c9a0d157eaab1fc29a0861dc1f8957487d4f4a2f85728ccbf1f17c9d19` | AI 4× + 法线归一化（1.45 s） |
| `body_porefine_n.png` | `ai4x_body_porefine_n.png` | 2048² RGB | 3,886,582 | `5d9f1606433a51395a2d67c7042db8087801ea92c634fa67996e85eb459fc371` | AI 4× + 法线归一化（1.43 s） |

### 法线归一化统计（`textures/manifest.json::files[].normal_stats`，DirectX 约定 R=X,G=Y,B=Z，不翻绿）

| 贴图 | 源 xy_std → 归一化后 xy_std | 平均长度 源 → AI raw → 归一化后 | 平均 G（u8）源 → 后 | G>128 占比 源 → 后 |
|---|---|---|---|---|
| `face_skin_n` | 0.0537 → **0.0068** | 1.0007 → 1.0002 → 1.0002 | 127.50 → 129.55 | 0.442 → **0.994** |
| `body00_n` | 0.0789 → 0.0758 | 0.9940 → 1.0038 → 1.0006 | 126.91 → 127.78 | 0.330 → 0.413 |
| `face_pore_n` | 0.1525 → 0.1377 | 1.0001 → 1.0209 → 1.0002 | 127.50 → 131.43 | 0.479 → 0.570 |
| `body_pore_n` | 0.1080 → 0.0943 | 1.0002 → 1.0094 → 1.0004 | 127.50 → 130.01 | 0.465 → 0.556 |
| `face_porefine_n` | 0.1585 → 0.1366 | 1.0001 → 1.0204 → 1.0002 | 127.50 → 131.13 | 0.478 → 0.558 |
| `body_porefine_n` | 0.1194 → 0.0952 | 1.0002 → 1.0100 → 1.0004 | 127.50 → 131.11 | 0.472 → 0.595 |

- 记录（未修正）：Pore/FinePore XY 方差降 10–20%、G 偏置 +2.5～+4/255；`face_skin_n` 近平坦源被 AI 抹平（xy_std 0.0537→0.0068）。蒙版/Detail 缩回源尺寸漂移（`vs_src`）：face_detail Δmean (+2.41,+2.16,+2.38)/MAE 2.33；face_roughc +1.96/2.88；body_roughc +1.44/2.55；oilmask −0.96/1.37；face_blood −0.56/1.21；body_blood +0.07/1.30 —— **|Δmean| 全部 <3/255，无 >3 触发项**。

## 4. 唯一变量与条件核对

- A = `Evidence/quality/2026-12-31-blender-skin-v2/textures`（14 张 1024²/512 原版）；B = `Evidence/quality/2026-12-31-blender-ai-upscale-2/B_textures`（14 张 AI 版；`B_textures/manifest.json` 14/14 changed，albedo=第 1 轮、其余 12 张=本轮）。
- 渲染复用 `Pipeline/blender/render_ai_upscale_ab.py`（A/B 均 `skin_v2=True`，`--tex-dir` 分别指向 A/B 目录；材质 `SKIN_V2_PARAMS` 不变）。`metrics.json.condition_check`：`same_bbox=true, same_cameras=true, same_material_nodes=true`；`A_loaded_textures` 全部 1024²/512²（skin-v2/textures），`B_loaded_textures` 全部 4096²/2048²（ai-upscale-2/B_textures）。
- 场景：Blender 5.2.6 LTS / Cycles HIP → GPU（RX 9070 XT）/ 128 spp / adaptive 0.02 / OIDN / 2560×1440 / frame 60 / AgX Medium High Contrast / world 0.55 / hero 3 点光 + top / ground z=0 / `rot_z=−90°`；相机 face 85mm d=1.25 az14 el1、bust 50mm d=1.25 az18 el2、hero 55mm d=5.0228 az28 el5 fill 0.86（与第 1 轮/ skin-v2 相同）。

## 5. 渲染耗时 / exit / 文件大小

| 图 | A（原版贴图）耗时 / 字节 | B（全皮肤 AI 4×）耗时 / 字节 | exit |
|---|---|---|---:|
| face `A|B/closeup_face_2k.png` | 18.51 s / 3,197,887 B | 19.53 s / 3,187,620 B | 0 / 0 |
| bust `A|B/closeup_bust_2k.png` | 15.64 s / 3,630,934 B | 16.68 s / 3,626,561 B | 0 / 0 |
| hero `A|B/hero_girl001_2k.png` | 13.92 s / 3,132,873 B | 12.52 s / 3,129,598 B | 0 / 0 |
| 合计（含导入/建材质） | 49.28 s | 51.76 s | 0 / 0 |

日志：`A/render_log.json`、`B/render_log.json`、`A/render_stdout.txt`、`B/render_stdout.txt`。审图板：`review_face_AB.jpg`（3656×2376，868,660 B）、`review_bust_AB.jpg`（3128×1916，668,612 B）、`review_hero_AB.jpg`（3128×2942，669,721 B），均为 A | B | (B−A)×4 + 与第 1 轮相同的 2×/3× 裁切。

## 6. 指标（`metrics.json`，0–255；ROI 与第 1 轮完全相同）

全图：

| 图 | MAE | PSNR dB | changed>4 | changed>20 | max\|Δch\| | 全图 Δluma | 全图 luma≥250 A→B |
|---|---:|---:|---:|---:|---:|---:|---|
| face | 0.1087 | 52.356 | 0.3474% | 0.0031% | 53 | −0.017 | 0.2255%→0.2255% |
| bust | 0.0525 | 55.273 | 0.2176% | 0.0008% | 45 | −0.013 | 0.1158%→0.1159% |
| hero | 0.0196 | 61.898 | 0.0222% | 0.0000% | 26 | −0.009 | 0.0257%→0.0257% |

皮肤 ROI：

| 图 / ROI | 框 | luma A→B（Δ） | std A→B（Δ） | p05/p95 A→B | 饱和度 A→B（Δ） | luma≥250 | MAE / PSNR / >4% / >20% | 高频 hp_rms A→B（B/A） | Laplacian B/A |
|---|---|---|---|---|---|---|---|---|---|
| face / face_skin | [640,940,1180,1280] | 182.82→182.63 (−0.184) | 35.84→35.98 (+0.138) | 108.3/208.3 → 107.0/207.9 | 0.1286→0.1259 (−0.0027) | 0%→0% | 1.047 / 42.40 dB / 2.69% / 0.063% | 4.839→4.966 (**1.026**) | 1.019 |
| face / face_wide | [560,820,1260,1320] | 151.77→151.57 (−0.194) | 63.87→63.85 (−0.017) | 9.65/206.75 → 9.51/206.10 | 0.1755→0.1727 (−0.0028) | 0%→0% | 0.919 / 43.03 dB / 2.92% / 0.033% | 6.406→6.441 (1.006) | 1.002 |
| face / **face_skin_pure** | [700,1060,1160,1270] | 188.95→188.50 (**−0.455**) | 32.15→32.46 (+0.305) | 130.2/207.9 → 125.1/207.2 | 0.1326→0.1300 (**−0.0026**) | 0%→0% | **1.203 / 41.32 dB / 3.75% / 0.089%** | 3.421→3.695 (**1.080**) | **1.033** |
| bust / face_skin | [800,250,1080,435] | 156.67→156.34 (−0.327) | 61.52→61.57 (+0.056) | 10.64/207.17 → 10.14/206.82 | 0.1641→0.1620 (−0.0021) | 0%→0% | 0.976 / 43.00 dB / 3.10% / 0.019% | 7.025→7.147 (1.017) | 1.015 |
| bust / **face_skin_pure** | [850,275,1050,420] | 177.91→177.61 (−0.301) | 37.83→38.00 (+0.169) | 107.0/206.7 → 105.5/206.0 | 0.1421→0.1395 (**−0.0026**) | 0%→0% | **1.109 / 42.48 dB / 3.00% / 0.024%** | 5.903→6.180 (**1.047**) | 1.040 |
| hero / face_skin | [1120,220,1260,340] | 131.36→131.18 (−0.181) | 76.00→75.97 (−0.026) | 7.51/209.36 → 7.61/209.36 | 0.1872→0.1854 (−0.0019) | 0%→0% | 0.646 / 43.60 dB / 3.66% / 0.006% | 18.110→18.120 (1.001) | 1.000 |
| hero / **thigh_skin** | [1165,840,1235,995] | 169.19→168.52 (**−0.673**) | 47.80→47.49 (−0.304) | 55.46/199.02 → 55.46/197.88 | 0.1918→0.1877 (**−0.0041**) | 0%→0% | **0.920 / 46.07 dB / 0.055% / 0%** | 7.150→7.090 (**0.992**) | 0.995 |

与第 1 轮（只换 albedo）对比：

| 指标 | 第 1 轮（albedo） | 第 2 轮（全部皮肤贴图） | 变化 |
|---|---:|---:|---|
| face 全图 MAE / PSNR | 0.0512 / 56.70 dB | 0.1087 / 52.36 dB | 差异略增（PSNR −4.3 dB） |
| face_skin_pure MAE / >4% / hp 比 | 0.658 / 1.28% / **1.104** | 1.203 / 3.75% / **1.080** | ROI 差增，高频增益反而略低 |
| bust_face_pure hp 比 | 1.057 | 1.047 | 略低 |
| hero thigh MAE / >4% / hp 比 | 0.569 / 0.00% / 1.000 | 0.920 / 0.055% / 0.992 | 高频略降、略变暗（Δluma −0.67） |
| hero face MAE / >4% / hp 比 | 0.259 / 0.29% / 0.998 | 0.646 / 3.66% / 1.001 | ROI 差增，高频无增益 |

参考一致性（`reference_check`）：
- A vs 上一轮 skin-v2 `B/`：face MAE 0.0001 / 88.14 dB；bust 0.0003 / 78.80 dB；hero 0.0001 / 90.37 dB（changed>4 0 / 0.0005 / 0%）。
- B vs 上一轮 skin-v2 `B/`：face 0.1087 / 52.36 dB；bust 0.0524 / 55.29 dB；hero 0.0196 / 61.90 dB。
- B vs 第 1 轮 AI-upscale `B/`（albedo 版）：face 0.0958 / 53.78 dB；bust 0.0483 / 56.01 dB；hero 0.0177 / 62.55 dB（即本轮非 albedo 层相对第 1 轮带来的增量与第 1 轮 albedo 增量同量级）。

## 7. 主观观察（只记录，判定留总控）

- **face 特写 2×/3×**：A/B 并列几乎看不出差别；B 唇线/鼻孔边缘仍略清晰（来自第 1 轮 albedo），脸颊肤色略冷（Δsat −0.003）、整体略暗（Δluma −0.46，p05 −5.1）；B−A×4 面板在脸颊呈现细碎斑驳差值（来自法线/粗糙度/Detail 被 AI 改动的叠加），无成片色块或结构变化；B 皮肤微起伏（毛孔）观感与 A 基本一致，未变得更细，且因法线 XY 方差下降/G 偏置，纯皮肤高频仅 +8%（低于第 1 轮 +10.4%）。无块状伪影、无油光/塑料感变化。
- **bust 2×/3×**：同上，B 唇缘略锐、脸颊略冷、差值板细碎斑驳；脸部以外无变化。
- **hero**：整图与 2×/3× 脸部、大腿裁切 A/B 肉眼无差别；大腿 ROI MAE 0.92、>4 仅 0.055%、高频比 0.992（略降）、Δluma −0.67（略暗）、Δsat −0.0041（略冷）；差值板仅极淡腿部/脸部纹理差异。
- **贴图层面**：法线 AI 放大的副作用（XY 方差下降 10–20%、G 均值 +2.5～+4/255、face_skin_n 近平坦源被抹平）与蒙版/Detail 的小幅均值漂移（+1.4～+2.4/255）均原样保留未修正。

## 8. 验收表（PASS / FAIL / SKIP / BLOCKED）

| 项 | 结果 | 证据 |
|---|---|---|
| 调查 skin_v2 实际加载贴图并写 investigation.md | **PASS** | `investigation.md` §1（pilot_common L409–435、L627–634 实读；14 张 v2 文件实测） |
| 12 张非 albedo 皮肤贴图 AI 4×（1024→4096、512→2048），exit 0 | **PASS** | `textures/manifest.json`（12 项 wall 1.06–2.55 s、exit 0；albedo 复用第 1 轮 2 项） |
| 法线后处理（DirectX 解码→归一化→重编码，记录前后统计） | **PASS** | 6 张法线 `normal_stats`：归一化后平均长度 ≈1.000；XY std / G 均值 / G>128 占比前后记录（§3） |
| 保持原通道数与文件名；灰度/Detail clamp | **PASS** | L→L（5）、RGB→RGB（Detail+4 法线）、RGBA→RGBA（2 法线+2 albedo）；`B_textures/` 用 v2 原名 |
| 均值漂移 >3/255 标记 | **PASS（无触发）** | 最大 face_detail +2.41/255；全部 `mean_shift_flag_gt3=false` |
| B_textures 14/14 AI 版，A/B 其他条件相同 | **PASS** | `B_textures/manifest.json`（14 changed）；`render_log` 载入尺寸 A 1024/512 vs B 4096/2048；`condition_check` 全 true |
| 6 张 2K 渲染 exit 0、耗时记录 | **PASS** | A 49.28 s / B 51.76 s；`A|B/render_log.json`、`render_stdout.txt` |
| 指标 + 3 张审图板（同 ROI 与第 1 轮可比） | **PASS** | `metrics.json`、`review_{face,bust,hero}_AB.jpg`、`board_stdout.txt` |
| A 与上一轮 skin-v2 B 参考一致 | **PASS** | MAE 0.0001–0.0003、PSNR 78.8–90.4 dB |
| 全贴图 AI 4× 后 2K 渲染有实质可见提升 | **记录：仍不可见/极轻微** | face 纯皮肤高频 +8.0%、hero 大腿 0.992/0.055%>4；判定留总控 |
| 改 docs / UE C++ / commit/push / 触碰其他 worker 文件 | **SKIP（按约束未做）** | `git status` 仅本目录 + 2 个新脚本 |

## 9. 缺口 / 建议下一步

1. 法线 AI 放大对程序化毛孔法线是负向：XY 方差 −10～−20%、G 偏置 +2.5～+4/255；`face_skin_n` 近平坦源几乎被抹平（xy_std 0.0537→0.0068）。如果未来还要用超分处理法线，需要专门的 normal-aware 超分/约束（如法线重投影或在法线域用保结构方法），而不是通用 RGB 超分；本轮按要求仅归一化、未做其他修正。
2. 两轮结果一致指向：在 2560×1440 渲染里，1K/512 皮肤贴图已远超画面采样需求（脸部特写仅约 600 px 宽），AI 4× 贴图被缩小采样，收益被压缩；唯一可见变化仍是唇线/鼻孔边缘微锐 + 肤色轻微漂移（偏冷/略暗）。
3. 若目标仍是提升皮肤细节观感，建议方向不在贴图分辨率：可考虑渲染端（更高分辨率输出/更近机位）、材质层（法线/粗糙度参数与细节叠加方式，而非贴图超分），或接受 Blender v2 当前观感并停止该方向；判定留总控。
4. 未测：`body00_d_ue_girl001.png`（UE 底色）放大、UE 侧导入/BC 压缩/流送、x4plus 整图对照、ncnn 分块接缝量化。

## 10. 改动文件与验证

- 新增代码（未 commit/push）：
  - `Pipeline/make_blender_ai_upscale2_board.py`（本轮指标/审图板脚本；渲染复用已提交的 `Pipeline/blender/render_ai_upscale_ab.py`，以 `--tex-dir` 指定 A/B 目录）。
- 证据（`Evidence/quality/2026-12-31-blender-ai-upscale-2/`）：
  - `A/`、`B/`：各 3 张 2560×1440 PNG + `render_log.json` + `render_stdout.txt`；
  - `textures/`：14 张 AI PNG（2 张复用第 1 轮 + 12 张本轮）+ `manifest.json`；
  - `B_textures/`：14 张（v2 文件名）+ `manifest.json`（14/14 changed）；
  - `review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`、`metrics.json`、`board_stdout.txt`；
  - `investigation.md`、`report.md`；
  - `_work/`：`upscale_all.py`、`upscale_stdout.txt`、`ai_raw/`（12 张原始 RGBA 输出）、`dump_metrics.py`、`metrics_dump.txt`。
- 未改 `docs/`、未改 UE C++/资产、未触碰 `Pipeline/run_lookdev_ue_skin_*`、`Pipeline/check_lookdev_ue_skin_v2f_logs.py`、`Pipeline/make_lookdev_ue_skin_v2f_board.py`、`Evidence/quality/2026-12-31-ue-skin-v2f`；未 commit/push。
- 验证：`_work/upscale_all.py` 12/12 exit 0 且 `B_textures/manifest.json` 14/14 changed；渲染 A/B 各 3 张 exit 0，`render_log.json` 实证 B 载入 4096/2048、A 载入 1024/512；`make_blender_ai_upscale2_board.py` 生成 metrics.json 与 3 张审图板并已人工查看。

## 11. 总控审图与判定（2026-12-31）

- **实看审图板**（`review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`）：face 2×/3× A/B 几乎相同；B 唇线/鼻孔边缘略锐（来自第 1 轮 albedo）、脸颊略冷略暗（Δluma −0.455、Δsat −0.0026），B−A×4 为脸颊细碎斑驳，无成片色块；bust 同上；hero 整图与 2×/3× 脸部/大腿肉眼无差别（大腿高频 0.992、Δluma −0.673）。无块状伪影、无油光/塑料感变化、无新增过曝。
- **判定：停止 AI 贴图放大方向，不保留候选。** 两轮（第 1 轮只放大 albedo；第 2 轮全部 14 张皮肤贴图 4×）在 2560×1440 128spp 渲染里均只轻微可测、游戏距离不可见；第 2 轮脸部纯皮肤高频 +8.0% 反低于第 1 轮 +10.4%；法线 AI 放大有负向副作用（Pore/FinePore XY 方差 −10~−20%、G 偏置 +2.5~+4/255、`face_skin_n` 近平坦源被抹平 xy_std 0.0537→0.0068）。根因 Derived：2560×1440 下脸部特写约 600 px 宽，1K/512 皮肤贴图已超采样，AI 4× 被缩回采样；通用 RGB 超分不适合法线。
- **后续**：若还要提升皮肤细节，方向在材质层（法线合成/粗糙度/ Coat）、灯光曝光重平衡或更高输出分辨率/更近机位，而非贴图超分（写入 BACKLOG）。
- **验收（总控）**：功能 PASS（12/12 AI exit 0、法线归一化、6 张渲染 exit 0）；资源 PASS（A/B 各 3 张 2560×1440、manifest、metrics、review JPG）；退出 PASS（6/6 exit 0）；唯一变量 PASS（仅 14 张贴图不同，材质/场景/相机一致，render_log 实证载入尺寸）；A 重渲一致 PASS；可见提升 FAIL（2K/游戏距离不可见）；方向判定 停止/不保留。
- **QUALITY 一行记录**：2026-12-31 / Blender 5.2.6 Cycles HIP 2560×1440 128spp frame 60 / 唯一变量 皮肤全部 14 张贴图 AI 4×（Real-ESRGAN x4plus-anime）/ A `Evidence/quality/2026-12-31-blender-ai-upscale-2/A/`，B `.../B/` / 6 张 exit=0（A 49.28s / B 51.76s）/ 不保留，AI 贴图放大方向停止（两轮不可见）。
