# 本机环境与未入库项（LOCAL_ENV）

本仓库只有源码 / 配置 / 脚本 / 文档。要实际构建、跑 gate、出图，需要下面这些**本机**目录与工具（都不在 Git 里）。

## 工具链

| 项 | 路径 | 备注 |
|---|---|---|
| UE 5.9 | `D:\Epic Games\UE_5.9\UE_5.9\` | `Engine\Binaries\Win64\UnrealEditor.exe` / `UnrealEditor-Cmd.exe`；项目 `G:\CBJQ_UE5\CBJQ\CBJQ.uproject` |
| Blender 5.2.6 LTS 便携 | `D:\tools\blender-5.2.6\blender.exe` | 无头 `-b --factory-startup --python-exit-code 1 -P script.py`；扩展 `io_scene_psk_psa` 10.0.1（portable）；可用 `CBJQ_BLENDER_EXE` 覆盖；入口 `Pipeline\blender\run_blender.ps1` |
| Python | 系统 Python 3（含 Pillow） | 管线脚本 UTF-8 落盘运行，不走 stdin 传中文 |
| .NET / CUE4Parse 探针 | `Pipeline/v5_probe/`（C# 源码）+ 本地 NuGet/缓存 | 编译产物/缓存不入库；逆向 dump 数据在 `Evidence/m6/**/v5|v8/dump/`（文件大量，本地保留） |

## 只读数据源

| 项 | 路径 | 说明 |
|---|---|---|
| 原版游戏包 | `D:\cbjq\game\...\Content\Paks`（以及 `D:\cbjq\_umodel_probe_paks`） | Snowbreak pak + AES；只读。UMG/材质/地图 dump、贴图导出都从这里来 |
| 解包工作区 | `G:\cbjq_recon\` | 原版文本（`export\text\...`：skill_describe.txt / ui.txt / resource.txt / fonts）、脚本（`export\scripts\Script\...` Lua）、`work\characters_unpack\anims`（PSA）、`work\combat_config_probe`（SkillInfo）、`samples_media`（login.mp4）、`tools`（CUE4Parse 等）；只读 |
| 导出工具 | `umodel-snowbreak`（专用 build，支持 `-spine -png`） | 登录 Spine/底图/LOGO、角色 PSK、部分贴图导出用；调用见 `Pipeline/export_*.py` |

## 不进 Git 的东西（`.gitignore`）

```
CBJQ/Binaries|Build|Intermediate|Saved|DerivedDataCache|Media
CBJQ/Content/**/*.uasset|*.umap|*.ubulk|*.uexp
Evidence/            （除仓库里已跟踪的 19 个文档文件外，截图/日志/dump 全忽略）
Logs/ Generated/ Builds/ DDC/ ReferenceCache/ Toolchains/ Archive/
```

因此克隆本仓库**不能直接起 UE**：
- 地图 `L_Login / L_Main / L_House_* / L_M5_Mission` 的 `.umap` 由 `Pipeline/ue/build_*_level.py` 本地生成；
- 角色/时装网格、骨架、动画、贴图、材质 MI 由 `Pipeline/ue/import_*.py` 从只读源导入；
- UI sprite / 背景 / 字体由 `Pipeline/export_*_assets.py` + `Pipeline/ue/import_*_assets.py` 生成到 `/Game/CBJQ/...`；
- 登录页 Spine 数据（26 版本 `.atlas/.skel/PNG`）本地在 `Evidence/m6/login/orig/spine/`，运行时由 `-CBJQLoginSpineRegistry=` 指向（默认该本地路径）。

## 常用命令

```powershell
# 构建 + 单测（50 项）
powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50

# 运行编辑器 Python 脚本（示例）
powershell -NoProfile -File Pipeline\run_ue.ps1 -PythonScript Pipeline\ue\build_login_level.py

# PIE/截图
powershell -NoProfile -File Pipeline\run_login_simple_shots.ps1
powershell -NoProfile -File Pipeline\run_mainmenu_shots.ps1

# Gate
powershell -NoProfile -File Pipeline\run_login_gate.ps1          # L_Login → slate 点击 → L_M5_Mission cleared
powershell -NoProfile -File Pipeline\run_main_gate.ps1           # L_Login → L_Main → 点作战 → L_M5_Mission cleared
powershell -NoProfile -File Pipeline\run_m6_gate.ps1 -SkipBuild -SkipDemo -TimeScale 10 -LabelPrefix area01_skills -EvidenceSubdir area01_skills

# 手动游戏（-game 窗口）
& 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'G:\CBJQ_UE5\CBJQ\CBJQ.uproject' -game -windowed -ResX=1600 -ResY=900 -p4 -nosplash -DDC=NoZenLocalFallback
```

## 常用命令行开关（C++）

- 登录/启动页：`-CBJQLoginBG=<key>`、`-CBJQLoginAuto`、`-CBJQNoLogin`、`-CBJQFullLogin`（旧表单）、`-CBJQLoginUncapped`、`-CBJQLoginSimInput=slate_click`、`-CBJQLoginSwitchSeq=013,025,...`、`-CBJQLoginSpineRegistry=<path>`、`-CBJQLoginToMission`
- 主界面：`-CBJQMainUnit=<girl>`、`-CBJQMainOutfit=<outfit>`、`-CBJQMainPreset=rolepanel|setting`、`-CBJQMainSim=slate_level`、`-CBJQMainBg=<001|002|G001..G014>`、`-CBJQMainShot=...`
- 技能动画：`r.CBJQ.SkillAnim`（默认 1）、`-CBJQNoSkillAnim`、`-CBJQPresetSkill=<Normal|Burst|Support>`、`-CBJQPresetSkillTime=<t>`
- 材质试点：`r.CBJQ.PilotEye`（默认 1，Eye V4）、`r.CBJQ.PilotSkinC`（默认 0/1 弱档/2 强档）、`r.CBJQ.PilotSkinD`（默认 0）

## 环境已知坑

- 中文用户目录（`C:\Users\曹力文\...`）：PowerShell 控制台是 GBK，脚本结果优先写 UTF-8 文件再读；路径加引号。
- `UnrealEditor.exe -game` 退出期偶发 exit 777004（`EXCEPTION_ACCESS_VIOLATION 0x3d8`），gate 以 cleared/日志断言为准；`-CBJQ*` 结果看 `Saved/Logs` 或 gate 打印。
- 编辑器进程占用模块会导致编译失败：构建前确认没有残留 `UnrealEditor -game`。
- `unreal.Rotator(a,b,c)` 位置参数顺序是 (roll, pitch, yaw)；传关键词参数更安全。
- `UUserWidget` 默认 `SelfHitTestInvisible`，自绘控件要 `SetVisibility(Visible)` 才能收到鼠标命中。
- Spine 运行时为内嵌 spine-cpp 3.8（`CBJQ/Source/CBJQ/ThirdParty/spine`，Spine Runtimes License）。
