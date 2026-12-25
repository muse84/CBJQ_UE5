# AMD 显卡上跑 DLSS / DLSS 5 Neural Rendering：可行性调研 spike（只读）

日期：2026-12-25  
仓库状态：`G:\CBJQ_UE5` HEAD `486c1b6`（`master`，工作区干净）  
范围：只读调研，不改引擎/驱动/项目源码；未下载任何 NVIDIA DLL、插件或社区安装包；未导入任何 `nvngx_*.dll`。  
结论先行：**DLSS 5 NR 对“纯 UE5.9 自研工程 + 官方 DLSS 5 UE 插件 + NeuralHub loader”目前不可直接落地；本机最先可落地的是 OpenSR v0.1.4 → v0.1.5 升级；DLSS 5 NR 留作 HWRT 稳定后的外部窗口级可选实验（保持 opt-in、不进仓库/CI）。**

---

## 1. 本机环境是否满足

| 项目 | 实测值（出处） | 要求 | 判定 |
|---|---|---|---|
| 系统 | Microsoft Windows 11 Pro（中文），Version 10.0.26300，Build 26300，64-bit（PowerShell `Get-ComputerInfo`） | Windows 11（NeuralHub / lmxxf） | **满足** |
| GPU | AMD Radeon RX 9070 XT（RDNA4 / gfx1201），另见 AMD Radeon(TM) Graphics（CPU 核显）与 OrayIddDriver | RX 9000 系列 | **满足** |
| 驱动 | `32.0.32031.5009`，Date 12/13/2026；注册表 `RadeonSoftwareVersion = 26.12.1`（`Win32_VideoController` / `Get-ItemProperty`) | Adrenalin 26.1.1+ | **满足**（26.12.1） |
| DXR | 历史 `hwrt_realistic.log`：`D3D12 ray tracing tier 1.1 and bindless resources are supported`；硬件 RT PSO 可编译 | DXR 可用（HWRT 路线） | **满足**（tier 1.1） |
| UE 5.9 引擎插件 | `Engine/Plugins` 全量 `.uplugin` 文本 grep `DLSS|Streamline|NGX|NRD`：**0 命中**；目录名匹配 `DLSS|Streamline|NRD|NGX|NeuralHub`：**无**；仅有 `Experimental/NeuralRendering`（含 `NeuralPostProcessing`）、`Experimental/NFORDenoise`、`OpenImageDenoise`、`OptiXDenoise`、`NNE/NNEDenoiser` | 官方 DLSS 5 UE 插件 / Streamline / NRD | **不具备（引擎未自带，未下载）** |
| 项目插件 | 仅 `CBJQ/Plugins/CBJQUpscale`（自研 OpenSR 接入） | 官方 DLSS 5 UE 插件 | **不具备** |
| OpenSR | `CBJQ/Binaries/ThirdParty/OpenSR/Win64/OpenSrRuntime.dll` 1,032,192 B + `opensr/*.spv` + `LICENSE` 35,823 B；本地缓存 `ReferenceCache/opensr/upstream_v0.1.4` | — | 本地为 v0.1.4（见第 6 节上游 v0.1.5） |

补充：NVIDIA 的 DLSS UE 插件不由 UE 官方引擎自带（通常经 NVIDIA 开发者渠道或 NVIDIA GitHub 分发）；本轮按约束未下载新插件，所以“官方 DLSS 5 UE 插件”在本机**不存在**。

---

## 2. 社区 AMD mod 到底 hook 什么

| 项目 | 形态 / 是否开源 | hook / 输入路径 | 是否要求游戏自己调用 `nvngx_*` | 许可证 / DLL 来源 |
|---|---|---|---|---|
| **danielblnc/DLSS-NR-on-AMD（NeuralHub）** 最新 Alpha v0.9.0（2026-11-18） | GitHub 仓库仅 README + Release 安装器 `NeuralHub_v0.9.0_setup.exe`（30,925,039 B，sha256 a8923446…），仓库 API license = Other/NOASSERTION，无源码 | 安装后在每个 DX12 游戏里装 mod loader，启动游戏并**在游戏图形设置里启用 DLSS/FSR/XeSS**；用户自行导入 `nvngx_dlssnr.dll`（310.8.0.0+，CC 模型需 310.9.16+），可选导入 `nvngx_dlssg.dll`/`nvngx_dlss.dll`/`nvngx_dlssd.dll`；End 呼出 overlay | **是**（明确要求 “DirectX 12 game that uses FSR, DLSS or XeSS”；v0.9 提到 Unreal 游戏把 DLSS 文件放插件目录时无需手动 NgxStandIn，但前提仍是游戏带 DLSS 插件/调用） | 重写实现（HIP kernels，自称非兼容层，不含 NVIDIA 代码/数据）；需用户自备合法 DLL；README Legal 声明 |
| **lmxxf/dlss5-on-amd-9070xt-porting** 0.46.1（2026-11-08） | 源码 MIT（NVIDIA binaries/weights 不在许可范围），Release 经 Quark/Gofile 分发非 GitHub | ① OptiScaler regular：面向**暴露 DLSS 的游戏**（README 验证 Stellar Blade / Lies of P），OptiScaler 把游戏 DLSS 调用应答为 FSR，ReShade add-on `dlss5-amd.addon64` 在 FSR 输入上先跑 NR；② **Magpie portable：任意游戏/窗口捕获**，网络放 FSR3_SR 槽、FSR4 补全屏幕，**无游戏运动矢量**，输入须 ≤1920×1080（720/900/1080 固定档）；③ OptiScaler-REFramework 仅 RE9 | ① 是（游戏需暴露 DLSS 调用）；② **否**（窗口级，任意程序）；③ 仅 RE9 | 代码 MIT；需用户自备 `nvngx_dlssnr.dll` 权重（从 310.9.16 模型提取）；依赖 AMD 驱动的 `amdhip64_7.dll`，无需 HIP SDK；约 1.2 GB VRAM@900p；离线单帧 900 档 ≈3.94ms、1080 档 ≈5.31ms |
| **RedDukeDev/dlss5-nr-amd-custom** | 仓库源码可见（kernels/runtime/docs MIT；third_party OptiScaler GPL-3.0、ZLUDA MIT/Apache-2.0、DXVK zlib、d4r GPL-3.0）；Release 包**自带 NVIDIA `nvngx_dlssnr.dll` 310.9.16.0** | 把包放到游戏 exe 旁（UE 为 `<game>\<name>\Binaries\Win64`），`setup_windows.bat` 把 OptiScaler fork 安装为 `dxgi.dll` 等并注入；游戏里开启 DLSS/FSR/XeSS 时由 upscaler 提供深度+运动矢量（效果最佳）；**不开 upscaler 也能在成品画面上跑，但无运动矢量**（Async 模式有拖影；默认同步→帧率=网络耗时）；需要 AMD HIP SDK for Windows | 开启 upscaler 路径：是；无 upscaler 路径：否（成品帧后处理，无 MV） | 运行时/内核 MIT；OptiScaler GPL-3.0、ZLUDA、d4r GPL-3.0；NVIDIA DLL 只在 Release 包（进仓库/分发风险高） |
| **philippraschke75-spec/HexNeural** v1.0.0（2026-11-17） | 自有 HIP kernels，接入 OptiScaler（AMDNR 计划随 v3.5.6 发布） | 通过 OptiScaler 插入游戏（Cyberpunk 2077 等展示），仅 RX 6000（RDNA2） | 是（经 OptiScaler） | 不适用于本机 RX 9070 XT；仅作生态参考 |

**共同点**：
1. 全部是“成品游戏内注入/DLL 代理/窗口捕获”方案（OptiScaler/ReShade/Magpie/dxgi proxy），没有一个是可被自研引擎直接链接的独立 NGX/DLSS 5 SDK。
2. NeuralHub 的 loader 只负责查找游戏、替换/转发游戏已发出的 DLSS/FSR/XeSS 调用；**它不会凭空给一个没有 DLSS/FSR/XeSS 调用的引擎创建 upscaler 调用**。
3. UE 侧要能被 NeuralHub 识别，游戏自身需带官方 DLSS 插件并调用 DLSS（官方插件再调 NGX/Streamline）；我们工程没有该插件，也没有任何 NGX/DLSS 调用（CBJQUpscale 走的是自研 `FSceneViewExtensionBase + ITemporalUpscaler`，不是 DLSS/FSR/XeSS）。

**对“UE5.9 自研工程 + 官方 DLSS 5 UE 插件 + NeuralHub loader”的判断**：
- 目前**没有文档/代码支持**这一组合。NeuralHub 仓库无源码且 README 只描述“对已支持 DLSS/FSR/XeSS 的 DX12 游戏安装 mod loader”；官方 DLSS 5 UE 插件在本机不存在且面向 NVIDIA 硬件（插件会调用 NVIDIA NGX/Streamline 的 DLSS-NR 入口）；RedDukeDev 的 OptiScaler fork + `NGX host` 是替代路线，也未声明兼容自定义 UE 插件。
- 要在我们工程走通，至少还要：取得并集成官方 NVIDIA DLSS 5 UE 插件（依赖 Streamline/NGX、引擎版本匹配），再让 `NgxStandIn`/NeuralHub 类替身在 AMD 上截获/转发插件的 NGX 调用；v0.9 说明提到“Unreal games that keep their DLSS files in plugin folders”只是让已有 DLSS 插件的 UE 游戏被 NeuralHub 识别，不能推断支持 UE 5.9 + DLSS 5 NR 自定义集成。风险/成本远高于本轮收益，结论是**不作为可落地路线，只作为远期观察项**。
- 在不改源码前提下，**唯一能立刻作用到本工程画面的外部路线**是 lmxxf 的 **Magpie portable 窗口捕获**（或 RedDukeDev 的 OptiScaler 成品帧模式）：它们只接收最终呈现帧，不要求游戏调用 NGX；代价是 1.2GB VRAM、每帧额外网络开销（≈4–5ms 起，且 Magpie/FSR 路径还要上采样 pass）、无游戏运动矢量（对快速移动/UI 可能有拖影），并且 HUD 也会被一起重建，属于“外挂后处理”，不适合作为仓库/CI 管线。

---

## 3. DLSS 5 NR 需要什么输入

- 推断期实际输入：**渲染的 color frame（HDR scene color）+ motion vectors**。NVIDIA 在 DLSS 5 技术说明/预览中给出的训练期输入（surface albedo、lighting semantics、surface normals、motion vectors、G-buffer 等）**只在训练时使用**；运行时消费的是 color + motion vectors（NVIDIA 新闻口径：“takes a frame's color and motion vectors as input”）。
- **不要求硬件光追缓冲**：NR 可以在纯光栅/无 RT 的画面（native、upscale、甚至低分辨率）上运行；RT/path tracing 只作为更高质量的源画面提升接触阴影/光散射等基线表现，不是前置条件。也不要求其他 DLSS 技术先开启。
- 因此：
  - 我们当前软件 Lumen（`r.Lumen.HardwareRayTracing=0`）**并不缺 NR 的输入**——color 有；运动矢量由引擎 TSR/OpenSR 路径在内部产生（OpenSR 插件已处理 MV），但社区外挂无法直接读我们引擎内部 MV，只能靠其各自的自动/光流或宿主 upscaler。
  - 社区实现的实际输入更窄：lmxxf 网络只吃**渲染分辨率 color**（OptiScaler 路径里 NR 自身时间历史每帧重置，由 FSR 宿主做时间累积；Magpie 路径连 MV 都没有）；RedDukeDev/NeuralHub 在 OptiScaler 路径需要游戏开启 upscaler 才拿到 depth+MV，否则只是成品帧后处理。
  - 若将来要“引擎内 DLSS 5 NR”，需要的是官方 DLSS 5 UE 插件 + Streamline/NGX（或社区 NGX host 兼容层）；这与 HWRT 无硬依赖，但要让源画面达到 NR 期望的质感，先稳定 HWRT 是值得的（见第 6 节路线 B）。
- 如后续试点 HWRT：当前 `run_preset_shots.ps1 -Hwrt` 只在本次进程追加 `-ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True` 与 `r.SkinCache.CompileShaders=1`（DefaultEngine.ini 不改），并在 `ApplyLightingPreset` 里设 `r.Lumen.HardwareRayTracing=1`、`r.Lumen.HardwareRayTracing.LightingMode=1`、`r.Lumen.HardwareRayTracing.Reflections=1`。软件 Lumen 的默认配置不动。

---

## 4. 许可 / 分发边界

| 资产/项目 | 许可 | 能否进 Git / 随仓库分发 | 备注 |
|---|---|---|---|
| NVIDIA `nvngx_dlssnr.dll` / `nvngx_dlss.dll` / `nvngx_dlssg.dll` / `nvngx_dlssd.dll` + 权重 | NVIDIA 专有 | **不得进 Git、不得随仓库分发**；只记本机路径+SHA（本轮未导入任何 DLL） | 必须由用户从自己合法持有的游戏取得 |
| OpenSR v0.1.4 / v0.1.5 runtime | GPL-3.0-or-later（`LICENSE` 已随 runtime 目录；v0.1.0 说明网络在启动时从用户自己的 `nvngx_dlss.dll` 310.5+ 构建，release 不含 NVIDIA 文件） | 仓库/插件里保留 GPL 声明与许可证；runtime 按现状不进版本库（沿用项目既有边界） | 升级到 v0.1.5 不改变 GPL-3.0-or-later 属性；商业分发前需按既定方案替换后端 |
| NeuralHub（danielblnc） | GitHub API license = Other/NOASSERTION；README Legal 声明不含 NVIDIA 代码/数据、需用户自备 DLL；无源码 | **不引入仓库**（安装器 exe 不进 Git）；如需试用只能在仓库外人工安装 | 闭源/许可不明，不能作为可分发依赖 |
| lmxxf/dlss5-on-amd-9070xt-porting | 代码 MIT；NVIDIA binaries/weights 不在 MIT 范围；Release 托管在 Quark/Gofile | **不引入仓库**（含 NVIDIA 权重的包不得分发）；仅可作外部手工实验 | 依赖宿主机 `dlss5-amd.addon64`/Magpie；GPL 宿主组件另行遵守 |
| RedDukeDev/dlss5-nr-amd-custom | kernels/runtime/docs MIT；third_party/optiscaler GPL-3.0、ZLUDA MIT/Apache-2.0、DXVK zlib、d4r GPL-3.0 | **不引入仓库**；其 Release 包自带 NVIDIA DLL，不得进 Git/分发 | 需 AMD HIP SDK；与 NeuralHub 无关 |
| HexNeural | 未使用（RDNA2 专用） | 不引入 | — |

**OpenSR GPL 声明是否还能保留**：能，且必须保留。本轮调研未引入任何会与 OpenSR GPL-3.0-or-later 冲突的代码到仓库；社区 mod 只作为外部工具书面评估，不链接、不复制、不随工程分发。

---

## 5. 结论与路线排序（可行性 × 收益 × 成本）

| 排序 | 路线 | 可行性 | 收益 | 成本 | 前置条件 | 结论 |
|---|---|---|---|---|---|---|
| **1（推荐，先做）** | **A：升级 OpenSR v0.1.4 → v0.1.5** | 高（同 GPL-3.0-or-later、同网络、上游 2026-12-25 刚发布） | 中低（性能：RX 9000 K 1440p/4K ≈+10%，L/M ≈+3–6%；更多颜色格式/动态分辨率更稳；**画质不变**） | 低（下载 21.4MB zip、校验 SHA256、比对 ABI/headers、替换 runtime、重拍 6 图 MAE、回归 gate） | 上游 zip `OpenSR-0.1.5.zip` sha256 `fce17938654b96632142cf430716184ca100f89ec5add058a30f2663005f3bae`；对比 `include/` 与 `OpenSrRuntime.dll` 导出 | **本轮落地候选**（第 6 节评估后执行或记录不升级原因） |
| **2（条件性，后置）** | **B：先稳定 HWRT，再评估 DLSS 5 NR（外部窗口级试验）** | HWRT：中（RX 9070 XT DXR 1.1 可用；上一轮 Realistic 首次破图/复跑正常，原因待查）；NR 引擎内：低；外部 Magpie/成品帧：中 | HWRT：中高（反射/GI 更准，尤其 Realistic 玻璃塔楼）；NR：高（观感提升明显，但仅成品帧/无引擎 MV） | HWRT 稳定化：低–中（3× 复跑、定位 RTPSO/冷编译/VRAM/驱动）；NR 外部试验：中（1.2GB VRAM、额外 4–5ms+、无 MV、HUD 被重建，需用户自备 DLL） | 先完成第 7 节 HWRT 3× 稳定；NR 只在仓库外人工试，不进 CI/默认 | HWRT 先落；NR 保持 opt-in 外部实验，**不写进默认** |
| **3（不推荐）** | **C：官方 DLSS 5 UE 插件 + NeuralHub/NGX loader 接入自研工程** | 低（本机无插件/Streamline/NRD；无 DLSS/FSR/XeSS 调用；NeuralHub 无源码且只文档支持已带 DLSS 的 DX12 游戏；官方插件面向 NVIDIA） | 潜在高，但不可控 | 高（获取/集成 NVIDIA 插件 + Streamline/NGX、等 UE 5.9 兼容、AMD 上截获未验证、许可/分发风险） | 无本地前置，纯 R&D；不满足“不下载新插件/不冒进”的约束 | **不可落地，仅观察；不硬上** |

**推荐**：先做 **A（OpenSR 0.1.5，低风险提速）**；同时做 **B 的前置——HWRT 3× 稳定性实验**（只改验证流程/不改默认），NR 本身不接入仓库，最多在仓库外做一次 Magpie/OptiScaler 手工观感试验并记录；**C 不做**。如果 OpenSR 0.1.5 的 ABI 不兼容或收益/风险不划算，则记录并保留 v0.1.4。

---

## 6. OpenSR 上游差异（截至 2026-12-25 检索）

| 版本 | tag commit | 资产 | 关键变化 |
|---|---|---|---|
| v0.1.4（本地） | e689b860dda5d9590f188ed22f83f99f8fe43d1e | zip 21,071,015 B | D3D12 USE_TIGHT_ALIGNMENT 修复；RX6000/Vulkan/ASI 修复；与 0.1.3 同 kernel/输出 |
| **v0.1.5（最新）** | c692928016efdf9a438ea34c052ed47355a4f378 | `OpenSR-0.1.5.zip` 21,374,107 B；`OpenSR-asi-0.1.5.zip` 20,408,881 B；`SHA256SUMS.txt` 170 B（main zip sha256 fce17938…） | RX 9000 更快且输出相同（K 1440p/4K ≈10%，L/M 3–6%）；新增 25 种颜色格式；动态分辨率可超过 feature size；create-without-memory 不再整会话关闭 OpenSR；RX 6000 跳帧重置修复；ASI 修复；**与 0.1.4 同网络**；在 RX 9070 XT + Windows 实测 |
| v0.1.3 | — | — | RX 6000 K kernel、RX9000 history texture 默认、8/10/11-bit 直接输出、实验 Vulkan/Linux 等 |

- 许可：GPL-3.0-or-later（上游 LICENSE 与本地 `CBJQ/Binaries/ThirdParty/OpenSR/Win64/LICENSE` 一致，需逐字节比对确认）。
- 风险：Release notes 未提 ABI 变化；需实际下载 zip 比对 `include/OpenSR.h` 等头文件、`OpenSrRuntime.dll` 导出表与 version 宏（本地插件编译期已按 v0.1.4 头文件链接；若新增/变更导出，需重编译 `CBJQUpscale`）。
- 是否保留：以第 7 节实际替换后的 MAE/目视与 6 图回归为准；收益是速度/格式/稳定性而非画质，若 MAE 与目视无差异且 gate 全过则保留升级。

---

## 7. HWRT 稳定化（待实测）

- 现状：RX 9070 XT DXR 1.1 可用；`-Hwrt` 通过进程级 `-ini` 开启，`DefaultEngine.ini` 不改。上一轮 Realistic 首次试点黑块/缺瓦（MAE 53.4），收口复跑正常，原因未定。
- 排查维度：RTPSO 冷编译（首次每个 RGS 10–18s，截图时机/28s 等待是否足够）、Distance Fields（`r.GenerateMeshDistanceFields=True` 已在 5c016d7 加入）、Nanite ray tracing（`r.RayTracing.Nanite`/`r.Lumen.HardwareRayTracing` 相关 cvar）、VRAM 峰值、驱动版本。
- 目标：Realistic / Original 各连续 3 次 `-Hwrt` 出图 ok，记录每次 exit/墙钟/MAE；产出 `Evidence/m6/hwrt/` 对比图（软件 Lumen vs HWRT）+ 指标表 + 结论（哪些场景可开、单机位代价）。若仍不稳定，落原因分析并保持 opt-in、不写默认。
- （本节结果在后续实测后回填。）

---

## 8. 来源（2026-12-25 检索）

- OpenSR releases: https://api.github.com/repos/OpenNeuralRendering/OpenSR/releases （v0.1.5 发布于 2026-12-25T02:29:59Z）
- NeuralHub: https://github.com/danielblnc/DLSS-NR-on-AMD （README master；Release v0.9.0: https://github.com/danielblnc/DLSS-NR-on-AMD/releases/tag/v0.9.0 ；releases API 返回安装器 30,925,039 B, sha256 a8923446…）
- lmxxf: https://github.com/lmxxf/dlss5-on-amd-9070xt-porting （README；0.46.1）
- RedDukeDev: https://github.com/RedDukeDev/dlss5-nr-amd-custom （README / THIRD_PARTY）
- HexNeural: https://github.com/philippraschke75-spec/HexNeural
- OpenNR-Installer: https://github.com/zmodelerlover/OpenNR-Installer
- DLSS 5 NR 输入（color + motion vectors，训练期额外 buffers 非运行时必需，不要求 RT 缓冲）：NVIDIA DLSS 5 技术新闻稿与 TechPowerUp / Igor'sLab / Jon Peddie 技术预览（2026-12 检索；NVIDIA 官方新闻口径为“takes a frame's color and motion vectors as input”，RT/path-traced 输入仅提升基线质量、不是前置）。
- 本机实测：`Get-ComputerInfo` / `Win32_VideoController` / 注册表 RadeonSoftwareVersion；`CBJQ.uproject` 与 `Engine/Plugins` 扫描；`Evidence/m6/preset_shots/hwrt_*.log`。
