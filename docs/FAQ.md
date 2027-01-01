# agentdot FAQ

**Which agents are supported?**
Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Windsurf and Copilot.

**Does agentdot change anything by itself?**
No. `sync` and `rollback` are dry runs until you pass `--apply`, and a backup is taken before every apply.

**Are my API keys backed up?**
Files that look like they contain secrets are flagged in `scan` and skipped in backups unless you pass `--include-secrets`.

**Where do backups live?**
In `~/.agentdot/backups/` on your machine. No server, no account, no telemetry.

**What do I need to install it?**
Python 3.9+. Zero dependencies. `pipx install git+https://github.com/virk404/agentdot`
