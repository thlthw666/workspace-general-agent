# Quick Start Guide

> Common tasks & commands

## 📝 Memory Operations

```bash
# Search memory
memory_search "keyword"

# Get full chunk
memory_get --chunkId "chunk_xxx"

# Timeline context
memory_timeline --chunkId "chunk_xxx"
```

## 🤖 Sub-Agent Management

```bash
# Spawn isolated sub-agent
sessions_spawn task="..." agentId="trend-agent"

# Spawn with context (rare)
sessions_spawn task="..." context="fork"

# List sub-agents
subagents action=list

# Kill sub-agent
subagents action=kill target="session_key"
```

## 🛠️ Skill Management

```bash
# Search skills
skill_search query="description"

# Get skill details
skill_get --skillId "skill_id"

# Install skill
skill_install --skillId "skill_id"

# Check health
openclaw skills check
```

## 📊 System Status

```bash
# Session status
session_status

# Gateway status
systemctl status openclaw.service

# Logs
tail -f ~/.openclaw/logs/gateway.log
```

## 🔍 File Operations

```bash
# Read file
read path="file.md"

# Write file
write path="file.md" content="..."

# Edit file
edit path="file.md" edits=[...]
```

## 🌐 Web Operations

```bash
# Fetch URL
web_fetch url="https://..."

# Search web
web_search query="..."

# Browser automation
browser action=open url="..."
```

---

**Tip**: Use `skill_search` before writing custom code.
