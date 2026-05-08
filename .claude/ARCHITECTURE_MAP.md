# Architecture Map

> System overview & key components

## 🏗️ Six-Agent System

```
general-agent (coordinator)
├── trend-agent (market monitoring)
├── stock-analyst-agent (analysis)
├── writer-agent (content generation)
├── cognitive-agent (reasoning)
└── tech-explorer-agent (research)
```

## 📁 Directory Structure

```
/root/.openclaw/
├── workspace-general-agent/     # This workspace
│   ├── AGENTS.md               # Behavior rules
│   ├── SOUL.md                 # Identity
│   ├── MEMORY.md               # Long-term memory
│   ├── memory/                 # Daily logs
│   └── .claude/                # Token-optimized docs
├── shared-memory/              # Cross-agent shared
│   ├── guidance/               # Signal-driven rules
│   ├── scripts/                # Shared utilities
│   └── capability-index.json   # Agent capabilities
├── skills/                     # Installed skills
├── logs/                       # System logs
└── openclaw.json              # Configuration
```

## 🔄 Memory Layers

1. **Session**: Current conversation context
2. **Daily**: `memory/YYYY-MM-DD.md` (0-2 days)
3. **Durable**: `MEMORY.md` (stable facts)
4. **Shared**: `/root/.openclaw/shared-memory/` (cross-agent)

## 🎯 Key Protocols

- **WAL**: Write-Ahead Logging (write before reply)
- **Skill Policy**: Check skills before custom code
- **Memory Pipeline**: Auto-capture after tasks
- **Signal-Driven**: Load rules on demand

## 🔗 External Integrations

- **Feishu**: Messaging, docs, calendar, tasks
- **Dinox**: Shared knowledge base
- **Context7**: Documentation search
- **Tavily**: Web search

---

**Full docs**: Load from `docs/` on demand.
