# OpenClaw 模型治理参考

## 1. 目标分型

先分清你要改的是哪一层：

1. **切换现有模型**
   - 只改 `agents.defaults.model.primary` 或 `agents.list[].model.primary`
   - 适合“把某个代理从 A 换到 B”

2. **调整 fallback**
   - 只改 `model.fallbacks`
   - 适合“主模型不稳，但不想改主路由”

3. **新增 alias**
   - 只改 `agents.defaults.models.<model-id>.alias`
   - 适合“给长模型名一个好记名字”

4. **给已有 provider 增加模型**
   - 改 `models.providers.<provider>.models[]`
   - 适合“同一个 API 源新开了新模型”

5. **新增 provider**
   - 改 `models.providers.<provider>`
   - 适合“接一个新的 API 源”

6. **自动 onboarding**
   - 输入 key / base_url / model_name
   - 自动做 `/models` + 最小请求探针 + provider/model 注册 + agent 绑定/fallback + session cleanup
   - 适合“别再手配，直接接入”

## 2. 当前环境里常见 provider 形状

```json
{
  "models": {
    "providers": {
      "sub2api": {
        "baseUrl": "https://.../v1",
        "apiKey": "...",
        "api": "openai-responses",
        "headers": {"OpenAI-Beta": "responses=v1"},
        "authHeader": true,
        "models": [
          {
            "id": "gpt-5.4",
            "name": "gpt-5.4",
            "api": "openai-responses",
            "reasoning": true,
            "input": ["text", "image"],
            "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
            "contextWindow": 200000,
            "maxTokens": 8192
          }
        ]
      }
    }
  }
}
```

## 3. 先做什么，后做什么

### 场景 A：只想换代理模型

1. 先跑：
   ```bash
   python3 skills/openclaw-model-governor/scripts/model_governor.py summary
   ```
2. 再改：
   ```bash
   python3 skills/openclaw-model-governor/scripts/model_governor.py set-agent \
     --agent general-agent \
     --model ai98/gemini-3-flash-preview \
     --cleanup-sessions main
   ```
3. 需要立即生效时再重启 gateway

### 场景 B：新增 provider

先确认 4 个变量：
- provider 名称
- `baseUrl`
- 协议类型 `api`
- token 放哪（建议环境变量）

示例：
```bash
export NEW_API_KEY='xxx'
python3 skills/openclaw-model-governor/scripts/model_governor.py add-provider \
  --provider demo \
  --base-url https://example.com/v1 \
  --api openai-completions \
  --api-key-env NEW_API_KEY
```

### 场景 C：给 provider 增加模型

```bash
python3 skills/openclaw-model-governor/scripts/model_governor.py add-model \
  --provider demo \
  --model-id my-model \
  --name "My Model" \
  --reasoning true \
  --context-window 200000 \
  --max-tokens 8192
```

### 场景 D：自动接入 + 绑定 agent + fallback

```bash
export DEMO_API_KEY='xxx'
python3 skills/openclaw-model-governor/scripts/model_governor.py onboard \
  --provider demo \
  --base-url https://example.com/v1 \
  --api-key-env DEMO_API_KEY \
  --model-name my-model \
  --bind-agent writer-agent \
  --add-fallback agent \
  --cleanup-sessions main \
  --restart
```

## 4. 风险边界

- **`openclaw config validate` 通过**，不等于 provider 一定真能调用；它只说明结构合法。
- 新 provider / 新模型接入后，最好再跑：
  ```bash
  openclaw models status --probe --plain
  ```
- 切模型不等于切能力；如果模型不支持 image / tools / reasoning，要同步检查能力声明。
- 新增 provider 时，优先克隆一个现有同协议 provider 的形状，不要凭空猜字段。
- `onboard` 的模型名匹配如果不唯一，会故意报错并列出候选；这是故意保守，不是 bug。
- session cleanup 的目标是减少旧 transcript 残留，不是删除历史证据；脚本会把旧文件改名为 `.reset.<timestamp>` 保存下来。

## 5. 推荐验收顺序

1. `summary`
2. 目标变更（`set-agent` / `set-default` / `add-provider` / `add-model` / `onboard`）
3. `validate`
4. `openclaw models status --probe --plain`
5. 必要时 `openclaw gateway restart`
6. 如果改了 agent 主模型，确认旧会话已 reset
7. 最后实际跑一次对应代理任务
