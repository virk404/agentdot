# Examples

## First run, safely

```bash
agentdot scan
agentdot backup
agentdot sync
```

Read the diff. Only then:

```bash
agentdot sync --apply
```

## Sync one skill to two agents

```bash
agentdot sync --only code-review --agent codex cursor
agentdot sync --only code-review --agent codex cursor --apply
```

## Move to a new machine

```bash
agentdot export
# copy the zip to the new machine, then:
agentdot import bundle.zip --apply
```

Secrets are not included in the export. Add your keys again on the new machine.

## Undo a bad sync

```bash
agentdot rollback
agentdot rollback --apply
```
