# Round UE-skin-asset-1：修正皮肤蒙版贴图 sRGB 误采样（资产级，单变量）A/B/A2

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，未改 C++/材质/灯光/相机、未传任何运行时皮肤开关；代码/脚本/证据见 git 提交（本轮文档提交见 git log）。**资产已恢复为原始备份**（结尾恢复状态见 §3/§8）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-ue-skin-asset\`。

## 1. 资产定位与修改清单（`texture_probe_before.json`，UE Python 实读）

- 3 个 SkinC/weak MI 实际引用的 8 张贴图（face 2 个 MI 共用 1 套，body 1 套；`OilMaskTex` 与 `DetailAlbedoTex` 为 face/body 共用同一资产）：
  - `MI_UpgradeFace_girl001_face01_inst` / `_inst_2` → `DiffuseTex T_girl001_face01_d`、`BloodMaskTex T_Char_girl001_FaceBlood_r`、`DetailAlbedoTex T_Char_girl001_FaceDetail_d`、`RoughnessTex T_Char_girl001_FaceRoughC_weak_r`、`OilMaskTex T_Char_girl001_OilMask_r`、`NormalTex T_girl001_face01_skin_n`、`PoreNormalTex T_Char_girl001_Pore_n`、`FinePoreNormalTex T_Char_girl001_PoreFine_n`
  - `MI_UpgradePBR_girl001_body00_inst` → `DiffuseTex T_girl001_body00_d`、`BloodMaskTex T_Char_girl001_BodyBlood_r`、`DetailAlbedoTex T_Char_girl001_FaceDetail_d`、`RoughnessTex T_Char_girl001_BodyRoughC_weak_r`、`OilMaskTex T_Char_girl001_OilMask_r`（**face/body 共用**）、`NormalTex T_girl001_body00_n`、`PoreNormalTex T_Char_girl001_BodyPore_n`、`FinePoreNormalTex T_Char_girl001_BodyPoreFine_n`
- 母材质 `M_Char_Skin_CWeak` 采样器（`material_mask_params` 实读）：`BloodMaskTex/RoughnessTex/OilMaskTex = SAMPLERTYPE_MASKS`（线性）；`DiffuseTex/DetailAlbedoTex = SAMPLERTYPE_COLOR`；`NormalTex/PoreNormalTex/FinePoreNormalTex = SAMPLERTYPE_NORMAL`。
- 全 14 张皮肤贴图（3 MI 并集）逐张探测结果：**按 MASKS 采样且 sRGB=True 的只有下面 5 张（本轮修改范围）**；`T_Char_girl001_FaceDetail_d` 虽然 sRGB=True 但采样器是 COLOR（正确，仅列证据，未改）；其余 8 张为 COLOR 贴图(sRGB=True) 或 NORMAL 贴图(sRGB=False+TC_NORMALMAP)，均正确。`pixel_format` 未被 UTexture2D Editor Python API 暴露（读不到，记 Unknown；`compression_settings` 实读为 TC_DEFAULT）。
- 修改前字段/文件大小/SHA256（`texture_probe_before.json`；备份 manifest 同值）：

| # | 资产路径（/Game/...） | uasset（CBJQ/Content/...） | 尺寸 | srgb | compression | 字节 | SHA256（before） |
|---|---|---|---:|---|---|---:|---|
| 1 | `/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_FaceRoughC_weak_r` | `CBJQ/Content/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_FaceRoughC_weak_r.uasset` | 1024² | True | TC_DEFAULT | 441607 | `fafb6123e06a42da4be5ac0207f18c0ebb479ad833e43dd53de6ef859f5ab968` |
| 2 | `/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_BodyRoughC_weak_r` | `.../Derived/RealismC/T_Char_girl001_BodyRoughC_weak_r.uasset` | 512² | True | TC_DEFAULT | 103252 | `d76ab403a2b8727ad91e9c11c75a60104cf646a034536b2f9d2a5ca2650dc418` |
| 3 | `/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_FaceBlood_r` | `.../Derived/T_Char_girl001_FaceBlood_r.uasset` | 1024² | True | TC_DEFAULT | 176163 | `72fa8f564f2c5f841dba8c1903a571b970a432a5c8df6109eadfd7cd12e7b19a` |
| 4 | `/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_BodyBlood_r` | `.../Derived/T_Char_girl001_BodyBlood_r.uasset` | 512² | True | TC_DEFAULT | 69448 | `c350e074cf80629f765ae1196761c17f742949719cd8bc09179a38e15119d567` |
| 5 | `/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_OilMask_r` | `.../Derived/T_Char_girl001_OilMask_r.uasset` | 1024² | True | TC_DEFAULT | 111313 | `8f3a07caea6cee0847fd3a064f57a30b88b12bf04e0b29ffff35313d3b8f6754` |

- 无 `.uexp/.ubulk/.uptnl` 伴随文件（5 个资产均为单 `.uasset`）。

## 2. 修改方式与修改后探测（`apply_ue_skin_asset_srgb_fix.py` → `asset_modify_result.json` / `texture_probe_after.json`）

- 备份：`backup/CBJQ/Content/...` 原相对路径；`backup/manifest.json` 记录 repo_path / backup_path（相对证据目录）/ size / sha256 / srgb_before / backup_sha256（与原件全等）。
- 修改（UE 5.9 Python，NullRHI，`run_ue.ps1`）：逐个 `load_asset` → `get_editor_property('srgb')`（True）→ `set_editor_property('srgb', False)` → `EditorAssetLibrary.save_loaded_asset(t, False)`（saved=True）→ 同对象回读 `False`。5/5 成功，`ok=true`，`asset_modify_result.json`：`srgb_before=True / srgb_after_set=False / srgb_after_save=False / saved=True / save_via=save_loaded`。
- 修改后**全新编辑器进程**探测（`texture_probe_after.json`，ok=true / errors=[]）：
  - 5 张目标贴图全部 `srgb=False` 已持久化；`masks_linear_srgb_true` 从 5 张变为 **0 张**。
  - 5 个 uasset SHA256 全部变化、大小变化：FaceRoughC 441607→438854 B `fdd7aca17ae6…`；BodyRoughC 103252→100380 B `c2e6f9ef084a…`；FaceBlood 176163→172169 B `18f05ca3dd7f…`；BodyBlood 69448→65841 B `1840a076cb99…`；OilMask 111313→107802 B `29b2f344eb8f…`。
  - 其余 9 张皮肤贴图（含 `FaceDetail_d` sRGB=True/COLOR）SHA256/字段均未变 → 只改了 5 张，无附带修改。
- 生效机制：Texture2D `srgb` 属性写入资产；新启动的游戏进程加载资产时按 sRGB=False 构建线性采样（像素数据/压缩不变，仅 sRGB 标志与 SRV 解码路径变化）；未重新导入/重新压缩，未改材质/贴图源。

## 3. 恢复与恢复后探测（`texture_probe_restored.json`）

- 文件级恢复：用 `backup/` 原件覆盖 5 个 uasset（修正第一次恢复时误用相对 cwd 路径的失败，改用 `Join-Path 证据目录 backup_path` 后成功；失败时未继续拍 A2）。
- 恢复校验：5 个 uasset SHA256 全部等于 `backup/manifest.json` 原始 SHA256（`RESTORE_OK`）。
- 全新编辑器进程探测 `texture_probe_restored.json`（ok=true / errors=[]）：5 张目标贴图 `srgb=True` 已恢复、`masks_linear_srgb_true` 回到 5 张；**全部 14 张皮肤贴图的 srgb 与 SHA256 与 `texture_probe_before.json` 完全一致（restored equals before = True）**。
- `git status` 无任何资产/Material 改动（5 个 uasset 与仓库原始文件逐字节一致）。**最终状态：资产已恢复原状（未保留修改）**。

## 4. 拍摄（9 次，A → 修改 → B → 恢复 → A2；全部 exit=0、无重试）

脚本 `Pipeline/run_lookdev_ue_skin_asset.ps1`（`-Phase A|B|A2`，`-OutDir` 默认 `Evidence\quality\2026-12-31-ue-skin-asset`）。公共参数与上两轮完全相同：`<uproject> /Game/Maps/L_Main -game -windowed -ResX=1920 -ResY=1080 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=<log> -CBJQUpscaler=tsr -ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100 -CBJQMainUnit=girl001 -CBJQMainOutfit=skin01101 -CBJQMainBg=001 -CBJQMainShot=<png> -CBJQMainShotDelay=8 -CBJQMainShotNoUI -CBJQMainFreezePose=0.8 -CBJQCharacterFreezePose=0.8 -CBJQMainFaceClip=dlg_stand01 -CBJQMainCamPreset=<preset>`；环境 `__COMPAT_LAYER=HIGHDPIAWARE`；**未传任何实验开关/皮肤运行时开关**。

| 运行 | exit | timedOut | wall(s) | attempts | shot | retryNote |
|---|---:|---|---:|---:|---|---|
| A_full | 0 | false | 19.2 | 1 | true | — |
| A_half | 0 | false | 18.9 | 1 | true | — |
| A_face | 0 | false | 19.3 | 1 | true | — |
| B_full | 0 | false | 19.6 | 1 | true | — |
| B_half | 0 | false | 18.8 | 1 | true | — |
| B_face | 0 | false | 18.8 | 1 | true | — |
| A2_full | 0 | false | 18.8 | 1 | true | — |
| A2_half | 0 | false | 18.7 | 1 | true | — |
| A2_face | 0 | false | 18.8 | 1 | true | — |

9 张 PNG 均 1920×1080（2,412,211–2,494,811 B）；总 wall 170.9 s；`shots_run.json` 记录 exit/wall/attempts/png/log/keyLines；顺序：A（修正前）→ 修改 → B（修正后）→ 恢复 → A2（恢复后）。

## 5. 日志核对（`log_check.json`，`Pipeline/check_lookdev_ue_skin_asset_logs.py`，ok=true）

- 每 preset 内 A/B/A2 全部不变量组逐行一致、SHA1 相同：`lookdev_light`(6)、`lookdev_ppv`(1)、`lookdev_scene`(1)、`lookdev_space`(1)、`lookdev_cam`(full 0/half 2/face 2)、`lookdev_faceclip`(1)、`lobby_mat`(1, SHA1 `b43be82776dc`)、`apply`(1)、`state_enter`(1)、`lookdev_shot`(1)、`bg`(1)、`bg_plane`(1)、`lookdev_outfit`(2)、`lookdev_hair`(1)、`lookdev_skin`(4 汇总行)、`character_life`(1)、`house_anim`(2)、`realism_pilot`(1)、`console_vars`(4)、`cmdline`/`upscaler`（仅剥离 abslog/shot 路径后逐行一致）。
- `mismatch_groups = []`（三 preset 全部组 A/B/A2 一致，包括 `lookdev_skin`——因为本轮无任何运行时开关）。
- `asset_check`（full/half/face 全 True）：A/B/A2 cmdline 无 `-CBJQMainSkin*`；无任何实验开关（WeaponMetallic/LeatherRoughness/HairRoughness/FillScale/ContactShadow/EnvLight/PerfLog/PilotSkinD）；公共参数齐全（1920×1080、TSR、ScreenPercentage=100、girl001/skin01101/bg001、ShotNoUI、FreezePose 0.8、FaceClip=dlg_stand01、对应 CamPreset）；4 个皮肤开关汇总（`skin_v2_comp` / `skin_param_roughnessscale` / `skin_param_subsurfacestrength` / `skin_param_specular`）全部 `on=0 applied=0`，无任何 `param=... runtime=mid` 行；hair/leather/weapon 全 off；`lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak` 三组均命中。
- 9 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`Log\w+: Error:`=0。

## 6. 指标（`metrics.json`，0–255）

### 6.1 全图

| 预设 | 对比 | MAE | PSNR(dB) | changed>4 | changed>20 | structured bbox thr25 |
|---|---|---:|---:|---:|---:|---|
| full | A vs B | 0.3806 | 48.93 | 0.286% | 0.004% | null |
| full | A vs A2 | 0.3675 | 49.80 | 0.208% | 0.005% | null |
| full | B vs A2 | 0.3672 | 48.70 | 0.317% | 0.008% | null |
| half | A vs B | 0.3105 | 48.02 | 0.422% | 0.010% | null |
| half | A vs A2 | 0.3835 | 49.62 | 0.222% | 0.004% | null |
| half | B vs A2 | 0.3750 | 47.99 | 0.404% | 0.008% | null |
| face | A vs B | 0.3435 | 50.30 | 0.156% | 0.004% | null |
| face | A vs A2 | 0.3471 | 49.50 | 0.243% | 0.009% | null |
| face | B vs A2 | 0.3814 | 48.57 | 0.336% | 0.012% | null |

全图被背景/服装稀释（TSR 重跑噪声即可达 0.34–0.38 MAE）；ROI 与门控块更有区分度（6.2/6.3）。

### 6.2 皮肤 ROI 与服装控制区（含 luma≥250 占比、R−G 血色、G−B、p95/p99/max 高光）

| 预设 | ROI | 框 | A luma/std/p05/p95/p99/≥250%/R−G | B−A Δluma/Δstd/Δp05/Δp95/Δp99/Δ≥250%/Δ(R−G) | A2−A Δluma | MAE A-B / A-A2 / B-A2 | ROI chg>4 / chg>20 / max\|gray\| |
|---|---|---|---|---:|---|---|---|
| full | face_skin | [722,215,750,238] | 225.384/9.542/201/232/235/0%/26.71 | +0.434/+0.029/0/+1/−1/0/−0.263 | +0.049 | 1.339 / 0.928 / 1.254 | 1.09% / 0% / 7 |
| full | body_skin | [630,600,700,740] | 217.386/21.898/177/236/238/0%/32.14 | **+1.110/−1.934/+8/−1.95/0/0/−1.326** | +0.005 | **2.361 / 0.955 / 2.309** | 11.91% / 0.153% / 33 |
| full | outfit_control | [660,300,760,420] | 100.955/70.894/16/226/240/0%/4.12 | −0.036/+0.014/0/0/0/0/+0.019 | +0.119 | 0.728 / 0.792 / 0.774 | 2.34% / 0.008% / 21 |
| half | face_skin | [930,310,1005,338] | 186.241/81.708/0/235/245/0.048%/27.49 | **+0.898/+0.145/0/+1/−6/−0.048/−0.984** | −0.005 | **2.039 / 1.224 / 1.963** | 8.29% / 0.048% / 22 |
| half | body_skin | [800,900,875,1060] | 216.368/15.617/185/233/234/0%/41.72 | **+1.172/−2.395/+5/−2/−2/0/−1.280** | −0.016 | **2.778 / 1.140 / 2.708** | 14.33% / 0.108% / 28 |
| half | outfit_control | [840,500,1000,640] | 100.655/78.19/12/225/240/0%/4.63 | −0.015/+0.032/0/0/0/0/−0.003 | −0.023 | 0.471 / 0.547 / 0.409 | 1.02% / 0.022% / 30 |
| face | face_skin | [895,622,992,690] | 224.466/33.519/207/236/247/**0.394%**/26.14 | **+0.545/+0.035/+2/0/−8/−0.394/−0.551** | −0.036 | **1.750 / 0.880 / 1.800** | 4.58% / 0.076% / 33 |
| face | body_skin | — | 不可见（领口/手套遮住） | — | — | — | — |
| face | outfit_control | [1040,760,1200,900] | 109.833/80.803/8/229/237/0%/2.21 | −0.002/0/0/0/0/0/0 | −0.050 | 0.391 / 0.483 / 0.559 | 0.19% / 0.013% / 27 |

- **粗糙度/高光方向（符合预期）**：face 机位脸部 p99 247→239（−8）、max −11、luma≥250 0.394%→0%（下巴触白消除）、p05 +2；half 脸部 p99 −6、max −10、≥250 归零、Δluma +0.898；身体 ROI Δluma +1.11~+1.17、p05 +5~+8（暗部抬亮）、p95 −2、std −1.93~−2.40（漫反射更柔、高光峰值下降）；ROI MAE 为噪声 A-A2 的 2.0×（face 机位脸部 1.750 vs 0.880）、1.44×（full face 1.339 vs 0.928）、1.67×（half face 2.039 vs 1.224）、2.4–2.5×（身体 2.78 vs 1.14 / 2.36 vs 0.96）。比运行时 v2/v2b 的脸部变化更强、更成片（face 机位脸部 ROI MAE 1.75 vs v2b 1.17；门控块覆盖整脸，见 6.3）。
- **血色/油光观察点（未达"更红/更湿"）**：Δ(R−G) 为负（face 机位脸部 −0.551、half 脸部 −0.984、身体 −1.28~−1.33，vs 噪声 −0.001/+0.013/−0.098），即 B 相对 A 略微降低红绿差（R−G）；目视肤色无可见泛红/血色增强。原因（Derived）：材质血色混合用 `WarmTint=(0.93,0.72,0.66)`，其 R/G=1.29 低于 diffuse 纹理的 R/G（`T_girl001_face01_d` 均值 173.6/128.6=1.35），且被高调照明（face ROI luma 224）与粗糙度提亮/高光降低抵消；`OilSpecBoost` 增加的高光在 6 灯下同时被 RoughnessScale 等效提升（0.48→0.72）压平，未见新增湿润高光斑。
- A2 恢复后：ROI Δluma |≤0.036|（A-A2 MAE 0.88–1.22 face ROI、0.95–1.14 body ROI）≈重跑噪声；B 差异在 A2 消失（B-A2 ROI MAE 1.80–2.78），证明 B 的变化来自资产修改而非残留状态。
- 服装控制区：B−A Δluma ≤0.036、MAE 与 A−A2 同量级（0.73 vs 0.79 / 0.47 vs 0.55 / 0.39 vs 0.48），max|gray| 21–30 来自边缘/发丝 TSR 噪声 → 修改只影响皮肤。

### 6.3 24px 噪声门控块（|B−A|≥1.0 且 |A2−A|<0.5）

| 预设 | qualifying blocks | components | main bbox (px) | peak block xy | peak mean signed gray diff |
|---|---:|---:|---|---|---:|
| full | 24 | 4 | [672,600,696,840] | (672,624) | +3.910（大腿皮肤） |
| half | 53 | 3 | [792,840,936,1080] | (864,888) | +6.062（大腿皮肤） |
| face | 12 | 2 | [888,576,1080,696] | (1032,624) | +2.181（覆盖整张脸 ROI 888–1080/576–696） |

对比 v2b：face 机位门控块从 8 块且仅在右缘 [1008,552,1080,672] 变为 12 块覆盖整脸 [888,576,1080,696] — 资产级修正带来更成片的脸部可测变化。`structured_bbox_thr25` 三机位 A-B 均 null；全图 changed>20 ≤0.012%。

## 7. 审图板目视（已实际查看 3 张 JPG）

- `review_face_AB.jpg`：3× 脸部 A/B 可见细微但成片差异——B 下巴白色高光斑更小更软（≥250 0.394%→0%、p99 −8）、脸颊/鼻/嘴周明暗更平顺；差值板 B−A×4 在脸颊、下巴、嘴周、鼻梁呈成片低强度斑点（max 33），不再只是边缘；无过曝、无可见色偏或新增油光；2× 服装控制区无差异（差值仅暗噪声）。
- `review_half_AB.jpg`：3× 大腿 B 更亮更哑光、暗侧抬亮、高光条变柔（Δluma +1.172、p05 +5、std −2.395、p95 −2）；差值板大腿成片青绿色；3× 脸部 B 下巴高光变软、p99 −6/max −10，肤色观感基本不变（Δ(R−G) −0.984 肉眼难辨）；3× 服装控制区无差异。
- `review_full_AB.jpg`：6× 脸部差异细点较 v2b 分布更广（脸颊/下巴）；3× 大腿 B−A×4 成片青绿色；全身 A/B 观感接近（克制）；服装控制区差值板仅噪声/细边线。
- 综合：**资产级修正生效，只作用于皮肤，脸部与身体都产生明确可测变化（比运行时预设更强更成片），方向为"降低镜面/塑料感、高光变柔、下巴触白消除"；血色未增强（Δ(R−G) 略降），油光湿润感未出现。**

## 8. 缺口 / Unknown / 建议下一步（交总控）

1. **血色方向未达预期**：5 张贴图修 sRGB 后 BloodStrength 权重 ×3.3/1.8 真正生效，但 `WarmTint (0.93,0.72,0.66)` 的 R/G=1.29 < diffuse R/G=1.35，混合反而略降 R−G；若要"红润/血色"需改 `WarmTint` 更红（如 (1.0,0.62,0.55)）或血色遮罩映射（母材质/参数，另立变量）。
2. **油光/湿润未出现**：OilMask 线性值生效后仍只是局部 `roughness lerp(0, rough, oil*OilStrength)` + `Specular + OilMask*OilSpecBoost`，没有 Blender v2 的 Coat 层；且 RoughnessScale 等效增大（0.48→0.72）整体抹平高光。要"唇部微湿"需母材质加 Coat 或独立油光变量。
3. **仍然存在的差距**：SSS 由 `SP_Char_Skin_CWeak`（mfp 1.6、world_unit_scale 0.1）驱动且 `SubsurfaceStrength` 接到被 Profile 忽略的引脚（母材质/资产问题）；6 灯合计 16.3 + PPV exp_bias 0.25 使 face ROI luma 224（Blender 181.5）；1080p 机位毛孔 mip 抹平、法线加法归一化稀释基础法线 → 脸部仍未达到 Blender v2 的毛孔/血色/SSS 观感。
4. `pixel_format` 未通过 UE Python 暴露（Unknown）；`compression_settings=TC_DEFAULT`、`srgb` 与磁盘 SHA256 已实测。修改机制只改资产 srgb 标志（未重新导入/压缩）；B 轮实测证明新进程加载后采样生效。
5. 资产已恢复原状；若总控决定保留修正，需重新执行 `apply_ue_skin_asset_srgb_fix.py`（或把 5 个 uasset 的 sRGB=False 变更提交/纳入资产管线导入脚本，修 `import_png` 的 sRGB 默认值以防再次导入回 True）。本轮没有改导入脚本/资产。
6. 仅 L_Main / girl001 / skin01101 / 现有 PPV 下验证。

## 9. 文件清单

- 脚本：
  - `Pipeline/ue/probe_ue_skin_asset_textures.py`（资产探测，输出 `texture_probe_<tag>.json`）
  - `Pipeline/ue/apply_ue_skin_asset_srgb_fix.py`（5 资产 srgb=False + 保存 + 结果 JSON）
  - `Pipeline/run_lookdev_ue_skin_asset.ps1`（`-Phase A|B|A2` 拍摄并累积 `shots_run.json`）
  - `Pipeline/make_lookdev_ue_skin_asset_board.py`（metrics.json + 3 review JPG）
  - `Pipeline/check_lookdev_ue_skin_asset_logs.py`（日志不变量/无运行时开关核对 → log_check.json）
- 证据目录 `Evidence/quality/2026-12-31-ue-skin-asset/`：
  - `report.md`、`DONE.flag`
  - `texture_probe_before.json`、`texture_probe_after.json`、`texture_probe_restored.json`
  - `backup/manifest.json` + `backup/CBJQ/Content/CBJQ/Characters/girl001/Derived/{RealismC/,}T_Char_girl001_*`（5 个原始 uasset 副本）
  - `asset_modify_result.json`、`asset_modify_lines.txt`
  - 9×(png+log)：`A_{full,half,face}`、`B_{full,half,face}`、`A2_{full,half,face}`
  - `shots_run.json`、`shots_A_stdout.txt`、`shots_B_stdout.txt`、`shots_A2_stdout.txt`
  - `metrics.json`、`board_stdout.txt`、`log_check.json`、`log_check_stdout.txt`
  - `review_full_AB.jpg`、`review_half_AB.jpg`、`review_face_AB.jpg`
- 另：`Evidence/quality/ue_skin_asset_{probe_before,modify,probe_after,probe_restored}_report.json`（run_ue.ps1 的 `CBJQ_PY_REPORT`），`Logs/ue_python_*.log/json`。
- 未改 docs/、未改 C++/材质/灯光/相机、未 commit/push；5 个受改资产已恢复原始字节（git 无资产变更）。

## 10. 验收记录

| 项 | 结果 | 依据 |
|---|---|---|
| 资产定位与 5 张目标清单（含共用 OilMask / 其他 MASKS+sRGB 证据） | PASS | §1；`texture_probe_before.json`（14 张全列，MASKS+sRGB=True 仅 5 张；Detail_d sRGB=True 但 COLOR 未改） |
| 备份 + 修改 + 持久化确认 | PASS | `backup/manifest.json`；`asset_modify_result.json` 5/5 saved；`texture_probe_after.json` 全 False、SHA/大小变化、其余 9 张未变 |
| 恢复 + 校验 | PASS | 5 文件 SHA256 与 manifest 一致；`texture_probe_restored.json` srgb=True、14/14 与 before 一致；git 无资产变更 |
| A/B/A2 顺序拍摄 9 次 exit=0 | PASS | 9/9 exit=0、attempts=1、无 timeout、wall 18.7–19.6 s |
| 日志不变量一致、无运行时皮肤开关、错误 0 | PASS | `log_check.json` ok=true、mismatch_groups=[]、asset_check 全 True、错误计数全 0 |
| 9 张 1920×1080 PNG + metrics.json + log_check.json + 3 review JPG | PASS | §4/§6/§9 |
| B 相对 A 皮肤 ROI 明确可测变化（粗糙度/高光方向） | PASS | face 机位脸部 MAE 1.750 vs 噪声 0.880、p99 −8、max −11、≥250 0.394%→0%；身体 MAE 2.36/2.78 vs 0.96/1.14、p05 +5~+8、std −1.9~−2.4；门控块覆盖整脸+大腿 |
| A2 恢复后与 A 一致 | PASS | ROI Δluma ≤0.036、A-A2 ROI MAE ≈ 噪声；B-A2 保持差异 |
| 血色增强 / 油光湿润 | FAIL（未见效） | Δ(R−G) −0.55~−1.33（略降）；无新增湿润高光；原因见 §8 |
| docs/ 未改 / 未 commit / 资产默认恢复 | PASS | git status 无资产/docs 变更 |

## 11. 总控审图与判定（2026-12-31，已实际查看 3 张 review JPG）

- 3× 脸部：B 下巴白斑明显收小/变软（luma≥250 0.394%→0%），脸颊/鼻/嘴周明暗更平顺，差值板成片低强度；3× 大腿 B 更亮更哑光；6× 全身 A/B 仍接近；服装控制区无差；无可见血色增强/油光。
- 判定：**sRGB 误采样根因验证成功，方向正确（去塑料高光、消除触白），比运行时标量更强更成片；但血色/油光/SSS/毛孔仍未达 Blender v2**。用户已指示「先干吧」→ 将该修正作为新基线保留，下一轮试 WarmTint 血色 + 后续材质层/灯光。
