# Progress

## 2026-03-15 Heartbeat / Cron / 汇总节奏整体整合
- 用户已确认：趋势心跳投递主体仍为 `trend-agent`。
- 用户新增明确需求：每天 **07:00** 给石头哥一份“整体任务完成情况汇总”，不要继续白天零碎重复投递。
- 用户已授权：按建议继续优化时间与节奏，并进入长任务模式。
- 已将本轮长任务重新收口为：
  1. trend 投递链路修正
  2. watchdog 轻量化
  3. general-agent 夜间任务错峰
  4. 新增 07:00 汇总任务
  5. tech-explorer 过期保活清理
- 已重写计划文件，并完成实际配置修改。
- 已完成的 cron 调整：
  - `trend-heartbeat-4h`：修正投递对象到石头哥当前 DM，显式 timeout=900
  - `trend-heartbeat-watchdog`：改到 `45 8,13,20 * * *`，timeout=540，delivery=none，prompt 收窄为最小补写
  - `shared-soul-daily-guard-alert`：改到 `08:50`，timeout=300，delivery=none
  - `skill-graph-daily-audit`：改为静默 delivery
  - `SEM-每日高价值经验写回`：改到 `20:30`
  - `memory-evolution-autopilot`：改到 `21:00`
  - `每日夜间汇总报告`：改到 `21:20`，并更新 message 以避免和 07:00 汇总重复
  - `SEM-每周深度对齐与缝合`：改到周日 `22:00`
  - 新增 `每日早间任务完成情况汇总（07:00）-v1`
- 已完成的 heartbeat 文件调整：
  - `workspace-general-agent/HEARTBEAT.md` 改为轻量巡检版
  - `workspace-trend-agent/HEARTBEAT.md` 增加“watchdog 静默补写”说明
  - `workspace-tech-explorer-agent/HEARTBEAT.md` 清空过期保活职责
- 已完成一轮只读回归验证：`openclaw cron list --json` 与相关 HEARTBEAT 文件内容已核对通过。
- 当前残留：需要等待下一轮真实运行（07:00 / 08:00 / 13:45）验证运行态是否稳定恢复。

## 2026-04-07 记忆驱动工作流分阶段改造
- 初始化 planning-with-files 三件套
- 盘点 AGENTS.md / HEARTBEAT.md / memory-system 相关规则文件
- 已完成 P0：在 AGENTS.md 固化 DEC / FACT / RISK / NEXT checkpoint 规则
- 已完成 P1：在 AGENTS.md + Evolution-Rules.md 固化 Recall 触发条件与最小输出格式
- 已完成 P2：在 AGENTS.md + Evolution-Rules.md 固化 Daily / Durable / Procedural / Index 分层写回
- 已完成 P3：在 HEARTBEAT.md + Evolution-Rules.md 固化 Dream / consolidation 的四类整理动作与升级门槛
- 已完成 P4：在 AGENTS.md + Procedural.md 收口全链路 `Task Intake → Recall → Plan → Execute → Checkpoint → Verify → Writeback → Dream`
- 待完成：git commit + 用户汇报

## DEC
- 用户明确要求：按 1/2/3 继续推进（半自动钩子 → 写回模板 → dream_v2 约束）。
## FACT
- P0→P4 规则层已落地，当前进入半自动与模板层。
## RISK
- 若直接改脚本而不看现状，容易和已有 dream_v2 / memory 体系打架。
## NEXT
- 先读现有 scripts 与相关文件，再做最小侵入改造。
- 已继续完成 1）半自动钩子：新增 `scripts/memory_workflow_hook.py`
- 已继续完成 2）模板化写回：新增 `memory-system/templates/` 模板集
- 已继续完成 3）dream_v2 输出约束：重写 `scripts/dream_v2.py`，默认产出 contract JSON，`--apply-local` 才落本地文件
- 已验证：Recall hook、Daily writeback 模板、dream_v2 contract 输出均可用
- 已继续完成自动触发层：新增 Task Intake 自动判定入口
- 已继续完成 validator 升级：长任务会强制检查 recall / checkpoint / verify / writeback_layers
- 已验证：intake 模板输出正确，workflow_validator 对示例 trace 返回 PASS + warning
- 已继续完成长任务起手式：starter 可直接生成 intake + recall skeleton + plan skeleton
- 已继续完成 trace 自动累计层：新增 `scripts/workflow_trace.py`
- 已验证：workflow trace 从 start 到 validate 全链路可跑通，结果 PASS（含 checkpoint 数量 warning）


<!-- WORKFLOW_PROGRESS_START -->
## 最新 Checkpoint
- DEC: 新增 sync-plan 与 checkpoint-hint 功能
- FACT: trace 可回写 planning 文件
- RISK: 尚未接入全局执行器
- NEXT: 做 validator 与 planning 联动验收

## Trace Status
- trace_file: /root/.openclaw/workspace-general-agent/tasks/workflow-traces/继续推进记忆驱动工作流-接下来做-planning-联动和-checkpoint-提醒-01.json
- tool_calls: 4
- checkpoint_reminder: {"should_remind": false, "reason": "fresh_enough", "tool_calls_since_last_checkpoint": 0, "threshold": 3}
<!-- WORKFLOW_PROGRESS_END -->
- 已继续完成 planning 联动：`workflow_trace.py sync-plan` 可回写 task_plan/progress 标记块
- 已继续完成 checkpoint 自动提醒：`workflow_trace.py checkpoint-hint` 会按 tool call 阈值判断是否该补 checkpoint
- 已按 TDD 补测试并通过：`python3 -m unittest tests/test_workflow_trace_features.py`
