#!/usr/bin/env python3
"""
OpenClaw 技能质量评估器
整合 Skill Eval Action 的评估逻辑 + 我们的静态分析
生成综合评分（静态分析 40% + 动态评估 60%）
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional

import yaml


class SkillQualityEvaluator:
    def __init__(self, skill_root: str = "/root/.openclaw/skills"):
        self.skill_root = Path(skill_root)
        self.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")
        
    # ========== 静态分析（来自我们的审计工具）==========
    
    def static_analysis(self, skill_path: Path) -> Dict:
        """静态分析技能质量（40%权重）"""
        content = skill_path.read_text(encoding='utf-8')
        lines = content.split('\n')
        
        score = 100
        issues = []
        
        # 1. Description 检查（20分）
        desc_match = re.search(r'description:\s*[|>]?\s*(.+?)(?:\n\w+:|$)', content, re.DOTALL)
        if desc_match:
            desc = desc_match.group(1).strip()
            desc_len = len(desc)
            
            if desc_len < 50:
                issues.append(f"Description 过短 ({desc_len} 字符，建议 >100)")
                score -= 10
            elif desc_len < 100:
                score -= 5
            
            # 检查是否包含触发场景
            trigger_keywords = ['触发', '场景', '使用', 'when', 'use', '关键词']
            if not any(kw in desc for kw in trigger_keywords):
                issues.append("Description 缺少触发场景说明")
                score -= 10
        else:
            issues.append("缺少 description 字段")
            score -= 20
        
        # 2. 输出格式检查（15分）
        if 'Output Format' not in content and '输出格式' not in content and '返回格式' not in content:
            issues.append("缺少明确的输出格式说明")
            score -= 15
        
        # 3. Out of Scope 检查（15分）
        if 'Out of Scope' not in content and '不做什么' not in content and '不支持' not in content:
            issues.append("缺少 Out of Scope 说明")
            score -= 15
        
        # 4. 长度检查（10分）
        if len(lines) > 500:
            issues.append(f"文件过长 ({len(lines)} 行，建议 <500 行)")
            score -= 10
        
        # 5. 祈使句检查（10分）
        imperative_count = len(re.findall(r'^(##\s+)?[A-Z\u4e00-\u9fa5].*[。！]$', content, re.MULTILINE))
        question_count = len(re.findall(r'\?|？', content))
        if question_count > imperative_count:
            issues.append("使用问句过多，建议改用祈使句")
            score -= 10
        
        # 6. "先读"步骤检查（10分）
        if '先读' not in content and 'Read first' not in content and 'Before' not in content:
            issues.append("缺少'先读'步骤指导")
            score -= 10
        
        # 7. 示例检查（10分）
        if '示例' not in content and 'Example' not in content and '```' not in content:
            issues.append("缺少示例代码或用法说明")
            score -= 10
        
        # 8. 元数据完整性（10分）
        required_fields = ['name', 'description']
        for field in required_fields:
            if f'{field}:' not in content:
                issues.append(f"缺少必需字段: {field}")
                score -= 5
        
        return {
            'score': max(0, score),
            'issues': issues,
            'line_count': len(lines),
            'desc_length': len(desc) if desc_match else 0
        }
    
    # ========== 动态评估（来自 Skill Eval Action）==========
    
    def discover_evals(self, skill_path: Path) -> List[Dict]:
        """发现技能的评估用例"""
        evals_dir = skill_path / "evals"
        if not evals_dir.is_dir():
            return []
        
        yaml_files = sorted(
            list(evals_dir.glob("*.yaml")) + list(evals_dir.glob("*.yml")),
            key=lambda p: p.name,
        )
        
        cases = []
        for yaml_file in yaml_files:
            try:
                case = yaml.safe_load(yaml_file.read_text())
                case.setdefault("name", yaml_file.stem)
                case.setdefault("expect_skill", True)
                case.setdefault("timeout", 120)
                case["_source"] = str(yaml_file)
                cases.append(case)
            except Exception as e:
                print(f"警告: 无法解析 {yaml_file}: {e}")
        
        return cases
    
    def execute_eval_case(self, case: Dict, skill_content: str) -> Dict:
        """执行单个评估用例（简化版，不调用 Claude API）"""
        # 简化版：只检查用例格式是否正确
        required_fields = ['name', 'prompt', 'criteria']
        missing = [f for f in required_fields if f not in case]
        
        if missing:
            return {
                'name': case.get('name', 'unknown'),
                'status': 'invalid',
                'error': f"缺少必需字段: {', '.join(missing)}"
            }
        
        return {
            'name': case['name'],
            'status': 'valid',
            'criteria_count': len(case.get('criteria', []))
        }
    
    def dynamic_evaluation(self, skill_path: Path) -> Dict:
        """动态评估技能质量（60%权重）"""
        skill_md = skill_path / "SKILL.md"
        if not skill_md.exists():
            return {'score': 0, 'reason': 'SKILL.md 不存在'}
        
        skill_content = skill_md.read_text()
        cases = self.discover_evals(skill_path.parent)
        
        if not cases:
            # 没有评估用例，给基础分
            return {
                'score': 50,
                'reason': '缺少评估用例（evals/*.yaml）',
                'cases_count': 0
            }
        
        # 执行评估用例
        results = []
        for case in cases:
            result = self.execute_eval_case(case, skill_content)
            results.append(result)
        
        # 计算分数
        valid_count = sum(1 for r in results if r['status'] == 'valid')
        total_count = len(results)
        
        score = (valid_count / total_count * 100) if total_count > 0 else 0
        
        return {
            'score': score,
            'cases_count': total_count,
            'valid_count': valid_count,
            'results': results
        }
    
    # ========== 综合评分 ==========
    
    def evaluate_skill(self, skill_name: str) -> Dict:
        """综合评估单个技能"""
        skill_path = self.skill_root / skill_name / "SKILL.md"
        
        if not skill_path.exists():
            return {
                'name': skill_name,
                'score': 0,
                'grade': 'F',
                'error': 'SKILL.md 不存在'
            }
        
        # 静态分析（40%）
        static = self.static_analysis(skill_path)
        static_score = static['score'] * 0.4
        
        # 动态评估（60%）
        dynamic = self.dynamic_evaluation(skill_path.parent)
        dynamic_score = dynamic['score'] * 0.6
        
        # 综合分数
        total_score = static_score + dynamic_score
        
        # 评级
        if total_score >= 90:
            grade = 'A'
        elif total_score >= 80:
            grade = 'B'
        elif total_score >= 70:
            grade = 'C'
        elif total_score >= 60:
            grade = 'D'
        else:
            grade = 'F'
        
        return {
            'name': skill_name,
            'score': round(total_score, 1),
            'grade': grade,
            'static': static,
            'dynamic': dynamic,
            'breakdown': {
                'static_score': round(static_score, 1),
                'dynamic_score': round(dynamic_score, 1)
            }
        }
    
    def evaluate_all(self, output_path: Optional[Path] = None) -> Dict:
        """评估所有技能"""
        skill_dirs = [d for d in self.skill_root.iterdir() if d.is_dir() and (d / "SKILL.md").exists()]
        
        results = []
        for skill_dir in skill_dirs:
            result = self.evaluate_skill(skill_dir.name)
            results.append(result)
            print(f"✓ {result['name']}: {result['score']}/100 ({result['grade']})")
        
        # 统计
        avg_score = sum(r['score'] for r in results) / len(results) if results else 0
        grade_counts = {}
        for r in results:
            grade_counts[r['grade']] = grade_counts.get(r['grade'], 0) + 1
        
        report = {
            'total_skills': len(results),
            'average_score': round(avg_score, 1),
            'grade_distribution': grade_counts,
            'results': sorted(results, key=lambda x: x['score'])
        }
        
        # 保存报告
        if output_path:
            output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False))
        
        return report


def main():
    evaluator = SkillQualityEvaluator()
    
    if len(sys.argv) > 1:
        # 评估单个技能
        skill_name = sys.argv[1]
        result = evaluator.evaluate_skill(skill_name)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        # 评估所有技能
        output_path = Path("/root/.openclaw/workspace-general-agent/memory/skill-quality-report.json")
        report = evaluator.evaluate_all(output_path)
        
        print(f"\n{'='*70}")
        print(f"技能质量评估报告")
        print(f"{'='*70}")
        print(f"总计: {report['total_skills']} 个技能")
        print(f"平均分: {report['average_score']}/100")
        print(f"\n评级分布:")
        for grade in ['A', 'B', 'C', 'D', 'F']:
            count = report['grade_distribution'].get(grade, 0)
            print(f"  {grade}: {count} 个")
        print(f"\n报告已保存到: {output_path}")


if __name__ == '__main__':
    main()
