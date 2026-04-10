#!/usr/bin/env python3
"""monthly_simplification.py

职责：系统复杂度体检器
- 检测规则数量、脚本数量、cron 数量是否超阈值
- 识别可能的机制重复
- 生成简化建议
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = SCRIPT_DIR.parent

# 复杂度阈值（经验值）
THRESHOLDS = {
    'evolution_rules': 12,      # 超过 12 条长期规则，需审视
    'signal_guidance': 12,      # 超过 12 种信号，需审视
    'scripts': 20,              # 超过 20 个 workflow/memory 相关脚本，需审视
    'cron_jobs': 20,            # 超过 20 个 cron 任务，需审视
    'memory_files': 50,         # 超过 50 个 daily memory 文件，需审视归档
}


def resolve_workspace(workspace=None):
    if workspace:
        return Path(workspace)
    return DEFAULT_WORKSPACE


def count_evolution_rules(workspace: Path) -> int:
    rules_file = workspace / 'memory-system' / 'Evolution-Rules.md'
    if not rules_file.exists():
        return 0
    content = rules_file.read_text(encoding='utf-8')
    # 匹配规则标题：## R-2026-04-01-01 或 ### R-2026-04-01-01
    matches = re.findall(r'^##?\s+R-\d{4}-\d{2}-\d{2}-\d{2}', content, re.MULTILINE)
    return len(matches)


def count_signal_guidance(workspace: Path) -> int:
    agents_file = workspace / 'AGENTS.md'
    if not agents_file.exists():
        return 0
    content = agents_file.read_text(encoding='utf-8')
    # 匹配信号：| `LONG_TASK` | 或 | `HEARTBEAT` |
    matches = re.findall(r'\|\s+`[A-Z_]+`\s+\|', content)
    return len(matches)


def count_workflow_scripts(workspace: Path) -> Dict:
    scripts_dir = workspace / 'scripts'
    if not scripts_dir.exists():
        return {'total': 0, 'workflow_memory_scripts': 0, 'files': []}
    
    workflow_memory_files = []
    for script in scripts_dir.glob('*.py'):
        name = script.name.lower()
        if any(keyword in name for keyword in ['workflow', 'memory', 'dream', 'trace', 'hud', 'checkpoint']):
            workflow_memory_files.append(script.name)
    
    return {
        'total': len(list(scripts_dir.glob('*.py'))),
        'workflow_memory_scripts': len(workflow_memory_files),
        'files': sorted(workflow_memory_files)
    }


def count_memory_files(workspace: Path) -> Dict:
    memory_dir = workspace / 'memory'
    if not memory_dir.exists():
        return {'daily_files': 0, 'total_files': 0}
    
    daily_files = list(memory_dir.glob('20*.md'))
    total_files = list(memory_dir.glob('*.md'))
    
    return {
        'daily_files': len(daily_files),
        'total_files': len(total_files)
    }


def get_cron_jobs() -> Dict:
    """通过 openclaw cron list 获取 cron 数量"""
    import subprocess
    try:
        result = subprocess.run(
            ['openclaw', 'cron', 'list'],
            capture_output=True,
            text=True,
            timeout=15
        )
        if result.returncode != 0:
            return {'total': 0, 'error_jobs': 0, 'output': result.stderr}
        
        lines = result.stdout.strip().split('\n')
        # 第一行是表头，后面是任务
        job_lines = lines[1:] if len(lines) > 1 else []
        error_jobs = sum(1 for line in job_lines if ' error ' in line or line.endswith(' error'))
        
        return {
            'total': len(job_lines),
            'error_jobs': error_jobs,
            'output': result.stdout[:1000]  # 截断输出
        }
    except Exception as e:
        return {'total': 0, 'error_jobs': 0, 'output': str(e)}


def detect_mechanism_overlap(workspace: Path) -> List[Dict]:
    """检测可能的机制重复"""
    scripts_dir = workspace / 'scripts'
    if not scripts_dir.exists():
        return []
    
    overlaps = []
    scripts = list(scripts_dir.glob('*.py'))
    
    # 简单规则：按文件名关键词分组，检测重叠
    categories = {
        'memory': [],
        'workflow': [],
        'dream': [],
        'trace': [],
        'audit': [],
    }
    
    for script in scripts:
        name = script.name.lower()
        for category in categories:
            if category in name:
                categories[category].append(script.name)
    
    for category, files in categories.items():
        if len(files) > 2:  # 同类超过 2 个，可能有重叠
            overlaps.append({
                'category': category,
                'count': len(files),
                'files': sorted(files),
                'risk': 'possible_overlap'
            })
    
    return overlaps


def generate_suggestions(metrics: Dict) -> List[str]:
    suggestions = []
    
    if metrics['evolution_rules'] > THRESHOLDS['evolution_rules']:
        suggestions.append(f"Evolution Rules 已达 {metrics['evolution_rules']} 条，建议审视是否有可合并或废弃规则")
    
    if metrics['signal_guidance'] > THRESHOLDS['signal_guidance']:
        suggestions.append(f"Signal Guidance 已达 {metrics['signal_guidance']} 种，建议审视是否有低频信号可合并")
    
    if metrics['scripts']['workflow_memory_scripts'] > THRESHOLDS['scripts']:
        suggestions.append(f"workflow/memory 相关脚本已达 {metrics['scripts']['workflow_memory_scripts']} 个，建议审视是否有功能重复")
    
    if metrics['cron']['total'] > THRESHOLDS['cron_jobs']:
        suggestions.append(f"cron 任务已达 {metrics['cron']['total']} 个，建议审视是否有可合并任务")
    
    if metrics['cron']['error_jobs'] > 0:
        suggestions.append(f"当前有 {metrics['cron']['error_jobs']} 个 cron 任务处于 error，建议优先修复再新增机制")
    
    if metrics['memory']['daily_files'] > THRESHOLDS['memory_files']:
        suggestions.append(f"daily memory 文件已达 {metrics['memory']['daily_files']} 个，建议加强归档与压缩")
    
    if metrics['overlaps']:
        suggestions.append(f"检测到 {len(metrics['overlaps'])} 类可能的机制重叠，建议人工审视")
    
    if not suggestions:
        suggestions.append("当前复杂度处于可接受范围，无需额外简化")
    
    return suggestions


def collect_simplification_metrics(workspace: Path) -> Dict:
    metrics = {
        'scan_time': __import__('datetime').datetime.now().isoformat(),
        'thresholds': THRESHOLDS,
        'evolution_rules': count_evolution_rules(workspace),
        'signal_guidance': count_signal_guidance(workspace),
        'scripts': count_workflow_scripts(workspace),
        'memory': count_memory_files(workspace),
        'cron': get_cron_jobs(),
    }
    metrics['overlaps'] = detect_mechanism_overlap(workspace)
    metrics['suggestions'] = generate_suggestions(metrics)
    return metrics


def emit_json(data: Dict):
    try:
        sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        sys.stdout.flush()
    except BrokenPipeError:
        sys.stdout = None


def main():
    parser = argparse.ArgumentParser(description='Monthly simplification audit')
    parser.add_argument('--workspace', type=str, help='Workspace directory')
    parser.add_argument('--output', type=str, help='Output file path (default: stdout)')
    
    args = parser.parse_args()
    workspace = resolve_workspace(args.workspace)
    metrics = collect_simplification_metrics(workspace)
    
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f"Simplification audit saved to {output_path}", file=sys.stderr)
    else:
        emit_json(metrics)


if __name__ == '__main__':
    main()
