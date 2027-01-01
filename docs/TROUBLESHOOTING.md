# Troubleshooting

**`agentdot: command not found` after pipx install**
Make sure pipx's bin folder is on your PATH: run `pipx ensurepath`, then open a new terminal.

**Scan finds no agents**
agentdot reads the standard config locations, for example `~/.claude`, `~/.codex` and `~/.cursor`. If your agent stores config elsewhere, open an issue with the path and agent name.

**A file was skipped in backup**
It probably looks like it contains an API key or private key. That is deliberate. Use `--include-secrets` only if you understand the risk and the backup stays private.

**Sync shows a diff I do not want**
Do not pass `--apply`. Nothing has changed yet. Use `--only <skill>` and `--agent <name>` to narrow the sync.

**Something broke after sync**
Run `agentdot rollback` to preview, then `agentdot rollback --apply`. A backup was taken before the sync.
