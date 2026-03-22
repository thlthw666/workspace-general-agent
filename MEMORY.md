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

- **默认模型**: sub2api/gpt-5.4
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
- 已将 `kimi-coding/kimi-for-coding` 从 `defaults` 与各代理 fallback 中统一摘除，并补 `'/new'` 为通用 session reset trigger，用于坏 transcript 快速恢复。
- 已将 `smallai` 搜索侧收口为仅保留 `grok-4.1-fast`，且仅用于搜索场景，不挂主对话模型链。

### FACT
- 已确认 `sub2api` 存在“未公开模型名也可能返回 200 成功”的假阳性行为；判断 fast/模型命中时必须结合 `/models` 枚举与响应 `model` / `service_tier` 字段交叉核验。
- 已完成当前 42 个全局技能目录的修复与回归，现已全部通过 B 标准验收（pass=42, warn=0, fail=0）。

### POLICY
- 当分析、抓取、实测、写报告等任务预计超过 1 至 2 分钟时，必须先发送一句进度占位（如“我在跑实测，稍后给你链接”），避免用户体感失联。
- 验证 provider / model 新能力时，不能因 200 返回或 prompt 后缀命中就认定可用；必须同时做 `/models` 枚举、最小 `completion` 测试与响应模型字段校验。
- 当出现错误型 `toolResult` 后紧接 `400 Improperly formed request` 时，不在原 transcript 里继续，直接 `reset/new` 切新 session 重跑。
- 评估新模型/新服务接入时，若存在正式 API / provider 路径，优先走 provider / API 级接入；网页登录 + cookies 仅作为 PoC 或临时方案。
- 技能冲突或缺失修复时，优先保留并修复全局技能版本；聚合型目录与合法软链接别名应被检查脚本识别为有效结构。

## Durable Updates (2026-03-09)

### DEC
- 交易数据接入路线定为“Windows 本地 QMT / miniQMT worker + 服务器统一数据层”，不以网页抓取为主线。
- 系统默认模型链恢复为 `sub2api/gpt-5.4` 主默认，fallback 统一为 `zhongzhuan` once 链路：`aws.amazon/claude-opus-4-6:once -> aws.amazon/claude-sonnet-4-6:once -> aws.amazon/claude-opus-4-5:once`。

### FACT
- 用户交易环境已确认：券商为大同证券、已开通 QMT，且有一台长期开机的 Windows 机器可作为交易侧 worker 节点。
- 已将 `zhongzhuan` provider 拆分为按量 `zhongzhuan-liang` 与按次 `zhongzhuan` 两条链路，协议统一到 `anthropic-messages`，并完成回归验证。

### POLICY
- provider 稳定性验真除 `/models` 枚举与最小 completion 外，还必须核验响应字段与协议一致性；单次 429 或 200 不能直接下持续性结论，至少要二次复测。

## Durable Updates (2026-03-10)

### DEC
- Feishu 路由治理已完成最后收口：对存在 Feishu `bindings[]` 的场景，未命中 binding 时改为显式失败，不再回退到默认 agent。

### FACT
- 当前 Feishu 路由唯一真相源仍为根级 `bindings[]`；`channels.feishu.agent` 与 `accounts.*.agent` 已退出长期路由职责。
- 已完成运行态验证：`accountId=main` 正常命中 binding；伪造未绑定 account 会报 `No route binding matched for channel=feishu accountId=...`。

### POLICY
- 后续新增或修改 Feishu account 时，必须同步补根级 `bindings[]`；若未补齐，应让请求显式失败，禁止静默回退到默认 agent。

## Durable Updates (2026-03-11)

### PREF
- 当用户要求把事项写入“个人任务/日程看板”时，默认目标是其《个人日程看板》Bitable 记录；飞书任务与日历属于并行同步层，不能替代看板落表。
- 用户要求：热点巡检内容默认只由热点代理（trend-agent）推送，主代理不做重复转推。

### FACT
- 用户的“个人日程看板”当前对应飞书多维表格《个人日程看板》（app_token=`QamdbgHdzahV3qs0DHocYIWEnzc`）。
- 已确认 Feishu Bitable 用户授权会按 scope / 操作类型分裂回流：字段读取与部分 update 可先恢复，但记录 create/delete、视图 create 等写操作仍可能单独 `awaiting_authorization=true`。

### POLICY
- 遇到 Bitable `auth-complete` 或部分写操作恢复时，必须直接复测“本次真正要执行的目标写操作”验证具体 scope；不能把读通或字段 update 成功当作整体授权完成。


## Durable Updates (2026-03-12)


### POLICY
- 用户要求：经确认有效的永久工作规则，如“Feishu Bitable 遇到 `application:application:self_manage` 误报且已知对象 ID 时直接走原生 API fallback”，不能只停留在当前代理本地记忆，必须同步为跨代理共享规则。


## Durable Updates (2026-03-13)

### PREF
- [x] MEMORY.md 更新: 结构检查通过（核心偏好/决策记录存在）

### FACT
- 已完成 Memory Lifecycle 维护与归档扫描
- [!] 当前剩余关注项: 新版 cron 里有 2 个 error：`SEM-每日高价值经验写回-v2`（`fc7235c9-bb8e-4341-a7d4-399013127859`）和 `memory-evolution-autopilot-v2`（`448a13a3-03ee-4d5f-8eeb-652790a4892d`）
- 当前交付内容已覆盖：总纲、一花一世界原则、信息分型优先、6 个统一不变量、10 类卡片前台皮肤、新流程、Bitable 分层方案、硬约束、最小验收标准。
- 今日已完成《卡片宪法》初稿飞书文档交付：`https://www.feishu.cn/docx/HkMDdPzbVoQg5exhMtEcj2ANnag`
- 《卡片宪法》当前已明确的核心设计原则：

### POLICY
- 用户明确要求：关键不只是文档理念，而是要把《卡片宪法》真正落实到知识卡片萃取技能中。


## Durable Updates (2026-03-14)

### DEC
- 知识卡片萃取链路后续按“知识折叠器”方向重构，而不是继续维持摘要器架构。

### PREF
- [x] MEMORY.md 更新: 最后修改 07:12；结构检查通过（核心偏好/重要决策记录存在）
- [x] MEMORY.md 更新: 最后修改 07:12；结构检查通过（核心偏好/决策记录存在）

### FACT
- [!] 当前剩余关注项: `skill-graph-daily-audit-v2` 已按计划启动为 running；新版 cron 中仍有 2 个 error：`SEM-每日高价值经验写回-v2`（`fc7235c9-bb8e-4341-a7d4-399013127859`）和 `memory-evolution-autopilot-v2`（`448a13a3-03ee-4d5f-8eeb-652790a4892d`）
- 04:29 post-compaction 后已完成 startup sequence（重读 SOUL.md / USER.md / 今日与昨日 memory / MEMORY.md / working-buffer / SESSION-STATE），随后继续 heartbeat 巡检。
- 当前唯一剩余异常仍是 2 个 v2 cron error：
- 当前进行中任务没有变化：
- 当前最应该交付的下一项，不是继续讨论，而是直接产出《萃取技能改造方案》。
- [!] 当前关注项: `openclaw cron list` 当前显示 `SEM-每日高价值经验写回-v2` 为 error、`memory-evolution-autopilot-v2` 为 running；与稍早脚本级验证成功结果不一致，需继续以运行态为准复核。
- 已完成基线失败验证：旧版脚本确实只有 `summary/highlights/bitable_fields`，缺少 `info_type / invariants / extension_records`。
- 已完成回归验证：
- 当前未做的仅剩“拿 3 篇真实文章做 A/B 验收”这一运行态验收。
- 当前结论：本轮授权至少已使 App/表/字段读取链路恢复；下一步可继续做真实文章入库验收。
- 当前执行目标：按 `article-card-to-bitable` v2 真链路做一次真实入库验收（抓正文 → 结构化折叠 → 主表/扩展表写入）。
- 已完成结构化折叠并生成主表/扩展表 payload。
- 当前结论：读取授权已恢复，但“记录写入” scope 仍未完全生效；需用户点击最新授权卡片后再继续重试。
- 当前仍未覆盖的验收项：再拿至少 2 篇真实文章做 A/B 对照，验证不同类型文章的稳定性与标签质量。
- 当前执行目标：继续按 `article-card-to-bitable` v2 真链路完成第二篇文章实测。
- 执行中暴露 1 个真实问题：`scripts/extract_cards.py extract` 当前依赖 `OPENAI_API_KEY` / `OPENAI_MODEL`，在现环境下未配置，直接报错并中断自动模型折叠链路。
- 处理方式：本轮未让验收中断，改由当前主会话手工完成结构化折叠，再用 `parse-card` 生成 Bitable payload 后继续入库。
- 当前 A/B 进度：
- 当前执行目标：完成第 3 篇真实文章实测，并收口本轮 `article-card-to-bitable` v2 验收。
- 当前结论：`article-card-to-bitable` v2 的“抓正文 → 结构化折叠 → 主表 + 扩展层入库”业务链路已完成真实场景验收。
- 当前残留技术债：自动模型折叠脚本仍依赖 `OPENAI_API_KEY / OPENAI_MODEL` 环境变量，需后续补 provider/env 检查或改成本地会话可直用链路。
- [x] 当前结论: 系统巡检正常，无需额外处理
- 已完成实现：
- 已完成验证：
- 当前结论：自动模型折叠不再卡死在本地 `OPENAI_API_KEY / OPENAI_MODEL` 缺失，可直接复用 OpenClaw 配置中的写作代理模型链。
- 当前已知小坑：Bitable 的 URL 字段（`来源链接` / `父链接`）继续报 `URLFieldConvFail`，本次通过“主表/扩展表先略过 URL 字段 + 兼容单表保留原文链接”完成落库，后续需单独查明 URL 字段写入格式。
- [x] 当前结论: 系统巡检正常，已完成主动 Flush，无需额外处理
- 当前需关注：`openclaw cron list` 显示 3 个任务处于 `error`：
- 当前需关注：`openclaw cron list` 仍显示 3 个任务处于 `error`：
- 当前判断：现有 error 里只有 `trend-heartbeat-4h` 属于 heartbeat 主链路；`trend-heartbeat-watchdog` 是半小时后的补偿 watchdog，不属于重复注册；其余两个 error（SEM / memory-evolution）不是 heartbeat。
- 当前需关注：`trend-heartbeat-watchdog` 在 13:30 已成功，但 `trend-heartbeat-4h` 仍保持 `error`（13:00 那轮失败未恢复）；另外两个夜间任务也仍为 `error`：
- 当前模型：`zhongzhuan/aws.amazon/claude-opus-4-5:once`

### POLICY
- 用户明确确认：《卡片宪法》若不落实进技能，只是理念文档；真正要改的是 4 层：
- 用户要求：复盘不能只列结果，必须自带“问题解决”。
- 后续默认交付规则升级为：复盘类输出至少包含 `问题 / 根因 / 修复动作 / 验证结果 / 预防措施`，不再只做现象汇报。
- 用户明确要求：不要再讨论，直接把《卡片宪法》落实到 `article-card-to-bitable` / 知识卡片萃取技能中。
- 本轮执行目标锁定为：完成 skill 改造并交付可运行版本。
- 默认落地顺序保持不变：
- 用户明确反馈已完成飞书账号授权，并要求继续之前操作。
- 默认回退 agent 为 `writer-agent`
- 用户明确决策：将 `article-card-to-bitable` 装入 `writer-agent` workspace，并替换原同技能（若存在）。


## Durable Updates (2026-03-15)

### PREF
- [x] MEMORY.md 更新: 最后修改 2026-03-14 07:12；结构检查通过（核心偏好/决策记录存在）
- 用户新增明确要求：每天 **07:00** 给石头哥一份“整体任务完成情况汇总”。

### FACT
- `trend-heartbeat-4h` 仍为 `error`，当前状态未恢复
- 当前待办：
- 已完成最小修复：`scripts/check_feishu_binding_guard.py` 改为仅校验 configured 且 enabled 的真实账号；修后结果为 `total=6 bound=6 fail=0`。
- `trend-heartbeat-4h` 持续 `error`，截至 12:46 显示最近一次失败为 5 小时前，距下次触发约 13 分钟，仍是当前首要未解项。
- [13:2x] 已定位 `trend-heartbeat-4h` 当前直接根因：文档写入成功后，最后一步 Feishu 通知错误地对当前会话使用显式 `target=open_id`，导致 `message.send` 返回 HTTP 400，整轮 cron 被判 `error`。
- [13:2x] 已修正 `/root/.openclaw/workspace-trend-agent/HEARTBEAT.md`：对当前 Feishu 触发会话回复时，强制 `message.send` 省略 `target`，禁止 `feishu_get_user -> open_id -> message.send` 模式。
- [13:2x] 已同步更新共享规则 `/root/.openclaw/shared-memory/agent-runtime-rules-v2.md`，将该 Feishu 当前会话回复规则上提为跨代理运行规则。
- `trend-heartbeat-4h` 当前仍为 `error`（最近一次约 2 小时前）
- `trend-heartbeat-watchdog` 当前也为 `error`（最近一次约 2 小时前）
- `trend-heartbeat-4h` 当前仍为 `error`
- 用户允许按当前建议继续优化 cron / heartbeat 的时间与节奏，并已明确要求启动长任务模式。
- `trend-heartbeat-4h` 修正投递对象到石头哥当前 DM（`user:ou_272fe1aafc03cddaefb8a3706c67bd71`），并显式 `timeoutSeconds=900`
- 当前剩余验证方式：等待下一轮真实运行（07:00 / 08:00 / 13:45）观察运行态是否完全恢复。
- [!] 当前高价值异常仍是：`trend-heartbeat-4h` 与 `trend-heartbeat-watchdog` 面板状态仍为 `error`
- [i] 说明：两条 trend 任务已改过配置，但尚未到下一轮真实运行时点，当前 error 还是旧 run 状态
- [i] 说明：两条 trend 任务尚未到下一轮真实运行时点，当前 error 面板尚未刷新
- [i] 说明：trend 相关任务尚未到下一轮真实运行，当前 error 面板仍是旧结果
- [i] 说明：trend 相关任务仍未到下一轮真实运行，当前 error 面板仍是旧结果
- [i] 说明：trend 相关任务尚未开始下一轮真实运行，当前 error 面板仍是旧结果
- [!] 当前剩余高价值异常：`trend-heartbeat-watchdog` 面板仍为 `error`，下一轮约 34 分钟后
- [!] 当前唯一剩余高价值异常：`trend-heartbeat-watchdog` 面板仍为 `error`，最近记录仍是旧的 420s timeout；下一轮约 4 分钟后
- 目标：生成一个新的飞书多维表格，写入当前所有代理可用/已安装技能的关键信息。

### POLICY
- 主默认模型 `sub2api/gpt-5.4` 多次返回 `429 status code (no body)`；
- [09:11] 用户确认选择“1 + 方案A”：审当前 routing 配置，并保持 fail-closed，不恢复默认兜底回退。
- [09:5x] 已确认 Feishu `accounts.default` 不是实际机器人账号，而是默认配置槽；并已修正 `check_feishu_binding_guard.py`，守卫口径改为仅校验 configured 且 enabled 的真实账号。当前结果恢复为 total=6 bound=6 fail=0。
- 09:5x-10:05 已完成 Feishu routing 审计收口：`main -> general-agent` 为显式 root binding，不是默认兜底；保持 fail-closed 不变。
- 已确认 `channels.feishu.accounts.default` 不是实际飞书账号，而是默认配置槽（无 `appId/appSecret`，`configured=False`、`enabled=False`）。
- 用户要求减少零碎、重复、分散式投递，后续推送节奏必须更集中。
- 用户要求字段至少覆盖：技能有什么用、优缺点、如何调用、谁能调用。


## Durable Updates (2026-03-16)

### PREF
- 这是重要外部材料，需按用户长期偏好执行：认真学习、提炼可落地判断，而不是只做一次性摘要。

### FACT
- 对我当前最有价值的部分：
- 我当前已经越过从 0 到 1 阶段，真正缺的不是再加功能，而是继续做降噪、稳态、收口、跨代理一致性治理；
- 当前最值得吸收的不是具体参数，而是它的组织方式：把复杂系统写成新人也能用的标准操作手册。
- 我已完成全文阅读，后续可直接基于这份材料继续做“投资逻辑拆解 / 风险核查 / 反向质疑 / 和其他猪股横向比较”。
- 本次问题现象：主代理仍在当前 Feishu DM 中发送了一条热点巡检摘要，违背了用户已确认的路由规则。
- 趋势巡检 cron 当前状态正常：`trend-heartbeat-4h=ok`、`trend-heartbeat-watchdog=ok`
- 本轮结论：已完成主动 Flush，无需对外告警

### POLICY
- 用户要求：调用微信阅读技能，阅读后分析文章可取之处，并紧密结合我当前运行现状给出提炼。
- 用户决策：选择方案 2，要求我直接产出《OpenClaw 进阶运行手册（石头哥版）》。
- 后续执行约束：凡属于 trend-agent 负责的热点巡检/日报/摘要，主代理默认静默，不做解释性转推、不做重复提醒。


## Durable Updates (2026-03-17)

### FACT
- 仓库创建于 2026-03-08，当前公开元数据：22 stars、1 fork、无 license、无 issues、无 CI/test 目录。
- 与当前环境匹配判断：我们已在本环境真实跑通过官方 `feishu_bitable_*` 工具链（写作选题池、个人日程看板、article-card-to-bitable 主表+扩展表）；这套第三方技能更适合隔离环境做“搭空表模板”，不适合直接覆盖现网主技能。
- 用户再次明确指出：热点巡检报告不应发送到主代理当前 Feishu DM；应只由热点代理（trend-agent）对应的飞书机器人发送。
- 已完成代表性测试：`summary` 成功、写路径 `--dry-run` 成功、`package_skill.py` 校验并打包通过，产物位于 `tmp/skill-dist/openclaw-model-governor.skill`。
- 已将该技能源码提交到当前 workspace git，commit=`5719c68`。
- cron 异常：`trend-heartbeat-watchdog` 当前为 `error`（最近一次约 19 分钟前，即 20:45 那轮）。

### POLICY
- 用户要求：详细分析该技能、结合我当前使用情况做点评，并查询/说明风险。
- 当前判断：这不是用户要求不清，而是主代理侧仍存在残留投递路径/路由未彻底收口，导致热点内容继续出现在本会话。
- 后续执行约束：主代理对 trend-agent 负责的热点巡检/日报/摘要继续保持默认静默；若再从本会话发出，按路由/投递 bug 处理，而不是做解释性重复发送。
- 当前分析重点锁定为 3 件事：能否管理代理使用模型、能否执行模型切换、能否支持随时新增模型/Provider。
- 已实现能力：查看默认/代理模型概览、切换默认或单代理主模型、重设 fallback、维护 alias、新增 provider、给 provider 新增 model。
- 用户要求把 `openclaw-model-governor` 进一步升级为“半自动接入器”：只需提供 API key、接入地址、模型名称，我应自动先做 curl/最小调用测试，再按用户给出的模型名称完成匹配、注册服务商，并接入对应模型治理链路。
- 当前最大歧义项：用户最后提到“接入对应 dialing”，需在正式实现前确认这里具体指 alias、默认路由、fallback 还是某个特定 provider/代理绑定目标。
- 用户明确收口：自动接入只要两项，不要默认模型/alias 层复杂化。
- 明确不做默认主模型切换，不把 alias 作为主目标。


## Durable Updates (2026-03-18)

### FACT
- 当前结果：issues=0、tickets=0、files=0；按原任务约定应返回 `NO_REPLY`。


## Durable Updates (2026-03-19)

### FACT
- 这次实际切换的是 `cognitive-agent` 的配置，不等于当前 Feishu DM 主会话已切到新模型。
- 当前最可能根因：`model_governor.py ... --restart` 在本机未真正重启网关；日志明确显示 `Gateway service disabled` / `systemd user services are unavailable`，所以“配置写入成功”不等于“运行态已切换生效”。
- 已完成真实网关替换：当前监听进程已变为新 PID（`openclaw-gateway pid=2308193`，21:49 启动），确认不再是旧的 Mar17 常驻进程。
- 当前剩余阻塞：无法直接做“认知代理新会话内测”，因为跨代理 `session_status` / `sessions_send` 在本机被策略禁止；同时现存 `agent:cognitive-agent:main` 绑定的是另一位 Feishu 用户，不能静默拿对方会话做验收。

### POLICY
- 用户明确要求：将 `cognitive-agent` 的主模型切换为刚新增的 `xiaoro/gpt-5.4`。
- 用户明确指出：**当前这轮主对话并没有切换**，仍然运行在 `sub2api/gpt-5.4`。
- 后续表述必须区分：`当前聊天会话模型` vs `某个 agent 的默认/主模型配置`。
- 本轮验收标准锁定为：新开的 `agent:cognitive-agent:main` transcript 中必须出现 `modelProvider=xiaoro`，否则视为未修复。


## Durable Updates (2026-03-20)

### FACT
- **FACT**: 已将启动序列 (AGENTS.md) 修改为优先加载该体系的稳定层与摘要层，确保“醒来即读修正”。
- **FACT**: 当前模型 sixmq/anthropic/claude-sonnet-4.6，context 54%
- **FACT**: 石头哥要求今日记忆复盘，已完成口头总结。
- 当前会话和 agent 都正常在跑
- 你刚才切回 `sub2api/gpt-5.4` 后，**当前聊天链路是正常的**
- 也就是：**当前会话走本地网关，不走 `api.openclaw.ai`**
- 也可能这台机子的当前部署压根不依赖它


## Durable Updates (2026-03-21)

### FACT
- HEARTBEAT.md 已修复：Feishu通知规则改为显式指定 channel=feishu/account=trend-agent/target=user:ou_272fe1aafc03cddaefb8a3706c67bd71
- 已修复 trend-agent HEARTBEAT.md：显式指定 channel=feishu/account=trend-agent/target=user:ou_272fe1aafc03cddaefb8a3706c67bd71
- 已完成改动：cron payload 改为强制调用 message 工具，显式指定 channel=feishu/account=trend-agent/target
- 今日已完成：HEARTBEAT.md修复、cron payload修复、memory清理脚本升级、安安医院事项补录

## Durable Updates (2026-03-22)

### PREF
- 用户要求：后续生成的文档类内容（报告/分析/总结等）默认创建到飞书知识库，不再只放云文档目录。

### FACT
- 飞书知识库「测试」（私有）space_id: `7490459105528561667` 已建立完整目录结构。
- 目录节点索引：
  - 公文存档: `GgCAwFM21i0ugtkNmKFchiQnn0e`
  - 研究分析: `US9IwUiF6iQviSk893JcxvQJn3z`
    - 市场/投资: `Mr8vwWxjIikmWykVuuOcgVRtnQe`
    - 技术/产品: `LA1RwLV8eiN38mk2IwwcTAA6nwd`
    - 医疗/健康: `Rf2Lwqy3miDQTqkWMQ3c9JPWnCb`
  - 日常记录: `A6mOwvNQMijXYMkGofucUtGgnZf`
  - AI输出文档: `JLLKwsupwisVI2kePWRcWh8FnGg`
    - 深度研究报告: `RCz5w1I8ni5Y0RkgF7tcXkUXn1f`
    - 文章萃取卡片: `KyaowyLyJiqMmGk8Quvcq1Ykneh`
    - 其他: `MbK3wBDdxi4nAakIbIjcn12knPz`

### POLICY
- 生成文档时默认用 `feishu_wiki_space_node` create 写入知识库，按以下规则选 parent_node_token：
  - 深度研究报告 → `RCz5w1I8ni5Y0RkgF7tcXkUXn1f`
  - 文章萃取/知识卡片 → `KyaowyLyJiqMmGk8Quvcq1Ykneh`
  - 投资/市场分析 → `Mr8vwWxjIikmWykVuuOcgVRtnQe`
  - 技术/产品分析 → `LA1RwLV8eiN38mk2IwwcTAA6nwd`
  - 医疗/健康分析 → `Rf2Lwqy3miDQTqkWMQ3c9JPWnCb`
  - 日记/随笔 → `A6mOwvNQMijXYMkGofucUtGgnZf`
  - 公文/正式文件 → `GgCAwFM21i0ugtkNmKFchiQnn0e`
  - 其他 → `MbK3wBDdxi4nAakIbIjcn12knPz`
