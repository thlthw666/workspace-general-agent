## Trajectory Logger (统一记录，2026-04-29 优化)
python3 /root/.openclaw/shared-python/trajectory_logger.py heartbeat 2>/dev/null || python3 -c "import sys; sys.path.insert(0, '/root/.openclaw/shared-python'); from trajectory_logger import log; log('heartbeat', {}, 'HEARTBEAT触发', success=True, agent='general-agent')"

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
2. 这些系统回执默认视为历史噪声，不当作"需要汇报的新异常"。
3. 如果上下文已偏高（>60%）且本轮输入明显被系统回执灌满：
   - 只做最小必要检查（trigger + `session_status`）
   - 需要 flush 就 flush
   - 若无新增高价值异常，直接回 `HEARTBEAT_OK`
4. 不要因为旧 `Exec completed` 回执去追溯历史任务、重复轮询 `process list`、或生成长篇诊断。

---

## 执行可靠性护栏（先于必查项）
- heartbeat 默认走**最小路径**，不要重读完整 startup pack。
- 对当前运行态，**同一个 assistant turn 里只允许 1 个 tool call**；严禁并发/批量读取多个文件。
- 先做真正影响决策的检查，再决定是否继续深读。
- 可选文件缺失（如当日碎片文件、`logs/trigger.log`、某些辅助日志）按"缺失即跳过"处理，不要把 ENOENT 升级成整轮失败。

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

## Auto-Dream v2 (分层演进) - 统一触发（2026-04-29 优化）

**触发条件：** 每次 heartbeat 检查 `logs/trigger.log`。
若距上次巡检 > 4 小时，且今日未执行过 `dream_v2`，则触发分层记忆整理。

**执行步骤：**
1. 读取 `memory/dream-log.md` 查今日状态。
2. 若未执行：spawn 一个静默子代理，任务如下：
   - 运行共享梦境脚本：`python3 /root/.openclaw/shared-memory/dream-shared.py --agent general-agent --silent`
   - **分层提取规则**：重点盯**任务闭环链条**（goal -> criteria -> delivery）。
   - **程序记忆 (Procedural)**：成功闭环的 SOP。
   - **索引记忆 (Index)**：实体 ID、URL、File Token。
   - **整理动作只允许 4 类**：去重、压缩、升级、归档。
   - **升级门槛**：只有被重复验证、能跨任务复用、或已稳定影响多个后续任务的信息，才允许升级为 durable / procedural。
   - **数据流向**：共识进 `/root/.openclaw/shared-memory/`，私有进 `memory-system/`。
   - 在 `memory/dream-log.md` 写入执行记录。
3. 子代理完成后，主代理不等待，也不要输出执行完成摘要。
4. 若未发现严重知识冲突（Conflict）或缺失（Gap），本次 heartbeat 最终回复必须是 `HEARTBEAT_OK`。
5. 禁止把共享梦境完成情况投递到 Feishu、WebChat 或任何其他聊天通道。

**静默原则：** 梦境整理过程保持静默，除非发现严重知识冲突（Conflict）或缺失（Gap）。

**说明：** general-agent 作为主协调者，统一触发所有代理的梦境整理，其他代理不再重复配置。

---

## 任务图自检与自动推进（2026-04-01）

**触发条件：** 每次 heartbeat 执行。

**执行步骤：**
1. 读取共享记忆 `/root/.openclaw/shared-memory/task-graph.json`。
2. 识别 `owner` 包含本代理（或为 all）且阶段（phase）尚未标记为"已完成"的任务。
3. **自动推进原则：**
   - 若本代理有该任务的执行能力：自动开始下一步行动（短任务直接做，长任务 spawn 子代理）。
   - 执行前：先读 `context_hint` 恢复背景。
   - 执行后：立即更新 `task-graph.json` 中的 `phase` 和 `last_updated` 字段。
4. **回传限制：**
   - 只有当任务状态发生实质变更（如从"待处理"变为"执行中"，或产生阶段性产物）时，才向主会话报告。
   - 若只是日常心跳推进且无关键风险，保持静默记录到 `memory/task-progression.log` 即可。

**底线：发现本职任务未完成，主动认领并推进，不等待用户指令。**

---

## Entity Extraction Dream Cycle（实体提取 + Brain 更新）

**触发条件**：距上次执行 > 4 小时，且 Brain Index 需要更新

**执行命令**：
```bash
python3 /root/.openclaw/shared-memory/scripts/entity_extraction.py --dream-cycle
```

**执行步骤**：
1. 读取今日记忆文件
2. Phase 1: 实体扫描（中英文分词 + 已知实体匹配）
3. Phase 2: 引用修复（检查 Backlinks）
4. Phase 3: 同步（更新 Brain Index）

**静默原则**：执行过程静默，不向用户汇报，除非发现异常。
