# Blender girl001 皮肤材质 v2：A/B 对照报告（face + body 皮肤槽）

日期：2026-12-31。仓库 `G:\CBJQ_UE5`，代码提交 `746022c`（基线 `8e61ae3`）。证据目录：`Evidence\quality\2026-12-31-blender-skin-v2\`（本地原始 PNG/日志/调参历史；本轮已入 Git）。总控会话 `ses_d3654b110ffdQJEU91wXBzmfB`。

目标：在 Blender Cycles 里把 girl001 皮肤槽（`girl001_face01_inst`、`girl001_face01_inst_2`、`girl001_body00_inst`）从当前简化材质升级为分层皮肤着色，同场景/灯光/机位/姿势/采样渲染 A（旧）与 B（新），由总控审图决定是否继续。眼睛/头发/服装不动。

## 1. 结论

- **总控审图判定：B 有效，保留为 Blender 皮肤候选（`skin_v2=True`，代码默认关闭）。** B 去掉了旧版的塑料/蜡像平滑感：2× 裁切可见真实皮肤微起伏（皮肤法线+毛孔+细毛孔），脸颊/唇周血色更自然，SSS 明暗过渡更柔，唇部轻微湿润高光而无全脸油光；肤色保持原淡粉基调（略暖、略饱和），无蜡感、无油光、无高光触白。眼睛/头发未改，与 A 完全一致（对照干净）。
- 下一步：**接回 UE 实景**（UE `M_Char_Skin_CWeak` 已有同套 8 张贴图；Round05 已发现 `SubsurfaceStrength` 在 UE 运行时惰性、根因 Unknown，这是实景验证的首要线索），另立项派单。
- 本轮代码默认关闭（`skin_v2=False`），旧渲染路径逐字节不变（A 重渲对旧参考 MAE 0.0001、PSNR 88–90 dB）。

## 2. 条件与唯一变量

- 场景/灯光/world(0.55)/ground/机位/pose(frame 60)/采样与 `Evidence/quality/2026-12-31-blender-look/render_closeups.py` + `pilot_render.py` hero 完全一致；Blender 5.2.6 LTS，Cycles HIP（RX 9070 XT），128 spp，adaptive 0.02，OIDN denoise，bounces 6/3/3/4，2560×1440，PNG RGB 8-bit，AgX + Medium High Contrast。
- 相机 A/B `render_log.json` 一致：face 85mm d=1.25 az14° el1°；bust 50mm d=1.25 az18° el2°；hero 55mm d=5.0228 az28° el5° fill 0.86 target (0.0281,−0.0023,0.8135)；bbox A/B 相同。
- **唯一变量**：3 个皮肤槽的材质（A：旧 8 节点 `RANDOM_WALK`；B：新 78 节点 `RANDOM_WALK_SKIN` 分层皮肤）。eye/hair/shadow/outfit 材质节点数与 A 完全相同（eye 8、hair 8、shadow 2、outfit 13）。
- 贴图：14 张全部来自本机现有 PNG 源（对应 UE `Derived/*` 与 `ColorLookdev/Textures/*`，映射与 Round05 `skin_probe.json` 一致），无缺失、无程序化替代；清单与通道语义见 `Evidence/quality/2026-12-31-blender-skin-v2/textures/manifest.json` 与 `investigation.md`。

### v2 材质要点（`Pipeline/blender/pilot_common.py::build_skin_material_v2`）

- 命中条件：槽名含 `face01_inst` 或 `body00_inst` 且不含 `shadow`/`eye`。
- Base Color：DiffuseTex(sRGB) → BloodMask×WarmTint(0.93,0.72,0.66) lerp（face 0.14 / body 0.05）→ Tint(1,1,1) → Detail×2 lerp（face 0.24 / body 0.16）。
- Roughness：`RoughC_weak` 线性 ×1.0 → clamp 0.18–0.75 → OilMask 权重 `clamp(Oil×0.75,0,0.60)` 向 0.22 lerp → clamp；Coat Weight `clamp(Oil×0.32,0,0.22)`，Coat Roughness 0.14，Coat IOR 1.36。
- Normal：皮肤法线（强度 0.80）+ PoreNormal（UV×5.0，0.40）+ FinePoreNormal（UV×9.0，0.26），DirectX 翻绿，XY 加权 + Z 重建归一化。
- BSDF：`RANDOM_WALK_SKIN`，SSS Weight face 0.90 / body 0.85，Radius (1.0,0.35,0.2)，Scale face 0.004 m / body 0.0035 m，SSS IOR 1.40，Subsurface Anisotropy 0.80，IOR 1.40，Specular IOR Level 0.46，Anisotropic 0.0，Metallic/Sheen/Emission 0，Alpha 1。
- 调参历史：`B_r1/ B_r2/ B_r3/`（r1 毛孔偏粗+大腿发红 → 降法线强度与血色调低；诊断 T1–T4 定位大腿发红是 A 的 `girl001_body00_d.png` 同名命中 `girl001_01` 副本导致，最终 B 对齐 A 底色只测材质）。

## 3. 耗时与退出

| 图（2560×1440） | A 耗时 / 大小 | B 耗时 / 大小 |
|---|---:|---:|
| face 特写 | 14.63 s / 3,151,700 B | 16.56 s / 3,198,311 B |
| bust 特写 | 13.54 s / 3,607,957 B | 14.39 s / 3,631,532 B |
| hero 2K | 11.45 s / 3,116,086 B | 11.91 s / 3,133,014 B |
| 合计（含导入/建材质） | 40.48 s | 43.83 s |

A/B 均独立进程渲染成功，无崩溃、无超时；B 比 A 慢 6–13%（SSS + 8 张贴图）。

## 4. 指标（`metrics.json`，0–255）

全图 A vs B：

| 图 | MAE | PSNR dB | changed>4 | changed>20 | 全图 Δluma |
|---|---:|---:|---:|---:|---:|
| face | 0.3107 | 43.97 | 2.369% | 0.0549% | +0.104 |
| bust | 0.1351 | 48.12 | 0.987% | 0.0175% | +0.040 |
| hero | 0.0616 | 52.87 | 0.342% | 0.0027% | +0.013 |

皮肤 ROI：

| 图 / ROI | luma A→B（Δ） | Δsat | std A→B | p05 / p95 A→B | luma≥250 % | ROI MAE |
|---|---:|---:|---|---|---|---:|
| face / face_skin [640,940,1180,1280] | 181.51→182.82 (**+1.31**) | +0.0142 | 36.29→35.84 | 107.0/209.9 → 108.3/208.3 | 0→0 | 3.246 |
| bust / face_skin [800,250,1080,435] | 154.60→156.66 (**+2.06**) | +0.0098 | 61.32→61.52 | 10.6/207.0 → 10.5/207.2 | 0→0 | 3.149 |
| hero / face_skin [1120,220,1260,340] | 130.88→131.36 (+0.47) | +0.0049 | 75.90→76.00 | 7.6/209.6 → 7.5/209.4 | 0→0 | 1.445 |
| hero / thigh_skin [1165,840,1235,995] | 168.15→169.19 (**+1.04**) | +0.0036 | 48.01→47.80 | 54.7/199.0 → 55.5/199.0 | 0→0 | 2.212 |

- 高光触白：所有皮肤 ROI `luma≥250` 0%→0%；全图 luma≥250 占比 A/B 相同（来自头发/服装高光），无新增过曝。
- 参考核对：A 对旧 `2026-12-31-blender-look` 三张参考 MAE 0.0001、changed>4 0%，旧路径未受影响。

## 5. 总控审图（实际查看 `review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`）

- **face**：A 为均一平滑浅粉（塑料感明显）；B 脸颊/鼻/下巴出现细密皮肤纹理与毛孔起伏（2× 裁切可见，非 r1 的粗橙皮），脸颊微红、唇色更饱和且有轻微湿润高光，明暗交界更柔；整体亮度 +1.3 luma、饱和度 +0.014，仍为白皙肤色，未油亮/蜡感/过曝；暗部与发丝遮挡区无色偏。
- **bust**：差异只落在脸部皮肤；B 更红润、更有立体感，服装/护甲/头发/眼睛与 A 完全一致。
- **hero**：B 脸部远景略暖；大腿与 A 同调（Δluma +1.04、Δsat +0.0036），2× 裁切可见细微皮肤质感，无晒伤样红斑；护膝/袜/服装不变。
- 结论：**B 有效**。眼睛/头发仍为旧简化材质，与升级后的皮肤同框时反差更明显（按要求未改，另立项）。

## 6. 验收（PASS / FAIL / SKIP / BLOCKED）

| 项 | 结果 | 依据 |
|---|---|---|
| 功能：6 张 2K 渲染产出 | PASS | A/B 各 3 张 2560×1440，独立进程，无崩溃/超时 |
| 唯一变量：仅 3 皮肤槽变化 | PASS | 节点数 A/B 对比：eye 8、hair 8、shadow 2、outfit 13 不变；皮肤 8→78 `RANDOM_WALK_SKIN`；A 重渲对旧参考 MAE 0.0001 |
| 资源完整：皮肤贴图 | PASS | 14/14 来自本机现有 PNG 源，`textures/manifest.json` |
| 正常退出 | PASS | A/B 渲染日志无错误 |
| 视觉：塑料感改善 | PASS | 总控实看 3 张审图板：毛孔/血色/SSS/唇部湿润可见，无蜡感/油光/过曝 |
| 高光无触白 | PASS | 皮肤 ROI `luma≥250` 0% |
| 眼睛/头发 | SKIP | 本轮范围外，未改 |
| 接回 UE 实景 | SKIP | 下一步另立项 |
| 其他光照/机位/角色 | SKIP | 仅 studio 3 点光 + frame 60 + girl001 |
| `body00_d` 底色差异（A 命中 girl001_01 副本 vs UE `T_girl001_body00_d` 较亮） | SKIP / Unknown | 本轮对齐 A 只测材质；是否修正 pilot 基线或改用 UE 底色需单独决策（`textures/body00_d_ue_girl001.png`） |
| Tint 未施加、Anisotropic 高光=0、SSS Anisotropy=0.8 | 说明 | 见 report §7 |

## 7. 缺口 / 未知

1. `TextureLibrary` 同名 PNG 冲突：A 的 `girl001_body00_d.png` 实际命中 `girl001_01_body01_skm/.../girl001_01/girl001_body00_d.png`（mean RGB 199/163/153）；UE SkinC/weak body MI 用 `T_girl001_body00_d`（228/173/157）。本轮 B 对齐 A；是否改用 UE 底色是独立变量。
2. UE 侧：`M_Char_Skin_CWeak` 已有同套 8 张贴图与节点，但 Round05 实测 `SubsurfaceStrength` 0.01/1.00 均无差异（惰性，根因 Unknown）、Specular 0.62/0.80 不可见/触白；接回实景需先查清 UE 皮肤着色/SSS 是否实际生效及参数映射。
3. 眼睛/头发未改；Tint 未施加；Subsurface Anisotropy 0.8、高光各向异性 0；body OilMask 峰值不在大腿（肩/手臂未单测）。
4. 仅 studio 3 点光 + frame 60 + girl001，未测其他光照/机位/角色/变体。

## 8. QUALITY 一行记录

`746022c / 2560×1440 / 唯一变量：3 个皮肤槽 Blender 材质（skin_v2 分层皮肤）/ A、B：Evidence/quality/2026-12-31-blender-skin-v2/{A,B}/ / 耗时 A 40.48s、B 43.83s（128spp HIP，6 张）/ 退出正常 / 保留 B（Blender 皮肤候选，代码默认关闭；总控审图有效，下一步接回 UE 实景）`

## 9. 文件

- 代码（提交 `746022c`）：`Pipeline/blender/pilot_common.py`（新增 `SKIN_V2_TEX_DIR / SKIN_V2_TEXTURES / SKIN_V2_PARAMS / is_skin_v2_slot() / build_skin_material_v2()`；`build_material`、`build_materials_for_mesh` 增加 `skin_v2=False / skin_tex_dir / skin_params` 可选参数，默认关闭）、`Pipeline/blender/render_skin_v2_ab.py`、`Pipeline/make_blender_skin_v2_board.py`。
- 本目录：`report.md`、`review_face_AB.jpg`、`review_bust_AB.jpg`、`review_hero_AB.jpg`、`metrics.json`、`investigation.md`。
- 原始证据（已入 Git，70.7 MB / 84 文件）：`Evidence/quality/2026-12-31-blender-skin-v2/`：`A/`、`B/` 六张 PNG + `render_log.json` + stdout；`B_r1/ B_r2/ B_r3/` 调参历史；`textures/` 15 PNG + `manifest.json`；`_probe/`（探针/网格/ROI 裁切/诊断 T1–T4）；`metrics.json`；`investigation.md`；`report.md`。
- 未改 `docs/` 以外资产；未改 UE C++/资产。

## 10. 安全 / 隐私

仓库内新增文件为代码、渲染图、指标与调查文档；未包含密钥、token、密码、个人隐私或未授权素材（贴图均来自本机项目既有 PNG 源）。原始 PNG 已做扫描：无凭据类字段。
