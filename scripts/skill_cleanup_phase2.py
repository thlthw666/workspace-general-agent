#!/usr/bin/env python3
"""
技能清理 - 阶段2: 重复技能去重
规则:
1. 保留 /root/.openclaw/skills/ 下的主版本
2. 删除 workspace-* 下的副本
3. 保留 shared-memory 和 vendor 下的技能(系统级/第三方)
"""

import os
import sys
from pathlib import Path
from collections import defaultdict

BASE = Path("/root/.openclaw")
MAIN_SKILLS = BASE / "skills"

def find_all_skills():
    """扫描所有技能目录"""
    skills = defaultdict(list)
    
    # 扫描主技能目录
    if MAIN_SKILLS.exists():
        for skill_dir in MAIN_SKILLS.iterdir():
            if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
                skills[skill_dir.name].append(skill_dir)
    
    # 扫描各workspace
    for workspace in BASE.glob("workspace-*"):
        workspace_skills = workspace / "skills"
        if workspace_skills.exists():
            for skill_dir in workspace_skills.iterdir():
                if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
                    skills[skill_dir.name].append(skill_dir)
    
    return skills

def main():
    dry_run = "--dry-run" in sys.argv
    
    print("=== 阶段2: 重复技能去重 ===\n")
    
    skills = find_all_skills()
    
    # 找出重复技能
    duplicates = {name: paths for name, paths in skills.items() if len(paths) > 1}
    
    if not duplicates:
        print("✅ 没有发现重复技能")
        return 0
    
    print(f"📊 发现 {len(duplicates)} 组重复技能\n")
    
    to_delete = []
    
    for skill_name, paths in sorted(duplicates.items()):
        # 检查是否有主版本
        main_version = None
        workspace_versions = []
        
        for path in paths:
            if path.parent == MAIN_SKILLS:
                main_version = path
            elif "workspace-" in str(path):
                workspace_versions.append(path)
        
        if main_version and workspace_versions:
            print(f"🔄 {skill_name}:")
            print(f"   保留: {main_version}")
            for wv in workspace_versions:
                print(f"   删除: {wv}")
                to_delete.append(wv)
            print()
    
    if not to_delete:
        print("✅ 没有需要删除的重复技能")
        return 0
    
    print(f"\n📊 统计:")
    print(f"   重复组数: {len(duplicates)}")
    print(f"   待删除: {len(to_delete)} 个副本")
    
    if dry_run:
        print("\n⚠️  DRY RUN 模式，未实际删除")
        return 0
    
    # 执行删除
    print("\n🗑️  开始删除...")
    deleted = 0
    for path in to_delete:
        try:
            import shutil
            shutil.rmtree(path)
            deleted += 1
            print(f"   ✓ {path}")
        except Exception as e:
            print(f"   ✗ {path}: {e}")
    
    print(f"\n✅ 删除完成: {deleted}/{len(to_delete)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
