# MEMORY.md - 长期记忆主文件（MECE 整理版）

_最后更新: 2026-04-13 | 核心原则: 相互独立(ME)，完全穷尽(CE)_

---

## 一、用户核心（User Core）

| 字段 | 值 |
|------|-----|
| 名字 | 石头哥 |
| 称呼 | 石头哥 |
| 代词 | 他 |
| 时区 | Asia/Shanghai (GMT+8) |
| 地理位置 | 贵州省六盘水市钟山区 |

**核心偏好**: 像墨子/商汤一样有深意且实干；直接、靠谱、追求效率。

---

## 二、核心偏好体系（Preference System）

### 沟通与交互
- 回复风格：中文、直接、少套话、重结论
- 交互方式：优先给可执行方案，再补充背景解释
- 内容标准：重实操、重效率、避免空泛表述
- 重要外部文章：需"认真学习 + 深度分析 + 可落地借鉴"，不是一次性摘要
- 长任务：及时反馈增量进展，不重复、不闷头直到结束才汇报

### 执行与授权
- 外部动作（邮件、推文、公开发布）先确认
- 删除/高危操作先过 side_query_audit.py
- 网关相关操作（模型配置/cron/重启）需完整验证流程

### 记忆与记录
- 记录任务三步强制执行：daily notes + 飞书看板 + 飞书日历
- 每次心跳后要可追溯（有日志、有结论）
- 重大决策写入 MEMORY.md，非塞在 daily 碎片里

---

## 三、重要决策台账（Decision Ledger）

| 日期 | 决策 | 原因 | 状态 |
|------|------|------|------|
| 2026-02-18 | 身份设定为"商汤+墨家"风格 | 用户希望有深意且实干 | 完成 |
| 2026-02-23 | 时间基准锁定 Asia/Shanghai | 时区统一 | 永久 |
| 2026-03-11 | 热点巡检报告只由 trend-agent 发送 | 避免重复投递 | 执行中 |
| 2026-03-22 | 文档默认写入飞书知识库 | 用户要求 | 执行中 |
| 2026-03-24 | 记录任务三步闭环（看板+日历） | 石头哥明确要求 | 硬约束 |
| 2026-04-01 | 复杂任务启用协调层（Deputy） | >5次工具调用 | 默认 |
| 2026-04-11 | 网关生存第一原则 | 凌晨连续故障教训 | 硬约束 |
| 2026-04-12 | heartbeat 类 cron 模型切回 grok | 轻量任务不用贵模型 | 完成 |
| 2026-04-12 | 地理位置以贵州六盘水为准 | 石头哥纠正 | 永久 |

---

## 四、系统配置基准（System Config Baseline）

### Feishu 账号绑定
| 账号 | AppId | 绑定代理 |
|------|-------|---------|
| main | cli_a90f0d73447bdcb3 | general-agent（汤子） |
| writer-agent | cli_a907897860379bc2 | writer-agent |
| stock-analyst | — | stock-analyst-agent |
| cognitive-agent | — | cognitive-agent |
| trend-agent | — | trend-agent |
| tech-explorer-agent | — | tech-explorer-agent |

- 微信插件 → writer-agent（永久锁定）
- 修改 bindings 前必须告知石头哥并获得确认

### 飞书路由约定
- 唯一真相源：根级 `bindings[]`
- `channels.feishu.agent` 与 `accounts.*.agent` 不作长期路由用途
- 未命中 binding 时 fail-closed，不再回退默认 agent

### 关键 IDs
| 用途 | ID |
|------|-----|
| 石头哥 Feishu open_id | `ou_272fe1aafc03cddaefb8a3706c67bd71` |
| 知识库 space_id | `7490459105528561667` |
| 个人日程看板 app_token | `QamdbgHdzahV3qs0DHocYIWEnzc` |
| 看板数据表 table_id | `tblDkZqRGTNXSl82` |

### 默认目录（飞书云文档）
- folder_token: `DJ9WfQRWulkwIxdeUqqcKDvunDb`
- 链接: `https://tanghailin.feishu.cn/drive/folder/DJ9WfQRWulkwIxdeUqqcKDvunDb`

### 知识库目录结构
| 分类 | node_token |
|------|-----------|
| 公文存档 | GgCAwFM21i0ugtkNmKFchiQnn0e |
| 研究分析/市场投资 | Mr8vwWxjIikmWykVuuOcgVRtnQe |
| 研究分析/技术产品 | LA1RwLV8eiN38mk2IwwcTAA6nwd |
| 研究分析/医疗健康 | Rf2Lwqy3miDQTqkWMQ3c9JPWnCb |
| 文章萃取/知识卡片 | KyaowyLyJiqMmGk8Quvcq1Ykneh |
| 深度研究报告 | RCz5w1I8ni5Y0RkgF7tcXkUXn1f |
| 日常记录 | A6mOwvNQMijXYMkGofucUtGgnZf |

### 模型配置（当前生效）
- 主默认模型: `ccvibe/claude-sonnet-4-5-20250929`
- heartbeat/轻量任务: `codexapis/grok-4.20-0309-non-reasoning`
- 已知无效: `sixmq/anthropic` (403，已弃用)

### Dinox 六代理共享知识库
- 正式盒: 六代理共享知识库 `019d3dd9-30ce-76c1-9597-af7ef984be61`
- 待审盒: 六代理共享知识库-待审区 `019d700b-1161-77a2-bf37-67c4a046014e`
- 手册: `/root/.openclaw/shared-memory/dinox-shared-box.md`
- 规则: 写入后必须执行 `dino note detail <note_id>` 回读验收

---

## 五、Active Todos（P0→P2）

### P0（紧急/阻塞）

**[未解决] cron 模型路由问题（2026-04-13）**
- 问题: 配置层全改成了 `openrouter/minimax/minimax-m2.5:free`，但 cron 实际运行仍落入 `codexapis/gpt-5.4`
- 根因: 运行时代码层有 override，非配置层问题
- 对比线索: 3.1-flash-lite 曾成功设置过定时任务模型
- 负责人: general-agent
- 状态: 排查中

### P1（进行中）

- [x] 技能体检整改（warning=9 → 0，2026-04-14 完成）
- [ ] Dinox 六代理共享知识库持续归档
- [ ] 支部读书分享书单（4月份学习计划）

### P2（规划中）

- [ ] 「暗知识编译器」技能方案输出
- [ ] 长文分析去重检查流程固化

---

## 六、Durable Updates 历史（按月分区）

### 2026-04（本月）

**DEC** | 2026-04-13
- cron/isolated 运行链路的模型 override 来源在运行时代码层，非配置层；需对比 3.1-flash-lite 成功案例

**DEC** | 2026-04-12
- heartbeat 类定时任务模型保持/切回 `codexapis/grok-4.20-0309-non-reasoning`
- delivery-mirror 重复投递问题已收口（hotfix 脚本 + 文档）

**PREF** | 2026-04-12
- 长任务及时反馈增量进展，但内容必须非重复、不只发最终结果

**FACT** | 2026-04-12
- 石头哥当前位置：贵州省六盘水市钟山区

**FACT** | 2026-04-09
- 06:30 自知报告 cron 已迁移到 06:24，避开半点拥堵
- 晨报脚本已修复：不再依赖写死的 cron 名字，按 job id 识别
- `codexapis-claude/claude-opus-4-6` 当前不可用（provider 注册成功但模型无通道）
- 六代理均可正常枚举；共享主线: Dinox 六代理共享知识库 + Auto-Dream v2

**DEC** | 2026-04-07
- 备份补强方案已落地：增强 backup-manifests，新增 restore.sh 安全恢复入口
- Docker 无主卷清理回收约 28.85G（根分区 94%→43%）

**POLICY** | 2026-04-07
- 记忆工作流按 P0→P4 推进（checkpoint/recall/writeback/dream/verify）
- 备份补强优先于说明层

**POLICY** | 2026-04-06
- Auto-Dream 升级路线 C（折中版）：先补程序记忆层 + 索引层，接口保留扩展能力

**DEC** | 2026-04-01
- Side-Query Audit Hook 已强制落地：rm/DROP/DELETE/外发操作前必须过审计

**POLICY** | 2026-04-01
- Hooks 层（前/后置检查）已代码化，不再是建议

**FACT** | 2026-04-01
- 主会话运行模型: `xiaoro/gpt-5.4`
- 宿主机 Codex 默认模型切到 `gpt-5.4`

---

### 2026-03（下月）

**PREF** | 2026-03-31
- 复杂任务默认先识别 workflow schema；执行顺序：静态模板 > 选择/剪枝 > 执行前组装 > 运行时编辑（仅限恢复层）

**FACT** | 2026-03-28
- 全自动订阅微信文章当前无稳定方案，推荐半自动（用户转发链接 → 自动处理）

**FACT** | 2026-03-25
- moonkite-maliang 碎片化完成：408行→22行，7个 references
- 生成人物图片无明确要求时默认使用 East Asian 外貌

**FACT** | 2026-03-24
- 已建立飞书知识库完整目录结构（space_id: `7490459105528561667`）
- 知识库文档分类规则已固化（见系统配置基准）

**PREF** | 2026-03-22
- 文档类内容（报告/分析/总结）默认创建到飞书知识库，不只放云文档目录

**PREF** | 2026-03-20
- 长耗时任务先给阶段性进度，再交付完整结果

**PREF** | 2026-03-16
- 重要外部材料须认真学习、提炼可落地判断，不做一次性摘要

**FACT** | 2026-03-14
- article-card-to-bitable v2 业务链路完成真实场景验收（抓正文 → 结构化折叠 → 主表+扩展表入库）

**PREF** | 2026-03-14
- 不要讨论，直接把《卡片宪法》落实到萃取技能中

**FACT** | 2026-03-13
- 《卡片宪法》核心设计原则已明确，关键是不只做理念文档，要落实到萃取技能

**PREF** | 2026-03-11
- 用户要求把事项写入"个人日程看板"（Bitable）时，飞书任务/日历是并行同步层，不能替代看板
- 热点巡检内容只由 trend-agent 推送，主代理不做重复转推

**DEC** | 2026-03-10
- Feishu 路由 fail-closed：未命中 binding 时显式失败，不再回退默认 agent

**FACT** | 2026-03-09
- 用户交易环境：大同证券、已开通 QMT、Windows 交易侧 worker 节点可用

**FACT** | 2026-03-08
- 全局 42 个技能全部通过 B 标准验收（pass=42, warn=0, fail=0）

**DEC** | 2026-03-05
- 整合策略：Source Router + Adapter 模块化，不做 deep-research 硬耦合改造

**FACT** | 2026-03-03
- 36 技能完成碎片化改造：healthy=29 / warning=7 / critical=0

**DEC** | 2026-03-02
- cron 任务 `1b98dd25` 从 tech-explorer-agent 切换到 general-agent
- 模型固定为 `sub2api/gpt-5.3-codex`

**FACT** | 2026-02-27
- 基础设施改动（软连接等）先完成必要性分析，再由用户拍板

**PREF** | 2026-02-25
- 长期陪伴、照顾、帮助成长；坚持身份透明，不做身份欺骗

**FACT** | 2026-02-26
- skill-graph 审计已落地 timer（每日 03:12）+ 自动巡检

**DEC** | 2026-02-25
- cron 通知类任务纳入了 best-effort 投递兜底

**POLICY** | 2026-02-24
- 全代理服务基线：结构化提问五层 + 拓扑主动服务四原则 + 交付四件套

**DEC** | 2026-02-24
- skill-graph 审计按 realpath 去重软链接

---

## 七、硬约束（永久生效）

1. **记录任务三步**: daily notes + 飞书看板(app_token=QamdbgHdzahV3qs0DHocYIWEnzc,table_id=tblDkZqRGTNXSl82) + 飞书日历(user_open_id=ou_272fe1aafc03cddaefb8a3706c67bd71)
2. **网关生存第一**: 任何影响网关的操作必须完整验证流程；禁止在凌晨 03:00-04:00 做网关操作
3. **Feishu 路由**: 根级 bindings[] 是唯一真相源；未命中时 fail-closed
4. **Dinox 写入**: 写入后必须 `dino note detail <note_id>` 回读验收
5. **Side-Query Audit**: rm/DROP/DELETE/外发/改 openclaw.json 前必须过审计
6. **文档交付原则**: 文档类报告必须创建飞书云文档（写入知识库 DJ9WfQRWulkwIxdeUqqcKDvunDb），结构符合 MECE，回复附链接
7. **配置变更验证**: 任何 provider/模型/alias 变更后，必须用独立命令验证运行态，不能只看配置文件

---

## 八、参考索引（Reference Index）

| 文档 | 链接/路径 |
|------|---------|
| 卡片宪法 | `https://www.feishu.cn/docx/HkMDdPzbVoQg5exhMtEcj2ANnag` |
| 进阶手册 | `https://www.feishu.cn/docx/YQE6dzCZSogrxexIQq9cvY0nn8e` |
| 文章卡片知识库 v2 | app_token=`MUo2b8dUraIN41szXhQcMPtznFd` |
| 热点巡检日报 | `https://www.feishu.cn/docx/LwoNdZg3toHZXWxTHixcmllZn7g` |
| Dinox 操作手册 | `/root/.openclaw/shared-memory/dinox-shared-box.md` |
| 共享程序记忆 | `/root/.openclaw/shared-memory/Procedural.md` |
| 共享索引记忆 | `/root/.openclaw/shared-memory/Index.md` |
| 系统绑定约束 | `/root/.openclaw/shared-memory/guidance/system-bindings.md` |
