# findings.md

## 已知现状
- `task-graph.json` 当前核心字段仍偏文本化：`phase`, `last_updated`, `context_hint`
- `hud.py` 已能显示 orphaned，但主要依赖 phase 文本与时间戳启发式
- `workflow_trace` 已有 `subagent-accept` 验收闸门，但尚未与 `task-graph` 形成统一任务状态
- 现有测试覆盖了 trace 基础能力、contract validator、HUD 的部分 stale 逻辑

## 本轮三项关键收口
1. **统一状态机**
   - 目标：引入结构化字段，如 `status / verify_status / delivery_status / blocked_reason / trace_file / task_id`
2. **绑定 task-graph 与 trace**
   - 目标：保证同一任务有稳定标识、可从 trace 推进 task-graph
3. **真实压测**
   - 目标：跑一轮可恢复任务，证明不是只靠静态规则与单测

## 设计原则
- 双写兼容：旧 `phase` 保留给人读，新增结构化字段给脚本读
- 单一标识：task graph 条目和 trace 至少共享 `task_id` / `trace_file`
- 证据先行：没有 trace 文件、verify 证据、task-graph 状态变化，不算完成
