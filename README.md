# agentdot — sync Claude Code, Codex & Cursor skills, MCP configs and settings

**1 command backs up your skills, MCP configs and settings across 7 coding agents, syncs your skills between them — with diff preview and 3-second rollback.**

![agentdot demo — scan, sync with diff, apply, rollback](docs/demo.gif)

You use Claude Code, Codex and Cursor. You installed the same skills 3 times. One bad skill update can break a setup that took weeks to tune — and there is no undo.

agentdot is the missing layer:

- 🔍 **Scan** — finds every agent config on your machine in one pass
- 🔄 **Sync** — copies your newest skill version to your other agents, with a diff shown *before* anything changes
- 💾 **Backup** — timestamped snapshot of all agent configs, secrets flagged and skipped by default
- ⏪ **Rollback** — restore the last backup in 3 seconds. Every apply takes a backup first, so undo always exists

## Install

```bash
pipx install git+https://github.com/virk404/agentdot
# or, no install:
uvx --from git+https://github.com/virk404/agentdot agentdot scan
```

Zero dependencies. Python 3.9+. Works on macOS, Linux and Windows.

## Use

```bash
agentdot scan            # what agents and configs do I have?
agentdot backup          # snapshot everything (secrets skipped)
agentdot sync            # dry run: show the sync plan + diffs
agentdot sync --apply    # apply it (backup taken first)
agentdot rollback        # dry run: what would be restored?
agentdot rollback --apply
agentdot status
```

`sync` and `rollback` never write anything without `--apply`. That is the whole point.

## Supported agents

| Agent | What agentdot reads |
|---|---|
| Claude Code | `~/.claude/settings.json`, `CLAUDE.md`, skills, commands, agents, hooks |
| Codex | `~/.codex/config.toml`, `AGENTS.md`, skills, prompts |
| Cursor | `~/.cursor/mcp.json`, rules, commands |
| Gemini CLI | `~/.gemini/settings.json`, `GEMINI.md`, commands |
| OpenCode | `~/.config/opencode/` config, agents, commands |
| Windsurf | MCP config, rules |
| Copilot | `~/.config/github-copilot`, `~/.copilot` |

## Safety

- Dry run by default. Nothing changes until you say `--apply`.
- A backup is taken before every sync and every rollback.
- Files that look like they contain API keys or private keys are flagged in `scan` and **skipped** in backups unless you pass `--include-secrets`.
- No server, no account, no telemetry. Backups live in `~/.agentdot/backups/` on your machine.

## Why

Skill repos get hundreds of thousands of stars, but keeping them in sync across agents is still manual copy-paste. agentdot treats your agent setup like dotfiles deserve: versioned, diffed, and undoable.

agentdot doctor          # health check: broken skills, secrets, drift

agentdot export          # zip setup for a new machine (no secrets)
agentdot import bundle.zip --apply

agentdot sync --only code-review --agent codex cursor

agentdot mcp             # MCP servers per agent + drift

agentdot watch           # auto-backup on config change

## Current limits (v0.7)

- MCP configs are backed up and secret-checked; translating them between agents (JSON ↔ TOML) is on the roadmap below.

## Roadmap

- [ ] MCP server sync with per-agent format translation (JSON ↔ TOML)
- [ ] Git-backed store: sync your setup across machines (local git snapshots shipped in v0.8 branch, not released)

Issues and PRs welcome — especially new agent paths and real-world config layouts.

## FAQ

**How do I sync skills between Claude Code and Codex?**
Run `agentdot sync`. It shows a diff of every skill that differs between your agents, and only writes when you add `--apply`. A backup is taken first, so `agentdot rollback --apply` undoes it.

**How do I back up my Claude Code / Cursor / Codex settings?**
`agentdot backup` snapshots settings, skills, commands, hooks and MCP configs for 7 agents into `~/.agentdot/backups/`. Files that look like they contain API keys are flagged and skipped by default.

**What happens if a skill update breaks my setup?**
`agentdot rollback --apply` restores the last backup in seconds. Every sync and import takes a backup before writing, so there is always an undo.

**Which AI coding agents are supported?**
Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Windsurf and Copilot.

**Is agentdot free? Does it send my configs anywhere?**
Free and open source (MIT). No server, no account, no telemetry — everything stays on your machine.

**How is this different from dotfiles managers like chezmoi or GNU Stow?**
Those manage generic dotfiles. agentdot understands agent layouts: it finds each agent's skills/MCP/settings, diffs skills across agents, checks for secrets and drift (`agentdot doctor`, `agentdot mcp`), and rolls back safely.

## Keywords
AI agent config sync · Claude Code skills backup · Codex skills sync · Cursor MCP config backup · agent dotfiles · SKILL.md sync · MCP server drift check · local-first devtool

MIT © virk404
