# 复杂任务默认主路径 (OMX-Inspired)

当任务命中 `LONG_TASK` 或 `SWARM` 信号时，强制执行此流程。

## 第一阶段：Clarify Gate (澄清门)

禁止直接进入执行。必须先向用户确认或自我对齐以下要素：

- **Goal**: 最终要达到什么效果？
- **Constraints**: 哪些是不能碰的红线？哪些是资源/工具限制？
- **Success Criteria**: 交付物是什么？如何验证已完成？
- **Non-goals**: 哪些不属于本次任务范围（防范围蔓延）？
- **Unknowns**: 目前还有哪些信息黑洞需要先探测？

## 第二阶段：Plan Gate (计划门)

计划是执行前的“硬门票”。没有经过 `Plan` 产出，严禁开启 Swarm 或长执行。

### 最小 Plan Schema
- `milestones`: 关键里程碑
- `fixed_nodes`: 必须经过的执行点
- `deliverable`: 具体的交付物路径/链接
- `recovery_layer`: 失败后的 fallback 逻辑

## 第三阶段：Owner Loop (持续推进)

任务不仅是“回复一轮”，而是必须由一个 Owner 持续盯到闭环。

### 任务状态机
- `accepted`: 已领任务
- `working`: 执行中
- `blocked`: 遇到阻塞（需用户介入或等待）
- `done`: 已完成（必须满足 Success Criteria）

### 强收口规则
- 未满足 Success Criteria，严禁判 Done。
- 未完成交付 (Delivery)，严禁判 Done。
- 未通过验证 (Verify)，严禁判 Done。

## 第四阶段：Team Runtime (团队运行时)

多代理协作不再是 prompt 拼装，而是基于 Contract 的执行。

### Task Contract (子代理任务包)
- `goal` / `constraints` / `success_criteria` / `deliverable`
- `relevant_memory`: 仅提供必要的最小背景

### Deliverable Contract (回传标准)
- `status` / `result` / `evidence` / `risks` / `next`
- 子代理结果默认先过 `python3 scripts/workflow_trace.py subagent-accept --trace-file <trace> --report-json '<JSON>'`，过闸后才算进入 Verify。
