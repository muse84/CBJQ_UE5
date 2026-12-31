# LOOKDEV 原始证据（Evidence/quality，2026-12-31）

本目录为半写实 LOOKDEV 五步（Round 01–06，含补充轮 01-openeye / 02-recheck / 03b-020 / 04-020 / 05b / 05c）的原始证据，现已随仓库推送（`.gitignore` 对 `Evidence/quality/` 做了例外；`Evidence/` 其余内容仍不入 Git）。

每个 `2026-12-31-roundXX-*/` 目录包含：A/B/A2 原生 1920×1080 PNG 与日志、`shots_run.json`、`metrics.json`、`log_check.json`、`review_*.jpg`、`investigation.md`、`report.md` 等。压缩审图版与报告副本在 `docs/screens/lookdev/roundXX/`。

例外：`2026-12-31-round01/shots_run.json` 原始 76,013,021 B（`keyLines` 含超长日志行），未直接入库；仓库内为同内容 gzip 压缩 `shots_run.json.gz`（7,735,602 B），原始文件保留在本机。

- 生成时间：2026-12-31
- 分支：main
- 入口文档：仓库根 `CURRENT.md`、`DECISIONS.md`、`BACKLOG.md`；`docs/screens/README.md`
