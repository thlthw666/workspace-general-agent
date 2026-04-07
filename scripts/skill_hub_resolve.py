#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from skill_hub_lib import DEFAULT_MANIFEST, json_dump, load_manifest, resolve_agent_skills


def main() -> int:
    parser = argparse.ArgumentParser(description='Resolve desired skills for one or more OpenClaw agents.')
    parser.add_argument('--manifest', default=str(DEFAULT_MANIFEST))
    parser.add_argument('--agent', action='append', default=[])
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    manifest = load_manifest(Path(args.manifest))
    agents = args.agent or sorted((manifest.get('agents', {}) or {}).keys())
    payload = {'manifest': str(args.manifest), 'agents': [resolve_agent_skills(manifest, agent) for agent in agents]}
    print(json_dump(payload), end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
