# 待办想法（BACKLOG）

> 后续想法先记这里，不占当前轮范围。

- 半写实后续顺序（docs/LOOKDEV.md）：五步已完成（Round 02 接触阴影保留 B 候选；Round 03 武器金属保留 B 候选；Round 03b 皮革 0.38/0.20 弱正向、方向停止；Round 04 头发 Roughness 0.52/0.20 不可见、方向停止；Round 05/05b/05c 皮肤 SubsurfaceStrength 惰性、Specular 0.62/0.80 不可见/触白、方向停止；Round 06 性能与增强：保留 A 默认，TSR 67% 为性能候选）；Round 07 环境光 SkyLight 1x/4x 均无可见收益、方向停止（开关默认关闭保留）。
- 环境光后续候选（Round 07 已停，未排期，属美术/架构方向需用户决定）：3D 大厅场景 + 真实地面/环境反弹；反射捕获（Sphere/Box Reflection Capture）或指定 cubemap（`SLS_SpecifiedCubemap`）；不同捕获位置/半球颜色；主光/顶部光/曝光重平衡（Derived：6 盏方向光 4.4/4.2 主导，环境光只均匀提亮暗部并压平对比）。
- 性能与增强后续（Round 06）：未测——TSR 屏幕百分比 75/85 折中、动态画面拖影/发丝闪烁（录屏/运动）、VRAM 峰值、UI 文字清晰度（NoUI）、插帧、FSR/OpenSR/DLSS 对照（FSR 有 1/3 退出崩溃风险）、GPU 硬件时间戳/PresentMon；若采用 TSR 67% 需用户按画质偏好决定是否改默认。
- UE 皮肤后续（2026-12-31）：sRGB 修正已永久应用（5 张蒙版贴图 srgb=False，备份保留）；`WarmTint` 血色向量候选 `-CBJQMainSkinWarmTint=1`（B=(1.000,0.450,0.380)，Δ(R−G) +1.4~+2.3，总控审图通过，默认关闭保留）；`PoreTiling`/`FinePoreTiling` ×0.5（v2d）无可见毛孔改善，方向停止（开关默认关闭保留）；v2f 灯光缩放 `-CBJQMainLightScale=0.7` 已保留 B 候选（默认关闭；背景板 Unlit 不变，脸部 luma 225→210.6、sat +0.075、Δ(R−G)+9.75、grad +13.5%；服装/头发/眼睛同步变暗 −15~−19 luma；是否设为大厅默认/试更轻档 0.8/0.85/主光单灯重平衡待用户决定）；下一步候选：母材质 Coat/油光层（现仅 roughness lerp + OilSpecBoost，无湿润高光）、SP_Char_Skin_CWeak 参数/SSS、母材质法线合成（毛孔被 mip 平均+归一化稀释，治本需资产改动或更近机位/更高分辨率）、更轻 WarmTint 档（如 (1.0,0.52,0.45)）；AI 贴图 4K 放大两轮（第 1 轮 albedo、第 2 轮全部 14 张皮肤贴图 4×）均仅轻微可测、2K/游戏距离不可见 → **方向停止、不保留候选**；法线 AI 放大有负向副作用（Pore/FinePore XY 方差 −10~−20%、G 偏置、face_skin_n 近平坦被抹平）；后续皮肤细节方向在材质层/灯光曝光/更高输出分辨率而非贴图超分（`docs/screens/lookdev/blender-ai-upscale-2/report.md`）；运行时标量 `RoughnessScale` 1.5 / `-CBJQMainSkinV2` 两轮无明确收益已停，不推荐启用；未测：`-CBJQPilotSkinD` 预设级 A/B。
- Blender 皮肤材质 v2（2026-12-31 完成，保留 Blender 候选，代码默认关闭 `skin_v2`）：8 类皮肤贴图 + `RANDOM_WALK_SKIN` 在 Blender 渲染里明显去掉塑料感（总控审图 PASS）；UE 实景接入 v2/v2b 两轮已做（根因：蒙版 sRGB 误采样、SubsurfaceStrength 接在 Profile 不读引脚、6 灯高调曝光、1080p 毛孔 mip；运行时标量无可见收益已停）→ 下一步待用户决定是否做资产级 sRGB 修正 / 材质 SP / 灯光重平衡；眼睛/头发材质另立项；`girl001_body00_d` 同名冲突（pilot 命中 girl001_01 副本 vs UE 较亮版）是否修正待决策。
- Blender v2f 灯光对照（2026-12-31 完成，总控审图 PASS，展示对照）：skin_v2 场景 4 盏 AREA 灯 Energy ×0.7、World/相机/材质不变；B 角色压暗 15–16 luma、肤色更暖红饱和（Δsat +0.027）、高光更柔、脸部过曝面积 0.2255%→0.0464%、高频 1.002（质感保留）、背景 ROI Δluma +0.001；说明 v2f 灯光叠在 Blender 好效果上仍成立（`docs/screens/lookdev/blender-v2f/report.md`）。未测：0.8/0.85 档、只降 key+rim、与 UE v2f 跨渲染器对齐。
- UE 皮肤 v2f 默认启用（2026-12-31 用户决定「还不错设置成默认吧」，已完成）：`LightScale` 默认 0.7（不传参数自动 ×0.7；`-CBJQMainLightScale=1` 恢复旧亮度；其他值可调）；验证 5/5 exit=0、默认=v2f B（噪声级）、override1=旧 A（噪声级）、背景 ROI Δluma≈0；生效范围仅 L_Main 大厅；其他大厅角色/机位未重拍、显式 0.8 档未实拍（`docs/screens/lookdev/ue-skin-v2f-default/report.md`）。后续若觉得其他角色压得太暗，可再评估分角色/分灯组缩放。
- 头发/眼睛后续（Round 04）：Roughness 方向已停；未测候选：Specular 0.6→0.4、BacklightStrength 0.06→0.15、Anisotropy 调整（需逐个单变量）；眼睛已是默认 V4 试点，若再测可试 ClearCoatRoughness/WetStrength，但需新增开关；`hair01_shadow` 槽对应部位待确认。
- 皮革 vs 织物后续（Round 03b）：0.38/0.20 两轮均未达可见区分，已停止；开关保留默认关闭。如未来再试可考虑 DetailRoughStrength/Specular 联动（需单独变量）并换角色复查。武器金属偏暗后续候选：降 roughness（0.55→?）或加反射捕获/金属贴图，需美术决定。
- 接触阴影后续候选（未排期）：opacity/尺寸/衰减多档、真实地面网格投影；半身机位脚底不在框内（接触感只由 full 判断）。
- 光照方向候选（未排期）：测试主光 4.4 / 顶部 1.5 / 曝光偏置 0.25 对高调白发高光与面部层次的影响（Derived：补光 ×0.5 不足以改善）。
- 睁眼诊断 clip 已可用：`-CBJQMainFaceClip=dlg_stand01`（默认关闭，不改默认表现）；后续若评估眼神/眼窝可直接复用。
- 若本轮保留 B：换不同发色/服装样本复查补光候选（本轮已保留 A，此项暂不适用）。
- 帧时测量（各轮均未测，待性能与增强步骤）。
- ROADMAP 候选：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 渲染提升 / 验收发布。
- FSR 退出期偶发 EXCEPTION_ACCESS_VIOLATION 0x3d8 排查（未排期）。
