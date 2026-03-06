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
