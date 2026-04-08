# findings.md

## 已确认资产
- 目标工作区：
  - /root/.openclaw/workspace-general-agent
  - /root/.openclaw/workspace-cognitive-agent
  - /root/.openclaw/workspace-stock-analyst-agent
  - /root/.openclaw/workspace-tech-explorer-agent
  - /root/.openclaw/workspace-trend-agent
  - /root/.openclaw/workspace-writer-agent
- 非目标：/root/.openclaw/workspace-main

## 现成脚本能力边界
### memory_lifecycle_maintenance.py
- 能做：lifecycle 打标、.abstract 重建、共享层初始化、过期归档、shared pointer、AGENTS.md 同步段落
- 不能做：逐条 MECE 分类审计、跨层重复检查、Durable/Procedural/Index 归位判定、审计报告输出

### memory_evolution_autopilot_v2.py
- 能做：从 daily 提取 DEC/PREF/FACT/POLICY，去重写入 MEMORY.md，并同步 shared-memory/global-decisions.md
- 能做：调用 lifecycle maintenance、memory-optimizer analyze/optional optimize
- 不能做：全量逐文件整理、memory-system 全套一致性校准、每工作区问题报告

## 本轮整理口径（MECE）
- Daily：当天进展、阶段结果、临时判断、当前阻塞
- Durable：稳定偏好、长期决策、长期有效事实、长期政策
- Procedural：可复用 SOP、排错路径、固定工作流约束
- Index：doc 链接、token、ID、文件路径、message_id 等实体索引
- Shared：跨代理复用、去敏后的稳定结论

## 已知现象
- 多个工作区存在 `YYYY-MM-DD-HHMM.md` 碎片文件
- 多个工作区已有 `memory-system/{About,Evolution-Rules,Growth-Log.abstract,Index,Observations,Procedural}.md`
- shared-memory/guidance 已存在长任务、多代理、记忆操作规范

## 2026-04-08 MECE 规范整理实测结果
- 已新增专项脚本：`scripts/memory_mece_normalize.py`
- 已完成 6 工作区碎片归并与归档：总碎片 91 个，全部并入对应主日记并归档到 `memory/archive/merged-fragments/YYYY-MM/`
- 已为 6 工作区重建 `memory/.abstract`，并统一补写/校准 `memory/shared-memory-pointer.md`
- 已为 6 工作区补写本地边界锚点：`memory-system/Procedural.md` 新增 `P-MEM-2026-04-08-01`；`memory-system/Index.md` 新增 `I-MEM-2026-04-08-01`
- 已产出 6 份本地审计报告：`reports/memory-mece/memory-mece-audit-2026-04-08.md`
- 已完成 shared-memory 去敏收口：`/root/.openclaw/shared-memory/memory-mece-rollup-2026-04-08.md`，并同步 shared `Procedural.md` / `Index.md` / `.abstract`
- 总 manifest：`/root/.openclaw/workspace-general-agent/reports/memory-mece/memory-mece-manifest-2026-04-08.json`

## 来自历史记忆的约束
- 先召回，任务中 checkpoint，任务后分层写回，空闲时自动整理（Source: sessions/e63f9a45-8993-4acf-8b9e-a7a505ff8d3b.jsonl#L36-L38）
- 2026-04-06 已做过 6 工作区分层维护，但本轮要求更进一步做 MECE 规范整理（Source: memory/2026-04-06.md#L1-L38）
- 当前多代理工作流方向：优先轻量结构化改造，不做全动态图重构（Source: MEMORY.md#L596-L633）
