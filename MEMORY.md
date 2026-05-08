# MEMORY.md - general-agent 长期记忆

## 核心偏好
- **用户**: 石头哥 | **时区**: Asia/Shanghai (GMT+8) | **位置**: 贵州省六盘水市钟山区
- **风格**: 直接、靠谱、追求效率；重要材料认真学习+深度分析+可落地借鉴
- **身份**: 汤子
- **模型**: ccvibe/claude-sonnet-4-5-20250929 (主力) / codexapis/grok-4.20-0309-non-reasoning (轻量任务)

## 进行中的项目
- **六代理元反思规则落地**: 2026-05-02 正在推进，已完成 AGENTS.md 同步，待验证实测效果

## 重要决策

### 系统配置
- **Feishu AppId**: cli_a90f0d73447bdcb3
- **知识库 space_id**: 7490459105528561667
- **文档默认 folder**: DJ9WfQRWulkwIxdeUqqcKDvunDb
- **Feishu 路由**: fail-closed（未命中 binding 时显式失败，不回退默认 agent）
- **热点巡检**: 只由 trend-agent 发送，主代理不重复

### Cron 任务
- **2026-04-30**: 合并 6 个独立维护任务为 1 个综合任务 (`general-agent-daily-maintenance-combined`)
- **模型路由**: heartbeat/轻量任务用 codexapis/grok-4.20-0309-non-reasoning
- **已知无效**: sixmq/anthropic (403)

### Dinox 共享知识库
- **正式盒**: 019d3dd9-30ce-76c1-9597-af7ef984be61
- **待审盒**: 019d700b-1161-77a2-bf37-67c4a046014e

### 关键 ID
| 用途 | ID |
|------|-----|
| 石头哥 Feishu open_id | ou_272fe1aafc03cddaefb8a3706c67bd71 |
| 看板 app_token | QamdbgHdzahV3qs0DHocYIWEnzc |
| 看板 table_id | tblDkZqRGTNXSl82 |

### 技能系统
- **2026-05-01**: 技能清理完成（511→298个技能，优化42%）
- **Skill Policy**: 执行非纯文本任务前，先查询有没有现成 Skill
- **Capability Index**: v1.2.0，路径 `/root/.openclaw/shared-memory/capability-index.json`
- **技能变动必须同步图谱**: 安装/删除/更新技能后，建议重启 Gateway

### 批量文件操作防护（2026-05-01）
- **分批处理**: 每批≤20个文件
- **限流**: 批次间间隔≥2秒
- **上下文监控**: 每批后检查context使用率,超70%立即停止
- **spawn子代理**: 预计处理>50个文件时,必须spawn子代理

### 飞书文档交付规则（2026-05-01）
- **永久记住**: 不在对话中发送无法打开的 .md 文档
- **需要用户阅读的内容**: 必须创建飞书文档并发送链接
- **默认文档创建位置**: folder_token=DJ9WfQRWulkwIxdeUqqcKDvunDb

## 最近更新
- **2026-05-07**: 修复 2026-05-06 维护报告中的 3 个失败项（SOUL 完整性守卫、技能图谱体检、记忆进化写回），发现并**完全修复** 95 个技能文件完整性问题（✅ 所有检查通过）
- **2026-05-04**: 修复工具失败导致空响应崩溃问题（添加工具失败恢复协议 + 启用 streaming）
- **2026-05-02**: 六代理元反思规则落地中（MEMORY.md 写入约束规则已同步到所有代理 AGENTS.md）
- **2026-05-01**: 技能进化引擎上线，实现失败驱动学习
- **2026-04-30**: Cron 任务合并优化

## brain 指针
- brain/ = /root/.openclaw/brain/

## 待跟进
- [ ] cron 模型路由问题排查（2026-04-13 未解决）
- [ ] Dinox 六代理共享知识库持续归档
- [ ] Enhanced Skill Router 阈值问题修复
- [ ] API 语义搜索层实现（需要 API Key）

### wechat-reader 技能依赖误报问题（2026-05-02）
- **现象**: OpenClaw 误报 wechat-reader 缺少 1password/apple-notes/apple-reminders 依赖
- **实际**: wechat-reader 只需要 browser，文件完好无损
- **根因**: OpenClaw 依赖检测系统 bug，不是技能清理导致
- **临时方案**: 手动调用 `python3 ~/.openclaw/skills/wechat-reader/wechat_article_reader.py <URL>`
- **永久方案**: 等待 OpenClaw 官方修复依赖检测逻辑

### 工具失败恢复机制（2026-05-04）
- **触发事件**: 2026-05-04 17:19 会话崩溃，模型返回空响应（`content: []`）
- **根本原因**: 连续 3 次 `exec` 工具调用失败后，模型没有尝试替代方案，直接返回空响应
- **崩溃链路**: 
  1. 尝试 `exec` 查找日志文件（失败：目录不存在）
  2. 尝试 `exec find` 命令（失败：目录不存在）
  3. 尝试 `exec openclaw sessions list`（失败：参数错误）
  4. 返回空响应（崩溃点）
- **修复方案**:
  - ✅ 在 AGENTS.md 添加"工具失败恢复协议"（强制尝试替代方案，禁止空响应）
  - ✅ 明确"会话诊断工具优先级"（sessions_list > sessions_history > read > exec）
  - ✅ 为 main 账号启用 streaming（实时查看执行进度）
  - ✅ 记录到 MEMORY.md（避免重复）
- **教训**: 
  - 工具失败后必须尝试至少 1 个替代方案
  - 连续 2 次失败必须向用户说明情况
  - 严禁返回空 assistant turn
  - 优先使用专用工具（sessions_list），而非通用工具（exec）

### 技能图谱自查机制（2026-05-02）
- **触发事件**: 2026-05-01 技能清理后发现 wechat-reader 等技能"消失"
- **根因**: OpenClaw 依赖检测系统 bug + 技能清理后未自查
- **自查结果**: 98 个技能有问题（18 个缺 SKILL.md，80 个缺 metadata）
- **已建立机制**: 
  - 自查脚本: `/root/.openclaw/scripts/skill_health_check.py`
  - 触发条件: 技能清理后、每日维护时、技能变动后
  - 报告位置: `memory/skill-health-check.md`
  - 六代理已同步规则到 AGENTS.md
- **绕过方式**: 遇到依赖误报时，直接调用脚本 `python3 ~/.openclaw/skills/<skill-name>/<script>.py`
- **底线**: 技能清理后必须执行自查，确保留下的技能都可用
