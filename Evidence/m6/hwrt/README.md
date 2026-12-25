# HWRT 稳定性复测与软件 Lumen 对照（2026-12-25，OpenSR 0.1.5）

机位：`L_M5_Mission` 固定 preset 机位（`GPresetShotCamOffset (1100,-1400,560)` 看向 `(60,0,120)`，FOV60，实际输出 1423×889）；开启方式仅 `run_preset_shots.ps1 -Hwrt`（进程级 `-CBJQHWRT -ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True -ini:Engine:[/Script/Engine.RendererSettings]:r.SkinCache.CompileShaders=1`），**`DefaultEngine.ini` 默认未改**。软件基线为 0.1.5 运行时下同机位 `preset_shots/{realistic,original}.png`。

环境：RX 9070 XT（16 GB）、Adrenalin 26.12.1（驱动 32.0.32031.5009）、DXR tier 1.1、Windows 11 Build 26300、UE 5.9、OpenSR 0.1.5、`r.GenerateMeshDistanceFields=True`。

## 1. 连续 3 次结果（每次 Realistic + Original 各一次）

| 轮次 | 进程 exit | 整轮墙钟 | 显卡专用显存峰值（全适配器） | 进程专用显存计数值 | 日志坏模式/OOM/设备丢失 | Realistic 图 | Original 图 |
|---|---|---|---|---|---|---|---|
| run1 | 0 | 84.1s | 10,137 MB | 39,036 MB | 0 | 正常 | 正常 |
| run2 | 0 | 85.5s | 10,173 MB | 39,095 MB | 0 | 正常 | 正常 |
| run3 | 0 | 84.7s | 10,154 MB | 39,113 MB | 0 | 正常 | 正常 |

- 每轮含两次独立启动（Realistic 然后 Original），各含 28s 固定截图等待；`run1` 单风格墙钟 41.4s / 41.2s，swap failed 均 0（0 / 601 槽；`CBJQ_M6_PRESET_SHOT` 正常）。
- 显存峰值约 **10.15 GB / 16 GB**，无 `Out of memory` / `Out of video memory` / `Device lost` / `Device removed`，日志 `Ray tracing is enabled.` 6/6；3 轮日志中无未命中缓存的 `Compiled Lumen*HardwareRayTracingRGS ... ms` 行（PSO 已在更早一次 0.1.5 单跑中生成，当时记录 108–320 ms/个）。
- 图像：`run1` 两张已目视确认完整（无黑块/缺瓦/蓝黑天空）；合成对照图 `compare/realistic_sw_vs_hwrt.png`、`compare/original_sw_vs_hwrt.png`（左上软件 Lumen，其余为 run1/2/3）已生成。每轮原始 PNG/LOG/summary 在 `run{1,2,3}/`，显存采样在 `runs_vram.json`。

## 2. 软件 Lumen vs HWRT（同机位 MAE，0–255 标度）

| 轮次 | Realistic MAE / p99 / max / 变化像素比(>2) | Original MAE / p99 / max / 变化像素比(>2) |
|---|---|---|
| run1 | 5.04 / 37 / 184 / 75.6% | 5.69 / 34 / 192 / 84.9% |
| run2 | 4.32 / 29 / 164 / 73.5% | 6.24 / 39 / 198 / 85.3% |
| run3 | 5.28 / 40 / 187 / 76.1% | 6.23 / 39 / 199 / 85.5% |

轮间一致性（HWRT 自己 vs 自己）：Realistic 1v2 MAE 1.87 / 1v3 1.28 / 2v3 2.20；Original 1v2 3.85 / 1v3 3.85 / 2v3 2.72。差异主要来自 Lumen RT 反射/间接光的采样与时域噪声（Original 更暗、噪声占比更高），三组均无结构性破图。完整数据 `hwrt_metrics.json`。

## 3. 首次 Realistic 破图原因分析

已知事实：

1. 第一次 HWRT 试点（旧运行时 0.1.4、冷 PSO 缓存）：`hwrt_realistic.png` 上半黑块/缺瓦/蓝黑天空，MAE 53.4；同轮 `hwrt_original.png` 正常（MAE 5.0）。日志显示 4 个 Lumen 硬件 RT PSO 冷编译：`LumenRadianceCacheHardwareRayTracingRGS` ≈10.3s、`LumenReflectionHardwareRayTracingRGS` ≈12.9–17.8s、`LumenScreenProbeGatherHardwareRayTracingRGS` ≈14.0s，总耗时与 CPU 竞争叠加。
2. 当前 0.1.5 + 已有 PSO 缓存：0.1.5 第一次单跑 PSO 编译仅 108–320 ms/个，之后 3 轮 0 次新编译；6/6 图正常。
3. 资源：显存峰值 10.15 GB（<16 GB），无 OOM/设备丢失/RHI Error；`r.GenerateMeshDistanceFields=True` 自第 12 节起已启用；Nanite 未显式开关，但 Area01 是导入的非 Nanite StaticMesh/ISM，多数材质为普通不透明/半透明，未见 Nanite RT 相关报错。

判断（按证据强弱）：

- **最可能（强证据）**：冷 RTPSO/shader 编译与 28s 固定截图窗口的竞态。首次运行同时要完成 4 个 Lumen RGS 的 RTPSO 编译（10–18s/个）+ 首次硬件 RT 场景构建，28s 等待不足或恰好在资源未就绪时截图，导致 Realistic 帧黑块/缺瓦；Original 在随后独立进程启动时 PSO 已缓存，所以正常。缓存变暖后（0.1.5 单跑只 0.1–0.3s/个）3/3 稳定。
- **排除**：显存耗尽（10.15/16 GB，无 OOM/Device lost）；驱动崩溃（无设备移除日志）；Distance Fields 缺失（已开启，软件 Lumen 正常）；XML/资产缺失（同场景软件 Lumen 3/3 正常）。
- **未证实**：缺少首次冷启动期间逐帧 GPU 时间线/进程级 VRAM 采样；未通过清驱动 PSO 缓存重放 0.1.4 冷启动；Nanite RT 未单独做开关对照。因此不宣称已 100% 定位到单一根因，按“冷缓存首跑不稳定，暖缓存稳定”处理。

## 4. 单机位代价与结论

- 墙钟（0.1.5，同机位）：软件 Realistic 33.7s / Original 26.6s（含 12s 等待）；HWRT 单风格约 41.4s / 41.2s（含 28s 等待）。两者固定等待相差 16s，且包含冷/暖 shader 缓存与进程启动波动，**不是 GPU 帧耗时**；本轮不做全量性能，HWRT 真实帧时间/帧率未测（继续后置）。
- 显存：HWRT 单机位系统级专用显存峰值约 10.15 GB；软件 Lumen 未单独采样峰值。
- 结论：**RX 9070 XT + Adrenalin 26.12.1 上，Realistic 与 Original 在 PSO 缓存已暖时可稳定开启 HWRT（3/3 轮、6/6 图正常）**；首次冷启动存在 Realistic 破图风险（最可能是 RTPSO 冷编译竞态）。保持 `-CBJQHWRT`/`run_preset_shots.ps1 -Hwrt` **opt-in**，不写入 `DefaultEngine.ini` 默认；若首次开启，建议先单跑预热一次并给足 >45s 冷启动/编译时间。画质收益：Original 主要是反射/间接光更稳（与软件 MAE≈5.7–6.2）；Realistic 同样有可见的间接光/反射细节变化，但需在有缓存的前提下使用；不做“全场景默认开启”结论。
