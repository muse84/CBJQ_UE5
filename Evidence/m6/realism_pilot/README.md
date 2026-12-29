# R1 角色写实化试点（realism_pilot）

日期：2026-12-28　基线 HEAD `7be8c6c`

## 0. 结论速览

| 步骤 | 状态 | 说明 |
|---|---|---|
| 1 环境探针 | 完成（结论：没有 30 分钟内可跑的 SDXL+Tile 组合） | `env.md` |
| 2 贴图写实化 A/B（SDXL Tile img2img） | **跳过**（缺模型/ControlNet，未做假图） | 现 ComfyUI 只有 Flux/Anima/MOSS 系，无 SDXL 写实 checkpoint、无 controlnet/upscale 模型 |
| 3 眼睛单点写实化 V4 | **完成，默认关闭** | 新建独立资产 `/Game/CBJQ/RealismPilot/Eye/M_Char_Eye_V4` + 3 个试点 MI + 6 张 V4 贴图；`-CBJQRealismPilot` / `r.CBJQ.PilotEye=1` 打开 |
| 4 记录与推荐 | 见下 | 眼睛可小步默认（需产品确认）；贴图写实化待补模型后重试 |
| 5 回归 | 完成 | C++ 33/33；gate `area01_realism` ok；audit fallback 0 |

## 1. 环境探针摘要（详见 env.md）

- ComfyUI：`D:\ComfyUI9070\TRF\ComfyUI_windows_portable\ComfyUI\main.py` + `python_embeded` 存在，ROCm 启动脚本 `start-trf.bat` 完整；RX 9070 XT 16GB。
- 模型：`anima-turbo-v1.2b`、`flux1-dev-fp8`、`MOSS` unet、`t5xxl_fp8`/`clip_l`/`qwen`/`gemma`、65 个动漫/风格 LoRA；**无 SDXL checkpoint、无 ControlNet、无 upscale、无写实皮肤模型**。
- 不具备 30 分钟内可跑的 SDXL+Tile 组合，按约束跳过步骤 2；未下载任何大模型，未生成假图。

## 2. 步骤 2（贴图写实化 A/B）— 未执行，建议方案

- 需补模型：`TTPLanet SDXL ControlNet Tile Realistic` 或 `controlnet-union-sdxl-1.0` + SDXL 写实 checkpoint（RealVisXL/Juggernaut 类）+ SDXL VAE；预计下载 ≥9GB、ROCm 首次编译不确定，超出 30 分钟预算。
- 执行方案（模型就绪后）：取 girl001 base 脸 albedo 与 girl007a_04 泳装身体 albedo，按已有 FaceRough/OilMask/肤色/唇红/发色检测生成 skin-only mask；ComfyUI preprocessors tile + img2img weight 1.0、denoise 0.3/0.45 各一档；mask 外原像素回贴；输出同分辨率同 UV PNG；按报告里 `Pipeline/ue/apply_skin_variant_*` 同模式新建试点 MI + `r.CBJQ.PilotSkin`/`-CBJQRealismPilot` 开关（本次未创建任何 skin pilot 资产）。

## 3. 眼睛单点写实化 V4（必做，已完成，默认关闭）

- **V4 贴图**（`Pipeline/make_eye_v4_textures.py` → `Evidence/m6/realism_pilot/eye_v4_src/`，gitignored）：
  - 从三槽角色自身 `eye01_d` albedo 重新派生：limbus 环加深加宽（系数 0.23 vs V3 0.16）、瞳孔最暗核进一步压黑（0.17）、虹膜 crypts/径向纤维纹理（fbm+角向 sin）、巩膜边缘淡红/微血管保持克制（sedge 0.07 / veins 0.045）、下泪线 wet mask 稍宽（0.45 权重下更湿润）。
  - 关键修正：第一版把 limbus/pupil/crypt 做成通道差比（红压得更多）在 DetailStrength 0.78 下把黄色虹膜去饱和成灰蓝，改用**中性密度压暗**（等比例三通道）+ 巩膜单独微红，虹膜色相保持。
- **V4 材质**（`Pipeline/ue/character_eye_v4_pilot.py`）：
  - 新独立母材质 `/Game/CBJQ/RealismPilot/Eye/M_Char_Eye_V4`：由已验证的 `M_Char_Eye_V3` 克隆（自建图在 PCD3D_SM6 编译失败会回默认灰格；克隆后继承其 ClearCoat/EMISSIVE 结构，运行时无 Failed to compile）。
  - V4 MI（`MI_girl001_eye01_V4_inst`、`MI_girl002_eye01_V4_inst`、`MI_girl007_eye01_V4_inst`）从 V3 MI 复制并覆盖：`CatchlightStrength 0.0`（原 0.02，去掉固定 emissive 高光主导，高光交给 ClearCoat+wet）、`DetailStrength 0.75`（V3 0.65）、`WetStrength 0.42`（0.35）、`WetSpecBoost 0.12`（0.10）、`Specular 0.88`（0.85）、`IrisGlow 0.04`（0.06）、`ClearCoat 0.65`（0.6）、`ClearCoatRoughness 0.045`（0.06）、`ParallaxStrength 1.67`（V3 内硬编码因子 0.06 → 等效偏移幅度 0.06×1.67≈0.10，原 0.06）。
  - 6 张 V4 贴图导入 `/Game/CBJQ/RealismPilot/Eye/Textures/`；原 `M_Char_Eye_V3` 和 3 个默认眼 MI 完全未改。
- **开关（默认关闭）**：`CBJQOperativeCharacter.cpp::ApplyOperativeVisuals` 在绑定脸部材质后检查 `r.CBJQ.PilotEye`（CVar，默认 0）或 `-CBJQRealismPilot`；为真时把 `eye01_inst`（排除 shadow）材质槽替换为对应 `MI_<girl>_eye01_V4_inst`，并打日志 `CBJQ_REALISM_PILOT eye=1 slot=.. id=.. slot_name=.. mi=..`。默认 0 时路径与原来完全一致。
- **验证**：`shots_before/`、`shots_after/` 各 6 张 1600×900（3 槽 × Realistic/Original，`-CBJQPresetCloseupEye=30` HQ）；`tex_compare/` 有 12 张眼 ROI 4× 对比板 + 6 张 face 对比板；`metrics_eye_v4.json`：
  - eye ROI MAE：0.0067–0.0206（RGB 0–1），face MAE：0.0046–0.0138；
  - Δmean_lum：−0.0011 ~ −0.0088（稍深一点，瞳孔/limbus 加深）；Δsat：−0.0004 ~ +0.0045（色相/饱和度基本不变，圆虹膜保持黄色/琥珀色）；
  - 过曝像素变化 0（clip_hi 无新增）；目视三槽眼型轮廓不变、虹膜更清晰、无死眼/翻白/穿模/默认材质灰格。
- 限制：V4 母材质为 V3 克隆，Parallax 0.10 是通过 ParallaxStrength=1.67 等效而非改母材质常量；未改 V3 默认资产；未扩展 variant 专属眼贴图（基础 3 槽试点）。

## 4. 建议

- **眼睛 V4**：观感收益明确且风险低（眼型/色相不变、无新增过曝、默认路径零影响），可先把 `r.CBJQ.PilotEye` 默认切 1 再考虑把 V4 参数并回 V3 默认；建议先看截图 `tex_compare/eye_s0_slot0_before_after.png` 等确认美术口径。
- **贴图写实化**：本轮因模型缺失未做，**不建议**盲目扩到 30 套 outfit；待下载 SDXL 写实 checkpoint + ControlNet Tile 后先在 girl001 脸 + 1 个露肤变体做 2 档 denoise A/B，确认“保留辨识度的细节提升”再评估扩展到 30 套的成本（每套脸/身体/油光/唇红 mask 与 UV 对齐，约 2–4 张/套，人工目视成本高）。
- 下一步：R4/R5 可试 CHORD/Materialize PBR 派生、UE_CelLit/发影、Substrate Toon BSDF（UE5.9 实验性先实测）；本轮不展开。

## 5. R1 后续：V4 默认启用 + 贴图写实化试点（2026-12-28 晚，HEAD 1d545b7 起）

### 5.1 眼睛 V4 设为默认（用户确认）
- `r.CBJQ.PilotEye` 默认值 0→**1**；`-CBJQRealismPilot` 仍兼容（保持开启）；新增 `-CBJQNoPilotEye` 且 `r.CBJQ.PilotEye=0` 可回退到 `M_Char_Eye_V3`。默认启动日志出现 `CBJQ_REALISM_PILOT eye=1 slot=0/1/2 id=girl001/002/007 mi=/Game/CBJQ/RealismPilot/Eye/MI_girl00X_eye01_V4_inst`。
- 重拍：`default_v4/before_v3/`（`-CBJQNoPilotEye`，12 张中日志 eye 0 次）与 `default_v4/after_v4_default/`（无开关参数，12 张日志均 eye=1）各 6 张 1600×900（3 槽 × Realistic/Original，`-CBJQPresetCloseupEye=30` HQ）。指标 `default_v4/metrics.json`：eye ROI MAE 0.0056–0.0189、face MAE 0.0036–0.0143、Δlum −0.0011~−0.0092、Δsat −0.0009~+0.0053、clip_hi 变化 0；日志无 `Failed to compile`、无默认材质灰格。
- 对比板：`default_v4/tex_compare/`（12 张眼 ROI 4× + 6 张 face）。

### 5.2 模型下载（仓库外）
见 `models.md`：RealVisXL_V5.0_fp16（6.46GB，SHA `6a35a785…3b80`）与 TTPLanet ControlNet Tile Realistic v1 fp16（2.33GB，SHA `fa2a5f2f…173c`），放 `D:\ComfyUI9070\models\{checkpoints,controlnet}`，并行 Range 下载约 40 分钟，SHA 与 HF oid 一致；未进 Git。

### 5.3 输入 / mask（skin-only）
- 脚本 `Pipeline/make_realism_masks.py` → `tex_src/`：
  - 脸：`T_girl001_face01_d.png`（1024×1024，来自 `Evidence/m6/character_materials/src_tex`）→ `girl001_face01_d.png`；mask 覆盖率 0.8966。
  - 身体：`G:/cbjq_recon/work/characters_unpack/meshes/girl007a_04/.../girl007a_04_body00_d.png`(1024×1024，皮肤贴图；body01 为服装) → `girl007a_04_body00_d.png`；mask 覆盖率 0.999。
- mask 规则：肤色暖色区间（r>0.28，r>g×1.03，r>b×1.10，g>b×0.82，亮度 0.20–0.94，饱和 0.10–0.62），排除高饱和红唇区域（dilate 9），去掉暗色线稿/头发/眼白/服装，形态学开闭 + 高斯羽化；可视化 `tex_src/*_mask_overlay.png`（绿色=重绘皮肤区）。唇统一排除、不重绘；发片/眉眼线/服装/饰品靠颜色分割排除且 mask 外逐像素回贴原图。
- 限制：颜色分割为启发式，不含 UV 区域先验；脸图集下方重复眼/唇图块有些非皮肤色被漏检或皮肤色块被包含，但 mask 外固定回原图，不改变非皮肤区域。

### 5.4 ComfyUI img2img（`Pipeline/realism_tex_img2img.py`）
- 内置节点 API 工作流：CheckpointLoaderSimple(RealVisXL_V5.0_fp16) → CLIPTextEncode(pos/neg) → LoadImage(input/mask) → ImageToMask(red) → ControlNetLoader(TTPLANET_Controlnet_Tile_realistic_v1_fp16) → ControlNetApplyAdvanced(strength **1.0**, 0..1) → VAEEncode → KSampler(steps 28, CFG 4.5, dpmpp_2m, karras, seed 20261228, denoise 0.30/0.45) → VAEDecode → ImageCompositeMasked(destination=原图, source=解码, mask) → SaveImage。
- Prompt：`photorealistic natural human skin texture, fine detailed pores, subtle micro skin lines, natural warm skin tone, soft subsurface scattering, realistic shading, preserve the exact face/body shape, keep identity and makeup unchanged, neutral studio lighting, high detail`；negative：`cartoon, anime, illustration, painting, 3d render, plastic skin, airbrushed, overly smooth, doll, waxy, greasy, oily shine, color shift, extra features, deformed, text, watermark, overexposed, harsh shadows`。
- 服务：`D:\ComfyUI9070\start-trf.bat`（ROCm，127.0.0.1:8188，ComfyUI 0.47.0），生成完已停止。耗时：face dn030 54.3s（首载+编译）、face dn045 12.6s、body dn030 16.1s、body dn045 14.1s。
- 产物：`tex_src/{girl001_face01_d,girl007a_04_body00_d}_{dn030,dn045}.png` + 每张 `_workflow.json`（固定 seed/参数可复现），共 4 张 1024×1024；相对原图：face MSE/像素变化集中在皮肤区（mask 外为原像素），dn030 与 dn045 目视均为平滑自然肤色、略提亮/微增纹理，没有明显“假/糊/油”；dn045 与 dn030 差别不大（dn045 略更强对比/饱和度）。

### 5.5 UE 试点（默认关闭）
- 脚本 `Pipeline/ue/apply_realism_skin_pilot.py`：导入 4 张试点贴图到 `/Game/CBJQ/RealismPilot/Skin/Textures/T_Char_{girl001_FaceReal_d,girl007a_04_BodyReal_d}_{dn030,dn045}`；复制原 MI 生成 4 个试点 MI（只替换 `DiffuseTex`）：`MI_UpgradeFace_girl001_face01_PilotSkin_dn0{30,45}`、`MI_girl007a_04_body00_PilotSkin_dn0{30,45}`，原默认 MI/贴图全部未改（`skin_pilot_apply_report.json` ok=true）。
- 开关：C++ `r.CBJQ.PilotSkin`（默认 **0**；1=dn030，2=dn045）或 `-CBJQRealismPilot`（cvar=0 时视为 dn030）；`ApplyOperativeVisuals` 仅在开启时把 girl001 base 的 `face01_inst` 族槽替换为试点脸 MI，把 girl007a_04 的 `body00` 槽替换为试点身体 MI，并打 `CBJQ_REALISM_PILOT skin=dn0XX id=.. part=face/body slot_name=.. mi=..` 日志；关闭时零影响。
- 验证：`skin_shots/` 12 张 1600×900（face=slot0 girl001 base 近景；body=slot2 unit girl007a + skin07203 全身 `-Body`；各 before/dn030/dn045 × Realistic/Original；全部 ok，日志命中试点 MI）；`tex_compare/skin_{face,body}_s{0,1}_compare.png`；`skin_metrics.json`：
  - face s0：dn030 ΔLum −0.017 / ΔSat +0.0125 / ΔLap +0.0093 / ROI MAE 0.142；dn045 ΔLum −0.017 / ΔSat +0.0169 / ΔLap +0.0097 / MAE 0.142；s1：ΔLum ≈0、ΔSat ≈0、MAE 0.013–0.015；clip_hi 变化 0。
  - body s0：dn030 MAE 0.0027、ΔSat +0.0015；dn045 MAE 0.0039、ΔSat +0.0043；s1：MAE 0.013–0.014；clip_hi 变化 ≤2e-5（无新增过曝）。
- 目视结论：脸近景 after 肤质更均匀、略亮、毛孔/细纹感略有提升（Tile 提饱和约 +0.01–0.02 符合社区实测），无接缝/错位/过曝/塑胶油光；全身镜头下皮肤变化较轻微，服装/发/饰品不受影响；dn030 与 dn045 观感接近，dn030 更保守保真。
- 建议：**不要**直接把 skin pilot 设默认；如要展示可选 dn030（`r.CBJQ.PilotSkin=1` 或 `-CBJQRealismPilot`）保留开关。扩展到 30 套 outfit 收益/成本不划算：每套需 Face/Body mask 生成+UV 对齐+人工目视，且本试点为 1024 全集重绘只换 DiffuseTex，对远景/多数镜头几乎不可见；更值得投入的是 PBR 派生（CHORD/Materialize）或细分材质参数，而不是全量 img2img。用户选择：保持默认关（推荐）或默认 dn030；若要更强写实可试 dn045，但需更高分辨率/更精细 mask。

## 6. R1-B2 身体皮肤第二档（UV 岛拆分 + dn055/dn065/noTile + 派生法线；默认关，2026-12-28）

- 详见 `body_v2/README.md`。目标为 girl007a_04 body00（1024²）：`Pipeline/body_v2_uv_islands.py` 按网格邻接+位置焊接+UV 连通分岛 → 18 岛 / 16 皮肤岛（肤色分类 100% 命中，mask 覆盖 0.644）/ 11 个唯一 crop（镜像岛同 UV 合并），区域标签 leg_foot/torso/arm_forearm_hand/neck_head，overlay 与 crops 在 `body_v2/tex_src/`。
- 逐岛 ComfyUI img2img（`Pipeline/body_v2_img2img.py`，RealVisXL V5.0 + TTPLANET Tile 0.85，steps 28/CFG 4.5/dpmpp_2m/karras/seed 20261228）：dn055、dn065、noTile（无 Tile，denoise 0.55）三档，按岛 mask 羽化 10px 拼回整张，岛外逐像素原图；33 次运行全部 ok（单次 4–9s，首载 ~51s），产物 `body_v2/tex_src/girl007a_04_body00_d_{dn055,dn065,noTile}.png` + workflows。
- PBR 派生：Materialize GitHub 只有 Unity 源码无 exe、官方包需 key 表单；CHORD 未硬下；采用**自制 numpy/Sobel 近似**（`Pipeline/body_v2_pbr_derive.py`）：高通/中通高度→Sobel normal（strength 5）、|高通|→roughness（0.25–0.85，mask 内均值 0.629）、中通暗腔→AO（0.55–1.0，均值 0.877）；输出 `body_v2/pbr_src/T_Char_girl007a_04_BodySkinDetail_{n,r,ao}.png`；AO×0.6 以烘焙入 dn065 albedo（`_dn065_ao06.png`）近似。
- UE 试点（默认关）：`Pipeline/ue/apply_realism_body_pilot.py` 导入 7 贴图 + 4 MI 到 `/Game/CBJQ/RealismPilot/Body/`；C++ `r.CBJQ.PilotBody`（默认 0；1 dn055/2 dn065/3 noTile/4 best=dn065+PBR）或 `-CBJQRealismPilot2`(=4)，只作用于 girl007a_04 body00 槽，日志 `CBJQ_REALISM_PILOT body=..`；新增只读机位 `-CBJQPresetCloseupArm`（对 `Bip001-R-UpperArm`，视野 0.5m）。
- 验收：`body_v2/compare/shots/` 10 张手臂近景（5 档 × 2 风格）+ 2 张全身；`compare/arm_s{0,1}_board.png`、`arm_1to1_*`、`{shoulder,arm,hand}_1to1_s0_{before,best}.png`、`metrics.json`：MAE 0.0115（dn055）/0.0150（dn065）/0.0189（noTile）/0.0288（best）s0，PSNR 28.6–34.7，Tile 提饱和 ΔSat +0.009~+0.033，锐度略降，过曝增量 0。**1:1 手臂可见 UV 岛边界色块/明暗带接缝**（best 更明显），纹理以 noTile 最强但仍有大块色差；结论：不默认开启、不扩其他时装；若演示推荐保守 dn055（或纹理优先 noTile），best 不推荐。

## 7. R1-B3 身体皮肤第三轮（方案 2 整张 img2img + 方案 3 PBR-only，默认关，2026-12-29）

- 详见 `body_v3/README.md`。**方案 2**：`Pipeline/body_v3_img2img.py` 对整张 girl007a_04 body00（1024²，body00_skinmask 0.644）一次过 img2img（RealVisXL V5.0 + Tile 0.85，steps 28/CFG 4.5/dpmpp_2m/karras/seed 20261228，mask 外回贴原图）：`tile085_dn055`、`tile085_dn065`、`noTile_dn055` 三档产物在 `body_v3/tex_src/` + workflow json；整张生成无上一轮的岛间色块/硬边接缝，提饱和约 +0.009~+0.012，肤质更干净柔和。
- **方案 3**：复用 `body_v2/pbr_src/BodySkinDetail_{n,r,ao}`（仍为自制 numpy/Sobel 近似）；`Pipeline/ue/apply_realism_body_v3.py` 建 `v3_pbr_weak`（normal 1.0/roughScale 1.15/pore 1.0）与 `v3_pbr_strong`（1.4/1.3/1.2），DiffuseTex 保持原图、AO 不烘 BaseColor；另有 `v3_tile085_dn055`/`v3_tile085_dn065`/`v3_noTile_dn055`/`v3_tile085_dn055_pbr`。
- 开关：`r.CBJQ.PilotBody` 默认 0；1=整张 dn055，2=整张 dn065，3=PBR 弱，4=PBR 强，5=整张 dn055+PBR 强；`-CBJQRealismPilot2`=4；只作用 girl007a_04 body00。
- 中近景机位：新增只读 `-CBJQPresetBodyMid`（腰/胸到头顶，肩/臂/手清晰）；`body_v3/compare/shots_mid/` 12 张 1920×1080 No-NR HQ（before + m1..m5 × Realistic/Original），并排对比板 `mid_board_s0.png`/`mid_board_s1.png`（2400+ 宽，标注档位），1:1 裁切 `one_to_one/{shoulder,arm,hand}_s{0,1}_<mode>.png`，`metrics.json`：s0 MAE m1 0.0048 / m2 0.0061 / m3 0.0041 / m4 0.0033 / m5 0.0053（PSNR 36.6–44.9），s1 MAE 0.0046–0.0158（PSNR 31.7–41.8），ΔSat：方案 2 +0.008~+0.012、PBR-only ~−0.001；过曝增量 0。
- 目视结论：方案 2 整张无岛间接缝、无脏/油/过曝，变化可见但克制；方案 3 零接缝、零色偏、仅光影/粗糙度略细腻（m4 强档比 m3 略明显）。推荐：**首选方案 3 PBR 强档（=4）**（零风险、可扩其他露肤 outfit），想肉眼可见重绘选方案 2 `tile085_dn065`（=2）或 dn055（=1）；全部默认关。

## 8. R1-C 皮肤材质试点（颗粒 + 干湿/油光 + SSS 透红，纯材质层，默认关，2026-12-29）

- 详见 `skin_c/README.md`。`Pipeline/make_skin_c_roughness.py` 生成 12 张 RoughC（girl001/002/007 × Face/Body × weak/strong，`skin_c/rough_src/`）：旧 Rough 线性范围重映射（脸 0.28–0.54→0.24–0.58 / 0.22–0.62，身体 0.41–0.43→0.34–0.54 / 0.30–0.58），叠低频块 0.12/0.18 + 高频颗粒 0.04/0.06 + OilMask 油区压低（0.10/0.14）+ 干燥区抬升（0.03/0.05）。
- `Pipeline/ue/apply_realism_skin_c.py`：新 SP `SP_Char_Skin_CWeak/CStrong`（distance 1.6/2.0、color (1.0,0.28,0.18)/(1.0,0.25,0.16)、scattering 0.80/0.85）、新母材质 `M_Char_Skin_CWeak/CStrong`（克隆 `M_Char_Skin_V2`，只换 SP）、18 个试点 MI 到 `/Game/CBJQ/RealismPilot/SkinC/{weak,strong}/`（3 槽 × face/face_inst_2/body × 2 档；PoreTiling 脸 12/16 身体 14/20、PoreStrength 1.20/1.55、FinePoreStrength 0.75–1.0、Specular 0.46/0.50、SubsurfaceStrength 0.70/0.90、OilStrength/OilSpecBoost 提升、RoughnessTex=RoughC）。
- 开关：`r.CBJQ.PilotSkinC` 默认 0；1=weak 2=strong；`-CBJQRealismPilotC`=weak；替换 face/face_inst_2/body00 槽并按当前 MI 名查找 SkinC 同名 MI，日志 `CBJQ_REALISM_PILOT skinC=..`。默认 MI/材质/贴图不动，纯材质层无接缝。
- 出图：`skin_c/shots/` 18 张 1920×1080 No-NR HQ（3 槽 × before/weak/strong × Realistic/Original，Original 作高对比背光 SSS 观察组）；对比板 `skin_c/compare/board_s{0,1}_slot{0,1,2}.png`（2880 宽，标注档位）；1:1 裁切 `one_to_one/`；`metrics.json`：脸 MAE weak 0.008–0.023 / strong 0.017–0.024，肩臂 weak 0.008–0.034 / strong 0.015–0.034；Δlum/Δsat ≈0；ΔLap weak +0.0001~+0.0021、strong −0.0017~+0.0005；过曝增量 ≤1 px（Original slot1 肩臂 +8/+5 px，<0.001%）。
- 目视/结论：weak 颗粒更清晰、无塑料/蜡像/脏感，SSS 温和透红；strong 透红与颗粒更强、脸略柔亮；**推荐弱档（=1）**，默认保持 0；若要默认建议只把 weak 并入默认（待用户确认）。
