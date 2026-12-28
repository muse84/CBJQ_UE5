# R1-B 下载模型清单（仓库外，仅保存于 D:\ComfyUI9070\models\）

日期：2026-12-28　D 盘下载前余量 117.6GB，下载后余量 100.7GB（约 9.4GB 模型）

| 用途 | 文件 | 来源 URL | 大小（字节） | SHA256 | 校验 |
|---|---|---|---:|---|---|
| SDXL 写实 checkpoint | `D:\ComfyUI9070\models\checkpoints\RealVisXL_V5.0_fp16.safetensors` | https://huggingface.co/SG161222/RealVisXL_V5.0/resolve/main/RealVisXL_V5.0_fp16.safetensors | 6,938,065,488 | `6A35A7855770AE9820A3C931D4964C3817B6D9E3C6F9C4DABB5B3A94E5643B80` | Get-FileHash 实测与 HF LFS oid 一致 |
| SDXL ControlNet Tile Realistic | `D:\ComfyUI9070\models\controlnet\TTPLANET_Controlnet_Tile_realistic_v1_fp16.safetensors` | https://huggingface.co/TTPlanet/TTPLanet_SDXL_Controlnet_Tile_Realistic/resolve/main/TTPLANET_Controlnet_Tile_realistic_v1_fp16.safetensors | 2,502,139,104 | `FA2A5F2FEC814819C835403C778BE2C2437D147931921304569FCCEC2B45173C` | 实测与 HF LFS oid 一致 |

- 下载方式：HF 直连；`hf-mirror.com` 实际 302 回 HF CDN。单连接 curl 在 ~1–2MB/s（6.5GB 需 >1 小时），改用 12 线程 HTTP Range 并行下载器（每段 16MB，临时脚本在 `%TEMP%\opencode\pdl.py`，未入仓库），总耗时约 40 分钟（controlnet 470s + RealVis 2000s）。
- 模型只放在 `D:\ComfyUI9070\models\`（ComfyUI `extra_model_paths.yaml` 已指向），**未拷入 G:\CBJQ_UE5、未进 Git**。
- ComfyUI 服务：`D:\ComfyUI9070\start-trf.bat`（ROCm，127.0.0.1:8188，ComfyUI 0.47.0）；生成完成后已停止进程。未改 ComfyUI 全局配置，未装自定义节点（全部用内置节点）。
