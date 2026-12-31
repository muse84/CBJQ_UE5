# 待办想法（BACKLOG）

> 后续想法先记这里，不占当前轮范围。

- 半写实后续顺序（docs/LOOKDEV.md）：空间与接触（Round 02 完成，保留 B 候选）→ 服装和装备（Round 03 武器金属保留 B 候选；Round 03b 皮革 0.38/0.20 均弱正向，方向已停止）→ 头发与眼睛（Round 04 头发 Roughness 0.52/0.20 均弱正向不可见，方向已停止）→ 皮肤（Round 05 SubsurfaceStrength 惰性已排除；Round 05b Specular 0.62 弱正向不可见，05c 测 0.80）→ 性能与增强。
- 皮肤后续（Round 05）：SubsurfaceStrength 在本母材质惰性（0.01↔1.00 无效果），不再调参；Specular 0.46→0.62 弱正向不可见（05b，5 ROI +0.25～+0.59/255），05c 测 0.80；未测候选：OilSpecBoost body 0.08→0.12、`-CBJQPilotSkinD` 预设初筛；若要真正调 SSS 需改 SP 资产或母材质 SubsurfaceColor 路径（资产/材质改动，需总控立项）。
- 头发/眼睛后续（Round 04）：Roughness 方向已停；未测候选：Specular 0.6→0.4、BacklightStrength 0.06→0.15、Anisotropy 调整（需逐个单变量）；眼睛已是默认 V4 试点，若再测可试 ClearCoatRoughness/WetStrength，但需新增开关；`hair01_shadow` 槽对应部位待确认。
- 皮革 vs 织物后续（Round 03b）：0.38/0.20 两轮均未达可见区分，已停止；开关保留默认关闭。如未来再试可考虑 DetailRoughStrength/Specular 联动（需单独变量）并换角色复查。武器金属偏暗后续候选：降 roughness（0.55→?）或加反射捕获/金属贴图，需美术决定。
- 接触阴影后续候选（未排期）：opacity/尺寸/衰减多档、真实地面网格投影；半身机位脚底不在框内（接触感只由 full 判断）。
- 光照方向候选（未排期）：测试主光 4.4 / 顶部 1.5 / 曝光偏置 0.25 对高调白发高光与面部层次的影响（Derived：补光 ×0.5 不足以改善）。
- 睁眼诊断 clip 已可用：`-CBJQMainFaceClip=dlg_stand01`（默认关闭，不改默认表现）；后续若评估眼神/眼窝可直接复用。
- 若本轮保留 B：换不同发色/服装样本复查补光候选（本轮已保留 A，此项暂不适用）。
- 帧时测量（各轮均未测，待性能与增强步骤）。
- ROADMAP 候选：登录页收尾 / 主界面继续还原 / UI 缺口 / 时装技能动作 / house 场景 / 渲染提升 / 验收发布。
- FSR 退出期偶发 EXCEPTION_ACCESS_VIOLATION 0x3d8 排查（未排期）。
