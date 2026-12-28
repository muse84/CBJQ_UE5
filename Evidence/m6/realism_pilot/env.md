# 本机图像生成环境探针（R1 步骤 1）

日期：2026-12-28　只读探测 `D:\ComfyUI9070`

## 结论（30 分钟内可跑组合：没有）

- ComfyUI 安装存在且可启动：`D:\ComfyUI9070\start-trf.bat` → `cd D:\ComfyUI9070\TRF\ComfyUI_windows_portable\ComfyUI`，`python_embeded\python.exe main.py --listen 127.0.0.1 --port 8188 --use-pytorch-cross-attention --disable-dynamic-vram ...`，`EXTRA_MODEL_PATHS=D:\ComfyUI9070\models`（ROCm + MIOpen + TBB 配置，AMD 专用启动脚本）。
- GPU：AMD Radeon RX 9070 XT（16GB 显存，系统 AdapterRAM 32 位截断显示 4.29GB）。可走 ROCm 推理，但本机现有模型是 **Flux/Anima/MOSS 系**，不是 SDXL ControlNet Tile 工作流。
- 现有 `D:\ComfyUI9070\models`：
  - `checkpoints`（1）：`anima-turbo-v1.2b.safetensors`（3.99GB，动漫系，不是写实 SDXL）
  - `diffusion_models`（2）：`anima-turbo-v1.2b.safetensors`、`flux1-dev-fp8.safetensors`（16.4GB）
  - `unet`（2）：`MOSS\miaomiaoHaremMOSS_baseV11_int8.safetensors`、`MOSS\moss_image_sft_int8_convrot.safetensors`
  - `text_encoders`（5）：`clip_l`、`t5xxl_fp8_e4m3fn`、`gemma_2_2b_fp16`、`qwen3.5_9b_int8_convrot`、`qwen_3_06b_base`
  - `vae`（3）：`ae`、`flux2-vae`、`qwen_image_vae`
  - `loras`（65）：`afrobull_v2`、`alt_Krea2_*`、`alt_MOSSImage_*`、`art2_MOSSImage_*` 等（动漫/风格 LoRA，无写实皮肤专用）
  - `controlnet`：**目录不存在**（0 个模型）
  - `upscale_models`：**目录不存在**（0 个模型）
  - `clip_vision` / `ipadapter`：空
- 自定义节点 60+（含 ComfyUI-Spectrum-MiniMax-H3、ComfyUI-Anima-*、ComfyUI-GGUF、rgthree、kjnodes、was 系等），但缺 SDXL 写实 checkpoint、ControlNet Tile/Union、写实皮肤 checkpoint、放大模型。
- 要在 30 分钟内跑出「SDXL + ControlNet Tile 写实皮肤 img2img」需要额外下载：SDXL 写实 checkpoint（约 6–7GB）、controlnet-union-sdxl 或 TTPLanet SDXL ControlNet Tile Realistic（约 2–3GB，需自带/补 SDXL VAE、CLIP 已在但 SDXL 需 `clip_g`/`sdxl_vae` 对应文件）、可能还有 Realistic Skin 模型/LoRA；下载量 ≥9GB 且 ROCm 首次编译/显存占用不确定，**超出 30 分钟预算**，按任务要求直接跳到第 3 步（不做假图、不下载大模型进仓库）。
- 建议模型/工作流（后续做步骤 2 时）：`TTPLanet SDXL ControlNet Tile Realistic`（或 `controlnet-union-sdxl-1.0`）+ 任一 SDXL 写实皮肤 checkpoint（如 RealVisXL / Juggernaut XL 系列）+ 1024 分辨率、weight 1.0、denoise 0.3/0.45 两档、mask 只覆盖皮肤区；输出与原图同 UV（先按现有 albedo 512/1024 原尺寸输出）。备选 `MiniMax H3 Image Edit`（本机有 `ComfyUI-Spectrum-MiniMax-H3` 节点但缺 SDXL 写实链路与参考图工作流配置，需另行验证）。
