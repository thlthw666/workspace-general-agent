# OpenClaw Backup Hardening Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 把当前 OpenClaw 备份从“应用级备份”升级到“准整机恢复”所需的最小可执行版本：补 systemd 单元备份范围、生成环境 manifests、提供 restore 脚本。

**Architecture:** 保持现有 `restic` + `S3` 备份链路不变，在备份前生成一组轻量 manifests（系统、依赖、Docker、systemd），并把这些 manifests 与关键 systemd 单元一起纳入备份。新增 restore 脚本负责把 snapshot 拉回到指定目录，并给出恢复后续步骤，默认不做危险的就地覆盖。

**Tech Stack:** Bash, restic, systemd, docker CLI, npm, python3, unittest

---

### Task 1: 建立回归护栏

**Files:**
- Create: `tests/test_openclaw_backup_scripts.py`
- Test: `/root/.openclaw/scripts/openclaw-backup.sh`
- Test: `/root/.openclaw/scripts/openclaw-restore.sh`

**Step 1: Write failing tests**
- 断言 backup 脚本包含 manifest 生成与 systemd 单元收集
- 断言 restore 脚本存在并能通过 `bash -n`

**Step 2: Run test to verify it fails**
Run: `python3 -m unittest tests.test_openclaw_backup_scripts -v`
Expected: FAIL because restore script 不存在，backup 脚本也还没补新逻辑

### Task 2: 强化 backup 脚本

**Files:**
- Modify: `/root/.openclaw/scripts/openclaw-backup.sh`

**Step 1: 增加 manifest 生成逻辑**
- 输出到 `/root/.openclaw/backup-manifests/latest`
- 生成 system-info / npm / pip / docker / apt / systemd 等快照

**Step 2: 扩大备份范围**
- 备份 `/etc/systemd/system/openclaw*.service`
- 备份 `/etc/systemd/system/openclaw*.timer`
- 备份 `/root/.config/systemd/user/*openclaw*`（若存在）
- 把 manifests 目录纳入备份

**Step 3: 保持现有 restic 行为**
- 继续增量备份、forget、prune、snapshots
- 不把 `node_modules` 全量硬塞进备份

### Task 3: 新增 restore 脚本

**Files:**
- Create: `/root/.openclaw/scripts/openclaw-restore.sh`

**Step 1: 提供安全恢复入口**
- 支持 `--snapshot` 和 `--target`
- 默认要求显式 target，避免误恢复到 `/`

**Step 2: 输出恢复后步骤提示**
- 提示 `systemctl daemon-reload`
- 提示启用/检查 timers/services
- 提示根据 manifests 重建依赖

### Task 4: 回归验证与提交

**Files:**
- Modify: `tests/test_openclaw_backup_scripts.py`
- Modify: `docs/plans/2026-04-07-openclaw-backup-hardening.md`

**Step 1: 运行测试**
Run: `python3 -m unittest tests.test_openclaw_backup_scripts -v`
Expected: PASS

**Step 2: 运行脚本语法检查**
Run:
- `bash -n /root/.openclaw/scripts/openclaw-backup.sh`
- `bash -n /root/.openclaw/scripts/openclaw-restore.sh`
Expected: PASS

**Step 3: 做轻量运行验证**
Run:
- `/root/.openclaw/scripts/openclaw-backup.sh --help || true`（如果未实现 help 可跳过）
- `RESTORE_TARGET=$(mktemp -d) /root/.openclaw/scripts/openclaw-restore.sh --help`
Expected: 至少 restore 脚本可输出用法

**Step 4: Commit**
Run:
- `git add tests/test_openclaw_backup_scripts.py docs/plans/2026-04-07-openclaw-backup-hardening.md`
- `git commit -m "Add backup hardening regression coverage"`
