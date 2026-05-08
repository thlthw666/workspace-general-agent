tags: [memory, lifecycle:P0]
lifecycle: P0

# 错误模式库 - 失败驱动学习

> 本文件记录重复出现的失败模式，用于驱动技能进化。
> 格式：## [日期] 错误类型 + 描述 + 根因 + 正确做法

---

## [2026-05-01] 微信文章直接用 browser 而非 wechat-reader

**失败场景**：
用户要求阅读微信文章时，直接调用 browser 工具而非专用的 wechat-reader 技能。

**根因**：
- 没有执行"资产优先"检查
- URL 模式匹配未触发技能推荐
- 规则在文件里但未被执行

**正确做法**：
1. 任务执行前先调用 `rule_enforcer.py` 检查
2. 识别 `mp.weixin.qq.com` 域名时强制推荐 wechat-reader
3. 记录违反次数到 metrics

**频率**：重复 3 次以上

**相关技能**：wechat-reader, browser-automation

---

## [2026-04-30] SOUL 守卫失败 - 敏感信息泄露

**失败场景**：
global-decisions.md 包含真实 API 密钥和 chat_metadata，导致 SOUL 守卫检查失败。

**根因**：
- 记录决策时未脱敏
- 没有区分"决策结论"和"执行细节"
- 缺少写入前的敏感信息检查

**正确做法**：
1. 写入共享记忆前先调用 `side_query_audit.py`
2. 只记录决策结论，不记录具体 ID/token/密钥
3. 使用占位符替代真实敏感值

**频率**：重复 2 次

**相关技能**：memory-optimizer, openclaw-mem

---

## [2026-04-29] 技能图谱超标未及时碎片化

**失败场景**：
financial-report-reading 达到 834 行仍未碎片化，导致加载缓慢、维护困难。

**根因**：
- 没有自动触发碎片化机制
- 技能图谱体检只报告不修复
- 缺少"超标 → 自动碎片化"的闭环

**正确做法**：
1. 技能图谱体检发现超标时自动触发碎片化
2. 碎片化后自动验证索引完整性
3. 记录碎片化历史到 skill-evolution-log.md

**频率**：重复 1 次（但影响大）

**相关技能**：skill-graph-auditor, skill-evolution-manager

---

## [2026-04-28] 晨报任务列表过期导致全部 unknown

**失败场景**：
morning_task_summary.py 的 KEY_JOBS 列表包含已废弃任务，导致查询结果全部显示 unknown。

**根因**：
- 任务列表硬编码在脚本里
- 没有与实际 cron 任务同步机制
- 缺少"任务变更 → 脚本更新"的通知

**正确做法**：
1. 从 `openclaw cron list` 动态获取任务列表
2. 或建立任务变更通知机制
3. 定期校验脚本配置与实际状态的一致性

**频率**：重复 1 次

**相关技能**：clawops, openclaw-admin

---

## 模板：新增失败模式

```markdown
## [YYYY-MM-DD] 错误类型简述

**失败场景**：
[具体发生了什么]

**根因**：
- [为什么会失败]
- [缺少什么机制]

**正确做法**：
1. [步骤1]
2. [步骤2]

**频率**：重复 X 次

**相关技能**：[skill-name-1], [skill-name-2]
```
