# AI 放大皮肤贴图 → Blender 渲染对照：调查与取证

日期：2026-12-31。仓库 `G:\CBJQ_UE5`（基线 HEAD `ec8b163`；工作区原有未提交的 UE v2d 改动未触碰）。
证据目录：`Evidence\quality\2026-12-31-blender-ai-upscale\`。总控会话 `ses_d3654b110ffdQJEU91uWXBzmfB`。
目标：只做 Blender 对照渲染——把皮肤 albedo 用 AI 放大到 4K，在同一 skin_v2 材质/场景/机位下对比 A（当前 v2 1K 贴图）与 B（AI 4× 4K 贴图）。

## 1. Verified（实读/实测）

### 1.1 工具选型（≤10 步内定案）
- 本机 Python 3.12：`torch / torchvision / realesrgan / basicsr / onnxruntime / cv2` 均未安装（仅 numpy、PIL）；无已装 chaiNNer/realesrgan。
- Vulkan 可用：`C:\Windows\System32\vulkaninfo.exe --summary` → `deviceName = AMD Radeon RX 9070 XT`，apiVersion 1.4.367，driverVersion 2.0.424（离散 GPU）。
- 下载 **Real-ESRGAN ncnn Vulkan Windows 版**（GitHub `xinntao/Real-ESRGAN` release `v0.2.5.0`）：
  - URL：`https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip`
  - 下载 45,474,481 B，耗时 37.3 s；zip SHA256 `ABC02804E17982A3BE33675E4D471E91EA374E65B70167ABC09E31ACB412802D`
  - 解压到仓库外 **`D:\tools\realesrgan-ncnn-vulkan\`**（不污染仓库）：`realesrgan-ncnn-vulkan.exe` 6,161,408 B、`vcomp140.dll`、`models/`（`realesrgan-x4plus-anime.bin` 8,943,500 B + `.param` 30,290 B、`realesrgan-x4plus.bin` 33,424,520 B + `.param`、`realesr-animevideov3-x2/x3/x4` 各一组）。
  - 本机 `vulkaninfo` 探测成功即作为入口；无镜像重试（首次下载成功）。
- 模型试跑（256×256 裁切，2 个区域：脸颊/下巴与眼睑/睫毛线），`-s 4 -f png`：
  - `realesrgan-x4plus-anime`：2.18 s / 2.2 s，exit 0；眼睑/睫毛线边缘更锐、渐变干净。
  - `realesrgan-x4plus`：2.31 s，exit 0；略保留原图颗粒/噪声。
  - 对比图：`_work/crop_compare.jpg`（脸颊/唇）、`_work/cropb_compare.jpg`（眼睑）；逐块放大与 Bicubic 4× 对比，两者均无块状伪影，**选定 `realesrgan-x4plus-anime`**（二次元贴图专用，边缘更清晰）；`x4plus` 仅试跑未用于最终图。
- 全图命令与实测（GPU 自动选择，ncnn Vulkan）：
  ```
  D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe -i <v2_textures>\face01_d.png -o _work\full_face.png -n realesrgan-x4plus-anime -s 4 -f png
  D:\tools\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe -i <v2_textures>\body00_d.png -o _work\full_body.png -n realesrgan-x4plus-anime -s 4 -f png
  ```
  face：1024×1024 → 4096×4096，wall 2.16 s，exit 0；body：1024×1024 → 4096×4096，wall 2.24 s，exit 0。输出为 RGBA（alpha 实测 254–255，材质未接 Alpha，无影响）。README 提示 ncnn 分块推理可能有块间不一致；本图缩回源分辨率后检查（MAE 1.25/1.45）与 1:1 对比未见明显接缝（`_work/face_4k_1to1_compare.jpg`）。

### 1.2 皮肤 albedo 来源（先查 v2 实际加载路径）
- `pilot_common.build_skin_material_v2()` 默认贴图目录 = `Evidence/quality/2026-12-31-blender-skin-v2/textures`，alb 文件名固定为 `face01_d.png` / `body00_d.png`（`SKIN_V2_TEXTURES`）。上一轮 `B/render_log.json` 与 `textures/manifest.json` 证实：
  - `face01_d.png`：SHA256 `0cc98ac5…4d786e4f`，1024×1024，与 `Evidence/m6/blender_pilot/src/psk/Game/Characters/Girl/girl001/girl001_face01_d.png` 像素相同（= UE T_girl001_face01_d 导出）。
  - `body00_d.png`：SHA256 `2d601502…5edb12d`，1024×1024，= `girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png`（mean RGB 199/163/153）。原因：`TextureLibrary` 同名排序首命中 girl001_01 副本（skin-v2 `investigation.md` §1.4）；v2 的 B 已对齐到它，**当前 v2 材质实际加载的就是这张**。
  - `textures/body00_d_ue_girl001.png`（UE SkinC weak body MI 的 `T_girl001_body00_d`，mean RGB 228/173/157）**不被 `build_skin_material_v2` 加载**，因此本轮未放大、未接入（见缺口）。
- 结论：本轮 A/B 的 albedo 源 = v2 实际实际加载的 `skin-v2/textures/face01_d.png` 与 `body00_d.png`；放大后重命名为唯一文件名 `ai4x_face01_d.png`、`ai4x_body00_d.png`（见 §1.3）。

### 1.3 AI 4× 输出（`textures/`，清单见 `textures/ai_upscale_manifest.json`）
| 文件 | 源（v2 实际） | 源 SHA256 (前12) | 输出尺寸/模式 | 字节 | 输出 SHA256 | 缩回 1024 与源比较 |
|---|---|---|---|---|---:|---|---|
| `textures/ai4x_face01_d.png` | `skin-v2/textures/face01_d.png` | `0cc98ac563b6` | 4096×4096 RGBA | 4,895,623 | `66a89d14705c1c452262af9743cb8813921df70e1d8b6c57ba8f824635f404c5` | mean RGB 173.61/128.57/118.25 → 172.53/128.93/119.03；MAE 1.254；1024 尺度拉普拉斯 1.546→1.302 |
| `textures/ai4x_body00_d.png` | `skin-v2/textures/body00_d.png` | `2d6015025082` | 4096×4096 RGBA | 4,729,972 | `0ad33e9af20bf5fab6b6d518f94bdbfc384a757a04abca1f896f1b03a8fb1794` | mean RGB 199.01/162.72/153.34 → 198.26/163.27/154.59；MAE 1.449；拉普拉斯 1.850→1.910 |
- 4K 输出均值 RGB（未缩放）face 186.03/122.36/115.95、body 227.51/163.04/150.26 只因 4K 像素占比不同不可直接与 1K 比较；用“缩回 1024 后”比较更公平：AI 版略去饱和（R 略降、B 略升，约 0.5–1.3/255，肉眼几乎不可见，属模型重建偏差，**未做任何调色**）。
- 4K 1:1 对比（`_work/face_4k_1to1_compare.jpg`）：AI 4× 边缘/睫毛线明显比 Bicubic 4× 锐利，无块状伪影。

### 1.4 唯一变量与素材隔离
- A 目录：`Evidence/quality/2026-12-31-blender-skin-v2/textures`（14 张 v2 贴图，albedo 1024²）。
- B 目录：`Evidence/quality/2026-12-31-blender-ai-upscale/B_textures`（由 `_work/prep_b_textures.py` 生成）：
  - `face01_d.png` ← `textures/ai4x_face01_d.png`（4096²）
  - `body00_d.png` ← `textures/ai4x_body00_d.png`（4096²）
  - 其余 12 张（face/body Normal、Blood、Detail、RoughC、OilMask、Pore、FinePore）逐字节复制，`B_textures/manifest.json` 中 A_sha256 == B_sha256 全部断言通过（`same` 12 项）。
- A、B **都启用 skin_v2**（`render_ai_upscale_ab.py` 固定 `skin_v2=True`），材质参数完全一致（`RANDOM_WALK_SKIN`，78 节点），唯一变量 = albedo 贴图。
- `render_log.json` 的 `diffuse_images` 实证：A 三个皮肤槽 `SK2 DiffuseTex` 加载自 `skin-v2/textures/...`，尺寸 **[1024, 1024]**；B 加载自 `ai-upscale/B_textures/...`，尺寸 **[4096, 4096]**。A/B 的 bbox、三机位相机参数、`material_nodes` 完全一致（`metrics.json.condition_check`：same_bbox=true、same_cameras=true、same_material_nodes=true）。

### 1.5 场景与相机（与 skin_v2 A/B 完全一致）
- Blender 5.2.6 LTS，Cycles，HIP → GPU（AMD Radeon RX 9070 XT），128 spp，adaptive 0.02，OIDN denoise，2560×1440，frame 60，AgX Medium High Contrast，world 0.55，hero 3 点光 + top，ground z=0，girl001_body rig `rot_z=−90°`（pose = `girl001_ui_login01` frame 60）。
- 相机：face 85mm d=1.25 az14 el1 z_frac 0.09746；bust 50mm d=1.25 az18 el2 z_frac 0.21378；hero 55mm d=5.0228 az28 el5 fill 0.86。
- 新脚本 `Pipeline/blender/render_ai_upscale_ab.py`（复用 `render_skin_v2_ab.py` 结构；`--variant A|B --outdir --tex-dir(默认按 variant) --device --samples --res --frame --only`；额外记录 `diffuse_images`）。

## 2. Derived

- 4K albedo 在 2560×1440 渲染里变化的来源：face 特写在画面里脸部宽约 600 px、贴图 UV 覆盖 1024 px，采样时 4K 贴图被滤波器/mip 缩小约 4×；纯皮肤 ROI 高频能量 +10.4%（hp_rms σ=2）/+7.6%（Laplacian），说明 AI 锐化在缩小后仍有少量保留；主要可见差异在唇线/鼻孔边缘（A 略糊、B 略锐）和 AI 重建带来的轻微去饱和（Δsat ≈ −0.004，约 −3% 相对值）。
- 渲染耗时 B 比 A 慢约 0.5–0.6 s/张（face 16.58→17.13、bust 14.55→15.16、hero 12.26→12.35；总 44.47→46.09 s），主要是 4K PNG 解码/打包，不是采样变慢。

## 3. Unknown / 缺口

- 只放大了 albedo（face01_d、body00_d）；Normal / RoughC / Blood / Detail / OilMask / Pore / FinePore 仍是 1K（或 512）原图，未 AI 放大。
- 未放大 `body00_d_ue_girl001.png`（UE 原 MI 的较亮 body 底色），B 只对齐 v2 实际加载版；若要接 UE 或换 UE 底色需另跑一次放大。
- 4K 贴图在 UE 内的导入/BC 压缩/流送影响未测；只在 Blender 2K 渲染下验证。
- 未量化 ncnn 分块接缝（缩回 1K 的 MAE 与 1:1 目视未见，但没有逐块边界检测）。
- 未做多模型横向 A/B（只试跑了 x4plus 的 256 裁切，未整图渲染对比）。
