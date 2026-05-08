# validate / sync / guard / monitor 命令参考

> 模型治理生命周期的 4 个关键节点：配置校验 → 会话同步 → 故障守护 → 健康监控

---

## validate - 配置校验

**职责：** 写入前/写入时校验配置合法性

**触发词：**
- "验证模型配置"
- "检查配置是否正确"
- "校验 provider"
- "validate"

**命令格式：**
```bash
# 校验当前配置
model-governor validate

# 校验并自动修复
model-governor validate --fix

# 校验单个 agent
model-governor validate --agent tech-explorer-agent

# 校验 provider 可达性
model-governor validate --connectivity
```

**校验项：**
1. Provider 是否存在于 `models.providers`
2. Model 是否在 `provider.models[]` 中
3. 完整路径 `provider/model` 是否可解析
4. API 端点可达性（可选，需 `--connectivity`）

**输出示例：**
```json
{
  "status": "ok",
  "checks": [
    {"item": "provider:ccvibe", "status": "ok"},
    {"item": "model:ccvibe/claude-opus-4-6", "status": "ok"},
    {"item": "connectivity:ccvibe", "status": "ok", "latency_ms": 120}
  ],
  "errors": []
}
```

---

## sync - 会话同步

**职责：** 配置变更后同步到活跃 session

**触发词：**
- "同步会话配置"
- "刷新 session 模型"
- "sync sessions"

**命令格式：**
```bash
# 检查哪些 session 需要同步
model-governor sync --check

# 同步单个 agent 的所有 session
model-governor sync --agent tech-explorer-agent

# 同步所有 agent
model-governor sync --all

# 强制重启 stale session
model-governor sync --agent tech-explorer-agent --force-restart
```

**同步策略：**
- `notify`：只记录，不操作
- `mark`：标记 stale，下次消息时刷新
- `restart`：立即删除 session 文件（默认）

**输出示例：**
```json
{
  "agent": "tech-explorer-agent",
  "total_sessions": 15,
  "stale_sessions": 3,
  "synced": 3,
  "strategy": "restart"
}
```

---

## guard - 故障守护

**职责：** 运行时监控模型调用，自动 fallback

**触发词：**
- "启动故障守护"
- "监控模型调用"
- "自动 fallback"

**命令格式：**
```bash
# 启动守护进程（后台运行）
model-governor guard start

# 停止守护进程
model-governor guard stop

# 查看守护状态
model-governor guard status

# 查看最近故障
model-governor guard failures --last 24h
```

**监控故障类型：**
1. `timeout`：请求超时 >30s
2. `auth_failed`：401/403 错误
3. `model_not_found`：404 错误

**自动处理：**
- 记录到 `logs/model-failover.log`
- 自动切换到 fallback 模型
- 通知用户（可选）

---

## monitor - 健康监控

**职责：** 监控所有 session 健康状态，主动发现卡住的 session

**触发词：**
- "查看 session 健康状态"
- "检查卡住的会话"
- "monitor sessions"

**命令格式：**
```bash
# 查看所有 session 健康状态
model-governor monitor

# 诊断单个 session
model-governor monitor --session-id <uuid>

# 查看异常 session
model-governor monitor --status stuck

# 自动修复异常 session
model-governor monitor --auto-fix
```

**异常状态：**
- `silent`：最后活动 >5min，无响应
- `stuck`：有 tool call，但无 tool result
- `error`：有错误，但未回传给用户

**输出示例：**
```json
{
  "total_sessions": 42,
  "healthy": 38,
  "silent": 2,
  "stuck": 1,
  "error": 1,
  "details": [
    {
      "session_id": "ebc06675-c028-4c39-81db-ebf44f790627",
      "agent": "tech-explorer-agent",
      "status": "stuck",
      "last_activity": "2026-04-20T12:56:52.978Z",
      "stuck_at": "tool_call:read",
      "suggestion": "restart session"
    }
  ]
}
```

---

## 集成到现有命令

### switch 命令自动集成
```bash
# 执行 switch 后自动调用 validate + sync
model-governor switch --agent tech-explorer-agent --model ccvibe/claude-opus-4-6

# 等价于：
# 1. model-governor validate --agent tech-explorer-agent
# 2. model-governor switch --agent tech-explorer-agent --model ccvibe/claude-opus-4-6
# 3. model-governor sync --agent tech-explorer-agent
```

### heartbeat 自动集成
```bash
# 每次 heartbeat 自动执行 monitor
# 发现异常 session 时，主动通知用户
```

---

## 故障排查

### 问题 1：validate 报错 "provider not found"
**原因：** `openclaw.json` 中没有该 provider
**解决：** 先用 `add-model` 添加 provider

### 问题 2：sync 后 session 仍用旧模型
**原因：** session 文件未删除，或 gateway 未重启
**解决：** 使用 `--force-restart` 强制重启

### 问题 3：guard 未自动 fallback
**原因：** 守护进程未启动，或日志监听失败
**解决：** 检查 `model-governor guard status`

### 问题 4：monitor 报 "session file corrupted"
**原因：** session jsonl 文件格式错误
**解决：** 删除该 session 文件，让系统重建
