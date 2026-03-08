# Skills 安装 SOP 与验收工具 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为当前 OpenClaw Linux 环境补齐 Skills 安装 SOP、安装/同步检查脚本、安装后验收脚本，并对已安装技能执行一次全量检测。

**Architecture:** 以 `/root/.openclaw/skills` 为单一技能根目录，分成“目录同步检查”和“安装后验收”两层脚本。前者只检查路径与结构，后者检查 `SKILL.md` 与基础元数据质量。最终以终端摘要 + 可选 JSON 输出承载结果。

**Tech Stack:** Python 3 标准库、Markdown 文档、Git

---

### Task 1: 写环境适配版 SOP 文档

**Files:**
- Create: `docs/plans/2026-03-08-skills-install-sop.md`

**Step 1: 写文档草稿**
- 覆盖安装前检查、ClawHub/GitHub 双路径、同步目录、验收、常见错误。

**Step 2: 自检路径与命令**
Run: `grep -nE '/root/\.openclaw/skills|clawhub|SKILL.md' docs/plans/2026-03-08-skills-install-sop.md`
Expected: 输出命中行，说明关键路径与命令已落文。

**Step 3: Commit**
```bash
git add docs/plans/2026-03-08-skills-install-sop.md
git commit -m "docs: add skills install sop"
```

### Task 2: 实现安装/同步检查脚本

**Files:**
- Create: `scripts/check_skills_sync.py`

**Step 1: 写最小实现**
- 扫描 skills 根目录
- 输出每个目录的根级 `SKILL.md`、嵌套 `SKILL.md`、软链接、规范化名称冲突情况

**Step 2: 运行脚本验证**
Run: `python3 scripts/check_skills_sync.py --skills-dir /root/.openclaw/skills`
Expected: 成功输出 summary，列出 pass/warn/fail 统计

**Step 3: Commit**
```bash
git add scripts/check_skills_sync.py
git commit -m "feat: add skills sync checker"
```

### Task 3: 实现安装后验收脚本

**Files:**
- Create: `scripts/verify_skills_install.py`

**Step 1: 写最小实现**
- 检查根级 `SKILL.md`
- 校验非空、title、description、frontmatter、常见相对链接存在性
- 输出 PASS/WARN/FAIL

**Step 2: 运行脚本验证**
Run: `python3 scripts/verify_skills_install.py --skills-dir /root/.openclaw/skills`
Expected: 成功输出 summary 与问题清单

**Step 3: Commit**
```bash
git add scripts/verify_skills_install.py
git commit -m "feat: add skills install verifier"
```

### Task 4: 对当前已安装技能执行全量检测

**Files:**
- Modify: `memory/2026-03-08.md`

**Step 1: 跑两份脚本**
Run:
```bash
python3 scripts/check_skills_sync.py --skills-dir /root/.openclaw/skills
python3 scripts/verify_skills_install.py --skills-dir /root/.openclaw/skills
```
Expected: 生成可读摘要，能识别异常技能目录

**Step 2: 记录结果**
- 把检测摘要写入 `memory/2026-03-08.md`

**Step 3: Commit**
```bash
git add memory/2026-03-08.md
git commit -m "log skills verification results"
```
