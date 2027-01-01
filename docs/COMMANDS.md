# Command reference

| Command | What it does | Writes? |
|---|---|---|
| `agentdot scan` | Finds agent configs and flags likely secrets | No |
| `agentdot status` | Shows current setup state | No |
| `agentdot backup` | Timestamped snapshot, secrets skipped | Backup folder only |
| `agentdot sync` | Shows sync plan and diffs | No, dry run |
| `agentdot sync --apply` | Applies sync after taking a backup | Yes |
| `agentdot rollback` | Shows what would be restored | No, dry run |
| `agentdot rollback --apply` | Restores the last backup | Yes |
| `agentdot doctor` | Health check: broken skills, secrets, drift | No |
| `agentdot export` | Zips setup for a new machine, no secrets | Zip file |
| `agentdot import bundle.zip --apply` | Imports an exported setup | Yes |
| `agentdot mcp` | MCP servers per agent plus drift | No |
| `agentdot watch` | Auto-backup on config change | Backup folder only |
