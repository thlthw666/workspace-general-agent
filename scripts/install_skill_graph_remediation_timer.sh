#!/usr/bin/env bash
set -euo pipefail

WORKDIR="/root/.openclaw/workspace-general-agent"
UNIT_DIR="$WORKDIR/scripts/systemd"

cp "$UNIT_DIR/openclaw-skill-graph-remediation.service" /etc/systemd/system/openclaw-skill-graph-remediation.service
cp "$UNIT_DIR/openclaw-skill-graph-remediation.timer" /etc/systemd/system/openclaw-skill-graph-remediation.timer

systemctl daemon-reload
systemctl enable --now openclaw-skill-graph-remediation.timer

echo "Installed and enabled: openclaw-skill-graph-remediation.timer"
systemctl status openclaw-skill-graph-remediation.timer --no-pager | sed -n '1,20p'
