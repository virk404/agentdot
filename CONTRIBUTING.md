# Contributing to agentdot

Thanks for helping. The most useful contributions are real-world config layouts.

## Good first contributions

- A new agent path agentdot does not scan yet
- A config layout that scan misreads, with a sanitised example
- Docs fixes and clearer examples

## Ground rules

- Dry run by default. No command should write without `--apply` or an explicit backup/export action.
- Secrets are skipped by default. Never weaken that without discussion.
- Zero dependencies, Python 3.9+.
- Never paste real API keys in issues or tests. Use fake values.

## Before a PR

Run the test suite and describe what you tested, including your OS and agent versions.
