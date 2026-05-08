#!/bin/bash
# 启动时记忆系统防护检查
# 用途：在每次 Agent 启动时强制执行，防止记忆系统过载

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHARED_SCRIPTS="/root/.openclaw/shared-memory/scripts"

echo "🛡️ 启动记忆系统防护检查..."

# 1. 检查熔断器状态
if ! python3 "$SHARED_SCRIPTS/memos_circuit_breaker.py" check; then
    echo "⚠️ 记忆系统已熔断，本次会话禁用 memory_search"
    exit 1
fi

# 2. 检查上下文使用率（如果 session_status 可用）
# 注意：这个检查只能在 session 启动后执行，启动前无法获取
echo "✅ 熔断器检查通过"

# 3. 清理过期的熔断记录（超过 24 小时）
python3 "$SHARED_SCRIPTS/memos_circuit_breaker.py" cleanup 2>/dev/null || true

exit 0
