# Round AI-upscale-2 调查（全皮肤贴图 AI 4× 放大）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（本轮基线 HEAD `75ba020`；工作区另有其他 worker 未提交的 UE v2f 改动，未触碰）。证据目录 `Evidence\quality\2026-12-31-blender-ai-upscale-2\`。总控 `ses_d3654b110ffdQJEU91uWXBzmfB`。

## 1. Verified：skin_v2 实际加载的皮肤贴图（`Pipeline/blender/pilot_common.py` 实读）

- `SKIN_V2_TEX_DIR = Evidence/quality/2026-12-31-blender-skin-v2/textures`（L409）；`build_skin_material_v2()` 以 `SKIN_V2_TEXTURES`（L412–435）解析 8 个图像节点（L627–634）：
  - `DiffuseTex`（sRGB）、`BloodMaskTex`、`DetailAlbedoTex`、`RoughnessTex`、`OilMaskTex`、`NormalTex`、`PoreNormalTex`、`FinePoreNormalTex`（均 Non-Color）。
  - 公共：`detail = face_detail_d.png`、`oil = oilmask_r.png`（face/body 共用）。face：`face01_d.png, face_blood_r.png, face_roughc_weak_r.png, face_skin_n.png, face_pore_n.png, face_porefine_n.png`；body：`body00_d.png, body_blood_r.png, body_roughc_weak_r.png, body00_n.png, body_pore_n.png, body_porefine_n.png`。
  - 通道语义：`_r`/`FaceDetail_d` 在材质中按 `SeparateColor → POWER 2.2` 还原线性（gamma 预编码）；法线按 DirectX（G=Y-）取样并在材质里翻绿（`dx_flip_green=True`）；Pore/FinePore 用 UV×5.0 / ×9.0 平铺；`body00_d.png` 是 `girl001_01` 副本（`TextureLibrary` 同名首命中，A 实际加载版）。
- v2 `textures/` 14 张实际文件（`os.listdir` + PIL 实测，与 `skin-v2/textures/manifest.json` 一致）：

| 文件 | 作用 | 通道/尺寸 | 字节 | SHA256 前16 | 材质色彩空间/解码 |
|---|---|---|---:|---|---|
| `face01_d.png` | DiffuseTex face | RGBA 1024² | 863,683 | `0cc98ac563b6dba7` | sRGB |
| `body00_d.png` | DiffuseTex body | RGBA 1024² | 933,055 | `2d6015025082e22c` | sRGB（girl001_01 副本） |
| `face_skin_n.png` | NormalTex face | RGBA 1024² | 1,950,861 | `e9cfdbaa7b0b87d7` | Non-Color，DirectX→翻绿 |
| `body00_n.png` | NormalTex body | RGBA 1024² | 702,270 | `0f60f2bc7e5052ca` | 同上 |
| `face_blood_r.png` | BloodMaskTex face | L 1024² | 126,744 | `a10d8ffed659dab9` | Non-Color + pow2.2（R 通道） |
| `body_blood_r.png` | BloodMaskTex body | L 512² | 50,999 | `72f40dcb0c4058d7` | 同上 |
| `face_detail_d.png` | DetailAlbedoTex face+body | RGB 1024² | 167,076 | `88355e590b9d5595` | Non-Color + pow2.2，中心 0.5 |
| `face_roughc_weak_r.png` | RoughnessTex face | L 1024² | 426,085 | `8d3323d1a9fd5931` | Non-Color + pow2.2 |
| `body_roughc_weak_r.png` | RoughnessTex body | L 512² | 86,285 | `0d5b10437bf7f0ae` | 同上 |
| `oilmask_r.png` | OilMaskTex face+body | L 1024² | 64,338 | `2faf143087fbc2c5` | Non-Color + pow2.2 |
| `face_pore_n.png` | PoreNormalTex face | RGB 512² | 343,571 | `57ffedc2a7b54301` | Non-Color，DirectX→翻绿，UV×5 |
| `body_pore_n.png` | PoreNormalTex body | RGB 512² | 268,683 | `eed94597cdefc991` | 同上 |
| `face_porefine_n.png` | FinePoreNormalTex face | RGB 512² | 445,391 | `129aed37a142ba39` | Non-Color，DirectX→翻绿，UV×9 |
| `body_porefine_n.png` | FinePoreNormalTex body | RGB 512² | 369,410 | `29e698bd27bb35b6` | 同上 |

- 第 1 轮现状（`Evidence/quality/2026-12-31-blender-ai-upscale/`）：`textures/` 只有 `ai4x_face01_d.png`（4,895,623 B，SHA `66a89d14…`）与 `ai4x_body00_d.png`（4,729,972 B，SHA `0ad33e9a…`）；`B_textures/` 14 个文件中仅这 2 张 albedo 为 AI 4K、其余 12 张为 v2 原文件字节拷贝。渲染/指标脚本：`Pipeline/blender/render_ai_upscale_ab.py`（A/B 双端 `skin_v2=True`，`--tex-dir` 指定贴图目录，记录所有 `SK2 *` 图像节点实际路径/尺寸）、`Pipeline/make_blender_ai_upscale_board.py`（全图/ROI/高频/参考一致性 + 3 张审图板）。

## 2. 本轮 AI 放大与后处理（`_work/upscale_all.py`）

- 工具：`D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe`，模型 `realesrgan-x4plus-anime`，`-s 4 -f png`；输入 = `skin-v2/textures/` 12 张非 albedo 贴图（1024→4096、512→2048），albedo 复用第 1 轮 AI 4K 并原样拷入 `textures/`（SHA 不变）。
- 12 次调用全部 exit 0，单张 wall 1.06–2.55 s（合计 21.23 s；原始 RGBA 输出留在 `_work/ai_raw/`）。
- 后处理（只做约定处理，不调色）：
  - **法线（6 张：Normal 2 张 RGBA、Pore/FinePore 4 张 RGB）**：AI 原始输出按 DirectX 解码 `v = u8/255*2−1`（R=X, G=Y, B=Z），逐像素归一化为单位长度 `v/|v|`，再编码 `(v*0.5+0.5)*255` round 回 uint8；alpha=255；保持原文件通道数（RGBA/RGB）与文件名；**不做绿通道翻转**（DirectX 约定原样保留，由 Blender 材质在采样时翻绿）。
  - **灰度蒙版（5 张 L：Blood×2、RoughC×2、OilMask）**：AI 原始 RGBA → L（ITU-R 601 luma），uint8 clamp，保存为单通道 L（原名/原通道数）。
  - **Detail（`face_detail_d.png`，RGB）**：AI 原始 RGBA → 丢弃 alpha 保存 RGB（原通道数）。
- 归一化前后统计（`textures/manifest.json::files[].normal_stats`）：

| 贴图 | 源 xy_std | AI raw 平均长度（未归一化） | 归一化后 xy_std | 平均长度 源→后 | 平均 G（u8）源→后 | G>128 占比 源→后 |
|---|---:|---:|---:|---|---|---|
| `face_skin_n.png` | 0.0537 | 1.0002 | **0.0068** | 1.0007→1.0002 | 127.500→129.553 | 0.4420→**0.9941** |
| `body00_n.png` | 0.0789 | 1.0038 | 0.0758 | 0.9940→1.0006 | 126.914→127.779 | 0.3299→0.4129 |
| `face_pore_n.png` | 0.1525 | 1.0209 | 0.1377 | 1.0001→1.0002 | 127.502→131.430 | 0.4786→0.5704 |
| `body_pore_n.png` | 0.1080 | 1.0094 | 0.0943 | 1.0002→1.0004 | 127.498→130.005 | 0.4654→0.5558 |
| `face_porefine_n.png` | 0.1585 | 1.0204 | 0.1366 | 1.0001→1.0002 | 127.495→131.131 | 0.4778→0.5584 |
| `body_porefine_n.png` | 0.1194 | 1.0100 | 0.0952 | 1.0002→1.0004 | 127.503→131.112 | 0.4718→0.5949 |

  - 记录（不修正）：AI 放大 + 归一化后 4 张 Pore/FinePore 的 XY 方差下降 10–20%，且平均 G 上移 +2.5～+4 u8（G>128 占比 +8～12 个百分点，轻微 +Y 偏置）；`face_skin_n` 源本身近平坦，AI 输出几乎抹平（xy_std 0.0537→0.0068、99.4% G>128）。所有输出平均长度 ≈1.000（单位长度成立，最小 `z_lt0_frac` 见 manifest）。
- 蒙版/Detail 缩回源尺寸与源比较（`vs_src`，不调色，仅记录）：

| 贴图 | 输出尺寸/模式 | 字节 | 缩回后 Δmean (R,G,B) /255 | 缩回 MAE | \|Δmean\|>3 标记 |
|---|---|---|---|---:|---|
| `face_blood_r.png` | 4096 L | 1,044,403 | −0.559 / −0.559 / −0.559 | 1.209 | 否 |
| `body_blood_r.png` | 2048 L | 406,202 | +0.072 | 1.295 | 否 |
| `face_detail_d.png` | 4096 RGB | 950,627 | +2.410 / +2.163 / +2.376 | 2.328 | 否（最大 2.41） |
| `face_roughc_weak_r.png` | 4096 L | 814,042 | +1.958 | 2.877 | 否 |
| `body_roughc_weak_r.png` | 2048 L | 275,300 | +1.441 | 2.551 | 否 |
| `oilmask_r.png` | 4096 L | 688,017 | −0.962 | 1.374 | 否 |

## 3. A/B 素材与唯一变量

- A：`Evidence/quality/2026-12-31-blender-skin-v2/textures`（14 张 1024²/512 原版）。
- B：`Evidence/quality/2026-12-31-blender-ai-upscale-2/B_textures`（14 张全部为 AI 放大版：albedo=第 1 轮 AI 4K；其余 12 张=本轮 AI 4× + 后处理，原名/原通道数；`B_textures/manifest.json`：14/14 changed）。
- 材质参数（`SKIN_V2_PARAMS`）、场景/灯光/world/ground/pose/相机/采样/脚本（`render_ai_upscale_ab.py`，双端 `skin_v2=True`，仅 `--tex-dir` 不同）全部不变。
- 渲染日志实证（`{A,B}/render_log.json::diffuse_images`，每材质 8 个 `SK2 *` 图像节点）：A 全部 1024²/512² 来自 `skin-v2/textures`；B 全部 4096²/2048² 来自 `ai-upscale-2/B_textures`（`metrics.json.condition_check` 列出逐项映射；`same_bbox=true, same_cameras=true, same_material_nodes=true`）。
- 已知限制：`face01_d/body00_d` 复用第 1 轮；`body00_d_ue_girl001.png` 非 skin_v2 加载文件，未处理；法线 AI 放大导致的 XY 方差下降/G 偏置 **保留原样** 作为缺口记录。
