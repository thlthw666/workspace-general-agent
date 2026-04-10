#!/usr/bin/env python3
"""workflow_trace_core

职责：
- 负责 workflow trace 的编排逻辑、checkpoint 提醒与 planning 联动
- 组合 store / validate 两层能力形成对外核心接口
- 不直接承担 CLI 解析
"""

import json
from pathlib import Path

from contract_validator import validate_contract
from task_graph_runtime import GRAPH_PATH, sync_from_trace
from workflow_trace_store import (
    TRACE_DIR,
    read_trace,
    start_trace,
    update_recall,
    append_checkpoint,
    update_verify,
    update_writeback,
    default_trace_path,
    try_read_trace,
)
from workflow_trace_validate import validate_trace_data, validate_trace_file as _validate_trace_file

WORKSPACE = Path(__file__).resolve().parent.parent
TRACE_PLAN_MARKER_START = '<!-- WORKFLOW_TRACE_START -->'
TRACE_PLAN_MARKER_END = '<!-- WORKFLOW_TRACE_END -->'
TRACE_PROGRESS_MARKER_START = '<!-- WORKFLOW_PROGRESS_START -->'
TRACE_PROGRESS_MARKER_END = '<!-- WORKFLOW_PROGRESS_END -->'


def validate_trace_file(path: Path) -> dict:
    return _validate_trace_file(path, read_trace)


def _replace_or_append_block(path: Path, start_marker: str, end_marker: str, body: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding='utf-8') if path.exists() else ''
    block = f'{start_marker}\n{body.rstrip()}\n{end_marker}'
    if start_marker in existing and end_marker in existing:
        prefix = existing.split(start_marker, 1)[0]
        suffix = existing.split(end_marker, 1)[1]
        updated = prefix.rstrip() + '\n\n' + block + suffix
    else:
        sep = '\n\n' if existing and not existing.endswith('\n\n') else ''
        updated = existing + sep + block + '\n'
    path.write_text(updated, encoding='utf-8')


def _latest_checkpoint(trace: dict):
    cps = trace.get('checkpoints') or []
    return cps[-1] if cps else None


def should_trigger_checkpoint_reminder(trace: dict, threshold: int = 3) -> dict:
    checkpoints = trace.get('checkpoints') or []
    total_tool_calls = int((trace.get('metrics') or {}).get('tool_calls', 0) or 0)
    if not checkpoints:
        return {
            'should_remind': total_tool_calls >= threshold,
            'reason': 'tool_call_threshold_reached' if total_tool_calls >= threshold else 'fresh_enough',
            'tool_calls_since_last_checkpoint': total_tool_calls,
            'threshold': threshold,
        }

    last_cp = checkpoints[-1]
    last_cp_tool_calls = int(last_cp.get('tool_calls_at_checkpoint', 0) or 0)
    since_last = max(total_tool_calls - last_cp_tool_calls, 0)
    return {
        'should_remind': since_last >= threshold,
        'reason': 'tool_call_threshold_reached' if since_last >= threshold else 'fresh_enough',
        'tool_calls_since_last_checkpoint': since_last,
        'threshold': threshold,
    }


def scan_checkpoint_reminders(trace_dir: Path = None, threshold: int = 3) -> dict:
    trace_dir = trace_dir or TRACE_DIR
    items = []
    skipped = []
    if not trace_dir.exists():
        return {'count': 0, 'items': [], 'skipped_count': 0, 'skipped_files': []}
    for path in sorted(trace_dir.glob('*.json')):
        trace = try_read_trace(path)
        if trace is None:
            skipped.append(str(path))
            continue
        reminder = should_trigger_checkpoint_reminder(trace, threshold=threshold)
        if reminder['should_remind']:
            items.append({
                'trace_file': str(path),
                'task': trace.get('task', path.stem),
                'checkpoint_reminder': reminder,
            })
    return {'count': len(items), 'items': items, 'skipped_count': len(skipped), 'skipped_files': skipped}


def accept_subagent_report(trace_path: Path, report: dict) -> dict:
    normalized = {str(k).lower(): v for k, v in (report or {}).items()}
    ok, message = validate_contract(normalized)
    if not ok:
        return {
            'status': 'DENY',
            'message': message,
            'trace_file': str(trace_path),
        }
    trace = update_verify(trace_path, 'subagent_contract', json.dumps(normalized, ensure_ascii=False))
    return {
        'status': 'PASS',
        'message': message,
        'trace_file': str(trace_path),
        'verify': trace.get('verify', {}),
    }


def sync_task_graph(trace_path: Path, task_id: str, owner: str, priority: str = 'medium', title: str = '', context_hint: str = '', blocked_reason: str = '', graph_file: Path = GRAPH_PATH) -> dict:
    return sync_from_trace(
        graph_file,
        trace_path,
        task_id=task_id,
        owner=owner,
        priority=priority,
        title=title or None,
        context_hint=context_hint,
        blocked_reason=blocked_reason,
    )


def sync_plan_files(trace_path: Path, task_plan_path: Path = None, progress_path: Path = None) -> dict:
    trace = read_trace(trace_path)
    task_plan_path = task_plan_path or (WORKSPACE / 'task_plan.md')
    progress_path = progress_path or (WORKSPACE / 'progress.md')
    latest_cp = _latest_checkpoint(trace)
    reminder = should_trigger_checkpoint_reminder(trace)

    task_plan_body = (
        '## Workflow Trace\n'
        f'- trace_file: {trace_path}\n'
        f'- task: {trace.get("task", "")}\n'
        f'- goal: {trace.get("goal", "")}\n'
        f'- task_state: {trace.get("task_state", "")}\n'
        f'- writeback_layers: {", ".join(trace.get("writeback_layers", [])) or "(none)"}\n'
        f'- verify: {json.dumps(trace.get("verify", {}), ensure_ascii=False)}\n'
    )

    if latest_cp:
        progress_body = (
            '## 最新 Checkpoint\n'
            f'- DEC: {latest_cp.get("DEC", "")}\n'
            f'- FACT: {latest_cp.get("FACT", "")}\n'
            f'- RISK: {latest_cp.get("RISK", "")}\n'
            f'- NEXT: {latest_cp.get("NEXT", "")}\n\n'
            '## Trace Status\n'
            f'- trace_file: {trace_path}\n'
            f'- tool_calls: {(trace.get("metrics") or {}).get("tool_calls", 0)}\n'
            f'- checkpoint_reminder: {json.dumps(reminder, ensure_ascii=False)}\n'
        )
    else:
        progress_body = (
            '## 最新 Checkpoint\n'
            '- （暂无 checkpoint）\n\n'
            '## Trace Status\n'
            f'- trace_file: {trace_path}\n'
            f'- checkpoint_reminder: {json.dumps(reminder, ensure_ascii=False)}\n'
        )

    _replace_or_append_block(task_plan_path, TRACE_PLAN_MARKER_START, TRACE_PLAN_MARKER_END, task_plan_body)
    _replace_or_append_block(progress_path, TRACE_PROGRESS_MARKER_START, TRACE_PROGRESS_MARKER_END, progress_body)
    return {
        'updated_task_plan': True,
        'updated_progress': True,
        'task_plan_path': str(task_plan_path),
        'progress_path': str(progress_path),
        'checkpoint_reminder': reminder,
    }
