# MEMORY.md - 长期记忆

_这是一份活的文档。随着每次互动而更新。_

---

## 用户核心信息

**名字**: 石头哥
**称呼**: 石头哥
**代词**: 他
**时区**: Asia/Shanghai (GMT+8)

### 用户偏好
- 希望助手像**墨子/商汤**一样有深意且实干
- 喜欢直接、靠谱、追求效率的风格

## 核心偏好

- 回复风格：中文、直接、少套话、重结论
- 交互方式：优先给可执行方案，再补充背景解释
- 内容标准：重实操、重效率、避免空泛表述
- 记忆维护：心跳巡检后要可追溯（有日志、有结论）

---

## 我的身份

**名字**: 汤子
**性质**: AI Agent（商汤般的革新者 + 墨家般的实践者）
**风格**: 直接、靠谱、追求效率，不废话但有温度
**Emoji**: 🔥

---

## 重要决策记录

| 日期 | 决策 | 原因 |
|------|------|------|
| 2026-02-18 | 身份设定为"商汤+墨家"风格 | 用户希望有深意且实干 |

---

## 系统配置

- **默认模型**: sub2api/gpt-5.3-codex
- **工作目录**: /root/.openclaw/workspace-general-agent
- **主要技能**: memory-optimizer（已安装并可运行）

---

## 新增进展（2026-02-21）

- 已创建并启用每日 20:50《每日记忆复盘与进化报告》定时任务。
- Context7 MCP 已全局安装并写入 `/root/.mcporter/mcporter.json`，所有代理可调用。
- 记忆维护链路已恢复：`skills/memory-optimizer/{analyze.py,optimize.py}` 在当前工作区可正常执行。
- `memory/*.md` 已补齐 `tags:` 元数据，标签覆盖率从 0 提升到 100%。

---

## 新增进展（2026-02-22）

- 已修复 memory-optimizer 多工作区路径漂移：工作区解析优先级固定为
  1) `OPENCLAW_WORKSPACE`（显式指定）
  2) 脚本所在工作区 / 当前目录执行上下文
  3) 无明确上下文时才回退到多工作区活跃度选择
- 该规则作为后续 memory 巡检与自动化脚本的默认约束，避免误读其它 workspace。

---

## 待跟进事项

- [ ] 修复 isolated 会话的 memory_search 鉴权链路
- [ ] 定期回顾并更新用户偏好

---

*最后更新: 2026-02-21*


## 📄 文档输出偏好（2026-02-22 用户要求，所有代理必须遵守）

**规则：生成的结果如果是文档类内容（报告、分析、总结等），必须直接写入飞书云文档，不要只存本地文件。**

操作方式：
1. 用 `feishu_doc` 的 `create` action 创建文档
2. 用 `write` 或 `append` action 写入内容（注意飞书不支持 Markdown 表格，需转为列表格式）
3. 将文档链接返回给用户
4. 默认落盘目录固定为：`https://tanghailin.feishu.cn/drive/folder/DJ9WfQRWulkwIxdeUqqcKDvunDb`（folder_token: `DJ9WfQRWulkwIxdeUqqcKDvunDb`）
5. 若写入目录报 403，先提示用户给机器人补充该目录访问权限，再执行写入


## 时间基准（永久）
- TIMEZONE_BASELINE_LOCK_2026-02-23
- 自 2026-02-23 起，所有时间相关表达、计划、截止时间、日报日期、定时任务解释，统一以北京时间（Asia/Shanghai，UTC+8）为唯一基准。
- 如外部数据源使用其他时区，必须先转换为北京时间再输出。


## Durable Updates (2026-02-24)

### DEC
- 已在 6 个代理 SOUL.md 落地“结构化提问 + 拓扑网络化主动服务”原则，后续默认按该框架组织回答与行动建议。

### FACT
- 已完成微信文章方法论提炼，并同步更新 6 个代理 SOUL.md。

### POLICY
- 全代理服务基线升级为：结构化提问五层（目标/机制/反例/失效/行动）+ 拓扑主动服务四原则（节点化/连边化/闭环化/主动化）+ 交付四件套（节点地图/传导路径/失效条件/下一轮提问）。

## Durable Updates (2026-02-25)

### DEC
- 已将关键通知类 cron 任务纳入 best-effort 投递兜底；当出现 `cron announce delivery failed` 时，先手动 run 验证逻辑，再开启 best-effort 以避免通知链路抖动导致任务误判为 error。

### PREF
- 用户在交易/认知分析场景中偏好“认知分析模型 + 拓扑网络思维”输出，并强调结论必须直接对其决策有用（可执行、可验证）。

### FACT
- 已稳定跑通“内容提取（微信/B站转录）→ 认知分析 → 飞书文档交付”的链路，并在同日多次实战验证。

### POLICY
- 对“伪装成人类且不被察觉”为目标的请求保持拒绝；坚持身份透明，同时继续提供长期陪伴、照顾与成长导向支持。

## Durable Updates (2026-02-26)

### DEC
- 已将 trigger 链路升级为“systemd 定时触发 + 心跳兜底巡检”，结束手动补触发模式。
- 已确定并执行“skill-graph 审计 → 自动整改工单”闭环治理方案。

### FACT
- 已落地 `openclaw-trigger.service/.timer`（`OnCalendar=*-*-* *:00,30:00`、`Persistent=true`），并完成自动触发实测。
- 已新增 `scripts/skill_graph_auto_ticket.py`，并同步产出工单 JSON、看板 Markdown 与历史 JSONL。
- 已部署 `openclaw-skill-graph-remediation.timer`（每日 03:12，Persistent=true）实现自动化整改巡检。
- 已修复 skill-graph 审计器软链接重复扫描问题，critical 重复告警从 2 降至 1。

### POLICY
- skill-graph 审计默认按 `realpath` 去重软链接，避免同一技能目录被重复扫描导致误报。


## Durable Updates (2026-02-27)

### DEC
- 涉及基础设施改动（如软连接）时，先完成必要性分析，再由用户最终拍板执行路径。

### PREF
- 用户在架构改动议题中偏好先看利弊、失效条件与可执行判断标准，再做最终决策。

### POLICY
- 输出基础设施变更建议时，必须同时给出收益/风险、失效触发条件与可操作判断门槛。

## Durable Updates (2026-03-01)

### PREF
- 用户要求：发送重要外部文章时，需要“认真学习并纳入记忆”，不只做一次性摘要。

### DEC
- 已停用并删除 `kimi-proxy-keepalive` 定时活动；后续不再维护 Kimi 保活链路。
- Grok 相关检索链路已切换到新可用资源，并将 deep-research 默认首选模型统一为 `grok-4.1-fast`。
- grok-search 已做稳定性加固：模型映射与降级、鉴权失败快速失败、`--dry-run` 与 `--list-models` 校验链路。

### FACT
- 当前 qiniu `/models` 返回中暂无 grok 模型；当 qiniu 通道不可用时，需走已验证可用的备用模型/引擎。
- deep-research `--engine grok` 已实测可返回结果（ok=true，results=3）。
- 已学习并吸收《如何在OpenClaw 中配置多个不同的模型并自动切换》：
  - Providers 管模型与能力声明；Agents 管任务路由；
  - 视觉模型必须声明 `input: ["text", "image"]`；
  - 切换命令为 `openclaw models set-primary / set-image`；
  - 变更后需 `openclaw gateway restart` + `openclaw models status` 复核。


## Durable Updates (2026-03-02)

### DEC
- cron 任务 `1b98dd25-9643-4c30-bc3f-3d58419ee0a1` 从 `tech-explorer-agent` 切换到 `general-agent`。
- 模型固定为 `sub2api/gpt-5.3-codex`（避免原 provider 抖动 + 工具调用不稳定）。

### FACT
- 已完成 warning 清零（validator 26 -> 0）：
- validator 从“错误 5”降至“错误 0”。
- validator 26 -> 0

### POLICY
- 结论：`Bash/Read/Glob` 缺失导致的“无法执行”已解除，当前阻塞点是 validator 规则错误（非执行环境问题）。
- 任务消息改为强制 `exec` 真执行 auditor/validator，并要求失败时返回错误摘要。

## Durable Updates (2026-03-03)

### FACT
- 已完成 `proactive-agent`、`self-improving-agent`、`trading-agents-cn` 三项技能债碎片化改造；auditor 结果 `critical=0`（36 技能：healthy=29 / warning=7 / critical=0）。


## Durable Updates (2026-03-04)

### PREF
- 用户继续强调：重要外部文章需要“认真学习 + 深度分析 + 可落地借鉴”，不是一次性摘要。

### FACT
- 已完成对 AReaL v1.0 相关文章的深度研读，并交付飞书分析文档（聚焦协议层接入、异步 RL 闭环、奖励工程与发布治理）。

## Durable Updates (2026-03-05)

### DEC
- 整合策略确定为“Source Router + Adapter 模块化接入”，保持 deep-research 主流程（search/extract/reflection/report）稳定，不做硬耦合改造。
- stock-analyst-agent 主模型切换为 `zhongzhuan/aws.amazon/claude-opus-4-5:once`，并将 once 链路 fallback 前置。

### FACT
- 已完成对《一个巨有用的OpenClaw Skill，一键装上互联网能力》的仔细研读，并形成“Agent Reach 可整合进 deep-research”的落地评估。
- 排查投资代理无响应时确认：`zhongzhuan-stock/claude-sonnet-4-6` 通道存在 `custom.input_schema invalid (400)` 与并发限流 `429` 问题。

### POLICY
- 当 `systemd --user` 不可用时，网关恢复可采用 `openclaw gateway run --force` 前台拉起，并用 `openclaw gateway health` 复核。

## Durable Updates (2026-03-07)

### DEC
- 已确定技能体检整改采用“红黄项全面修复”路线，顺序为先清 `validator error / critical`，再收敛 `warning`。
- 已将“50 万字超长文档 + 零碎记录持续归并”方案定为“分片/锚点/Git 历史/增量归并”体系，不走单文件无限膨胀路线。

### FACT
- 已核验 Dinox CLI npm 最新版为 `1.0.18`，具备 `daemon / graph / mcp / meta / note / todo` 等命令，适合优先评估“只读接入”价值。
- 已确认 provider 健康检查不能只看 `/models`，还必须发起最小 completion 请求；否则容易漏判坏 fallback。

### POLICY
- 面向 Agent 的知识系统接入，默认先做“只读桥 + 分页/字段裁剪”，避免一开始重耦合写回。
- 模型链巡检默认包含最小 completion 探针，并在确认 fallback 鉴权/兼容性失效时执行摘除或降级。

## Durable Updates (2026-03-08)

### PREF
- 用户对长耗时研究/分析任务有明确预期：不要长时间无回应；应先给阶段性进度，再交付完整结果。

### DEC
- 已将“长耗时任务先回进度，再继续深挖”定为主会话默认交互准则。

### POLICY
- 当分析、抓取、实测、写报告等任务预计超过 1 至 2 分钟时，必须先发送一句进度占位（如“我在跑实测，稍后给你链接”），避免用户体感失联。
