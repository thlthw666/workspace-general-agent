# task_plan.md

## 任务
推进工作流中间层的 3 个关键收口项：统一状态机、打通 task-graph 与 workflow trace、完成一次带中断恢复的真实压测。

## Goal
把当前“规则+脚本”的半成品工作流，推进到更像可依赖 runtime 的状态。

## Constraints
- 优先复用现有 `workflow_trace*` / `task-graph.json` / `hud.py`，不重造整套系统
- 改动必须可验证：脚本、测试、真实压测三层都要过
- 只做本轮最值钱的收口，不扩散到 UI / 全局重构
- 最终必须 git commit

## Success Criteria
1. `task-graph.json` 具备结构化状态字段，不再只靠自然语言 phase 猜状态
2. `workflow trace` 与 `task-graph` 共享稳定标识/状态映射，能双向对齐
3. 完成一次真实压测：启动任务 → 写 trace → 更新 task-graph → 制造中断/恢复 → verify → deliver
4. 相关测试通过，关键证据可展示
5. 改动已提交 git

## Non-goals
- 不做前端页面
- 不做全平台统一调度器
- 不改 OpenClaw 核心源码，只在当前 workspace 工作流层收口

## Unknowns
- 现有 task-graph 历史条目兼容成本多高
- workflow_trace 当前最适合挂接 task-graph 的点在哪里
- 压测时最小可复现的中断/恢复路径如何设计

## Milestones
1. 现状审计与最小 schema 设计
2. 落地结构化状态模型 + 兼容 HUD
3. 打通 task-graph / workflow trace
4. 真实压测与恢复演练
5. 验证 + git 提交

## Fixed Nodes
- 读现状
- 改 schema
- 改脚本
- 补测试
- 跑真实压测
- 验证
- git commit

## Deliverable
- 修改后的脚本与规则文件
- 测试输出
- 压测 trace 文件与 task-graph 证据
- git commit hash

## Recovery Layer
- 若 schema 改动破坏兼容：保留旧字段并做双写
- 若压测失败：记录失败点，调整最小恢复路径再测一次

## 当前状态
- status: working
- current_phase: 1/5（现状审计与 schema 设计）

## Errors Encountered
| Error | Attempt | Resolution |
|---|---:|---|
| 暂无 | 0 | - |
