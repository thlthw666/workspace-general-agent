# Growth-Log.md - general-agent 进化日志

## 2026-04-30 自我批判：我有这个版本，但没用好

### 核心问题
- **skill-governor**：45个脚本，只用过1个（查帮助）
- **OpenClaw 4.27 的功能**：大部分闲置
- **错误**：有武器但当它是废铁

### 应该用但没用的功能

| 功能 | 价值 | 我为什么没用 |
|------|------|-------------|
| decompose_task | 高（自动分解任务） | 不知道用它 |
| compress_context | 高（节省token） | 不知道它的存在 |
| optimize_cost | 高（省钱） | 从没想过优化成本 |
| shadow_metrics | 中（运行时监控） | 不知道怎么用 |
| promote_patterns | 高（模式晋升） | 不知道它的价值 |

### 根因
1. **不知道技能的价值**：看了 SKILL.md 但没执行
2. **没有任务分解习惯**：直接执行，不先规划
3. **没有成本意识**：只管效果，不管成本

### 改进承诺
- 复杂任务（>5步）必须先用 skill-governor 分解
- 每周检查一次 shadow_metrics
- 每次任务前问：要不要用 skill-governor？

---

## 历史记录

### 2026-04-30 配置管理闭环建立
- 运行 `openclaw doctor` 记录基准
- 保存到 Memory V2
- Evolution-Rules.md 新增第6条铁律

### 2026-04-29 微信文章读取铁律
- 规则：mp.weixin.qq.com → wechat-reader
- 违反3次后建立规则
