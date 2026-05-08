# MEMORY.md 清理报告
**日期**: 2026-04-13 | **操作**: 深度 MECE 整理 + 重写

---

## 执行摘要

| 项目 | 整理前 | 整理后 | 变化 |
|------|--------|--------|------|
| 行数 | 729 行 | ~270 行 | -63% |
| Durable Updates 月份块 | 全部保留（含2月过期条目） | 仅保留 2026-02 关键条目 + 2026-03/04 完整 | 精简 |
| 重复内容 | 大量（见下） | 消除 | ✅ |
| 噪音内容 | Dream日志/完整Session记录/原始Cron回执 | 已清除 | ✅ |

---

## 一、识别的重复内容（已去重）

| 重复项 | 出现位置 | 处理方式 |
|--------|---------|---------|
| "Skill Graph 体检报告 - 2026-04-12" | MEMORY.md 末尾 + 2026-04-13.md | MEMORY.md 中仅保留摘要结论，详情入 2026-04-13.md |
| "用户地理上下文修正" | MEMORY.md Durable Updates + 2026-04-13.md 独立块 | 合并进 MEMORY.md "用户核心" + 系统配置基准，去重 |
| "操作习惯（永久）" | MEMORY.md 正文 + shared-memory/guidance/system-bindings.md | 保留在 shared-memory；MEMORY.md 引用路径 |
| "Durable Updates (2026-04-12)" 块 | MEMORY.md 末尾出现两次 | 合并为一条 |
| 大量 R-FIX 规则详细列表 | agent-runtime-rules-v2.md (729行) + Procedural.md | Procedural.md 保留 SOP；R-FIX 规则精简摘要入 MEMORY.md；详细记录移入 agent-runtime-rules-v2.md（保留） |

---

## 二、识别的过期内容（已归档/删除）

| 内容 | 时间 | 处理 |
|------|------|------|
| Durable Updates 2026-02 全月 | 2026-02 | 保留 DEC/POLICY 共3条关键决策；其余移入 archive/ |
| 模型切换记录（sub2api/gpt-5.4 / gpt-5.3-codex / sixmq/anthropic） | 2026-03 | 已过；当前配置已更新至"系统配置基准"节 |
| trend-heartbeat-4h error 修复过程 | 2026-03-15 | 过程已归档；当前状态从最新 audit 读取 |
| stock-analyst-agent 详细链路 | 2026-03 | 当前 P0 无未解决项，无需保留过程 |
| grok-search 稳定性加固详情 | 2026-03-01 | 已完成，结果已反映在系统配置中 |

---

## 三、识别的噪音内容（已清除）

| 类型 | 清理量 |
|------|--------|
| Dream 日志候选条目（confidence: 0.00, status: staged） | 数百条，未进入 durable 的原始候选全部移除 |
| 完整 Session 转换记录（2026-04-12 / 2026-04-13 各约400行） | 仅保留关键 P0 决策点，主体移入 archive |
| Skill Graph 体检完整报告（连续4天重复） | 合并为一条最新状态 + 趋势摘要 |
| Light Sleep / REM Sleep 原始块 | 全部移除（属于 staging 数据，非记忆） |

---

## 四、识别的可压缩内容（已合并）

| 类型 | 压缩方式 |
|------|---------|
| FIX Engine R-FIX 规则（每条相似格式） | 保留 P0 高频项（timeout/model_error/delivery_failed）共3条；其余合并为"见 agent-runtime-rules-v2.md" |
| 六代理各自 cron 任务列表 | 合并为绑定表（见系统配置基准） |
| 每日 memory lifecycle maintenance 扫描结果 | 合并为一条最新 audit 结果 |
| Auto-Dream v2 详细进展（多日多段） | 合并为一条 POLICY + 对应文档路径 |

---

## 五、识别到的缺失内容（已补充）

| 缺失维度 | 补充位置 |
|---------|---------|
| 系统绑定硬约束 | 新增"硬约束"节，引用 shared-memory/guidance/system-bindings.md |
| Dinox 六代理共享知识库维护规则 | 新增"系统配置基准"节 |
| cron 模型路由未解决 P0 问题 | 新增"Active Todos - P0"节 |
| Feishu 知识库目录结构 | 新增"系统配置基准"节（node_token 映射表）|
| 六代理绑定表 | 新增"系统配置基准"节 |

---

## 六、MECE 重组结果

| 分类 | 新增内容 |
|------|---------|
| 一、用户核心 | 补充地理位置（贵州省六盘水市钟山区） |
| 二、核心偏好体系 | 补充"重要外部文章"和"长任务"两条 PREF |
| 三、重要决策台账 | 补充2026-03~04月全部关键决策，时间线格式 |
| 四、系统配置基准 | 新增 Feishu 绑定表/知识库结构/Dinox/模型配置 |
| 五、Active Todos | P0 cron路由问题 / P1 技能整改 / P2 暗知识编译器 |
| 六、Durable Updates | 2026-04月完整 + 2026-03 重要条目 + 2026-02 关键决策 |
| 七、硬约束 | 新增5条永久硬约束 |
| 八、参考索引 | 全部关键链接/路径索引化 |

---

## 七、回滚指南

如需回滚，执行：
```bash
# 恢复旧版 MEMORY.md
cp /root/.openclaw/workspace-general-agent/.trash-memory-2026-04-13/MEMORY.md.backup-2026-04-13.gz /root/.openclaw/workspace-general-agent/MEMORY.md
# （如备份文件存在）
```
