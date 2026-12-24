# OpenSR v0.1.4 阶段0 独立离屏验证台

仅在本机离屏 D3D12 环境验证上游官方 OpenSR（非 ASI 注入包）v0.1.4，不注入游戏、不装 ReShade/OptiScaler、不改系统环境变量、不修改 D 盘游戏文件或 `ReferenceCache` 官方包文件。

## 目录约定
- 工具/源码：`G:\CBJQ_UE5\Tools\OpenSRProbe`（`probe.cpp`、`opensr_api.h`（精确 tag v0.1.4）、`opensr_probe.exe`、`make_report.py`、`run_probe.ps1`）
- 输出与证据：`G:\CBJQ_UE5\Evidence\opensr`（`report.json`、`check.json`、各组 `*.json`、控制台日志、运行时日志 `opensr_<tag>.log`、原始 RGBA16F 与 tonemap 后 PNG）
- 权重/pipeline 缓存：`G:\CBJQ_UE5\Generated\opensr_cache`（通过 `OsrCreateInfo.cache_dir` 显式传入）
- 数据目录（`OsrCreateInfo.data_dir`）：`G:\CBJQ_UE5\ReferenceCache\opensr\upstream_v0.1.4\extracted\opensr`。依据头文件注释默认值是 `<runtime DLL 目录>\opensr`，该目录直接含 `.spv`（无嵌套 `opensr\opensr`）。

## 一键复现
在 PowerShell 中执行：
```powershell
powershell -ExecutionPolicy Bypass -File G:\CBJQ_UE5\Tools\OpenSRProbe\run_probe.ps1
```
脚本会把 MinGW `bin` 临时加入**当前进程** PATH（不持久化），用 `g++ -std=c++17 -static` 编译，依次跑 `Check`、预设 K/L/M 的 1280×720→1920×1080 与 1920×1080→1920×1080（每组 32 帧积累历史 + 1 帧 `OSR_FRAME_RESET`），再生成 PNG 和 `report.json`，最后确认无残留 `opensr_probe` 进程。

## ABI / 头文件要点（v0.1.4 实测依据）
- 导出只有 `OsrGetApi(uint32_t abi_version, OsrApi* api)`；D3D12 用 `OSR_ABI_VERSION=1`。
- 结构体首字段 `size` 必须设为 `sizeof(...)`（`OsrCreateInfo`、`OsrFrame`、`OsrInfo`）。
- 此版本要求 `OSR_CREATE_HDR | OSR_CREATE_MV_LOW_RES`；测试另加 `OSR_CREATE_AUTO_EXPOSURE`（不绑 1×1 exposure 纹理）。
- 运行时内部会把 color/depth/motion 转到 `COPY_SOURCE`、output 转到 `COPY_DEST` 再恢复成 `OsrTexture.state`；宿主测试传 color/depth/motion=`COPY_SOURCE`、output=`UNORDERED_ACCESS`。
- 结果：`OsrInfo` 提供 `gpu_ms_last`、`gpu_ms_average`、`gpu_ms_parts[4]`（时间戳查询异步回读，前几帧 `gpu_ms_last` 可能为 0）；`OSR_FRAME_RESET` 用于相机切换清历史；`Destroy` 前设备需空闲。

## 许可证
仓库许可：`MIT-PERMISSION` 只授予三位指定自然人，其他用户适用 `GPL-3.0-or-later`（`opensr_api.h` 头为 `SPDX-License-Identifier: GPL-3.0-or-later`）。本机个人测试在许可范围内；如需分发或超出个人本地测试使用，须按 GPL-3.0-or-later 履行义务。详见 `report.json` 的 `license_note`。
