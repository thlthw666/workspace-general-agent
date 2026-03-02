# 全局 6 代理技能可用性盘点（实时）

## 1) 6 个代理清单
- general-agent  | workspace: `/root/.openclaw/workspace-general-agent` | model: `sub2api/gpt-5.3-codex`
- stock-analyst-agent  | workspace: `/root/.openclaw/workspace-stock-analyst-agent` | model: `zhongzhuan-stock/claude-sonnet-4-6`
- writer-agent  | workspace: `/root/.openclaw/workspace-writer-agent` | model: `zhongzhuan/aws.amazon/claude-opus-4-5:once`
- tech-explorer-agent  | workspace: `/root/.openclaw/workspace-tech-explorer-agent` | model: `yunyi-claude/claude-opus-4-6`
- cognitive-agent  | workspace: `/root/.openclaw/workspace-cognitive-agent` | model: `sub2api/gpt-5.3-codex`
- trend-agent  | workspace: `/root/.openclaw/workspace-trend-agent` | model: `sub2api/gpt-5.3-codex`

## 2) 全局技能总览（按当前网关环境）
- 总技能数：103
- 可用（eligible）：58
- 不可用（缺依赖/配置）：45
- 禁用：0 | 被策略拦截：0

## 3) 可用技能（58）
- agent-autonomy-kit
- agent-browser
- awesome-openclaw-skills
- batch-llm-calls
- brainstorming
- clawhub
- clawops
- coding-agent
- cognitive-model-analyzer
- deep-research
- dinoxai-notes
- dispatching-parallel-agents
- executing-plans
- feishu-doc
- feishu-drive
- feishu-perm
- feishu-wiki
- finishing-a-development-branch
- github-to-skills
- grok-search
- healthcheck
- humanizer-zh
- knowbster
- mcporter
- memory-optimizer
- openclaw-admin
- openclaw-mem
- planning-with-files
- proactive-agent
- qveris
- receiving-code-review
- requesting-code-review
- save-to-dinox
- Skill Evolution Manager
- skill-creator
- skill-graph-auditor
- skill-manager
- skill-seeker
- stock-analysis
- subagent-driven-development
- superpowers
- systematic-debugging
- test-driven-development
- tmux
- trading-agents-cn
- trend-aggregator
- trend-agveyor
- using-git-worktrees
- using-superpowers
- vercel-composition-patterns
- vercel-react-best-practices
- vercel-react-native-skills
- verification-before-completion
- weather
- web-design-guidelines
- wechat-reader
- writing-plans
- writing-skills

## 4) 当前不可用技能（45）与原因
- 1password —— 缺命令: op
- apple-notes —— 缺命令: memo；系统不匹配: darwin
- apple-reminders —— 缺命令: remindctl；系统不匹配: darwin
- bear-notes —— 缺命令: grizzly；系统不匹配: darwin
- blogwatcher —— 缺命令: blogwatcher
- blucli —— 缺命令: blu
- bluebubbles —— 缺配置: channels.bluebubbles
- camsnap —— 缺命令: camsnap
- discord —— 缺配置: channels.discord.token
- eightctl —— 缺命令: eightctl
- gemini —— 缺命令: gemini
- gh-issues —— 缺命令: gh
- gifgrep —— 缺命令: gifgrep
- github —— 缺命令: gh
- gog —— 缺命令: gog
- goplaces —— 缺命令: goplaces；缺环境变量: GOOGLE_PLACES_API_KEY
- himalaya —— 缺命令: himalaya
- imsg —— 缺命令: imsg；系统不匹配: darwin
- model-usage —— 缺命令: codexbar；系统不匹配: darwin
- nano-banana-pro —— 缺命令: uv；缺环境变量: GEMINI_API_KEY
- nano-pdf —— 缺命令: nano-pdf
- notion —— 缺环境变量: NOTION_API_KEY
- obsidian —— 缺命令: obsidian-cli
- openai-image-gen —— 缺环境变量: OPENAI_API_KEY
- openai-whisper —— 缺命令: whisper
- openai-whisper-api —— 缺环境变量: OPENAI_API_KEY
- openhue —— 缺命令: openhue
- oracle —— 缺命令: oracle
- ordercli —— 缺命令: ordercli
- peekaboo —— 缺命令: peekaboo；系统不匹配: darwin
- sag —— 缺命令: sag；缺环境变量: ELEVENLABS_API_KEY
- self-improvement —— 缺环境变量: CLAUDE_TOOL_OUTPUT
- session-logs —— 缺命令: rg
- sherpa-onnx-tts —— 缺环境变量: SHERPA_ONNX_RUNTIME_DIR, SHERPA_ONNX_MODEL_DIR
- slack —— 缺配置: channels.slack
- songsee —— 缺命令: songsee
- sonoscli —— 缺命令: sonos
- spotify-player —— 缺任一命令: spogo, spotify_player
- summarize —— 缺命令: summarize
- things-mac —— 缺命令: things；系统不匹配: darwin
- trello —— 缺环境变量: TRELLO_API_KEY, TRELLO_TOKEN
- video-frames —— 缺命令: ffmpeg
- voice-call —— 缺配置: plugins.entries.voice-call.enabled
- wacli —— 缺命令: wacli
- xurl —— 缺命令: xurl

## 5) 代理间差异（本地 workspace 私有技能）
- general-agent: batch-llm-calls, memory-optimizer
- stock-analyst-agent: （无私有 skills 目录或为空）
- writer-agent: （无私有 skills 目录或为空）
- tech-explorer-agent: （无私有 skills 目录或为空）
- cognitive-agent: （无私有 skills 目录或为空）
- trend-agent: trend-reader

说明：全局共享技能来自 `~/.openclaw/skills` + bundled/ext skills；私有技能只在对应 agent workspace 生效。

## 6) 定时技能（Cron）
- memory-evolution-autopilot | agent=general-agent | `20 22 * * *` @ Asia/Shanghai | status=ok | 关联技能: memory-optimizer, openclaw-mem
- memory-lifecycle-daily-cleanup | agent=general-agent | `25 1 * * *` @ Asia/Shanghai | status=ok | 关联技能: （未显式绑定技能，偏脚本/流程任务）
- skill-graph-daily-audit | agent=general-agent | `0 3 * * *` @ Asia/Shanghai | status=ok | 关联技能: skill-graph-auditor
- 每日记忆复盘与进化报告（20:50） | agent=general-agent | `50 20 * * *` @ Asia/Shanghai | status=ok | 关联技能: （未显式绑定技能，偏脚本/流程任务）
- SEM-每日高价值经验写回 | agent=general-agent | `15 21 * * *` @ Asia/Shanghai | status=ok | 关联技能: Skill Evolution Manager
- SEM-每周深度对齐与缝合 | agent=general-agent | `30 21 * * 0` @ Asia/Shanghai | status=ok | 关联技能: Skill Evolution Manager
