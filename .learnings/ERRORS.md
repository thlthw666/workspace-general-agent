# Errors Log

Command failures, exceptions, and unexpected behaviors.

---

## 2026-02-23 - `openclaw cron edit` 不支持 `--json`
- **场景**：修复 cron 投递配置时，尝试用 `openclaw cron edit ... --json` 获取结构化输出。
- **报错**：`error: unknown option '--json'`
- **结论**：`cron edit` 子命令不支持 `--json`；仅 `cron list` 支持。
- **后续做法**：编辑后直接读取命令返回 JSON，并用 `cron list --all --json` 二次核验。
