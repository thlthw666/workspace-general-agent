# Learnings Log

Captured learnings, corrections, and discoveries. Review before major tasks.

---

## 2026-03-07 - 长文档维护要走分片归并，不要单体膨胀
- 场景：用户希望长期维护约 50 万字超长文档，并把零碎记录持续整理进去。
- 学到：可持续方案不是把所有内容硬塞进一个文件，而是“主索引 + 分片文档 + 锚点/目录 + Git 历史 + 增量归并流程”。
- 原因：单体文档会在检索、冲突、回滚、结构演化上迅速失控。
- 以后默认：先设计 ingest → classify → shard append → review diff → publish 的链路，再谈具体编辑器。

## 2026-03-07 - Dinox 接入应先做只读桥，再考虑写回整合
- 场景：评估 Dinox CLI 与 Agent/OpenClaw 联动。
- 学到：Dinox 最适合先作为“知识接口层”接入，优先用 `note search --limit/--offset/--fields`、`graph`、`mcp` 做只读查询，不要一上来就做写回耦合。
- 原因：分页、字段裁剪、图谱查询、MCP 都很适合 Agent 检索；而写回会立刻引入权限边界、脏写、同步冲突问题。
- 以后默认：先做 read-only PoC，再决定是否开放 create/update。

## 2026-03-08 - 长耗时分析任务先回进度，不要闷头做完再发
- 场景：用户要求仔细分析微信文章中的 fast 模式能否在 sub 服务调用；我完成了抓取、实测、飞书写报告，但中间没有及时回一句进度，导致用户体感像“没回复”。
- 学到：研究型任务只要预计超过 1 到 2 分钟，就应该先发占位进度，再继续深挖。
- 原因：用户在聊天界面感知的是回复时延，不是我后台已经做了多少事。
- 以后默认：先回“我在跑实测/在写报告，稍后给你链接”，再做完整交付。

## 2026-03-08 - 错误型 toolResult 可能毒化 transcript，400 后不要在原会话硬续
- 场景：投资代理使用 `zhongzhuan/aws.amazon/claude-opus-4-5:once` 时，`web_fetch` 返回 `isError=true` / `This operation was aborted`，随后模型立即 `400 Improperly formed request`；同一 session 后续追问继续 400。
- 学到：部分 provider 对错误型 toolResult 的续写容错很差，可能直接把当前 transcript 判成 malformed。
- 原因：工具层异常没有被安全封装，错误上下文直接进入 provider 续写链。
- 以后默认：一旦出现 `400 Improperly formed request` 且前一步是错误型 toolResult，直接切新 session 重跑；同时将工具错误先转换成稳定文本摘要，再交给模型继续。

## 2026-03-08 - smallai Grok 上游模型名不能只看请求名
- 现象：`smallai` 同一 provider key 下，请求 `grok-4.1-fast / mini / expert` 虽然返回 200，但响应里的 `model` 字段分别落到 `grok-3 / grok-4-1-thinking-1129 / grok-4`。
- 结论：对聚合/代理型 provider，不能因为 200 就认定命中了目标模型；必须同时核验响应体 `model` 字段。
- 处置：配置层只保留经回包验证最接近目标的 `grok-4.1-thinking`，其余错配项从 OpenClaw provider 列表移除。

## 2026-03-08 - 修技能冲突时优先保留全局技能修复
- 场景：用户要求修复已安装技能，同时提醒“全局技能和专有技能冲突，保留全局的修复”。
- 结论：当全局 skills 目录与专有/历史副本冲突时，应以 `/root/.openclaw/skills` 的全局目录为准；修复优先落在全局目录，避免把旧副本或专有包装层误当主版本。
- 应用：本次 `tavily-search` 修复采用全局目录补全，不回写旧工作区副本。

## 2026-03-16 - Cron 完成态要同时满足“动作完成”和“交付格式正确”
- 场景：`memory-lifecycle-daily-cleanup` 已执行脚本并写入当日记忆，但最终只返回 `NO_REPLY`，被上层判定成“只有确认，没有完成任务”。
- 学到：cron 任务不能只看内部动作成功，还要核对最终回执是否符合调度器/调用方约定。
- 原因：外层系统看的是整轮完成态，不是我心里知道已经做了哪些步骤。
- 以后默认：先核验脚本成功 + 文件已追加，再严格按任务要求输出 `NO_REPLY` 或错误摘要；若被要求补跑，就重新执行并再次落盘，别拿上次结果当完成态。

## 2026-03-16 - 已明确归属给 trend-agent 的热点巡检，主代理必须静默
- 场景：用户已明确要求“热点巡检内容只由 trend-agent 推送”，但主代理仍在 Feishu DM 中重复发送了热点摘要。
- 学到：一旦用户已经明确指定通知归属代理，主代理就不能因为看到上下文、回复链或内容相关而顺手转推。
- 原因：这类错误本质不是信息错误，而是路由错误，会直接制造重复打扰。
- 以后默认：凡属 trend-agent 的热点巡检/日报/摘要，主代理默认不发；除非用户再次明确点名让主代理转述或总结。

## 2026-03-17 - model governor dry-run 不应输出完整配置
- 场景：`openclaw-model-governor` 的 `--dry-run` 初版直接打印完整配置 JSON。
- 风险：配置中含 provider apiKey，容易在日志/终端输出中泄漏敏感信息。
- 修正：`apply_write()` 的 dry-run 改为只输出“已生成新配置但未写入”，不再打印整份配置。
- 规则：今后涉及配置文件的 dry-run，一律输出摘要，不输出完整敏感配置。
