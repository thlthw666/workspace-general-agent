#!/usr/bin/env python3
import sys
import json
from typing import Dict, List

REQUIRED_TOP_LEVEL = ['goal', 'success_criteria', 'failure_conditions', 'metrics']
RECALL_KEYS = ['KNOWN', 'RULES', 'ENTITIES', 'GAPS']
CHECKPOINT_KEYS = ['DEC', 'FACT', 'RISK', 'NEXT']
VALID_WRITEBACK = {'daily', 'durable', 'procedural', 'index'}


def is_long_task(trace: Dict) -> bool:
    return (
        trace.get('long_task') is True
        or int(trace.get('estimated_tool_calls', 0) or 0) > 5
        or int(trace.get('duration_min', 0) or 0) > 5
        or str(trace.get('task_state', '')).lower() == 'continuation'
    )


def validate_recall(trace: Dict, errors: List[str], warnings: List[str]):
    recall = trace.get('recall')
    if not recall:
        errors.append('Missing recall block for long/continuation task.')
        return
    missing = [k for k in RECALL_KEYS if k not in recall]
    if missing:
        errors.append(f'Missing recall keys: {missing}')
    if not any(recall.get(k) for k in RECALL_KEYS):
        warnings.append('Recall block exists but is empty.')


def validate_checkpoints(trace: Dict, errors: List[str], warnings: List[str]):
    cps = trace.get('checkpoints') or []
    if not cps:
        errors.append('No checkpoints found.')
        return
    malformed = []
    for idx, cp in enumerate(cps, start=1):
        missing = [k for k in CHECKPOINT_KEYS if k not in cp]
        if missing:
            malformed.append({'index': idx, 'missing': missing})
    if malformed:
        errors.append(f'Malformed checkpoints: {malformed}')
    if len(cps) == 1:
        warnings.append('Only one checkpoint found; verify this was enough for the task length.')


def validate_verify(trace: Dict, errors: List[str]):
    verify = trace.get('verify') or {}
    evidence = verify.get('evidence')
    evidence_type = verify.get('evidence_type')
    if not evidence or not evidence_type:
        errors.append('Missing verify evidence or evidence_type.')


def validate_writeback(trace: Dict, errors: List[str], warnings: List[str]):
    layers = trace.get('writeback_layers') or []
    if not layers:
        errors.append('No writeback_layers declared.')
        return
    invalid = [x for x in layers if x not in VALID_WRITEBACK]
    if invalid:
        errors.append(f'Invalid writeback layers: {invalid}')
    if 'daily' not in layers:
        warnings.append('daily writeback missing; this is unusual for non-trivial tasks.')


def validate_workflow(trace: Dict):
    errors, warnings = [], []
    missing = [node for node in REQUIRED_TOP_LEVEL if node not in trace]
    if missing:
        errors.append(f'Missing mandatory workflow nodes: {missing}')

    if not trace.get('executed_nodes'):
        errors.append('No nodes were actually executed.')

    long_task = is_long_task(trace)
    if long_task:
        validate_recall(trace, errors, warnings)
        validate_checkpoints(trace, errors, warnings)
        validate_verify(trace, errors)
        validate_writeback(trace, errors, warnings)
    else:
        # for short task, verify is still strongly recommended
        if not trace.get('verify'):
            warnings.append('Short task missing verify block.')
        if not trace.get('writeback_layers'):
            warnings.append('Short task missing writeback_layers.')

    status = 'PASS' if not errors else 'FAIL'
    return {
        'status': status,
        'long_task': long_task,
        'errors': errors,
        'warnings': warnings,
        'metrics': trace.get('metrics', {})
    }


if __name__ == '__main__':
    try:
        trace_data = json.loads(sys.stdin.read())
        result = validate_workflow(trace_data)
        print(json.dumps(result, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'status': 'ERROR', 'reason': str(e)}, ensure_ascii=False))
