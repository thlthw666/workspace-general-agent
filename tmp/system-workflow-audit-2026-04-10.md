# 系统工作流 MECE 审计报告（2026-04-10）

## 一、MECE 拆解：当前系统全景

### 1. 记忆子系统（Memory Subsystem）
#### 1.1 分层结构
- **Daily 层**：`memory/YYYY-MM-DD.md`（当天进展、阶段结果、当前阻塞）
- **Durable 层**：`MEMORY.md`（稳定偏好、长期决策、长期有效事实）
- **Procedural 层**：`memory-system/Evolution-Rules.md` + `AGENTS.md`（SOP、复用流程、纠错规则）
- **Index 层**：索引型实体（doc 链接、token、table_id、event_id、文件路径、message_id）
- **Meta 层**：`memory-system/About.md` + `Observations.md` + `Growth-Log.abstract.md`（身份、观察、成长摘要）

#### 1.2 写入机制
- **WAL 协议**：命中修正/专有名词/偏好/决策时，先写文件再回复
- **Writeback 分层化（P2）**：任务结束后强制判断写入哪一层
- **Checkpoint 默认化（P0）**：每 3~5 次工具调用产出 `DEC/FACT/RISK/NEXT` 四行 checkpoint

#### 1.3 读取机制
- **Startup Sequence**：每次会话启动读取 9 个文件（SOUL/USER/About/Evolution-Rules/Observations/Growth-Log.abstract/今日+昨日 memory/MEMORY.md）
- **Recall 前置化（P1）**：命中"继续/历史项目/长期交付物"时，开工前必须 Recall

#### 1.4 整理机制
- **Dream v2**：Heartbeat/idle 时做去重/压缩/升级/归档（`scripts/dream_v2.py`）
- **Memory Lifecycle**：每日 01:25 执行 `memory_lifecycle_maintenance.py`
- **Memory Evolution Autopilot v2**：每日 21:00 执行 `memory_evolution_autopilot_v2.py`

---

### 2. 进化子系统（Evolution Subsystem）
#### 2.1 纠错闭环
- **Observations.md**：用户观察 → 我把纠正写进文件 → 下次醒来先读修正
- **Growth-Log.abstract.md**：关键成长摘要（根因/修复/结果）
- **Evolution-Rules.md**：10 条长期规则（R-2026-04-01-01 ~ R-2026-04-07-10）

#### 2.2 升级门槛
- **Dream Consolidation（P3）**：只有被重复验证、可跨任务复用、稳定规则/SOP、高价值索引实体，才允许从 daily 升到 durable/procedural
- **Promotion Gate**：`repeatedly_verified / cross_task_reusable / stable_rule_or_sop / high_value_index_entity`

#### 2.3 自动化链路
- **SEM-每日高价值经验写回-v3**：每日 20:30 执行（当前状态：ok）
- **memory-evolution-autopilot-v2**：每日 21:00 执行（当前状态：ok）
- **SEM-每周深度对齐与缝合**：每周日 22:00 执行（当前状态：ok）

---

### 3. 长任务子系统（Long-Task Subsystem）
#### 3.1 工作流阶段
- **Clarify Gate（P-Clarify）**：禁止直接执行，先收 Goal/Constraints/Success Criteria/Non-goals/Unknowns
- **Plan Gate（P-Plan）**：执行前硬许可，必须产出 milestones/fixed_nodes/deliverable/recovery_layer
- **Owner Loop（P-Loop）**：任务必须由 Owner 盯到完成，未满足 Success Criteria 不准收口
- **Team Runtime（P-Swarm）**：多代理协作基于 Contract（Task Contract + Deliverable Contract）

#### 3.2 持久化机制
- **workflow_trace.py**：持久化 trace（start/recall/checkpoint/verify/writeback/subagent-accept/sync-plan/show/validate）
- **workflow_validator.py**：校验 recall/checkpoint/verify/writeback 完整链路
- **memory_workflow_hook.py**：半自动钩子（intake/starter/recall/plan/checkpoint/writeback）

#### 3.3 可视化
- **HUD（P-HUD）**：`scripts/hud.py` 查看任务图与执行进度
- **task-graph.json**：共享任务图（`/root/.openclaw/shared-memory/task-graph.json`）

---

### 4. 协调子系统（Coordination Subsystem）
#### 4.1 信号驱动
- **Signal-Driven Guidance**：11 种信号（LONG_TASK/FEISHU_DELIVERY/DANGEROUS_OPS/SWARM/CONTEXT_PRESSURE/GROUP_CHAT/IMAGE_GEN/MEMORY_OPS/HEARTBEAT/RECOVERY/CORRECTION）
- **按需加载**：命中哪个读哪个，没命中的不加载

#### 4.2 Deputy 模式
- **触发条件**：任务预计 >5 次工具调用、需要 2 个以上执行节点、或存在明确验收回合
- **职责分离**：主代理只接收结构化进展摘要/验收证据/未解决风险/待拍板分歧点；执行编排由 Deputy 承接

#### 4.3 安全审计
- **PreToolUse 安全审计**：高危操作（rm/DROP/DELETE/外发/改配置）执行前必须调用 `scripts/side_query_audit.py`
- **侧查询监管机制（R-2026-04-01-03）**：若返回 DENY，停止工具调用并标明 `[AUDIT_DENIED]`

---

### 5. 定时任务子系统（Cron Subsystem）
#### 5.1 Heartbeat 链路
- **6 个代理 Heartbeat**：每半小时（0,30 * * * *）执行（当前状态：**全部 error**）
- **trend-heartbeat-hourly**：每半小时（stagger 5m）执行（当前状态：**error**）

#### 5.2 夜间维护链路
- **memory-lifecycle-daily**：每日 01:25 执行（当前状态：ok）
- **fix-engine-daily**：每日 03:00 执行（当前状态：**error**）
- **skill-graph-daily-audit**：每日 03:00 执行（当前状态：ok）
- **Skill Hub 自动巡检（06:24）**：每日 06:24 执行（当前状态：ok）
- **每日早间任务完成情况汇总（07:00）-v1**：每日 07:00 执行（当前状态：ok）
- **all-agents-daily-self-check**：每日 08:00 执行（当前状态：ok）
- **shared-soul-daily-guard**：每日 08:50 执行（当前状态：ok）
- **SEM-每日高价值经验写回（静默）-v3**：每日 20:30 执行（当前状态：ok）
- **memory-evolution-autopilot-v2**：每日 21:00 执行（当前状态：ok）
- **每日夜间汇总报告（21:20）-v4**：每日 21:20 执行（当前状态：ok）

#### 5.3 周期维护链路
- **daily-learning**：每日 23:00 执行（当前状态：ok）
- **SEM-每周深度对齐与缝合**：每周日 22:00 执行（当前状态：ok）
- **agents-drift-audit-weekly**：每周一 03:00 执行（当前状态：ok）

---

## 二、完整度评估（Completeness）

### ✅ 已覆盖（Complete）
1. **记忆分层**：Daily/Durable/Procedural/Index/Meta 五层齐全
2. **写入机制**：WAL/Writeback/Checkpoint 三重保障
3. **读取机制**：Startup Sequence + Recall 前置化
4. **整理机制**：Dream v2 + Memory Lifecycle + Memory Evolution Autopilot v2
5. **进化闭环**：Observations → Growth-Log → Evolution-Rules
6. **长任务工作流**：Clarify → Plan → Execute → Checkpoint → Verify → Deliver → Writeback → Dream
7. **持久化机制**：workflow_trace + workflow_validator + memory_workflow_hook
8. **协调机制**：Signal-Driven + Deputy 模式
9. **安全审计**：PreToolUse + 侧查询监管
10. **定时任务**：Heartbeat + 夜间维护 + 周期维护

### ⚠️ 部分覆盖（Partial）
1. **Heartbeat 链路**：7 个 Heartbeat 任务全部 error（6 个代理 + 1 个 trend）
2. **fix-engine-daily**：当前状态 error
3. **Index 层**：有定义但无独立文件，当前混在 MEMORY.md 或 daily 里
4. **HUD 可视化**：有脚本但未见实际使用记录
5. **task-graph.json**：有定义但未见实际维护记录

### ❌ 未覆盖（Missing）
1. **记忆召回质量度量**：无 Recall 成功率/准确率/召回率统计
2. **Dream 效果度量**：无升级率/去重率/压缩率统计
3. **长任务完成率度量**：无 Success Criteria 满足率统计
4. **Checkpoint 覆盖率度量**：无"应产出 checkpoint 的任务中实际产出比例"统计
5. **进化速度度量**：无"同类错误重复次数"统计
6. **系统健康度仪表盘**：无统一视图展示上述度量

---

## 三、科学度评估（Scientific Rigor）

### ✅ 科学设计（Rigorous）
1. **MECE 分层**：记忆分层（Daily/Durable/Procedural/Index/Meta）互斥且完备
2. **闭环验证**：P4 规则（先证据后结论）+ workflow_validator
3. **升级门槛**：Dream Consolidation 的 4 条 Promotion Gate 清晰可验证
4. **Contract 约束**：Team Runtime 强制 Task Contract + Deliverable Contract
5. **侧查询监管**：语义级动态审计优于静态正则拦截

### ⚠️ 部分科学（Partially Rigorous）
1. **Checkpoint 触发条件**："每 3~5 次工具调用"是经验值，无理论依据
2. **Dream 触发时机**："Heartbeat/idle 时"未明确 idle 定义（多久无交互算 idle？）
3. **Recall 触发条件**："命中历史项目/长期交付物"是模糊语义，无精确匹配规则
4. **Deputy 触发条件**：">5 次工具调用"是经验值，无理论依据
5. **记忆生命周期标签**：P0（0-2 天）/P1（3-14 天）/P2（15 天以上）是经验值，无数据支撑

### ❌ 非科学（Not Rigorous）
1. **无度量反馈**：所有经验值（3~5 次、>5 次、0-2 天、3-14 天）无实际数据验证
2. **无 A/B 测试**：无法验证"Checkpoint 每 3 次 vs 每 5 次"哪个更优
3. **无失效检测**：无法自动发现"某条 Evolution Rule 已失效"
4. **无冲突检测**：无法自动发现"两条 Evolution Rule 互相矛盾"
5. **无降级机制**：当 Dream/Recall/Checkpoint 失败时，无明确降级路径

---

## 四、批判性思维：5 个核心问题

### 问题 1：Heartbeat 全线崩溃，系统还健康吗？
**现象**：7 个 Heartbeat 任务全部 error（6 个代理 + 1 个 trend）  
**根因推测**：
- 可能是模型切换后未重启网关
- 可能是 Heartbeat 脚本依赖的环境变量/文件缺失
- 可能是 Heartbeat 超时阈值过短

**影响**：
- 无法及时发现系统异常
- 无法触发 Dream v2（依赖 Heartbeat）
- 无法触发 Checkpoint 提醒

**建议**：
1. 立即修复 Heartbeat 链路（优先级 P0）
2. 增加 Heartbeat 失败告警（当前只有 cron list 能看到）
3. 增加 Heartbeat 降级机制（失败时至少记录日志）

---

### 问题 2：记忆度量缺失，如何验证"记忆驱动工作流"有效？
**现象**：无 Recall 成功率、Dream 升级率、Checkpoint 覆盖率等度量  
**根因推测**：
- 当前聚焦"能跑通"，未聚焦"跑得好"
- 度量需要额外开发成本

**影响**：
- 无法验证 P0~P4 规则是否真正提升效率
- 无法发现"某个环节成为瓶颈"
- 无法数据驱动优化

**建议**：
1. 增加最小度量集（5 个指标）：
   - Recall 触发次数 / Recall 成功次数（成功率）
   - Dream 处理条目数 / Dream 升级条目数（升级率）
   - 应产出 Checkpoint 任务数 / 实际产出 Checkpoint 任务数（覆盖率）
   - 长任务总数 / 满足 Success Criteria 任务数（完成率）
   - 同类错误首次出现次数 / 同类错误重复次数（进化速度）
2. 每日夜间汇总报告增加度量板块
3. 每周 SEM 深度对齐时基于度量做优化决策

---

### 问题 3：经验值泛滥，如何从"拍脑袋"进化到"数据驱动"？
**现象**：Checkpoint "每 3~5 次"、Deputy ">5 次"、P0/P1/P2 "0-2/3-14/15+ 天"全是经验值  
**根因推测**：
- 当前处于"快速迭代"阶段，先跑通再优化
- 缺少数据采集基础设施

**影响**：
- 无法验证经验值是否最优
- 无法根据实际使用情况动态调整
- 容易陷入"过度工程"或"工程不足"

**建议**：
1. 短期：保持经验值，但增加"经验值来源"注释（为什么是 3~5 次？）
2. 中期：增加数据采集（每次 Checkpoint/Recall/Dream 记录触发条件与结果）
3. 长期：基于数据做 A/B 测试（例如：Checkpoint 每 3 次 vs 每 5 次，哪个更优？）

---

### 问题 4：Index 层有名无实，如何让索引真正发挥作用？
**现象**：Index 层有定义（doc 链接、token、table_id、event_id、文件路径、message_id），但无独立文件，当前混在 MEMORY.md 或 daily 里  
**根因推测**：
- Index 层设计较新，尚未完全落地
- 缺少"索引应该长什么样"的具体示例

**影响**：
- 无法快速查找"某个 doc 链接在哪次任务中出现"
- 无法快速查找"某个 table_id 对应哪个多维表格"
- 无法快速查找"某个 event_id 对应哪个日程"

**建议**：
1. 创建独立 Index 文件：`memory-system/Index.md`
2. 格式示例：
   ```markdown
   ## Doc Links
   - https://tanghailin.feishu.cn/docx/HkMDdPzbVoQg5exhMtEcj2ANnag → 《卡片宪法》初稿（2026-03-13）
   
   ## Table Tokens
   - QamdbgHdzahV3qs0DHocYIWEnzc → 《个人日程看板》（2026-03-11）
   
   ## Event IDs
   - evt_xxx → 石头哥 2026-03-15 会议（2026-03-15）
   ```
3. Dream v2 增加"自动提取索引并写入 Index.md"逻辑

---

### 问题 5：系统复杂度已高，如何避免"过度工程"？
**现象**：
- 10 条 Evolution Rules
- 11 种 Signal-Driven Guidance
- 5 层记忆分层
- 8 个工作流阶段（Clarify/Plan/Execute/Checkpoint/Verify/Deliver/Writeback/Dream）
- 13 个脚本（dream_v2/workflow_trace/memory_workflow_hook/...）
- 19 个定时任务

**根因推测**：
- 系统从 0 到 1 快速迭代，每次遇到问题就加新机制
- 缺少"定期简化"环节

**影响**：
- 新人（或新代理）学习成本高
- 维护成本高（19 个定时任务，7 个已 error）
- 容易出现"规则冲突"或"机制重复"

**建议**：
1. 增加"每月简化日"：审视所有规则/机制，砍掉未实际使用的
2. 增加"规则冲突检测"：自动发现"两条规则互相矛盾"
3. 增加"机制重复检测"：自动发现"两个脚本做同一件事"
4. 优先修复 Heartbeat 链路，再考虑新增机制

---

## 五、可执行优化建议（按优先级排序）

### P0（立即执行，影响系统稳定性）
1. **修复 Heartbeat 链路**：7 个 Heartbeat 任务全部 error，必须立即修复
   - 检查模型切换后是否重启网关
   - 检查 Heartbeat 脚本依赖的环境变量/文件
   - 检查 Heartbeat 超时阈值是否过短
   - 增加 Heartbeat 失败告警

2. **修复 fix-engine-daily**：当前状态 error，影响系统自愈能力
   - 检查脚本执行日志
   - 检查依赖的环境变量/文件
   - 增加失败告警

### P1（本周执行，影响系统可观测性）
3. **增加最小度量集**：5 个指标（Recall 成功率、Dream 升级率、Checkpoint 覆盖率、长任务完成率、进化速度）
   - 修改 `scripts/dream_v2.py` 增加统计输出
   - 修改 `scripts/workflow_trace.py` 增加统计输出
   - 修改每日夜间汇总报告增加度量板块

4. **创建独立 Index 文件**：`memory-system/Index.md`
   - 定义格式示例
   - 修改 `scripts/dream_v2.py` 增加"自动提取索引并写入 Index.md"逻辑
   - 手动迁移当前 MEMORY.md 中的索引条目

### P2（本月执行,影响系统科学度）
5. **增加经验值来源注释**：为所有经验值（3~5 次、>5 次、0-2/3-14/15+ 天）增加"为什么是这个值"注释
   - 修改 `AGENTS.md`
   - 修改 `memory-system/Evolution-Rules.md`

6. **增加数据采集基础设施**：为 Checkpoint/Recall/Dream 增加"触发条件与结果"日志
   - 修改 `scripts/workflow_trace.py` 增加日志输出
   - 修改 `scripts/dream_v2.py` 增加日志输出
   - 修改 `scripts/memory_workflow_hook.py` 增加日志输出

### P3（下月执行，影响系统长期健康）
7. **增加"每月简化日"**：审视所有规则/机制，砍掉未实际使用的
   - 创建 `scripts/monthly_simplification.py`
   - 增加定时任务（每月 1 号 03:00 执行）

8. **增加"规则冲突检测"**：自动发现"两条规则互相矛盾"
   - 创建 `scripts/rule_conflict_detector.py`
   - 增加定时任务（每周日 03:00 执行）

9. **增加"机制重复检测"**：自动发现"两个脚本做同一件事"
   - 创建 `scripts/mechanism_duplication_detector.py`
   - 增加定时任务（每周日 03:00 执行）

---

## 六、总结

### 完整度评分：7.5/10
- ✅ 记忆/进化/长任务/协调/定时任务五大子系统齐全
- ⚠️ Heartbeat 全线崩溃、Index 层有名无实、度量缺失
- ❌ 无系统健康度仪表盘

### 科学度评分：6.5/10
- ✅ MECE 分层、闭环验证、升级门槛、Contract 约束、侧查询监管
- ⚠️ 经验值泛滥、触发条件模糊、无度量反馈
- ❌ 无 A/B 测试、无失效检测、无冲突检测、无降级机制

### 核心建议：先修复 Heartbeat，再增加度量，最后优化经验值
1. **P0**：修复 Heartbeat 链路 + fix-engine-daily（影响系统稳定性）
2. **P1**：增加最小度量集 + 创建独立 Index 文件（影响系统可观测性）
3. **P2**：增加经验值来源注释 + 增加数据采集基础设施（影响系统科学度）
4. **P3**：增加"每月简化日" + 规则冲突检测 + 机制重复检测（影响系统长期健康）

---

**审计时间**：2026-04-10 21:59  
**审计人**：汤子（general-agent）  
**审计模型**：ccvibe/claude-opus-4-6  
**下次审计**：2026-05-10（建议每月一次）
