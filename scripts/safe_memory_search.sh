#!/bin/bash
# 记忆搜索运行时防护包装器
# 用途：在调用 memory_search 前检查上下文使用率和熔断器状态

set -e

SHARED_SCRIPTS="/root/.openclaw/shared-memory/scripts"
QUERY="$1"

if [ -z "$QUERY" ]; then
    echo "用法: $0 <搜索查询>"
    exit 1
fi

# 1. 检查熔断器状态
if ! python3 "$SHARED_SCRIPTS/memos_circuit_breaker.py" check >/dev/null 2>&1; then
    echo "⚠️ 记忆系统已熔断，跳过搜索"
    python3 "$SHARED_SCRIPTS/memos_circuit_breaker.py" record_failure
    exit 1
fi

# 2. 检查上下文使用率（通过 session_status）
# 注意：这需要在 OpenClaw session 内部执行
# 这里只做熔断器检查，上下文检查由 Agent 在调用前手动执行

# 3. 记录成功调用
python3 "$SHARED_SCRIPTS/memos_circuit_breaker.py" record_success

# 4. 返回查询参数供 Agent 使用
echo "$QUERY"
exit 0
