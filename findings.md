# Findings

## 当前任务：Feishu Routing 审计（2026-03-15）

### 已确认结论
- 当前 Feishu 主账号 `main` 是通过**根级 `bindings[]`** 显式绑定到 `general-agent`。
- 当前配置里 `defaults.agent = None`，但 OpenClaw 文档明确：当无 binding 命中时，系统仍可能回退到 `agents.list[].default`、列表第一项，最后到 `main`。
- 当前 `agents.list[0]` 是 `general-agent`，所以一旦启用隐式默认兜底，请求最容易掉到 `general-agent`。
- OpenClaw 文档同时支持更可控的显式 fallback：`accountId: "*"` 的 channel 级绑定；这比全局默认 agent 更可治理。
- 当前根级 Feishu bindings 已覆盖：`main / stock-analyst / cognitive-agent / trend-agent / tech-explorer-agent / writer-agent`。
- `check_feishu_binding_guard.py --strict` 当前结果：`total=7 bound=6 fail=1`，缺失项是 `default`。
- `openclaw status` 显示 Feishu 为 `accounts 6/7`，与守卫结果一致：`default` 账号存在，但未绑定。

### 判断
- 对当前多账号、多代理架构，默认兜底回退**不该作为常态设计**；保留 fail-closed 更稳。
- 现在真正的配置缺口不是 `main`，而是 `default` account 的存在方式与绑定策略不一致。

### 当前待确认点
- `default` account 在现网是否真的参与接流，还是只是残留配置项
- 对 `default` 的最佳处理方式是：补 root binding、关闭/删除该 account，还是调整守卫逻辑忽略未启用默认账号

---

## 上一任务摘录：个人日程看板优化
- Kanban 卡片隐藏状态字段暂无稳定开放 API
- Bitable 支持 gantt，不支持 calendar 视图
- 跨日任务最小方案已落地
