# Swarm Coordination & Team Runtime Contract

当任务涉及 `SWARM` 或多个子代理并行时，必须遵守此契约。

## 1. Task Contract (分发协议)

Leader 分发给 Executor 的任务包必须包含以下字段，严禁发送模糊指令：

- **Goal**: 该子任务的具体目标。
- **Constraints**: 局部约束与红线。
- **Success Criteria**: 判定该子任务完成的客观标准。
- **Relevant Memory**: 提供且仅提供完成该任务所需的最小上下文（实体 ID, URL, 关键路径）。
- **Deliverable**: 要求的产物（代码、文件路径、JSON、报告摘要）。
- **Do Not Do**: 明确禁止的操作（避免重复劳动或冲突）。

## 2. Deliverable Contract (回传协议)

Executor 返回给 Leader 的结果必须结构化，包含：

- **Status**: `success` | `failed` | `blocked`。
- **Result**: 任务执行的核心产出。
- **Evidence**: 验证该结果的客观证据（链接、ID、文件路径、验证指令输出）。
- **Risks**: 暴露的新风险或遗留问题。
- **Next**: 对 Leader 的下一步建议（如有）。

Leader 在接受回传前，默认执行：

```bash
python3 scripts/workflow_trace.py subagent-accept \
  --trace-file <trace.json> \
  --report-json '{"status":"success","result":"...","evidence":"/path/or/url"}'
```

返回 `DENY` 即视为未完成，不得收口。

## 3. Team Runtime (执行环境)

- **Durable Runtime**: 所有子任务应在共享工作空间或可追踪的 Session 中执行。
- **Recovery Context**: 任务异常或重启时，子代理必须能从 `task-graph` 或 `checkpoint` 恢复。
- **Concurrency Control**: 涉及文件读写时，需显式声明写锁或分片。
