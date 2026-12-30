# Blender 无头管线（CBJQ 试点）

用 **Blender 5.2 LTS 便携版 + io_scene_psk_psa 10.0.1（扩展）** 做离线资产预览/QA 与角色渲染。
不依赖 UE 工程；UE 的 `Content/Config/Source` 零触碰。资产从只读的 `G:\cbjq_recon` / `D:\cbjq` 经 UModel 导出到 `Evidence/m6/blender_pilot/src/psk/`（Evidence 已 gitignore，大图不入 Git）。

## 1. 环境（便携安装，不写系统目录）

| 项 | 值 |
|---|---|
| Blender | 5.2.6 LTS（`blender-5.2.6-windows-x64.zip`，405,737,032 B，build `7ff2de0bb2c1`，Python 3.13.13） |
| 安装位置 | `D:\tools\blender-5.2.6\`（2026-12-30 从临时目录迁入；内建 `portable/`，配置/扩展全部随目录；备份位置 `C:\Tools\blender-5.2.6\`） |
| 下载源 | `https://mirrors.ocf.berkeley.edu/blender/release/Blender5.2/blender-5.2.6-windows-x64.zip`（blender.org 下载地址被 Cloudflare 403） |
| 扩展 | `io_scene_psk_psa` 10.0.1（DarklightGames，`blender_version_min=5.0.0`），98,984 B，SHA256 `463DC118DCFC1FB1A668921243F97BE95E7CE6D2FA367C6DB13E88BC43067C23` |
| 扩展来源 | extensions.blender.org 扩展仓库（`add-on-io-scene-psk-psa-v10.0.1.zip`） |
| 安装命令 | `blender.exe --command extension install-file -r user_default <addon.zip>`（落在 `portable/extensions/user_default/io_scene_psk_psa`） |
| 模块名 | `bl_ext.user_default.io_scene_psk_psa`（脚本里用 `bpy.ops.preferences.addon_enable` 启用；`--factory-startup` 时不会默认启用） |

## 2. 无头命令

```powershell
# 可执行文件解析顺序：$env:CBJQ_BLENDER_EXE -> D:\tools\blender-5.2.6\blender.exe -> C:\Tools\blender-5.2.6\blender.exe
$B = if ($env:CBJQ_BLENDER_EXE) { $env:CBJQ_BLENDER_EXE } else { 'D:\tools\blender-5.2.6\blender.exe' }

# 导入验证（写 Evidence/m6/blender_pilot/import_report.json）
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 `
  -P G:\CBJQ_UE5\Pipeline\blender\pilot_import.py

# 最终渲染（hero_girl001_2k.png 2560x1440 + contact_sheet.png 2000x1500 + render_report.json）
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 `
  -P G:\CBJQ_UE5\Pipeline\blender\pilot_render.py -- `
  --device HIP --hero-samples 128 --sheet-samples 64

# 快速预览（1280x720 / 1000x750，24/16 采样，输出 preview_*.png）
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 `
  -P G:\CBJQ_UE5\Pipeline\blender\pilot_render.py -- --preview --device HIP

# 等价的包装脚本（自动找 blender.exe，固定 -b --factory-startup --disable-autoexec --python-exit-code 1 -P）
powershell -NoProfile -ExecutionPolicy Bypass -File Pipeline\blender\run_blender.ps1 -FactoryStartup `
  -Script pilot_render.py -ScriptArgs '--preview','--device','HIP'
```

> **约定（2026-12-30）**：以后给用户看效果图/展示图（渲染图、展板、转台）默认用 Blender 出图；新路径冒烟 1920×1080 / 64 采样 HIP 实测 wall 8.9 s（渲染 7.88 s），产物 `Evidence/m6/blender_pilot/stable_smoke.png`（不入 Git）。

`pilot_render.py` 参数：`--device HIP|CUDA|OPTIX|ONEAPI|CPU`、`--hero-samples`、`--sheet-samples`、`--hero-res 2560x1440`、`--sheet-width 2000`、`--hero-frame 60`、`--sheet-frame 20`、`--only hero|sheet`、`--preview`、`--src`、`--anim`、`--outdir`。
`--python-exit-code 1` 必须放在 `-P` 之前；脚本出错会返回非 0。

## 3. 资产导出（UModel，只读源）

```powershell
$RECON = 'G:\cbjq_recon'
$key = (Select-String -Path "$RECON\解包工具实测记录.md" -Pattern '-aes=(0x[0-9A-Fa-f]+)').Matches[0].Groups[1].Value
$exe = "$RECON\tools\umodel-snowbreak\umodel_materials.exe"
$dst = 'G:\CBJQ_UE5\Evidence\m6\blender_pilot\src\psk'
# 身体 / 时装 / 武器
& $exe -export -psk -png -game=snow "-aes=$key" -path=D:\cbjq\_umodel_probe_paks "-out=$dst" girl001_body01_skm
& $exe -export -psk -png -game=snow "-aes=$key" -path=D:\cbjq\_umodel_probe_paks "-out=$dst" girl001_01_body01_skm
& $exe -export -psk -png -game=snow "-aes=$key" -path=D:\cbjq\_umodel_probe_paks "-out=$dst" wp07a_a001a_sm
# 脸（独立 SKM，必须导，否则脸上是黑洞）
& $exe -export -psk -png -game=snow "-aes=$key" -path=D:\cbjq\_umodel_probe_paks "-out=$dst" girl001_face01_skm
& $exe -export -psk -png -game=snow "-aes=$key" -path=D:\cbjq\_umodel_probe_paks "-out=$dst" girl001_01_face01_skm
```

- 姿态动画（PSA）直接用 `G:\cbjq_recon\anka_pack\animations` 里的现成 PSA：
  - 角色 girl001：`legacy_raw/rep_girl001__girl001_ui_login01.psa`（200 骨 / 166 帧 / 1.63 MB）
  - 时装 girl001_01：`girl001_01/Anim/girl001_01_spine_stand.psa`（173 骨 / 80 帧；时装骨架 168 骨，缺 5 骨仅告警）
- 每个材质槽 `<slot>.props.txt` 携带贴图映射（`DiffuseColor`/`NormalMap`/`MaterialMap`/`IDMap`/`SpecularTexture`）和标量（`RoughnessScale`/`E_EmissiveLevel` 等），`pilot_common.TextureLibrary` 用它们找 PNG。
- 贴图命名：`_d` BaseColor(sRGB)，`_n` 法线（DirectX，G 需翻转），`_r` MaterialMap（R=金属，G=粗糙，B=自发光；实测 B≈0），`_a` ID Map（本轮未接）。

## 4. 脚本

| 文件 | 作用 |
|---|---|
| `pilot_common.py` | 共用：启用扩展、PSK/PSA 导入与统计、贴图/材质重建（`build_material`）、`attach_face`（脸挂到 `Bip001-Head`）、`duplicate_rig`、灯光/世界/地面、Cycles 设备与输出 |
| `pilot_import.py` | 导入 girl001 身体 + 脸、girl001_01 时装 + 脸、wp07a 武器、两段 PSA，输出骨骼/面数/材质/骨架差异/动画运动统计到 `import_report.json` |
| `run_blender.ps1` | 启动包装：`CBJQ_BLENDER_EXE` 或默认 `D:\tools\blender-5.2.6\blender.exe`，统一 `-b --factory-startup --disable-autoexec --python-exit-code 1 -P` |
| `pilot_render.py` | 角色 2K 主图（Cycles，3 点光 + 渐变世界 + 地面）+ 3 列 × 2 行接触表（下排正面、上排侧面，正交相机，带标签）+ `render_report.json` |

## 5. 材质规则（`pilot_common.build_material`）

- BaseColor：`_d`（sRGB）→ Principled `Base Color`；`_r` → SeparateColor：R→`Metallic`，G×`RoughnessScale`→`Roughness`（下限 0.12），B×`E_EmissiveLevel`→`Emission Strength`（发光色=BaseColor）。
- Normal：`_n`（Non-Color）→ SeparateColor → G 取 `1-G`（DirectX→OpenGL）→ CombineColor → NormalMap。
- 无 `_r` 的槽：skin（parent `character_skin_mat`）Roughness 0.42 + Subsurface 0.12；hair（`Character_hair_mat`）Roughness 0.32；`_d` 的 Alpha 接到 `Alpha`（hair / part / iconmask 槽）。
- `*_shadow_inst`（hair01_shadow、eye01_shadow）是 UE 专用投影/遮罩壳，Cycles 里改为全透明 BSDF，避免把脸刷黑。
- 皮肤/眼睛：face01 的 4 个槽（`girl001_face01_inst`、`_inst_2`、`girl001_eye01_inst`、`girl001_eye01_shadow_inst`）来自同一 `TextureLibrary`，贴图 `girl001_face01_d.png` / `girl001_eye01_d.png`。

## 6. 踩坑速查（详见 `Evidence/m6/blender_pilot/report.md`）

1. **缩放**：PSK 原始单位是 UE 厘米（girl001 高 163.6），导入后要 ×0.01；扩展不做缩放。
2. **朝向**：PSK 保留 UE 轴（Z 上，girl001 身体朝 +X）；但 **girl001_01 时装网格朝 -X**（脚趾骨却指 +X），摆位和挂脸都要额外转 180°（`REST_MESH_FACING_X` / `REST_MESH_YAW`）。
3. **脸是独立 SKM**：body01 里没有脸（黑洞）；导 `*_face01_skm.psk`（44 骨），挂到 `Bip001-Head` 的 Copy Transforms，顶点重定位到骨头 `B^{-1}·T(head)·Rz(yaw)`。**别挂 `socket_face01`**：它在 PSA 里有自己的动画曲线，播起来会把脸拧歪。
4. **隐藏对象**：只对父骨架设 `hide_render` 不会隐藏子网格；必须连子 mesh 一起设（否则未缩放的其他角色会包住整个场景 → 全黑）。
5. **PSA**：`psa.import_all(filepath=...)` 要求当前 active object 是目标骨架；导入后不会自动挂 action，要手动 `animation_data.action = act` + `action_slot = act.slots[0]`；5.x 取 fcurve 走 `action.layers[].strips[].channelbags[].fcurves`。`legacy_raw` 里 34 个 girl001_*.psa 只有 3 个是 200 骨完整骨架，其余 31 个是 44 骨片段，不能直接用。
6. **贴图不自动挂**：PSK 导入后材质 0 个贴图节点；靠 `.props.txt` + PNG 手工接。`CommonFace/.../Materials` 下有同名 props（指向 `girl001b_face01_d`），要优先取角色目录下的。
7. **Blender 5.x API**：`image_settings.media_type = "IMAGE"` 再设 `file_format`；`Material.use_nodes` 有弃用警告；EEVEE 引擎名 `BLENDER_EEVEE`（本试点未用）。
8. **GPU**：RX 9070 XT 走 Cycles `compute_device_type='HIP'`（`NONE/CUDA/OPTIX` 都会列出 HIP 设备，实际要设 `HIP`）；开头 `CUEW initialization failed` 警告是 CUDA 库缺失，无影响。

## 7. 试点结果与命令耗时（RX 9070 XT / 7800X3D）

- 导入 3 网格 + 2 脸 + 2 PSA：**0.89 s**；材质重建：**0.07 s**；23 张贴图全部加载，0 缺失。
- 角色 2K 主图 2560×1440 / 128 采样 / 自适应 / OIDN 降噪：**11.96 s**（HIP GPU）。
- 接触表 2000×1500 / 64 采样：**8.19 s**。整套 `pilot_render.py` 合计 **21.6 s**。
- 结论：**值得继续用**于离线资产预览/QA 与中高质量宣传图；不适合做 UE 材质 1:1 复刻/重定向。
