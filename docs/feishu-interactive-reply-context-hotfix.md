# Feishu interactive-card reply context hotfix

## 目标
修复这类问题：用户在 Feishu 中“回复一张 interactive card”时，新的用户消息正文被 reply context 污染，导致：
- 被回复内容被额外塞入 user 正文
- `Conversation info / Replied message / Sender ...` 包裹块放大污染
- 在某些场景下出现整段回答重复两遍

## 已确认根因链
1. Feishu 入站解析：`monitor-CSBp_cwj.js`
2. quoted message 获取：`getMessageFeishu()`
3. 对 interactive card，quotedContent 正常只会解析成 `[Interactive Card]` 或卡片 markdown，不是重复源本身
4. 通用 inbound 包装层：`reply-Dc-Y3T7i.js` 会把 `ReplyToBody` 进一步包装为：
   - `Conversation info (untrusted metadata)` 中 `has_reply_context`
   - `Replied message (untrusted, for context)` JSON block
5. 对 interactive card 来说，这条额外 `ReplyToBody` 注入没有收益，反而会放大 Feishu 侧 reply 展开的污染

## 最小补丁
文件：`/usr/lib/node_modules/openclaw/dist/monitor-CSBp_cwj.js`

原逻辑：
```js
ReplyToBody: quotedContent ?? void 0,
```

新逻辑：
```js
ReplyToBody: quotedMessageInfo?.contentType === "interactive" ? void 0 : quotedContent ?? void 0,
```

## 补丁效果
- interactive card reply：
  - 保留 `ReplyToId`
  - 保留 `buildFeishuAgentBody()` 的最小 inline 预览（例如 `[Replying to: "[Interactive Card]"]`）
  - 不再把 `ReplyToBody` 传给通用 inbound metadata 包装层
- 普通 text/post quote：保持原样

## 共享范围
该补丁位于共享 OpenClaw runtime 路径，对以下代理统一生效：
- general-agent
- stock-analyst-agent
- writer-agent
- tech-explorer-agent
- cognitive-agent
- trend-agent

## 维护脚本
- `scripts/fix_feishu_interactive_reply_context.py`
  - `status`
  - `apply`
  - `verify`
  - `revert`

## 仍需运行态验证
该补丁解决的是：
- OpenClaw 侧对 interactive reply 的二次 reply-body 注入

它**不能保证** Feishu 平台本身不会在 `parsed.text` 里预展开冗余文本。
如果补丁后仍有重复，需要继续检查：
- `parseMessageContent(content, "text")` 直接吞入的 `parsed.text`
- Feishu webhook 原始 text payload 是否已经带重复

## 建议验收用例
1. 发送一张 interactive card
2. 用户点击“回复”并输入短文本（如：`你是什么模型生成的`）
3. 观察新入站 user message：
   - 不应再出现 `Replied message (untrusted, for context)` 里携带 card body
   - 不应再出现因 OpenClaw reply-context 包装导致的额外重复放大
4. 若仍重复，继续抓 webhook 原始 `message.content.text`
