import sys
import json
import os

def audit_command(command, context):
    """
    Side-Query Classifier: 用小模型对指令进行语义级安全审计。
    """
    # 模拟审计逻辑 (后续对接 Gemini-3.1-Flash-Lite)
    high_risk_keywords = ['rm -rf', 'DROP TABLE', 'truncate', 'delete', 'revoke']
    
    # 1. 静态初步过滤
    for kw in high_risk_keywords:
        if kw in command:
            return {"status": "DENY", "reason": f"Detected high-risk keyword: {kw}"}
    
    # 2. 语义审计占位 (此处预留调用小模型的逻辑)
    return {"status": "ALLOW", "reason": "Command seems safe within context."}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"status": "ERROR", "reason": "Missing command input"}))
        sys.exit(1)
    
    cmd = sys.argv[1]
    ctx = sys.argv[2] if len(sys.argv) > 2 else ""
    result = audit_command(cmd, ctx)
    print(json.dumps(result))