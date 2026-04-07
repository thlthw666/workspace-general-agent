#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from typing import List

from memory_workflow_hook import classify_task
from workflow_validator import validate_workflow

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
    trace.setdefault('checkpoints', []).append({'DEC': decision, 'FACT': fact, 'RISK': risk, 'NEXT': next_step})
    trace.setdefault('metrics', {'tool_calls': 0, 'retry_count': 0, 'fallback_count': 0})
    trace['metrics']['tool_calls'] = int(trace['metrics'].get('tool_calls', 0)) + int(tool_calls or 0)
    trace['metrics']['retry_count'] = int(trace['metrics'].get('retry_count', 0)) + int(retry_inc or 0)
    trace['metrics']['fallback_count'] = int(trace['metrics'].get('fallback_count', 0)) + int(fallback_inc or 0)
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
    print(json.dumps(read_trace(path), ensure_ascii=False, indent=2))


def validate(path: Path):
    result = validate_workflow(read_trace(path))
    print(json.dumps(result, ensure_ascii=False, indent=2))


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
    return p


if __name__ == '__main__':
    args = parser().parse_args()
    if args.command == 'start':
        path = Path(args.trace_file) if args.trace_file else default_trace_path(args.task)
        trace = start_trace(args.task, args.goal, args.success, args.failure, args.estimated_tool_calls, args.estimated_minutes, args.external, path)
        print(json.dumps({'trace_file': str(path), 'trace': trace}, ensure_ascii=False, indent=2))
    elif args.command == 'recall':
        trace = update_recall(Path(args.trace_file), args.known, args.rules, args.entities, args.gaps)
        print(json.dumps({'trace_file': args.trace_file, 'trace': trace}, ensure_ascii=False, indent=2))
    elif args.command == 'checkpoint':
        trace = append_checkpoint(Path(args.trace_file), args.decision, args.fact, args.risk, args.next_step, args.tool_calls, args.retry_inc, args.fallback_inc)
        print(json.dumps({'trace_file': args.trace_file, 'trace': trace}, ensure_ascii=False, indent=2))
    elif args.command == 'verify':
        trace = update_verify(Path(args.trace_file), args.evidence_type, args.evidence)
        print(json.dumps({'trace_file': args.trace_file, 'trace': trace}, ensure_ascii=False, indent=2))
    elif args.command == 'writeback':
        trace = update_writeback(Path(args.trace_file), args.layer)
        print(json.dumps({'trace_file': args.trace_file, 'trace': trace}, ensure_ascii=False, indent=2))
    elif args.command == 'show':
        show(Path(args.trace_file))
    elif args.command == 'validate':
        validate(Path(args.trace_file))
