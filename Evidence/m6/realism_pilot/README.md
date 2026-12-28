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
