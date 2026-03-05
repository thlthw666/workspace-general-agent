# Findings

## 现状
- `scripts/memory_lifecycle_maintenance.py` 已有分层记忆与 shared-memory 初始化能力。
- `/root/.openclaw/shared-memory/` 已存在，但缺少“共享灵魂”结构化模板与自动校验。
- HEARTBEAT.md 原先未包含“共享灵魂一致性巡检”项。

## 新增落地
- 新脚本：`scripts/shared_soul_guard.py`
  - 初始化共享灵魂模板：目标/证据/失败/记忆四类模板。
  - 校验禁止项：噪声对话、未验证猜测、凭据泄漏。
  - 支持报告输出：`logs/shared-soul-guard.json`。
  - 支持自动修复：`--autofix-missing-fields`（仅补结构字段，不改语义内容）。
  - 支持工单输出：`--emit-tickets`（输出 JSON + Markdown 修复工单）。
- 新增心跳巡检项：`HEARTBEAT.md` 增加“4.1 共享灵魂一致性巡检”，并接入自动修复 + 工单落盘命令。
- 已执行验证：`python3 scripts/shared_soul_guard.py --strict --autofix-missing-fields --emit-tickets --report logs/shared-soul-guard.json` 返回 ok=true。
