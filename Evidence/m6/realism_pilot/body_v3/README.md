# R1-B3 身体皮肤写实化第三轮（方案 2 整张 img2img + 方案 3 PBR-only；默认关）

日期：2026-12-29　基线 HEAD `85c8a91`

## 方案 2：整张一次过 img2img（无岛间接缝）
- `Pipeline/body_v3_img2img.py`：输入整张 `body_v2/tex_src/girl007a_04_body00_d.png`（1024²）+ `body00_skinmask.png`（皮肤 mask 覆盖 0.644），不再拆岛；ComfyUI（`D:\ComfyUI9070\start-trf.bat`，RealVisXL_V5.0_fp16 + TTPLANET_Controlnet_Tile_realistic_v1_fp16）整张 1024² 生成，mask 外 `ImageCompositeMasked` 逐像素回贴原图；prompt/negative 同上一轮（真实皮肤毛孔/细纹/自然肤色/轻晒痕，排除服装/饰品/油光/塑料感），steps 28、CFG 4.5、dpmpp_2m/karras、seed 20261228。
- 档位与产物（`body_v3/tex_src/`，workflow 同名 `workflow_<mode>.json`）：
  - `tile085_dn055`：Tile 0.85 + denoise 0.55（25.9s）
  - `tile085_dn065`：Tile 0.85 + denoise 0.65（12.3s）
  - `noTile_dn055`：无 ControlNet + denoise 0.55（13.5s，仅参考，导入为备用 MI `v3_noTile_dn055`，未占 PilotBody 档位）
- 目视：整张贴图均匀变化，无上一轮 uv 岛边界的色块/硬边；Tile 档略有提饱和、皮肤更柔和干净。

## 方案 3：只叠 PBR 层（不重绘颜色，零接缝风险）
- 复用 `body_v2/pbr_src/T_Char_girl007a_04_BodySkinDetail_{n,r,ao}.png`（已核验存在；自制 numpy/Sobel 近似：normal strength 5、roughness 0.25–0.85、AO 0.55–1.0；Materialize 仍无独立 Windows exe、CHORD 未下）。
- 新建 6 个试点 MI（`Pipeline/ue/apply_realism_body_v3.py` → `/Game/CBJQ/RealismPilot/Body/`，`apply_report.json` ok=true，`v3_` 前缀）：
  - `v3_tile085_dn055` / `v3_tile085_dn065` / `v3_noTile_dn055`：DiffuseTex 替换为重绘整图，其余参数沿用原 MI；
  - `v3_pbr_weak`：DiffuseTex 保持原图；FinePoreNormalTex=派生 normal（FinePoreStrength 1.0）、RoughnessTex=派生 roughness（RoughnessScale 1.15）、PoreStrength 1.0；**不烘焙 AO 到 BaseColor**（避免变暗）；
  - `v3_pbr_strong`：FinePoreStrength 1.4、RoughnessScale 1.3、PoreStrength 1.2；
  - `v3_tile085_dn055_pbr`：整张 dn055 + PBR strong。
- 开关（默认关）：C++ `r.CBJQ.PilotBody`：0=off，1=`v3_tile085_dn055`，2=`v3_tile085_dn065`，3=`v3_pbr_weak`，4=`v3_pbr_strong`，5=`v3_tile085_dn055_pbr`；`-CBJQRealismPilot2`（=4）；只作用于 girl007a_04 body00 槽，日志 `CBJQ_REALISM_PILOT body=v3_...`。旧 v2 MI 保留不再参与开关映射。

## 中近景高画质出图（1920×1080，No-NR HQ）
- 新增只读机位 `-CBJQPresetBodyMid`（`CBJQMissionGameMode::SetupCloseupCamera`）：腰部/胸到头顶，角色占画面约 65–70%，肩/双臂/手清晰；沿用 `run_character_life_shots.ps1 -Hq -ResX 1920 -ResY 1080`（TSR、r.ScreenPercentage=100、Lumen 高画质）。
- 图：`body_v3/compare/shots_mid/` 12 张 = before / m1..m5 × Realistic/Original（`-Closeup slot2 -Unit girl007a -Skin skin07203 -ExtraArgs "-CBJQPresetBodyMid -ini:Engine:[ConsoleVariables]:r.CBJQ.PilotBody=<m>"`，全 ok，日志命中 `CBJQ_M6_CLOSEUP_BODYMID` 与 `CBJQ_REALISM_PILOT body=v3_...`）。
- 对比板：`compare/mid_board_s0.png`、`mid_board_s1.png`（6 联横排，2400+ px 宽，标注 style/档位/模式名）；1:1 裁切 `compare/one_to_one/{shoulder,arm,hand}_s{0,1}_<mode>.png`（6 档 × 2 风格 × 3 部位）。
- 指标（皮肤 ROI 0.34–0.68 × 0.24–0.96，`metrics.json`）：

| 档 | s0 MAE | s0 PSNR | s0 ΔSat | s0 ΔLap | s1 MAE | s1 PSNR | s1 ΔSat | 过曝增量 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| m1 整张 dn055 | 0.00476 | 37.81 | +0.0104 | +0.00002 | 0.01549 | 32.19 | +0.0094 | 0 |
| m2 整张 dn065 | 0.00605 | 36.63 | +0.0121 | −0.00034 | 0.01566 | 31.71 | +0.0089 | 0 |
| m3 PBR 弱 | 0.00413 | 43.32 | −0.0001 | −0.00009 | 0.01380 | 34.18 | −0.0004 | 0 |
| m4 PBR 强 | 0.00330 | 44.92 | −0.0010 | −0.00047 | 0.00462 | 41.76 | −0.0009 | 0 |
| m5 dn055+PBR | 0.00532 | 38.14 | +0.0083 | −0.00045 | 0.01576 | 32.10 | +0.0076 | 0 |

- 目视/接缝：方案 2 整张生成在 1:1 手臂/肩/手裁切下**无岛间色块与硬边接缝**（上一轮问题消失），肤色连续、仅轻微提饱和/更干净；方案 3 在 1:1 下几乎与 before 同色、仅光影/粗糙度略细腻，**零接缝、零色偏**，无脏感/油光/过曝。m3 vs m4 差别细微，m4 在 Original 风格下高光/质感变化更可辨。

## 结论与推荐
- **首选推荐：方案 3 PBR-only 强档（`r.CBJQ.PilotBody=4`）**——零接缝、零颜色改动、可安全扩到其他露肤时装/材质，观感更自然细腻；若要更保守可选 PBR 弱档（=3）。
- 若希望肉眼可见的肤质重绘：方案 2 整张 `tile085_dn065`（=2）或 `dn055`（=1）有效且无岛间接缝；`m5` 是两者叠加，变化略大。
- 仍默认关（0）；是否进一步默认/扩展由用户看 `mid_board_s0/s1.png` 决定。可考虑把 PBR-only 扩展到其他露肤 outfit（纯材质层、风险低），整张 img2img 扩展仍需逐套 mask/色彩核对。
