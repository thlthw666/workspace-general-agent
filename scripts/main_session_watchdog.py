#!/usr/bin/env python3
"""Detect and self-heal stuck main Feishu session dispatches.

A dispatch is considered stuck when:
1) we can find `dispatching to agent` for `feishu[main][msg:...]`,
2) no matching `dispatch complete` or `reply completed` exists for that msg,
3) elapsed time is greater than threshold,
4) no newer successful main completion exists after that dispatch.

Self-heal action:
- backup `sessions.json`
- remove `agent:general-agent:main` mapping
- write state/log records for auditability
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any


DISPATCH_RE = re.compile(r"feishu\[main\]\[msg:([^\]]+)\]: dispatching to agent")
DISPATCH_DONE_RE = re.compile(r"feishu\[main\]\[msg:([^\]]+)\]: dispatch complete")
REPLY_DONE_RE = re.compile(r"feishu\[main\]\[msg:([^\]]+)\]: reply completed")

SESSION_KEY = "agent:general-agent:main"


def now_local() -> dt.datetime:
    return dt.datetime.now().astimezone()


def parse_time(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        if value.endswith("Z"):
            try:
                return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None


def read_state(state_file: Path) -> dict[str, Any]:
    if not state_file.exists():
        return {}
    try:
        return json.loads(state_file.read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_state(state_file: Path, state: dict[str, Any]) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    temp = state_file.with_suffix(state_file.suffix + ".tmp")
    temp.write_text(json.dumps(state, ensure_ascii=True, indent=2, sort_keys=True), encoding="utf-8")
    temp.replace(state_file)


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=True) + "\n")


def list_log_files(log_dir: Path, max_files: int, scan_hours: int) -> list[Path]:
    cutoff = now_local() - dt.timedelta(hours=scan_hours)
    files = []
    for path in sorted(log_dir.glob("openclaw-*.log"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            mtime = dt.datetime.fromtimestamp(path.stat().st_mtime, tz=now_local().tzinfo)
        except OSError:
            continue
        if mtime >= cutoff:
            files.append(path)
        if len(files) >= max_files:
            break
    return sorted(files)


def parse_logs(log_files: list[Path]) -> tuple[dict[str, dt.datetime], set[str], dt.datetime | None]:
    dispatches: dict[str, dt.datetime] = {}
    completed: set[str] = set()
    last_completion_ts: dt.datetime | None = None

    for path in log_files:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for raw in f:
                try:
                    entry = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                text = entry.get("1")
                if not isinstance(text, str):
                    continue
                ts = parse_time(entry.get("time"))
                if ts is None:
                    continue

                m = DISPATCH_RE.search(text)
                if m:
                    dispatches[m.group(1)] = ts
                    continue

                m = DISPATCH_DONE_RE.search(text)
                if m:
                    completed.add(m.group(1))
                    if last_completion_ts is None or ts > last_completion_ts:
                        last_completion_ts = ts
                    continue

                m = REPLY_DONE_RE.search(text)
                if m:
                    completed.add(m.group(1))
                    if last_completion_ts is None or ts > last_completion_ts:
                        last_completion_ts = ts
                    continue

    return dispatches, completed, last_completion_ts


def extract_session_id(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        sid = value.get("sessionId") or value.get("id")
        if isinstance(sid, str):
            return sid
    return None


def load_sessions_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_sessions_file(path: Path, payload: dict[str, Any]) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True), encoding="utf-8")
    temp.replace(path)


def print_status(quiet: bool, text: str) -> None:
    if not quiet:
        print(text)


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect and heal stuck general-agent main session")
    parser.add_argument("--log-dir", default="/tmp/openclaw")
    parser.add_argument("--sessions-file", default="/root/.openclaw/agents/general-agent/sessions/sessions.json")
    parser.add_argument("--threshold-minutes", type=int, default=12)
    parser.add_argument("--scan-hours", type=int, default=36)
    parser.add_argument("--max-log-files", type=int, default=3)
    parser.add_argument("--state-file", default="/root/.openclaw/workspace-general-agent/logs/main-session-watchdog.state.json")
    parser.add_argument("--watchdog-log", default="/root/.openclaw/workspace-general-agent/logs/main-session-watchdog.log")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    log_dir = Path(args.log_dir)
    sessions_file = Path(args.sessions_file)
    state_file = Path(args.state_file)
    watchdog_log = Path(args.watchdog_log)
    lock_file = state_file.with_suffix(state_file.suffix + ".lock")

    lock_file.parent.mkdir(parents=True, exist_ok=True)
    with lock_file.open("w", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print_status(args.quiet, "watchdog=busy")
            return 0

        state = read_state(state_file)
        run_ts = now_local()

        log_files = list_log_files(log_dir=log_dir, max_files=args.max_log_files, scan_hours=args.scan_hours)
        if not log_files:
            print_status(args.quiet, "watchdog=no_logs")
            return 0

        dispatches, completed, last_completion_ts = parse_logs(log_files)
        candidates = [(msg, ts) for msg, ts in dispatches.items() if msg not in completed]
        if not candidates:
            print_status(args.quiet, "watchdog=healthy no_pending_dispatch")
            return 0

        pending_msg, pending_ts = max(candidates, key=lambda item: item[1])
        age_minutes = int((run_ts - pending_ts).total_seconds() // 60)
        if age_minutes < args.threshold_minutes:
            print_status(args.quiet, f"watchdog=healthy pending_age={age_minutes}m below_threshold")
            return 0

        if last_completion_ts is not None and last_completion_ts > pending_ts:
            print_status(args.quiet, "watchdog=healthy recovered_after_pending_dispatch")
            return 0

        if state.get("last_healed_msg") == pending_msg:
            print_status(args.quiet, f"watchdog=healthy already_healed_msg={pending_msg}")
            return 0

        if not sessions_file.exists():
            print_status(args.quiet, "watchdog=error sessions_file_missing")
            return 1

        sessions_payload = load_sessions_file(sessions_file)
        current_main = sessions_payload.get(SESSION_KEY)
        current_session_id = extract_session_id(current_main)

        event: dict[str, Any] = {
            "time": run_ts.isoformat(timespec="seconds"),
            "action": "detect_and_heal",
            "pendingMsgId": pending_msg,
            "pendingDispatchedAt": pending_ts.isoformat(timespec="seconds"),
            "pendingAgeMinutes": age_minutes,
            "lastCompletionAt": last_completion_ts.isoformat(timespec="seconds") if last_completion_ts else None,
            "sessionsFile": str(sessions_file),
            "mainSessionId": current_session_id,
            "dryRun": bool(args.dry_run),
        }

        if SESSION_KEY not in sessions_payload:
            event["result"] = "mapping_missing"
            append_jsonl(watchdog_log, event)
            state.update(
                {
                    "last_detected_stuck_msg": pending_msg,
                    "last_detected_stuck_at": run_ts.isoformat(timespec="seconds"),
                }
            )
            write_state(state_file, state)
            print_status(args.quiet, "watchdog=detected mapping_missing")
            return 0

        backup_name = f"sessions.json.watchdog.bak.{run_ts.strftime('%Y%m%d-%H%M%S')}"
        backup_path = sessions_file.parent / backup_name

        if args.dry_run:
            event["result"] = "would_heal"
            event["backupPath"] = str(backup_path)
            append_jsonl(watchdog_log, event)
            print_status(args.quiet, f"watchdog=would_heal msg={pending_msg} age={age_minutes}m")
            return 0

        shutil.copy2(sessions_file, backup_path)
        sessions_payload.pop(SESSION_KEY, None)
        save_sessions_file(sessions_file, sessions_payload)

        event["result"] = "healed"
        event["backupPath"] = str(backup_path)
        append_jsonl(watchdog_log, event)

        state.update(
            {
                "last_healed_msg": pending_msg,
                "last_healed_at": run_ts.isoformat(timespec="seconds"),
                "last_healed_backup": str(backup_path),
            }
        )
        write_state(state_file, state)
        print_status(args.quiet, f"watchdog=healed msg={pending_msg} age={age_minutes}m")
        return 0


if __name__ == "__main__":
    sys.exit(main())
