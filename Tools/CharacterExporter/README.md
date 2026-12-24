# CharacterExporter — Snowbreak 角色源资产批量导出管线（供 UE5 导入）

针对 CUE4Parse 精确 `LoadPackage` 导出角色原始（官方和谐基线，不采用 `Paks/mods` 覆盖包）的：
主身体 SKM、独立脸部 SKM、武器网格探测、基础材质参数贴图（PNG）以及身体/脸部核心动作（GLB 内嵌多 clip 动画）。
全程只读 D 盘 Pak 和 `G:\CBJQ_UE5\Generated\materials` 的只读参考 JSON；输出只写入 `Generated/characters` 与 `Evidence/characters`。

## 1. 命令与构建

环境：.NET 10 SDK（本机 `10.0.203`），已引用本机源码：
`G:\cbjq_recon\tools\cue4parse-master\CUE4Parse-master\CUE4Parse` 与 `CUE4Parse-Conversion`。

```powershell
cd G:\CBJQ_UE5\Tools\CharacterExporter
dotnet build CharacterExporter.csproj -c Release -o bin\Release

# 首轮核心集（身体 <=20、脸部 <=5，可参数扩大）
.\bin\Release\CharacterExporter.exe `
  --groups girl001 `
  --out G:\CBJQ_UE5\Generated\characters `
  --max-anims 20 --max-face-anims 5

# 第 2 / 第 3 队友：只需把 --groups 换成对应角色目录组名，多个组用英文逗号分隔
.\bin\Release\CharacterExporter.exe --groups girl002,girl003 --max-anims 30 --max-face-anims 8

# 独立结构校验（重写 manifest 中的 ok，并产出 Evidence 报告）
python -X utf8 G:\CBJQ_UE5\Tools\CharacterExporter\scripts\verify_and_report.py
```

注意：多组跑完后 `verify_and_report.py` 的 `report` 默认写到 `Evidence\characters\girl001_export_report.json`（当前针对首轮 girl001；接第 2/3 组时可在脚本里把报告文件名按组拆分或另存）。`manifest.json` 每组位于 `manifest["groups"][i]`，组目录为 `<out>/<group>/`。

依赖运行库（均由现有已验证环境提供，不要改动它们）：
- AES key：`0xC14735...2FA7`（与 `SnowProps` / `MaterialPipeline` 相同），Snowbreak 专用 `CUE4Parse` 分支 + `zlib-ng2.dll`（从 `G:\cbjq_recon\tools\SnowProbe` 动态查找初始化）。
- Pak 根：`D:\cbjq\game\Game\snowbreak\game\Game\Content\Paks`。用 `DefaultFileProvider` 精确 `LoadPackage` / `TryLoadPackage`，**不要用专用 UModel 扫全库**（会被 mods 搞崩）。

## 2. 产物布局（每个 group）

- `meshes/<group>_body_skm.glb`：身体干净网格（LOD0，含骨骼层级、蒙皮权重、UV、法线、材质槽/材质实例引用）。
- `meshes/<group>_body_anims.glb`：**同一身体网格/骨架 + 内嵌 N 条 glTF animation**（推荐 UE 导入入口；一次 `AssetImportTask` 同时得到 SKM + Skeleton + 多条 AnimSequence，此模式已在 `girl001_clips_ue` UE5.9 PlaybackV2 验证过）。
- `meshes/<group>_face_skm.glb`：脸部独立 SKM（girl001 为 44 骨、`girl001_face01_skm_Skeleton`，并保留 MorphTarget 目标，方便表情/BlendShape 使用）。
- `meshes/<group>_face_anims.glb`：脸部骨架 + 内嵌 <=5 条脸部动画。
- `meshes/<group>_weapon_skm.glb`：**仅当找到真武器 SKM 时存在**。
  - girl001 的武器族为 `wp04a`/`wp04b`（含 WP04A 真武器族判定 `is_wp04_family: true`），但包内 `Characters/Weapon/wp04a*` 的主体、弹匣、枪口、瞄具均为 **StaticMesh (`*_sm`)**，没有武器 SkeletalMesh (`*_skm`)。
  - 因此按规范 `weapon_mesh` 写 **`status: "missing"`**，绝不拿 `AcaciaMarry_Prop18_skm` 这类角色挂件/戒指配件冒充。`candidate_weapon_static_meshes` 列出真实武器 SM 包路径；另附一份明确标注非 SKM 的补充参考 `girl001_weapon_static_ref.glb`（不计入 `weapon_mesh` 交付数）。
- `textures/*.png`：去重后的基础贴图。按**材质参数名**（`DiffuseColor`/`NormalMap`/`SpecularTexture`/`IDMap`/`SkinMap` 等）+ 资产自身 `SRGB`/`IsNormalMap` 标志分类，不靠文件名盲猜：
  - `DiffuseColor` → `srgb: true`，`usage_classified: "diffuse"`
  - `NormalMap` → `srgb: false`，`usage_classified: "normal"`
  - 采集来源：材质实例自身 `TextureParameterValues` + 材质管线已解析的父链 `resolved.textures`（`G:\CBJQ_UE5\Generated\materials\manifest.jsonl` 只读合并，覆盖继承贴图）。用 CUE4Parse `texture.DecodeMip` + `CTexture.Encode` 解码为 PNG（即 `TextureExporter` 同款解码路径）。

## 3. manifest.json 字段与 ok 语义

- 顶层与每组：`ok`、`group`、`source_character_packages`、`warnings`、`unresolved`、`assets[]`。
- 每个资产：`type`（`body_mesh`/`face_mesh`/`weapon_mesh`/`texture`/`anim_body`/`anim_face`）、`package_path`、`file`（相对 `Generated/characters`）、`format`、`skeleton_path`、`root_bone`/`head_bones`/`bone_count`、`material_slots`（槽名 → 原始材质实例包路径）、`sha256`、`bytes`；动画另含 `clips[]`（`package_path`、`duration_s`、`frames`、`fps`、`track_bones_mapped`、`animsequence_track_count`）。
- 脸部独立性：`face_mesh.skeleton_is_independent_face = true`、`skeleton_differs_from_body = true`，独立骨架路径已写入 `skeleton_path`。
- `ok` 由 `scripts/verify_and_report.py` **基于真实解析**回写：文件存在、非 0、SHA256 匹配；GLB 二进制解析验证非 0 顶点、skins/joints 数、JOINTS_0 最大索引不越界、蒙皮权重非零、骨骼树索引合法、动画通道数及**跨帧四元数/位移增量非 0（真的在动）**；PNG 用 PIL `load()` 全解码通过。不是看导出命令 exit 0。

## 4. 格式选择原因：为什么用 GLB 而不是 FBX

- **UE 已验证路径**：本机旧工程 `girl001_clips_ue`（UE5.9）用 UE Python `unreal.AssetImportTask`（`factory=None, options=None`）直接导入含多 animation 的 `.glb`，成功生成独立 `SkeletalMesh`、`Skeleton` 与一批 `AnimSequence`，并通过 PIE 实播骨骼位移/旋转与像素审计；独立 44 骨脸部 GLB 也用 `import_girl001_face.py` 同一方式导入成功。静态网格侧 `Area01/Tools/ue_import_all_meshes.py` 同样验证过 `.glb` 导入和材质槽名保留。
- **无需额外转换器**：CUE4Parse-Conversion 原生输出 `Gltf2`（SharpGLTF 写 `.glb`）；它**不输出 FBX**。本机未发现 `blender.exe`（快速路径与 PATH 检查均无）。强写 FBX 反而要新造未验证的蒙皮/坐标代码。
- **UE 导入时应选哪个**：
  - 要带动画导入：优先把 `girl001_body_anims.glb` / `girl001_face_anims.glb` 通过 UE 编辑器 glTF Importer（或 Python `AssetImportTask`）导入。导入后若想与干净模型分离，也可以只用 `*_body_skm.glb` 建主 SKM，再从 `*_anims.glb` 提取 AnimSequence 并**重定向/指定到同一骨架资产**（注意同名骨架被 UE 导入器合并或各生成一份 Skeleton 的情况）。
  - FBX 何时用：如果后续某管线要求 FBX，再用 Blender（glTF→FBX）或 UE 内导出转 FBX；当前未安装 Blender，所以不把未验证的 FBX 作为首轮交付格式。UE 原生不支持直接导入 PSA/UMesh 作为标准默认选项，故不采用散装 `.psa`。
  - 若希望导入动作时不重复建网格：UE 的 glTF/Interchange 导入选项里取消 SkeletalMesh 勾选并指定目标 Skeleton；若用 Python `AssetImportTask` 自动导入后，在 UE 侧把 AnimSequence 的 Skeleton 与主 SKM 对齐（同一 200 骨/44 骨命名与 rest pose）。

## 5. 坐标、单位、骨架与动作数学注意（避坑清单）

1. **单位**：UE 原生是 cm、Z-up、左手系；glTF 规范是米、Y-up。CUE4Parse `Gltf.cs` 写骨骼与顶点时用 `UnitScale=0.01` 和 `SwapYZ(pos)=(x,z,y)`、`SwapYZ(quat)=(qx,qz,qy,-qw)`（注意 `(x,z,y)` 行列式为 -1，但 CUE4Parse 对顶点、法线、骨骼局部 TRS **一致使用同一 SwapYZ 变换**，内部自洽；UE 的 glTF 导入器会再转回 UE 空间，旧工程已实测落地和位移幅度正常：如 `base_run_loop` 世界位移约 97 cm）。
2. **动画局部 TRS 映射**：本工具用 CUE4Parse `UAnimSequence.ConvertAnims(skeleton)` 取得解压/解 ACL 后的 **local-space 骨骼 TRS**（KeyQuat/KeyPos），空通道回退该骨参考姿态 `ReferenceSkeleton.FinalRefBonePose[i]`，然后套用与 `Gltf.cs` 完全相同的 `(x,z,y)*0.01` 与 `(qx,qz,qy,-qw)`，并做四元数归一化与相邻帧半球连续（dot<0 取反）。
   - **没有复现旧 PSA 坑**：没有对 UModel PSA 的“增量/逆局部四元数”再乘逆 rest pose。动作直接来自包内 `UAnimSequence`（`ConvertAnims`），并按 glTF 节点名映射到骨架节点。若未来改用旧 UModel `.psa` 文件，`build_girl001_anim_gltf.py` 已验证 UModel PSA 原始四元数是**逆局部旋转**，需用 `ROTMAP=(x,z,-y)` 且 `qc.xyz = -(q.xyz @ ROTMAP.T)` 并做连续化处理，不能直接套 UE 四元数。
   - 动作长度/帧率：记录的是 `UAnimSequence.SequenceLength` 秒、`NumFrames`、`fps`；采样时间 `t=f/fps`。导入 UE 后循环首尾的根运动与原地化需按玩法语义逐条在 UE 侧配（旧工程 README 也提示循环首尾闭合与根位移未全局验证）。
3. **头/骨骼命名**：girl001 身体 200 骨、根骨 `root_01`；脸部 44 骨、根骨 `Bone_face001`。`head_bones` 在 manifest 中列出含 `head` 的骨名。
4. **脸与身体挂接与时间轴同步（UE 端做）**：脸部是独立 `Skeleton` 的独立 SKM，**不能直接把 44 骨脸动画放到 200 骨身体 Skeleton 上播放**。UE 侧做法：
   - 把脸 SKM 设为独立 SkeletalMeshComponent（或 LeaderPose 不适用于异骨架时改用子组件/主从组件）：挂到身体 `head` 骨 socket，固定相对变换（局部位置/旋转对齐）；身体播放身体 AnimSequence，脸组件单独播放 44 骨脸 AnimSequence（`AnimationMode = AnimationSingleNode` 或各自 AnimBP）。
   - **时间轴同步**由 UE 端控制：两处组件设置相同的 `PlayRate`，切动作/说话/表情时用 `SetPosition` / `Montage_SetPosition` 同步到同一时间点；脸部若只播静态表情，可用 Curve/BlendShape（GLB 已带 MorphTarget 名）替代骨动画。别假设身体动画自带 44 脸骨轨道——身体 SKM 骨架与脸骨架分离。
   - 部分动作（如 `girl001_ui_sayhello01`）映射到身体骨骼的轨道数为 157/200（部分骨骼无轨道回退 rest pose，属正常）；`track_bones_mapped` 记录实际写出的骨骼轨道数。
5. **贴图颜色空间**：manifest 给的是建议 `srgb`（综合材质参数名和资产 `SRGB` 标志）与资产原始 `asset_srgb_flag`、`is_normal_map_flag`。在 UE 里导入 Normal 时手动设 `CompressionSettings = TC_Normalmap` 并关 sRGB；`SpecularTexture`/`MatCap` 类属于卡通材质高光/MatCap 辅助图，UE 里重建自定义 shader 时参考材质管线的参数 JSON 使用。
6. **和谐基线说明**：挂载的是官方 `Paks` 目录（未把 `Paks/mods` 作为覆盖源加入 provider）。基线脚本 `harmonize_baseline.py` 做的运行时修改（如 `ResourceAmend` / `Localization` 重定向）属于运行时资源选择逻辑，本导出器直接取包内原始 SKM/贴图引用；如果某服装官方和谐重定向到了 `_a` 后缀资源，当前 `body01` 选取的是该组目录下 `_body01_skm`（girl001 实测为 `girl001_body01_skm`，材质槽映射与材质管线 manifest 可交叉核对）。接第 2/3 队友时若对应角色有基线重定向包名，可在 `FindSkmPackage` 候选优先级里按基线解析后的路径指定。

## 6. girl001 实测结果摘要

- 运行时间：全量首次约 11s，最终全量重跑实测 14s（编译一次成功后）；产物总计约 53 MB（远小于几百 MB 预算）。
- 身体 SKM：200 骨，8 个材质槽；脸 SKM：44 骨、4 材质槽、独立骨架、含 MorphTarget。
- 身体动画 13 条（未凑满 20，宁缺毋滥且全部验证为真实非静态运动）：`base_idle01`、`base_walk_loop`、`base_run_loop`、`aim_stand`、`shoot_stand`、`base_reloadstand`、`skill01_a`、`skill03`、`show_idle01`、`ui_sayhello01`、`ui_login01`、`ui_stand01`、`base_rush_loop`。`dodge/roll` 在 girl001 的 `Anim*` 包名中未检索到匹配包，已在 `unresolved` 如实记录、未伪造。
- 脸部动画 3 条（<=5）：`girl001_show_idle01`（44 骨全轨道）、`girl001_a_stand01`、以及共享 44 骨脸骨架的 `girl001b_02_com01_face_ma_confession_e_standby_01`（第 3 条来自同脸骨架的共通脸目录 `CommonFace/girl001_com01`，跨角色变体前缀复用同一 44 骨脸骨架，导入 UE 时仍需指定/匹配 girl001 的 face Skeleton）。
- 验证报告：`G:\CBJQ_UE5\Evidence\characters\girl001_export_report.json`（`ok: true`）；导出控制台日志 `girl001_export_console.log`。
