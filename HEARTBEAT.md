# HEARTBEAT.md - 主代理轻量巡检

> 目标：heartbeat 只做轻量健康检查与上下文管理。
> 其他维护工作（memory / shared-soul / skill-graph / night report / SEM）默认交给 cron。
> 如无需处理，回复 `HEARTBEAT_OK`。

---

## 0. 噪声隔离（优先于所有检查）

如果本轮 heartbeat 输入里夹带大量以下内容：
- `System: Exec completed ...`
- `System: Exec failed ...`
- 大段旧日志、旧回执、旧卡片更新
- `Session was just compacted ...`

按 **噪声** 处理，不要复述、不做长分析、不把这些原文再总结回用户。

处理原则：
1. 先判断是否存在新的明确人工任务；没有就继续做本文件里的轻量巡检。
2. 这些系统回执默认视为历史噪声，不当作“需要汇报的新异常”。
3. 如果上下文已偏高（>60%）且本轮输入明显被系统回执灌满：
   - 只做最小必要检查（trigger + `session_status`）
   - 需要 flush 就 flush
   - 若无新增高价值异常，直接回 `HEARTBEAT_OK`
4. 不要因为旧 `Exec completed` 回执去追溯历史任务、重复轮询 `process list`、或生成长篇诊断。

---

## 必查项（每次 Heartbeat）

### 0.5 当日 memory 碎片收拢（轻量）
- 先检查 `memory/` 下是否存在当日碎片文件：`YYYY-MM-DD-HHMM.md`
- 若存在：将其内容**追加合并**到同日 canonical 文件 `YYYY-MM-DD.md`，然后删除碎片文件
- 只处理**当天**碎片；不要做跨天大清理，不要顺手改历史文件
- 目的：避免 heartbeat / compaction / 系统回执把临时 session dump 长时间留成独立碎片，继续污染后续上下文与索引

### 1. trigger 主链路
- 检查 `openclaw-trigger.timer` 是否 active/waiting
- 检查 `logs/trigger.log` 最新时间戳是否延迟 > 35 分钟
- 检查最近 `watchdog=` 状态：理想值为 `ok` 或 `healthy`
- 若 timer 异常或 trigger 明显滞后，再修复；否则不做多余动作

### 2. 上下文管理
- 运行 `session_status`
- 使用率 > 70%：执行主动 Flush，并写入 `memory/flush-history.md`
- 使用率 <= 70%：无需 Flush

### 3. 仅关注高价值异常
只在以下情况对外汇报：
- `trend-heartbeat-4h` 持续 error
- `trend-heartbeat-watchdog` 持续 error
- trigger/watchdog 主链路异常
- 磁盘空间进入危险区（明显超过 80% 且继续恶化）
- 影响用户可见交付的故障

---

## 说明
- `MEMORY.md` 检查、memory maintenance、shared-soul、skill-graph、夜报、SEM 等任务，默认由 cron 负责，不在 heartbeat 里重复全量巡检。
- heartbeat 不是万能维护器；默认少打扰、少重复，只报真正需要注意的事。

---

## 4. Auto-Dream（用户不活跃时后台整理记忆）

**触发条件：** 每次 heartbeat 检查 `logs/trigger.log` 最新时间戳。
若距当前时间 > 4 小时（用户不活跃），且 `memory/dream-log.md` 中今日尚未执行过 dream，则触发一次后台 memory 整理。

**执行步骤：**
1. 读取 `memory/dream-log.md`，检查今日是否已 dream（避免重复触发）
2. 若未触发：spawn 一个静默子代理，任务如下：
   - 读取最近 7 天 `memory/YYYY-MM-DD.md`
   - 识别重复、冗余、过时内容
   - 将高价值条目提炼并追加到 `MEMORY.md`（已有内容不删除）
   - 在 `memory/dream-log.md` 写入本次执行记录
   - 静默完成，不向用户推送通知
3. 子代理完成后，主代理不等待，继续正常 heartbeat 流程

**防重复规则：**
- `memory/dream-log.md` 格式：`YYYY-MM-DD HH:MM | workspace=XXX | status=done`
- 同一工作区同一天只执行一次
- 若子代理失败，记录 `status=failed`，下次 heartbeat 可重试（当天仅重试一次）

**静默原则：** dream 过程不打扰用户，不发飞书消息，不在主会话输出日志。
\n---\n\n## 5. 任务图自检与自动推进（2026-04-01）\n\n**触发条件：** 每次 heartbeat 执行。\n\n**执行步骤：**\n1. 读取共享记忆 `/root/.openclaw/shared-memory/task-graph.json`。\n2. 识别 `owner` 包含本代理（或为 all）且阶段（phase）尚未标记为“已完成”的任务。\n3. **自动推进原则：**\n   - 若本代理有该任务的执行能力：自动开始下一步行动（短任务直接做，长任务 spawn 子代理）。\n   - 执行前：先读 `context_hint` 恢复背景。\n   - 执行后：立即更新 `task-graph.json` 中的 `phase` 和 `last_updated` 字段。\n4. **回传限制：**\n   - 只有当任务状态发生实质变更（如从“待处理”变为“执行中”，或产生阶段性产物）时，才向主会话报告。\n   - 若只是日常心跳推进且无关键风险，保持静默记录到 `memory/task-progression.log` 即可。\n\n**底线：发现本职任务未完成，主动认领并推进，不等待用户指令。**