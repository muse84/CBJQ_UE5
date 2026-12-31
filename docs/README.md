# docs 资料索引（给外部协作者 / AI）

| 文件 | 内容 |
|---|---|
| `MASTER_PLAN_PART1.md` | 原始 Master Plan 第 1–474 行（目标、架构决策、附录 A–K） |
| `MASTER_PLAN_APPENDIX_L-AE.md` | Master Plan 附录 L–AE（2026-12-28 → 2026-12-31 全部里程碑） |
| `opencode/AGENTS.md` | 全局规则修订建议，未自动同步到用户配置。项目规则见 [AGENTS.md](../AGENTS.md)，画质实验见 [QUALITY.md](QUALITY.md) |
| `opencode/opencode.json` | OpenCode 配置（模型、插件、MCP；已扫描脱敏，无密钥） |
| `opencode/dcp.jsonc` | DCP 插件配置（仅 schema 引用） |
| `sessions/worker_main_skills_login_mainmenu.md` | 主力 worker 会话完整导出（1099 条消息 / 1521 次工具调用：技能动画 → 登录 → 主界面迭代） |
| `sessions/controller_session.md` | 总控会话导出（435 条消息 / 337 次工具调用：任务派发与审图） |
| `stats/model_usage_stats.md` | 模型调用成本与耗时统计（token、耗时、按日期/会话） |
| `stats/sessions.csv` | 118 个会话逐条数字（id/标题/时间/消息数/token/时长） |
| `LOCAL_HARDWARE.md` | 开发机硬件配置（CPU/GPU/内存/磁盘/OS、实测渲染耗时） |
| `screens/` | 关键截图与对比板（11 张压缩 JPG） |

说明：
- 会话导出中 tool 入参截断至 700 字符、结果截断至 400 字符；不包含 reasoning 文本与系统提示；所有 token/密钥模式已脱敏（`ghp_<REDACTED>` 等）。
- `service.json`（本机服务密码）、`opencode.json.bak*`、账号/凭据数据表未导出。
- 另一台电脑（运行外部 AI 的机器）硬件配置不在本机，需由那台机器自行提供。
