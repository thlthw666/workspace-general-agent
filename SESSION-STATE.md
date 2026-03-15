# SESSION-STATE

## 当前任务
Heartbeat / Cron / 汇总节奏整体整合（长任务模式）

## 当前目标
1. 修正 trend-agent 主巡检与 watchdog 的调度/投递设计
2. 按最终方案重排 general-agent 夜间任务节奏
3. 新增每天 07:00 的“整体任务完成情况汇总”
4. 清理 tech-explorer heartbeat 中的过期保活逻辑
5. 做一轮配置级回归验证

## 关键决策
- 趋势心跳的投递主体仍是 **trend-agent**
- 用户要求每天 **07:00** 收到一份整体任务完成情况汇总
- 用户不希望继续收到零碎、重复、分散的投递
- 本轮允许直接优化时间和节奏，并进入长任务模式

## 下一步
1. 设计最终 cron 时间表与改动清单
2. 修改相关 cron / heartbeat / 说明文件
3. 跑 `openclaw cron list / runs` 做回归验证
4. 向用户交付变更结果与残留风险

## 当前风险
- trend 主任务当前疑似仍指向旧 delivery 目标
- watchdog 曾超时 420 秒，必须限 scope
- 主会话 watchdog 仍在恢复观察期
- 磁盘 80% 仍在边缘阈值
