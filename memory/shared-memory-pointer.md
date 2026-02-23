tags: [memory, shared, lifecycle:P1]
lifecycle: P1

# Shared Memory Pointer

- Shared path: `/root/.openclaw/shared-memory`
- Index file: `/root/.openclaw/shared-memory/.abstract`
- Rule: 跨 Agent 的稳定结论写入 shared-memory；原始私密上下文保留在各自本地 memory。
- Compatibility: 现有 `memory_search` 默认只检索当前 workspace 的 `memory/*.md`，因此保留本指针文件用于可发现性。
