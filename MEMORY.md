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

### FACT
- 已学习并吸收《如何在OpenClaw 中配置多个不同的模型并自动切换》：
  - Providers 管模型与能力声明；Agents 管任务路由；
  - 视觉模型必须声明 `input: ["text", "image"]`；
  - 切换命令为 `openclaw models set-primary / set-image`；
  - 变更后需 `openclaw gateway restart` + `openclaw models status` 复核。
