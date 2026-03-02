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

## 2026-02-27 - `rg` 命令不可用（环境缺失）
- **场景**：执行当日会话检索时尝试使用 `rg -n "2026-02-27"`。
- **报错**：`/usr/bin/bash: rg: command not found`。
- **根因**：运行环境未安装 ripgrep。
- **修复**：改用 `grep -RIn` 完成全局检索。
- **规范**：检索任务默认先检查 `rg` 可用性；不可用时直接 fallback 到 `grep -RIn`，避免中断。

## 2026-02-27 - `memory_search` 在当前上下文返回 provider=none
- **场景**：生成每日复盘前执行 mandatory recall（memory_search）。
- **现象**：返回空结果，`provider: none`（fts-only）。
- **根因**：当前会话上下文未启用可用的语义记忆检索后端。
- **修复**：改走本地文件回溯链路（daily memory + working-buffer + logs + tasks + sessions_list/history）。
- **规范**：当 memory_search 不可用时，报告中显式声明覆盖范围与可见性边界，避免“全量已覆盖”的误判。

- [2026-03-01 22:26 +0800] Bash heredoc 未加单引号导致反引号命令替换：在向 daily memory 追加含 `` `--engine grok` `` 文本时触发 `--engine: command not found`。
  - 处理：改用 `<<'EOF'`（强引用）并修正已写入行。
  - 预防：后续凡包含反引号/美元符的多行文本追加，默认使用强引用 heredoc。

- 2026-03-02 | skill-graph-validator 引用误判 | `grep -oP references/...` 会把 markdown 链接 `[x](references/a.md)` 误抓成 `references/a.md](references/a.md`，导致假阳性“文件不存在”。修复方式：在 SKILL.md 中改用反引号路径 `references/a.md` 或调整 validator 正则。
