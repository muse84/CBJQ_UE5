# 重要技术结论（DECISIONS）

> 只记影响后续决策的结论，每条标证据等级（Verified / Derived / Assumed / Unknown）和日期。

## 2026-12-31

- 长期美术方向定为半写实二次元（Stylized Realism）；基础画面不依赖神经渲染（用户决定）。
- 工作规则升级：自主连续工作、证据分级、允许必要自查/回归、验收 PASS/FAIL/SKIP/BLOCKED 分开、视觉任务总控实际看图、上下文分层 AGENTS/CURRENT/BACKLOG/DECISIONS（用户决定）。
- L_Main 大厅正面补光组：MainFillCool loc(360,260,180) intensity 1.9、MainFillWarm loc(380,-320,160) intensity 1.5（Verified：`Pipeline/ue/build_main_level.py` 与 `Evidence/m6/mainmenu/level_build.json` 2026-12-30 23:22:29）。
- 大厅默认加载材质预设为 SkinC/weak（Verified：`Evidence/m6/mainmenu/raw/lobby_default.log` 中 `lobby_mat ... source=SkinC/weak`）。
- 首轮补光实验结果与取舍：待本轮完成后补。
