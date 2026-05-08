#!/usr/bin/env python3
"""
最小缓存监控脚本
从 OpenClaw 日志中提取 cache token 使用情况
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta

def find_recent_usage():
    """从最近的会话日志中提取 usage 信息"""
    results = []
    
    # 尝试从多个可能的日志位置读取
    log_paths = [
        Path.home() / '.openclaw' / 'sessions',
        Path.home() / '.openclaw' / 'agents' / 'main' / 'agent',
        Path('/root/.openclaw/workspace-general-agent'),
    ]
    
    for base in log_paths:
        if not base.exists():
            continue
        
        # 查找 .jsonl 文件
        for log_file in base.rglob('*.jsonl'):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            data = json.loads(line)
                            if 'usage' in data:
                                usage = data['usage']
                                if 'input_tokens' in usage:
                                    results.append({
                                        'timestamp': data.get('timestamp', 'unknown'),
                                        'input_tokens': usage.get('input_tokens', 0),
                                        'cache_creation': usage.get('cache_creation_input_tokens', 0),
                                        'cache_read': usage.get('cache_read_input_tokens', 0),
                                        'output_tokens': usage.get('output_tokens', 0),
                                    })
                        except json.JSONDecodeError:
                            continue
            except Exception:
                continue
    
    return results

def calculate_stats(results):
    """计算缓存统计"""
    if not results:
        return None
    
    total_input = sum(r['input_tokens'] for r in results)
    total_cache_read = sum(r['cache_read'] for r in results)
    total_cache_creation = sum(r['cache_creation'] for r in results)
    total_output = sum(r['output_tokens'] for r in results)
    
    # 缓存命中率 = cache_read / (input + cache_read)
    total_processed = total_input + total_cache_read
    hit_rate = (total_cache_read / total_processed * 100) if total_processed > 0 else 0
    
    # 成本节省（假设 cache_read 是 input 价格的 10%）
    # Claude Opus 4 input: ~$15/1M tokens
    input_cost = total_input * 15 / 1_000_000
    cache_read_cost = total_cache_read * 1.5 / 1_000_000  # 10% of input price
    cache_creation_cost = total_cache_creation * 18.75 / 1_000_000  # 125% of input price
    output_cost = total_output * 75 / 1_000_000  # ~$75/1M tokens
    
    total_cost = input_cost + cache_read_cost + cache_creation_cost + output_cost
    
    # 如果没有缓存，成本会是多少
    no_cache_cost = (total_input + total_cache_read) * 15 / 1_000_000 + output_cost
    saved_cost = no_cache_cost - total_cost
    
    return {
        'requests': len(results),
        'total_input': total_input,
        'total_cache_read': total_cache_read,
        'total_cache_creation': total_cache_creation,
        'total_output': total_output,
        'hit_rate': hit_rate,
        'total_cost': total_cost,
        'saved_cost': saved_cost,
    }

def main():
    print("=== OpenClaw Cache Monitor ===\n")
    
    results = find_recent_usage()
    
    if not results:
        print("❌ 未找到任何 usage 数据")
        print("可能原因：")
        print("  1. 日志文件不在预期位置")
        print("  2. 最近没有 API 调用")
        print("  3. 日志格式不包含 usage 字段")
        return
    
    print(f"📊 找到 {len(results)} 条记录\n")
    
    # 显示最近 5 条
    print("最近 5 条记录：")
    for r in results[-5:]:
        print(f"  {r['timestamp']}: input={r['input_tokens']:,} cache_read={r['cache_read']:,} cache_creation={r['cache_creation']:,}")
    
    print("\n" + "="*50)
    
    stats = calculate_stats(results)
    if stats:
        print(f"\n📈 缓存统计（基于 {stats['requests']} 次请求）：")
        print(f"  总输入 tokens:        {stats['total_input']:,}")
        print(f"  缓存命中 tokens:      {stats['total_cache_read']:,}")
        print(f"  缓存创建 tokens:      {stats['total_cache_creation']:,}")
        print(f"  总输出 tokens:        {stats['total_output']:,}")
        print(f"\n  🎯 缓存命中率:        {stats['hit_rate']:.1f}%")
        print(f"  💰 总成本:            ${stats['total_cost']:.4f}")
        print(f"  💵 节省成本:          ${stats['saved_cost']:.4f}")
        
        if stats['hit_rate'] > 0:
            print(f"\n✅ 缓存已生效")
        else:
            print(f"\n⚠️  当前无缓存命中")

if __name__ == '__main__':
    main()
