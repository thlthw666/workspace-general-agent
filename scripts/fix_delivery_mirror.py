#!/usr/bin/env python3
"""delivery-mirror 热修复维护脚本。

用途：把 OpenClaw 正常 routeReply 路径上的 transcript mirror 关闭，
避免同一条 assistant reply 既正常投递、又被 delivery-mirror 再镜像一份到 transcript，
进而在上层日志/聚合视图里造成“看起来重复发送”的错觉或真实重复。

支持：
- status  查看当前状态
- apply   应用补丁（自动备份）
- revert  回滚补丁（基于最近一次备份）
- verify  校验目标文件与当前 gateway 进程状态

说明：
- 这是运行时代码 hotfix，不是 OpenClaw 官方 schema 配置项；升级 npm 包后可能需要重打。
- 默认只改 routeReply 这一路，不改 transcript 模块本身，也不动 message.send 主动外发路径。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

TARGET = Path("/usr/lib/node_modules/openclaw/dist/route-reply-BmBJtCw5.js")
BACKUP_DIR = Path("/root/.openclaw/workspace-general-agent/archive/delivery-mirror-hotfix")

OLD_BLOCK = """\t\t\t\tmirror: params.mirror !== false && params.sessionKey ? {\n\t\t\t\t\tsessionKey: params.sessionKey,\n\t\t\t\t\tagentId: resolvedAgentId,\n\t\t\t\t\ttext,\n\t\t\t\t\tmediaUrls,\n\t\t\t\t\t...params.isGroup != null ? { isGroup: params.isGroup } : {},\n\t\t\t\t\t...params.groupId ? { groupId: params.groupId } : {}\n\t\t\t\t} : void 0"""

NEW_BLOCK = """\t\t\t\tmirror: void 0"""


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def read_target() -> str:
    if not TARGET.exists():
        raise FileNotFoundError(f"目标文件不存在: {TARGET}")
    return TARGET.read_text(encoding="utf-8", errors="ignore")


def current_state(text: Optional[str] = None) -> str:
    text = text if text is not None else read_target()
    has_old = OLD_BLOCK in text
    has_new = NEW_BLOCK in text
    if has_new and not has_old:
        return "patched"
    if has_old and not has_new:
        return "original"
    if has_old and has_new:
        return "ambiguous"
    return "unknown"


def ensure_backup_dir() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def latest_backup() -> Optional[Path]:
    if not BACKUP_DIR.exists():
        return None
    backups = sorted(BACKUP_DIR.glob("route-reply-BmBJtCw5.js.*.bak"))
    return backups[-1] if backups else None


def make_backup() -> Path:
    ensure_backup_dir()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = BACKUP_DIR / f"route-reply-BmBJtCw5.js.{stamp}.bak"
    shutil.copy2(TARGET, dst)
    return dst


def apply_patch() -> int:
    text = read_target()
    state = current_state(text)
    if state == "patched":
        print("already_patched=true")
        return 0
    if state != "original":
        print(f"apply_failed=unexpected_state:{state}")
        return 2
    backup = make_backup()
    patched = text.replace(OLD_BLOCK, NEW_BLOCK, 1)
    TARGET.write_text(patched, encoding="utf-8")
    print(f"patched=true")
    print(f"backup={backup}")
    print(f"sha256={sha256_text(patched)}")
    return 0


def revert_patch() -> int:
    text = read_target()
    state = current_state(text)
    if state == "original":
        print("already_original=true")
        return 0
    if state == "ambiguous":
        print("revert_failed=ambiguous_state")
        return 2
    backup = latest_backup()
    if not backup or not backup.exists():
        if state == "patched":
            reverted = text.replace(NEW_BLOCK, OLD_BLOCK, 1)
            TARGET.write_text(reverted, encoding="utf-8")
            print("reverted=true")
            print("revert_source=synthetic")
            print(f"sha256={sha256_text(reverted)}")
            return 0
        print("revert_failed=no_backup")
        return 2
    shutil.copy2(backup, TARGET)
    print("reverted=true")
    print(f"revert_source={backup}")
    print(f"sha256={sha256_text(read_target())}")
    return 0


def find_gateway_pids() -> list[str]:
    cmd = "ps -ef | grep -i '[o]penclaw-gateway\\|[o]penclaw.*gateway\\|[g]ateway.*openclaw'"
    out = subprocess.run(["bash", "-lc", cmd], capture_output=True, text=True)
    pids = []
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            pids.append(parts[1])
    return pids


def verify() -> int:
    text = read_target()
    state = current_state(text)
    print(f"state={state}")
    print(f"target={TARGET}")
    print(f"sha256={sha256_text(text)}")
    print(f"has_new={'yes' if NEW_BLOCK in text else 'no'}")
    print(f"has_old={'yes' if OLD_BLOCK in text else 'no'}")
    pids = find_gateway_pids()
    print(f"gateway_pids={','.join(pids) if pids else 'none'}")
    return 0 if state == "patched" else 1


def status() -> int:
    text = read_target()
    state = current_state(text)
    print(f"state={state}")
    print(f"target={TARGET}")
    print(f"sha256={sha256_text(text)}")
    backup = latest_backup()
    print(f"latest_backup={backup if backup else 'none'}")
    return 0


def maybe_restart_gateway() -> None:
    print("restart_hint=openclaw gateway restart")
    print("restart_fallback=openclaw gateway run --force --cli-backend-logs")


def main() -> int:
    parser = argparse.ArgumentParser(description="维护 delivery-mirror reply hotfix")
    parser.add_argument("action", choices=["status", "apply", "revert", "verify"])
    parser.add_argument("--restart-hint", action="store_true", help="输出网关重启建议")
    args = parser.parse_args()

    if args.action == "status":
        code = status()
    elif args.action == "apply":
        code = apply_patch()
    elif args.action == "revert":
        code = revert_patch()
    else:
        code = verify()

    if args.restart_hint:
        maybe_restart_gateway()
    return code


if __name__ == "__main__":
    sys.exit(main())
