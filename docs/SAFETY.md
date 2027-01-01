# Safety model

agentdot touches config files that took weeks to tune, so it is built around undo.

1. **Dry run by default.** `sync` and `rollback` show exactly what would change and write nothing without `--apply`.
2. **Backup before every apply.** Every sync and rollback snapshots first, so the previous state always exists.
3. **Secrets skipped.** Files that look like they contain API keys or private keys are flagged in `scan` and left out of backups and exports unless you explicitly pass `--include-secrets`.
4. **Local only.** No server, no account, no telemetry. Backups live in `~/.agentdot/backups/`.

If a change looks wrong in the diff, stop. Nothing has happened yet.
