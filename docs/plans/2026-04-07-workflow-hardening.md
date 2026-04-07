# Workflow Hardening Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 严格审视 workflow_trace / dream_v2 相关工作流实现，砍掉无效冗余代码，补足稳定性护栏，确保行为可验证、可维护、可高效运行。

**Architecture:** 先做现状审计与证据收集，再按“冗余 / 稳定性 / 接口一致性 / 可测性”四个维度收敛。优先删除无价值路径，保留最小必要功能；所有改动都要求有测试或命令级验收覆盖。

**Tech Stack:** Python 3.12, unittest, CLI scripts (`scripts/workflow_trace.py`, `scripts/dream_v2.py`)

---

### Task 1: 审计当前实现与冗余点

**Files:**
- Modify: `docs/plans/2026-04-07-workflow-hardening.md`
- Read: `scripts/workflow_trace.py`
- Read: `scripts/dream_v2.py`
- Test: `tests/test_workflow_trace_features.py`
- Test: `tests/test_workflow_trace_runtime.py`

**Step 1: 盘点接口与重复逻辑**
Run: `sed -n '1,260p' scripts/workflow_trace.py && sed -n '1,360p' scripts/dream_v2.py`
Expected: 找到重复 summary 初始化、重复 dedupe、脆弱 stdout 管道等问题。

**Step 2: 运行现有测试建立基线**
Run: `python3 -m unittest tests.test_workflow_trace_features tests.test_workflow_trace_runtime -v`
Expected: 当前测试通过，作为重构安全网。

### Task 2: 先写失败测试，锁住稳定性缺口

**Files:**
- Modify: `tests/test_workflow_trace_runtime.py`
- Modify: `tests/test_workflow_trace_features.py`

**Step 1: 为 dream_v2 的 stdout 管道稳定性补测试**
- 增加“输出被下游提前关闭时不崩溃”的回归测试。

**Step 2: 为 workflow_trace 的批量扫描顺序/容错补测试**
- 增加坏 JSON trace 被跳过、不影响其它 trace 的测试。

**Step 3: 跑测试确认先失败**
Run: `python3 -m unittest tests.test_workflow_trace_runtime -v`
Expected: 新测试先失败，证明问题真实存在。

### Task 3: 做最小实现并删冗余

**Files:**
- Modify: `scripts/dream_v2.py`
- Modify: `scripts/workflow_trace.py`

**Step 1: 抽公共 contract/summary 初始化函数**
- 删除重复初始化块，统一由 helper 生成。

**Step 2: 修复 dream_v2 BrokenPipe 路径**
- 让 stdout 输出在 pipe 提前关闭时安静退出，不污染调用链。

**Step 3: 强化 workflow_trace 批量扫描容错**
- 坏 trace 跳过并继续，不因为单个脏文件拖垮 auto-check。

**Step 4: 删掉无效/重复分支**
- 只保留真实会用到的最小路径；相同行为只保留一份实现。

### Task 4: 全量验证与提交

**Files:**
- Modify: `docs/plans/2026-04-07-workflow-hardening.md`

**Step 1: 运行测试**
Run: `python3 -m unittest tests.test_workflow_trace_features tests.test_workflow_trace_runtime -v`
Expected: 全绿。

**Step 2: 运行命令级验收**
Run: 
- `python3 scripts/workflow_trace.py auto-check --trace-dir tasks/workflow-traces --threshold 3`
- `python3 scripts/dream_v2.py --json-out /tmp/dream_v2.verify.json`
Expected: 两条命令稳定返回，且不因坏 trace 或下游 pipe 中断而失败。

**Step 3: 提交**
Run:
- `git add scripts/workflow_trace.py scripts/dream_v2.py tests/test_workflow_trace_runtime.py tests/test_workflow_trace_features.py docs/plans/2026-04-07-workflow-hardening.md`
- `git commit -m "Harden workflow scripts and remove redundant paths"`
