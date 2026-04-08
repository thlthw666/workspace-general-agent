# task_plan.md

## 任务
对 6 个代理（general / cognitive / stock-analyst / tech-explorer / trend / writer）的记忆系统做一次 MECE 规范整理：从工作流规则、长期记忆、日记、程序记忆、索引、摘要、碎片文件到共享层同步，完成结构清理、去重、归档、摘要重建、规则归位与证据留存。

## 目标
让 6 个代理的记忆体系满足：
1. 分层清晰：Daily / Durable / Procedural / Index / Shared 不混桶
2. 文件清洁：碎片合并、过期归档、头部标签统一、摘要可读
3. 工作流闭环：Recall / Checkpoint / Writeback / Dream 规则在各代理一致且不互相冲突
4. MECE：同类信息只放一层；跨层有指针，不重复堆叠
5. 可验证：产出审计报告、变更清单、git commit、关键状态证据

## 约束
- 不要求用户中途决策，默认自动推进
- 优先复用现有脚本与 shared-memory 规则，不重造轮子
- 不破坏现有 agent persona / channel binding / feishu 路由
- 危险操作最小化；归档优先，不做不可逆删除
- 主代理负责验收；子代理只回传结构化证据

## 成功标准
- 6 个工作区全部扫描并完成整理
- 每个工作区至少完成：碎片处理、lifecycle 修正、.abstract 重建、memory-system 四件套检查、MECE 归位审计
- 共享层完成一次跨代理规则/事实同步与重复项收敛
- 产出总审计报告（含每代理问题/修复/残留风险）
- 所有改动已提交到 git

## 失败条件
- 任一代理工作区未扫描
- 只跑了现成脚本但没有做 MECE 归位审计
- 缺少验证证据或 git 未提交

## 固定节点
1. 资产盘点
2. 现有脚本能力审计
3. 计划文件落盘
4. 子代理并行整理 6 个工作区
5. 主代理汇总验收
6. 共享层收口
7. git 提交
8. 对用户回报结果

## 当前状态
- status: in_progress
- current_phase: 5/8（6 工作区后台整理已完成，待主代理做 git 验收与最终收口）

## 最新执行证据（2026-04-08 23:05 CST）
- manifest: `/root/.openclaw/workspace-general-agent/reports/memory-mece/memory-mece-manifest-2026-04-08.json`
- shared rollup: `/root/.openclaw/shared-memory/memory-mece-rollup-2026-04-08.md`
- each workspace audit: `*/reports/memory-mece/memory-mece-audit-2026-04-08.md`
- aggregate stats: fragments_total=91, fragments_merged=91, fragments_archived=91

## 已知事实
- 6 个目标工作区均存在，另有 workspace-main 但不在本轮目标内
- 已有现成脚本：memory_lifecycle_maintenance.py / memory_evolution_autopilot_v2.py / dream_v2.py / memory_workflow_hook.py
- 已有 shared-memory 指导文件：long-task / swarm-coordination / memory-ops

## 错误记录
| 时间 | 错误 | 处理 |
|---|---|---|
| 2026-04-08 22:xx | 初次读取 long-task/swarm 路径用错到 workspace 内，ENOENT | 改读 /root/.openclaw/shared-memory/guidance/ |
| 2026-04-08 22:xx | `rg` 不存在 | 改用 `grep/find` 类工具 |

## 子代理分工草案
- A1: general-agent workspace
- A2: cognitive-agent workspace
- A3: stock-analyst-agent workspace
- A4: tech-explorer-agent workspace
- A5: trend-agent workspace
- A6: writer-agent workspace
- 主代理: 汇总验收 + shared-memory 收口 + git commit
