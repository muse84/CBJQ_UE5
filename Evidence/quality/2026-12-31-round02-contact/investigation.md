# Round 02 基线调查 — 空间与接触（L_Main / 脚底接触阴影）

日期：2026-12-31。仓库 `G:\CBJQ_UE5` HEAD=`48789d1`（调查与实现期间未 commit）。
证据目录：`G:\CBJQ_UE5\Evidence\quality\2026-12-31-round02-contact\`。
本文件所有结论的来源：`Pipeline/ue/build_main_level.py`、`CBJQ/Source/CBJQ/CBJQMainMenuGameMode.cpp` 实读，以及两次 UE Python AssetRegistry 探测（`asset_probe.json` / `asset_probe2.json`，日志见 `Logs/ue_python_20261231_1057*.log` / `105759*.log`）。运行时数字来自本轮 6 次拍摄日志中的 `CBJQ_MAIN lookdev_space` 行。

## 1. 背景平面与场景几何（Verified：build_main_level.py + 运行时 lookdev_space 日志）

- 地图反序列化内容（`build_main_level.py` 第 94–166 行）：6 盏 Movable DirectionalLight（MainKeyWarm 4.4 / MainFillCool 1.9 / MainFillWarm 1.5 / MainRimCyan 4.2 / MainRimWarm 2.8 / MainTop 1.5，default cast_shadow=1）、1 个 `MainBGPlane`、1 个 unbound PostProcessVolume、1 个 PlayerStart。**没有地面/地板网格，没有 SkyLight / PointLight / SpotLight / RectLight**。
- `MainBGPlane`：`StaticMeshActor`，tag=`MainBGPlane`，mesh=`/Engine/BasicShapes/Plane`（100×100 cm，bounds extent 50×50×0），loc=(-262, 104, 58)，rot=(pitch=90, yaw=0, roll=0)（竖直，面向 +X 相机方向），scale=(6.0, 13.333, 1.0) → 约 600×1333 cm 的 2D 背景板。材质 `/Game/CBJQ/MainUI/M_MainBG`：Domain=Surface、BlendMode=Opaque、ShadingModel=Unlit、two-sided，唯一纹理参数 `BG`（默认 `T_Main_BG_001`，运行时由 GameMode 按 `-CBJQMainBg` 覆盖）。`cast_shadow=false`、NoCollision。
- 运行时 `lookdev_space` 日志记录（见第 5 节）：`bg_plane`、`bg_loc/rot/scale/extent`、`other_static_mesh`（除背景板与本轮 contact 平面外的 StaticMeshActor 数量 → 0，确认无地面/无阴影接收体）。
- 角色：`BoardChar`（`ACBJQOperativeCharacter`）spawn 于 `GMainCharLoc=(0,126,96)`，朝向 `GMainCamLoc-GMainCharLoc` 的 yaw；`girl001`/`skin01101`（默认服装）SkinC/weak。脚底 z 由运行时 `BodyComp->Bounds` 计算（Origin.Z − BoxExtent.Z，见第 5 节）。无地面意味着角色下方没有可接受真实投影的几何体，且 6 盏方向光有 shadow 也只能投在自身/背景板上（背景板 cast_shadow=false 只影响它作为投影源；它仍可接收阴影，但位于角色身后 260 cm，不在脚下）。

## 2. 资产探测（Verified：AssetRegistry，`asset_probe.json` / `asset_probe2.json`）

- 扫描范围：`/Game/CBJQ`（4292 个资产，954 个 Material/MaterialInstance 条目）+ `/Engine/EngineMaterials`、`/Engine/EngineResources`（3267 个条目）。未扫磁盘。
- 关键词 `shadow/soft/gradient/radial/glow/blob/dot/circle/fade/alpha` 命中 62 个 Material*、36 个 Texture：
  - 几乎全部是角色/眼/发的 `*_eye01_shadow_inst` / `*_hair01_shadow_inst`（眼睛/头发阴影贴图，32×32，角色专用 Lit 材质）→ **不能**用作世界空间脚底阴影。
  - `/Game/CBJQ/MainUI/Icons/T_Main_CircleRing`（MainUI 图标，UI 域资产，不可直接贴世界平面）。
  - `/Game/CBJQ/VFX/Textures/T_VFX_Glow`（VFX 贴图，32×32 级小图，配 additive 材质）。
  - Engine：`T_SphereShadow_RGBA_5-15-30-60deg`、`ColorGradingWheelGradient`、`GradientTexture0`（后处理/调色资源，非世界材质可用参数）。
- 全部基础 Material（`/Game/CBJQ`，`all_cbjq_materials` 中 class=Material）候选评估：
  - **`/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke`**：Domain=**MD_SURFACE**（世界表面可用）、BlendMode=**BLEND_TRANSLUCENT**、ShadingModel=**MSM_UNLIT**、two_sided=true；参数：Texture `Tex`、Scalar `Intensity` / `Opacity`、Vector `Color`。图结构（`Pipeline/ue/m5_build_assets.py` 第 476–509 行）：`Emissive = Color.RGB × Intensity × Tex.RGB`，`Opacity = Opacity × Tex.A`；默认值 Color=(0.62,0.62,0.64,1)、Intensity=0.42、Opacity=0.55、Tex=`T_VFX_Smoke`。→ **采用**：MID 设 `Color=(0,0,0,1)`、`Intensity=1`、`Opacity=strength×0.55`、`Tex=`运行时 256×256 径向 smoothstep 渐变（白 RGB + 径向 alpha，Transient，不落盘），即得到柔和黑色半透明接触阴影。
  - `M_CBJQ_VFX` / `M_CBJQ_VFX_Ring`：MD_SURFACE/Unlit 但 **BLEND_ADDITIVE**、无 Opacity 参数 → 只能加亮，不能压暗，不用。
  - `M_CBJQ_FaceDecal`：Surface/Translucent/**DefaultLit**，参数 `DiffuseColor`/`Opacity`/`BaseColorTint` → 可压暗但受光照影响、本来是脸部贴花材质，不作首选。
  - `M_CBJQ_WorldOpaque` / `M_CBJQ_WorldMasked` / `M_CBJQ_Character` / `M_CBJQ_Skin` / `M_CBJQ_Hair` / `M_CBJQ_Eye` / `M_CBJQ_WorldOpaque` 等：Opaque/Masked/Lit → 只适合备选「受影地面」。
  - `M_MainBG`：Surface/Unlit/**Opaque**，唯一 `BG` 纹理参数，无透明度 → 不可做接触阴影（且是背景板专用）。
  - Engine：`DefaultDeferredDecalMaterial`（Domain=DeferredDecal，只能投影到已有受影表面，L_Main 无地面 → 无法使用）；`Widget3DPassThrough_Translucent`（Surface/Translucent/Unlit，`SlateUI` 纹理参数，但为 Slate 3D 控件穿透材质，非世界 VFX 用途）；`DefaultMaterial`/`WorldGridMaterial`（Opaque Lit，仅备选）；`EmissiveMeshMaterial`（Additive）。
- 结论：**存在可用的世界空间半透明/Unlit/可参数化材质 → 采用首选方案**（非备选地面方案，无需退而求其次）。
- 注：`/Game/CBJQ/MainUI` 下除 `M_MainBG` 外注册表里没有其他 Material（其余为图标/背景纹理与字体/Slate 资产）；UI 域纹理（Icons、T_Main_BG_*）不可直接当世界空间材质用。

## 3. 实现（运行时开关，默认 0=关闭）

- 开关：`-CBJQMainContactShadow=<strength>`，`0`/缺省=关闭（不 spawn 任何 actor，A/A2 日志 `contact_on=0`）；`>0` 开启，`strength` 为不透明度倍率，`opacity = clamp(0.55 × strength, 0, 1)`，`strength` 解析后 clamp 到 [0, 2]。拍摄 B 组用 `-CBJQMainContactShadow=1` → opacity=0.55。
- 时机：`BeginPlay` 只解析开关；`Tick` 在 `Now>=1.5s`（与 half/face 相机切换同帧边界、冻结姿势已稳定）调用一次 `ApplyLookdevSpace()`：先由 `Body->Bounds` 求脚底 `FootZ = Origin.Z − BoxExtent.Z` 与 XY 中心，再（仅当 strength>0）spawn：
  - mesh `/Engine/BasicShapes/Plane`（100×100 cm，水平 +Z 法线），scale=(1.2, 0.95, 1) → 120×95 cm 椭圆（长轴沿角色 Actor 朝向 yaw），rot=(0, 角色 yaw, 0)，loc=(FootXY.X, FootXY.Y, FootZ+0.8)（+0.8 cm 防 z-fight）。`Movable`、NoCollision、`CastShadow=false`、`ReceivesDecal=false`。
  - 材质：`UMaterialInstanceDynamic::Create(M_CBJQ_VFX_Smoke)`；`Tex`=运行时 `UTexture2D::CreateTransient(256,256,PF_B8G8R8A8)`（SRGB=true、Bilinear、Clamp、NeverStream；alpha = smoothstep(1−r)，r=半径 0..1），`Color=(0,0,0,1)`、`Intensity=1`、`Opacity=0.55×strength`。不保存任何资产，不改默认值。
  - 引用保存在 GameMode 的 `UPROPERTY`（`ContactShadowActor/ContactShadowMID/ContactShadowTex`）防 GC。
- 诊断日志：`CBJQ_MAIN lookdev_space ...` 记录背景板 loc/rot/scale/extent、`other_static_mesh`、body bounds origin/extent、`foot_z`、`foot_xy`、`contact_arg/contact_on/contact_opacity`；spawn 成功另起一行 `lookdev_space contact actor=... loc=... rot=... scale=... extent=... mesh=... material=... parent=... tex=transient_radial_256 opacity=...`；失败输出 Warning `contact_failed reason=...`。`lookdev_shot` 行追加 `contact_arg/contact_on`。
- 备选方案（未启用）：若没有 `M_CBJQ_VFX_Smoke` 这类材质，则改为在脚底 spawn 小尺寸水平受影地面（Engine Plane + `M_CBJQ_WorldOpaque` 暗色 MID）验证真实投影——视觉副作用明显（凭空出现地板色块），本轮不需要。

## 4. 运行时测量（Verified：6 份 *.log 的 `lookdev_space` 行，A/B/A2 完全一致）

- `bg_plane=1 bg_loc=(-262, 104, 58) bg_rot=(P=90, Y=0, R=0) bg_scale=(6.000, 13.333, 1.000) bg_extent=(0, 666.65, 300.00)`（与 build_main_level.py 一致；extent 是组件 bounds 世界空间半尺寸：X=0 厚、Y=±666.65、Z=±300）。
- `other_static_mesh=0`（除背景板与本轮 contact 平面外无任何 StaticMeshActor → 确认无地面/阴影接收体）。
- 角色 Body bounds（1.5 s 冻结姿态）：`body_origin=(5.135, 119.702, 89.941)`，`body_extent=(38.044, 38.692, 82.505)` → 体高 165.01 cm，**`foot_z = 89.941 − 82.505 = 7.44`**，`foot_xy=(5.13, 119.70)`。
  - 注：round01 half 机位日志里的 `center z=119.643 / height=95.7064` 是 `ApplyLookdevCamera` 打印的 `Center=Origin+BodyH×0.18` 与 `Height=BodyH×0.58`，不是 bounds 本身；据此换算的脚底 z≈72.7 是误读，真实脚底由 bounds 直接算得 z=7.44（角色 Actor 位于 z=96，网格最低点 z=7.44）。
- B 组 spawn 的 contact 平面（full/half 两次日志逐字一致）：`actor=StaticMeshActor_1 loc=(5.135, 119.702, 8.236) rot=(P=0, Y=-9.759, R=0) scale=(1.200, 0.950, 1.000) extent=(67.18, 56.98, 0.00)`，`mesh=/Engine/BasicShapes/Plane`，`material=/Game/CBJQ/VFX/M_CBJQ_VFX_Smoke`，`tex=transient_radial_256`，`opacity=0.550`，`color=(0,0,0)`。yaw=-9.759 即 BoardChar 朝向（面向相机 (500,40)）。
- A/A2 日志：`contact_arg=0.000 contact_on=0 contact_opacity=0.000`，无 contact actor 行；B 日志：`contact_arg=1.000 contact_on=1 contact_opacity=0.550` 且有 contact actor 行。无 `contact_failed`，无 `M_CBJQ_VFX_Smoke` 编译/材质错误。
- 不变量核对：同一机位下 A/B/A2 的 `lookdev_light`（6 行）、`lookdev_ppv`、`lookdev_scene`、`state=enter`、`bg_plane`、`bg=`、`lobby_mat` 逐行 SHA1 完全一致；half 的 `lookdev_cam_applied` 三次逐字一致；`lookdev_shot` 的 cam/rot/fov/viewport/screenpct/fill_scale/fill_matched/freeze/noui 一致（仅 contact_arg/contact_on 不同）。

## 5. 拍摄结果（A/B/A2 × full/half，1920×1080 TSR 100，无 UI，freeze 0.8，无 FaceClip）

- 6 次均 exit=0、未超时、attempts=1、retryNote 空，单次 18.8–19.4 s（见 `shots_run.json`）。
- full 机位（`metrics.json`）：
  - A vs B：MAE **0.7997**、PSNR **35.37 dB**、changed>4 **1.974%**、changed>20 **0.943%**；结构化差异框（|gray diff|≥12，行/列≥8px）`[583, 940, 914, 1061]`（331×121 px，脚底区域）；全帧平均亮度 A=199.20 / B=198.701（−0.499）。
  - A vs A2：MAE 0.2393、PSNR 51.64 dB、changed>4 0.146%、changed>20 0.002%（仅 TSR 噪点）。
  - B vs A2：MAE 0.8273、PSNR 35.36 dB、changed>4 1.971%、changed>20 0.946%。
  - 脚底裁切框 `[567, 924, 930, 1077]`（contact bbox +16 px）：平均亮度 A=175.242 / B=156.743 / A2=175.251 → **B−A = −18.50**，A2−A = +0.009（JPG 中可见：B 脚下出现柔和暗椭圆，A/A2 无）。
- half 机位：A vs B MAE 0.3339、PSNR 50.51 dB、changed>4 0.164%、changed>20 0.004%，无结构化差异（contact bbox=None）；A vs A2 MAE 0.3605；B vs A2 MAE 0.3548 → **半身机位画面在膝盖/大腿以上，脚底 z≈7–30 落在取景框外，contact 阴影不可见**（镜头未改动，按要求保留同机位对比）。
- 审图 JPG：`review_full_AB.jpg`（2896×1064，A | B | B−A×4 + 2× 脚底放大）、`review_half_AB.jpg`（2896×879，A | B | B−A×4 + 底部条放大），均在证据目录内。
