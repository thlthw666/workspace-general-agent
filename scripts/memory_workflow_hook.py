#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = WORKSPACE / 'memory-system' / 'templates'

RECALL_HINT_PATTERNS = [
    r'继续', r'接着', r'上次', r'续接', r'follow\s*up',
    r'https?://', r'open_id', r'chat_id', r'app_token', r'table_id',
    r'文档', r'知识库', r'表格', r'多维表格', r'日程', r'看板', r'项目'
]


def load_template(name: str) -> str:
    path = TEMPLATE_DIR / name
    if path.exists():
        return path.read_text(encoding='utf-8')
    return ''


def render_recall(task: str, as_json: bool = False):
    need_recall = any(re.search(p, task, re.I) for p in RECALL_HINT_PATTERNS)
    payload = {
        'task': task,
        'needs_recall': need_recall,
        'template': {
            'KNOWN': [],
            'RULES': [],
            'ENTITIES': [],
            'GAPS': []
        },
        'hints': [
            '先看 MEMORY.md 的长期规则与偏好',
            '再看当天 / 昨天 daily memory',
            '只补与当前任务强相关的项目文件与实体 ID',
            '不要全量灌上下文'
        ]
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    print(f'## Recall Hook\n- task: {task}\n- needs_recall: {str(need_recall).lower()}\n')
    print(load_template('recall-template.md').strip())


def render_checkpoint(goal: str, decision: str, fact: str, risk: str, next_step: str, as_json: bool = False):
    payload = {
        'goal': goal,
        'DEC': decision,
        'FACT': fact,
        'RISK': risk,
        'NEXT': next_step,
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    tpl = load_template('checkpoint-template.md')
    tpl = tpl.replace('{{GOAL}}', goal or '（本阶段目标）')
    tpl = tpl.replace('{{DEC}}', decision or '（刚做了什么决策）')
    tpl = tpl.replace('{{FACT}}', fact or '（确认了什么事实）')
    tpl = tpl.replace('{{RISK}}', risk or '（当前暴露什么风险）')
    tpl = tpl.replace('{{NEXT}}', next_step or '（下一步做什么）')
    print(tpl.strip())


def render_writeback(kind: str, task: str, as_json: bool = False):
    template_name = f'{kind}-writeback-template.md'
    body = load_template(template_name)
    payload = {
        'kind': kind,
        'task': task,
        'template_file': str((TEMPLATE_DIR / template_name).relative_to(WORKSPACE)),
    }
    if as_json:
        payload['template'] = body
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    print(f'## Writeback Hook\n- kind: {kind}\n- task: {task}\n')
    print(body.strip().replace('{{TASK}}', task or '（本次任务）'))


def build_parser():
    parser = argparse.ArgumentParser(description='Memory-driven workflow helper hooks')
    sub = parser.add_subparsers(dest='command', required=True)

    p_recall = sub.add_parser('recall', help='Render pre-task recall hook')
    p_recall.add_argument('--task', required=True)
    p_recall.add_argument('--json', action='store_true')

    p_cp = sub.add_parser('checkpoint', help='Render checkpoint block')
    p_cp.add_argument('--goal', default='')
    p_cp.add_argument('--decision', default='')
    p_cp.add_argument('--fact', default='')
    p_cp.add_argument('--risk', default='')
    p_cp.add_argument('--next', dest='next_step', default='')
    p_cp.add_argument('--json', action='store_true')

    p_wb = sub.add_parser('writeback', help='Render layered writeback template')
    p_wb.add_argument('--kind', choices=['daily', 'durable', 'procedural', 'index'], required=True)
    p_wb.add_argument('--task', default='')
    p_wb.add_argument('--json', action='store_true')

    return parser


if __name__ == '__main__':
    parser = build_parser()
    args = parser.parse_args()
    if args.command == 'recall':
        render_recall(args.task, args.json)
    elif args.command == 'checkpoint':
        render_checkpoint(args.goal, args.decision, args.fact, args.risk, args.next_step, args.json)
    elif args.command == 'writeback':
        render_writeback(args.kind, args.task, args.json)
