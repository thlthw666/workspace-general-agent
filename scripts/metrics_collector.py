#!/usr/bin/env python3
"""metrics_collector.py

职责：收集系统核心度量指标
- Recall 成功率（触发次数 / 成功次数）
- Dream 升级率（处理条目数 / 升级条目数）
- Checkpoint 覆盖率（应产出任务数 / 实际产出任务数）
- 长任务完成率（总数 / 满足 Success Criteria 任务数）
- 进化速度（首次错误数 / 重复错误数）
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = SCRIPT_DIR.parent


def resolve_workspace(workspace=None):
    if workspace:
        return Path(workspace)
    return DEFAULT_WORKSPACE


def collect_recall_metrics(workspace: Path, days: int = 7) -> Dict:
    """收集 Recall 度量"""
    trace_dir = workspace / 'tasks' / 'workflow-traces'
    if not trace_dir.exists():
        return {'triggered': 0, 'succeeded': 0, 'success_rate': 0.0}
    
    triggered = 0
    succeeded = 0
    cutoff = datetime.now() - timedelta(days=days)
    
    for trace_file in trace_dir.glob('*.json'):
        try:
            trace = json.loads(trace_file.read_text(encoding='utf-8'))
            # 检查文件修改时间
            mtime = datetime.fromtimestamp(trace_file.stat().st_mtime)
            if mtime < cutoff:
                continue
            
            if trace.get('recall'):
                triggered += 1
                # 如果 recall 有 KNOWN/RULES/ENTITIES/GAPS 任一字段，视为成功
                recall = trace['recall']
                if any(k in recall for k in ['KNOWN', 'RULES', 'ENTITIES', 'GAPS']):
                    succeeded += 1
        except Exception:
            continue
    
    success_rate = (succeeded / triggered * 100) if triggered > 0 else 0.0
    return {
        'triggered': triggered,
        'succeeded': succeeded,
        'success_rate': round(success_rate, 2)
    }


def collect_dream_metrics(workspace: Path, days: int = 7) -> Dict:
    """收集 Dream 度量"""
    dream_log = workspace / 'memory' / 'dream-log.md'
    if not dream_log.exists():
        return {'total_runs': 0, 'total_items': 0, 'promoted_items': 0, 'promotion_rate': 0.0}
    
    total_runs = 0
    total_items = 0
    promoted_items = 0
    cutoff = datetime.now() - timedelta(days=days)
    
    try:
        content = dream_log.read_text(encoding='utf-8')
        lines = content.split('\n')
        
        for line in lines:
            # 匹配日期行：## 2026-04-10 或 ### 2026-04-10
            if line.startswith('##') and len(line.split()) >= 2:
                date_str = line.split()[1]
                try:
                    log_date = datetime.strptime(date_str, '%Y-%m-%d')
                    if log_date < cutoff:
                        continue
                    total_runs += 1
                except ValueError:
                    continue
            
            # 匹配处理条目：- 处理 X 条
            if '处理' in line and '条' in line:
                try:
                    num = int(line.split('处理')[1].split('条')[0].strip())
                    total_items += num
                except (ValueError, IndexError):
                    pass
            
            # 匹配升级条目：- 升级 X 条 或 - 提升 X 条
            if ('升级' in line or '提升' in line) and '条' in line:
                try:
                    if '升级' in line:
                        num = int(line.split('升级')[1].split('条')[0].strip())
                    else:
                        num = int(line.split('提升')[1].split('条')[0].strip())
                    promoted_items += num
                except (ValueError, IndexError):
                    pass
    except Exception:
        pass
    
    promotion_rate = (promoted_items / total_items * 100) if total_items > 0 else 0.0
    return {
        'total_runs': total_runs,
        'total_items': total_items,
        'promoted_items': promoted_items,
        'promotion_rate': round(promotion_rate, 2)
    }


def collect_checkpoint_metrics(workspace: Path, days: int = 7) -> Dict:
    """收集 Checkpoint 度量"""
    trace_dir = workspace / 'tasks' / 'workflow-traces'
    if not trace_dir.exists():
        return {'long_tasks': 0, 'with_checkpoints': 0, 'coverage_rate': 0.0}
    
    long_tasks = 0
    with_checkpoints = 0
    cutoff = datetime.now() - timedelta(days=days)
    
    for trace_file in trace_dir.glob('*.json'):
        try:
            trace = json.loads(trace_file.read_text(encoding='utf-8'))
            mtime = datetime.fromtimestamp(trace_file.stat().st_mtime)
            if mtime < cutoff:
                continue
            
            # 长任务定义：estimated_tool_calls > 5 或 duration_min > 5
            if trace.get('estimated_tool_calls', 0) > 5 or trace.get('duration_min', 0) > 5:
                long_tasks += 1
                if trace.get('checkpoints') and len(trace['checkpoints']) > 0:
                    with_checkpoints += 1
        except Exception:
            continue
    
    coverage_rate = (with_checkpoints / long_tasks * 100) if long_tasks > 0 else 0.0
    return {
        'long_tasks': long_tasks,
        'with_checkpoints': with_checkpoints,
        'coverage_rate': round(coverage_rate, 2)
    }


def collect_task_completion_metrics(workspace: Path, days: int = 7) -> Dict:
    """收集长任务完成率度量"""
    trace_dir = workspace / 'tasks' / 'workflow-traces'
    if not trace_dir.exists():
        return {'total_tasks': 0, 'completed_tasks': 0, 'completion_rate': 0.0}
    
    total_tasks = 0
    completed_tasks = 0
    cutoff = datetime.now() - timedelta(days=days)
    
    for trace_file in trace_dir.glob('*.json'):
        try:
            trace = json.loads(trace_file.read_text(encoding='utf-8'))
            mtime = datetime.fromtimestamp(trace_file.stat().st_mtime)
            if mtime < cutoff:
                continue
            
            # 长任务定义：estimated_tool_calls > 5 或 duration_min > 5
            if trace.get('estimated_tool_calls', 0) > 5 or trace.get('duration_min', 0) > 5:
                total_tasks += 1
                # 完成定义：verify 字段存在且 success_criteria_met = true
                verify = trace.get('verify', {})
                if verify.get('success_criteria_met') is True:
                    completed_tasks += 1
        except Exception:
            continue
    
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0.0
    return {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'completion_rate': round(completion_rate, 2)
    }


def collect_evolution_metrics(workspace: Path, days: int = 30) -> Dict:
    """收集进化速度度量"""
    growth_log = workspace / 'memory-system' / 'Growth-Log.md'
    if not growth_log.exists():
        return {'first_errors': 0, 'repeated_errors': 0, 'evolution_speed': 0.0}
    
    first_errors = 0
    repeated_errors = 0
    cutoff = datetime.now() - timedelta(days=days)
    
    try:
        content = growth_log.read_text(encoding='utf-8')
        lines = content.split('\n')
        
        for line in lines:
            # 匹配日期：2026-04-10 或 ### 2026-04-10
            if any(line.startswith(prefix) for prefix in ['###', '-', '##']):
                # 提取日期
                parts = line.split()
                for part in parts:
                    if len(part) == 10 and part.count('-') == 2:
                        try:
                            log_date = datetime.strptime(part, '%Y-%m-%d')
                            if log_date < cutoff:
                                continue
                        except ValueError:
                            continue
            
            # 匹配首次错误：根因、修复、结果
            if '根因：' in line and '修复：' in line:
                first_errors += 1
            
            # 匹配重复错误：同类错误、再次出现
            if '同类错误' in line or '再次出现' in line or '重复' in line:
                repeated_errors += 1
    except Exception:
        pass
    
    # 进化速度 = 1 - (重复错误数 / 首次错误数)
    # 越接近 1 说明进化越快（重复错误越少）
    evolution_speed = (1 - (repeated_errors / first_errors)) * 100 if first_errors > 0 else 100.0
    return {
        'first_errors': first_errors,
        'repeated_errors': repeated_errors,
        'evolution_speed': round(evolution_speed, 2)
    }


def collect_all_metrics(workspace: Path, days: int = 7) -> Dict:
    """收集所有度量"""
    return {
        'collection_time': datetime.now().isoformat(),
        'collection_period_days': days,
        'recall': collect_recall_metrics(workspace, days),
        'dream': collect_dream_metrics(workspace, days),
        'checkpoint': collect_checkpoint_metrics(workspace, days),
        'task_completion': collect_task_completion_metrics(workspace, days),
        'evolution': collect_evolution_metrics(workspace, 30)  # 进化度量看 30 天
    }


def emit_json(data: Dict):
    try:
        sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        sys.stdout.flush()
    except BrokenPipeError:
        sys.stdout = None


def main():
    parser = argparse.ArgumentParser(description='Collect system metrics')
    parser.add_argument('--workspace', type=str, help='Workspace directory')
    parser.add_argument('--days', type=int, default=7, help='Collection period in days (default: 7)')
    parser.add_argument('--output', type=str, help='Output file path (default: stdout)')
    
    args = parser.parse_args()
    workspace = resolve_workspace(args.workspace)
    metrics = collect_all_metrics(workspace, args.days)
    
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f"Metrics saved to {output_path}", file=sys.stderr)
    else:
        emit_json(metrics)


if __name__ == '__main__':
    main()
