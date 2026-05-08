# OpenClaw General Agent - Quick Start

> **Load this first** — Everything you need to get started in ~450 tokens

## 🎯 What This Is

OpenClaw workspace for general-agent. Six-agent system coordinator.

## 🚀 Quick Commands

```bash
# Check status
session_status

# Memory search
memory_search "query"

# Spawn sub-agent
sessions_spawn task="..." agentId="..."

# Check skills
openclaw skills check
```

## 📂 Core Files

- `AGENTS.md` - Behavior rules & protocols
- `SOUL.md` - Identity & tone
- `MEMORY.md` - Long-term memory (< 6000 chars)
- `USER.md` - About 石头哥

## 📚 Documentation

See `.claude/` for:
- `COMMON_MISTAKES.md` - Known issues
- `QUICK_START.md` - Common tasks
- `ARCHITECTURE_MAP.md` - System overview

Full docs in `docs/` (load on demand).

## 🔗 Key Resources

- Shared memory: `/root/.openclaw/shared-memory/`
- Skills: `~/.openclaw/skills/`
- Logs: `~/.openclaw/logs/`

---

**Next**: Read `AGENTS.md` for execution rules.
