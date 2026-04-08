#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

KEY_JOBS = [
    {'id': 'ee4a7438-354a-4a56-aeae-82590a7e93ce', 'label': 'trend-heartbeat-hourly'},
    {'id': '7a4c9a00-c197-43ee-afb4-3cfc4bb5d821', 'label': 'Skill Hub 自动巡检'},
    {'id': 'ff2f35c5-6e98-4742-b081-1e733e76c41c', 'label': 'skill-graph-daily-audit（异常推送）-v3'},
    {'id': 'd5ed7c9c-b52d-4d80-8aef-431fa33fb531', 'label': 'memory-lifecycle-daily-cleanup'},
    {'id': 'fc7235c9-bb8e-4341-a7d4-399013127859', 'label': 'SEM-每日高价值经验写回（静默）-v3'},
    {'id': '448a13a3-03ee-4d5f-8eeb-652790a4892d', 'label': 'memory-evolution-autopilot（静默）-v3'},
    {'id': '791d8091-18ee-4e33-a652-999734b736b7', 'label': '每日夜间汇总报告（21:20）-v4'},
]

FIXED_RHYTHM = [
    '07:00 汇总（当前）',
    '08:00 趋势推送',
    '13:00 趋势推送',
    '20:00 趋势推送',
    '21:20 夜报总结',
]


def _load_jobs_from_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return list(payload.get('jobs', []) or payload.get('items', []) or [])


def summarize_job(job: dict[str, Any]) -> tuple[str, str, str]:
    name = job.get('name', 'unknown')
    state = job.get('state', {}) or {}
    status = state.get('lastStatus') or 'unknown'
    error = state.get('lastError') or ''
    return name, str(status), str(error)


def build_report(jobs: list[dict[str, Any]], now: datetime, skill_hub_summary: str | None = None) -> str:
    by_id = {str(job.get('id')): job for job in jobs if job.get('id') is not None}
    by_name = {str(job.get('name')): job for job in jobs if job.get('name') is not None}
    completed_lines: list[str] = []
    abnormal_lines: list[str] = []

    for spec in KEY_JOBS:
        job = by_id.get(spec['id']) or by_name.get(spec['label'])
        display_name = job.get('name') if job else spec['label']
        if job is None:
            completed_lines.append(f'- {display_name}：unknown')
            continue
        _, status, error = summarize_job(job)
        completed_lines.append(f'- {display_name}：{status}')
        if status != 'ok':
            detail = f'{display_name}={status}'
            if error:
                detail += f'（{error}）'
            abnormal_lines.append(f'- {detail}')

    if skill_hub_summary:
        summary_line = skill_hub_summary.strip()
        if 'PASS' in summary_line and 'missing=0' in summary_line and 'extra=0' in summary_line and 'broken=0' in summary_line and 'drift=0' in summary_line:
            if not abnormal_lines:
                abnormal_lines.append('- 无新的阻塞异常；各自动化链路维持当前状态。')
            abnormal_lines.append(f'- {summary_line}')
        else:
            abnormal_lines.append(f'- {summary_line}')

    if not abnormal_lines:
        abnormal_lines.append('- 无新的阻塞异常；各自动化链路维持当前状态。')

    lines = [
        f'石头哥，早。以下是今日晨报（{now.strftime("%Y-%m-%d")}）：',
        '',
        '1) 昨日任务完成情况',
        *completed_lines,
        '',
        '2) 异常与待处理',
        *abnormal_lines,
        '',
        '3) 今天固定节奏',
        *[f'- {item}' for item in FIXED_RHYTHM],
        '',
        '08:00 的趋势正文仍由 trend-agent 单独发送，这里不重复市场细节。',
    ]
    return '\n'.join(lines)


def run_cmd(command: list[str]) -> str:
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    return completed.stdout


def fetch_jobs() -> list[dict[str, Any]]:
    raw = run_cmd(['openclaw', 'cron', 'list', '--json'])
    return _load_jobs_from_payload(json.loads(raw))


def fetch_skill_hub_summary() -> str:
    script = Path(__file__).with_name('skill_hub_audit.py')
    command = [
        'python3', str(script),
        '--manifest', '/root/.openclaw/shared-memory/skill-hub/manifest.yaml',
        '--all',
        '--summary-text',
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    output = (completed.stdout or completed.stderr).strip()
    if not output:
        return 'Skill Hub audit: UNKNOWN'
    return output.splitlines()[0]


def main() -> int:
    parser = argparse.ArgumentParser(description='Generate deterministic 07:00 morning task summary.')
    parser.add_argument('--json-path', help='Optional local cron list JSON for testing/debug.')
    parser.add_argument('--skip-skill-hub', action='store_true')
    args = parser.parse_args()

    tz = ZoneInfo('Asia/Shanghai')
    now = datetime.now(tz)

    if args.json_path:
        payload = json.loads(Path(args.json_path).read_text())
        jobs = _load_jobs_from_payload(payload)
    else:
        jobs = fetch_jobs()

    skill_hub_summary = None if args.skip_skill_hub else fetch_skill_hub_summary()
    print(build_report(jobs=jobs, now=now, skill_hub_summary=skill_hub_summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
