# Round UE-skin-v2c：永久保留 sRGB 修正 + `WarmTint` 血色向量单变量 A/B/A2

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，未改 docs/、未 commit/push。本轮把上一轮验证过的 5 张蒙版贴图 `srgb=False` **永久应用**（备份保留在 `Evidence/quality/2026-12-31-ue-skin-asset/backup/`，不恢复），在此新基线上做 `WarmTint` 向量单变量对照。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-v2c\`。

## 1. sRGB 修正永久应用确认（`texture_probe_srgb_fixed.json` / `srgb_apply_result.json`）

- 运行 `Pipeline/ue/apply_ue_skin_asset_srgb_fix.py`（UE 5.9 Python，NullRHI）：5/5 资产 `srgb_before=True → srgb_after_set=False → srgb_after_save=False`、`saved=True via save_loaded`，`ok=true`、errors=[]。上一轮证据目录的 run1 结果已另存 `asset_modify_result_run1.json` / `asset_modify_lines_run1.txt` 保留。
- 全新编辑器进程探测 `texture_probe_srgb_fixed.json`（ok=true / errors=[]）：`masks_linear_srgb_true = 0`；5 张目标贴图均为 `srgb=False`、`compression=TC_DEFAULT`，SHA256/大小（本轮重新保存后的当前值）：

| 资产 | 尺寸 | srgb | 字节 | SHA256（当前，srgb=False） |
|---|---|---:|---:|---|
| `T_Char_girl001_FaceRoughC_weak_r` | 1024² | False | 438854 | `d091d6b7cda63720da586161a02d0dc20aea0353be22164356ec8a074086722f` |
| `T_Char_girl001_BodyRoughC_weak_r` | 512² | False | 100380 | `f6a906f4839211a55e401267f2f0f6dbcb8db6e1e5fb59d17bc7b6bd3aedfbee` |
| `T_Char_girl001_FaceBlood_r` | 1024² | False | 172169 | `b1dfafb4c7b9faba0ed8796f8939e63b0c14ac3a3e49c69065998410be7a8407` |
| `T_Char_girl001_BodyBlood_r` | 512² | False | 65841 | `ea3579f66054eb85a04ba003d31c2a08b5b29a1e20d7c1639f6d84c3a8167935` |
| `T_Char_girl001_OilMask_r`（face/body 共用） | 1024² | False | 107802 | `d68a2c9fad2a42eedd72398ab9c2768627fd19babeeb78908d61649420f0cd91` |

- 其余 9 张皮肤贴图未变（含 `T_Char_girl001_FaceDetail_d` sRGB=True/COLOR 正确）；备份仍在 `Evidence\quality\2026-12-31-ue-skin-asset\backup\`（含 manifest.json），**未恢复**。5 个 uasset 已按用户确认永久保留 `srgb=False`（磁盘实读 SHA256 与 §1 一致；`CBJQ/Content/**/*.uasset` 在 `.gitignore:28` 中，故 git status 不显示二进制资产变更）。

## 2. WarmTint 单变量推导（关键修正：MI 有效值 ≠ 材质默认值）

- 方括号实测：`Cur->GetVectorParameterValue("WarmTint")` 读回 **MI 有效值 = (0.990, 0.900, 0.860)**（Round05 investigation 引用的 (0.93,0.72,0.66) 是母材质默认值，SkinC/weak MI 有向量 override (0.99,0.90,0.86)）。新值 **B = (1.000, 0.450, 0.380, 1.0)**。
- 线性空间推导（shader 中 `lerp(Diffuse, Diffuse*WarmTint, BloodMask_lin*BloodStrength)`，贴图已按线性采样）：

| 项 | face | body | 依据 |
|---|---:|---:|---|
| diffuse 线性均值 RGB | (0.4482, 0.2411, 0.2025) | (0.5764, 0.3689, 0.3277) | `face01_d.png` / `body00_d.png` sRGB→linear 实测 |
| diffuse 线性 R/G | **1.8588** | **1.5622** | 同上 |
| blood 线性均值 / p95 | 0.0684 / 0.2051 | 0.3384 / 0.5972 | `face_blood_r.png` / `body_blood_r.png` 线性解码后 |
| 血混合权重 w = mask×BloodStrength（均值 / p95） | 0.0109 / 0.0328 | 0.0474 / 0.0836 | face 0.16 / body 0.14 |
| 旧 WarmTint (0.990,0.900,0.860) R/G | 1.100 | 1.100 | 远低于 diffuse R/G → 血色混合把皮肤往"去红/偏灰"方向拉（血色反向） |
| 参考值 (1.0,0.62,0.55) R/G | 1.613 | 1.613 | 仍 < face diffuse 1.859，face 均值 albedo R/G 仅 1.8614→1.867（+0.001，不"明确"） |
| **选定 B (1.000,0.450,0.380) R/G** | **2.222** | **2.222** | **> face/body diffuse R/G** |
| albedo R/G 旧 → 新（均值 w） | 1.8614 → **1.8697**（+0.45%） | 1.5678 → **1.6001**（+2.06%） | 全图均值 |
| albedo R/G 旧 → 新（p95 血区 w） | 1.8660 → **1.8924**（+1.42%） | 1.5721 → **1.6357**（+4.04%） | 血色遮罩高值区 |

- 结论：选 (1.000,0.450,0.380) 使 face/body 的 blood 混合后 R/G（→ R−G）在均值和血区都**明确升高**（参考值 1.613 对 face 几乎无提升）；只改 `WarmTint` 向量，其他标量/向量/贴图不动。
- 开关：`-CBJQMainSkinWarmTint=<0..1>`（`BeginPlay` 解析，clamp [0,1]；0/缺省=关闭，不建 MID/不 SetMaterial）。B 组传 `1`。
- 实现：`CBJQMainMenuGameMode.h/.cpp` 新增 `OutfitSkinWarmTint`、`OutfitSkinWarmTintMIDs`；`ApplyLobbyMaterials()` 末尾对 3 个皮肤槽（face01_inst / face01_inst_2 / body00_inst，SkinC/weak MI）建 MID，读 before 向量 → `SetVectorParameterValue("WarmTint", FLinearColor(1.0,0.45,0.38,1))` → `SetMaterial` → 读 after 向量；MID 入数组防 GC。
- 日志实录（B_face.log，其余 8 份同）：3 槽各 1 行
  `CBJQ_MAIN lookdev_skin slot=girl001_body00_inst mi=MI_UpgradePBR_girl001_body00_inst param=WarmTint before=(0.990,0.900,0.860) after=(1.000,0.450,0.380) runtime=mid applied=1 unit=girl001 outfit=skin01101`（face 两槽同 before/after）；汇总 `CBJQ_MAIN lookdev_skin arg=1.000 target=skin_warmtint on=1 applied=3 unit=girl001 outfit=skin01101`。A/A2：`arg=0.000 target=skin_warmtint on=0 applied=0`，无 MID 行。
- 旧开关（Subsurface/Specular/RoughnessScale/SkinV2）默认关闭且本轮未传（日志 4 行 `on=0 applied=0`）。

## 3. 构建 / 测试

- `powershell -NoProfile -File Pipeline\build_and_test_cpp.ps1 -ExpectedMinTests 50` → `CPP build and automation checks succeeded.`
- `Evidence/cpp_tests_summary.json`：startedAt 2026-12-31T15:10:30 / finishedAt 15:10:52，buildOk=true、buildExitCode=0、tests.passedMatches=**50**、failedMatches=0、ok=true。
- 注：首次构建 15:05:09 后完成拍摄；随后仅修正 C++ 注释（旧 WarmTint 有效值说明），15:10 重新编译并通过 50/50，二进制逻辑未变。另：拍摄期间发生一次宿主重启中断（B_half 半截日志/无 PNG），已按脚本重跑整套 9 次，最终 9 份 PNG/日志均来自同一次完整运行。

## 4. 拍摄（A/B/A2 × full/half/face，9 次全 exit=0，无重试）

脚本 `Pipeline/run_lookdev_ue_skin_v2c.ps1`（默认 `-OutDir Evidence\quality\2026-12-31-ue-skin-v2c`、`-SkinWarmTint 1`）。公共参数同前：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`，环境 `__COMPAT_LAYER=HIGHDPIAWARE`；仅 B 追加 `-CBJQMainSkinWarmTint=1`，无其他实验开关。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 19.6 | 1 | true | — |
| A_half | 0 | false | 18.9 | 1 | true | — |
| A_face | 0 | false | 18.8 | 1 | true | — |
| B_full | 0 | false | 18.7 | 1 | true | — |
| B_half | 0 | false | 18.7 | 1 | true | — |
| B_face | 0 | false | 18.7 | 1 | true | — |
| A2_full | 0 | false | 19.5 | 1 | true | — |
| A2_half | 0 | false | 18.8 | 1 | true | — |
| A2_face | 0 | false | 18.8 | 1 | true | — |

9 张 PNG 均 1920×1080（2,430,838–2,501,502 B）；总 wall 170.5 s；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines。

## 5. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_v2c_logs.py`，ok=true）

- 每 preset 内 A/B/A2 不变量组逐行一致、SHA1 相同：`lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4, r.SSS.*)、`cmdline`/`upscaler`（剥离输出路径与 `-CBJQMainSkinWarmTint=1` 后逐行一致）。
- 唯一不同组：`lookdev_skin`（5 行汇总：4 个旧开关 off + warmtint；B 另有 3 行 MID）。
- `skin_check`（full/half/face 全 True，ok=true）：A/A2 新开关 off 且无 `param=WarmTint`；B_summary `arg=1.000 target=skin_warmtint on=1 applied=3`；B_no_failure（4 行且无 applied=0）；B 3 槽 `param=WarmTint before=(0.990,0.900,0.860) after=(1.000,0.450,0.380) runtime=mid applied=1` 全命中；A/B/A2 旧皮肤开关（Subsurface/Specular/RoughnessScale/SkinV2）及 hair/leather/weapon 全 off；`lobby_mat applied=3 ... source=SkinC/weak` 三组命中；无错误。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 6. 指标（`metrics.json`，0–255）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.2568 | 50.28 | 0.221% | 0.008% | null |
| full | A vs A2 | 0.3611 | 50.48 | 0.128% | 0.002% | null |
| full | B vs A2 | 0.3788 | 49.66 | 0.212% | 0.004% | null |
| half | A vs B | 0.3737 | 49.16 | 0.269% | 0.009% | null |
| half | A vs A2 | 0.3418 | 49.92 | 0.212% | 0.008% | null |
| half | B vs A2 | 0.2696 | 50.08 | 0.256% | 0.006% | null |
| face | A vs B | 0.3644 | 49.31 | 0.247% | 0.009% | null |
| face | A vs A2 | 0.2964 | 51.60 | 0.085% | 0.001% | null |
| face | B vs A2 | 0.3575 | 49.41 | 0.255% | 0.009% | null |

### 6.2 皮肤 ROI 与服装控制区（Δluma / Δ(R−G) / std / p05 / p95 / luma≥250）

| 预设 | ROI | 框 | A luma/std/p05/p95/p99/≥250% / R−G / G−B | B−A Δluma/Δstd/Δp05/Δp95/Δ≥250% / **Δ(R−G)** / Δ(G−B) | A2−A Δluma / Δ(R−G) | MAE A-B / A-A2 / B-A2 | ROI chg>4 / max\|gray\| |
|---|---|---|---|---:|---|---|---|
| full | face_skin | [722,215,750,238] | 225.868/9.422/202/232/234/0% / 26.309 / 17.568 | −0.626/+0.050/−1/0/0 / **+1.391** / +0.413 | −0.008 / +0.033 | 1.261 / 0.865 / 1.238 | 0.62% / 6 |
| full | body_skin | [630,600,700,740] | 218.531/19.866/186/234/238/0% / 30.787 / 19.543 | −0.893/+0.328/−3/0/0 / **+1.664** / +0.751 | 0.000 / −0.005 | 1.498 / 0.930 / 1.531 | 2.12% / 30 |
| full | outfit_control | [660,300,760,420] | 101.073/70.817/16/226/240/0% / 4.140 / 2.302 | −0.155/+0.090/0/0/0 / −0.003 / −0.019 | −0.055 / −0.001 | 0.779 / 0.660 / 0.846 | 3.35% / 41 |
| half | face_skin | [930,310,1005,338] | 187.133/81.878/0/236/238/0% / 26.496 / 20.934 | −0.762/−0.283/0/−1/0 / **+1.615** / +0.760 | −0.045 / −0.064 | 1.564 / 0.765 / 1.590 | 2.24% / 29 |
| half | body_skin | [800,900,875,1060] | 217.545/13.217/190/231/232/0% / 40.442 / 25.859 | −1.244/+0.497/−2/0/0 / **+2.328** / +1.062 | −0.024 / +0.035 | 1.917 / 0.775 / 1.887 | 2.64% / 18 |
| half | outfit_control | [840,500,1000,640] | 100.638/78.219/12/225/240/0% / 4.625 / −13.970 | −0.049/+0.024/0/0/0 / −0.011 / +0.016 | −0.052 / −0.006 | 0.507 / 0.439 / 0.441 | 1.49% / 35 |
| face | face_skin | [895,622,992,690] | 224.989/33.616/208/236/239/0% / 25.593 / 18.748 | −0.700/+0.004/0/0/0 / **+1.562** / +0.723 | −0.009 / −0.009 | **1.429 / 0.552 / 1.439** | 0.83% / 30 |
| face | body_skin | — | 不可见（领口/手套遮住） | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.783/80.839/8/229/237/0% / 2.207 / 13.937 | −0.012/+0.043/0/0/0 / +0.002 / 0.000 | −0.025 / +0.004 | 0.505 / 0.326 / 0.516 | 1.18% / 28 |

- **血色方向（本轮主目标，符合预期）**：Δ(R−G) 在所有皮肤 ROI 一致为正且远大于 A2 噪声——face 机位脸部 **+1.562**（A2−A −0.009，噪声比 ~170×）、half 脸部 +1.615（噪声 −0.064）、half 身体 **+2.328**（噪声 +0.035）、full 脸部 +1.391、full 身体 +1.664；Δ(G−B) 同步 +0.41~+1.06（蓝通道相对降得更多，肤色更暖红）。方向：R 基本保持、G/B 下降（如 face 机位 ROI 均值由 R245.1/G219.5/B200.7 向更暖变化），luma 因此小幅 −0.63~−1.24（皮肤略深一点、不再苍白）。ROI MAE 为 A2 噪声的 2.0–2.6×（face 1.429 vs 0.552、half face 1.564 vs 0.765、half body 1.917 vs 0.775、full body 1.498 vs 0.930）；max|gray| 18–30；p05/p95/p99 基本不变（无过曝：≥250 全 0%，与 A 同）。
- 服装控制区：B−A Δ(R−G) ≤0.011、Δluma ≤0.155、MAE 与 A−A2 同量级（0.78 vs 0.66 / 0.51 vs 0.44 / 0.51 vs 0.33）→ 只影响皮肤。
- A2 恢复后：ROI Δ(R−G) ≤0.064、Δluma ≤0.045，B 的红色变化完全消失（B−A2 ROI Δ(R−G) ≈ B−A）→ 无残留。

### 6.3 24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5）

| 预设 | qualifying blocks | components | main bbox (px) | peak block xy | peak mean signed gray diff |
|---|---:|---:|---|---|---:|
| full | 15 | 4 | [624,672,672,816] | (648,720) | −2.062（大腿皮肤，变暗/变暖） |
| half | 29 | 3 | [792,864,888,1080] | (840,1032) | −2.146（大腿皮肤） |
| face | 8 | 2 | [936,576,1056,672] | (1032,576) | −1.642（右脸颊/下颌皮肤） |

signed gray diff 为负与 Δluma −0.63~−1.24（G/B 下降导致亮度略降）一致；`structured_bbox_thr25` 三机位 A-B 均 null；全图 changed>20 ≤0.009%。

## 7. 审图板目视（已实际查看 3 张 JPG）

- `review_face_AB.jpg`：3× 脸部 A/B 可见 B 肤色略暖、脸颊/唇周更偏粉红（红润感增加），整体略深但不过暗；B−A×4 差值板在脸颊、鼻、嘴周、下巴呈成片低强度红/青色点（max 30），无过曝、无脏灰/色块；2× 服装控制区无差异。
- `review_half_AB.jpg`：3× 脸部 B 略暖红（Δ(R−G) +1.615）；3× 大腿 B 明显略暖/偏橘红且略深（Δ(R−G) +2.328、Δluma −1.244），diff 板腿部成片细点而非大块；3× 服装控制区无差异。
- `review_full_AB.jpg`：6× 脸部 B 略暖；3× 大腿 B 略偏暖红，diff 板腿部可见成片细点；全身 A/B 观感差异自然克制；服装控制区仅边缘噪声。
- 综合：**WarmTint 向量生效、只作用于皮肤，血色/红润方向明确（Δ(R−G) +1.4~+2.3，远高于噪声），无过曝/无服装污染；底色 sRGB 修正基线保持（A 组皮肤已比旧基线更哑光、下巴触白已消除）。**

## 8. 缺口 / Unknown

1. 观感仍克制：face ROI luma 仍约 225（6 灯合计 16.3 + PPV exp_bias 0.25），毛孔在 1080p 仍被 mip 抹平；Blender v2 的毛孔/SSS 差距仍靠母材质/SP/灯光解决（非本开关）。
2. WarmTint 改动同时降低 G/B 与亮度（Δluma −0.6~−1.2）且让局部更暖；是否偏红/偏橘需总控审图决定（如需更轻可降为 (1.0,0.52,0.45) 等，未测）。
3. `WarmTint` 有效值来自 MI override (0.99,0.90,0.86)；此前调查文档把材质默认 (0.93,0.72,0.66) 当有效值，本轮已按运行时读回更正；Round05 `skin_probe.json` 的 MI vectors 字段可直接复核。
4. Oil/Spec/SSS/Roughness 预设开关保留默认关闭未传；`-CBJQMainSkinV2` 补丁在本轮 sRGB 永久修正后已无必要（若再用会过度补偿），保留代码但默认关闭。
5. 仅在 L_Main / girl001 / skin01101 / 现有 PPV 下验证。
6. 拍摄期间宿主重启 1 次，已整组重拍 9 次（最终证据为同一完整运行）。

## 9. 文件清单

- 代码：`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.h`（`OutfitSkinWarmTint`、`OutfitSkinWarmTintMIDs`）、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp`（解析 `-CBJQMainSkinWarmTint=`；`ApplyLobbyMaterials()` WarmTint MID 块与日志）。
- 脚本：`Pipeline/run_lookdev_ue_skin_v2c.ps1`、`Pipeline/make_lookdev_ue_skin_v2c_board.py`、`Pipeline/check_lookdev_ue_skin_v2c_logs.py`。
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-v2c/`：
  - `report.md`、`DONE.flag`
  - `texture_probe_srgb_fixed.json`、`srgb_apply_result.json`、`srgb_apply_lines.txt`
  - 9×(png+log)：`A_{full,half,face}`、`B_{full,half,face}`、`A2_{full,half,face}`
  - `shots_run.json`、`shots_stdout.txt`、`build_stdout.txt`
  - `metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`
  - `review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`
- 另：`Evidence/quality/ue_skin_v2c_apply_report.json`、`ue_skin_v2c_probe_report.json`、`Evidence/cpp_tests_summary.json`、`Logs/cpp_build_latest.log`。
- 资产：5 个蒙版 uasset 已永久改为 sRGB=False（SHA256 见 §1）；备份保留于 `Evidence\quality\2026-12-31-ue-skin-asset\backup\`（未恢复）。
- 未改 docs/、未 commit/push。

## 10. 验收记录

| 项 | 结果 | 依据 |
|---|---|---|
| sRGB 修正永久应用 + 探测持久化 | PASS | `texture_probe_srgb_fixed.json`：5 张 srgb=False、`masks_linear_srgb_true=0`；`srgb_apply_result.json` 5/5 saved；备份未恢复 |
| WarmTint 推导/前后值/日志格式 | PASS | §2；读回 before=(0.990,0.900,0.860) after=(1.000,0.450,0.380) ×3 槽；汇总 `arg=1.000 target=skin_warmtint on=1 applied=3`；A/A2 on=0 无 MID |
| 构建 + 50/50 测试 | PASS | `CPP build and automation checks succeeded.`；`cpp_tests_summary.json` 50/0 |
| 9 次拍摄 exit=0 | PASS | 9/9 exit=0、attempts=1、无 timeout、wall 18.7–19.6 s、总 170.5 s |
| 日志不变量一致、唯一不同 lookdev_skin、错误 0、旧开关全 off | PASS | `log_check.json` ok=true；`skin_check` 全 True；错误计数全 0 |
| 9 张 1920×1080 PNG + metrics.json + log_check.json + 3 review JPG | PASS | §4/§6/§9 |
| 血色方向明确可测（Δ(R−G) 升高）且只影响皮肤 | PASS | Δ(R−G)：face +1.562、half face +1.615、half body +2.328、full face +1.391、full body +1.664；噪声 |Δ(R−G)|≤0.064；服装控制区 Δ(R−G)≤0.011；ROI MAE 2.0–2.6× 噪声 |
| A2 恢复后与 A 一致 | PASS | A2−A Δ(R−G) ≤0.064、Δluma ≤0.045；B−A2 保持差异；门控块 signed diff 方向一致 |
| 无过曝 / 无服装污染 | PASS | 皮肤 ROI luma≥250 全 0%；outfit control 与噪声同量级 |
| 剩余 Blender v2 差距（毛孔/SSS/肤色浓淡） | 交总控审图 | 见 §8 |
