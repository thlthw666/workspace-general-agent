# 任务计划：Heartbeat / Cron 整体收口与彻底整合修复

## 目标
围绕当前 OpenClaw 的 heartbeat、trigger、cron、Feishu 投递与相关运行链路，完成三件事：
1. 盘点哪些已经修复、哪些只是表面恢复、哪些仍残留故障
2. 对未修复项做根因定位，优先收口 `trend-heartbeat-4h`
3. 在不引入新兜底脏设计的前提下，完成最小且稳定的整合修复

## 约束
- 先查根因，再修，不搞盲改
- 优先用当前运行态、日志、cron 状态、session/历史证据下结论
- 继续保持 fail-closed，不因为修 cron/heartbeat 恢复隐式兜底
- 改动必须最小化、可回滚、可验证
- 长任务按文件化协议推进：task_plan / findings / progress 持续更新

## 验收标准
- [ ] 明确 heartbeat / cron / trigger / shared_soul / memory 维护链路的当前健康状态
- [ ] 明确哪些任务已修复、哪些任务仍未修复
- [ ] 对 `trend-heartbeat-4h` 给出根因与修复动作
- [ ] 若存在磁盘 / Feishu 投递 / 模型链残留问题，明确是否需要本轮一起收口
- [ ] 完成修复后做运行态验证，并给用户清晰结论

## 阶段
1. 现状盘点（complete）
2. 残留故障定位（complete）
3. 最小修复设计（complete）
4. 实施修复（in_progress）
5. 回归验证与结论（pending）

## 当前判断（启动时）
- `openclaw-trigger.timer` 与 `logs/trigger.log` 主链路持续正常
- `shared_soul_guard`、`memory-analyze`、skill-graph remediation、一般性 memory cron 基本正常
- `trend-heartbeat-watchdog` 当前为 `ok`
- `trend-heartbeat-4h` 仍为持续 `error`，是当前首要残留项
- 工作区磁盘 80%，目前是边缘风险，不一定需要立即处置，但必须评估是否会影响后续 cron / 文档写入 / 报告生成
