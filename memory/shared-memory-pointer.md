tags: [memory, shared, lifecycle:P1]
lifecycle: P1

# Shared Memory Pointer

- Workspace: `workspace-general-agent`
- Shared path: `/root/.openclaw/shared-memory`
- Shared abstract: `/root/.openclaw/shared-memory/.abstract`
- Shared index: `/root/.openclaw/shared-memory/Index.md`
- Local audit report: `/root/.openclaw/workspace-general-agent/reports/memory-mece/memory-mece-audit-2026-04-08.md`
- Rule: 跨代理稳定且去敏后的结论进入 shared-memory；原始上下文、碎片记录与执行细节保留在本地 memory/ 与 memory-system/。
- Fragment policy: `YYYY-MM-DD-HHMM.md` 先并入同日主文件，再归档到 `memory/archive/merged-fragments/YYYY-MM/`。
