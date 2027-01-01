# Changelog

## [0.7.0] — 2026-12-31
### Added
- `agentdot watch` — auto-backup the moment any agent config changes.

## [0.6.0] — 2026-12-31
### Added
- `agentdot mcp` — MCP servers per agent with drift warnings (which agent is missing which server).

## [0.5.0] — 2026-12-31
### Added
- Selective sync: `agentdot sync --only <skill>` and `--agent <name>` filters.

## [0.4.0] — 2026-12-31
### Added
- `agentdot export` / `agentdot import` — move your whole agent setup to a new machine as one zip, secrets excluded, dry-run + backup on import.

## [0.3.0] — 2026-12-31
### Added
- `agentdot doctor` — invalid JSON, possible secrets, unnamed skills, and cross-agent skill drift in one check.

## [0.2.0] — 2026-12-31
### Added
- Whole skill-folder sync: scripts, references and assets inside a skill now sync too, not just `SKILL.md`.

## [0.1.0] — 2026-12-31
### Added
- `scan`, `backup`, `sync` (dry-run diff, backup before apply), `rollback`, `status` across 7 coding agents. Secrets flagged and skipped in backups by default.
