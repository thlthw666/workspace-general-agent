# 任务计划：Feishu Routing 审计（保持 fail-closed）

## 目标
围绕当前 OpenClaw Feishu 多账号路由配置，完成两件事：
1. 审计当前 routing / bindings / 默认回退链，确认没有隐式兜底残留
2. 在**不恢复默认兜底回退**的前提下，验证并固化 fail-closed 行为

## 约束
- 不为了“兜底方便”恢复全局默认回退
- 优先基于 OpenClaw 文档、当前配置、运行态状态做结论
- 改动前先审计；如需修改配置，必须最小化且可回滚
- 以 Feishu 主账号 `main -> general-agent` 的显式绑定为准，不混淆成默认兜底

## 验收标准
- [x] 明确当前是否仍存在隐式默认兜底路径
- [x] 明确 `main`、`trend-agent`、`default` 等 account 的绑定现状和风险
- [x] 证明 fail-closed 是否仍生效，以及边界条件是什么
- [x] 给用户返回清晰结论：是否有必要保留默认兜底、会不会影响响应、当前配置还缺什么
- [x] 如发现配置缺口，给出最小修复方案（但不擅自扩大路由面）

## 阶段
1. 文档与现状核查（complete）
2. 当前配置静态审计（complete）
3. 运行态 / 守卫校验（complete）
4. 缺口分析与最小修复方案（complete）
5. 用户结论与后续动作（in_progress）

## 当前重点
- 已确认 `main -> general-agent` 是**根级 bindings 显式命中**，不是默认兜底
- 已确认 OpenClaw 文档中的默认 fallback 顺序：`agents.list[].default / 列表第一项 / main`
- 已确认 `default` 不是实际飞书账号，而是默认配置槽（`configured=False`、`enabled=False`）
- 已将守卫脚本修正为：只校验 configured 且 enabled 的真实账号必须有 root binding；当前结果已回到 `total=6 bound=6 fail=0`

---

## 上一任务归档（保留）
### 个人日程看板优化
- 隐藏状态：API 层暂不可稳做
- 跨日任务显示：已落地
- 日历联动：待进一步确认权限与目标日历归属
