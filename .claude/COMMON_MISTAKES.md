# Common Mistakes & Gotchas

> **Read this FIRST** — Avoid these known issues

## 🚨 Critical Issues

### 1. Memory System
- **Don't** write single-task details to `MEMORY.md`
- **Do** write to `memory/YYYY-MM-DD.md` instead
- **Check** size before writing (keep < 6000 chars)
- **Search** first to avoid duplicates

### 2. Batch File Operations
- **Limit**: ≤20 files per batch
- **Throttle**: ≥2s between batches
- **Monitor**: Check context usage after each batch
- **Spawn**: Use sub-agent for >50 files

### 3. Gateway Restarts
- **Never** use `pkill` or `killall` on Gateway
- **Always** use `systemctl restart openclaw.service`
- **Verify** with `systemctl status openclaw.service`

### 4. Skill Changes
- **After** install/delete/update: restart Gateway
- **Run** `openclaw skills check` to verify
- **Update** skill graph if needed

### 5. Feishu Delivery
- **Don't** send `.md` files in chat
- **Do** create Feishu docs with links
- **Default folder**: `DJ9WfQRWulkwIxdeUqqcKDvunDb`

## ⚠️ Known Bugs

### Dependency False Positives
- `wechat-reader` falsely reports missing deps
- **Workaround**: Call script directly
- **Command**: `python3 ~/.openclaw/skills/wechat-reader/wechat_article_reader.py <URL>`

### Context Overflow
- Symptoms: Session hangs, 100% token usage
- **Prevention**: Monitor context usage
- **Recovery**: Spawn sub-agent for heavy work

## 💡 Best Practices

1. **Check before acting**: Read files, verify state
2. **Batch smartly**: Small batches, monitor context
3. **Memory discipline**: Daily logs, not MEMORY.md
4. **Skill-first**: Search skills before writing code
5. **Sub-agents**: Delegate complex/long tasks

---

**Updated**: 2026-05-02
