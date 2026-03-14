---
name: article-card-to-bitable
description: Use when the user sends an article link and asks to 萃取、提炼、抽卡、入库或写入飞书多维表格. Especially for article-to-knowledge workflows that must preserve evidence, logic, cases, actions, and boundaries instead of flattening everything into one summary.
---

# Article Card To Bitable

## Overview

把文章链接变成“可入知识系统”的结构化对象，不再只产 1 句摘要。

v2 目标：把 skill 从**摘要器**升级成**知识折叠器**。
默认流程是：

`正文 → 信息分型 → 六个不变量 → 卡型皮肤 → 主表 + 扩展层入库`

## 何时直接命中

如果用户消息同时满足下面两项，直接用本技能：

- 出现文章链接（尤其 `http(s)://`、`mp.weixin.qq.com`）
- 同时出现“萃取 / 提炼 / 抽卡 / 入表 / 入多维表格 / 入库”之一

不要先走泛化网页总结流程。

## 固定目标

读：`references/target-bitable.md`

当前 v2 主路径：
- App：`MUo2b8dUraIN41szXhQcMPtznFd`
- 主表：`信息主表`（`tblc4fwXuEssRPnQ`）
- 扩展层：`证据表 / 案例表 / 逻辑表 / 行动表 / 边界表`

兼容回退：
- `知识晶体库 (本体涌现版)`（`tblTMDBubZT55uiq / vewCIkf2SP`）

## Workflow

### 1) 抓正文

先判断链接类型：

- **微信公众号**：始终调用 `wechat-reader`
  - 命令：`node ~/.openclaw/skills/wechat-reader/main.js read "<URL>"`
- **其他文章链接**：优先 `web_fetch`；必须渲染时再用 browser

保留以下元信息：
- `article_title`
- `article_url`
- `published_time`
- `article_markdown`

### 2) 生成结构化知识折叠结果

提示词模板：`references/knowledge-crystal-prompt.md`

默认要求：
- 输出 **1 个 JSON 对象**，不是 markdown 卡片
- 必须保留 6 个不变量：
  - 核心判断
  - 关键证据
  - 逻辑链
  - 案例锚点
  - 行动启示
  - 边界条件
- 必须输出：
  - `info_type`
  - `card_type`
  - `three_level_tags`
  - `invariants`
  - `fold_layers`
  - `knowledge_links`

脚本调用：

```bash
python3 scripts/extract_cards.py extract \
  --input article.md \
  --prompt-file references/knowledge-crystal-prompt.md \
  --article-title "..." \
  --article-url "..." \
  --published-time "..." \
  --output result.json
```

现在默认后端是：
- `auto`：优先使用完整的 `OPENAI_API_KEY + OPENAI_MODEL`
- 若未提供完整 OpenAI 环境，则自动回退到 `openclaw agent`
- 回退默认 agent：`writer-agent`

也可显式指定：

```bash
python3 scripts/extract_cards.py extract \
  --backend openclaw-agent \
  --openclaw-agent writer-agent \
  --input article.md \
  --prompt-file references/knowledge-crystal-prompt.md \
  --output result.json
```

### 3) 归一化为 Bitable payload

```bash
python3 scripts/extract_cards.py parse-card \
  --card-file result.json \
  --article-title "标题" \
  --article-url "https://..." \
  --published-time "2026-03-14" \
  --output record.json
```

脚本会同时输出：

- `bitable_main_fields` → `信息主表`
- `bitable_extension_records.evidence` → `证据表`
- `bitable_extension_records.cases` → `案例表`
- `bitable_extension_records.logic` → `逻辑表`
- `bitable_extension_records.actions` → `行动表`
- `bitable_extension_records.boundaries` → `边界表`
- `bitable_card_fields` → `知识晶体库` 单表兼容写法
- `bitable_legacy_fields` → 旧 `数据表` 保底兼容

### 4) 写入 Feishu Bitable

优先写 v2 主路径：

1. `feishu_bitable_app_table_record.create` 写 `信息主表`
2. `feishu_bitable_app_table_record.batch_create` 分别写扩展层 5 张表

如果扩展层失败、权限不足、或用户明确要求单表模式：

3. 回退写 `知识晶体库 (本体涌现版)` 的 `bitable_card_fields`

再不行才回退旧 `数据表`。

### 5) 回复用户

只回 1 句话：

- 成功：已完成抓取、折叠、入库
- 失败：明确卡在抓取 / 模型输出 / 解析 / 授权 / 写表哪一步

## 解析原则

### 六个不变量 > 卡型皮肤

卡型只是前台皮肤，不能决定删掉哪些信息。

### 主表只放骨架

`信息主表` 只放：标题、来源、核心结论、关键信息点、可执行动作、标签、状态。

### 证据/案例/逻辑/行动/边界进扩展层

不要再把这些都塞进一个摘要字段。

## Notes

- 单篇文章默认只处理 1 个结构化对象
- 如果原文缺少某个不变量，保留空数组，不编造
- `three_level_tags` 固定格式：`一级/二级/三级`
- `知识网链接` 缺失可以留空，但不能编造
- 缺发布日期时，用抓取当天北京时间零点时间戳
