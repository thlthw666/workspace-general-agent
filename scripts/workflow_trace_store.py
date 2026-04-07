#!/usr/bin/env python3
"""workflow_trace_store

职责：
- 负责 workflow trace 的读写、落盘与状态变更
- 提供 start / recall / checkpoint / verify / writeback 等 mutation 能力
- 不负责校验分级、不负责 CLI 输出
"""

import json
from pathlib import Path
from typing import List

from memory_workflow_hook import classify_task

WORKSPACE = Path(__file__).resolve().parent.parent
TRACE_DIR = WORKSPACE / 'tasks' / 'workflow-traces'


def ensure_trace_dir() -> Path:
    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    return TRACE_DIR


def slugify(text: str) -> str:
    cleaned = ''.join(ch if ch.isalnum() else '-' for ch in text.lower()).strip('-')
    while '--' in cleaned:
        cleaned = cleaned.replace('--', '-')
    return cleaned[:64] or 'trace'


def default_trace_path(task: str) -> Path:
    ensure_trace_dir()
    existing = list(TRACE_DIR.glob(f'{slugify(task)}*.json'))
    idx = len(existing) + 1
    return TRACE_DIR / f'{slugify(task)}-{idx:02d}.json'


def read_trace(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def try_read_trace(path: Path):
    try:
        return read_trace(path)
    except (OSError, json.JSONDecodeError):
        return None


def write_trace(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def add_executed(trace: dict, node: str):
    trace.setdefault('executed_nodes', [])
    if node not in trace['executed_nodes']:
        trace['executed_nodes'].append(node)


def start_trace(task: str, goal: str, success: List[str], failure: List[str], estimated_tool_calls: int, estimated_minutes: int, external: bool, output: Path):
    intake = classify_task(task, estimated_tool_calls, estimated_minutes, external)
    trace = {
        'task': task,
        'goal': goal,
        'success_criteria': success or [],
        'failure_conditions': failure or [],
        'estimated_tool_calls': estimated_tool_calls,
        'duration_min': estimated_minutes,
        'task_type': intake['task_type'],
        'interaction_scope': intake['interaction_scope'],
        'risk_level': intake['risk_level'],
        'task_state': intake['task_state'],
        'intake': intake,
        'recall': {'KNOWN': [], 'RULES': [], 'ENTITIES': [], 'GAPS': []} if intake['needs_recall'] else None,
        'checkpoints': [],
        'verify': {},
        'writeback_layers': [],
        'metrics': {'tool_calls': 0, 'retry_count': 0, 'fallback_count': 0},
        'executed_nodes': ['intake', 'plan']
    }
    write_trace(output, trace)
    return trace


def update_recall(path: Path, known: List[str], rules: List[str], entities: List[str], gaps: List[str]):
    trace = read_trace(path)
    trace['recall'] = {'KNOWN': known or [], 'RULES': rules or [], 'ENTITIES': entities or [], 'GAPS': gaps or []}
    add_executed(trace, 'recall')
    write_trace(path, trace)
    return trace


def append_checkpoint(path: Path, decision: str, fact: str, risk: str, next_step: str, tool_calls: int, retry_inc: int, fallback_inc: int):
    trace = read_trace(path)
    trace.setdefault('metrics', {'tool_calls': 0, 'retry_count': 0, 'fallback_count': 0})
    total_tool_calls = int(trace['metrics'].get('tool_calls', 0)) + int(tool_calls or 0)
    trace['metrics']['tool_calls'] = total_tool_calls
    trace['metrics']['retry_count'] = int(trace['metrics'].get('retry_count', 0)) + int(retry_inc or 0)
    trace['metrics']['fallback_count'] = int(trace['metrics'].get('fallback_count', 0)) + int(fallback_inc or 0)
    trace.setdefault('checkpoints', []).append({
        'DEC': decision,
        'FACT': fact,
        'RISK': risk,
        'NEXT': next_step,
        'tool_calls_at_checkpoint': total_tool_calls,
    })
    add_executed(trace, 'checkpoint')
    write_trace(path, trace)
    return trace


def update_verify(path: Path, evidence_type: str, evidence: str):
    trace = read_trace(path)
    trace['verify'] = {'evidence_type': evidence_type, 'evidence': evidence}
    add_executed(trace, 'verify')
    write_trace(path, trace)
    return trace


def update_writeback(path: Path, layers: List[str]):
    trace = read_trace(path)
    trace['writeback_layers'] = layers
    add_executed(trace, 'writeback')
    write_trace(path, trace)
    return trace
