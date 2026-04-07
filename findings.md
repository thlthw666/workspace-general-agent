# Findings

## 当前任务：Heartbeat / Cron / 汇总节奏整体整合（2026-03-15）

### 用户最新拍板
- 趋势心跳的投递仍由 **trend-agent** 负责
- 其他定时与 heartbeat 调整，按已讨论方案推进
- 新增一个每天 **07:00** 的“整体任务完成情况汇总”
- 明确要求：**不要零碎重复投递**，改为更集中、更稳定的节奏
- 已明确进入**长任务模式**

### 已确认事实
- `trend-heartbeat-4h` 最近两次失败，核心不是内容没生成，而是 `deliveryStatus=not-delivered`，错误为 `⚠️ Message failed`
- 其 cron delivery 当前写的是：`to = user:ou_246749a8a8a07f567a0548598f8f24b1`
- 当前与我对话的石头哥是：`ou_272fe1aafc03cddaefb8a3706c67bd71`
- 这说明：trend 主任务当前很可能仍在往旧/错对象投递，属于**投递层配置错误**
- `trend-heartbeat-watchdog` 最近一轮失败为 `cron: job execution timed out`，超时 420 秒；上一轮成功只用了约 95 秒，说明 watchdog scope 漂移，不是任务天然很重
- `general-agent` 现有维护型 cron 基本正常，主要需要做的是**时间错峰**，而不是功能性大修
- `tech-explorer-agent/HEARTBEAT.md` 中仍残留 `kimi-proxy keepalive`，与当前已停用 Kimi 保活链路不一致，应视为过期逻辑

### 当前整合方向（已定）
#### 分层
1. **systemd**：只管底盘活性与基础设施
2. **cron**：只管定时产出 / 巡检 / 汇总
3. **HEARTBEAT**：只管巡检说明书与轻量检查，不再承载 infra 保活

#### 推送节奏
- 把“零碎通知”收口为“关键结果 + 每天早晨 07:00 总汇总”
- 趋势类仍保留独立主任务，但整体完成状态由 07:00 汇总做总入口
- 白天尽量减少非必要重复投递

### 候选时间表（待实施）
- 07:00：新增“整体任务完成情况汇总”
- 08:00：trend full
- 08:45：trend watchdog
- 08:50：shared-soul guard（后移）
- 13:00：trend incremental
- 13:45：trend watchdog
- 20:00：trend incremental
- 20:30：SEM 每日写回
- 20:45：trend watchdog
- 21:00：memory evolution
- 21:20：夜间汇总
- 22:00：每周深度对齐（仅周日）

### 关键判断
- 当前最值钱的一刀不是“大删任务”，而是：
  1. 修正 trend 主任务 delivery 对象
  2. 把 watchdog 严格瘦身
  3. 加一个 07:00 面向用户的总汇总入口
  4. 清除 tech-explorer 里的过期保活逻辑

### 已实施结果
- `trend-heartbeat-4h` 已改为投递到石头哥当前主 DM：`user:ou_272fe1aafc03cddaefb8a3706c67bd71`
- `trend-heartbeat-4h` 已显式加 `timeoutSeconds=900`
- `trend-heartbeat-watchdog` 已改为 `45 8,13,20 * * *`，`timeoutSeconds=540`，且继续保持静默 delivery
- 新增 `每日早间任务完成情况汇总（07:00）-v1`，归属 `general-agent`，面向石头哥当前 DM 投递
- `skill-graph-daily-audit` 与 `shared-soul-daily-guard-alert` 已转为静默 delivery
- 夜间任务已错峰：`20:30 / 21:00 / 21:20 / 22:00(周日)`
- `workspace-general-agent/HEARTBEAT.md` 已瘦身为轻量巡检
- `workspace-tech-explorer-agent/HEARTBEAT.md` 已移除 kimi-proxy / SearXNG / Chrome CDP keepalive
- 运行态验证已确认：新的 schedule / delivery / timeout 已写入 cron 配置

---

## 当前任务：记忆驱动工作流分阶段改造（2026-04-07）

### 初始发现
- 当前工作区已经有较强的记忆体系与 heartbeat 机制，但“Recall / Checkpoint / Writeback / Dream”还未被统一收束成一套主流程。
- AGENTS.md 是最适合落总规范的入口。
- HEARTBEAT.md 适合承接 Dream / consolidation 与轻量巡检，不适合承载过多主流程细节。
- 需要避免把所有规则都塞进 MEMORY.md；MEMORY 更适合存长期事实，而不是操作规范全文。

### 本轮落地结果
- 已在 `AGENTS.md` 新增“记忆驱动工作流（P0 → P4）”总规范，明确 Recall / Checkpoint / Verify / Writeback / Dream 的执行顺序与触发口径。
- 已在 `memory-system/Evolution-Rules.md` 固化 5 条新规则：Recall、Checkpoint、Writeback、Dream Consolidation、Verify before Closeout。
- 已在 `memory-system/Procedural.md` 新增本地 procedural recipe，把整套流程变成可执行步骤。
- 已在 `HEARTBEAT.md` 收口 dream 升级规则：只允许去重、压缩、升级、归档，并设置升级门槛。

### 第二轮推进结果（1 / 2 / 3）
- 已新增 `scripts/memory_workflow_hook.py`，把 Recall / Checkpoint / Writeback 做成可调用的半自动 CLI。
- 已新增 `memory-system/templates/` 模板集：Recall、Checkpoint、Daily / Durable / Procedural / Index Writeback、Dream Contract。
- 已重写 `scripts/dream_v2.py`：输出受 `dream-extraction-contract.json` 约束，默认只产 JSON；仅在 `--apply-local` 时写本地 Procedural / Index。
- 已完成最小验证：Recall / Writeback 模板正常输出，dream_v2 能返回 `allowed_actions + summary + local/shared` 结构。

### 第三轮推进结果（自动触发层）
- 已为 `scripts/memory_workflow_hook.py` 新增 `intake` 子命令，可在开工前自动判断：长/短任务、内/外部、风险级别、是否续接、是否应触发 Recall / Checkpoint / Verify / Writeback。
- 已新增 `memory-system/templates/task-intake-template.md`，把 intake 输出固定成可读模板。
- 已新增 `memory-system/templates/workflow-trace-example.json`，作为 validator 的 trace 样板。
- 已重写 `scripts/workflow_validator.py`：长任务现在会检查 recall、checkpoint、verify、writeback_layers，而不再只看 goal/success_criteria/metrics。
- 已完成最小验证：intake 能正确识别 continuation / external / high-risk；validator 能通过示例 trace，并在 checkpoint 数不足时给 warning。

### 第四轮推进结果（长任务起手式 + trace 自动累计层）
- 已为 `memory_workflow_hook.py` 新增 `plan` 与 `starter` 子命令：长任务现在可以一键产出 intake + recall skeleton + plan skeleton。
- 已新增 `memory-system/templates/plan-template.md`，补齐 goal / success / failure 的统一模板。
- 已新增 `scripts/workflow_trace.py`：支持 `start / recall / checkpoint / verify / writeback / show / validate`，trace 默认写入 `tasks/workflow-traces/`。
- 已完成端到端验证：starter 输出正常；trace 文件可创建、追加 recall/checkpoint/verify/writeback，并最终 validate PASS。

### 第五轮推进结果（planning 联动 + checkpoint 自动提醒）
- 已为 `workflow_trace.py` 新增 `sync-plan`：可把 trace 摘要回写到 `task_plan.md` / `progress.md` 的标记块。
- 已为 `workflow_trace.py` 新增 `checkpoint-hint`：根据 `tool_calls_at_checkpoint` 与当前累计 tool_calls 判断是否该提醒补 checkpoint。
- 已为 `memory_workflow_hook.py` 新增 `plan` 与 `starter`，长任务起手现在可直接产出 intake + recall skeleton + plan skeleton。
- 已补单测 `tests/test_workflow_trace_features.py`，覆盖 `sync_plan_files` 与 `should_trigger_checkpoint_reminder`。
- 已实测：starter 正常；trace 可 sync-plan；checkpoint-hint 在最新 checkpoint 后返回 `fresh_enough`。
