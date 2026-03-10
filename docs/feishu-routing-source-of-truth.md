# Feishu 路由真相源约定

## 一句话结论

**Feishu 路由唯一真相源：根级 `bindings[]`。**

不要把路由信息分散写在多个层级。

---

## 当前结论

### 1. 真正生效的路由源
- 生效路由源：**根级 `bindings[]`**
- 典型形态：

```json
{
  "agentId": "general-agent",
  "match": { "channel": "feishu", "accountId": "main" }
}
```

### 2. `accounts.*` 的职责
- `channels.feishu.accounts.*` 只负责：
  - `appId`
  - `appSecret`
  - `verificationToken`
  - `encryptKey`
  - 账号级工具/群聊/渲染等配置
- **不再承担长期路由职责**

### 3. `channels.feishu.agent` 的状态
- 已确认：**不是正式 schema 字段**
- 已确认：**不是 Feishu 插件的正式路由键**
- 可以删除，不应作为长期配置保留

---

## 一个容易误判的点

历史上，删除 `channels.feishu.agent` **并不等于** 关闭隐式回退。

根因在全局路由器里：
- 优先 `agent.default=true`
- 否则取 `agents.list` 第一项

但当前已经补上 **Feishu fail-closed** 逻辑：
- 只要该 channel 存在 Feishu 绑定
- 如果本次请求未命中任何 binding
- 就会直接报错：`No route binding matched for channel=feishu accountId=...`
- **不再回退到默认 agent / `agents.list` 第一项**

因此现在的真实语义是：
- **Feishu：已改为严格按 `bindings[]` 路由，未命中即失败**
- **其他 channel：仍保持原有 default fallback 语义**

---

## 新增/修改 Feishu 账号的正确姿势

### 步骤 1：配置账号凭证
在 `channels.feishu.accounts.<accountId>` 下写凭证和账号级参数。

### 步骤 2：补路由绑定
在根级 `bindings[]` 增加：

```json
{
  "agentId": "<target-agent>",
  "match": {
    "channel": "feishu",
    "accountId": "<accountId>"
  }
}
```

### 步骤 3：回归验证
至少验证这 4 项：
1. `openclaw gateway health`
2. 当前账号 DM 是否命中目标 agent
3. `feishu_doc` 是否可读写
4. `feishu_bitable_*` 是否正常

---

## 禁止事项

### 不要做
- 不要把 `accounts.*.agent` 当长期真相源
- 不要恢复 `channels.feishu.agent` 作为默认路由层
- 不要以为“删了 top-level agent”就等于没有 fallback

### 要做
- 所有 Feishu account 必须有对应根级 `bindings[]`
- 路由与凭证分离
- 每删一层旧配置，都做一次网关 + 业务回归

---

## 推荐治理方向

### 已完成
- 删除 `channels.feishu.accounts.main.agent`
- 删除 `channels.feishu.agent`
- 保留根级 `bindings[]` 作为路由真相源

### 下一步最值得做
1. 评估是否要把 `dmScope` 收敛为按账号隔离
2. 群聊场景按需启用 `requireMention=true`
3. 如要推广到其他 channel，再单独评估是否也改成 fail-closed，而不是默认全局放大变更

### 已补的静态校验
- 新增脚本：`scripts/check_feishu_binding_guard.py`
- 用途：检查所有启用的 `channels.feishu.accounts.*` 是否都存在对应根级 `bindings[]`
- 严格模式：

```bash
python3 scripts/check_feishu_binding_guard.py --strict
```

- 当前实测：`total=6 bound=6 fail=0`

---

## 操作员判断准则

当你问“这个字段还能不能留”时，用这三条判断：
1. 它是不是正式 schema 字段？
2. 它是不是唯一真相源的一部分？
3. 删掉它之后，业务回归是否仍通过？

只要答案是：
- 不是 schema
- 不是真相源
- 删掉后业务正常

那就该删。
