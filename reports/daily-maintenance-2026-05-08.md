🔧 **每日系统健康报告** | 2026-05-08 03:00:38 (CST)
====================================
✅ 全部正常

ℹ️ **① 分层记忆维护** (`0.3s`, exit=0)
Layered memory maintenance completed
- workspace-general-agent: scanned=50, changed=12, archived=1
- workspace-cognitive-agent: scanned=33, changed=2, archived=1
- workspace-stock-analyst-agent: scanned=46, changed=7, archived=1
- workspace-tech-explorer-agent: scanned=48, changed=5, archived=1
- workspace-trend-agent: scanned=27, changed=2, archived=1
- workspace-writer-agent: scanned=32, changed=3, archived=1
- patched_agents_md=0
- shared_memory=/root/.openclaw/shared-memory
ℹ️ **② FIX Engine扫描** (`3.0s`, exit=0)
[scan] [FIX] 已记录 1ffb6ffc | P0 | 第186次 | 跨代理:True
  ⚠️  建议运行: fix_engine.py analyze && fix_engine.py sync
[FIX] 已记录 c39df9d9 | P0 | 第417次 | 跨代理:True
  ⚠️  建议运行: fix_engine.py analyze && fix_engine.py sync
[F | [analyze] [FIX] 分析完成，4 个修复候选:
  [P0] delivery_failed x193 -> 🌐跨代理
       飞书消息投递失败时，省略显式 target 参数，让系统自动路由到当前会话
  [P0] model_error x437 -> 🌐跨代理
       模型调用失败时，按 fallback 链切换：primary -> zhongzhuan:once -> sub2api | [sync] ok
ℹ️ **③ 技能图谱体检** (`5.4s`, exit=1)
[auditor] 🔍 Skill Graph Auditor - 开始体检
   扫描目录: /root/.openclaw/skills
   时间: 2026-05-08 03:00:41

✅ agent-autonomy-kit               68 lines    1632B  healthy
✅ agent-browser-clawdbot           56 lines    2184B  healthy
✅ agent-evolution-ledger           63 lines    2726B  healthy
✅ agent-reach                      43 lines    1269B  healthy
✅ apple                            48 lines    1159B  healthy
⚠ | [validator] 🔍 Skill Graph Validator - 改造质量检查
   扫描目录: /root/.openclaw/skills

✅ agent-browser-clawdbot (9 碎片, SKILL.md 56行)
✅ agent-evolution-ledger (11 碎片, SKILL.md 63行)
✅ article-card-to-bitable (2 碎片, SKILL.md 228行)
📋 baoyu-image-gen (14 碎片, SKILL.md 72行)
   └─ ⚠️ first-time-setup.md 存在但未被 SKILL.md 引用（孤立碎片）
   └─ ⚠️ preferences-schema.md 存在但未被 SKILL.md 引用（孤立碎片）
📋 bdpan-video-summary (1 碎片, SKILL.md 156行)
 
ℹ️ **④ 记忆进化写回** (`0.3s`, exit=1)
ERROR: memory-optimizer analyze failed
❌ 错误: 文件不存在: /root/.openclaw/workspace-cognitive-agent/memory/2026-05-07.md
ℹ️ **⑤ SOUL完整性守卫** (`0.1s`, exit=0)
issues:0 (ERROR:0) tickets:0

---
_由 general-agent 每日 03:00 自动生成_