# Local Procedural Memory (general-agent)
_How-to patterns specific to the Coordinator agent._

## P-LOCAL-2026-04-01-01 Task Graph Auto-Check
- **Trigger**: Every heartbeat.
- **Recipe**:
  1. Read `task-graph.json`.
  2. Filter `owner=all` | `owner=general-agent`.
  3. Start execution if phase is not "Done".
  4. Silent logging.
  5. UI report ONLY on state change.

## P-LOCAL-2026-04-02-02 Auto-Dream Manual Distillation
- **Trigger**: `dream_v2.py` runs but only完成日志命中/占位输出，尚未自动写入结构化记忆。
- **Goal**: 仍然完成一次有效的梦境蒸馏闭环。
- **Criteria**:
  1. 先读当日/前一日 daily notes 与 `task-graph.json`；
  2. 只抽取有明确 `goal -> criteria -> delivery` 证据的闭环；
  3. 共享 SOP 写入 `/root/.openclaw/shared-memory/Procedural.md`；
  4. 本地实体 ID / 产物索引写入 `memory-system/Index.md`；
  5. `memory/dream-log.md` 追加本次执行结果。
- **Recipe**:
  1. 运行 `python3 scripts/dream_v2.py` 确认日志命中；
  2. 从 daily notes 里挑出已完成且可验证的任务链；
  3. 把可复用流程沉淀为 shared procedural；
  4. 把本工作区专属 ID、记录号、event_id 记到 local index；
  5. 以 `done/partial + 原因` 形式收尾写入 dream-log。

## P-LOCAL-2026-04-04-01 Skill Graph Warning Audit Recall
- **Trigger**: 当日 daily note 是 skill-graph 体检摘要，且 remediation board / sync log 已落地。
- **Goal**: 用最少读取成本恢复“warning-only 审计闭环”的本地执行上下文，方便后续代理继续整改。
- **Criteria**:
  1. daily note、board、sync log 三处计数一致（本轮为 warning 10 / critical 0 / 同步新增 1 更新 9）；
  2. 只记录 `goal -> criteria -> delivery` 闭环，不展开每张工单细节；
  3. 本地索引至少保留 report / board / ticket store / sync log 四个入口；
  4. 若无 critical，不升级为外部告警，只做静默留痕。
- **Recipe**:
  1. 先读 `memory/2026-04-04.md` 锁定当日摘要；
  2. 再读 `tasks/skill-graph-remediation-board.md` 与 `logs/skill-graph-remediation.log` 核对同步结果；
  3. 把当日报告路径和新增 offender 写入 `memory-system/Index.md`；
  4. 如需跨代理复用，只同步去敏后的共识路径与结论到 `/root/.openclaw/shared-memory/`；
  5. 最后在 `memory/dream-log.md` 记明本轮为 placeholder script + manual extraction。

## P-LOCAL-2026-04-07-01 Skill Graph Critical Audit Recall
- **Trigger**: 当日 daily note 仅保留体检摘要，但需要从 general-agent 工作区恢复 `audit -> board -> history` 的闭环证据。
- **Goal**: 用最少读取成本恢复 2026-04-07 这轮 critical audit sync 的执行上下文。
- **Criteria**:
  1. `memory/2026-04-07.md`、`tasks/skill-graph-remediation-board.md`、`logs/skill-graph-remediation-history.jsonl` 三处一致指向同一 report；
  2. 能区分“同步闭环已完成”和“critical 问题仍待整改”；
  3. 本地索引至少保留 report / board / ticket store / history 四个入口；
  4. 若只是梦境回收，不额外触发对外告警。
- **Recipe**:
  1. 先读 `memory/2026-04-07.md` 锁定 summary；
  2. 再核对 board 中 latest report、sync counts 与 critical offenders；
  3. 需要精确溯源时再看 `logs/skill-graph-remediation-history.jsonl` 最后一条；
  4. 产物入口写入 `memory-system/Index.md`，通用闭环写入 shared memory；
  5. `memory/dream-log.md` 只记录本轮 extraction 状态，不展开整改细节。

## P-LOCAL-2026-04-07-02 Memory-Driven Workflow Loop
- **Trigger**: 任一非瞬时任务、续接任务、长任务，或涉及历史项目 / 长期交付物的任务。
- **Goal**: 让任务在执行链路里显式经过 Recall → Checkpoint → Verify → Writeback，而不是只留下对话噪声。
- **Criteria**:
  1. 开工前完成最小 Recall（`KNOWN / RULES / ENTITIES / GAPS`）；
  2. 执行中至少产出一次 `DEC / FACT / RISK / NEXT` checkpoint；
  3. 完成前有明确 Verify 证据；
  4. 收尾时至少判断一次信息应写入 `Daily / Durable / Procedural / Index` 哪一层；
  5. 长任务在 idle / heartbeat 后续可被 dream consolidation 继续收口。
- **Recipe**:
  1. Task Intake：先判短/长、内/外、高/低风险、新/续接；
  2. Recall：按 `MEMORY.md -> 当天/昨日 memory -> 相关项目文件 -> 必要时 shared-memory` 的顺序最小召回；
  3. Plan：先写 `goal / success_criteria / failure_conditions`；
  4. Execute：每到阶段边界、失败分叉或 3~5 次工具调用后，立刻压成 `DEC / FACT / RISK / NEXT`；
  5. Verify：没有真链接、真文件、真状态、真记录号等证据时，不宣称完成；
  6. Writeback：按分层规则落到 daily / durable / procedural / index；
  7. Dream：空闲时只做去重、压缩、升级、归档，不重复堆日志。

## P-LOCAL-2026-04-07-03 Memory Hook CLI
- **Trigger**: 需要半自动 Recall / Checkpoint / Writeback 提示时。
- **Goal**: 用一个轻量 CLI 把记忆驱动工作流从“靠自觉”推进到“有模板可调”。
- **Criteria**:
  1. Recall 能快速生成 `KNOWN / RULES / ENTITIES / GAPS` 骨架；
  2. Checkpoint 能快速生成 `DEC / FACT / RISK / NEXT` 四行块；
  3. Writeback 能按 `daily / durable / procedural / index` 输出模板；
  4. 模板文件集中放在 `memory-system/templates/`，便于后续继续演进。
- **Recipe**:
  1. Recall：`python3 scripts/memory_workflow_hook.py recall --task "<任务>"`
  2. Checkpoint：`python3 scripts/memory_workflow_hook.py checkpoint --goal "<目标>" --decision "<DEC>" --fact "<FACT>" --risk "<RISK>" --next "<NEXT>"`
  3. Writeback：`python3 scripts/memory_workflow_hook.py writeback --kind daily|durable|procedural|index --task "<任务>"`
  4. 需要程序读取时加 `--json`。

## P-LOCAL-2026-04-07-04 Dream v2 Constrained Contract
- **Trigger**: 运行 `scripts/dream_v2.py` 做本地梦境整理时。
- **Goal**: 保证 dream 输出只做“去重 / 压缩 / 升级 / 归档”，并显式经过 promotion gate。
- **Criteria**:
  1. dream 输出必须符合 `memory-system/templates/dream-extraction-contract.json`；
  2. 结果至少区分 `shared/local` × `procedural/index`；
  3. 未达门槛的信息进 `discarded`，不硬升 durable / procedural；
  4. 只有 `--apply-local` 时才写本地 Procedural / Index。
- **Recipe**:
  1. 只读预览：`python3 scripts/dream_v2.py --stdout-json`
  2. 落 JSON：`python3 scripts/dream_v2.py --json-out /tmp/dream.json`
  3. 本地应用：`python3 scripts/dream_v2.py --apply-local --json-out /tmp/dream.json`

## P-LOCAL-2026-04-07-05 Task Intake Auto-Trigger
- **Trigger**: 任务刚进入、还未正式开工时。
- **Goal**: 统一判断该任务是否属于长任务 / 续接任务 / 高风险任务，以及是否应自动触发 Recall / Checkpoint / Verify / Writeback。
- **Criteria**:
  1. 输出至少包含 `task_type / interaction_scope / risk_level / task_state`；
  2. 明确判断 `needs_recall / needs_checkpoint / recommend_verify / suggested_writeback`；
  3. 可作为长任务默认入口，不再靠临场拍脑袋；
  4. 结果既能给人看，也能给程序读。
- **Recipe**:
  1. 普通模式：`python3 scripts/memory_workflow_hook.py intake --task "<任务>"`
  2. 带估算：`python3 scripts/memory_workflow_hook.py intake --task "<任务>" --estimated-tool-calls 8 --estimated-minutes 20`
  3. 程序读取：加 `--json`
  4. 输出为 long / continuation / high risk 时，立刻接 Recall / Plan / Checkpoint 链。

## P-LOCAL-2026-04-07-06 Workflow Trace Validation
- **Trigger**: 复杂任务准备宣称完成、或需要检查这条链有没有按规则执行时。
- **Goal**: 用 validator 检查任务 trace 是否真的经过 Recall / Checkpoint / Verify / Writeback，而不是只写了 goal。
- **Criteria**:
  1. 长任务必须包含 recall、checkpoint、verify、writeback_layers；
  2. checkpoint 必须是 `DEC / FACT / RISK / NEXT`；
  3. verify 必须带 `evidence_type + evidence`；
  4. 模板示例固定放在 `memory-system/templates/workflow-trace-example.json`。
- **Recipe**:
  1. 先按模板组织 trace JSON；
  2. 再执行：`python3 scripts/workflow_validator.py < trace.json`
  3. 若返回 FAIL，优先补 recall / checkpoint / verify / writeback，而不是硬宣称完成。

## P-LOCAL-2026-04-07-07 Long-Task Starter Kit
- **Trigger**: 明显是长任务、续接任务、或预计 >5 次工具调用 / >5 分钟的任务。
- **Goal**: 让长任务一开场就自动产出 intake + recall skeleton + plan skeleton，而不是边做边补。
- **Criteria**:
  1. starter 至少输出 intake 分类、是否需要 recall、goal / success / failure 三件套；
  2. continuation 任务必须自动带出 recall 骨架；
  3. 支持纯展示与 JSON 两种模式；
  4. 可作为后续 trace start 的前置入口。
- **Recipe**:
  1. `python3 scripts/memory_workflow_hook.py starter --task "<任务>" --goal "<目标>" --success "<成功标准>" --failure "<失败条件>" --estimated-tool-calls N --estimated-minutes N`
  2. 若需程序化消费，加 `--json`
  3. 输出为 long / continuation 时，直接转入 `workflow_trace.py start`

## P-LOCAL-2026-04-07-08 Persistent Workflow Trace
- **Trigger**: 需要把复杂任务的 recall / checkpoint / verify / writeback 累积成可验证链路时。
- **Goal**: 用持久化 trace 文件承接任务全过程，最后直接喂给 validator。
- **Criteria**:
  1. trace 文件默认落到 `tasks/workflow-traces/`；
  2. 支持 `start / recall / checkpoint / verify / writeback / show / validate / checkpoint-hint / sync-plan`；
  3. 每次 checkpoint 可累积 tool_calls / retry / fallback 指标，并记录 `tool_calls_at_checkpoint`；
  4. 可把最新 trace 状态同步回 `task_plan.md` / `progress.md`；
  5. validate 时不需要手工再拼 JSON。
- **Recipe**:
  1. 起手：`python3 scripts/workflow_trace.py start ...`
  2. Recall：`python3 scripts/workflow_trace.py recall --trace-file <file> --known ... --rules ... --entities ... --gaps ...`
  3. Checkpoint：`python3 scripts/workflow_trace.py checkpoint --trace-file <file> --decision ... --fact ... --risk ... --next ... --tool-calls N`
  4. Verify：`python3 scripts/workflow_trace.py verify --trace-file <file> --evidence-type link --evidence <value>`
  5. Writeback：`python3 scripts/workflow_trace.py writeback --trace-file <file> --layer daily --layer procedural`
  6. Checkpoint 提醒：`python3 scripts/workflow_trace.py checkpoint-hint --trace-file <file> [--threshold 3]`
  7. Planning 联动：`python3 scripts/workflow_trace.py sync-plan --trace-file <file> --task-plan-file task_plan.md --progress-file progress.md`
  8. Validate：`python3 scripts/workflow_trace.py validate --trace-file <file>`

## P-MEM-2026-04-08-01 Local Memory MECE Boundary
- **Condition**: 对本工作区做记忆整理、召回前置或跨轮收口时。
- **Goal**: 保持 Daily / Durable / Procedural / Index / Shared 分层清晰，不把碎片会话直接堆进长期记忆。
- **Recipe**:
  1. `memory/YYYY-MM-DD.md` 只放当天原始事实、阶段结果、checkpoint 与阻塞；
  2. `MEMORY.md` 只收稳定偏好、长期决策、长期有效事实；
  3. `memory-system/Procedural.md` / `Evolution-Rules.md` 只收可复用 SOP 与纠错规则；
  4. `memory-system/Index.md` 只登记链接、路径、ID、报告锚点；
  5. `YYYY-MM-DD-HHMM.md` 碎片先并入同日主文件，再归档到 `memory/archive/merged-fragments/YYYY-MM/`；
  6. `dream-log.md` / `working-buffer.md` / `flush-history.md` / `daily_learnings.md` 这类运行附件只留本地辅助层，不直接晋升到 Durable。
- **Delivery**: 本地 `memory/.abstract`、`shared-memory-pointer.md` 与审计报告可单点说明记忆边界。

## P-MEM-2026-04-10-01 General-Agent Dream v2 Safe Apply Rule
- **Condition**: 在 `workspace-general-agent` 执行 Auto-Dream v2，对 daily / workflow traces 做本地整理时。
- **Goal**: 把 `dream_v2.py` 的默认 JSON 输出当作候选层，而不是直接写回层，先做去重、压缩、敏感值剔除，再决定是否升级。
- **Recipe**:
  1. 先执行 `python3 scripts/dream_v2.py`，读取候选 procedural / index；
  2. 若候选缺少明确闭环链条（goal / criteria / delivery），则只保留在执行日志，不提升到 `memory-system`；
  3. 若候选把 key、token、泛路径、弱语义“已完成”误识别为 index / rule，直接丢弃；
  4. 只有通过门槛的本地 SOP 或 trace 闭环，才手动写入 `memory-system/Procedural.md` / `Index.md`；
  5. 最后统一在 `memory/dream-log.md` 留痕，说明本轮是“仅候选”还是“已写回”。
- **Delivery**: 本地长期层只保留经过人工门控的高信号流程记忆，不接收原样 dream JSON 噪音。
## P-LOCAL-2026-04-10-01 已完成对 https://github.com/LearnPrompt/cc-harness-s
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: - 已完成对 `https://github.com/LearnPrompt/cc-harness-skills` 的结构化学习。
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-02 已按用户提供信息新增 provider：codexapis-claude，协议 anthropi
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: - 已按用户提供信息新增 provider：`codexapis-claude`，协议 `anthropic-messages`，baseUrl=`https://www.codexapis.com/v1`，模型=`claude-opus-4-6`。
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-03 ## Dinox 共享库规则更新（10:41）
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: ## Dinox 共享库规则更新（10:41）
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-04 正式库仅允许长期复用的 canonical card / SOP / 研究结论；TEST / T
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: - 正式库仅允许长期复用的 canonical card / SOP / 研究结论；`TEST` / `TMP` / 阶段汇报 / 日报快照 / 半成品 stub 禁止直接入库
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-05 Dinox 写入后必须执行 dino note detail <note_id> 回读验收
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: - Dinox 写入后必须执行 `dino note detail <note_id>` 回读验收
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-06 把默认模型切到 codexapis/gpt-5.4**
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 1. **把默认模型切到 `codexapis/gpt-5.4`**
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-07 已完成基于 memory-evolution-autopilot v2 的最终收口复核。
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: - 已完成基于 `memory-evolution-autopilot v2` 的最终收口复核。
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-08 默认交付形态锁定为 **主图 + 副图 + 选股/预警 + 综合评分** 的分层实现；
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 2. 默认交付形态锁定为 **主图 + 副图 + 选股/预警 + 综合评分** 的分层实现；
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-09 通达信交付规则锁定为 **稳定、可解释、可直接复制完整终版**，并以高质量低误报为 V1 目标。
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 3. 通达信交付规则锁定为 **稳定、可解释、可直接复制完整终版**，并以高质量低误报为 V1 目标。
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-10 当日 08:00 / 13:00 / 20:00 三个正式 heartbeat 槽位均已完成并回
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 3. 当日 `08:00 / 13:00 / 20:00` 三个正式 heartbeat 槽位均已完成并回写到同一日报；
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-11 新增生图任务已完成需求理解，但 **provider 未初始化**，仍处阻塞态。
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 4. 新增生图任务已完成需求理解，但 **provider 未初始化**，仍处阻塞态。
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-12 trend / heartbeat 场景默认只提升正式槽位完成、链接、验收口径、阻塞点这类高信号
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 1. trend / heartbeat 场景默认只提升“正式槽位完成、链接、验收口径、阻塞点”这类高信号项；
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-13 对以冒号结尾但未展开的行（如默认采用分层实现：）禁止提升；
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: 3. 对以冒号结尾但未展开的行（如“默认采用分层实现：”）禁止提升；
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-2026-04-10-14 NEXT：后续优先收紧 extract_items() 规则，再跑下一轮 autopilot 验
- Trigger: extracted from 2026-04-09.md
- Goal: preserve a stable reusable rule / SOP
- Evidence: - NEXT：后续优先收紧 `extract_items()` 规则，再跑下一轮 autopilot 验证降噪效果。
- Recipe:
  1. Recall this rule before similar tasks.
  2. Reuse only after verification.

## P-LOCAL-TRACE-2026-04-10-01 继续推进记忆驱动工作流，接下来做 planning 联动和 checkpoint
- Trigger: extracted from trace 继续推进记忆驱动工作流-接下来做-planning-联动和-checkpoint-提醒-01.json
- Goal: preserve verified task-flow pattern
- Evidence: 继续推进记忆驱动工作流，接下来做 planning 联动和 checkpoint 提醒 | DEC=新增 sync-plan 与 checkpoint-hint 功能 | FACT=trace 可回写 planning 文件 | NEXT=做 validator 与 planning 联动验收
- Recipe:
  1. Reuse this checkpoint flow for similar tasks.
  2. Verify before closeout.

## P-LOCAL-TRACE-2026-04-10-02 继续推进记忆驱动工作流，接下来做 trace 自动累计层
- Trigger: extracted from trace 继续推进记忆驱动工作流-接下来做-trace-自动累计层-01.json
- Goal: preserve verified task-flow pattern
- Evidence: 继续推进记忆驱动工作流，接下来做 trace 自动累计层 | DEC=新增持久化 trace 脚本 | FACT=可生成 trace 文件并追加节点 | NEXT=补文档并验证
- Recipe:
  1. Reuse this checkpoint flow for similar tasks.
  2. Verify before closeout.

## P-LOCAL-TRACE-2026-04-10-03 工作流中间层真实压测与恢复收口
- Trigger: runtime-pressure-test-01
- Goal: preserve verified runtime workflow pattern
- Evidence: 当并行子代理回传失败时，不等待空结果；立即把失败当作真实中断场景，转入本地主链恢复，并继续完成 `task-sync -> verify -> writeback -> validate` 收口。
- Recipe:
  1. 为长任务创建 trace，并立即 `task-sync` 到 task-graph。
  2. 若外部分支失效，先写 checkpoint，再将 blocked 场景显式落入 task-graph。
  3. 改走本地主链自验，补齐 verify / writeback / validate。
  4. 只有 trace validate PASS 后，才允许宣称任务收口。
