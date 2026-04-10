#!/usr/bin/env python3
"""workflow_trace

职责：
- 作为 workflow trace 的 CLI 入口
- 负责参数解析、命令分发与 JSON 输出
- 不承载核心业务规则，规则下沉到 core / validate / store
"""

import argparse
import json
import sys
from pathlib import Path

from workflow_trace_core import (
    TRACE_DIR,
    accept_subagent_report,
    append_checkpoint,
    default_trace_path,
    read_trace,
    scan_checkpoint_reminders,
    should_trigger_checkpoint_reminder,
    start_trace,
    sync_plan_files,
    sync_task_graph,
    update_recall,
    update_verify,
    update_writeback,
    validate_trace_file,
)


def show(path: Path):
    emit_json(read_trace(path))


def validate(path: Path):
    emit_json(validate_trace_file(path))


def checkpoint_hint(path: Path, threshold: int):
    emit_json(should_trigger_checkpoint_reminder(read_trace(path), threshold=threshold))


def sync_plan(trace_file: Path, task_plan_file: Path = None, progress_file: Path = None):
    emit_json(sync_plan_files(trace_file, task_plan_file, progress_file))


def subagent_accept(trace_file: Path, report_json: str):
    emit_json(accept_subagent_report(trace_file, json.loads(report_json)))


def task_sync(trace_file: Path, task_id: str, owner: str, priority: str = 'medium', title: str = '', context_hint: str = '', blocked_reason: str = '', graph_file: Path | None = None):
    emit_json(sync_task_graph(trace_file, task_id, owner, priority, title, context_hint, blocked_reason, graph_file or Path('/root/.openclaw/shared-memory/task-graph.json')))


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

    sa = sub.add_parser('subagent-accept')
    sa.add_argument('--trace-file', required=True)
    sa.add_argument('--report-json', required=True)

    ts = sub.add_parser('task-sync')
    ts.add_argument('--trace-file', required=True)
    ts.add_argument('--task-id', required=True)
    ts.add_argument('--owner', required=True)
    ts.add_argument('--priority', default='medium')
    ts.add_argument('--title', default='')
    ts.add_argument('--context-hint', default='')
    ts.add_argument('--blocked-reason', default='')
    ts.add_argument('--graph-file', default='')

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
    elif args.command == 'subagent-accept':
        subagent_accept(Path(args.trace_file), args.report_json)
    elif args.command == 'task-sync':
        task_sync(Path(args.trace_file), args.task_id, args.owner, args.priority, args.title, args.context_hint, args.blocked_reason, Path(args.graph_file) if args.graph_file else None)
    elif args.command == 'auto-check':
        auto_check(Path(args.trace_dir) if args.trace_dir else None, args.threshold)
