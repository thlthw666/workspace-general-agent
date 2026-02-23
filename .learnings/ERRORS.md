# Errors Log

Command failures, exceptions, and unexpected behaviors.

---

## 2026-02-23 - `openclaw cron edit` 不支持 `--json`
- **场景**：修复 cron 投递配置时，尝试用 `openclaw cron edit ... --json` 获取结构化输出。
- **报错**：`error: unknown option '--json'`
- **结论**：`cron edit` 子命令不支持 `--json`；仅 `cron list` 支持。
- **后续做法**：编辑后直接读取命令返回 JSON，并用 `cron list --all --json` 二次核验。

## 2026-02-23 - `edit` 非唯一匹配再次触发（recurrence=2）
- **场景**：向 `memory/2026-02-23.md` 写入 Heartbeat 日志时，用了通用尾句作为 `oldText`。
- **报错**：`Found 8 occurrences ... text must be unique`。
- **根因**：`edit` 工具要求精确且唯一匹配；重复段落会触发歧义。
- **修复**：改用 `cat >>` 追加，或先读文件后使用“带标题锚点”的唯一片段替换。
- **规范**：对日记类重复模板文件，默认优先追加，不做模糊 replace。

## 2026-02-23 - `feishu_drive create_folder` 在根目录返回 400
- **场景**：执行“写入飞书 open 文件夹”时，尝试 `feishu_drive {action:create_folder,name:open}`。
- **报错**：`Request failed with status code 400`。
- **根因**：机器人上下文下通常无可写根目录；创建文件夹需要已共享的父目录 `folder_token`。
- **修复**：先让用户提供/共享目标父文件夹，再用 `create_folder` 或 `move` 定位到该目录。
- **规范**：涉及飞书文件夹落盘时，先确认目标 `folder_token`，避免默认写根目录。
