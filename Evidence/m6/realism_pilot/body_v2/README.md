# 身体皮肤写实化第二档（R1-B2，girl007a_04 body00）

日期：2026-12-28　基线 HEAD `bbb91dc`

## 1. UV 岛拆分与 skin-only 分类
- 脚本 `Pipeline/body_v2_uv_islands.py`；源 glTF：`G:/cbjq_recon/work/characters_unpack/meshes/girl007a_04/girl007a_04_body01_skm/.../girl007a_04_body01_skm.gltf`（材质 `girl007a_04_body00_inst`）+ albedo `girl007a_04_body00_d.png`（1024²）。
- 按顶点焊接位置 + UV 吸附（同位置同 UV 才连通）做连通分量：**18 个岛，16 个皮肤岛**（albedo 肤色分类命中率均 1.0），皮肤 mask 覆盖贴图 **0.644**；左右镜像 UV 岛同 bbox 合并为 **11 个唯一 crop**（512–672 px）；区域标签：leg_foot / torso / arm_forearm_hand / neck_head。
- 产物：`tex_src/girl007a_04_body00_d.png`、`body00_skinmask.png`、`body00_islands_overlay.png`、`tex_src/crops/<id>_{crop,mask,overlay}.png`、`islands.json`（岛→bbox→crop→区域映射）。

## 2. 逐岛 img2img（ComfyUI RealVisXL V5.0 + ControlNet Tile）
- `Pipeline/body_v2_img2img.py`：11 个 crop 组 × 3 档 = 33 次 API 运行（Tile strength **0.85**；steps 28、CFG 4.5、dpmpp_2m/karras、seed 20261228、768² 推理再缩回 crop）；输入 crop 膨胀 10% 边距，结果按岛 mask 羽化（σ=10px at 1024）拼回整张 1024² body 贴图，**皮肤岛外逐像素回贴原图**。
  - `dn055`：Tile 0.85 + denoise 0.55
  - `dn065`：Tile 0.85 + denoise 0.65
  - `noTile`：无 ControlNet，denoise 0.55（对比组）
- 产物：`tex_src/girl007a_04_body00_d_{dn055,dn065,noTile}.png`，每组的 `tex_src/workflows/<group>_<mode>.json` 与 `img2img_runs.json`。Prompt 强调毛孔/细纹/自然肤色/轻微晒痕，负面排除服装/饰品/油光/塑料感。ComfyUI 用后已停止。

## 3. PBR 派生（自制近似）
- **Materialize**：GitHub `BoundingBoxSoftware/Materialize` 只有 Unity 源码（无 release exe；`/releases` 空），官方下载在 `boundingboxsoftware.com/materialize/getkey.php` 表单后，无法在预算内拿到 Windows 独立程序/CLI → 未用，记原因。
- **CHORD**：research-only ComfyUI 节点 + 重权重，按任务提示未硬下。
- **自制 numpy/Sobel 近似**（`Pipeline/body_v2_pbr_derive.py`，`pbr_src/pbr_derive.json`）：
  - 输入原 body00 albedo + skin mask；height = 0.75×高通(lum,σ4) + 0.45×中通(lum,σ4−σ16)，σ0.8 平滑；
  - Normal：Sobel 梯度 × strength 5.0 → 切线空间法线（皮肤外平地 0.5,0.5,1）；`T_Char_girl007a_04_BodySkinDetail_n.png`
  - Roughness：0.54 + 0.26×|高通| 归一 - 0.10×中通归一（clamp 0.25–0.85；mask 内均值 0.6289）；`_r.png`
  - AO：0.86 + 0.14×中通×2 - 0.10×暗腔（clamp 0.55–1.0；mask 内均值 0.8768）；`_ao.png`
  - AO 乘 BaseColor 在试点里以烘焙近似实现（`_dn065_ao06.png`：`albedo × lerp(1, ao, 0.6)`，均值系数 0.915）因 `M_Char_Skin_V2` 无独立 AO 槽。

## 4. UE 试点与 1:1 验收（默认关闭）
- `Pipeline/ue/apply_realism_body_pilot.py`：导入 7 张贴图 + 从 `girl007a_04_body00_inst` 复制 4 个试点 MI 到 `/Game/CBJQ/RealismPilot/Body/`（`body_pilot_apply_report.json` ok=true）：
  - `MI_girl007a_04_body00_PilotBody_{dn055,dn065,noTile}`：DiffuseTex=对应重绘，PoreStrength 0.90、RoughnessScale 1.15；
  - `..._best`：DiffuseTex=`dn065_ao06`、FinePoreNormalTex=派生 normal + FinePoreStrength 1.2、RoughnessTex=派生 roughness、PoreStrength 1.10、RoughnessScale 1.25。
- C++ 开关：`r.CBJQ.PilotBody`（默认 **0**；1=dn055，2=dn065，3=noTile，4=best）或 `-CBJQRealismPilot2`（=4）；仅替换 `AppliedSkinVariant=="girl007a_04"` 的 `body00` 槽并打 `CBJQ_REALISM_PILOT body=..` 日志。另加默认关闭只读机位 `-CBJQPresetCloseupArm`（对 `Bip001-R-UpperArm` 拍 0.5m 视野手臂近景）。
- 机位/图：`compare/shots/` 10 张 1600×900（before/dn055/dn065/noTile/best × Realistic/Original，`-Closeup slot2 -Unit girl007a -Skin skin07203 -CBJQPresetCloseupArm`）+ 2 张全身（`full_{before,best}_s0`）；对比板 `compare/arm_s{0,1}_board.png`、`compare/arm_1to1_s{0,1}_<mode>.png`、全身裁切 `compare/{shoulder,arm,hand}_1to1_s0_{before,best}.png`；指标 `metrics.json`。
- 指标（手臂 ROI）：

| 档 | s0 MAE | s0 PSNR | s0 ΔSat | s0 ΔLap | s1 MAE | s1 PSNR | s1 ΔSat | 过曝像素增量 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dn055 | 0.01152 | 34.74 | +0.0209 | −0.00056 | 0.01766 | 30.85 | +0.0092 | 0 |
| dn065 | 0.01496 | 31.56 | +0.0335 | −0.00087 | 0.02172 | 27.91 | +0.0249 | 0 |
| noTile | 0.01887 | 29.92 | +0.0274 | −0.00062 | 0.02432 | 27.32 | +0.0170 | 0 |
| best | 0.02884 | 28.63 | +0.0228 | −0.00158 | 0.03250 | 26.71 | +0.0114 | 0 |

- 目视结论：变化**看得出来**（MAE 0.011–0.033，远高于上一档 0.003）；Tile 两档明显提饱和（符合社区实测），锐度略降；无过曝。**1:1 手臂近景可见岛边界/色块接缝与明暗带**（对角硬边、浅黄/橙条带），best 档因叠加 AO/roughness/normal 及 dn065 提亮观感更突兀；noTile 纹理最强但仍有大块色差。构图/姿态在前后帧间基本一致（同一冻结 closeup 流程），接缝非姿态造成。
- 判断：**不建议默认开启**，也不建议扩到其他时装（需先做岛间色彩匹配/更大羽化/接缝融合，成本高）；若仅作演示，保守选 `dn055`（最小 MAE、最小色偏），纹理优先选 `noTile`，`best` 档（dn065+PBR）在本次 1:1 下不推荐。默认表现未变（仅眼睛 V4 默认）。
