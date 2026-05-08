#!/usr/bin/env python3
"""
技能改进审计工具
基于 Claude Desktop Skill 实战指南的 6 个模式评估技能质量
"""
import os
import re
import json
from pathlib import Path
from typing import Dict, List, Tuple

class SkillAuditor:
    def __init__(self, skill_root: str = "/root/.openclaw/skills"):
        self.skill_root = Path(skill_root)
        self.issues = []
        
    def audit_skill(self, skill_path: Path) -> Dict:
        """审计单个技能"""
        content = skill_path.read_text(encoding='utf-8')
        lines = content.split('\n')
        
        result = {
            'path': str(skill_path),
            'name': skill_path.parent.name,
            'line_count': len(lines),
            'issues': [],
            'score': 100  # 满分100
        }
        
        # 1. Description 检查
        desc_match = re.search(r'description:\s*[|>]?\s*(.+?)(?:\n\w+:|$)', content, re.DOTALL)
        if desc_match:
            desc = desc_match.group(1).strip()
            desc_len = len(desc)
            
            if desc_len < 50:
                result['issues'].append(f"Description 过短 ({desc_len} 字符，建议 >100)")
                result['score'] -= 20
            
            # 检查是否包含触发关键词
            trigger_keywords = ['触发', '场景', '使用', 'when', 'use', '关键词']
            if not any(kw in desc for kw in trigger_keywords):
                result['issues'].append("Description 缺少触发场景说明")
                result['score'] -= 15
        else:
            result['issues'].append("缺少 description 字段")
            result['score'] -= 30
        
        # 2. 输出格式检查
        if 'Output Format' not in content and '输出格式' not in content and '返回格式' not in content:
            result['issues'].append("缺少明确的输出格式说明")
            result['score'] -= 15
        
        # 3. Out of Scope 检查
        if 'Out of Scope' not in content and '不做什么' not in content and '不支持' not in content:
            result['issues'].append("缺少 Out of Scope 说明")
            result['score'] -= 15
        
        # 4. 长度检查
        if len(lines) > 500:
            result['issues'].append(f"文件过长 ({len(lines)} 行，建议 <500 行)")
            result['score'] -= 10
        
        # 5. 祈使句检查（简单启发式）
        imperative_count = len(re.findall(r'^(##\s+)?[A-Z\u4e00-\u9fa5].*[。！]$', content, re.MULTILINE))
        question_count = len(re.findall(r'\?|？', content))
        if question_count > imperative_count:
            result['issues'].append("使用问句过多，建议改用祈使句")
            result['score'] -= 10
        
        # 6. "先读"步骤检查
        if '先读' not in content and 'Read first' not in content and 'Before' not in content:
            result['issues'].append("缺少'先读'步骤指导")
            result['score'] -= 10
        
        return result
    
    def audit_all(self) -> List[Dict]:
        """审计所有技能"""
        results = []
        skill_files = list(self.skill_root.rglob("SKILL.md"))
        
        for skill_file in skill_files:
            try:
                result = self.audit_skill(skill_file)
                results.append(result)
            except Exception as e:
                print(f"审计失败: {skill_file} - {e}")
        
        return results
    
    def generate_report(self, results: List[Dict]) -> str:
        """生成改进报告"""
        # 按分数排序
        results.sort(key=lambda x: x['score'])
        
        report = ["# 技能改进审计报告\n"]
        report.append(f"总计: {len(results)} 个技能\n")
        
        # 统计
        avg_score = sum(r['score'] for r in results) / len(results)
        critical = [r for r in results if r['score'] < 50]
        needs_improvement = [r for r in results if 50 <= r['score'] < 80]
        good = [r for r in results if r['score'] >= 80]
        
        report.append(f"## 总体评分: {avg_score:.1f}/100\n")
        report.append(f"- 🔴 严重问题 (<50分): {len(critical)} 个")
        report.append(f"- 🟡 需要改进 (50-80分): {len(needs_improvement)} 个")
        report.append(f"- 🟢 良好 (≥80分): {len(good)} 个\n")
        
        # 高频问题统计
        issue_counter = {}
        for r in results:
            for issue in r['issues']:
                issue_counter[issue] = issue_counter.get(issue, 0) + 1
        
        report.append("## 高频问题 TOP 5\n")
        for issue, count in sorted(issue_counter.items(), key=lambda x: -x[1])[:5]:
            report.append(f"- {issue}: {count} 个技能")
        
        report.append("\n## 优先改进列表 (分数 <80)\n")
        for r in results:
            if r['score'] < 80:
                report.append(f"\n### {r['name']} (分数: {r['score']})")
                for issue in r['issues']:
                    report.append(f"  - {issue}")
        
        return '\n'.join(report)

if __name__ == '__main__':
    auditor = SkillAuditor()
    print("开始审计技能...")
    results = auditor.audit_all()
    
    report = auditor.generate_report(results)
    
    # 保存报告
    report_path = Path("/root/.openclaw/workspace-general-agent/memory/skill-improvement-audit.md")
    report_path.write_text(report, encoding='utf-8')
    
    print(f"审计完成，报告已保存到: {report_path}")
    print(f"\n总计: {len(results)} 个技能")
    print(f"平均分: {sum(r['score'] for r in results) / len(results):.1f}/100")
