#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
从 .learnings 中提取高价值条目，写入 skill-evolution-manager 的 evolution.json，
并执行 smart_stitch 对应技能文档。无变化时输出 NO_CHANGE。
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

WORKSPACE = Path("/root/.openclaw/workspace-general-agent")
LEARNINGS_DIR = WORKSPACE / ".learnings"
SKILLS_ROOT = Path("/root/.openclaw/skills")
SEM_SCRIPTS = Path("/root/.openclaw/skills/skill-evolution-manager/scripts")
MERGE = SEM_SCRIPTS / "merge_evolution.py"
STITCH = SEM_SCRIPTS / "smart_stitch.py"
ALIGN_ALL = SEM_SCRIPTS / "align_all.py"


@dataclass
class Entry:
    source_file: str
    entry_id: str
    title: str
    status: str
    priority: str
    recurrence: int
    summary: str
    suggested: str
    tags: str
    related: str
    raw: str


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def split_entries(text: str) -> List[str]:
    chunks = re.split(r"(?m)^## \[", text)
    out = []
    for c in chunks[1:]:
        out.append("## [" + c.strip())
    return out


def section(block: str, name: str) -> str:
    m = re.search(rf"(?ms)^###\s+{re.escape(name)}\s*\n(.*?)(?=^###\s+|\Z)", block)
    return m.group(1).strip() if m else ""


def first_nonempty_line(text: str) -> str:
    for line in text.splitlines():
        s = line.strip().lstrip("- ")
        if s:
            return s
    return ""


def parse_entry(block: str, source_file: str) -> Optional[Entry]:
    id_match = re.search(r"^##\s+\[([^\]]+)\]\s*(.*)$", block, re.M)
    if not id_match:
        return None

    entry_id = id_match.group(1).strip()
    title = id_match.group(2).strip()

    status = (re.search(r"\*\*Status\*\*:\s*([^\n]+)", block) or [None, "pending"])[1].strip().lower()
    priority = (re.search(r"\*\*Priority\*\*:\s*([^\n]+)", block) or [None, "medium"])[1].strip().lower()

    rec_match = re.search(r"Recurrence-Count:\s*(\d+)", block, re.I)
    recurrence = int(rec_match.group(1)) if rec_match else 1

    summary = first_nonempty_line(section(block, "Summary"))
    suggested = first_nonempty_line(section(block, "Suggested Action") or section(block, "Suggested Fix") or section(block, "Requested Capability"))

    metadata = section(block, "Metadata")
    tags = ""
    related = ""
    if metadata:
        t = re.search(r"Tags:\s*([^\n]+)", metadata, re.I)
        if t:
            tags = t.group(1).strip()
        r = re.search(r"Related Files:\s*([^\n]+)", metadata, re.I)
        if r:
            related = r.group(1).strip()

    if not summary:
        summary = first_nonempty_line(block)

    return Entry(
        source_file=source_file,
        entry_id=entry_id,
        title=title,
        status=status,
        priority=priority,
        recurrence=recurrence,
        summary=summary,
        suggested=suggested,
        tags=tags,
        related=related,
        raw=block,
    )


def is_high_value(e: Entry) -> bool:
    if e.priority in {"critical", "high"}:
        return True
    if e.recurrence >= 3:
        return True
    # resolved 且有明确建议，也作为可沉淀条目
    if e.status == "resolved" and (e.summary or e.suggested):
        return True
    return False


def target_skill(e: Entry) -> Optional[str]:
    # 1) tags: skill:xxx
    m = re.search(r"skill:([a-z0-9\-]+)", e.tags, re.I)
    if m:
        return m.group(1).lower()

    # 2) related files 含 skills/<slug>/
    m = re.search(r"skills/([a-z0-9\-]+)/", e.related, re.I)
    if m:
        return m.group(1).lower()

    # 3) 标题里显式提到 openclaw-admin
    if "openclaw-admin" in (e.title + " " + e.summary).lower():
        return "openclaw-admin"

    return None


def classify(e: Entry) -> str:
    sf = e.source_file.lower()
    content = (e.title + " " + e.summary + " " + e.suggested).lower()
    if "error" in sf or "err-" in e.entry_id.lower() or "报错" in content or "失败" in content:
        return "fixes"
    if "feature" in sf or "feat-" in e.entry_id.lower() or "需求" in content:
        return "contexts"
    return "preferences"


def load_entries() -> List[Entry]:
    entries: List[Entry] = []
    for name in ["LEARNINGS.md", "ERRORS.md", "FEATURE_REQUESTS.md"]:
        p = LEARNINGS_DIR / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        for block in split_entries(text):
            e = parse_entry(block, name)
            if e:
                entries.append(e)
    return entries


def skill_md_hashes() -> Dict[str, str]:
    hashes: Dict[str, str] = {}
    if not SKILLS_ROOT.exists():
        return hashes
    for d in SKILLS_ROOT.iterdir():
        if not d.is_dir():
            continue
        md = d / "SKILL.md"
        if md.exists():
            hashes[d.name] = sha256_text(md.read_text(encoding="utf-8"))
    return hashes


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def main() -> int:
    if not LEARNINGS_DIR.exists():
        print("NO_CHANGE")
        print("reason=.learnings_missing")
        return 0

    before = skill_md_hashes()

    entries = [e for e in load_entries() if is_high_value(e)]

    payloads: Dict[str, Dict[str, List[str]]] = {}
    for e in entries:
        skill = target_skill(e)
        if not skill:
            continue
        skill_dir = SKILLS_ROOT / skill
        if not skill_dir.exists():
            continue

        bucket = payloads.setdefault(skill, {"preferences": [], "fixes": [], "contexts": []})
        line = f"[{e.entry_id}] {e.summary}".strip()
        if e.suggested:
            line = f"{line}；建议：{e.suggested}"

        k = classify(e)
        if line and line not in bucket[k]:
            bucket[k].append(line)

    touched = []
    promoted_entries = 0

    for skill, data in payloads.items():
        cleaned = {k: v for k, v in data.items() if v}
        if not cleaned:
            continue

        skill_dir = SKILLS_ROOT / skill
        merged = run_py(MERGE, str(skill_dir), json.dumps(cleaned, ensure_ascii=False))
        if merged.returncode != 0:
            continue

        stitched = run_py(STITCH, str(skill_dir))
        if stitched.returncode == 0:
            touched.append(skill)
            promoted_entries += sum(len(v) for v in cleaned.values())

    # 对齐所有已存在 evolution.json 的技能（防止升级后丢缝合）
    run_py(ALIGN_ALL, str(SKILLS_ROOT))

    after = skill_md_hashes()
    changed = [s for s, h in after.items() if before.get(s) != h]

    if not changed:
        print("NO_CHANGE")
        print(f"promoted_entries={promoted_entries}")
        print("touched_skills=" + (",".join(sorted(touched)) if touched else ""))
        return 0

    print("CHANGED")
    print("changed_skills=" + ",".join(sorted(changed)))
    print(f"promoted_entries={promoted_entries}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
