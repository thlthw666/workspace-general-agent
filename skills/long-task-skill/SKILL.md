---
name: long-task-skill
description: Unified user-facing long-task skill for file-based orchestration across agent workspaces. Use when a user says “调用长任务技能”, “长任务技能”, “继续这个长任务”, wants a long-running task handed off queue-first, or needs reminder/report/inspection/long-form delivery routed into current-session, subagent, or cron. This is the discoverability wrapper over the shared orchestration-frontdoor core.
---

# Long Task Skill

This workspace adapter is the user-facing trigger surface for the shared orchestration core at `/root/.openclaw/skills/orchestration-frontdoor-shared`.
It exists so agents can match “长任务技能” directly instead of relying on the internal name `orchestration-frontdoor`.

## Use This Adapter For

- direct intent like “调用长任务技能” / “长任务技能” / “继续这个长任务”
- queue-first long-running orchestration that should decide between current-session / subagent / cron
- reminder / report / inspection / long-form delivery tasks that need the shared orchestration frontdoor
- wrapper commands such as:
  - `python3 skills/long-task-skill/scripts/frontdoor_write.py ...`
  - `python3 skills/long-task-skill/scripts/subagent_progress_runner.py ...`
  - `python3 skills/long-task-skill/scripts/subagent_closeout_runner.py ...`

## User-Visible Progress Contract

Long tasks are not allowed to go “silent until done”.
For any user-facing long task, treat progress delivery as part of the workflow, not optional narration.

### Hard Triggers For A Progress Update

When any one of the following happens, send the user a concise progress update:
1. **15 seconds have passed** since task start and final delivery is not ready
2. **first external write failed** (for example `feishu_doc`, `message`, external API write)
3. **execution plan changed** (for example from direct write → chunked write / attachment fallback)
4. **near-finish state** is reached but one last delivery step is still pending

### Progress Message Format

Every progress update should include these four fields:
- 已完成
- 当前卡点
- 已切换方案
- 下一次更新点

If a field is empty, explicitly write `无` instead of omitting it.

### Anti-Patterns

Do **not**:
- dump internal commentary as if it were user-visible progress
- send multiple low-information “我再看一下 / 我继续查” style updates
- wait until the very end to reveal that earlier writes failed

Do:
- send fewer but higher-signal updates
- only send a new update when there is **new information** or a **real state change**
- make failures and fallback switches visible immediately

## Relationship To `orchestration-frontdoor`

- `long-task-skill` is the discoverability-first entry
- `orchestration-frontdoor` remains the compatibility-first entry
- both point to the same shared source-of-truth and wrapper scripts
- historical automations may keep using `skills/orchestration-frontdoor/...`; new natural-language triggering should prefer this long-task entry

## Shared Core Files

Read the shared core when you need the full workflow or reference docs:
- core skill: `/root/.openclaw/skills/orchestration-frontdoor-shared/SKILL.md`
- shared boundary: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/shared-boundary.md`
- trigger mapping: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/trigger-mapping.md`
- skill catalog refresh lifecycle: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/skill-catalog-refresh.md`
- task classes: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/task-classes.md`
- runtime choice: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/runtime-selection.md`
- file mapping: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/file-mapping.md`
- write boundaries: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/write-boundaries.md`
- task ledger read model: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/task-ledger.md`
- mixed-source reply contract: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/reply-contract.md`
- execution bridge: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/execution-bridge.md`
- subagent launcher: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/subagent-launcher.md`
- subagent progress: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/subagent-progress.md`
- subagent closeout: `/root/.openclaw/skills/orchestration-frontdoor-shared/references/subagent-closeout.md`

## Adapter Rule

Use this adapter when the request is phrased in user language (“长任务技能”).
Use `orchestration-frontdoor` only when preserving legacy prompt/script paths.
