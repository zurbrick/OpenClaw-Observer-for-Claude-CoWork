#!/usr/bin/env python3
"""Generate an interactive OpenClaw observability dashboard from CLI JSON output."""

import json
import sys
import argparse
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter, defaultdict

def load_json(path):
    if not path or not Path(path).exists():
        return None
    with open(path) as f:
        return json.load(f)

def fmt_age(ms):
    if ms is None: return "—"
    s = ms / 1000
    if s < 60: return f"{s:.0f}s"
    if s < 3600: return f"{s/60:.0f}m"
    if s < 86400: return f"{s/3600:.1f}h"
    return f"{s/86400:.1f}d"

def fmt_tokens(n):
    if n is None: return "—"
    if n < 1000: return str(n)
    if n < 1_000_000: return f"{n/1000:.1f}K"
    return f"{n/1_000_000:.2f}M"

def channel_status_class(ch):
    if ch.get("running"): return "ok"
    if ch.get("lastError"): return "error"
    if ch.get("configured"): return "warn"
    return "off"

def generate_html(health, status, sessions_data, output_path):
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y-%m-%d %H:%M UTC")

    # Parse version
    version = status.get("runtimeVersion", "unknown") if status else "unknown"

    # Parse channels from health
    channels_html = ""
    channel_counts = {"ok": 0, "warn": 0, "error": 0, "off": 0}
    if health and "channels" in health:
        for name in health.get("channelOrder", health["channels"].keys()):
            ch = health["channels"].get(name, {})
            cls = channel_status_class(ch)
            channel_counts[cls] += 1
            label = health.get("channelLabels", {}).get(name, name.title())
            err = ch.get("lastError") or ""
            err_html = f'<span class="ch-err">{err[:60]}</span>' if err else ""
            running = "Running" if ch.get("running") else "Stopped"
            mode = ch.get("mode") or ""
            channels_html += f'''<div class="ch-card {cls}">
                <div class="ch-name">{label}</div>
                <div class="ch-badge">{running}</div>
                {f'<div class="ch-mode">{mode}</div>' if mode else ""}
                {err_html}
            </div>'''

    # Overall health
    overall_ok = health.get("ok", False) if health else False
    if channel_counts["error"] > 0:
        health_class, health_label = "error", "ISSUES DETECTED"
    elif channel_counts["warn"] > 0:
        health_class, health_label = "warn", "NEEDS ATTENTION"
    elif overall_ok:
        health_class, health_label = "ok", "ALL SYSTEMS GO"
    else:
        health_class, health_label = "warn", "GATEWAY NOT RUNNING"

    # Parse agents from status
    agents_html = ""
    agent_tokens = defaultdict(int)
    agent_sessions = defaultdict(int)
    agent_models = Counter()
    heartbeat_agents = []

    if status and "heartbeat" in status:
        for a in status["heartbeat"].get("agents", []):
            hb_cls = "hb-on" if a.get("enabled") else "hb-off"
            hb_label = a.get("every", "disabled")
            heartbeat_agents.append((a["agentId"], a.get("enabled", False), hb_label))

    # Parse sessions
    all_sessions = []
    if sessions_data and "sessions" in sessions_data:
        all_sessions = sessions_data["sessions"]

    for s in all_sessions:
        aid = s.get("agentId", "unknown")
        agent_tokens[aid] += s.get("totalTokens") or 0
        agent_sessions[aid] += 1
        m = s.get("model", "unknown")
        agent_models[m] += 1

    # Agent cards
    hb_map = {a[0]: (a[1], a[2]) for a in heartbeat_agents}
    all_agent_ids = sorted(set(list(agent_tokens.keys()) + [a[0] for a in heartbeat_agents]),
                           key=lambda x: agent_tokens.get(x, 0), reverse=True)

    for aid in all_agent_ids:
        hb_enabled, hb_every = hb_map.get(aid, (False, "disabled"))
        hb_cls = "hb-on" if hb_enabled else "hb-off"
        tok = agent_tokens.get(aid, 0)
        sess = agent_sessions.get(aid, 0)
        agents_html += f'''<div class="agent-card">
            <div class="agent-name">{aid}</div>
            <div class="agent-stats">
                <span class="stat"><span class="stat-val">{sess}</span> sessions</span>
                <span class="stat"><span class="stat-val">{fmt_tokens(tok)}</span> tokens</span>
            </div>
            <div class="agent-hb {hb_cls}">&#x2764; {hb_every}</div>
        </div>'''

    # Session table rows
    recent = sorted(all_sessions, key=lambda s: s.get("updatedAt", 0), reverse=True)[:50]
    sessions_rows = ""
    for s in recent:
        age = fmt_age(s.get("ageMs"))
        aborted = s.get("abortedLastRun", False)
        row_cls = "aborted" if aborted else ""
        kind = s.get("kind", "")
        key = s.get("key", "")
        # Extract channel from key
        parts = key.split(":")
        channel = parts[2] if len(parts) > 2 else "—"
        sessions_rows += f'''<tr class="{row_cls}">
            <td>{s.get("agentId","—")}</td>
            <td>{channel}</td>
            <td>{kind}</td>
            <td>{age} ago</td>
            <td>{s.get("model","—")}</td>
            <td>{fmt_tokens(s.get("totalTokens") or 0)}</td>
            <td>{s.get("thinkingLevel","—")}</td>
            <td>{"ABORTED" if aborted else "OK"}</td>
        </tr>'''

    # Token chart data
    max_tok = max(agent_tokens.values()) if agent_tokens else 1
    token_bars = ""
    for aid in sorted(agent_tokens, key=lambda x: agent_tokens[x], reverse=True):
        pct = (agent_tokens[aid] / max_tok) * 100 if max_tok else 0
        token_bars += f'''<div class="bar-row">
            <span class="bar-label">{aid}</span>
            <div class="bar" style="width:{pct}%"></div>
            <span class="bar-val">{fmt_tokens(agent_tokens[aid])}</span>
        </div>'''

    # Model distribution
    model_bars = ""
    max_model = max(agent_models.values()) if agent_models else 1
    for m, c in agent_models.most_common(8):
        pct = (c / max_model) * 100
        model_bars += f'''<div class="bar-row">
            <span class="bar-label">{m}</span>
            <div class="bar model-bar" style="width:{pct}%"></div>
            <span class="bar-val">{c} sessions</span>
        </div>'''

    total_tokens = sum(agent_tokens.values())
    total_sessions = len(all_sessions)
    active_agents = len([a for a in all_agent_ids if agent_sessions.get(a, 0) > 0])

    html = f'''<!DOCTYPE html>
<html><head>
<meta charset="utf-8"><title>OpenClaw Observer</title>
<style>
:root {{ --bg: #0f1117; --card: #1a1d28; --border: #2a2d3a; --text: #e4e4e7; --dim: #71717a;
  --ok: #22c55e; --warn: #eab308; --error: #ef4444; --accent: #6366f1; --accent2: #8b5cf6; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font: 14px/1.5 'Inter', system-ui, sans-serif; background: var(--bg); color: var(--text); }}
.header {{ background: linear-gradient(135deg, #1e1b4b, #312e81); padding: 20px 24px; display: flex;
  justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); }}
.header h1 {{ font-size: 20px; font-weight: 600; }}
.header h1 span {{ color: var(--accent); }}
.header-meta {{ text-align: right; color: var(--dim); font-size: 12px; }}
.health-badge {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 11px;
  font-weight: 700; letter-spacing: 0.5px; }}
.health-badge.ok {{ background: #052e16; color: var(--ok); }}
.health-badge.warn {{ background: #422006; color: var(--warn); }}
.health-badge.error {{ background: #450a0a; color: var(--error); }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 16px 24px; }}
.panel {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }}
.panel-title {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px;
  color: var(--dim); margin-bottom: 12px; }}
.full {{ grid-column: 1 / -1; }}
.kpi-row {{ display: flex; gap: 16px; padding: 0 24px 16px; }}
.kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px;
  flex: 1; text-align: center; }}
.kpi-val {{ font-size: 28px; font-weight: 700; color: var(--accent); }}
.kpi-label {{ font-size: 11px; color: var(--dim); text-transform: uppercase; letter-spacing: 0.5px; }}
.ch-card {{ display: inline-flex; flex-direction: column; align-items: center; padding: 12px 16px;
  border-radius: 8px; min-width: 120px; margin: 4px; }}
.ch-card.ok {{ background: #052e16; border: 1px solid #166534; }}
.ch-card.warn {{ background: #422006; border: 1px solid #854d0e; }}
.ch-card.error {{ background: #450a0a; border: 1px solid #991b1b; }}
.ch-card.off {{ background: #18181b; border: 1px solid var(--border); }}
.ch-name {{ font-weight: 600; font-size: 13px; }}
.ch-badge {{ font-size: 11px; color: var(--dim); margin-top: 2px; }}
.ch-err {{ font-size: 10px; color: var(--error); margin-top: 4px; word-break: break-all; }}
.ch-mode {{ font-size: 10px; color: var(--dim); }}
.agent-card {{ display: inline-flex; flex-direction: column; background: #111318; border: 1px solid var(--border);
  border-radius: 8px; padding: 12px 16px; min-width: 160px; margin: 4px; }}
.agent-name {{ font-weight: 600; font-size: 14px; margin-bottom: 6px; }}
.agent-stats {{ display: flex; gap: 12px; }}
.stat {{ font-size: 11px; color: var(--dim); }}
.stat-val {{ font-weight: 600; color: var(--text); }}
.agent-hb {{ font-size: 11px; margin-top: 6px; }}
.hb-on {{ color: var(--ok); }}
.hb-off {{ color: var(--dim); }}
table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
th {{ text-align: left; padding: 8px; color: var(--dim); font-weight: 600; font-size: 11px;
  text-transform: uppercase; letter-spacing: 0.5px; border-bottom: 1px solid var(--border); }}
td {{ padding: 8px; border-bottom: 1px solid #1f2130; }}
tr.aborted td {{ color: var(--error); }}
tr:hover {{ background: #1f2130; }}
.bar-row {{ display: flex; align-items: center; margin: 6px 0; }}
.bar-label {{ width: 100px; font-size: 12px; color: var(--dim); flex-shrink: 0; }}
.bar {{ height: 20px; background: linear-gradient(90deg, var(--accent), var(--accent2)); border-radius: 4px;
  min-width: 2px; transition: width 0.3s; }}
.model-bar {{ background: linear-gradient(90deg, #059669, #34d399); }}
.bar-val {{ margin-left: 8px; font-size: 12px; color: var(--dim); white-space: nowrap; }}
.filter-bar {{ margin-bottom: 12px; }}
.filter-bar select {{ background: #111318; color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 6px 10px; font-size: 12px; }}
</style>
</head><body>

<div class="header">
  <div>
    <h1>&#x1F9E0; <span>OpenClaw</span> Observer</h1>
    <span class="health-badge {health_class}">{health_label}</span>
  </div>
  <div class="header-meta">
    <div>v{version}</div>
    <div>{ts}</div>
  </div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="kpi-val">{active_agents}</div><div class="kpi-label">Active Agents</div></div>
  <div class="kpi"><div class="kpi-val">{total_sessions}</div><div class="kpi-label">Total Sessions</div></div>
  <div class="kpi"><div class="kpi-val">{fmt_tokens(total_tokens)}</div><div class="kpi-label">Total Tokens</div></div>
  <div class="kpi"><div class="kpi-val">{channel_counts["ok"]}/{sum(channel_counts.values())}</div><div class="kpi-label">Channels Up</div></div>
</div>

<div class="grid">
  <div class="panel">
    <div class="panel-title">Channel Health</div>
    <div>{channels_html or "<em>No channel data available</em>"}</div>
  </div>

  <div class="panel">
    <div class="panel-title">Token Usage by Agent</div>
    {token_bars or "<em>No session data</em>"}
  </div>

  <div class="panel full">
    <div class="panel-title">Agents</div>
    <div>{agents_html or "<em>No agent data</em>"}</div>
  </div>

  <div class="panel full">
    <div class="panel-title">Model Distribution</div>
    {model_bars or "<em>No model data</em>"}
  </div>

  <div class="panel full">
    <div class="panel-title">Recent Sessions (Top 50)</div>
    <div class="filter-bar">
      <select id="agent-filter" onchange="filterSessions()">
        <option value="">All Agents</option>
        {"".join(f'<option value="{a}">{a}</option>' for a in all_agent_ids)}
      </select>
    </div>
    <table id="sessions-table">
      <thead><tr><th>Agent</th><th>Channel</th><th>Kind</th><th>Age</th><th>Model</th><th>Tokens</th><th>Thinking</th><th>Status</th></tr></thead>
      <tbody>{sessions_rows}</tbody>
    </table>
  </div>
</div>

<script>
function filterSessions() {{
  const v = document.getElementById('agent-filter').value.toLowerCase();
  document.querySelectorAll('#sessions-table tbody tr').forEach(r => {{
    r.style.display = !v || r.cells[0].textContent.toLowerCase() === v ? '' : 'none';
  }});
}}
</script>
</body></html>'''

    Path(output_path).write_text(html)
    print(f"Dashboard written to {output_path}")

def main():
    parser = argparse.ArgumentParser(description="Generate OpenClaw observability dashboard")
    parser.add_argument("--health", help="Path to openclaw health --json output")
    parser.add_argument("--status", help="Path to openclaw status --json --deep output")
    parser.add_argument("--sessions", help="Path to openclaw sessions --json --all-agents output")
    parser.add_argument("--output", default="/tmp/openclaw-dashboard.html", help="Output HTML path")
    args = parser.parse_args()

    health = load_json(args.health)
    status = load_json(args.status)
    sessions = load_json(args.sessions)

    if not any([health, status, sessions]):
        print("Error: No data files provided or found. Run:")
        print("  openclaw health --json > /tmp/oc-health.json")
        print("  openclaw status --json --deep > /tmp/oc-status.json")
        print("  openclaw sessions --json --all-agents > /tmp/oc-sessions.json")
        sys.exit(1)

    generate_html(health, status, sessions, args.output)

if __name__ == "__main__":
    main()
