tags: [memory, lifecycle:P0]
lifecycle: P0

# Flush History

## 2026-04-27 19:44 UTC
- **Trigger**: Context 90% (183k/205k)
- **Attempt**: `openclaw session flush agent:general-agent:main`
- **Result**: FAILED - session plugin disabled in config
- **Note**: plugins.allow excludes "session" - manual compaction or config change needed
2026-04-27 HEARTBEAT: Context 83% > 70%, triggered flush
=== 2026-05-01 09:59:12 Context Flush Check ===
Context: 180k/205k (88%) - 超过70%，需要关注
=== 2026-05-01 11:36:26 Context Flush ===
Context: 84% (>70%, 触发 Flush)
=== 2026-05-01 12:06:13 Heartbeat Flush ===
Context: 85% (>70%)
=== 2026-05-01 12:36:13 HB Flush ===
Context: 86% (>70%)
=== 2026-05-01 13:06:22 HB Flush ===
Context: 88% (>70%)
=== 2026-05-01 13:36:14 HB Flush ===
Context: 90% (>70%)
=== 2026-05-01 14:06 HB ===
90%
=== 2026-05-01 19:06 HB ===
Context: 80% (>70%)
=== 2026-05-01 19:36 HB ===
Context: 80%
=== 2026-05-01 20:36 HB ===
Context: 84%

## Flush 2026-05-06 21:24:51

- Context: 162k/205k (79%)
- Action: auto-flush triggered

## Flush 2026-05-06 21:36:30

- Context: 176k/205k (86%)
- Action: threshold exceeded (>85%)

## 2026-05-07 08:05 - Flush Failed (Heartbeat)
- Context: 88% (threshold: 70%)
- Action: Attempted `openclaw session flush` via exec
- Result: FAILED - CLI blocked by `plugins.allow` config (missing "session")
- Impact: Cannot auto-flush; context remains high
- Note: Consider updating plugins.allow or using alternative flush method
