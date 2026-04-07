# 任务计划：Heartbeat / Cron / 汇总节奏整体整合（长任务模式）

## 目标
围绕当前 OpenClaw 的 heartbeat、cron、trigger、Feishu 投递与热点代理链路，完成统一收口：
1. 修正趋势心跳（trend-agent）投递与 watchdog 设计问题
2. 按已讨论方案重排 general-agent / trend-agent 的时间节奏
3. 新增“每天早晨 07:00 给石头哥一个整体任务完成情况汇总”，避免白天碎片化重复投递
4. 清理过期保活/重复巡检项，减少无效噪声
5. 用长任务协议推进：文件化计划 + 分阶段执行 + 回归验证

## 用户最新决策
- 趋势心跳的投递主体仍然是 **热点代理（trend-agent）**
- 其他任务按当前建议整合
- 每天 **07:00** 需要一个**整体任务完成情况汇总**
- 要求：**不要零碎重复投递**，改成更整洁的节奏
- 已明确允许：**优化时间与节奏，并启动长任务模式**

## 约束
- 先修主链路，再做时间美化
- 继续保持 fail-closed，不恢复脏兜底
- 尽量减少推送次数，提高单次信息密度
- 只保留必要 heartbeat；infra 保活优先迁到底盘层，不挂在 heartbeat
- 改动必须可验证、可回滚、可追踪

## 验收标准
- [ ] 明确最终保留的 heartbeat / cron / systemd 分层结构
- [ ] `trend-heartbeat-4h` 投递对象与交付链路修正完成
- [ ] `trend-heartbeat-watchdog` 变成轻量对账补记，不再做重任务
- [ ] 夜间 general-agent 定时任务完成错峰重排
- [ ] 新增 07:00 整体汇总任务，并避免与其他任务形成重复投递
- [ ] `workspace-tech-explorer-agent/HEARTBEAT.md` 中过期 `kimi-proxy keepalive` 被清理
- [ ] 至少完成一轮配置级验证（list / runs / 关键文件检查）

## 阶段
1. 用户决策落盘与任务包更新（complete）
2. 最终时间表与整合方案定稿（complete）
3. cron / heartbeat / 相关文件实施修改（complete）
4. 回归验证（complete）
5. 对用户交付最终变更清单与风险说明（in_progress）

## 当前实施主线
### A. 保留
- `openclaw-trigger.timer`
- `openclaw-backup.timer`
- `openclaw-skill-graph-remediation.timer`
- general-agent 核心维护 cron
- trend-agent 主巡检 + watchdog

### B. 重构
- trend 主任务：保留 08:00 / 13:00 / 20:00
- trend watchdog：改成轻量对账补记，时间后移，timeout 收紧
- general 夜间任务：整体错峰，减少挤压与重复推送
- 07:00 新增整体汇总：作为“面向石头哥的每日总入口”

### C. 清理
- 清理 `tech-explorer-agent` 中过期 `kimi-proxy keepalive`
- 将不必要 heartbeat 降级为空白占位或归档

## 已知风险
- `trend-heartbeat-4h` 目前表面 error，核心风险在投递层而不是内容生成层
- `trend-heartbeat-watchdog` 曾跑满 420s，说明 scope 需要硬性收窄
- 当前磁盘 80%，暂不是主因，但仍是边缘风险
- `logs/trigger.log` 连续出现 `watchdog=healthy recovered_after_pending_dispatch`，主会话守卫处于恢复态观察期

---

# 任务计划：记忆驱动工作流分阶段改造（2026-04-07）

## 目标
将“记忆”从事后补档改成工作流节点，按 P0→P4 渐进落地到当前 OpenClaw 工作区的主代理规范与相关文件中。

## 成功标准
- P0：默认 checkpoint（DEC / FACT / RISK / NEXT）进入主规范
- P1：Recall 触发条件与最小输出格式进入主规范
- P2：Writeback 分层规则明确落入主规范/记忆规则文件
- P3：Dream / consolidation 的升级口径进入 heartbeat 或记忆规则
- P4：形成一份简洁的总纲，说明整套记忆驱动工作流如何运转
- 改动已写入文件并提交 git commit

## 失败条件
- 只讨论，不落文件
- 改动散落，没有统一口径
- 没有 commit

## 分阶段计划
- [complete] Phase 0: 建立计划文件，盘点当前相关文件与约束
- [complete] Phase 1: 落 P0（checkpoint 默认化）
- [complete] Phase 2: 落 P1（Recall 触发机制）
- [complete] Phase 3: 落 P2（Writeback 分层）
- [complete] Phase 4: 落 P3（Dream / consolidation 升级规则）
- [complete] Phase 5: 落 P4（总纲收口 + 一致性检查）
- [in_progress] Phase 6: git commit + 向用户汇报

## 当前决策
- 先改规则文件（AGENTS.md / HEARTBEAT.md / memory-system）而不是先改脚本
- 先做“流程钩子与口径统一”，后续再考虑代码化/自动化

## 错误记录
| 时间 | 错误 | 尝试 | 处理 |
|---|---|---|---|


<!-- WORKFLOW_TRACE_START -->
## Workflow Trace
- trace_file: /root/.openclaw/workspace-general-agent/tasks/workflow-traces/继续推进记忆驱动工作流-接下来做-planning-联动和-checkpoint-提醒-01.json
- task: 继续推进记忆驱动工作流，接下来做 planning 联动和 checkpoint 提醒
- goal: 让 task_plan/progress/trace 真联动，并能自动提示 checkpoint
- task_state: continuation
- writeback_layers: (none)
- verify: {}
<!-- WORKFLOW_TRACE_END -->
