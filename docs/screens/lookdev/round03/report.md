# Lookdev Round 03 — 服装和装备：武器金属度

- 日期：2026-12-31
- 代码版本：`712b6e6` + 本轮提交（大厅运行时开关与对照脚本；不改地图/默认资产）
- 方向：`docs/LOOKDEV.md` 后续顺序第 2 步「服装和装备」（首个最小实验）
- 问题：`girl001/skin01101` 的服装只有织物 + 皮革、无金属槽；装备里唯一能承载「金属」区分的是武器。武器当前 `Metallic=0.0`（非金属外观），把它改成金属度 0.9 能否让装备呈现清晰的金属材质区别？
- **结论：保留 B 作为候选。** 武器从哑光卡其变为深炭黑金属，边缘/槽线高光保留，服装区域完全不变；但整体明显变暗（武器 ROI 亮度 −15.7～−18.0），是物理上合理的金属响应（大厅无 SkyLight/反射捕获，只靠方向光高光）。开关默认 0（关闭），未改默认预设或资产。皮革 vs 织物的区分本轮未动，留作下一个单变量。

## 基线调查（Verified，详见 `investigation.md`）

- 样本：`girl001` / 默认时装 `skin01101`，大厅 `lobby_mat applied=3 source=SkinC/weak`（只覆盖 face01/body00 皮肤槽；SkinD 同样只改皮肤，不可复用）。
- 服装/装备材质槽（资产探测 `outfit_probe.json`，不扫盘）：
  - 织物：`girl001_body01_inst`、`girl001_body02_inst` → `MI_UpgradePBR_*`，父 `M_Char_Outfit_Cloth`（MSM_CLOTH）：Roughness 0.58、DetailRoughStrength 0.32、Specular 0.45、FuzzBoost 1.15、ClothWeight 0.45、weave 细节法线。
  - 皮革：`girl001_part01_inst`、`girl001_part01_inst_2` → 父 `M_Char_Outfit_V2`（MSM_DEFAULT_LIT）：Roughness 0.52、Specular 0.5、leather grain 细节法线。
  - **无金属服装槽**：Outfit V3 的 2 个金属 MI 只属于 girl002/girl007（`Evidence/m6/character_outfit_v3/README.md`）。
  - 武器（装备）：静态网格 `SM_girl001_Weapon` 槽 `wp04a_a001a_inst` → `MI_wp04a_a001a_inst`，父 `M_CBJQ_Character`（MSM_DEFAULT_LIT）：**Metallic 0.0**（MetallicMap=`T_CBJQ_Black_Linear`，R=0；父材质 `Metallic = MetallicMap.R + Metallic`）、Roughness 0.55、Specular 1.0、NormalStrength 1.0。
- 已知局限（Unknown）：body01/body02、part01/part01_inst_2 与画面具体部位的对应未用 UV/掩码确认；武器贴图 UV 对真金属的适配未做贴图级分析。

## 固定条件（Verified，来自本轮运行日志）

| 项 | 值 |
|---|---|
| 关卡 / 样本 | `L_Main` 大厅，`girl001` / `skin01101`，背景 `bg=001` |
| 实际材质 | `lobby_mat applied=3 source=SkinC/weak`；武器 `MI_wp04a_a001a_inst` |
| 输出 / 内部尺寸 | 1920×1080 原生 PNG；viewport `1920x1080`；`r.ScreenPercentage=100`；`-CBJQUpscaler=tsr` |
| UI | 隐藏（`-CBJQMainShotNoUI`） |
| 姿势 | 冻结 t=0.8s：body `girl001_show_stand01`，face `girl001_dlg_rest_idle01`；`preset_frozen=1 frozen_t=0.800` |
| 曝光 / 后处理 | PPV unbound：bloom 0.10/阈值 0.75，vignette 0.30，exposure bias 0.25，min=max 1.0，saturation 1.12，contrast 1.29，white temp 6000，indirect 0.8；0 个 SkyLight |
| 灯光（6 盏 Movable 方向光） | MainKeyWarm 4.4 @(420,−40,260) p3；MainFillCool 1.9 @(360,260,180) p0；MainFillWarm 1.5 @(380,−320,160) p1；MainRimCyan 4.2 @(−340,180,250) p2；MainRimWarm 2.8 @(−300,−220,230) p4；MainTop 1.5 @(0,0,400) p5 |
| 其他开关 | 未传 FaceClip / FillScale / ContactShadow（接触阴影保持默认关闭，避免干扰） |

机位（A/B/A2 三组日志一致）：

| 机位 | 相机 | 参数 |
|---|---|---|
| full（默认机位） | loc (500, 40, 148)，rot P=−6.370 Y=175.426，FOV 38 | 与主界面大厅默认相机一致；武器在画面左上（枪身竖持） |
| half（半身） | 运行时 bounds 自动：center (5.135,119.702,119.643)，height 95.7064，frac 0.72，FOV 35，dist 374.74 | loc (374.455, 56.179, 119.643)，rot Y=170.241；武器放大可见 |

## 唯一变量（Verified，B 组日志）

`-CBJQMainOutfitWeaponMetallic=0.9` 运行时覆盖（仅场景实例，不写回资产）：

- `ApplyLobbyMaterials()` 中取 `BoardChar->WeaponMesh->GetMaterial(0)`（`MI_wp04a_a001a_inst`），读 `Metallic` before=0.000 → `UMaterialInstanceDynamic::Create` → `SetScalarParameterValue("Metallic", 0.9)` → `SetMaterial(0, MID)` → 回读 after=0.900。
- 日志：`lookdev_outfit slot=wp04a_a001a_inst mi=MI_wp04a_a001a_inst param=Metallic before=0.000 after=0.900 runtime=mid applied=1`；A/A2：`arg=0.000 target=weapon_param_metallic on=0 applied=0`，无 MID 行。
- 不变量核对（`log_check.json`，`ok=true`）：full 与 half 各自 A/B/A2 的 `lookdev_light`×6、`lookdev_ppv`、`lookdev_scene`、`lookdev_space`、`lookdev_cam`、`lobby_mat`、`apply`、`state=enter`、`lookdev_shot`、`bg`、`bg_plane`、`CBJQ_CHARACTER_LIFE`、`CBJQ_HOUSE_ANIM`、`CBJQ_REALISM_PILOT` 逐行 SHA1 一致；唯一不同的是 `lookdev_outfit`。6 份日志 `Failed to compile`=0、`LogMaterial: Error`=0、`LogX: Error:`=0。
- 开关：A/A2 `on=0 applied=0`；B `before=0.000 after=0.900 runtime=mid applied=1`（full/half 均同）。

## 客观结果

全图差异（MAE 0–255；A2 = 关闭开关后同条件重拍，作为噪声下限）：

| 机位 | A vs B MAE | A vs A2 MAE | A vs B PSNR | A vs B changed>4 | A vs B changed>20 | 全帧平均亮度 Δ(B−A) |
|---|---|---|---|---|---|---|
| full | 0.5467 | 0.3372 | 35.81 dB | 0.432% | 0.242% | −0.183 |
| half | 0.7402 | 0.3612 | 32.64 dB | 0.579% | 0.492% | −0.396 |

- 结构化差异（|gray diff|≥25 收敛到武器）：full `[538,131,623,312]`（85×181 px），half `[675,162,796,429]`（121×267 px）；武器以外无成块差异（thr12 框含少量 TSR 边缘噪点）。
- 武器 ROI（武器差异框 +16px）平均亮度：full `[522,115,639,328]` A=184.103 / B=168.358 / A2=184.100 → **B−A=−15.745**，A2−A=−0.003；half `[659,146,812,445]` A=179.041 / B=161.081 / A2=179.040 → **B−A=−17.960**，A2−A=−0.001。
- 服装控制区 ROI（躯干布料+皮革，目视裁切）平均亮度：full A=160.444 / B=160.482 → B−A=+0.038；half A=149.677 / B=149.261 → B−A=−0.416（与 A/A2 噪声同量级）→ 服装未被触碰。
- 运行：6/6 exit=0、attempts=1、无重试、单次 18.6–19.6 s；6 张 1920×1080 PNG。

## 主观评价（总控实际看图）

审图文件：`review_full_AB.jpg`、`review_half_AB.jpg`（A | B | B−A×4 + 武器/服装 2× 放大）。

- **武器（2× 放大）**：A 为哑光沙色/卡其枪身，观感偏塑料；B 变为深灰/炭黑金属，枪身导轨、槽线与边缘仍有高光，紫色握把与红色部件颜色保留。整体明显变暗（half 最清楚：浅卡其 → 接近黑色枪灰），但轮廓与结构清晰，没有糊成黑块。
- **服装（2× 放大）**：A/B 的紫/黑外套、裙摆、短裤、皮带、枪套、护具肉眼无差异；控制区亮度差 ≤0.42/255，与 A/A2 噪声同量级。
- **全身距离**：B 的武器在明亮背景下仍可读，金属质感比 A 的塑料感更可信；服装层次未受影响。
- **半身距离**：武器细节清楚，暗部未丢失；服装无变化。
- **偏暗评价**：变暗是 Metallic 0→0.9 的正常物理结果（漫反射被吸收、高光由基础色染色），大厅 0 SkyLight、无反射捕获，只靠 6 盏方向光。是否可接受、是否需配合反射环境或更低 roughness 属于美术决策，本轮不做。

## 判断（按 docs/LOOKDEV.md 判据）

- 「服装/装备的材质区别」中「金属 vs 非金属」这一项：B 有可见改善（武器从塑料感变为清晰金属，服装不变，暗部结构仍在）→ **保留 B 候选**。
- 未达默认开启条件：只测了 1 个角色/武器/场景，开关保持默认关闭，不写默认预设。
- 未测 / 局限：皮革 vs 织物区分（本轮未动；候选：皮革槽 Roughness 0.52→~0.38）；武器偏暗是否可接受/是否需反射捕获或降 roughness；正常玩法光照/其他机位未测；武器贴图 UV 对真金属的适配未做贴图级分析；帧时未测。

## 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译 + 50 C++ 测试） | PASS | `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 50` 输出 `CPP build and automation checks succeeded.`，50/50 |
| 资源完整 | PASS | 6/6 PNG 1920×1080（A/B/A2 × full/half） |
| 正常退出 | PASS | 6/6 exit=0，attempts=1，无重试，18.6–19.6 s |
| 唯一变量 | PASS | 仅 B 组 `-CBJQMainOutfitWeaponMetallic=0.9`（仅武器槽 MID Metallic 0→0.9）；日志不变量 SHA1 三组一致 |
| 恢复默认 | PASS | A2 `on=0 applied=0`，无 MID；A vs A2 MAE 0.3372（full）/0.3612（half） |
| 服装控制区不变 | PASS | full B−A=+0.038、half B−A=−0.416（噪声量级） |
| 武器金属区分 | PASS | 武器 ROI 亮度 −15.75（full）/−17.96（half），审图确认金属观感与高光保留 |
| 复查 | SKIP | 本轮只测 girl001/skin01101；换角色/武器复查未做（Round 02 的换装样本无该武器材质链路，未复用） |
| 皮革 vs 织物 | SKIP | 本轮唯一变量只动武器 Metallic；留作下一轮单变量 |
| BLOCKED / Unknown | — | 帧时未测；武器偏暗是否可接受待美术决定；仅 1 个角色/武器/场景 |

## QUALITY.md 一行记录

2026-12-31 / 712b6e6+本轮 / 1920×1080 原生 TSR 100% / 唯一变量：运行时武器槽 `MI_wp04a_a001a_inst` Metallic 0.0→0.9（`-CBJQMainOutfitWeaponMetallic=0.9`） / A、B 原始图 `Evidence/quality/2026-12-31-round03-outfit/`（本地），对比图 `docs/screens/lookdev/round03/` / 帧时未测 / 退出 6/6 exit=0 / 保留 B 候选（武器呈金属质感、高光保留，服装不变；武器偏暗待美术决定）。

## 文件

- 本目录：`report.md`、`review_full_AB.jpg`、`review_half_AB.jpg`、`metrics.json`、`log_check.json`、`investigation.md`
- 本地原始（不入 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round03-outfit\`（A/B/A2 × full/half 的 PNG + `.log`、`shots_run.json`、`metrics.json`、`log_check.json`、`outfit_probe.json`、`probe_report.json`、`review_*_AB.jpg`、`investigation.md`）

## 安全 / 隐私

仅使用项目既有素材（角色、武器与现有材质实例；MID 仅运行时生成，不落盘）；无新增外部素材；无密钥、token、密码或个人信息；未改地图/默认预设。
