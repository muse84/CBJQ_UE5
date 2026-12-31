# 开发机硬件与环境（2026-12-31 采集）

> 这是运行 UE 5.9 / Blender 的本机配置；另一台机器（跑外部 AI 的）配置未知，需由那台自行提供。

| 项 | 值 |
|---|---|
| CPU | AMD Ryzen 7 7800X3D（8 核 16 线程） |
| GPU | AMD Radeon RX 9070 XT（16GB；Blender 走 Cycles HIP；驱动 32.0.32031.5009）；另有虚拟显示器适配器（OrayIddDriver / GameViewer） |
| 内存 | 47.6 GB |
| 系统 | Windows 11 专业版 10.0.26300，x64 |
| 磁盘 | C: 237GB（剩余 44） / D: 745GB（剩余 100） / E: 477GB（剩余 41） / G: 238GB（剩余 28） / H: 32GB（剩余 14） / I: 86GB（剩余 43） |
| UE | 5.9（`D:\Epic Games\UE_5.9\UE_5.9`） |
| Blender | 5.2.6 LTS 便携（`D:\tools\blender-5.2.6`） |

实测（Blender 试点 / 渲染）：2K 2560×1440 Cycles HIP 128spp 11.96s；2000×1500 64spp 8.19s；1920×1080 64spp 7.88s（RX 9070 XT HIP）。
UE 构建/测试/gate 耗时见各 README 章节与 Evidence。
