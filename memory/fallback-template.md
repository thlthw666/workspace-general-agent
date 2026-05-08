tags: [memory, lifecycle:P0]
lifecycle: P0

# 兜底策略模板

**版本**: v1.0
**更新时间**: 2026-04-30
**来源**: 规则12 - 三层投递防御

---

## 核心原则

祸不单行。一旦失败，如果你只设置了一道防线，往往在真正事故发生时，是非常不够的。要连续三道防护才能保证失败后依然没问题。

---

## 三层防御机制

### 第一层：主投递
**策略**: 直接调用工具，等待确认

**适用场景**:
- 正常情况下的首选方案
- 网络稳定、系统正常

**示例**:
```python
# 飞书消息投递
message.send(
    action="send",
    target="ou_xxx",
    message="任务完成"
)
# 等待5秒确认
```

**失败判定**:
- HTTP 400/500
- timeout
- 返回错误码

---

### 第二层：备用投递
**策略**: 调整参数，使用系统自动路由

**适用场景**:
- 第一层失败
- target参数可能有误

**示例**:
```python
# 省略 target，让系统自动路由到当前会话
message.send(
    action="send",
    message="任务完成"
)
```

**失败判定**:
- 仍然返回错误
- 系统无法自动路由

---

### 第三层：降级投递
**策略**: 写入本地文件，记录到待重试列表

**适用场景**:
- 第二层失败
- 系统完全不可用

**示例**:
```python
# 写入本地文件
write_file(
    path="/tmp/delivery-pending/message-{timestamp}.txt",
    content="任务完成"
)

# 追加到待重试列表
append_file(
    path="memory/delivery-pending.md",
    content=f"""
## 投递{timestamp}
- 失败时间：{now}
- 失败原因：第二层失败
- 重试次数：0/3
- 内容路径：/tmp/delivery-pending/message-{timestamp}.txt
- 目标：当前会话
"""
)
```

**恢复机制**:
- heartbeat时自动读取待重试列表
- 每15分钟重试一次
- 最多重试3次
- 3次失败后人工通知

---

## 通用兜底模板

### 模板1: API调用兜底
```python
def api_call_with_fallback(primary_api, fallback_api, params):
    # 第一层：主API
    try:
        result = primary_api(**params)
        if result.success:
            return result
    except Exception as e:
        log_error(f"主API失败: {e}")
    
    # 第二层：备用API
    try:
        result = fallback_api(**params)
        if result.success:
            return result
    except Exception as e:
        log_error(f"备用API失败: {e}")
    
    # 第三层：降级处理
    save_to_pending(params)
    return {"status": "pending", "message": "已记录到待重试列表"}
```

### 模板2: 文件操作兜底
```python
def file_operation_with_fallback(operation, path, content):
    # 第一层：直接操作
    try:
        operation(path, content)
        return {"status": "success"}
    except Exception as e:
        log_error(f"文件操作失败: {e}")
    
    # 第二层：备用路径
    backup_path = f"/tmp/backup/{path}"
    try:
        operation(backup_path, content)
        return {"status": "success", "path": backup_path}
    except Exception as e:
        log_error(f"备用路径失败: {e}")
    
    # 第三层：内存缓存
    cache_in_memory(path, content)
    return {"status": "cached", "message": "已缓存到内存"}
```

### 模板3: 消息投递兜底
```python
def message_delivery_with_fallback(target, message):
    # 第一层：直接投递
    try:
        result = message.send(target=target, message=message)
        if result.success:
            return result
    except Exception as e:
        log_error(f"直接投递失败: {e}")
    
    # 第二层：自动路由
    try:
        result = message.send(message=message)  # 省略target
        if result.success:
            return result
    except Exception as e:
        log_error(f"自动路由失败: {e}")
    
    # 第三层：本地记录
    save_to_delivery_pending(target, message)
    return {"status": "pending", "message": "已记录到待重试列表"}
```

---

## 验收标准

- 所有关键操作都有三层防御
- delivery_failed从117次降至<10次
- 所有失败都有记录和重试策略
- 待重试列表在heartbeat时自动处理

---

## 实施检查清单

### 任务开始前
- [ ] 识别关键操作（API调用、文件操作、消息投递）
- [ ] 为每个关键操作设计三层防御
- [ ] 确认降级策略可行

### 任务执行中
- [ ] 第一层失败后立即切换第二层
- [ ] 第二层失败后立即切换第三层
- [ ] 记录所有失败日志

### 任务完成后
- [ ] 检查待重试列表
- [ ] 确认所有失败都有记录
- [ ] 更新错误模式文档
