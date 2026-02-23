tags: [memory, flush, operations, lifecycle:P0]
lifecycle: P0
# Flush History

| 时间 | 上下文占用 | 触发级别 | 原因 | 动作 |
|---|---:|---|---|---|
| 2026-02-21 15:12 +08 | 89% (177k/200k) | Emergency (>85%) | 心跳巡检发现上下文接近上限 | 立即写入会话关键决策、待办与风险摘要到 `memory/2026-02-21.md`；手动执行 `python3 scripts/trigger.py` |
| 2026-02-21 15:42 +08 | 89% (179k/200k) | Emergency (>85%) | 心跳巡检再次触发高占用 | 写入会话摘要与待办到 `memory/2026-02-21.md`，避免压缩丢失 |
| 2026-02-21 17:42 +08 | 71% (142k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入会话关键进展与风险摘要到 `memory/2026-02-21.md`；执行 `python3 scripts/trigger.py` 并确认日志 `status=ok` |
| 2026-02-21 17:57 +08 | 84% (168k/200k) | Active (>70%) | 心跳巡检发现上下文升至高位 | 写入技能优化与验证摘要到 `memory/2026-02-21.md`；执行 `scripts/trigger.py` 并确认 `status=ok` |
| 2026-02-21 18:06 +08 | 94% (189k/200k) | Emergency (>85%) | 心跳巡检触发应急阈值 | 完成全量检查并写入应急摘要，避免上下文压缩丢失 |
| 2026-02-21 22:04 +08 | 72% (145k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-21.md`；执行 `scripts/trigger.py` 并确认 `status=ok` |
| 2026-02-21 22:34 +08 | 74% (148k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-21.md`；执行 `scripts/trigger.py` 并确认 `status=ok` |
| 2026-02-21 23:34 +08 | 74% (149k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-21.md`；执行 `scripts/trigger.py` 并确认 `status=ok` |
| 2026-02-22 00:04 +08 | 75% (151k/200k) | Active (>70%) | 跨日心跳巡检触发主动 Flush 阈值 | 创建 `memory/2026-02-22.md` 并落盘首条巡检记录；执行 `scripts/trigger.py` |
| 2026-02-22 00:34 +08 | 77% (153k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` 并确认 `status=ok` |
| 2026-02-22 01:04 +08 | 77% (155k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` 并确认 `status=ok` |
| 2026-02-22 01:34 +08 | 78% (156k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` |
| 2026-02-22 02:04 +08 | 79% (159k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` |
| 2026-02-22 02:34 +08 | 80% (160k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` |
| 2026-02-22 03:04 +08 | 81% (162k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` |
| 2026-02-22 03:34 +08 | 82% (164k/200k) | Active (>70%) | 心跳巡检触发主动 Flush 阈值 | 写入本轮巡检与状态摘要到 `memory/2026-02-22.md`；执行 `scripts/trigger.py` |
| 2026-02-22 15:25 +08:00 | 93% (186k/200k) | Emergency (>85%) | 心跳巡检触发应急阈值 | 立即执行应急落盘：记录技能分析结论、飞书文档链接与待确认安装动作；手动执行 `python3 scripts/trigger.py`（输出 `trigger memory=today:2026-02-22.md`）恢复触发日志写入 |
