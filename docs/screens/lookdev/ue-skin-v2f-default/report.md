# Round UE-skin-v2f-default：把方向光 ×0.7（v2f 方案）设为大厅默认 + `-CBJQMainLightScale=1` 覆盖验证

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，基线 HEAD=`81b60ec`（工作区干净；未触碰 `Pipeline/blender/*` 与 `Evidence/quality/2026-12-31-blender-ai-upscale*`）。未改 docs/、未改资产、未改地图、未 commit/push。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2f-default\`。

## 1. 改动说明（最小改动，默认语义翻转）

文件：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`。只改 LightScale 的默认与判定，其他开关/逻辑/日志结构不动。

- `.h`：`float LightScale = 1.f;` → **`0.7f`**；新增 `bool bLightScaleExplicit = false;`（`bLightScaleSet` 保留，语义改为"需要缩放/生效"）。
- `BeginPlay`：
  ```cpp
  LightScale = 0.7f;
  bLightScaleExplicit = false;
  if (FParse::Value(FCommandLine::Get(), TEXT("CBJQMainLightScale="), LightScale))
  {
      LightScale = FMath::Clamp(LightScale, 0.05f, 4.f);
      bLightScaleExplicit = true;
  }
  bLightScaleSet = !FMath::IsNearlyEqual(LightScale, 1.0f, 1e-4f);
  ```
  - 不传 `-CBJQMainLightScale=`：`LightScale=0.700`，`bLightScaleExplicit=false`，`bLightScaleSet=true` → 1.5s 调用 `ApplyLookdevLightScale()`（6 灯 `before×0.7` + `MarkRenderStateDirty`）。
  - 传 `-CBJQMainLightScale=1`：`LightScale=1.000`，`bLightScaleSet=false` → 1.5s 走关闭分支，不碰任何灯，仅打印 `on=0 applied=0` 汇总；6 灯保持基线 4.4/1.9/1.5/4.2/2.8/1.5（旧行为完全恢复）。
  - 传其他值（如 0.8/1.2）：按传入值 clamp [0.05,4] 应用（`bLightScaleSet = value!=1`）。
  - 开关保留可调；旧实验开关（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint/PoreTiling/PpvExposureBias/EnvLight/PerfLog/FillScale 等）全部保持默认关闭。
- 日志：`ApplyLookdevLightScale()` 汇总行追加 `default=%d` 字段区分默认与显式传值：`CBJQ_MAIN lookdev_lightscale_summary arg=0.700 target=light_scale on=1 applied=6 default=1 unit=girl001 outfit=skin01101`（显式传 0.7 则 `default=0`）；关闭分支汇总为 `CBJQ_MAIN lookdev_lightscale_summary arg=1.000 target=light_scale on=0 applied=0 default=0 unit=girl001 outfit=skin01101`。逐灯 `lookdev_lightscale name=... before=... scale=... after=... runtime=...` ×6 与拍照前 `lookdev_light_after name=... intensity=... scale=... target=...` ×6 格式不变（仅生效时输出；override1 不输出）。
- `lookdev_shot` 行未改（LightScale 不影响其字段）。

## 2. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 2026-12-31T16:39:08 / finishedAt 16:39:41，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true（`build_stdout.txt`）。

## 3. 验证运行（5 次，全 exit=0、无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2f_default.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2f-default`）。公共参数与 v2f 完全一致：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`。无其他实验开关（仅 override1 追加 `-CBJQMainLightScale=1`）。

| 运行 | 组 | 预设 | 灯参数 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---|---|---|---:|---|---:|---:|---|---|
| default_full | default | full | （不传） | 0 | false | 19.2 | 1 | true | — |
| default_half | default | half | （不传） | 0 | false | 19.2 | 1 | true | — |
| default_face | default | face | （不传） | 0 | false | 19.0 | 1 | true | — |
| override1_full | override1 | full | `-CBJQMainLightScale=1` | 0 | false | 19.2 | 1 | true | — |
| override1_face | override1 | face | `-CBJQMainLightScale=1` | 0 | false | 19.0 | 1 | true | — |

5 张 PNG 均 1920×1080（2,412,998–2,485,669 B）；总 wall 95.6 s；`shots_run.json` 记录 exit/wall/attempts/arg/png/log/keyLines；无 exit=3 崩溃/重试。

## 4. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2f_default_logs.py`，ok=true）

- 默认组日志实录（`default_face.log`，其余 2 份同）：
  - `lookdev_lightscale name=DirectionalLight_3 before=4.4000 scale=0.700 after=3.0800 runtime=3.0800`；`_4 1.9000→1.3300`；`_5 1.5000→1.0500`；`_6 4.2000→2.9400`；`_9 2.8000→1.9600`；`_10 1.5000→1.0500`
  - `lookdev_lightscale_summary arg=0.700 target=light_scale on=1 applied=6 default=1 unit=girl001 outfit=skin01101`
  - 拍照前 `lookdev_light_after` 6 行 intensity=target=after（3.08/1.33/1.05/2.94/1.96/1.05）。
- 覆盖组日志实录（`override1_face.log` / `override1_full.log`）：
  - `lookdev_lightscale_summary arg=1.000 target=light_scale on=0 applied=0 default=0 unit=girl001 outfit=skin01101`
  - 无 `lookdev_lightscale name=` 行、无 `lookdev_light_after`；初始 `lookdev_light` 6 行基线强度保持 4.4/1.9/1.5/4.2/2.8/1.5。
- `light_check`（5 个 job 全 True）：default 逐灯 before 实读=基线 `[1.5,1.5,1.9,2.8,4.2,4.4]`、scale=0.7、after=before×0.7、runtime 回读同值、after 行一致、`default=1` 汇总；override1 汇总 off、无逐灯/after、基线灯值未变。
- 交叉不变量（全 True，ok=true）：
  - `default_{full,half,face}` vs v2f `B_{full,half,face}`：所有不变量组（lights 基线、PPV、scene、space、cam、faceclip、lobby_mat、apply、state_enter、lookdev_shot、bg、bg_plane、outfit、hair、skin、character_life、house_anim、realism_pilot、console_vars、cmdline/upscaler 归一化后）逐行一致、无 mismatch；`lookdev_lightscale` 逐灯行与 `lookdev_light_after` 行与 v2f B **完全相同**；`lookdev_lightscale_summary` 去掉 ` default=1` 后与 v2f B 相同（即默认=已审图 B 的日志等价物）。
  - `override1_{full,face}` vs v2f `A_{full,face}`：所有不变量组逐行一致、无 mismatch；无 lightscale 逐灯/after 行；cmdline 归一化后一致（旧行为恢复）。
  - `override1_{full,face}` vs `default_{full,face}`：不变量组逐行一致（仅 lightscale 组/开关行不同）。
- 旧开关：5 份日志 `lookdev_skin` 全为旧皮肤开关 off（Subsurface/Specular/RoughnessScale/SkinV2/WarmTint/PoreTiling 均 `on=0 applied=0`、无 MID 行）；`lookdev_ppv_override` 关闭汇总（PPV 未改）；hair/leather/weapon 全 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组命中。
- 错误：5 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 5. 对比指标（`metrics.json`，0–255）

### 5.1 全图对比（新运行 vs v2f 已审图参考）

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 | 全局 Δluma / Δsat |
|---|---|---:|---:|---:|---:|---|---|
| full | **default vs v2f B** | **0.3354** | **51.37** | **0.066%** | **0.001%** | null | +0.001 / +0.0001 |
| full | default vs v2f A | 1.5512 | 32.79 | 5.964% | 2.693% | null（thr25 无 12 行/列） | — |
| full | **override1 vs v2f A** | **0.3491** | **50.03** | **0.202%** | **0.004%** | null | −0.008 / +0.0001 |
| full | override1 vs v2f B | 1.5563 | 32.80 | 5.960% | 2.680% | null | +1.226 / −0.0036 |
| half | **default vs v2f B** | **0.3902** | **49.17** | **0.284%** | **0.006%** | null | −0.012 / 0.0000 |
| half | default vs v2f A | 2.5511 | 30.35 | 10.522% | 5.180% | null | — |
| face | **default vs v2f B** | **0.3820** | **49.26** | **0.288%** | **0.006%** | null | −0.006 / 0.0000 |
| face | default vs v2f A | 3.5923 | 28.74 | 15.908% | 7.796% | null | — |
| face | **override1 vs v2f A** | **0.3655** | **49.78** | **0.215%** | **0.006%** | null | −0.002 / 0.0000 |
| face | override1 vs v2f B | 3.6052 | 28.73 | 15.907% | 7.812% | null | +3.327 / −0.0074 |

参考：v2f 同参数重跑噪声 A-A2 全图 MAE 0.31–0.36（PSNR 50.0–50.9）、changed>4 0.14–0.21%、changed>20 ≤0.006%。**default vs v2f B 的 MAE 0.335–0.390 / changed>4 0.066–0.288% / changed>20 ≤0.006% 与 TSR 重跑噪声同量级 → 默认运行 = 已审图的 v2f B 画面**；**override1 vs v2f A 的 MAE 0.349/0.366、PSNR 50.0/49.8、changed>4 0.20–0.22%、changed>20 ≤0.006% 也等于重跑噪声 → `-CBJQMainLightScale=1` 恢复旧亮度基线**。`override1 vs v2f B`（1.56/3.61）与 `default vs v2f A`（1.55/2.55/3.59）保持预期的变暗差异。

### 5.2 ROI（默认 vs v2f B；override1 vs v2f A）

| 预设 | ROI | 框 | default vs v2f B：Δluma / Δsat / Δ(R−G) / Δgrad% / Δhp% / MAE / max\|gray\| / chg>4 | override1 vs v2f A：Δluma / Δsat / Δ(R−G) / Δgrad% / MAE / max\|gray\| |
|---|---|---|---|---|
| full | face_skin | [722,215,750,238] | −0.016 / −0.0004 / −0.006 / −0.50% / +0.73% / 1.118 / 10 / 0.62% | −0.021 / +0.0005 / +0.039 / +2.64% / 0.936 / 10 |
| full | body_skin | [630,600,700,740] | +0.014 / −0.0003 / −0.030 / +0.23% / −0.01% / 1.139 / 12 / 1.57% | +0.012 / −0.0001 / +0.003 / +0.27% / 0.950 / 18 |
| full | outfit_control | [660,300,760,420] | −0.003 / −0.0002 / −0.002 / +0.04% / +0.03% / 0.434 / 18 / 0.55% | −0.107 / +0.0001 / −0.009 / +0.64% / 0.742 / 28 |
| full | background | [120,120,420,360] | **0.000** / 0.0000 / +0.005 / −0.06% / −0.05% / 0.321 / 6 / 0.001% | **−0.014** / +0.0001 / −0.025 / +1.19% / 0.337 / 9 |
| half | face_skin | [930,310,1005,338] | −0.006 / −0.0045 / −0.023 / +0.78% / +1.55% / 1.488 / 20 / 3.71% | — |
| half | body_skin | [800,900,875,1060] | +0.003 / +0.0001 / +0.011 / +0.88% / +0.42% / 1.410 / 28 / 2.32% | — |
| half | outfit_control | [840,500,1000,640] | −0.038 / −0.0002 / −0.018 / +0.36% / +2.03% / 0.539 / 49 / 1.45% | — |
| half | background | [120,120,420,360] | **−0.005** / +0.0001 / −0.001 / +0.78% / +2.04% / 0.379 / 6 / 0.021% | — |
| face | face_skin | [895,622,992,690] | −0.005 / 0.0000 / −0.031 / −0.19% / −0.14% / 1.325 / 25 / 0.97% | −0.004 / −0.0001 / +0.009 / −0.51% / 0.909 / 24 |
| face | outfit_control | [1040,760,1200,900] | −0.024 / +0.0002 / +0.010 / +0.30% / +1.07% / 0.513 / 42 / 1.46% | +0.011 / +0.0002 / −0.005 / +0.08% / 0.504 / 25 |
| face | background | [120,120,420,360] | **−0.005** / 0.0000 / +0.005 / −0.10% / +0.53% / 0.383 / 3 / 0.0% | **−0.011** / 0.0000 / +0.003 / −0.71% / 0.369 / 3 |

- 皮肤/服装/背景 ROI 的默认 vs v2f B 差异全部在噪声级（Δluma ≤0.038，Δsat ≤0.0045，Δgrad ≤0.9%；ROI MAE 0.32–1.49 与 v2f 重跑噪声同量级；max|gray| 3–49 来自 TSR 边缘）；override1 vs v2f A 同样在噪声级（Δluma ≤0.107）。
- **背景 ROI Δluma ≈ 0**：默认 vs v2f B = 0.000 / −0.005 / −0.005 luma（Δsat 0.0000–0.0001，chg>4 0–0.021%）；override1 vs v2f A = −0.014 / −0.011；背景保持。
- 皮肤改善数值（相对旧 A）沿用 v2f 已审图：默认相对 v2f A 全图 MAE 1.55/2.55/3.59、脸部 ROI 仍为 v2f B 的 luma −14~−17、sat +0.06~+0.08、Δ(R−G) +9~+13、grad +13~+50% 水平（见 `..\2026-12-31-ue-skin-v2f\report.md` §6）。

## 6. 审图板目视（已实际查看 3 张 JPG）

- `review_full_AB.jpg`：上行 v2f B | default | 差值×4：两图肉眼完全一致，差值板只有极弱 TSR 细噪；6× 脸部/3× 大腿/3× 服装与 v2f B 相同。下行 v2f A（旧）| override1 | 差值×4：两图完全一致（旧的高调亮度恢复），差值板仅细噪 → 覆盖开关有效。
- `review_half_AB.jpg`：v2f B vs default 全身/3× 脸部/3× 大腿/3× 服装均一致，差值板仅暗噪点。
- `review_face_AB.jpg`：v2f B vs default 3× 脸部/2× 服装一致，差值板仅细噪；下行 v2f A vs override1 一致（旧亮度、旧肤色）。
- 结论：**默认运行画面与总控审图通过的 v2f B 无法区分（噪声级）；`-CBJQMainLightScale=1` 画面与 v2f A（旧基线）无法区分。**

## 7. 验收表

| 项 | 结果 | 依据 |
|---|---|---|
| 默认改为 0.7；不传开关时自动应用；传值覆盖 clamp[0.05,4]；`-CBJQMainLightScale=1` 恢复旧行为；开关保留 | PASS | §1；default 日志 6 行 + `summary arg=0.700 ... on=1 applied=6 default=1` + after 6 行；override1 日志 `arg=1.000 ... on=0 applied=0 default=0` 无逐灯/after，灯值 4.4/1.9/1.5/4.2/2.8/1.5 |
| 旧实验开关全部保持默认关闭 | PASS | 5 份日志 `lookdev_skin` 全 off、`lookdev_ppv_override` off、hair/leather/weapon off |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0（16:39:08–16:39:41） |
| 5 次运行 exit=0、无重试 | PASS | 5/5 exit=0、attempts=1、wall 19.0–19.2 s、总 95.6 s；PNG 1920×1080 |
| 默认 3 张 vs v2f B（预期≈TSR 噪声） | PASS | MAE 0.3354/0.3902/0.3820、PSNR 51.37/49.17/49.26、changed>4 0.066/0.284/0.288%、changed>20 ≤0.006%、thr25 null；与 v2f A-A2 噪声 0.31–0.36 同量级 |
| override1 vs v2f A（预期≈TSR 噪声） | PASS | full MAE 0.3491/PSNR 50.03/chg>4 0.202%；face MAE 0.3655/PSNR 49.78/chg>4 0.215%；thr25 null |
| 背景 ROI Δluma≈0 | PASS | 默认 vs v2f B：0.000/−0.005/−0.005；override1 vs v2f A：−0.014/−0.011 |
| log_check：默认组/覆盖组不变量一致、错误 0 | PASS | `log_check.json` ok=true；default↔v2f B 不变量 0 mismatch 且 lightscale 行完全一致（summary 去 default=1 后一致）；override1↔v2f A 0 mismatch；override1↔default 不变量一致；错误全 0 |
| 3 张 review JPG + metrics.json + log_check.json | PASS | §5/§6/§8 |
| 未改 docs/资产/地图、未 commit/push、未触碰 Blender worker 文件 | PASS | git 仅工作区 C++/脚本/证据（§8） |

## 8. 文件清单

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`LightScale = 0.7f`、`bLightScaleExplicit`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（`BeginPlay` 默认 0.7/覆盖解析/`bLightScaleSet = value!=1`；汇总日志 `default=` 字段；关闭分支 `arg=%.3f ... default=0`）。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2f_default.ps1`、`Pipeline/make_lookdev_ue_skin_v2f_default_board.py`、`Pipeline/check_lookdev_ue_skin_v2f_default_logs.py`。
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2f-default/`：`report.md`、`DONE.flag`、`default_{full,half,face}.{png,log}`、`override1_{full,face}.{png,log}`、`shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`、`metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`、`review_{full,half,face}_AB.jpg`。
- 参考证据：`Evidence/quality/2026-12-31-ue-skin-v2f/{A,B}_{full,half,face}.png`。
- 未改 docs/、未改资产/地图、未 commit/push。

## 9. 缺口 / Unknown

1. 默认行为变化只在大厅 `L_Main` / girl001 / skin01101 / 现有 PPV 下实测；其他角色（girl002/girl007 等）、其他地图/模式/机位未重拍（LightScale 只作用于 ACBJQMainMenuGameMode 的 L_Main 大厅，不影响战斗关卡）。其他大厅角色的皮肤/服装会同样按 0.7 压光（与 v2f 对 girl001 的结论一致：受光角色整体变暗、背景不变），未逐一审图。
2. 旧的 v2f 证据日志仍是历史默认关闭语义（`arg=0.000 ... on=0` 文本无 `default=` 字段）；新代码日志带 `default=` 字段，旧脚本 `check_lookdev_ue_skin_v2f_logs.py` 仅用于旧证据目录、不适用于新默认运行（新运行用 `check_lookdev_ue_skin_v2f_default_logs.py`）。docs/ 未更新（按约束不改 docs/）。
3. 显式传其他值（如 0.8）仅代码路径保证 clamp 与 `bLightScaleSet = value!=1`，未实拍；`-CBJQMainLightScale=1` 已实拍验证恢复旧亮度。
4. v2f 已知副作用仍存在：服装/头发/眼睛随方向光一起变暗（默认即如此），背景 Unlit 不变；这是用户决定保留的默认方案。
5. 每个运行仍有 TSR 重跑噪声（A-A2 级 0.31–0.39 MAE），默认 vs v2f B 的 0.335–0.390 已在该噪声带内；无法区分到"逐像素相同"。

## 10. 总控审图与判定（2026-12-31）

- 总控实看 `review_face_AB.jpg`、`review_full_AB.jpg`、`review_half_AB.jpg`：default 与已审图 v2f B 肉眼一致（差值板仅 TSR 细噪），override1（`-CBJQMainLightScale=1`）与旧 A 一致（旧的高调亮度恢复）；默认 3 张 vs v2f B MAE 0.335/0.390/0.382、override1 vs v2f A MAE 0.349/0.366，均在重跑噪声带 0.31–0.39 内；背景 ROI Δluma 0.000/−0.005/−0.005（default）、−0.014/−0.011（override1）；日志 default `arg=0.700 target=light_scale on=1 applied=6 default=1`、6 灯 4.4/1.9/1.5/4.2/2.8/1.5 → 3.08/1.33/1.05/2.94/1.96/1.05；override1 `on=0 applied=0`、灯保持原值。
- 判定：**PASS**——v2f 灯光 ×0.7 已设为大厅默认，画面等于用户确认「还不错」的 v2f B；`-CBJQMainLightScale=1` 可一键恢复旧亮度，其他值可调（clamp [0.05,4]）。
- 验收：构建 50/50 PASS；5/5 exit=0 无重试 PASS；默认/覆盖日志与不变量 PASS；背景不变 PASS；旧开关全关 PASS；未改资产/地图 PASS。缺口：其他大厅角色/其他机位未重拍（同机制同步压光）；显式 0.8 等档位未实拍；服装/头发/眼睛随灯同步变暗为已知副作用。
- 生效范围：仅 `ACBJQMainMenuGameMode` 的 `L_Main` 大厅（`ApplyLookdevLightScale`，Tick 1.5s），不影响战斗关卡。
