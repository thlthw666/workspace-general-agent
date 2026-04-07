#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path
from typing import List

from memory_workflow_hook import classify_task
from workflow_validator import validate_workflow

WORKSPACE = Path(__file__).resolve().parent.parent
TRACE_DIR = WORKSPACE / 'tasks' / 'workflow-traces'
TRACE_PLAN_MARKER_START = '<!-- WORKFLOW_TRACE_START -->'
TRACE_PLAN_MARKER_END = '<!-- WORKFLOW_TRACE_END -->'
TRACE_PROGRESS_MARKER_START = '<!-- WORKFLOW_PROGRESS_START -->'
TRACE_PROGRESS_MARKER_END = '<!-- WORKFLOW_PROGRESS_END -->'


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


def show(path: Path):
    emit_json(read_trace(path))


def validate(path: Path):
    result = validate_workflow(read_trace(path))
    emit_json(result)


def checkpoint_hint(path: Path, threshold: int):
    result = should_trigger_checkpoint_reminder(read_trace(path), threshold=threshold)
    emit_json(result)


def sync_plan(trace_file: Path, task_plan_file: Path = None, progress_file: Path = None):
    result = sync_plan_files(trace_file, task_plan_file, progress_file)
    emit_json(result)


def emit_json(data: dict):
    try:
        sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        sys.stdout.flush()
    except BrokenPipeError:
        sys.stdout = None


def auto_check(trace_dir: Path = None, threshold: int = 3):
    emit_json(scan_checkpoint_reminders(trace_dir or TRACE_DIR, threshold=threshold))


def parser():
    p = argparse.ArgumentParser(description='Persistent workflow trace helper')
    sub = p.add_subparsers(dest='command', required=True)

    s = sub.add_parser('start')
    s.add_argument('--task', required=True)
    s.add_argument('--goal', required=True)
    s.add_argument('--success', action='append', default=[])
    s.add_argument('--failure', action='append', default=[])
    s.add_argument('--estimated-tool-calls', type=int, default=0)
    s.add_argument('--estimated-minutes', type=int, default=0)
    s.add_argument('--external', action='store_true')
    s.add_argument('--trace-file', default='')

    r = sub.add_parser('recall')
    r.add_argument('--trace-file', required=True)
    r.add_argument('--known', action='append', default=[])
    r.add_argument('--rules', action='append', default=[])
    r.add_argument('--entities', action='append', default=[])
    r.add_argument('--gaps', action='append', default=[])

    c = sub.add_parser('checkpoint')
    c.add_argument('--trace-file', required=True)
    c.add_argument('--decision', required=True)
    c.add_argument('--fact', required=True)
    c.add_argument('--risk', required=True)
    c.add_argument('--next', dest='next_step', required=True)
    c.add_argument('--tool-calls', type=int, default=0)
    c.add_argument('--retry-inc', type=int, default=0)
    c.add_argument('--fallback-inc', type=int, default=0)

    v = sub.add_parser('verify')
    v.add_argument('--trace-file', required=True)
    v.add_argument('--evidence-type', required=True)
    v.add_argument('--evidence', required=True)

    w = sub.add_parser('writeback')
    w.add_argument('--trace-file', required=True)
    w.add_argument('--layer', action='append', required=True)

    sh = sub.add_parser('show')
    sh.add_argument('--trace-file', required=True)

    vd = sub.add_parser('validate')
    vd.add_argument('--trace-file', required=True)

    cp = sub.add_parser('checkpoint-hint')
    cp.add_argument('--trace-file', required=True)
    cp.add_argument('--threshold', type=int, default=3)

    sp = sub.add_parser('sync-plan')
    sp.add_argument('--trace-file', required=True)
    sp.add_argument('--task-plan-file', default='')
    sp.add_argument('--progress-file', default='')

    ac = sub.add_parser('auto-check')
    ac.add_argument('--trace-dir', default='')
    ac.add_argument('--threshold', type=int, default=3)
    return p


if __name__ == '__main__':
    args = parser().parse_args()
    if args.command == 'start':
        path = Path(args.trace_file) if args.trace_file else default_trace_path(args.task)
        trace = start_trace(args.task, args.goal, args.success, args.failure, args.estimated_tool_calls, args.estimated_minutes, args.external, path)
        emit_json({'trace_file': str(path), 'trace': trace})
    elif args.command == 'recall':
        trace = update_recall(Path(args.trace_file), args.known, args.rules, args.entities, args.gaps)
        emit_json({'trace_file': args.trace_file, 'trace': trace})
    elif args.command == 'checkpoint':
        trace = append_checkpoint(Path(args.trace_file), args.decision, args.fact, args.risk, args.next_step, args.tool_calls, args.retry_inc, args.fallback_inc)
        emit_json({'trace_file': args.trace_file, 'trace': trace})
    elif args.command == 'verify':
        trace = update_verify(Path(args.trace_file), args.evidence_type, args.evidence)
        emit_json({'trace_file': args.trace_file, 'trace': trace})
    elif args.command == 'writeback':
        trace = update_writeback(Path(args.trace_file), args.layer)
        emit_json({'trace_file': args.trace_file, 'trace': trace})
    elif args.command == 'show':
        show(Path(args.trace_file))
    elif args.command == 'validate':
        validate(Path(args.trace_file))
    elif args.command == 'checkpoint-hint':
        checkpoint_hint(Path(args.trace_file), args.threshold)
    elif args.command == 'sync-plan':
        sync_plan(Path(args.trace_file), Path(args.task_plan_file) if args.task_plan_file else None, Path(args.progress_file) if args.progress_file else None)
    elif args.command == 'auto-check':
        auto_check(Path(args.trace_dir) if args.trace_dir else None, args.threshold)
