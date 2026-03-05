# HEARTBEAT.md - 心跳维护任务清单

> 每次收到 Heartbeat 时，按优先级顺序执行以下检查任务。
> 如无需处理，回复 `HEARTBEAT_OK`。

---

## 🔴 高优先级

### 1. 智能触发检查

**执行条件**: 每次 Heartbeat

- [ ] 检查 systemd 定时器 `openclaw-trigger.timer` 是否 active（自动每 30 分钟触发）
- [ ] 查看 `logs/trigger.log` 最新时间戳是否延迟 > 35 分钟
- [ ] 若定时器异常：先重启 timer，再验证一次 service 手动跑通
- [ ] 仅在异常时手动补触发：`python3 scripts/trigger.py`

**命令示例**:
```bash
# 1) 检查定时器状态（应为 active/waiting）
systemctl status openclaw-trigger.timer --no-pager | sed -n '1,40p'

# 2) 检查最近触发日志
ls -la logs/trigger.log 2>/dev/null || echo "无触发日志"
tail -20 logs/trigger.log 2>/dev/null

# 3) 异常修复（定时器停掉/日志滞后）
sudo systemctl daemon-reload
sudo systemctl enable --now openclaw-trigger.timer
sudo systemctl start openclaw-trigger.service

# 4) 手动补触发（仅异常时）
cd /root/.openclaw/workspace-general-agent && python3 scripts/trigger.py
```

---

### 2. 上下文管理

**执行条件**: 每次 Heartbeat

- [ ] 运行 `session_status` 检查上下文使用率
- [ ] 如使用率 > 70%，执行主动 Flush
- [ ] 记录 Flush 历史和原因到 `memory/flush-history.md`

**命令示例**:
```bash
# 检查上下文使用率
session_status

# 超过阈值时执行 Flush
# 1. 保存当前会话关键决策到 memory/YYYY-MM-DD.md
# 2. 记录 Flush 原因
```

---

### 3. MEMORY.md 自动更新检查

**执行条件**: 每次 Heartbeat

- [ ] 检查今日是否有新的记忆提炼产出
- [ ] 验证 MEMORY.md 结构完整性
- [ ] 检查是否有过期/无效的记忆条目
- [ ] 确认用户偏好更新是否已同步

**命令示例**:
```bash
# 检查 MEMORY.md 最后更新时间
stat MEMORY.md | grep Modify

# 验证关键段落存在
grep -A2 "核心偏好" MEMORY.md > /dev/null && echo "✓ 核心偏好段落存在"
grep -A2 "决策记录" MEMORY.md > /dev/null && echo "✓ 决策记录段落存在"

# 检查记忆提炼产出
ls -lt memory/*.md | head -5
```

---

### 4. 记忆管理维护

**执行条件**: 每次 Heartbeat

- [ ] 检查今日记忆文件 `memory/$(date +%Y-%m-%d).md` 是否存在
- [ ] 运行 memory analyze 分析质量
- [ ] 如需优化，运行 memory optimize
- [ ] 检查 `.optimized.md` 文件生成
- [ ] 提炼精华更新到 `MEMORY.md`
- [ ] 清理 30 天前的旧记忆文件

**命令示例**:
```bash
# 检查今日记忆文件
ls -la memory/$(date +%Y-%m-%d).md

# 分析记忆质量（如 skill 存在）
cd skills/memory-optimizer && python3 analyze.py

# 优化记忆
cd skills/memory-optimizer && python3 optimize.py

# 清理 30 天前的旧文件
find memory/ -name "*.md" -mtime +30 -not -name "MEMORY.md" -delete
```

### 4.1 共享灵魂一致性巡检（新增）

**执行条件**: 每次 Heartbeat（轻量校验）

- [ ] 运行 `shared_soul_guard.py`，确保共享层模板齐全
- [ ] 自动补齐 records 缺失结构字段（frontmatter/必填键）
- [ ] 校验共享内容是否命中禁止项（噪声对话、未验证猜测、凭据泄漏）
- [ ] 发现问题时输出守卫报告 + 修复工单并触发告警

**命令示例**:
```bash
cd /root/.openclaw/workspace-general-agent
python3 scripts/shared_soul_guard.py \
  --strict \
  --autofix-missing-fields \
  --emit-tickets \
  --report logs/shared-soul-guard.json \
  --tickets-json tasks/shared-soul-fix-tickets.json \
  --tickets-md tasks/shared-soul-fix-tickets.md
```

---

## 🟡 中优先级

### 5. 跨代理同步状态检查

**执行条件**: 每日 2-4 次

- [ ] 检查主代理与子代理状态同步
- [ ] 验证 AGENTS.md 配置一致性
- [ ] 检查待同步任务队列
- [ ] 确认 SOUL.md 和 USER.md 已更新到所有代理

**命令示例**:
```bash
# 检查代理配置文件
cat AGENTS.md | head -20

# 检查待同步任务
ls -la tasks/ 2>/dev/null || echo "无任务目录"

# 检查同步日志
tail -30 logs/sync.log 2>/dev/null || echo "无同步日志"
```

---

### 6. 记忆质量监控

**执行条件**: 每日 1-2 次

- [ ] 检查记忆文件大小是否异常增长（单文件 > 500KB）
- [ ] 检查是否有空文件（0KB）或极小文件（< 100B）
- [ ] 检查语义标签使用情况（标签覆盖率 > 80%）

**命令示例**:
```bash
# 检查文件大小异常
find memory/ -name "*.md" -size +500k -ls

# 检查空文件或极小文件
find memory/ -name "*.md" -size -100c -ls

# 统计语义标签使用情况
grep -r "^tags:" memory/ | wc -l
```

---

### 7. 系统健康检查

**执行条件**: 每日 1-2 次

- [ ] 检查 memory-optimizer 技能完整性
  - `skills/memory-optimizer/` 目录存在
  - `analyze.py` 和 `optimize.py` 可执行
- [ ] 检查 cron 任务是否正常运行（如有配置）
- [ ] 检查 Skill-Graph 自动整改工单链路
  - `openclaw-skill-graph-remediation.timer` 为 active/waiting
  - `logs/skill-graph-remediation.log` 最近写入 < 26h
- [ ] 检查日志文件大小（> 10MB 需清理）

**命令示例**:
```bash
# 检查 memory-optimizer 技能
ls -la skills/memory-optimizer/
test -x skills/memory-optimizer/analyze.py && echo "analyze.py OK"
test -x skills/memory-optimizer/optimize.py && echo "optimize.py OK"

# 检查 cron 任务
openclaw cron list

# 检查 skill-graph 自动整改 timer + 日志
systemctl status openclaw-skill-graph-remediation.timer --no-pager | sed -n '1,20p'
stat logs/skill-graph-remediation.log | grep Modify

# 检查日志大小
find . -name "*.log" -size +10M -ls
```

---

### 8. 长期记忆审查

**执行条件**: 每周一次（建议周日）

- [ ] 审查 `MEMORY.md` 内容
  - 用户偏好是否准确
  - 决策记录是否完整
  - 过时的临时记忆是否已归档
- [ ] 更新用户偏好和决策记录
- [ ] 归档过期的临时记忆到 `memory/archive/`

**命令示例**:
```bash
# 检查 MEMORY.md 最后更新时间
stat MEMORY.md | grep Modify

# 创建归档目录（如不存在）
mkdir -p memory/archive/$(date +%Y-%m)

# 归档旧记忆
mv memory/2025-*.md memory/archive/$(date +%Y-%m)/ 2>/dev/null
```

---

## 🟢 低优先级

### 9. 环境与依赖检查

**执行条件**: 每周一次

- [ ] 检查工作目录磁盘空间（< 80% 使用率）
- [ ] 检查 Node/Python 运行时版本
- [ ] 验证关键配置文件完整性

**命令示例**:
```bash
# 检查磁盘空间
df -h . | tail -1

# 检查运行时版本
node --version
python3 --version

# 检查关键文件
ls -la AGENTS.md USER.md SOUL.md 2>/dev/null
```

---

## 📊 任务执行记录模板

每次 Heartbeat 执行后，记录完成情况：

```markdown
## Heartbeat Log - $(date)

- [ ] 智能触发检查: 状态 XXX | 异常 XXX
- [ ] 上下文检查: 使用率 X% | 行动: XXX
- [ ] MEMORY.md 更新: 最后修改 XXX | 需要更新 XXX
- [ ] 记忆维护: 今日文件 XXX | 优化 XXX
- [ ] 跨代理同步: 待同步任务 XXX | 状态 XXX
- [ ] 质量监控: 异常文件 XXX
- [ ] 系统健康: 全部正常/问题 XXX
- [ ] 长期记忆: 下次审查日期 XXX
- [ ] 环境检查: 下次检查日期 XXX

**备注**: 
```

---

## ⚡ 快速决策流程

```
收到 Heartbeat
    │
    ▼
┌─────────────────┐
│ 智能触发检查    │ ──> 如有异常 ──> 处理触发器问题
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ 检查上下文使用率 │ ──> 如 >70% ──> 执行 Flush
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ MEMORY.md 更新  │ ──> 如需更新 ──> 同步最新记忆
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ 检查今日记忆文件 │ ──> 如不存在 ──> 创建新文件
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ 跨代理同步检查  │ ──> 如有待同步 ──> 执行同步
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ 轮询低优先级任务 │ ──> 按频率执行
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ 无需处理?       │ ──> 回复 HEARTBEAT_OK
│ 有任务执行?     │ ──> 报告执行摘要
└─────────────────┘
```

---

## 📝 维护历史

| 日期 | 操作 | 说明 |
|------|------|------|
| 2026-02-16 | 创建 | 初始化 HEARTBEAT.md |
| 2026-02-16 | 更新 | 添加智能触发、MEMORY.md 自动更新、跨代理同步检查项 |
| 2026-02-26 | 更新 | 智能触发链路切换为 systemd timer（openclaw-trigger.timer），并修正手动命令路径到 `/root/.openclaw/workspace-general-agent` |
