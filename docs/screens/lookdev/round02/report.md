# Lookdev Round 02 — 空间与接触：脚底接触阴影

- 日期：2026-12-31
- 代码版本：`48789d1` + `b0ef912`（大厅运行时开关与对照脚本；不改地图/默认资产）
- 方向：`docs/LOOKDEV.md` 后续顺序第 1 步「空间与接触」（首个最小实验）
- 问题：`L_Main` 大厅没有地面网格，角色脚底在 2D 背景前缺乏接触阴影；在脚底加一块运行时柔和半透明接触阴影，能否改善全身距离的空间落地感？
- **结论：保留 B（接触阴影）作为候选（已换发色/服装复查通过）。** full 机位脚底出现柔和暗椭圆，接触感有可见改善，人物/服装/灯光/背景完全一致；换 `girl002a`/`skin02202` 复查定位与外观同样正确（见复查节）。开关默认仍为 0（关闭），未改默认预设或资产。

## 基线调查（Verified，详见 `investigation.md`）

- `L_Main` 地图内容：6 盏 Movable DirectionalLight、1 个 `MainBGPlane`、1 个 unbound PPV、1 个 PlayerStart；**没有地面/地板网格，没有 SkyLight / PointLight / SpotLight / RectLight**。运行时 `other_static_mesh=0` 证实除背景板外无其他 StaticMeshActor。
- `MainBGPlane`：`/Engine/BasicShapes/Plane`，loc (−262, 104, 58)，rot pitch=90，scale (6, 13.333, 1) → 约 600×1333 cm 竖直 2D 背景板；材质 `/Game/CBJQ/MainUI/M_MainBG`（Surface / Opaque / Unlit，纹理参数 `BG`=T_Main_BG_001），`cast_shadow=false`。
- 角色：`girl001` / 默认服装 `skin01101`，`SkinC/weak` 3 槽。运行时 Body bounds：origin (5.135, 119.702, 89.941)，extent (38.044, 38.692, 82.505) → **脚底 z=7.44**，foot_xy (5.13, 119.70)。
  - 更正：round01 曾据日志里的 `Center/Height`（`Origin+0.18H`、`0.58H` 的显示值）换算出脚底 z≈72.7，那是误读；真实脚底由 bounds 直接算得 z=7.44。
- 资产探测（AssetRegistry：`/Game/CBJQ` 4292 条 + Engine 3267 条，未扫盘）：
  - 关键词命中的 Material/Texture 几乎都是角色眼部/头发阴影贴图（Lit，角色专用）、MainUI 图标（UI 域）或小尺寸 additive VFX 贴图，均不适合做世界空间脚底阴影。
  - **采用 `/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke`**：Domain=Surface、BlendMode=Translucent、ShadingModel=Unlit、two-sided；参数 `Tex`、`Intensity`、`Opacity`、`Color`（Emissive=Color×Intensity×Tex.RGB，Opacity=Opacity×Tex.A）→ 可压暗背景，作为接触阴影。
  - `M_CBJQ_VFX*` 为 Additive（只能加亮）；`DefaultDeferredDecalMaterial` 需要已有受影表面（场景无地面）→ 不可用；Opaque/Lit 世界材质只适合作备选「受影地面」，本轮未用。

## 固定条件（Verified，来自本轮运行日志）

| 项 | 值 |
|---|---|
| 关卡 / 样本 | `L_Main` 大厅，`girl001` / 默认服装 `skin01101`，背景 `bg=001` |
| 实际材质 | `lobby_mat applied=3 source=SkinC/weak` |
| 输出 / 内部尺寸 | 1920×1080 原生 PNG；viewport `1920x1080`；`r.ScreenPercentage=100`；`-CBJQUpscaler=tsr` |
| UI | 隐藏（`-CBJQMainShotNoUI`） |
| 姿势 | 冻结在 t=0.8s：body `girl001_show_stand01`，face `girl001_dlg_rest_idle01`；程序化 idle/呼吸摇摆时间=0.8，`preset_frozen=1 frozen_t=0.800` |
| 曝光 / 后处理 | PPV unbound：bloom 0.10/阈值 0.75，vignette 0.30，exposure bias 0.25，min=max 1.0，saturation 1.12，contrast 1.29，white temp 6000，indirect 0.8；0 个 SkyLight |
| 灯光（运行时 6 盏 Movable 方向光） | MainKeyWarm 4.4 @(420,−40,260) p3；MainFillCool 1.9 @(360,260,180) p0；MainFillWarm 1.5 @(380,−320,160) p1；MainRimCyan 4.2 @(−340,180,250) p2；MainRimWarm 2.8 @(−300,−220,230) p4；MainTop 1.5 @(0,0,400) p5 |

机位（A/B/A2 三组日志一致）：

| 机位 | 相机 | 参数 |
|---|---|---|
| full（默认机位） | loc (500, 40, 148)，rot P=−6.370 Y=175.426，FOV 38 | 与主界面大厅默认相机一致，三轮一致 |
| half（半身） | loc (374.455, 56.179, 119.643)，rot P=0 Y=170.241，FOV 35 | center (5.135,119.702,119.643)，height 95.7064，frac 0.72，dist 374.74（由运行时 bounds 计算；本轮起呼吸/摇摆也冻结在 t=0.8，故与 round01 数值略有差异；取景在膝盖以上，**脚底不在框内**） |

## 唯一变量（Verified，B 组日志）

`-CBJQMainContactShadow=1` 运行时覆盖（仅场景实例，不写回资产）：

- 在 `Now>=1.5s` 时由 Body bounds 求脚底并 spawn：`/Engine/BasicShapes/Plane`，scale (1.2, 0.95, 1) → 120×95 cm，loc (5.135, 119.702, 8.236)（脚底 z+0.8），rot yaw=−9.759（对齐角色朝向）；Movable、NoCollision、CastShadow=false。
- 材质：`M_CBJQ_VFX_Smoke` 的 MID：`Color=(0,0,0,1)`、`Intensity=1`、`Opacity=0.55`（`opacity=clamp(0.55×strength,0,1)`）、`Tex`=运行时 256×256 径向 smoothstep 渐变（Transient，不落盘）。
- 日志：`lookdev_space ... contact_arg=1.000 contact_on=1 contact_opacity=0.550` + contact actor 行；A/A2：`contact_arg=0.000 contact_on=0`，无 contact actor。
- 灯光（6 行 `lookdev_light`）、`lookdev_ppv`、`lookdev_scene`、`state=enter`、`bg_plane`、`lobby_mat` 在 A/B/A2 间逐行 SHA1 一致；相机/曝光/材质/冻结姿势不变；无 `contact_failed` 或材质编译错误。

## 客观结果

全图差异（MAE 0–255；A2 = 关闭开关后同条件重拍，作为噪声下限）：

| 机位 | A vs B MAE | A vs A2 MAE | A vs B PSNR | A vs B changed>4 | A vs B changed>20 | A vs A2 changed>4 |
|---|---|---|---|---|---|---|
| full | 0.7997 | 0.2393 | 35.37 dB | 1.974% | 0.943% | 0.146% |
| half | 0.3339 | 0.3605 | 50.51 dB | 0.164% | 0.004% | 0.212% |

- full 结构化差异框（|gray diff|≥12 且行/列≥8px）：`[583, 940, 914, 1061]`（331×121 px，脚底区域）；B vs A2 MAE 0.8273 / PSNR 35.36 dB。
- 脚底裁切框 `[567, 924, 930, 1077]`（差异框 +16px）平均亮度：A=175.242、B=156.743、A2=175.251 → **B−A=−18.50**，A2−A=+0.009；全帧平均亮度 A=199.20 / B=198.70（−0.50）。
- half：无结构化差异（`contact_bbox=null`），B 与 A 的差异与 A/A2 噪声同量级 → 半身机位取景在膝盖/大腿以上，脚底在框外，阴影不可见（预期，镜头未改）。

运行：6/6 exit=0、attempts=1、无重试、单次 18.8–19.4 s；6 张 1920×1080 PNG（2.45–2.50 MB）。

## 主观评价（总控实际看图）

审图文件：`review_full_AB.jpg`（A | B | B−A×4 + 2× 脚底放大）、`review_half_AB.jpg`；另直接查看了 `B_full.png` 全分辨率原图。

- **全身（full）**：A 脚下无阴影，鞋底与 2D 背景画出的地面线之间没有接触关系，角色略显悬浮；B 在两脚之间及脚后出现柔和暗椭圆，鞋底与地面产生接触感，人物本身、服装、灯光、背景完全一致。2× 放大可见阴影中心较深、边缘平滑渐隐，没有硬边或色块；全图距离下不抢眼、不改变人物明暗。
- **半身（half）**：脚底不在取景框内，A/B 无可见差异（与指标一致）。
- **与 round01 补光线关系**：本轮未动灯光；round01 已判定补光 ×0.5 无改善，保留 A 基线。

## 判断（按 docs/LOOKDEV.md 判据）

- "B 在全身距离已有改善"成立（接触感可见改善，且未损害近景）→ **保留候选**；换发色/服装复查已通过（见下节）。
- 未达默认开启条件：复查通过前不写默认预设，开关保持默认关闭。
- 未测 / 局限：无真实地面网格（阴影是悬浮半透明平面，无真实投影/接触遮蔽）；只测 `strength=1`（opacity 0.55）一档，颜色/尺寸/衰减未做多档；帧时未测。

## 复查：换发色/服装样本（girl002a / skin02202）

- 目的：按判据换不同发色/服装样本验证同一开关（`-CBJQMainContactShadow=1`）。
- 样本：`girl002a` + 时装 `skin02202`（白发带红挑染、橙/黑服装；与 `Pipeline/run_mainmenu_shots.ps1` 的 lobby_unit_outfit 同款）；full 机位，其余条件与首轮相同（1920×1080 原生 TSR 100%、无 UI、freeze 0.8、bg 001、无 FaceClip）。
- 运行：A/B/A2 各 1 次，均 exit=0、无重试，18.9 / 19.0 / 19.1 s；原始文件在 `Evidence/quality/2026-12-31-round02-contact-recheck/`（本地）。
- 日志核对：三组 `state=enter unit=girl002a outfit=skin02202`、`lookdev_light`×6 / `lookdev_ppv` / `lookdev_scene` / 相机 / FOV / `lobby_mat` 一致；Body bounds origin (7.048,125.920,99.116)、extent (42.033,47.673,87.684) → `foot_z=11.43`、`foot_xy=(7.05,125.92)`；B 组 contact actor loc (7.048,125.920,12.232)（foot_z+0.8）、rot yaw=−9.759、scale (1.2,0.95,1)、extent (67.18,56.98,0)、opacity 0.550、`M_CBJQ_VFX_Smoke`；A/A2 `contact_on=0`。
- 指标（`recheck_metrics.json`）：A vs B MAE 0.8228 / PSNR 36.24 dB / changed>4 2.124% / >20 0.865%；A vs A2 MAE 0.3804 / PSNR 49.11 dB / >4 0.276% / >20 0.008%；B vs A2 MAE 0.7884。接触框 [576,924,876,1041]（351×117 px；复查脚本改用 10% 峰值行密度取最大连续带，避免全身 TSR 抖动干扰）；接触区（框+16px）平均亮度 A 183.522 / B 165.439 / A2 183.525 → **B−A=−18.08**，A2−A=+0.003；全帧平均亮度 A 198.534 / B 198.081（−0.45）。
- 总控审图（`recheck_full_AB.jpg`）：B 脚下柔和暗椭圆居中、贴合双脚位置与角色朝向，边缘渐隐自然；A 脚下无阴影；人物/服装/背景一致。定位与外观在第二个样本上正确。
- 注意：该样本 `lobby_mat applied=0`（`skin02202` 未命中大厅材质覆盖，使用默认材质；round02 的 `girl001/skin01101` 为 `applied=3 SkinC/weak`）。接触阴影不依赖角色材质，不影响 A/B 归因，但两样本材质状态不同，记录备查。
- 复查结论：**PASS**——同一开关在第二角色/服装上定位正确、接触感改善一致 → 保留 B 候选（开关默认仍为 0，不写入默认预设）。

## 验收

| 项 | 结果 | 说明 |
|---|---|---|
| 功能（编译 + 50 C++ 测试） | PASS | `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 50` 输出 `CPP build and automation checks succeeded.`，50/50 |
| 资源完整 | PASS | 6/6 PNG 1920×1080（A/B/A2 × full/half） |
| 正常退出 | PASS | 6/6 exit=0，attempts=1，无重试，18.8–19.4 s |
| 唯一变量 | PASS | 仅 B 组开启 `-CBJQMainContactShadow=1`（opacity 0.55）；灯光/PPV/相机/材质日志三组一致 |
| 恢复默认 | PASS | A2 无 contact actor，`contact_on=0`；A vs A2 MAE 0.2393（full）/0.3605（half） |
| 首选方案 | PASS | 找到并使用 `M_CBJQ_VFX_Smoke`（Surface/Translucent/Unlit），未退到备选地面方案 |
| 半身机位 | SKIP（不适用） | 脚底不在取景框内，阴影不可见属预期；接触感只由 full 机位判断 |
| 复查 | PASS | `girl002a`/`skin02202` full 机位 A/B/A2 3/3 exit=0；A vs B MAE 0.8228，接触区 −18.08，定位与外观正确（`recheck_full_AB.jpg`） |
| BLOCKED / Unknown | — | 帧时未测；无真实地面；仅 1 个角色/服装 + strength=1 一档 |

## QUALITY.md 一行记录

2026-12-31 / 48789d1+b0ef912 / 1920×1080 原生 TSR 100% / 唯一变量：运行时脚底接触阴影 `-CBJQMainContactShadow=1`（120×95cm 径向半透明平面，opacity 0.55） / A、B 原始图 `Evidence/quality/2026-12-31-round02-contact/`（本地），对比图 `docs/screens/lookdev/round02/` / 帧时未测 / 退出 6/6 exit=0 / 保留 B 候选（全身接触感有改善，复查通过）。
复查（girl002a/skin02202，full）：A/B/A2 3/3 exit=0，A vs B MAE 0.8228、A vs A2 0.3804，接触区 B−A=−18.08；原始图 `Evidence/quality/2026-12-31-round02-contact-recheck/`，对比图 `recheck_full_AB.jpg`；定位正确，保留 B 候选。

## 文件

- 本目录：`report.md`、`review_full_AB.jpg`、`review_half_AB.jpg`、`metrics.json`、`investigation.md`、`recheck_full_AB.jpg`、`recheck_metrics.json`
- 本地原始（不入 Git）：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round02-contact\`（A/B/A2 × full/half 的 PNG + `.log`、`shots_run.json`、`metrics.json`、`investigation.md`、`asset_probe*.json`、`review_*_AB.jpg`）；`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round02-contact-recheck\`（A/B/A2 full 的 PNG + `.log`、`shots_run.json`、`metrics.json`、`review_full_AB.jpg`）

## 安全 / 隐私

仅使用项目既有素材（角色、场景与 `/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke` 材质；径向纹理为运行时生成，不落盘）；无新增外部素材；无密钥、token、密码或个人信息；未改地图/默认预设。
