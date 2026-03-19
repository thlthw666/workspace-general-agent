# ERRORS.md

## 2026-03-07 - kimi-coding fallback invalid authentication
- 场景：主会话报错 `All models failed (2)`。
- 现象：`sub2api/gpt-5.4` 返回 503 timeout；`kimi-coding/kimi-for-coding` 返回 401 invalid auth。
- 复核：
  - `sub2api /v1/models`、`gpt-5.4`、`gpt-5.3-codex` 最小请求均 200，说明主链路是瞬时抖动，不是持续宕机。
  - `http://127.0.0.1:18899/coding/v1/models` 与 `chat/completions` 均 401 `Invalid Authentication`，说明 Kimi 本地代理/上游凭证已失效。
- 教训：fallback 不能挂一个“已知坏掉”的本地代理，否则主链路一抖就会双失效。
- 后续：
  1. 移除或修复 `kimi-coding` fallback。
  2. 为 general-agent 增加稳定备用模型。
  3. 建立 provider 健康探测，定期打最小请求而不是只看 `/models`。

## 2026-03-07 - stock-analyst-agent zhongzhuan tool-loop malformed request
- 场景：投资代理报 `400 Improperly formed request. (request id: 20260307124206171671988GPTv4fRp)`。
- 直接证据：失败会话 `659c96d9-01bc-4b70-a344-3e3ea1bb2729.jsonl` 显示：
  1. `zhongzhuan/aws.amazon/claude-opus-4-5:once` 成功输出 `toolUse(web_fetch)`；
  2. `web_fetch` 返回 403/SECURITY NOTICE 型 toolResult；
  3. 下一轮 assistant 续写立即 400；
  4. 之后同 session 的“继续”和新链接再次立即 400。
- 结论：更像是 `zhongzhuan + openai-completions + 工具调用续写` 的会话格式兼容性问题，且错误型 toolResult 可能是高风险触发器；不是普通内容问题。
- 关联背景：stock agent 历史 fallback `zhongzhuan-stock/claude-sonnet-4-6` 还存在 `custom.input_schema invalid`，说明该代理目前 provider 兼容性不足。
- 建议：
  1. 投资代理主链避免继续依赖 zhongzhuan 的复杂 tool loop；
  2. 将需要工具调用的任务切到已验证稳定的模型/provider；
  3. 失败后直接 reset 新 session，不要在同一坏 transcript 上继续。

## 2026-03-08 - openclaw gateway restart 在当前主机失败
- 场景：为新增 provider 变更尝试执行 `openclaw gateway restart`。
- 现象：CLI 返回 `systemctl --user unavailable: Failed to connect to bus: No medium found`。
- 结论：该环境不能依赖 `systemd --user` 管理网关；需按既有策略改走前台 `openclaw gateway run --force` 或其他受控 supervisor 方案。
- 备注：当前已有 `openclaw-gateway` 进程在 18789 端口运行，直接 kill/restart 会影响在线会话，变更前应确认维护窗口。

## 2026-03-14 - article-card-to-bitable extract 缺少 API key
- 场景: 第二篇真实文章 A/B 验收时，直接调用 `scripts/extract_cards.py extract`
- 现象: 报错 `缺少 API key：请传 --api-key 或设置 OPENAI_API_KEY`
- 影响: 自动“抓正文 → 调模型折叠”链路在当前环境不能直接自跑，需手动提供模型输出或补环境变量
- 后续: 给该 skill 增加 provider/env 检查与更清晰的 fallback 提示
- 2026-03-19 | model-governor --restart 在无 systemd 环境下不等于真正重启网关 | 现象：provider/agent 配置写入成功，但运行态新 session 仍沿用旧模型；日志出现 `Gateway service disabled`、`systemd user services are unavailable`。处理：在容器/无 systemd 环境下，不能把 `--restart` 当作生效保证，需额外执行前台网关重启或显式运行态验证。
