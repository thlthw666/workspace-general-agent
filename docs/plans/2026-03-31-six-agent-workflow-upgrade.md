# Six-Agent Workflow Optimization Upgrade Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将“显式工作流 schema + 路径选择 + 容错恢复层 + 图级验收”作为统一运行规则，同步落地到 6 个代理。

**Architecture:** 采用“共享规则文件 + 六代理本地 SOUL/AGENTS 对齐”的轻量改造路线，不做复杂运行时图生成。先补统一 schema 与执行约束，再让每个代理在自己的 SOUL 中继承相同的工作流观和验收标准。

**Tech Stack:** Markdown 配置文档、OpenClaw workspace files、shared-memory、git

---

### Task 1: 盘点 6 个代理当前入口文件与可复用共享规则

**Files:**
- Read: `/root/.openclaw/workspace-*/SOUL.md`
- Read: `/root/.openclaw/workspace-*/AGENTS.md`
- Read/Create: `/root/.openclaw/shared-memory/agent-runtime-rules-v2.md`

**Step 1: 列出 6 个代理 workspace 与对应 SOUL/AGENTS 文件**
Run: `find /root/.openclaw -maxdepth 2 \( -path '*/SOUL.md' -o -path '*/AGENTS.md' \) | sort`
Expected: 看到 6 个代理的 SOUL.md，必要时看到 AGENTS.md。

**Step 2: 读取关键文件，确认当前是否已有共享运行规则入口**
Run: `sed -n '1,220p' <path>`
Expected: 找到可插入统一 workflow 规则的位置。

**Step 3: 确认改造载体**
Decision: 共享层写一份 `workflow-optimization-v1` 规则；每个代理 SOUL 补一段本地执行约束，必要时 AGENTS 补一段流程纪律。

### Task 2: 设计统一的 workflow schema 与决策规则

**Files:**
- Create/Modify: `/root/.openclaw/shared-memory/agent-runtime-rules-v2.md`
- Create: `/root/.openclaw/shared-memory/workflow-schema-v1.md`

**Step 1: 定义最小 workflow schema**
Include: `goal`, `entry`, `fixed_nodes`, `optional_nodes`, `decision_points`, `success_criteria`, `recovery_layer`, `metrics`。

**Step 2: 定义统一决策顺序**
Rule: 静态模板优先 > 选择/剪枝 > 执行前组装 > 运行时编辑仅限容错。

**Step 3: 定义统一验收指标**
Include: 节点数、实际执行节点数、重试次数、fallback 次数、tool 调用数、delivery 结果、cost-per-success。

### Task 3: 将统一 workflow 规则写入 6 个代理 SOUL

**Files:**
- Modify: `/root/.openclaw/workspace-general-agent/SOUL.md`
- Modify: `/root/.openclaw/workspace-writer-agent/SOUL.md`
- Modify: `/root/.openclaw/workspace-stock-analyst-agent/SOUL.md`
- Modify: `/root/.openclaw/workspace-cognitive-agent/SOUL.md`
- Modify: `/root/.openclaw/workspace-trend-agent/SOUL.md`
- Modify: `/root/.openclaw/workspace-tech-explorer-agent/SOUL.md`

**Step 1: 追加统一节**
Section title: `## 工作流优化执行基线（2026-03-31）`

**Step 2: 写入四条统一原则**
- 优化对象是 workflow，不只是 prompt
- 默认路线：静态模板 > 选择/剪枝 > 执行前组装 > 运行时编辑仅限恢复
- 每次复杂任务要显式识别节点、决策点、成功标准、恢复层
- 宣称完成前必须看图级指标与证据，而非只看“跑通一次”

**Step 3: 保留各代理差异化职责**
Do not overwrite domain-specific voice/instructions.

### Task 4: 必要时补 AGENTS 级操作纪律

**Files:**
- Modify when present: `/root/.openclaw/workspace-*/AGENTS.md`

**Step 1: 若 AGENTS.md 存在，则补“复杂任务先 schema 化再执行”的纪律**

**Step 2: 不做大改，只补一小节避免与现有规则冲突**

### Task 5: 回归检查与提交

**Files:**
- Verify: all modified files

**Step 1: grep 检查 6 个 SOUL 均已含新节标题**
Run: `grep -R "工作流优化执行基线（2026-03-31）" /root/.openclaw/workspace-*/*`
Expected: 至少 6 处命中。

**Step 2: 检查共享规则文件存在**
Run: `ls /root/.openclaw/shared-memory/workflow-schema-v1.md /root/.openclaw/shared-memory/agent-runtime-rules-v2.md`
Expected: 两文件存在。

**Step 3: git 提交**
Run: `git add ... && git commit -m "feat: align six agents on workflow optimization baseline"`
Expected: commit 成功。
