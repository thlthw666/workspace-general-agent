#!/usr/bin/env python3
"""
Queue Listener - 长任务队列自动监听器
每30分钟运行一次，检查 tasks/QUEUE.md，将待执行任务分发给subagent执行
实现"长周期自动运行"的核心能力
"""
import argparse
import json
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

QUEUE_PATH = Path("/root/.openclaw/workspace-general-agent/tasks/QUEUE.md")
STATE_DIR = Path("/root/.openclaw/workspace-general-agent/tasks")
LOCK_PATH = STATE_DIR / ".queue-listener.lock"
LOG_PATH = STATE_DIR / ".queue-listener.log"

SESSION_SCRIPT = Path("/root/.openclaw/workspace-general-agent/scripts/subagent_handoff_runner.py")
SHARED_CORE = Path("/root/.openclaw/skills/orchestration-frontdoor-shared/scripts")

sys.path.insert(0, str(SHARED_CORE))


def now():
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()


def log(msg):
    ts = now()
    line = f"[{ts}] {msg}"
    print(line)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")  # append by opening in a+


def acquire_lock():
    import os, time, fcntl
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(LOCK_PATH), os.O_CREAT|os.O_RDWR)
        fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
        LOCK_PATH.write_text(f"{os.getpid()}\n{now()}", encoding="utf-8")
        return fd
    except OSError:
        return None


def release_lock(fd):
    import os, fcntl
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
        if LOCK_PATH.exists():
            LOCK_PATH.unlink()
    except Exception:
        pass


def parse_queue():
    """解析 QUEUE.md，返回所有条目"""
    if not QUEUE_PATH.exists():
        return []
    lines = QUEUE_PATH.read_text(encoding="utf-8").splitlines()
    entries = []
    current = None
    for line in lines:
        if line.startswith("## "):
            title = line[3:].strip()
            current = {"title": title, "done": False, "body": []}
        elif line.strip().startswith("- [ ]") and current:
            current["body"].append(line)
        elif line.strip().startswith("- [x]") and current:
            current["done"] = True
    if current:
        entries.append(current)
    return entries


def dispatch_task(entry):
    """通过 subagent_handoff_runner 分发任务"""
    title = entry["title"]
    log(f"DISPATCHING: {title}")
    cmd = [
        sys.executable, str(SESSION_SCRIPT),
        "--queue", str(QUEUE_PATH),
        "--title", title,
        "--write",
        "--mode", "isolated",
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            cwd="/root/.openclaw/workspace-general-agent",
        )
        log(f"DISPATCH result: {result.returncode} {result.stdout[:200] if result.stdout else ''}")
        if result.stderr:
            log(f"STDERR: {result.stderr[:200]}")
        return result.returncode == 0
    except Exception as e:
        log(f"DISPATCH ERROR: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Queue Listener - 自动监听并分发长任务")
    parser.add_argument("--dry-run", action="store_true", help="只检查不执行")
    parser.add_argument("--force", action="store_true", help="强制处理所有待执行任务")
    args = parser.parse_args()

    lock_fd = acquire_lock()
    if lock_fd is None:
        log("LOCKED: another listener running, skip")
        return
    try:
        log("=== Queue Listener Start ===")
        entries = parse_queue()
        pending = [e for e in entries if not e.get("done") and e.get("body")]
        log(f"Found {len(pending)} pending tasks")
        if args.dry_run:
            for e in pending:
                log(f"  [DRY] would dispatch: {e['title']}")
            return
        dispatched = 0
        for entry in pending:
            if dispatch_task(entry):
                dispatched += 1
        log(f"Dispatched {dispatched}/{len(pending)} tasks")
        log("=== Queue Listener End ===")
    finally:
        release_lock(lock_fd)


if __name__ == "__main__":
    main()
