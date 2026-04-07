#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path
from typing import Dict, List

WORKSPACE = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = WORKSPACE / 'memory-system' / 'templates'

RECALL_HINT_PATTERNS = [
    r'继续', r'接着', r'上次', r'续接', r'follow\s*up',
    r'https?://', r'open_id', r'chat_id', r'app_token', r'table_id',
    r'文档', r'知识库', r'表格', r'多维表格', r'日程', r'看板', r'项目',
    r'决策', r'偏好', r'待办', r'链接', r'记录', r'恢复'
]

EXTERNAL_HINT_PATTERNS = [
    r'发消息', r'发送', r'回复', r'通知', r'发布', r'外发', r'转发', r'邮件', r'同步给', r'公开'
]

RISK_HINT_PATTERNS = [
    r'rm\s', r'delete', r'drop', r'truncate', r'revoke', r'覆盖', r'删除', r'改配置', r'改路由', r'切模型'
]

INDEX_ENTITY_HINTS = [r'https?://', r'open_id', r'chat_id', r'app_token', r'table_id', r'event_id', r'file_token', r'路径']


def load_template(name: str) -> str:
    path = TEMPLATE_DIR / name
    return path.read_text(encoding='utf-8') if path.exists() else ''


def any_match(patterns: List[str], text: str) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)


def classify_task(task: str, estimated_tool_calls: int = 0, estimated_minutes: int = 0, external: bool = False) -> Dict:
    continuation = any_match([r'继续', r'接着', r'上次', r'续接', r'恢复'], task)
    long_task = estimated_tool_calls > 5 or estimated_minutes > 5 or any_match([r'逐步', r'分阶段', r'继续推进', r'系统改造', r'长任务'], task)
    is_external = external or any_match(EXTERNAL_HINT_PATTERNS, task)
    is_high_risk = is_external or any_match(RISK_HINT_PATTERNS, task)
    needs_recall = continuation or any_match(RECALL_HINT_PATTERNS, task)
    needs_checkpoint = long_task or estimated_tool_calls >= 3 or any_match([r'排查', r'调试', r'推进', r'改造', r'修复'], task)

    suggested_writeback = ['daily']
    if any_match([r'偏好', r'长期', r'决策', r'默认', r'约定', r'固定'], task):
        suggested_writeback.append('durable')
    if any_match([r'流程', r'规则', r'SOP', r'模板', r'工作流', r'技能'], task):
        suggested_writeback.append('procedural')
    if any_match(INDEX_ENTITY_HINTS, task):
        suggested_writeback.append('index')

    return {
        'task': task,
        'task_type': 'long' if long_task else 'short',
        'interaction_scope': 'external' if is_external else 'internal',
        'risk_level': 'high' if is_high_risk else 'normal',
        'task_state': 'continuation' if continuation else 'new',
        'needs_recall': needs_recall,
        'needs_checkpoint': needs_checkpoint,
        'checkpoint_cadence': 'each stage / every 3-5 tool calls / on failure or fork' if needs_checkpoint else 'optional',
        'suggested_writeback': list(dict.fromkeys(suggested_writeback)),
        'recommend_deputy': long_task,
        'recommend_verify': True,
    }


def render_intake(task: str, estimated_tool_calls: int, estimated_minutes: int, external: bool, as_json: bool = False):
    payload = classify_task(task, estimated_tool_calls, estimated_minutes, external)
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    tpl = load_template('task-intake-template.md')
    for key, value in payload.items():
        if isinstance(value, list):
            repl = '\n'.join(f'- {x}' for x in value)
        else:
            repl = str(value)
        tpl = tpl.replace('{{' + key.upper() + '}}', repl)
    print(tpl.strip())


def render_recall(task: str, as_json: bool = False):
    need_recall = any_match(RECALL_HINT_PATTERNS, task)
    payload = {
        'task': task,
        'needs_recall': need_recall,
        'template': {'KNOWN': [], 'RULES': [], 'ENTITIES': [], 'GAPS': []},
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


def render_plan(goal: str, success_criteria: List[str], failure_conditions: List[str], as_json: bool = False):
    payload = {
        'goal': goal,
        'success_criteria': success_criteria or [],
        'failure_conditions': failure_conditions or []
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    tpl = load_template('plan-template.md')
    tpl = tpl.replace('{{GOAL}}', goal or '（目标）')
    sc = '\n'.join(f'- {x}' for x in (success_criteria or ['（成功标准）']))
    fc = '\n'.join(f'- {x}' for x in (failure_conditions or ['（失败条件）']))
    tpl = tpl.replace('{{SUCCESS_CRITERIA}}', sc)
    tpl = tpl.replace('{{FAILURE_CONDITIONS}}', fc)
    print(tpl.strip())


def render_starter(task: str, goal: str, success_criteria: List[str], failure_conditions: List[str], estimated_tool_calls: int, estimated_minutes: int, external: bool, as_json: bool = False):
    intake = classify_task(task, estimated_tool_calls, estimated_minutes, external)
    payload = {
        'intake': intake,
        'recall': {'KNOWN': [], 'RULES': [], 'ENTITIES': [], 'GAPS': []} if intake['needs_recall'] else None,
        'plan': {
            'goal': goal,
            'success_criteria': success_criteria or [],
            'failure_conditions': failure_conditions or []
        }
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    render_intake(task, estimated_tool_calls, estimated_minutes, external, as_json=False)
    print('\n---')
    if intake['needs_recall']:
        render_recall(task, as_json=False)
        print('\n---')
    render_plan(goal, success_criteria, failure_conditions, as_json=False)


def render_checkpoint(goal: str, decision: str, fact: str, risk: str, next_step: str, as_json: bool = False):
    payload = {'goal': goal, 'DEC': decision, 'FACT': fact, 'RISK': risk, 'NEXT': next_step}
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
    payload = {'kind': kind, 'task': task, 'template_file': str((TEMPLATE_DIR / template_name).relative_to(WORKSPACE))}
    if as_json:
        payload['template'] = body
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f'## Writeback Hook\n- kind: {kind}\n- task: {task}\n')
    print(body.strip().replace('{{TASK}}', task or '（本次任务）'))


def build_parser():
    parser = argparse.ArgumentParser(description='Memory-driven workflow helper hooks')
    sub = parser.add_subparsers(dest='command', required=True)

    p_intake = sub.add_parser('intake', help='Classify task and suggest workflow hooks')
    p_intake.add_argument('--task', required=True)
    p_intake.add_argument('--estimated-tool-calls', type=int, default=0)
    p_intake.add_argument('--estimated-minutes', type=int, default=0)
    p_intake.add_argument('--external', action='store_true')
    p_intake.add_argument('--json', action='store_true')

    p_recall = sub.add_parser('recall', help='Render pre-task recall hook')
    p_recall.add_argument('--task', required=True)
    p_recall.add_argument('--json', action='store_true')

    p_plan = sub.add_parser('plan', help='Render goal / success / failure plan block')
    p_plan.add_argument('--goal', default='')
    p_plan.add_argument('--success', action='append', default=[])
    p_plan.add_argument('--failure', action='append', default=[])
    p_plan.add_argument('--json', action='store_true')

    p_starter = sub.add_parser('starter', help='Render intake + recall + plan starter kit')
    p_starter.add_argument('--task', required=True)
    p_starter.add_argument('--goal', default='')
    p_starter.add_argument('--success', action='append', default=[])
    p_starter.add_argument('--failure', action='append', default=[])
    p_starter.add_argument('--estimated-tool-calls', type=int, default=0)
    p_starter.add_argument('--estimated-minutes', type=int, default=0)
    p_starter.add_argument('--external', action='store_true')
    p_starter.add_argument('--json', action='store_true')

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
    if args.command == 'intake':
        render_intake(args.task, args.estimated_tool_calls, args.estimated_minutes, args.external, args.json)
    elif args.command == 'recall':
        render_recall(args.task, args.json)
    elif args.command == 'plan':
        render_plan(args.goal, args.success, args.failure, args.json)
    elif args.command == 'starter':
        render_starter(args.task, args.goal, args.success, args.failure, args.estimated_tool_calls, args.estimated_minutes, args.external, args.json)
    elif args.command == 'checkpoint':
        render_checkpoint(args.goal, args.decision, args.fact, args.risk, args.next_step, args.json)
    elif args.command == 'writeback':
        render_writeback(args.kind, args.task, args.json)
