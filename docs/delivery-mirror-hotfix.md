# delivery-mirror 重复投递热修复维护说明

## 背景

2026-04-12 排查发现：当前会话里出现两类“看起来重复”的现象：

1. **上层内容重叠**：过程播报与最终总结都对用户可见，造成语义重复。  
2. **底层镜像重复**：OpenClaw 在正常 `routeReply` 路径中，会把已正常投递的 assistant reply 再以 `provider=openclaw, model=delivery-mirror` 形式镜像写入 transcript。

第二类不是猜测，已有代码与日志证据：
- `/usr/lib/node_modules/openclaw/dist/route-reply-BmBJtCw5.js`
- `/usr/lib/node_modules/openclaw/dist/deliver-BA26RCnu.js`
- `/usr/lib/node_modules/openclaw/dist/transcript-BU7nLxj8.js`

## 根因

`routeReply()` 在正常 reply 路径默认传入：

```js
mirror: params.mirror !== false && params.sessionKey ? { ... } : void 0
```

下游 `deliverOutboundPayloadsCore()` 在投递成功后调用：

```js
appendAssistantMessageToSessionTranscript(... model: "delivery-mirror")
```

这会让同一条 reply 同时存在：
- 正常 assistant message
- 一条 `delivery-mirror` assistant transcript message

在部分聚合展示、诊断日志、镜像通道或 UI 层，容易被误认成重复投递，甚至形成真实重复。

## 当前热修复策略

**只关闭正常 `routeReply` 的 transcript mirror。**

也就是把：

```js
mirror: params.mirror !== false && params.sessionKey ? { ... } : void 0
```

改为：

```js
mirror: void 0
```

### 为什么只改这一处
- 不直接删除 `transcript-BU7nLxj8.js` 的 `delivery-mirror` 支持，避免误伤其他可能依赖 mirror 的主动发送/插件链路。
- 不改 `message.send` 外发路径，避免影响显式主动消息发送。
- 只收口“普通 assistant reply → routeReply → mirror transcript”这一条最明确的问题链路。

## 维护脚本

脚本位置：

```bash
/root/.openclaw/workspace-general-agent/scripts/fix_delivery_mirror.py
```

支持命令：

### 查看状态

```bash
python3 scripts/fix_delivery_mirror.py status
```

### 应用补丁

```bash
python3 scripts/fix_delivery_mirror.py apply --restart-hint
```

### 校验补丁

```bash
python3 scripts/fix_delivery_mirror.py verify
```

### 回滚补丁

```bash
python3 scripts/fix_delivery_mirror.py revert --restart-hint
```

## 备份位置

自动备份目录：

```bash
/root/.openclaw/workspace-general-agent/archive/delivery-mirror-hotfix/
```

## 重启方式

当前环境 `systemd --user` 不可用，因此优先采用：

```bash
openclaw gateway run --force --cli-backend-logs
```

如果服务模式可用，也可用：

```bash
openclaw gateway restart
```

## 验证标准

### 文件级验证

`verify` 输出需满足：
- `state=patched`
- `has_new=yes`
- `has_old=no`

### 运行态验证

1. 新网关 PID 已接管。  
2. 当前会话再发一条普通 reply，不应再额外出现同内容的 `delivery-mirror` 镜像重复。  
3. 用户侧不再看到“短句被重复发一次”的现象。  

## 限制

这是 **runtime hotfix**，不是 OpenClaw 正式配置项：
- npm 升级 OpenClaw 后，`/usr/lib/node_modules/openclaw/dist/...` 可能被覆盖
- 覆盖后需重新运行 `apply`

因此本方案的定位是：
- **短期：先止血**
- **中期：通过脚本把 hotfix 变成可重放维护动作**
- **长期：等上游支持正式开关，再迁回配置化方案**

## 建议后续

1. 给这个脚本加一个 cron/healthcheck 检查项，检测 npm 升级后补丁是否失效。  
2. 后续继续收口“低增量过程播报”问题，避免内容层面的重复。  
3. 若上游未来支持 `reply.mirror=false` 或等价 schema，迁移到正式配置项。  
