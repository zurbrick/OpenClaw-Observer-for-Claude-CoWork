# OpenClaw Observer — Monitoring Dashboard for Claude CoWork

**See your entire OpenClaw deployment at a glance — agent health, channel status, token burn, session activity, and error trends in one interactive dashboard.** No dependencies, no setup, just ask Claude and get a visual report in seconds.

## Why This Exists

Running a multi-agent OpenClaw deployment means juggling 10+ agents, multiple messaging channels, cron jobs, and token budgets — with no single place to see what's happening. You end up running `openclaw status` and `openclaw health` repeatedly, parsing JSON in your head, and missing problems until they escalate. OpenClaw Observer turns three CLI commands into a visual command center.

## What Claude Can Do With This Skill

**Generate an interactive HTML dashboard** — Collects data from `openclaw health`, `openclaw status --deep`, and `openclaw sessions --all-agents`, then renders a self-contained dark-themed dashboard with zero external dependencies.

**Monitor channel health at a glance** — Color-coded cards for every configured channel (Telegram, Discord, iMessage, Slack, WhatsApp). Green = running, yellow = configured but stopped, red = error with details.

**Track token usage across all agents** — Bar charts showing which agents are consuming the most tokens, helping you spot cost concerns before they spiral. Includes model distribution breakdown (Claude, GPT, Qwen, etc.).

**Surface session issues automatically** — Filterable session table highlighting aborted runs, stale sessions, and context window limits. Agent dropdown lets you drill into specific agents.

**Interpret results with actionable flags** — After generating the dashboard, Claude proactively flags red/yellow/green patterns: channels configured but not running, agents with disabled heartbeats, high token consumers, and aborted sessions.

## Install

```bash
git clone https://github.com/zurbrick/OpenClaw-Observer-for-Claude-CoWork.git ~/.claude/skills/openclaw-observer
```

The skill is immediately available in your next Claude CoWork or Claude Code session. Requires Python 3.8+ (standard library only — no pip installs).

## Prerequisites

This skill uses Desktop Commander MCP (or equivalent terminal access) to run `openclaw` CLI commands on your machine. The `openclaw` CLI must be installed and your gateway should be running.

## Usage

Just describe what you want to know. The skill triggers automatically.

```
"How are my agents doing?"
"Show me the openclaw dashboard"
"Which agents are burning the most tokens?"
"Are my channels healthy?"
"Give me a monitoring report for my openclaw setup"
"Any aborted sessions recently?"
"What's the state of my openclaw deployment?"
```

## What the Dashboard Shows

The generated HTML file includes six sections:

1. **Header** — OpenClaw version, timestamp, overall health badge (green/yellow/red)
2. **KPI Row** — Active agents, total sessions, total tokens, channels up/total
3. **Channel Health** — Card per channel with running/stopped status and last error
4. **Agent Overview** — Card per agent with session count, token usage, heartbeat status
5. **Token & Model Charts** — Bar charts for token consumption by agent and model distribution
6. **Session Table** — Last 50 sessions with agent filter, showing age, model, tokens, thinking level, abort status

## Skill Contents

```
openclaw-observer/
├── SKILL.md                        # Skill instructions and interpretation guide
├── scripts/
│   └── generate_dashboard.py       # Dashboard generator (Python 3.8+, stdlib only)
└── evals/
    └── evals.json                  # Test cases
```

## Covered Topics

OpenClaw observability, OpenClaw monitoring dashboard, openclaw health check, openclaw status dashboard, agent health monitoring, channel health status, Telegram bot monitoring, Discord bot status, iMessage automation monitoring, multi-agent dashboard, token usage tracking, token cost analysis, session activity monitoring, aborted session detection, heartbeat monitoring, cron job status, model distribution analysis, Claude CoWork skill, Claude Code skill, OpenClaw CLI visualization, openclaw health --json, openclaw status --deep, openclaw sessions --all-agents, agent performance dashboard, dark theme dashboard, self-contained HTML report, no-dependency monitoring, gateway health check, channel troubleshooting, context window monitoring, session compaction alerts, multi-model tracking, Claude Haiku usage, Claude Sonnet usage, Claude Opus usage, GPT usage tracking, Qwen model tracking, OpenClaw deployment management, AI agent observability, LLM cost monitoring, AI gateway dashboard, agent session table, real-time agent status, OpenClaw gateway monitoring.

## Compatibility

- **Platform**: Claude CoWork, Claude Code
- **Python**: 3.8+ (standard library only)
- **OpenClaw**: Any version with `health`, `status`, and `sessions` CLI commands
- **MCP**: Requires Desktop Commander or equivalent terminal access
- **No API keys required**

## Contributing

Issues and PRs welcome at [github.com/zurbrick/OpenClaw-Observer-for-Claude-CoWork](https://github.com/zurbrick/OpenClaw-Observer-for-Claude-CoWork).

## License

MIT
