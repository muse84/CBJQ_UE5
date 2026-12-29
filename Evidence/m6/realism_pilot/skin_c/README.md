# R1-C 皮肤材质试点（颗粒细节 + 干湿/油光 + SSS 透红；默认关）

日期：2026-12-29　基线 HEAD `7960ee5`　纯材质层，不做贴图 img2img。

## 1. 参数表

| 项 | 默认 | 弱档 (1) | 强档 (2) |
|---|---|---|---|
| Face PoreTiling | 5 | 12 | 16 |
| Body PoreTiling | 8 | 14 | 20 |
| Face FinePoreTiling | 9 | 14 | 18 |
| Body FinePoreTiling | 11 | 16 | 22 |
| Face PoreStrength | 0.70/0.80 | 1.20 | 1.55 |
| Body PoreStrength | 0.65 | 1.20 | 1.50 |
| Face FinePoreStrength | 0.45/0.48 | 0.80 | 1.00 |
| Body FinePoreStrength | 0.405/0.432 | 0.75 | 0.95 |
| Specular | 0.38–0.42 | 0.46 | 0.50 |
| SubsurfaceStrength | 0.38–0.45 | 0.70 | 0.90 |
| OilStrength 脸/身体 | 0.14–0.15 / 0.077–0.083 | 0.20 / 0.12 | 0.26 / 0.16 |
| OilSpecBoost 脸/身体 | 0.10 / 0.05 | 0.14 / 0.08 | 0.18 / 0.10 |
| SP MeanFreePathDistance | 1.2 | 1.6 | 2.0 |
| SP MeanFreePathColor | (1.0,0.30,0.20) | (1.0,0.28,0.18) | (1.0,0.25,0.16) |
| SP ScatteringDistribution | 0.75 | 0.80 | 0.85 |
| RoughC 脸范围（线性） | 0.28–0.54 | 0.24–0.58 | 0.22–0.62 |
| RoughC 身体范围（线性） | 0.41–0.43 | 0.34–0.54 | 0.30–0.58 |
| Breakup 低频幅度 / 高频颗粒 | — | 0.12 / 0.04 | 0.18 / 0.06 |
| OilBoost / DryBoost | — | 0.10 / 0.03 | 0.14 / 0.05 |

- 数值来源：`Pipeline/make_skin_c_roughness.py` 在旧 FaceRough/BodyRough（gamma-preencoded PNG）上解码线性化：按 2–98 百分位归一化到新范围，叠加低频 fbm 大块（σ≈6 模糊）与高频 fbm（96 格）颗粒，按 `T_Char_<g>_OilMask_r`（character_life/derived_src）在 T 区/鼻梁/唇等油区压低 roughness（OilBoost），非油区干燥抬升（DryBoost）；结果 gamma 编码保存 12 张 `T_Char_<g>_{Face,Body}RoughC_{weak,strong}_r.png`（`rough_src/`，统计见 `rough_meta.json`）。
- UE 派生贴图：导入 `/Game/CBJQ/Characters/<girl>/Derived/RealismC/`（旧 Derived 不动）。
- 新 SP：`/Game/CBJQ/RealismPilot/SkinC/SP_Char_Skin_CWeak`、`SP_Char_Skin_CStrong`（由 `SP_Char_Skin` 复制并改 `settings`；readback 确认 distance/scattering 生效）。
- 新母材质：`M_Char_Skin_CWeak`、`M_Char_Skin_CStrong`（由 `M_Char_Skin_V2` 复制，`subsurface_profile` 指向新 SP，其余节点/SubsurfaceColor 连线不变）。
- 新 MI：`Pipeline/ue/apply_realism_skin_c.py` → `/Game/CBJQ/RealismPilot/SkinC/{weak,strong}/`，共 **18 个**（3 槽 × face/face_inst_2/body × 2 档；资产名与原 MI 相同，以支持按当前材质名匹配；`apply_report.json` ok=true）。每个 MI 设置上表标量 + RoughnessTex=对应 RoughC，其余参数沿用原 MI。
- 开关：C++ `r.CBJQ.PilotSkinC`（默认 **0**；1=weak，2=strong）或 `-CBJQRealismPilotC`（cvar=0 时=weak）；替换 face01_inst/face01_inst_2 与 body00 槽（排除 shadow）并打日志 `CBJQ_REALISM_PILOT skinC=weak|strong id=.. part=.. slot_name=.. src=.. mi=..`；默认 MI/材质/贴图完全不动。仅覆盖三槽 base MI（变体 Skins MI 名不匹配，不会被替换）。

## 2. 高画质对比与指标
- 出图：`shots/` 18 张 1920×1080 No-NR HQ（`run_character_life_shots.ps1 -Hq -ResX 1920 -ResY 1080 -Closeup slot0/1/2`，before/weak/strong × Realistic/style0 + Original/style1；style1 原版高对比背光/侧光作为 SSS 侧逆光观察组，未改默认灯光）。
- 对比板（2880×~574，标注 style/slot/girl/档位）：`compare/board_s{0,1}_slot{0,1,2}.png`（6 张）；1:1 面/肩臂裁切 `compare/one_to_one/{face,shoulder_arm}_s{0,1}_slot{0,1,2}_{before,weak,strong}.png`；指标 `metrics.json`。
- 指标摘要（face ROI + shoulder_arm ROI）：
  - 脸 MAE：weak 0.008–0.024、strong 0.017–0.024；肩臂 MAE：weak 0.008–0.034、strong 0.015–0.034（PSNR 22–34 dB，strong 略大）。
  - Δmean_lum ≈ ±0.0007、Δmean_sat ≈ ±0.002（不改变整体肤色/亮度）。
  - 锐度 ΔLap：weak +0.00006~+0.0021（细节增加），strong −0.0017~+0.0005（强粗糙+SSS 后略柔）。
  - 过曝像素：多数 0 变化；Original slot1 肩臂 weak/strong 各 +8/+5 px（合计 <0.001%），无新增过曝面；高光点数 delta −7~+6。
- 目视：Realistic 下 weak 脸部/肩部微颗粒更清晰、无塑料/蜡像感；strong 颗粒更明显但脸略偏柔亮，Original 背光下 strong 耳/脸颊透红更明显（SSS 生效，未蜡像）。无接缝（纯材质层）、无油光泛滥、无脏斑；weak 更安全自然，strong 适合展示/更强透红。

## 3. 结论
- **推荐：弱档（`r.CBJQ.PilotSkinC=1` 或 `-CBJQRealismPilotC`）**——颗粒感与 SSS 提升可见且克制、无副作用；强档（=2）透红/颗粒更强，可作展示对比，但脸在高对比下略偏亮/柔，不建议直接默认。
- 默认保持 0；若要纳入默认，建议只把弱档参数并入默认 MI（需用户确认，且保留回退）。纯材质层零接缝，可考虑推广到其他露肤时装，但需为变体 Skins MI 各自复制试点 MI（当前 C++ 仅匹配 base 18 个试点 MI）。
