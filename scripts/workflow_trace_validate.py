#!/usr/bin/env python3
"""workflow_trace_validate

职责：
- 负责 workflow trace 的 schema 校验与语义校验分级
- 统一产出 validate 结果结构
- 不负责 trace 读写、不负责 CLI 分发
"""

import json
from pathlib import Path

from workflow_validator import validate_workflow

TRACE_REQUIRED_FIELDS = {
    'task': str,
    'goal': str,
    'success_criteria': list,
    'failure_conditions': list,
    'metrics': dict,
    'executed_nodes': list,
    'checkpoints': list,
    'verify': dict,
    'writeback_layers': list,
}
TRACE_METRIC_FIELDS = {
    'tool_calls': int,
    'retry_count': int,
    'fallback_count': int,
}
CHECKPOINT_FIELD_TYPES = {
    'DEC': str,
    'FACT': str,
    'RISK': str,
    'NEXT': str,
    'tool_calls_at_checkpoint': int,
}


def issue(level: str, code: str, message: str, path: str = '') -> dict:
    item = {'level': level, 'code': code, 'message': message}
    if path:
        item['path'] = path
    return item


def _expected_type_name(expected) -> str:
    if isinstance(expected, tuple):
        return ' | '.join(t.__name__ for t in expected)
    return expected.__name__


def summarize_issues(issues: list[dict]) -> dict:
    summary = {'critical': 0, 'error': 0, 'warning': 0}
    for item in issues:
        level = item.get('level')
        if level in summary:
            summary[level] += 1
    return summary


def validate_trace_schema(trace: dict) -> list[dict]:
    issues = []
    for field, expected in TRACE_REQUIRED_FIELDS.items():
        if field not in trace:
            issues.append(issue('critical', 'schema.missing_required', f'Missing required field: {field}', field))
            continue
        if not isinstance(trace[field], expected):
            issues.append(issue('critical', 'schema.type_mismatch', f'Expected {field} to be {_expected_type_name(expected)}', field))

    metrics = trace.get('metrics')
    if isinstance(metrics, dict):
        for field, expected in TRACE_METRIC_FIELDS.items():
            if field in metrics and not isinstance(metrics[field], expected):
                issues.append(issue('critical', 'schema.type_mismatch', f'Expected metrics.{field} to be {_expected_type_name(expected)}', f'metrics.{field}'))

    executed_nodes = trace.get('executed_nodes')
    if isinstance(executed_nodes, list):
        for idx, value in enumerate(executed_nodes):
            if not isinstance(value, str):
                issues.append(issue('critical', 'schema.type_mismatch', 'executed_nodes items must be str', f'executed_nodes[{idx}]'))

    checkpoints = trace.get('checkpoints')
    if isinstance(checkpoints, list):
        for idx, checkpoint in enumerate(checkpoints):
            if not isinstance(checkpoint, dict):
                issues.append(issue('critical', 'schema.type_mismatch', 'checkpoint items must be dict', f'checkpoints[{idx}]'))
                continue
            for field, expected in CHECKPOINT_FIELD_TYPES.items():
                if field in checkpoint and not isinstance(checkpoint[field], expected):
                    issues.append(issue('critical', 'schema.type_mismatch', f'Expected checkpoints[{idx}].{field} to be {_expected_type_name(expected)}', f'checkpoints[{idx}].{field}'))

    verify = trace.get('verify')
    if isinstance(verify, dict):
        for field in ('evidence_type', 'evidence'):
            if field in verify and not isinstance(verify[field], str):
                issues.append(issue('critical', 'schema.type_mismatch', f'Expected verify.{field} to be str', f'verify.{field}'))

    recall = trace.get('recall')
    if recall is not None and not isinstance(recall, dict):
        issues.append(issue('critical', 'schema.type_mismatch', 'Expected recall to be dict or null', 'recall'))

    writeback_layers = trace.get('writeback_layers')
    if isinstance(writeback_layers, list):
        for idx, value in enumerate(writeback_layers):
            if not isinstance(value, str):
                issues.append(issue('critical', 'schema.type_mismatch', 'writeback_layers items must be str', f'writeback_layers[{idx}]'))

    return issues


def build_validation_result(*, trace_file: str, issues: list[dict], workflow: dict | None, metrics: dict, errors: list[str], warnings: list[str]) -> dict:
    summary = summarize_issues(issues)
    status = 'FAIL' if (summary['critical'] or summary['error']) else 'WARN' if summary['warning'] else 'PASS'
    return {
        'trace_file': trace_file,
        'status': status,
        'schema_ok': summary['critical'] == 0,
        'issues': issues,
        'summary': summary,
        'errors': errors,
        'warnings': warnings,
        'workflow': workflow,
        'metrics': metrics,
    }


def build_file_error_result(path: Path, code: str, message: str) -> dict:
    issues = [issue('critical', code, message, str(path))]
    return build_validation_result(
        trace_file=str(path),
        issues=issues,
        workflow=None,
        metrics={},
        errors=[],
        warnings=[],
    )


def validate_trace_data(trace: dict, trace_file: str = '') -> dict:
    schema_issues = validate_trace_schema(trace)
    try:
        workflow = validate_workflow(trace)
    except Exception as exc:
        workflow = {
            'status': 'ERROR',
            'long_task': False,
            'errors': [f'Workflow validator crashed: {exc}'],
            'warnings': [],
            'metrics': trace.get('metrics', {}),
        }

    issues = list(schema_issues)
    issues.extend(issue('error', 'workflow.error', msg) for msg in workflow.get('errors', []))
    issues.extend(issue('warning', 'workflow.warning', msg) for msg in workflow.get('warnings', []))
    return build_validation_result(
        trace_file=trace_file,
        issues=issues,
        workflow=workflow,
        metrics=workflow.get('metrics', trace.get('metrics', {})),
        errors=workflow.get('errors', []),
        warnings=workflow.get('warnings', []),
    )


def validate_trace_file(path: Path, read_trace_fn) -> dict:
    try:
        trace = read_trace_fn(path)
    except FileNotFoundError:
        return build_file_error_result(path, 'io.file_not_found', f'Trace file not found: {path}')
    except json.JSONDecodeError as exc:
        return build_file_error_result(path, 'io.invalid_json', f'Invalid JSON: {exc}')
    return validate_trace_data(trace, trace_file=str(path))
