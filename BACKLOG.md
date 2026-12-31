# 待办想法（BACKLOG）

> 后续想法先记这里，不占当前轮范围。

- 半写实后续顺序（docs/LOOKDEV.md）：五步已完成（Round 02 接触阴影保留 B 候选；Round 03 武器金属保留 B 候选；Round 03b 皮革 0.38/0.20 弱正向、方向停止；Round 04 头发 Roughness 0.52/0.20 不可见、方向停止；Round 05/05b/05c 皮肤 SubsurfaceStrength 惰性、Specular 0.62/0.80 不可见/触白、方向停止；Round 06 性能与增强：保留 A 默认，TSR 67% 为性能候选）；Round 07 环境光 SkyLight 1x/4x 均无可见收益、方向停止（开关默认关闭保留）。
- 环境光后续候选（Round 07 已停，未排期，属美术/架构方向需用户决定）：3D 大厅场景 + 真实地面/环境反弹；反射捕获（Sphere/Box Reflection Capture）或指定 cubemap（`SLS_SpecifiedCubemap`）；不同捕获位置/半球颜色；主光/顶部光/曝光重平衡（Derived：6 盏方向光 4.4/4.2 主导，环境光只均匀提亮暗部并压平对比）。
- 性能与增强后续（Round 06）：未测——TSR 屏幕百分比 75/85 折中、动态画面拖影/发丝闪烁（录屏/运动）、VRAM 峰值、UI 文字清晰度（NoUI）、插帧、FSR/OpenSR/DLSS 对照（FSR 有 1/3 退出崩溃风险）、GPU 硬件时间戳/PresentMon；若采用 TSR 67% 需用户按画质偏好决定是否改默认。
- 皮肤后续（Round 05/05b/05c 已停）：SubsurfaceStrength 惰性、Specular 0.62/0.80 不可见/触白，均不保留；未测候选仅记档：OilSpecBoost body 0.08→0.12、`-CBJQPilotSkinD` 预设级 A/B；若要真正调 SSS 需改 SP 资产或母材质 SubsurfaceColor 路径（资产/材质改动，需总控立项）。
- Blender 皮肤材质 v2（2026-12-31 完成，保留 Blender 候选，代码默认关闭 `skin_v2`）：8 类皮肤贴图 + `RANDOM_WALK_SKIN` 在 Blender 渲染里明显去掉塑料感（总控审图 PASS）；下一步「接回 UE 实景」——先查 UE `M_Char_Skin_CWeak` SSS 惰性根因/材质图（Round05 `SubsurfaceStrength` 0.01/1.00 无差异）与参数映射，再做 L_Main 运行时 A/B；眼睛/头发材质另立项；`girl001_body00_d` 同名冲突（pilot 命中 girl001_01 副本 vs UE 较亮版）是否修正待决策。
- 头发/眼睛后续（Round 04）：Roughness 方向已停；未测候选：Specular 0.6→0.4、BacklightStrength 0.06→0.15、Anisotropy 调整（需逐个单变量）；眼睛已是默认 V4 试点，若再测可试 ClearCoatRoughness/WetStrength，但需新增开关；`hair01_shadow` 槽对应部位待确认。
- 皮革 vs 织物后续（Round 03b）：0.38/0.20 两轮均未达可见区分，已停止；开关保留默认关闭。如未来再试可考虑 DetailRoughStrength/Specular 联动（需单独变量）并换角色复查。武器金属偏暗后续候选：降 roughness（0.55→?）或加反射捕获/金属贴图，需美术决定。
- 接触阴影后续候选（未排期）：opacity/尺寸/衰减多档、真实地面网格投影；半身机位脚底不在框内（接触感只由 full 判断）。
- 光照方向候选（未排期）：测试主光 4.4 / 顶部 1.5 / 曝光偏置 0.25 对高调白发高光与面部层次的影响（Derived：补光 ×0.5 不足以改善）。
- 睁眼诊断 clip 已可用：`-CBJQMainFaceClip=dlg_stand01`（默认关闭，不改默认表现）；后续若评估眼神/眼窝可直接复用。
- 若本轮保留 B：换不同发色/服装样本复查补光候选（本轮已保留 A，此项暂不适用）。
- 帧时测量（各轮均未测，待性能与增强步骤）。
- ROADMAP 候选：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 渲染提升 / 验收发布。
- FSR 退出期偶发 EXCEPTION_ACCESS_VIOLATION 0x3d8 排查（未排期）。
