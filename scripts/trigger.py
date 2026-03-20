#!/usr/bin/env python3
"""Heartbeat minimal trigger with safe, non-blocking behavior."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import subprocess


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def detect_memory_status(workspace: Path) -> tuple[str, bool]:
    memory_dir = workspace / "memory"
    if not memory_dir.exists():
        return "memory=missing", False

    today_name = f"{datetime.now().date().isoformat()}.md"
    today_file = memory_dir / today_name
    if today_file.exists():
        return f"memory=today:{today_name}", True

    if any(memory_dir.glob("2026-*.md")):
        return "memory=2026-present", True

    return "memory=none", False


def run_main_session_watchdog(workspace: Path) -> str:
    script = workspace / "scripts" / "main_session_watchdog.py"
    if not script.exists():
        return "watchdog=missing"

    try:
        proc = subprocess.run(
            [
                "python3",
                str(script),
                "--threshold-minutes",
                "12",
                "--scan-hours",
                "36",
                "--max-log-files",
                "3",
            ],
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except Exception as exc:  # pragma: no cover
        return f"watchdog=error:{exc.__class__.__name__}"

    out = (proc.stdout or "").strip()
    if out.startswith("watchdog="):
        return out
    if proc.returncode != 0:
        return f"watchdog=error:rc{proc.returncode}"
    return "watchdog=ok"


def main() -> int:
    workspace = Path(__file__).resolve().parent.parent
    logs_dir = workspace / "logs"
    trigger_log = logs_dir / "trigger.log"

    status = "ok"
    memory_status = "memory=unknown"
    should_print_status = False
    watchdog_status = "watchdog=unknown"

    try:
        memory_status, should_print_status = detect_memory_status(workspace)
    except Exception as exc:  # pragma: no cover
        status = f"safe_error:{exc.__class__.__name__}"
        memory_status = "memory=check-failed"

    try:
        watchdog_status = run_main_session_watchdog(workspace)
    except Exception as exc:  # pragma: no cover
        watchdog_status = f"watchdog=error:{exc.__class__.__name__}"

    try:
        logs_dir.mkdir(parents=True, exist_ok=True)
        with trigger_log.open("a", encoding="utf-8") as f:
            f.write(f"{now_iso()} status={status} {memory_status} {watchdog_status}\n")
    except Exception:
        pass

    if should_print_status:
        print(f"trigger {memory_status} {watchdog_status}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
