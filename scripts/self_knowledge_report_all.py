#!/usr/bin/env python3
"""统一自知审计：遍历 6 个代理 workspace，生成合并报告。"""

import os
import json
import subprocess
import datetime

AGENTS = [
    "general-agent",
    "writer-agent",
    "cognitive-agent",
    "stock-analyst-agent",
    "trend-agent",
    "tech-explorer-agent",
]

BASE = "/root/.openclaw"


def agent_report(agent_id: str) -> dict:
    ws = os.path.join(BASE, f"workspace-{agent_id}")

    # 定位
    pos_file = os.path.join(ws, "POSITIONING.md")
    try:
        positioning = open(pos_file).read().strip().split("\n")[0][:80]
    except Exception:
        positioning = agent_id

    # 脚本数
    scripts_dir = os.path.join(ws, "scripts")
    try:
        scripts_count = len([f for f in os.listdir(scripts_dir) if not f.startswith(".")])
    except Exception:
        scripts_count = 0

    # 任务
    try:
        with open(os.path.join(BASE, "shared-memory/task-graph.json")) as f:
            graph = json.load(f)
            active = [t["title"] for t in graph.get("active_tasks", [])
                      if t.get("owner") in (agent_id, "all")]
    except Exception:
        active = []

    return {
        "agent": agent_id,
        "positioning": positioning,
        "scripts": scripts_count,
        "active_tasks": active,
    }


def main():
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    # 共享指标（只算一次）
    try:
        skills_count = len(os.listdir(os.path.join(BASE, "skills")))
    except Exception:
        skills_count = 0

    try:
        disk_info = subprocess.check_output(["df", "-h", "/"]).decode().split("\n")[1].split()
        disk_usage = disk_info[4]
    except Exception:
        disk_usage = "?"

    reports = [agent_report(a) for a in AGENTS]

    lines = [f"# 🤖 六代理统一自知审计 ({ts})", ""]
    lines.append(f"全局技能: {skills_count} | 磁盘: {disk_usage}")
    lines.append("")

    for r in reports:
        tasks_str = ", ".join(r["active_tasks"][:3]) if r["active_tasks"] else "无"
        lines.append(f"**{r['agent']}** — {r['positioning']}")
        lines.append(f"  脚本 {r['scripts']} | 活跃任务: {tasks_str}")
        lines.append("")

    print("\n".join(lines))


if __name__ == "__main__":
    main()
