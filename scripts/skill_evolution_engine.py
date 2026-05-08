#!/usr/bin/env python3
"""
技能进化引擎 - 基于 SkillRL 的失败驱动学习

核心思路：
1. 从 error-patterns.md 提取失败模式
2. 从技能图谱找到相关技能
3. 生成技能更新建议（正向策略 + 反事实教训）
4. 追踪技能进化历史
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

WORKSPACE = Path("/root/.openclaw/workspace-general-agent")
SKILLS_DIR = Path("/root/.openclaw/skills")
ERROR_PATTERNS = WORKSPACE / "memory/error-patterns.md"
EVOLUTION_LOG = WORKSPACE / "memory/skill-evolution-log.md"


def extract_error_patterns() -> List[Dict]:
    """从 error-patterns.md 提取失败模式"""
    if not ERROR_PATTERNS.exists():
        return []
    
    content = ERROR_PATTERNS.read_text()
    patterns = []
    
    # 匹配格式：## [日期] 错误类型
    for match in re.finditer(r'## \[([\d-]+)\] (.+?)\n(.*?)(?=\n## |\Z)', content, re.DOTALL):
        date, error_type, description = match.groups()
        
        # 提取频率：**频率**：重复 X 次
        freq_match = re.search(r'\*\*频率\*\*[：:].{0,10}重复\s*(\d+)\s*次', description)
        frequency = int(freq_match.group(1)) if freq_match else 1
        
        patterns.append({
            "date": date,
            "error_type": error_type.strip(),
            "description": description.strip(),
            "frequency": frequency
        })
    
    return patterns


def find_related_skills(error_pattern: Dict) -> List[str]:
    """根据错误模式找到相关技能"""
    keywords = error_pattern["error_type"].lower().split()
    related = []
    
    for skill_dir in SKILLS_DIR.iterdir():
        if not skill_dir.is_dir():
            continue
        
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        
        content = skill_md.read_text().lower()
        
        # 简单关键词匹配
        if any(kw in content for kw in keywords):
            related.append(skill_dir.name)
    
    return related


def generate_skill_update(error_pattern: Dict, skill_name: str) -> Dict:
    """生成技能更新建议"""
    return {
        "skill": skill_name,
        "trigger": error_pattern["error_type"],
        "update_type": "add_anti_pattern" if error_pattern["frequency"] > 2 else "add_note",
        "suggestion": {
            "section": "## 反模式（Anti-Patterns）",
            "content": f"""
### ❌ {error_pattern['error_type']}

**失败场景**：
{error_pattern['description'][:200]}...

**正确做法**：
[待补充：基于失败轨迹的正向策略]

**触发条件**：
- 当遇到 [关键词] 时
- 避免 [错误动作]

**来源**：失败驱动学习（{error_pattern['date']}）
"""
        }
    }


def log_evolution(skill_name: str, update: Dict):
    """记录技能进化历史"""
    log_entry = f"""
## [{datetime.now().strftime('%Y-%m-%d %H:%M')}] {skill_name}

**触发原因**：{update['trigger']}
**更新类型**：{update['update_type']}
**建议内容**：
{update['suggestion']['content'][:200]}...

---
"""
    
    with open(EVOLUTION_LOG, "a") as f:
        f.write(log_entry)


def main():
    """主流程：失败 → 技能进化"""
    print("🔍 扫描失败模式...")
    patterns = extract_error_patterns()
    
    if not patterns:
        print("✅ 没有发现失败模式")
        return
    
    print(f"📊 发现 {len(patterns)} 个失败模式")
    
    updates = []
    for pattern in patterns:
        # 只处理高频失败（频率 > 2）
        if pattern["frequency"] <= 2:
            continue
        
        print(f"\n🔍 分析失败模式: {pattern['error_type']}")
        related_skills = find_related_skills(pattern)
        
        if not related_skills:
            print(f"   ⚠️  未找到相关技能")
            continue
        
        print(f"   ✅ 找到 {len(related_skills)} 个相关技能")
        
        for skill in related_skills[:3]:  # 最多更新3个技能
            update = generate_skill_update(pattern, skill)
            updates.append(update)
            log_evolution(skill, update)
            print(f"   📝 生成更新建议: {skill}")
    
    # 输出更新建议
    if updates:
        output = {
            "timestamp": datetime.now().isoformat(),
            "updates": updates
        }
        
        output_file = WORKSPACE / "memory/skill-evolution-suggestions.json"
        with open(output_file, "w") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ 生成 {len(updates)} 个技能更新建议")
        print(f"📄 详见: {output_file}")
    else:
        print("\n✅ 没有需要更新的技能")


if __name__ == "__main__":
    main()
