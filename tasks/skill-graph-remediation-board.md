# Skill Graph 自动整改工单看板

- 最新审计报告: `/root/.openclaw/skills/skill-graph-auditor/reports/audit-2026-02-26_212617.json`
- 审计时间: `2026-02-26T21:26:17+08:00`
- 同步结果: 新增 0 / 更新 5 / 重开 0 / 自动关闭 1

## 待处理工单
- [P1] SGR-self-improving-agent | `self-improving-agent` | critical | status=open | 出现2次
  - 问题: SKILL.md 行数 651 超过阈值 400；SKILL.md 体积 19770B 超过阈值 16384B；3 个碎片文件缺少 YAML frontmatter；3 个碎片的 description 质量不达标（占位符或机械截取）
  - 建议动作: 确认是否存在重复技能；若重复，保留一份并删除冗余副本。
- [P2] SGR-agent-browser-clawdbot | `agent-browser-clawdbot` | warning | status=open | 出现2次
  - 问题: SKILL.md 行数 206 超过警告阈值 200；大文件但没有 references/ 目录
  - 建议动作: 创建 references/ 并拆出示例与长段说明，控制 SKILL.md 体积。
- [P2] SGR-knowbster | `knowbster` | warning | status=open | 出现2次
  - 问题: SKILL.md 行数 307 超过警告阈值 200；SKILL.md 体积 8792B 超过警告阈值 8192B；大文件但没有 references/ 目录
  - 建议动作: 创建 references/ 并拆出示例与长段说明，控制 SKILL.md 体积。
- [P2] SGR-memory-optimizer | `memory-optimizer` | warning | status=open | 出现2次
  - 问题: SKILL.md 行数 249 超过警告阈值 200；大文件但没有 references/ 目录
  - 建议动作: 创建 references/ 并拆出示例与长段说明，控制 SKILL.md 体积。
- [P2] SGR-openclaw-mem | `openclaw-mem` | warning | status=open | 出现2次
  - 问题: SKILL.md 行数 215 超过警告阈值 200；大文件但没有 references/ 目录
  - 建议动作: 创建 references/ 并拆出示例与长段说明，控制 SKILL.md 体积。

## 已关闭工单
- SGR-self-improvement | `self-improvement` | status=resolved-auto | resolved_at=2026-02-26T21:26:17+08:00

## 执行说明
- 每日审计后运行本同步器，自动刷新工单状态。
- 工单状态建议：open -> in_progress -> done（若问题复发会自动变为 reopened）。
- 可在 JSON 工单中补充 owner/notes，不会被同步器覆盖。

