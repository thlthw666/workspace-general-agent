# shared-memory/ 整理报告
**日期**: 2026-04-13 | **操作**: 跨代理共识过滤 + 去重 + 归档

---

## 执行摘要

| 文件/目录 | 状态 | 原因 |
|-----------|------|------|
| Index.md | 保留（136行） | 实体索引，多代理共用 |
| Procedural.md | 保留（420行） | 共享 SOP，跨代理共识 |
| guidance/system-bindings.md | 保留 | 永久硬约束，6代理共用 |
| guidance/*.md | 保留 | 各专项 guidance |
| agent-runtime-rules-v2.md | **降级保留** | 内容庞大(729行)，部分与Procedural.md重复；建议后续合并 |
| handoff.md | 保留 | 跨代理交接协议 |
| dinox-shared-box.md | 保留 | 六代理共用知识库操作手册 |
| FACT/POLICy/ 分月文件 | **建议归档** | 内容已合并入 MEMORY.md Durable Updates |
| world-brain/ | **建议精简** | 大量已过期日记录入文档 |
| ljg-skills/ | **建议移出** | 个人技能包，非跨代理共识 |
| feishu-bitable-snapshot.md | 待定 | 状态快照，需确认是否仍有效 |
| feishu-long-doc-delivery-sop.md | 保留 | SOP，当前有效 |
| records/ | **建议归档** | 历史记录，已过期 |

---

## 二、详细分析

### 2.1 保留（跨代理共识，未重复）

| 文件 | 保留理由 |
|------|---------|
| `Index.md` | I-ENTITIES/I-MODELS/I-FILES 等实体索引；多代理共用真相源 |
| `Procedural.md` | P-SOP 核心层；跨代理共享"怎么做"逻辑 |
| `guidance/system-bindings.md` | Feishu/微信/时区/文档输出等永久约束 |
| `guidance/heartbeat.md` | heartbeat 信号驱动规则 |
| `guidance/long-task.md` | 长任务信号规则 |
| `guidance/feishu-delivery.md` | 飞书文档交付规则 |
| `guidance/dangerous-ops.md` | 高危操作审计规则 |
| `guidance/correction.md` | 纠正信号处理 |
| `guidance/swarm-coordination.md` | 多代理协作规则 |
| `handoff.md` | 代理间交接协议 |
| `dinox-shared-box.md` | 六代理共用 Dinox 知识库手册 |
| `workflow-schema-v1.md` | 工作流 Schema 定义 |
| `asset-discovery-protocol.md` | 资产调研协议 |

### 2.2 降级保留（内容有价值但需整理）

| 文件 | 问题 | 建议动作 |
|------|------|---------|
| `agent-runtime-rules-v2.md` (729行) | 大量内容与 Procedural.md 重复；R-FIX 规则已精简摘要入 MEMORY.md | 后续将 agent-runtime-rules 合并入 Procedural.md；当前保留作为详细参考 |
| `world-brain/` 目录 | 含历史日记录入（2026-04-03~2026-04-13），部分已过期 | 保留 README.md + schema.md；其余归档 |
| `ljg-skills/` 目录 | 个人技能包（ljg-writes/ljg-travel/ljg-card 等），非跨代理共识 | 建议移入 `/root/.openclaw/vendor/ljg-skills/`（已有）或 workspace-writer-agent/；不再作为 shared-memory |

### 2.3 建议归档（内容已合并入 MEMORY.md，不再需要跨代理共用）

| 文件 | 归档原因 |
|------|---------|
| `FACT/facts-2026-03-31.md` | 已提炼为 Durable Updates 入 MEMORY.md |
| `POLICY/policies-2026-03-31.md` | 同上 |
| `world-brain/daily/README.md`（历史日期条目） | 已过期，精华已入 Durable Updates |
| `records/README.md` | 历史记录，无跨代理共识价值 |
| `ljg-skills/skills/ljg-*/` 全部 | 个人技能，非共用 |

---

## 三、与 MEMORY.md 去重检查

| 内容 | shared-memory 位置 | MEMORY.md 位置 | 处理 |
|------|-------------------|---------------|------|
| 系统绑定硬约束 | guidance/system-bindings.md | MEMORY.md 第七节（引用） | MEMORY.md 引用路径，不复制内容 |
| Feishu 账号绑定表 | — | MEMORY.md 第四节 | MEMORY.md 是 master |
| Dinox 知识库手册 | dinox-shared-box.md | MEMORY.md 参考索引 | 两者并存，dinox-shared-box.md 是详细手册 |
| R-FIX 规则 | agent-runtime-rules-v2.md | MEMORY.md 精简摘要 | 详细版本保留在 agent-runtime-rules-v2.md |
| 六代理索引 | — | MEMORY.md 第四节 | MEMORY.md 是 master |

---

## 四、删除清单（需用户确认）

以下文件/目录建议移入 `.trash-memory-2026-04-13/`，用户确认后执行：

```bash
# 建议删除（移动到.trash）
/root/.openclaw/shared-memory/ljg-skills/skills/ljg-*     # 个人技能包，非共用
/root/.openclaw/shared-memory/records/                     # 历史记录，已过期
/root/.openclaw/shared-memory/FACT/facts-2026-03-31.md    # 已合并入 MEMORY.md
/root/.openclaw/shared-memory/POLICY/policies-2026-03-31.md # 已合并入 MEMORY.md
/root/.openclaw/shared-memory/world-brain/archive/          # 历史归档，可删除
# world-brain/daily/ 保留最新，清理 2026-04-10 之前的旧条目
```

---

## 五、后续行动

1. **立即**: 用户确认删除清单后执行移动
2. **短期（1周内）**: 将 `agent-runtime-rules-v2.md` 中的非重复内容合并入 `Procedural.md`，然后删除 `agent-runtime-rules-v2.md`
3. **中期（1个月内）**: world-brain/ 精简至只保留 README + schema + 最新30天日记录入
