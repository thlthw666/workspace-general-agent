---
name: article-card-to-bitable
description: Extract an article link into one high-density knowledge card and write it to the fixed Feishu Bitable table. Strong trigger: when the user sends any article link and says “萃取”, “提炼”, “抽卡”, “入多维表格”, or类似表达，优先使用本技能；对微信公众号链接（`mp.weixin.qq.com`）必须调用 `wechat-reader` 抓正文，再按“知识晶体炼金术士 v4.0”生成唯一知识卡片，并写入飞书多维表格 `MUo2b8dUraIN41szXhQcMPtznFd / tblnciGf7pyQNLLU / vew4IBKRrW`.
---

# Article Card To Bitable

## Overview

把文章链接变成 1 条可入库的知识卡片记录。微信公众号正文必须调用已安装的 `wechat-reader`；卡片归一化和字段映射交给本技能自带 Python 脚本处理。

## Routing priority

如果用户消息同时满足下面两项，直接命中本技能：

- 出现文章链接（尤其 `http(s)://`、`mp.weixin.qq.com`）
- 同时出现“萃取 / 提炼 / 抽卡 / 入表 / 入多维表格”之一

不要先走泛化网页总结流程；这类请求默认就是“抓正文 → 生成 1 张卡片 → 写 Bitable”。

## Fixed target

- app_token: `MUo2b8dUraIN41szXhQcMPtznFd`
- table_id: `tblnciGf7pyQNLLU`
- view_id: `vew4IBKRrW`
- 详细字段映射：读 `references/target-bitable.md`
- 提示词模板：读 `references/knowledge-crystal-prompt.md`

## Workflow

### 1) 提取正文

先判断链接类型：

- **微信公众号**：始终调用 `wechat-reader`，不要先试 `web_fetch` 或 browser。
  - 命令：`node ~/.openclaw/skills/wechat-reader/main.js read "<URL>"`
  - 产物里优先取：标题、作者、公众号名、发布时间、摘要、Markdown 正文、图片列表。
- **其他文章链接**：优先 `web_fetch`；页面必须渲染时再用 browser。

保留以下元信息，后面都要传给脚本：

- `article_title`
- `article_url`
- `published_time`
- `article_markdown`

### 2) 生成唯一知识卡片

把 `references/knowledge-crystal-prompt.md` 中的 `{{USER_INPUT_TEXT}}` 替换为正文 Markdown，然后二选一：

- **默认**：直接用当前模型生成卡片。
- **批处理/脚本化**：运行：
  - `python3 scripts/extract_cards.py extract --input article.md --prompt-file references/knowledge-crystal-prompt.md --article-title "..." --article-url "..." --published-time "..." --output result.json`

硬约束：

- 只产出 **1** 张卡片。
- 卡片必须以 `【` 开头。
- 不要附加解释、前言、总结。

### 3) 归一化为 Bitable 字段

把卡片文本交给脚本：

```bash
python3 scripts/extract_cards.py parse-card \
  --card-file card.md \
  --article-title "标题" \
  --article-url "https://..." \
  --published-time "2026-03-13" \
  --output record.json
```

脚本会输出：

- `card_type`
- `title`
- `summary`
- `highlights`
- `knowledge_links`
- `published_time_ms`
- `bitable_fields`

### 4) 写入飞书多维表格

用 `feishu_bitable_app_table_record.create` 写入固定表，不要改 app/table：

- `文本` ← `title`
- `单选` ← `已提炼`
- `日期` ← `published_time_ms`
- `卡片类型` ← `card_type`
- `核心内容摘要` ← `summary`
- `数据/案例/观点精华` ← `highlights`
- `知识网链接 (求道/求适/求计/求通)` ← `knowledge_links`
- `原文链接` ← `article_url`

若写入返回授权错误、`awaiting_authorization=true`、或作用域不足，直接告诉用户当前卡在授权，不要假装已入库。

### 5) 对用户回复

只回 **1 句话**：

- 成功：说明已完成抓取/提炼/入库。
- 失败：说明卡在哪一步（抓取失败 / 解析失败 / 授权失败 / 写表失败）。

## Notes

- 单篇文章默认只写 1 条记录；除非用户明确要求批量拆卡。
- `附件` 字段默认不写；只有用户明确要保存原文文件或截图时再处理。
- 如果模型输出缺少 `知识网链接`，照常写入其它字段，但保留空字符串，不要编造。
- 如果缺发布日期，`日期` 可退化为抓取当天北京时间 00:00 的毫秒时间戳。
