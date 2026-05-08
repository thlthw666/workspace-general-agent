tags: [memory, lifecycle:P0]
lifecycle: P0

# 看门狗配置模板

**版本**: v1.0
**更新时间**: 2026-04-30
**来源**: 规则14 - 看门狗机制

---

## 核心原则

看门狗让我们摆脱"人在回路"（human in loop），可以离开与AI的对话，去干其他事情了。

---

## 配置要求

### 触发条件
- 长时间任务（>30分钟）
- 多步骤任务（>5步）
- 需要定期检查的任务

### 检查频率
- 默认：每15分钟
- 可调整：根据任务紧急程度

### 数据源
- `memory/task-pending.md` - 待执行任务列表
- `memory/delivery-pending.md` - 待重试投递列表
- `memory/error-patterns.md` - 错误模式记录

---

## 看门狗指令模板

### 基础模板
```
请利用 CronCreate 工具，帮我创建一个看门狗，读取 memory 文件，找到下一个未完成步骤，立即执行。不要问我任何问题，直接执行下一步。
```

### 完整模板
```
创建看门狗任务：
- 名称：watchdog-{task-name}
- 频率：每15分钟
- 数据源：memory/task-pending.md
- 执行逻辑：
  1. 读取待执行任务列表
  2. 找到下一个未完成步骤
  3. 立即执行，不询问
  4. 更新任务状态
  5. 记录执行日志
```

---

## 任务状态文件格式

### task-pending.md
```markdown
# 待执行任务列表

## 任务1: 飞书文档批量创建
- 状态：进行中
- 进度：3/10
- 下一步：创建第4个文档
- 参数：folder_token=xxx, template=xxx

## 任务2: 数据分析报告
- 状态：等待中
- 进度：0/5
- 下一步：获取数据源
- 参数：date_range=2026-04-01~2026-04-30
```

### delivery-pending.md
```markdown
# 待重试投递列表

## 投递1: 趋势分析报告
- 失败时间：2026-04-30 14:30
- 失败原因：delivery_failed (HTTP 400)
- 重试次数：0/3
- 内容路径：/tmp/trend-report-2026-04-30.md
- 目标：ou_272fe1aafc03cddaefb8a3706c67bd71

## 投递2: 任务完成通知
- 失败时间：2026-04-30 15:00
- 失败原因：timeout
- 重试次数：1/3
- 内容：任务已完成，请查看文档
- 目标：当前会话
```

---

## 看门狗执行逻辑

### 伪代码
```python
def watchdog_run():
    # 1. 读取待执行任务
    tasks = read_file("memory/task-pending.md")
    
    # 2. 找到下一个未完成步骤
    next_task = find_next_incomplete_task(tasks)
    
    if next_task:
        # 3. 立即执行
        execute_task(next_task)
        
        # 4. 更新状态
        update_task_status(next_task, "completed")
        
        # 5. 记录日志
        log_execution(next_task)
    
    # 6. 处理待重试投递
    pending_deliveries = read_file("memory/delivery-pending.md")
    for delivery in pending_deliveries:
        if delivery.retry_count < 3:
            retry_delivery(delivery)
```

---

## 验收标准

- 看门狗覆盖所有长时间任务
- heartbeat自动处理待重试任务
- 任务状态文件实时更新
- 执行日志完整可追溯

---

## 示例：trend-agent 看门狗

```bash
# 创建 trend-agent 看门狗
openclaw cron create \
  --name "watchdog-trend-agent" \
  --schedule "*/15 * * * *" \
  --command "python3 scripts/watchdog.py --agent trend-agent"
```

### watchdog.py 脚本
```python
#!/usr/bin/env python3
import sys
import json
from pathlib import Path

def main():
    agent = sys.argv[2]  # trend-agent
    
    # 读取待执行任务
    task_file = Path(f"~/.openclaw/workspace-{agent}/memory/task-pending.md")
    if not task_file.exists():
        return
    
    # 解析任务
    tasks = parse_tasks(task_file.read_text())
    
    # 执行下一个任务
    for task in tasks:
        if task["status"] != "completed":
            execute_task(task)
            break

if __name__ == "__main__":
    main()
```
