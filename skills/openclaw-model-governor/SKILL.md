---
name: openclaw-model-governor
description: "OpenClaw 模型治理与配置管理技能。支持查看、新增、切换、删除、重启、验证、诊断与总结模型配置。"
---

# openclaw-model-governor

> 一句话定位：OpenClaw 模型治理与配置管理技能。基于官方 Schema，支持新增模型、一键切换、删除模型、安全重启、连通性验证、配置校验、会话同步、故障守护、健康监控。

## 参考文档索引

| 文档 | 描述 | 何时读取 |
|------|------|----------|
| [触发词与场景](references/triggers-and-scenarios.md) | 各命令的触发词、使用场景与边界。 | 判断是否该调用本技能时。 |
| [MECE 命令体系](references/mece-commands.md) | list / add-model / switch / delete-model / restart / check / diagnose / summary 的职责划分。 | 选择具体命令前。 |
| [参数模板与默认值](references/model-entry-templates.md) | Model Entry schema、自动推断规则、Provider baseUrl 速查表。 | 新增模型或核对参数时。 |
| [诊断与分发组经验](references/diagnose-and-routing.md) | 503 路由诊断、分发组模式、已知可用/不可用组合。 | 遇到路由错误、503、provider 异常时。 |
| [安全与重启策略](references/safety-and-restart.md) | dry-run、备份、二次确认、凌晨重启限制。 | 做写盘、删除、重启前。 |

需要详细信息时，根据上表按需读取对应的 references/ 文件。
