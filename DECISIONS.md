# 重要技术结论（DECISIONS）

> 只记影响后续决策的结论，每条标证据等级（Verified / Derived / Assumed / Unknown）和日期。

## 2026-12-31

- 长期美术方向定为半写实二次元（Stylized Realism）；基础画面不依赖神经渲染（用户决定）。
- 工作规则升级：自主连续工作、证据分级、允许必要自查/回归、验收 PASS/FAIL/SKIP/BLOCKED 分开、视觉任务总控实际看图、上下文分层 AGENTS/CURRENT/BACKLOG/DECISIONS（用户决定）。
- L_Main 大厅正面补光组：MainFillCool loc(360,260,180) intensity 1.9、MainFillWarm loc(380,-320,160) intensity 1.5（Verified：`Pipeline/ue/build_main_level.py` 与 `Evidence/m6/mainmenu/level_build.json` 2026-12-30 23:22:29）。
- 大厅默认加载材质预设为 SkinC/weak（Verified：`Evidence/m6/mainmenu/raw/lobby_default.log` 中 `lobby_mat ... source=SkinC/weak`）。
- 首轮补光实验结果（Verified，2026-12-31，`docs/screens/lookdev/round01/report.md`）：正面补光组 MainFillCool 1.9→0.95、MainFillWarm 1.5→0.75 运行时生效（日志回读一致，A/B 差异为 A/A2 噪声 2.5～4.9 倍），但只让角色区域平均亮度下降 1.7%～2.7%（暗色胸甲 −7.8%），无可见层次改善 → **保留 A（基线）**，B 不保留。
- 大厅默认面部待机动画 `girl001_dlg_rest_idle01` 为闭眼（Verified）；睁眼复查改用 `girl001_dlg_stand01`（Verified，2026-12-31，`docs/screens/lookdev/round01/report.md` 补充节）：A/B/A2 三张 exit=0，A vs B MAE 1.8556、A vs A2 0.3644，补光 0.95/0.75 matched=2；眼窝/眼睑层次 B 无可见改善 → 补光线关闭，**保留 A（基线）**。
- 大厅运行时画质开关（默认关闭、不改资产）：`-CBJQMainShotNoUI`、`-CBJQMainCamPreset=full|half|face`、`-CBJQMainFillScale=<f>`、`-CBJQMainFreezePose=<t>`、`-CBJQCharacterFreezePose=<t>`（Verified，提交 `25e3c00`）；`-CBJQMainFaceClip=<suffix>`（Verified，2026-12-31 补光收尾，仅覆盖脸部动画，默认空行为不变）。
- 注：face 机位相机由 FaceMesh bounds 自动计算；本轮 round01 与睁眼补测的 face 日志一致（loc 173.200,91.093,153.337，center −0.025,120.888,153.337，FOV 35）——报告初版 face 行曾误抄为 173.114/90.592/154.305，已按实际日志更正（Verified）。
