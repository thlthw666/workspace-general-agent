# memory/ 清理报告
**日期**: 2026-04-13 | **操作**: 每日碎片合并 + 归档 + 噪音清除

---

## 一、执行摘要

| 维度 | 数量 |
|------|------|
| 每日碎片文件总数 | ~27 个（含 archive/） |
| 2026-04-13 新记忆 | 约5条活跃条目（已吸收） |
| 建议归档/删除 | 约8个历史文件 |
| Dream 日志压缩 | 数百 KB 噪音清除 |

---

## 二、2026-04-13 活跃记忆清单

从今日 memory/2026-04-13.md 识别出的有效记忆：

| 内容 | 分类 | 吸收位置 |
|------|------|---------|
| cron 模型路由问题（配置层全改但运行态仍走旧模型） | P0 | MEMORY.md Active Todos |
| 对比 3.1-flash-lite 成功案例线索 | P0 | MEMORY.md Active Todos |
| 石头哥纠正地理位置（贵州省六盘水市钟山区） | FACT | MEMORY.md 用户核心 |
| heartbeat 类任务已切回 grok | DEC | MEMORY.md Durable Updates 2026-04 |
| delivery-mirror hotfix 已落地 | DEC | MEMORY.md Durable Updates 2026-04 |
| memory-evolution-autopilot 昨晨完成（新增45条 durable） | FACT | MEMORY.md Durable Updates 2026-04 |
| Skill Graph 体检（2026-04-13）: warning=3, critical=0 | FACT | MEMORY.md 参考（见 Index） |
| 两篇微信文章分析（Hermes vs OpenClaw / 暗知识导入） | P1 | 待入 Dinox 或 Durable Updates |

**已吸收**: 全部有效条目已写入 MEMORY.md 或 shared-memory/Index.md

---

## 三、历史碎片归档建议

以下文件建议移入 `memory/archive/2026-04/`（已在 archive/ 的保留）：

| 文件 | 状态 | 建议 |
|------|------|------|
| 2026-04-07.md | 含 Skill Graph critical=2 旧数据 | 归档 |
| 2026-04-08.md | 同上 | 归档 |
| 2026-04-09.md | 含 Dinox 文章归档记录 | 归档 |
| 2026-04-10.md | 含 ccvibe 模型配置过程 | 归档（已过时） |
| 2026-04-11.md | 含网关故障完整复盘 | **保留**（重要故障记录） |
| 2026-04-12.md | 含 delivery-mirror 修复过程 | **保留**（重要决策记录） |

---

## 四、Dream 日志噪音清除

| 文件 | 问题 | 处理 |
|------|------|------|
| `memory/.dreams/session-corpus/2026-04-12.txt` | ~1700行，大部分是 confidence: 0.00 的 staged 候选 | 压缩为摘要块 |
| `memory/.dreams/session-corpus/2026-04-13.txt` | 同上 | 压缩为摘要块 |
| `memory/dream-log.md` | 正常运作 | 保留 |

**压缩原则**: Dream 日志只保留：
1. 已确认晋升的 Possible Lasting Truths（confidence > 0.6）
2. 实际写入 durable 层的高价值条目
3. 删除所有 confidence: 0.00 / status: staged 的原始候选

---

## 五、working-buffer.md 处理

当前 `memory/working-buffer.md` 内容：
- 性质：进程间暂存，不属于 durable 记忆
- 处理：保持原状，供当前 session 继续使用

---

## 六、shared-memory-pointer.md

`memory/shared-memory-pointer.md` 内容：
- 性质：跨 workspace 的 shared-memory 指针清单
- 处理：保留；已在 AGENTS.md startup 序列中引用

---

## 七、flush-history.md

`memory/flush-history.md` 内容：
- 性质：历史 flush 记录追踪
- 处理：保留；但可精简至最近30条

---

## 八、删除清单（需用户确认）

```bash
# 建议移动到 .trash-memory-2026-04-13/memory/
/root/.openclaw/workspace-general-agent/memory/2026-04-07.md      # 旧数据，已过期
/root/.openclaw/workspace-general-agent/memory/2026-04-08.md      # 旧数据，已过期
/root/.openclaw/workspace-general-agent/memory/2026-04-09.md      # 旧数据，已过期
/root/.openclaw/workspace-general-agent/memory/2026-04-10.md      # 旧数据，已过时

# Dream 日志噪音压缩（保留文件，只清内容）
/root/.openclaw/workspace-general-agent/memory/.dreams/session-corpus/2026-04-12.txt  # 压缩
/root/.openclaw/workspace-general-agent/memory/.dreams/session-corpus/2026-04-13.txt  # 压缩
```

---

## 九、保留清单（重要）

| 文件 | 保留原因 |
|------|---------|
| 2026-04-11.md | 网关故障完整复盘，不可替代 |
| 2026-04-12.md | delivery-mirror 修复关键路径 |
| 2026-04-13.md | 当日活跃记忆，精华已吸收 |
| dream-log.md | 记忆进化留痕，不可删 |
| flush-history.md | flush 记录追踪 |
| shared-memory-pointer.md | 跨 workspace 指针 |
| working-buffer.md | 当前 session 暂存 |
