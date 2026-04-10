# Index

> 索引层：保存可快速查找的实体 ID / URL / token / 文件路径 / message_id
> 原则：只收录高价值、跨任务复用、长期有效的实体。私密原文不直接写入。

---

## Doc Links

- https://www.feishu.cn/docx/HkMDdPzbVoQg5exhMtEcj2ANnag
  - 名称：卡片宪法 初稿
  - 日期：2026-03-13
  - 来源：MEMORY.md Durable Updates (2026-03-13)
  - 用途：知识卡片萃取技能的核心设计原则文档

---

## Folder Tokens

- DJ9WfQRWulkwIxdeUqqcKDvunDb
  - 名称：Feishu 默认云文档目录
  - 链接：https://tanghailin.feishu.cn/drive/folder/DJ9WfQRWulkwIxdeUqqcKDvunDb
  - 日期：长期有效
  - 来源：TOOLS.md
  - 用途：新生成的飞书云文档默认写入目录

---

## Bitable App Tokens

- QamdbgHdzahV3qs0DHocYIWEnzc
  - 名称：个人日程看板
  - 日期：2026-03-11
  - 来源：MEMORY.md Durable Updates (2026-03-11)
  - 用途：用户要求写入“个人任务/日程看板”时的默认目标 Bitable

---

## User / Chat IDs

- ou_272fe1aafc03cddaefb8a3706c67bd71
  - 名称：石头哥
  - 类型：Feishu open_id
  - 来源：当前主会话 / USER.md / MEMORY.md
  - 用途：用户 DM、Feishu 通知默认对象

---

## Paths

- /root/.openclaw/workspace-general-agent
  - 名称：general-agent 主工作区
  - 类型：workspace path
  - 来源：MEMORY.md System Config
  - 用途：当前代理的全局工作目录

- /root/.openclaw/shared-memory/dinox-shared-box.md
  - 名称：Dinox 六代理共享知识库唯一操作手册
  - 类型：shared doc path
  - 来源：TOOLS.md
  - 用途：Dinox 共享知识库操作规范

- /root/.openclaw/workspace-general-agent/tasks/workflow-traces/
  - 名称：workflow trace 存储目录
  - 类型：directory path
  - 来源：scripts/workflow_trace.py
  - 用途：长任务 trace 持久化与验证

---

## Cron / Task IDs

- fc7235c9-bb8e-4341-a7d4-399013127859
  - 名称：SEM-每日高价值经验写回（静默）-v3
  - 类型：cron job id
  - 来源：openclaw cron list
  - 用途：每日经验写回自动化任务

- 448a13a3-03ee-4d5f-8eeb-652790a4892d
  - 名称：memory-evolution-autopilot-v2
  - 类型：cron job id
  - 来源：openclaw cron list
  - 用途：每日记忆演化自动化任务

- 5c1a53bc-b9db-4ecc-9504-81f7b0ebc0c5
  - 名称：每日早间任务完成情况汇总（07:00）-v1
  - 类型：cron job id
  - 来源：openclaw cron list
  - 用途：每日 07:00 给石头哥发送整体任务完成情况汇总

---

## 维护规则

1. 新增实体需满足至少一条：
   - 跨任务复用
   - 长期有效
   - 查找成本高
   - 对外部系统有唯一标识作用

2. 不收录：
   - 临时调试文件
   - 一次性 message_id
   - 当天即失效的短期状态
   - 私密对话原文

3. 更新方式：
   - 优先由 Dream v2 自动提取
   - 也可在任务完成后手动追加
   - 重复实体只更新，不新增重复条目
