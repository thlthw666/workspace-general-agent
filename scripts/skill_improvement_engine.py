#!/usr/bin/env python3
"""
技能改进引擎
基于 Claude Desktop Skill 实战指南自动改进技能
"""
import os
import re
import yaml
from pathlib import Path
from typing import Dict, List, Optional

class SkillImprover:
    def __init__(self, skill_root: str = "/root/.openclaw/skills"):
        self.skill_root = Path(skill_root)
        
    def parse_frontmatter(self, content: str) -> tuple[Optional[Dict], str]:
        """解析 YAML frontmatter"""
        if not content.startswith('---'):
            return None, content
        
        parts = content.split('---', 2)
        if len(parts) < 3:
            return None, content
        
        try:
            frontmatter = yaml.safe_load(parts[1])
            body = parts[2]
            return frontmatter, body
        except:
            return None, content
    
    def improve_description(self, desc: str, skill_name: str) -> str:
        """改进 Description"""
        if len(desc) >= 100:
            return desc
        
        # 基于技能名称生成触发场景提示
        trigger_hints = {
            'feishu': '触发场景：用户提到"飞书"、"文档"、"多维表格"、"日历"等关键词时',
            'stock': '触发场景：用户询问股票分析、市场数据、技术指标时',
            'ljg': '触发场景：用户需要特定视角分析、深度思考时',
            'skill': '触发场景：用户需要管理、创建、搜索技能时',
            'memory': '触发场景：用户需要记忆管理、优化、搜索时',
            'browser': '触发场景：需要浏览器自动化、网页抓取时',
        }
        
        hint = next((v for k, v in trigger_hints.items() if k in skill_name.lower()), 
                   '触发场景：用户明确请求此功能时')
        
        return f"{desc}\n\n{hint}\n\n关键词：{skill_name.replace('-', '、')}"
    
    def add_output_format(self, body: str, skill_name: str) -> str:
        """添加输出格式说明"""
        if 'Output Format' in body or '输出格式' in body or '返回格式' in body:
            return body
        
        # 在第一个 ## 之前插入
        lines = body.split('\n')
        insert_pos = 0
        for i, line in enumerate(lines):
            if line.startswith('## '):
                insert_pos = i
                break
        
        output_format = """
## 输出格式

返回结构化结果，包含：
- 执行状态（成功/失败）
- 关键数据（根据具体功能而定）
- 错误信息（如有）
- 下一步建议（可选）

"""
        lines.insert(insert_pos, output_format)
        return '\n'.join(lines)
    
    def add_out_of_scope(self, body: str) -> str:
        """添加 Out of Scope 说明"""
        if 'Out of Scope' in body or '不做什么' in body or '不支持' in body:
            return body
        
        # 在文件末尾添加
        out_of_scope = """
## Out of Scope（不做什么）

本技能**不处理**以下场景：
- 超出核心功能范围的请求
- 需要其他专门技能处理的任务
- 不符合安全/权限要求的操作

遇到以上情况，应路由到其他技能或明确告知用户。

"""
        return body.rstrip() + '\n\n' + out_of_scope
    
    def add_read_first(self, body: str) -> str:
        """添加'先读'步骤"""
        if '先读' in body or 'Read first' in body or 'Before' in body:
            return body
        
        # 在第一个 ## 之后插入
        lines = body.split('\n')
        insert_pos = 0
        for i, line in enumerate(lines):
            if line.startswith('## ') and i > 0:
                insert_pos = i + 1
                break
        
        read_first = """
### 执行前准备

在执行核心功能前，先读取必要的上下文：
1. 检查相关配置文件
2. 读取用户偏好设置
3. 确认依赖项可用性

"""
        if insert_pos > 0:
            lines.insert(insert_pos, read_first)
        return '\n'.join(lines)
    
    def convert_to_imperative(self, body: str) -> str:
        """将问句转换为祈使句（简单替换）"""
        replacements = {
            '能帮我': '请',
            '可以帮': '请',
            '能否': '请',
            '是否可以': '请',
            '？': '。',
            '?': '.',
        }
        
        for old, new in replacements.items():
            body = body.replace(old, new)
        
        return body
    
    def improve_skill(self, skill_path: Path, dry_run: bool = False) -> Dict:
        """改进单个技能"""
        content = skill_path.read_text(encoding='utf-8')
        original_content = content
        
        frontmatter, body = self.parse_frontmatter(content)
        
        changes = []
        
        # 1. 改进 Description
        if frontmatter and 'description' in frontmatter:
            old_desc = frontmatter['description']
            new_desc = self.improve_description(old_desc, skill_path.parent.name)
            if new_desc != old_desc:
                frontmatter['description'] = new_desc
                changes.append('扩充 Description')
        
        # 2. 添加输出格式
        new_body = self.add_output_format(body, skill_path.parent.name)
        if new_body != body:
            changes.append('添加输出格式')
            body = new_body
        
        # 3. 添加 Out of Scope
        new_body = self.add_out_of_scope(body)
        if new_body != body:
            changes.append('添加 Out of Scope')
            body = new_body
        
        # 4. 添加'先读'步骤
        new_body = self.add_read_first(body)
        if new_body != body:
            changes.append('添加先读步骤')
            body = new_body
        
        # 5. 转换为祈使句
        new_body = self.convert_to_imperative(body)
        if new_body != body:
            changes.append('转换为祈使句')
            body = new_body
        
        # 重新组装
        if frontmatter:
            new_content = '---\n' + yaml.dump(frontmatter, allow_unicode=True) + '---\n' + body
        else:
            new_content = body
        
        # 写入文件
        if not dry_run and changes:
            skill_path.write_text(new_content, encoding='utf-8')
        
        return {
            'path': str(skill_path),
            'name': skill_path.parent.name,
            'changes': changes,
            'changed': len(changes) > 0
        }
    
    def improve_batch(self, skill_paths: List[Path], dry_run: bool = False) -> List[Dict]:
        """批量改进技能"""
        results = []
        for skill_path in skill_paths:
            try:
                result = self.improve_skill(skill_path, dry_run)
                results.append(result)
                if result['changed']:
                    print(f"✓ {result['name']}: {', '.join(result['changes'])}")
            except Exception as e:
                print(f"✗ {skill_path.parent.name}: {e}")
        
        return results

if __name__ == '__main__':
    import sys
    
    improver = SkillImprover()
    
    # 获取所有需要改进的技能（分数 <80）
    audit_report = Path("/root/.openclaw/workspace-general-agent/memory/skill-improvement-audit.md")
    if not audit_report.exists():
        print("请先运行 skill_improvement_audit.py")
        sys.exit(1)
    
    # 解析报告，提取需要改进的技能
    report_content = audit_report.read_text()
    skill_names = re.findall(r'^### (.+?) \(分数: (\d+)\)', report_content, re.MULTILINE)
    
    # 只改进分数 <80 的技能
    to_improve = [name for name, score in skill_names if int(score) < 80]
    
    print(f"准备改进 {len(to_improve)} 个技能...")
    
    # 分批处理（每批 20 个）
    batch_size = 20
    for i in range(0, len(to_improve), batch_size):
        batch = to_improve[i:i+batch_size]
        print(f"\n=== 批次 {i//batch_size + 1}/{(len(to_improve)-1)//batch_size + 1} ===")
        
        skill_paths = []
        for name in batch:
            skill_path = Path(f"/root/.openclaw/skills/{name}/SKILL.md")
            if skill_path.exists():
                skill_paths.append(skill_path)
        
        results = improver.improve_batch(skill_paths, dry_run='--dry-run' in sys.argv)
        
        changed_count = sum(1 for r in results if r['changed'])
        print(f"\n批次完成: {changed_count}/{len(results)} 个技能已改进")
    
    print(f"\n总计: {len(to_improve)} 个技能已处理")
