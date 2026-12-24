# CBJQ UE 5.9 资产导入与材质生成（Pipeline/ue）

本目录只在脚本**运行时**写入 UE 项目的 `/Game/CBJQ/Generated`、地图 `/Game/Maps/L_Dev_Lookdev` 和项目 `Config/DefaultEngine.ini`（以及 `Saved` 下临时 4×4 默认贴图 PNG）。当前未启动 UnrealEditor，也未改真实 `DefaultEngine.ini`。

## 文件

| 文件 | 作用 |
|---|---|
| `pipeline_logic.py` | 纯 Python（不 import unreal）：参数映射、Schema 校验、父链 merge、Skeleton 分组 key、槽位→材质索引、INI 更新、报告汇总 |
| `material_builder.py` | 在 UE 内用 `MaterialEditingLibrary` 构建并编译、保存 7 个母材质 |
| `ue_stage0_bootstrap.py` | 在 UE 内创建/重建干净 `/Game/Maps/L_Dev_Lookdev`（灯光/雾/PP/地板/轴向参照/3 个 PlayerStart），曝光范围 -10..20，写 `DefaultEngine.ini` |
| `import_package.py` | 读取 `package_manifest.json`，导入 PNG/SKM/FBX/glTF/动画，创建 MI 并绑材质槽；幂等覆盖自身目标包 |
| `test_ue_pipeline_logic.py` | 普通 Python `unittest` 离线测试（不依赖 UE） |

## 母材质与近似说明

输出目录均为 `/Game/CBJQ/Generated/Materials`：

1. `M_CBJQ_Skin`：`MSM_PREINTEGRATED_SKIN`（若枚举不存在退 `MSM_SUBSURFACE`）。参数：`DiffuseColor`、`NormalMap`、`Ramp_skin`（Texture，Sampler `COLOR`）；`Roughness=0.55`、`Specular=0.35`、`SubsurfaceStrength=0.25`、`RimLightIntensity=0.03`、`RimLightRange=4.0`、`NormalStrength=1.0`、`RampStrength=0.25`（Scalar）；`BaseColorTint` 白、`SubsurfaceColor`、`ShadowTint`、`RimTint`（Vector）。
   - **近似声明**：非原自定义皮肤/Ramp Shader。`Ramp_skin.R` 与 `RampStrength` 相乘作为 Lerp Alpha，在 Albedo 与 `Albedo*ShadowTint` 间插值（默认 Ramp 用本地线性黑图 R=0，默认不偏暗），不会把线性图集直接当颜色。
2. `M_CBJQ_Character`：`DiffuseColor`、`NormalMap`、`RoughnessMap`、`MetallicMap`、`AOMap`；`Roughness=0.55`、`Metallic=0`、`Specular`、`NormalStrength`。Metallic 默认黑图 R=0 再加标量；Roughness 默认白图 R=1 再乘标量。
3. `M_CBJQ_Hair`：纹理槽 `BaseColor`、`NormalMap`（`DiffuseColor` 映射自动转 `BaseColor`）；`Roughness`、`Specular`、`Anisotropy`、`NormalStrength`。优先 `MSM_HAIR` + `MP_ANISOTROPY`；连接或 `recompile_material` 失败会清空图重建 `MSM_DEFAULT_LIT`（无 Anisotropy 接入），并把原因记入报告 `fallbacks`。
4. 眼/眼部阴影拆成两个母材质（避免 MaterialInstanceConstant 不能切 BlendMode）：
   - `M_CBJQ_Eye`：Opaque DefaultLit，不透明眼球。
   - `M_CBJQ_FaceDecal`：`BLEND_TRANSLUCENT` DefaultLit，标量 `Opacity` 接 MP_OPACITY（DepthWrite 用半透明材质默认处理）。
   - 兼容清单写 `M_CBJQ_EyeAndFaceDecal` 时，按 `blendMode`/`isEyeShadow` 分到 `M_CBJQ_FaceDecal` 或 `M_CBJQ_Eye`。
5. `M_CBJQ_WorldOpaque` / `M_CBJQ_WorldMasked`：`DiffuseColor`（映射接受 `BaseColor`/`Albedo`）、`NormalMap`、`RoughnessMap`；`Roughness`、`Metallic`、`NormalStrength`、`Specular`。Masked 为 `BLEND_MASKED`，标量 `OpacityMask` 乘 `DiffuseColor.A` 接 `OpacityMask`。

所有母材质法线一致使用：`NormalMap.RGB -> ComponentMask(RG) * NormalStrength -> AppendVector(xy, NormalMap.B) -> Normalize -> MP_NORMAL`（不整段 RGB×标量）。每个母材质 `recompile_material` 返回非空错误列表即抛错/记 `errors`，并保存 package。贴图参数 `SamplerType`：颜色 `COLOR`，法线 `NORMAL`，Roughness/Metallic/AO 遮罩 `MASKS`。

### 参数映射规则（`SLOT_TO_MASTER_PARAM`）

优先级：
1. 显式 `paramMap`（manifest 顶层按材质名，或材质条目内 `paramMap`，值为目标母材质参数名）；
2. 母材质同类别参数精确名（其次大小写不敏感精确名）；
3. `SLOT_TO_MASTER_PARAM` 候选表（按当前母材质是否支持过滤）；
4. 语义别名：`Diffuse/Albedo/SkinColor` → `DiffuseColor`（或 `BaseColor`），`Normal` → `NormalMap`，`Roughness/Smoothness` → 标量 `Roughness`（`Smoothness` 标量自动做 `1-x`）或贴图 `RoughnessMap`，`Spec` → `Specular`，`Metal` → `Metallic`，`AO/Occlusion` → `AOMap`，`Alpha/Opacity` → `Opacity`/`OpacityMask`，`SSS` → `SubsurfaceStrength`。

不在母材质参数集且无法语义映射的参数**不静默丢弃**：计入该 MI 的 `unmapped`，并汇总到 `import_report.json` 的 `unmapped_parameters`（名→次数）、`unmapped_top`（Top 20）和 `unmapped_total`。这表示近似母材质不支持该原自定义参数，不影响其他参数导入。

## package_manifest.json Schema（v1）

相对路径默认相对 manifest 所在目录解析；若给 `rootDir` 则优先相对 `rootDir`（相对时拼在 manifest 目录下）。

```json
{
  "schemaVersion": 1,
  "rootDir": "G:/optional/export/root",
  "paramMap": {
    "MI_Skin": { "SkinBaseColorCustom": "DiffuseColor" }
  },
  "textures": [
    { "name": "T_Skin_D", "source": "tex/skin_d.png", "kind": "color" },
    { "name": "T_Skin_N", "source": "tex/skin_n.png", "kind": "normal" },
    { "name": "T_Skin_R", "source": "tex/skin_r.png", "kind": "mask" }
  ],
  "materials": [
    {
      "name": "SkinFace",
      "master": "M_CBJQ_Skin",
      "textures": { "DiffuseColor": "T_Skin_D", "NormalMap": "T_Skin_N", "Ramp_skin": "T_Skin_D" },
      "scalars": { "Roughness": 0.55, "SSS": 0.3 },
      "vectors": { "SubsurfaceColor": [0.8, 0.35, 0.28, 1.0] }
    },
    {
      "name": "EyeShadow",
      "master": "M_CBJQ_FaceDecal",
      "textures": { "DiffuseColor": "T_Skin_D" },
      "scalars": { "Opacity": 0.65 }
    }
  ],
  "meshes": [
    {
      "name": "Girl_Body",
      "source": "meshes/body.fbx",
      "skeletal": true,
      "boneNames": ["root", "pelvis"],
      "slotMaterialIndexes": [0, 1],
      "materials": ["SkinFace", "MI_SomeOtherMaterialName"]
    }
  ],
  "animations": [
    { "name": "Face_Idle", "source": "anims/idle.psa", "format": "psa",
      "skeletonKind": "face", "skeleton": "Girl_Face", "mirrorY": true },
    { "name": "Body_Walk", "source": "anims/walk.fbx", "format": "fbx",
      "skeletonKind": "body", "skeleton": "Girl_Body" }
  ]
}
```

字段规则：
- `schemaVersion`（或 `version`）必须为 `1`；`textures/materials/meshes/animations` 为列表，至少一类非空；每类内 `name` 唯一非空。非材质条目必须有 `source`（或 `file`）。
- `textures[].kind`：`color`（默认，sRGB+TC_DEFAULT）、`normal`（sRGB=False+TC_NORMALMAP）、`mask`/`linear`（sRGB=False+TC_MASKS）。
- `materials[].master` 可为上表母材质名、简写（`skin`/`hair`/`masked` 等）或 `M_CBJQ_EyeAndFaceDecal`；也可给 `profile/family/category` 提示。参数可写成嵌套 `textures/scalars/vectors`，也兼容 MaterialPipeline 的 `resolved.{textures,scalars,vectors}` 或 `layers[]`（每层 `scalarParameterValues` 等，index 0 为子层，按 root→child 覆盖合并）。
- `materials[].textures` 的值可填本清单贴图 `name`、`source` 路径、贴图包路径或带 `.Object` 的引用字符串；找不到对应已导入贴图会记 `errors`（`mi_texture`）。
- `meshes[]`：`skeletal:true` 提示 SkeletalMesh；`.glb/.gltf` 不传 `FbxImportUI`，走 UE 默认 glTF/Interchange 导入。`slotMaterialIndexes` 优先把“第 i 个已导入槽”映射到源材质索引；否则按材质名/`slotNames` 精确匹配，再按 `Slot_<n>` 尾数字匹配（越界记 error）。
- **Skeleton 复用**：`skeleton_group_key` = `face|...` 或 `body|...` + SHA256(`boneNames`)。`skeletonKind` 为 `face/face44/facial` 或 `isFace:true` 归为 face，绝不与 body 共享。相同 group 的后续 FBX 在导入前通过 `FbxImportUI.skeleton` 指定首个同组网格的 Skeleton；glTF 导入后也登记其 Skeleton 供后续动画使用（建议给动画显式写 `skeleton` 网格名或 `skeletonKind`）。无显式 bones/hash 时退回按网格名单独分组，避免误共享。
- **动画**：FBX 用 `FbxImportUI(import_mesh=False, import_animations=True, skeleton=...)`；PSA 用 `AnimSequenceFactory(target_skeleton=...)` + controller 写轨道（默认 `mirrorY=true` 复现旧面部 PS A 的 Y 取反约定，非镜像骨骼可设 `false`）。要求返回资产非空且 `get_play_length() > 0`，否则记 `errors`。

## UE 命令行执行顺序

前置：C++ 模块已编译，且先运行过 `material_builder.py` 生成母材质。复用 `../run_ue.ps1`（它设置 `CBJQ_PY_REPORT` 并以 `-ExecutePythonScript` 启动编辑器，**不要**在本阶段提前手动启动）：

```powershell
# 0. 离线自测（普通 Python，不需要 UE）
cd G:\CBJQ_UE5\Pipeline\ue
python -m unittest -v test_ue_pipeline_logic.py

# 1. Stage0 Lookdev 地图 + DefaultEngine.ini（ GameDefaultMap / EditorStartupMap ）
$env:CBJQ_PROJECT_DIR = 'G:\CBJQ_UE5\CBJQ'   # 可选；不传则用 unreal.Paths.project_config_dir()
..\run_ue.ps1 -PythonScript G:\CBJQ_UE5\Pipeline\ue\ue_stage0_bootstrap.py -ReportName stage0_bootstrap.json -TimeoutSec 600

# 2. 构建母材质
..\run_ue.ps1 -PythonScript G:\CBJQ_UE5\Pipeline\ue\material_builder.py -ReportName material_builder.json -TimeoutSec 1200

# 3. 导入资产包（也可在命令行 ExtraArgs 传 '--manifest','G:\...\package_manifest.json'，或直接设置 CBJQ_PACKAGE_MANIFEST）
$env:CBJQ_PACKAGE_MANIFEST = 'G:\path\to\package_manifest.json'
..\run_ue.ps1 -PythonScript G:\CBJQ_UE5\Pipeline\ue\import_package.py -ReportName import_report.json -TimeoutSec 3600
```

报告路径优先级：
- `ue_stage0_bootstrap.py`：`CBJQ_PY_REPORT` → `--report` → `<Project>/Saved/ue_stage0_bootstrap_report.json`。`errors` 为空才 `ok=true`。
- `material_builder.py`：`CBJQ_PY_REPORT` → `<Project>/Saved/material_builder_report.json`。含每个母材质 `compileErrors` 和 `fallbacks`。
- `import_package.py`：写 `CBJQ_PY_REPORT`（或 `--report`）以及 manifest 同目录 `import_report.json`（若路径不同）。包含各类 `counts.{ok,failed}`、`slot_bindings`、`skeleton_groups`、`unmapped_parameters`/`unmapped_top` 和 `errors`；`errors` 非空时 `ok=false`。

`import_package.py` 只删除/覆盖它本次要生成的 `/Game/CBJQ/Generated/{Textures,Meshes,Animations,MaterialInstances}/<目标资产名>`，不清空整个 Content，也不删除 `material_builder.py` 的母材质目录。
