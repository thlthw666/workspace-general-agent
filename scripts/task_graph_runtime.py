#!/usr/bin/env python3
"""task_graph_runtime

职责：
- 维护共享 task-graph 的结构化状态字段
- 在兼容旧 `phase` 文本字段的同时，补齐 runtime schema
- 提供从 workflow trace 同步到 task-graph 的能力
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

GRAPH_PATH = Path("/root/.openclaw/shared-memory/task-graph.json")
TERMINAL_PHASE_MARKERS = ("已收口", "等待下次触发", "任务完成", "任务已完成", "已闭环", "closed")
BLOCKED_PHASE_MARKERS = ("阻塞", "blocked")
WORKING_PHASE_MARKERS = ("执行中", "working", "accepted", "处理中", "推进", "下一步")
TIME_FMT = "%Y-%m-%d %H:%M CST"


def now_str(now: datetime | None = None) -> str:
    return (now or datetime.now()).strftime(TIME_FMT)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def default_graph() -> dict:
    return {
        "version": "1.1",
        "last_updated": now_str(),
        "update_rule": "每次任务有实质进展时，负责该任务的代理更新对应条目。必更新项：status/verify_status/delivery_status/last_updated；兼容保留 phase 供人读。",
        "active_tasks": [],
    }


def load_graph(path: Path) -> dict:
    if not path.exists():
        return default_graph()
    data = read_json(path)
    if "active_tasks" not in data or not isinstance(data["active_tasks"], list):
        data["active_tasks"] = []
    return data


def is_terminal_phase(phase: str) -> bool:
    text = str(phase or "").lower()
    return any(marker.lower() in text for marker in TERMINAL_PHASE_MARKERS)


def is_blocked_phase(phase: str) -> bool:
    text = str(phase or "").lower()
    return any(marker.lower() in text for marker in BLOCKED_PHASE_MARKERS)


def is_working_phase(phase: str) -> bool:
    text = str(phase or "").lower()
    return any(marker.lower() in text for marker in WORKING_PHASE_MARKERS)


def infer_status_from_phase(phase: str) -> str:
    if is_terminal_phase(phase):
        return "done"
    if is_blocked_phase(phase):
        return "blocked"
    if is_working_phase(phase):
        return "working"
    return "accepted"


def derive_verify_status(trace: dict) -> str:
    verify = trace.get("verify") or {}
    if verify.get("evidence"):
        return "passed"
    return "pending"


def derive_delivery_status(trace: dict) -> str:
    layers = trace.get("writeback_layers") or []
    return "delivered" if layers else "pending"


def derive_status_from_trace(trace: dict, blocked_reason: str = "") -> str:
    if blocked_reason:
        return "blocked"
    verify_status = derive_verify_status(trace)
    delivery_status = derive_delivery_status(trace)
    if verify_status == "passed" and delivery_status == "delivered":
        return "done"
    return "working"


def summarize_phase_from_trace(trace: dict, status: str, blocked_reason: str = "") -> str:
    checkpoints = trace.get("checkpoints") or []
    latest = checkpoints[-1] if checkpoints else {}
    next_step = latest.get("NEXT", "")
    fact = latest.get("FACT", "")
    if status == "done":
        verify = trace.get("verify") or {}
        return f"任务已收口；verify={verify.get('evidence_type', 'unknown')}；evidence={verify.get('evidence', '')}"
    if status == "blocked":
        return f"任务阻塞：{blocked_reason or latest.get('RISK', '未知阻塞')}"
    if next_step or fact:
        return f"{fact or '执行推进中'}；下一步：{next_step or '继续推进'}"
    return "执行推进中"


def normalize_task_entry(task: dict) -> dict:
    task = dict(task)
    task_id = task.get("task_id") or task.get("id") or "unknown-task"
    phase = task.get("phase", "")
    task.setdefault("id", task_id)
    task.setdefault("task_id", task_id)
    task.setdefault("status", infer_status_from_phase(phase))
    task.setdefault("verify_status", "pending")
    task.setdefault("delivery_status", "pending")
    task.setdefault("last_evidence", "")
    task.setdefault("blocked_reason", "")
    task.setdefault("trace_file", "")
    task.setdefault("trace_id", "")
    return task


def normalize_graph_file(path: Path) -> dict:
    graph = load_graph(path)
    graph["version"] = "1.1"
    graph["last_updated"] = now_str()
    graph["update_rule"] = "每次任务有实质进展时，负责该任务的代理更新对应条目。必更新项：status/verify_status/delivery_status/last_updated；兼容保留 phase 供人读。"
    graph["active_tasks"] = [normalize_task_entry(task) for task in graph.get("active_tasks", [])]
    write_json(path, graph)
    return graph


def sync_from_trace(path: Path, trace_file: Path, task_id: str, owner: str, priority: str = "medium", title: str | None = None, context_hint: str = "", blocked_reason: str = "") -> dict:
    graph = normalize_graph_file(path)
    trace = read_json(trace_file)
    trace_id = trace_file.stem
    status = derive_status_from_trace(trace, blocked_reason=blocked_reason)
    verify_status = derive_verify_status(trace)
    delivery_status = derive_delivery_status(trace)
    verify = trace.get("verify") or {}
    phase = summarize_phase_from_trace(trace, status, blocked_reason=blocked_reason)

    entry = None
    for task in graph["active_tasks"]:
        if task.get("task_id") == task_id or task.get("id") == task_id:
            entry = task
            break
    if entry is None:
        entry = {
            "id": task_id,
            "task_id": task_id,
            "title": title or trace.get("task", task_id),
            "owner": owner,
            "priority": priority,
            "deadline": None,
            "context_hint": context_hint,
        }
        graph["active_tasks"].append(entry)

    entry.update({
        "id": task_id,
        "task_id": task_id,
        "title": title or entry.get("title") or trace.get("task", task_id),
        "owner": owner,
        "priority": priority or entry.get("priority", "medium"),
        "phase": phase,
        "status": status,
        "verify_status": verify_status,
        "delivery_status": delivery_status,
        "last_evidence": verify.get("evidence", ""),
        "blocked_reason": blocked_reason,
        "trace_file": str(trace_file),
        "trace_id": trace_id,
        "last_updated": now_str(),
        "context_hint": context_hint or entry.get("context_hint", ""),
    })

    graph["last_updated"] = now_str()
    write_json(path, graph)
    return {"graph_file": str(path), "task": entry, "trace": trace}


def cli_normalize(graph_file: Path):
    print(json.dumps(normalize_graph_file(graph_file), ensure_ascii=False, indent=2))


def cli_sync(graph_file: Path, trace_file: Path, task_id: str, owner: str, priority: str, title: str | None, context_hint: str, blocked_reason: str):
    print(json.dumps(sync_from_trace(graph_file, trace_file, task_id, owner, priority, title, context_hint, blocked_reason), ensure_ascii=False, indent=2))


def parser():
    p = argparse.ArgumentParser(description="task graph runtime helper")
    sub = p.add_subparsers(dest="command", required=True)

    n = sub.add_parser("normalize")
    n.add_argument("--graph-file", default=str(GRAPH_PATH))

    s = sub.add_parser("sync")
    s.add_argument("--graph-file", default=str(GRAPH_PATH))
    s.add_argument("--trace-file", required=True)
    s.add_argument("--task-id", required=True)
    s.add_argument("--owner", required=True)
    s.add_argument("--priority", default="medium")
    s.add_argument("--title", default="")
    s.add_argument("--context-hint", default="")
    s.add_argument("--blocked-reason", default="")
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    if args.command == "normalize":
        cli_normalize(Path(args.graph_file))
    elif args.command == "sync":
        cli_sync(Path(args.graph_file), Path(args.trace_file), args.task_id, args.owner, args.priority, args.title or None, args.context_hint, args.blocked_reason)
