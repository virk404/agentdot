# Security policy

agentdot handles files that may contain API keys, so secret-handling bugs are treated seriously.

## Reporting

If you find a way agentdot copies, exports or prints a secret it should have skipped, please open a private report through GitHub Security Advisories on this repository instead of a public issue. Include the command you ran and a sanitised example with fake values.

## Scope

- Secret detection and skipping in `scan`, `backup` and `export`
- Rollback restoring files to unexpected locations
- Import accepting paths outside agent config folders

## Out of scope

- Secrets you explicitly included with `--include-secrets`
- Sharing your own backup or export zip publicly
