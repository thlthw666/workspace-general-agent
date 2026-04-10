#!/usr/bin/env python3
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Paths
TASK_GRAPH_PATH = Path("/root/.openclaw/shared-memory/task-graph.json")
TRACE_DIR = Path("/root/.openclaw/workspace-general-agent/tasks/workflow-traces")

STALE_THRESHOLD_MINUTES = 30
TERMINAL_PHASE_MARKERS = (
    "已收口", "等待下次触发", "任务完成", "任务已完成", "已闭环", "closed"
)
BLOCKED_PHASE_MARKERS = ("阻塞", "blocked")
ACTIVE_PHASE_MARKERS = ("执行中", "working", "accepted", "处理中", "推进", "下一步")


def get_color(status):
    colors = {
        "done": "\033[92m",        # Green
        "working": "\033[94m",     # Blue
        "blocked": "\033[91m",     # Red
        "accepted": "\033[93m",    # Yellow
        "high": "\033[91m",        # Red for priority
        "medium": "\033[93m",      # Yellow for priority
        "low": "\033[92m",         # Green for priority
        "stale": "\033[91m\033[1m" # Bold Red
    }
    return colors.get(status.lower(), "\033[0m")


def reset_color():
    return "\033[0m"


def parse_last_updated(last_updated_str):
    raw = (last_updated_str or "").strip()
    if not raw:
        return None
    tokens = raw.split()
    candidates = []
    if len(tokens) >= 2:
        candidates.append(" ".join(tokens[:2]))
    if tokens:
        candidates.append(tokens[0])
    for candidate in candidates:
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(candidate, fmt)
            except ValueError:
                continue
    return None


def is_terminal_phase(phase):
    phase_text = str(phase or "").lower()
    return any(marker.lower() in phase_text for marker in TERMINAL_PHASE_MARKERS)


def is_blocked_phase(phase):
    phase_text = str(phase or "").lower()
    return any(marker.lower() in phase_text for marker in BLOCKED_PHASE_MARKERS)


def is_active_phase(phase):
    phase_text = str(phase or "").lower()
    return any(marker.lower() in phase_text for marker in ACTIVE_PHASE_MARKERS)


def is_stale_task(task, now=None):
    now = now or datetime.now()
    phase = task.get("phase", "")
    if is_terminal_phase(phase):
        return False
    last_updated = parse_last_updated(task.get("last_updated", ""))
    if last_updated is None:
        return False
    return now - last_updated > timedelta(minutes=STALE_THRESHOLD_MINUTES)

def render_hud():
    print(f"\n{'='*60}")
    print(f" 🚀 OpenClaw HUD | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ")
    print(f"{'='*60}\n")

    # 1. Task Graph Section
    if TASK_GRAPH_PATH.exists():
        try:
            with open(TASK_GRAPH_PATH, 'r') as f:
                data = json.load(f)
                tasks = data.get("active_tasks", [])
                print(f"📁 Active Tasks ({len(tasks)}):")
                for t in tasks:
                    priority = t.get("priority", "low")
                    p_color = get_color(priority)
                    status = t.get("phase", "unknown")
                    last_updated = t.get("last_updated", "")

                    stale = is_stale_task(t)
                    s_color = "\033[0m"
                    if stale:
                        s_color = get_color("stale")
                        status = f"[ORPHANED?] {status}"
                    elif is_terminal_phase(status):
                        s_color = get_color("done")
                    elif is_blocked_phase(status):
                        s_color = get_color("blocked")
                    elif is_active_phase(status):
                        s_color = get_color("working")

                    print(f"  - [{p_color}{priority.upper()}{reset_color()}] {t.get('title')}")
                    print(f"    Owner: {t.get('owner')} | Phase: {s_color}{status[:80]}{reset_color()}")
                    print(f"    Updated: {last_updated}")
        except Exception as e:
            print(f"  Error reading task-graph: {e}")
    else:
        print("  Task Graph not found.")

    print(f"\n{'-'*60}\n")

    # 2. Latest Traces Section
    if TRACE_DIR.exists():
        traces = sorted(list(TRACE_DIR.glob("*.json")), key=os.path.getmtime, reverse=True)[:3]
        print(f"🔍 Latest Traces (Last 3):")
        for trace_path in traces:
            try:
                with open(trace_path, 'r') as f:
                    trace = json.load(f)
                    task_name = trace.get("task", trace_path.stem)
                    checkpoints = trace.get("checkpoints", [])
                    last_cp = checkpoints[-1] if checkpoints else {}
                    
                    print(f"  - {task_name}")
                    if last_cp:
                        print(f"    DEC: {last_cp.get('DEC', 'N/A')}")
                        print(f"    NEXT: {last_cp.get('NEXT', 'N/A')}")
                    else:
                        print("    No checkpoints yet.")
            except Exception:
                continue
    else:
        print("  Trace directory not found.")

    print(f"\n{'='*60}\n")

if __name__ == "__main__":
    render_hud()
