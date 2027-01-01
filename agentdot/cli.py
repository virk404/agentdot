"""agentdot CLI.

One command backs up and syncs your skills, MCP servers, hooks and
permissions across coding agents — with diff preview and rollback.

Safety rules baked in:
- `sync` is a dry run unless you pass --apply.
- Every apply first writes a timestamped backup.
- Files that look like they contain secrets are flagged, never copied
  into a shared store without an explicit --include-secrets.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

# agent name -> config locations relative to home (files or dirs)
AGENTS: dict[str, list[str]] = {
    "claude-code": [".claude/settings.json", ".claude/CLAUDE.md", ".claude/skills", ".claude/commands", ".claude/agents", ".claude/hooks"],
    "codex": [".codex/config.toml", ".codex/AGENTS.md", ".codex/skills", ".codex/prompts"],
    "cursor": [".cursor/mcp.json", ".cursor/rules", ".cursor/commands"],
    "gemini": [".gemini/settings.json", ".gemini/GEMINI.md", ".gemini/commands"],
    "opencode": [".config/opencode/opencode.json", ".config/opencode/AGENTS.md", ".config/opencode/command", ".config/opencode/agent"],
    "windsurf": [".codeium/windsurf/mcp_config.json", ".windsurf/rules"],
    "copilot": [".config/github-copilot", ".copilot"],
}

SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
SKIP_DIRS = {"node_modules", ".git", "__pycache__", "cache", "logs", "sessions", "history"}
MAX_FILE_BYTES = 2_000_000


def home() -> Path:
    return Path.home()


def store_dir() -> Path:
    return home() / ".agentdot"


def iter_files(root: Path):
    if root.is_file():
        yield root
        return
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and path.stat().st_size <= MAX_FILE_BYTES:
            yield path


def discover(base: Path | None = None) -> dict[str, list[Path]]:
    base = base or home()
    found: dict[str, list[Path]] = {}
    for agent, rels in AGENTS.items():
        files: list[Path] = []
        for rel in rels:
            files.extend(iter_files(base / rel))
        if files:
            found[agent] = files
    return found


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def has_secret(path: Path) -> bool:
    try:
        return bool(SECRET_RE.search(path.read_text(errors="ignore")))
    except OSError:
        return False


def rel_to_home(path: Path, base: Path | None = None) -> str:
    base = base or home()
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def cmd_scan(args) -> int:
    found = discover()
    if not found:
        print("No agent configs found. Looked for: " + ", ".join(AGENTS))
        return 1
    total = 0
    for agent, files in found.items():
        secrets = sum(1 for f in files if has_secret(f))
        total += len(files)
        warn = f"  ⚠ {secrets} file(s) look like they contain secrets" if secrets else ""
        print(f"{agent:<12} {len(files):>3} files{warn}")
        if args.verbose:
            for f in files:
                print(f"             {rel_to_home(f)}  #{file_hash(f)}")
    print(f"\n{len(found)} agents, {total} config files. Run `agentdot backup` to snapshot them.")
    return 0


def snapshot(label: str, base: Path | None = None, dest_root: Path | None = None,
             include_secrets: bool = False) -> Path:
    base = base or home()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = (dest_root or store_dir() / "backups") / f"{stamp}-{label}"
    manifest = {"created": stamp, "label": label, "files": []}
    for agent, files in discover(base).items():
        for f in files:
            secret = has_secret(f)
            entry = {"agent": agent, "path": rel_to_home(f, base),
                     "hash": file_hash(f), "secret": secret, "copied": False}
            if secret and not include_secrets:
                manifest["files"].append(entry)
                continue
            target = dest / rel_to_home(f, base)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
            entry["copied"] = True
            manifest["files"].append(entry)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return dest


def cmd_backup(args) -> int:
    dest = snapshot("manual", include_secrets=args.include_secrets)
    manifest = json.loads((dest / "manifest.json").read_text())
    copied = sum(1 for f in manifest["files"] if f["copied"])
    skipped = len(manifest["files"]) - copied
    print(f"Backed up {copied} files → {dest}")
    if skipped:
        print(f"Skipped {skipped} file(s) that look like secrets (use --include-secrets to force).")
    print("Undo anytime with `agentdot rollback`.")
    return 0


def latest_backup(dest_root: Path | None = None) -> Path | None:
    root = dest_root or store_dir() / "backups"
    if not root.is_dir():
        return None
    backups = sorted(p for p in root.iterdir() if (p / "manifest.json").exists())
    return backups[-1] if backups else None


def cmd_rollback(args) -> int:
    backup = latest_backup()
    if not backup:
        print("No backups yet. Run `agentdot backup` first.")
        return 1
    manifest = json.loads((backup / "manifest.json").read_text())
    changed = []
    for entry in manifest["files"]:
        if not entry["copied"]:
            continue
        src = backup / entry["path"]
        dst = home() / entry["path"]
        if not dst.exists() or file_hash(dst) != entry["hash"]:
            changed.append((src, dst, entry["path"]))
    if not changed:
        print(f"Already matches backup {backup.name}. Nothing to roll back.")
        return 0
    print(f"Rollback from {backup.name} would restore {len(changed)} file(s):")
    for _, _, rel in changed:
        print(f"  {rel}")
    if not args.apply:
        print("\nDry run. Re-run with --apply to restore.")
        return 0
    snapshot("pre-rollback")
    for src, dst, _ in changed:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    print(f"Restored {len(changed)} file(s). Pre-rollback state was backed up first.")
    return 0


def shared_skills(found: dict[str, list[Path]], base: Path) -> dict[str, dict[str, Path]]:
    """Map skill name -> {agent: SKILL.md path} for skills dirs."""
    skills: dict[str, dict[str, Path]] = {}
    for agent, files in found.items():
        for f in files:
            if f.name == "SKILL.md":
                skills.setdefault(f.parent.name, {})[agent] = f
    return skills


def cmd_sync(args) -> int:
    base = home()
    found = discover(base)
    only = getattr(args, 'only', None)
    agents_filter = getattr(args, 'agent', None)
    if agents_filter:
        found = {a: f for a, f in found.items() if a in agents_filter}
    if len(found) < 2:
        print("Need at least 2 agents with configs to sync. Run `agentdot scan`.")
        return 1
    skills = shared_skills(found, base)
    agents = sorted(found)
    plan: list[tuple[Path, Path, str]] = []  # src, dst, label
    for name, by_agent in sorted(skills.items()):
        if only and name not in only:
            continue
        # canonical copy = most recently modified
        src_agent, src = max(by_agent.items(), key=lambda kv: kv[1].stat().st_mtime)
        for agent in agents:
            if agent == src_agent:
                continue
            # only sync into agents that have a skills dir convention
            rels = [r for r in AGENTS[agent] if r.endswith("skills")]
            if not rels:
                continue
            # sync the whole skill folder, not just SKILL.md
            for src_file in iter_files(src.parent):
                dst = base / rels[0] / name / src_file.relative_to(src.parent)
                if dst.exists() and file_hash(dst) == file_hash(src_file):
                    continue
                plan.append((src_file, dst,
                             f"skill '{name}/{src_file.relative_to(src.parent)}': {src_agent} → {agent}"))
    if not plan:
        print(f"{len(agents)} agents already in sync. Nothing to do. ✓")
        return 0
    print(f"Sync plan ({len(plan)} change(s)):")
    for src, dst, label in plan:
        print(f"  {label}")
        if dst.exists() and dst.suffix in {".md", ".txt", ".json", ".toml", ".py", ".sh"}:
            diff = difflib.unified_diff(
                dst.read_text(errors="ignore").splitlines(),
                src.read_text(errors="ignore").splitlines(),
                fromfile=rel_to_home(dst), tofile=rel_to_home(src), lineterm="", n=1)
            for line in list(diff)[:12]:
                print(f"    {line}")
    if not args.apply:
        print("\nDry run — nothing changed. Re-run with --apply to sync (a backup is taken first).")
        return 0
    backup = snapshot("pre-sync")
    for src, dst, _ in plan:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    print(f"\nSynced {len(plan)} file(s). Backup: {backup.name}")
    print("Undo with `agentdot rollback --apply`.")
    return 0


def cmd_status(args) -> int:
    found = discover()
    backup = latest_backup()
    print(f"Agents found: {', '.join(sorted(found)) or 'none'}")
    print(f"Config files: {sum(len(v) for v in found.values())}")
    print(f"Latest backup: {backup.name if backup else 'none — run `agentdot backup`'}")
    return 0


def cmd_doctor(args) -> int:
    """Health check: broken skills, bad JSON, secrets, drift between agents."""
    found = discover()
    problems = 0
    for agent, files in sorted(found.items()):
        for f in files:
            if f.suffix == ".json":
                try: json.loads(f.read_text(errors="ignore"))
                except Exception: print(f"✗ {agent}: invalid JSON — {rel_to_home(f)}"); problems += 1
            if has_secret(f):
                print(f"⚠ {agent}: possible secret in {rel_to_home(f)} (skipped in backups)"); problems += 1
            if f.name == "SKILL.md":
                text = f.read_text(errors="ignore")
                if "name:" not in text[:500] and not text.startswith("#"):
                    print(f"⚠ {agent}: skill '{f.parent.name}' has no name/title — agents may not load it"); problems += 1
    skills = shared_skills(found, home())
    for name, by_agent in sorted(skills.items()):
        if only and name not in only:
            continue
        hashes = {file_hash(p) for p in by_agent.values()}
        if len(hashes) > 1:
            print(f"⚠ skill '{name}' differs across {', '.join(sorted(by_agent))} — run `agentdot sync`"); problems += 1
    if not found:
        print("No agent configs found."); return 1
    print(f"\nDoctor: {problems} issue(s) across {len(found)} agents." if problems else f"Doctor: all healthy across {len(found)} agents. ✓")
    return 0


def cmd_export(args) -> int:
    import zipfile
    dest = snapshot("export", include_secrets=False)
    out = Path(args.output or "agentdot-export.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in dest.rglob("*"):
            if f.is_file(): z.write(f, f.relative_to(dest))
    print(f"Exported setup (secrets excluded) → {out}")
    print("On the new machine: agentdot import " + str(out))
    return 0


def cmd_import(args) -> int:
    import zipfile, tempfile
    src = Path(args.bundle)
    if not src.exists():
        print(f"No such bundle: {src}"); return 1
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(src) as z: z.extractall(td)
        manifest = json.loads((Path(td) / "manifest.json").read_text())
        plan = [e for e in manifest["files"] if e["copied"]]
        print(f"Import plan ({len(plan)} files):")
        for e in plan: print(f"  {e['path']}")
        if not args.apply:
            print("\nDry run. Re-run with --apply (a backup is taken first)."); return 0
        snapshot("pre-import")
        for e in plan:
            dst = home() / e["path"]; dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(td) / e["path"], dst)
        print(f"Imported {len(plan)} files. Undo with `agentdot rollback --apply`.")
    return 0


MCP_FILES = {"cursor": ".cursor/mcp.json", "windsurf": ".codeium/windsurf/mcp_config.json",
             "gemini": ".gemini/settings.json", "claude-code": ".claude/settings.json"}


def cmd_mcp(args) -> int:
    """List MCP servers per agent and flag drift."""
    per_agent = {}
    for agent, rel in MCP_FILES.items():
        f = home() / rel
        if not f.exists(): continue
        try: data = json.loads(f.read_text(errors="ignore"))
        except Exception: print(f"✗ {agent}: invalid JSON in {rel}"); continue
        servers = data.get("mcpServers") or data.get("mcp_servers") or {}
        per_agent[agent] = sorted(servers)
        print(f"{agent:<12} {len(servers)} MCP server(s): {', '.join(sorted(servers)) or '—'}")
    all_servers = set().union(*per_agent.values()) if per_agent else set()
    for server in sorted(all_servers):
        have = [a for a, ss in per_agent.items() if server in ss]
        if len(have) < len(per_agent):
            print(f"⚠ '{server}' missing in: {', '.join(a for a in per_agent if a not in have)}")
    if not per_agent:
        print("No MCP configs found."); return 1
    return 0


def cmd_watch(args) -> int:
    """Poll configs; auto-backup whenever something changes."""
    import time
    def fingerprint():
        return {rel_to_home(f): file_hash(f) for files in discover().values() for f in files}
    print(f"Watching agent configs every {args.interval}s. Ctrl+C to stop.")
    last = fingerprint()
    try:
        while True:
            time.sleep(args.interval)
            now = fingerprint()
            if now != last:
                changed = [k for k in now if last.get(k) != now[k]]
                dest = snapshot("watch")
                print(f"Change detected ({', '.join(changed[:3])}) → backup {dest.name}")
                last = now
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


def cmd_git(args) -> int:
    """Version your setup with git inside ~/.agentdot/store."""
    import subprocess
    store = store_dir() / "store"
    store.mkdir(parents=True, exist_ok=True)
    def git(*a): return subprocess.run(["git", "-C", str(store), *a], capture_output=True, text=True)
    if not (store / ".git").exists():
        git("init"); print(f"Initialized git store at {store}")
    # copy current configs in (secrets skipped)
    for agent, files in discover().items():
        for f in files:
            if has_secret(f): continue
            dst = store / rel_to_home(f); dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
    git("add", "-A")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    r = git("commit", "-m", f"agentdot snapshot {stamp}")
    print("Committed snapshot." if r.returncode == 0 else "No changes since last snapshot.")
    print(f"History: git -C {store} log --oneline")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentdot",
        description="Backup, sync and rollback your AI agent configs across 7 coding agents.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("scan", help="find agent configs on this machine")
    p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(fn=cmd_scan)
    p = sub.add_parser("backup", help="snapshot all agent configs")
    p.add_argument("--include-secrets", action="store_true",
                   help="also copy files that look like they contain secrets")
    p.set_defaults(fn=cmd_backup)
    p = sub.add_parser("sync", help="sync skills across agents (dry run by default)")
    p.add_argument("--apply", action="store_true", help="actually write changes (backup first)")
    p.add_argument("--only", nargs="+", metavar="SKILL", help="sync only these skills")
    p.add_argument("--agent", nargs="+", metavar="AGENT", help="sync only these agents")
    p.set_defaults(fn=cmd_sync)
    p = sub.add_parser("rollback", help="restore the latest backup (dry run by default)")
    p.add_argument("--apply", action="store_true", help="actually restore files")
    p.set_defaults(fn=cmd_rollback)
    p = sub.add_parser("status", help="agents, files and latest backup")
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("doctor", help="health check: broken skills, bad JSON, secrets, drift")
    p.set_defaults(fn=cmd_doctor)
    p = sub.add_parser("export", help="zip your setup (secrets excluded) for a new machine")
    p.add_argument("-o", "--output"); p.set_defaults(fn=cmd_export)
    p = sub.add_parser("import", help="restore an exported bundle (dry run by default)")
    p.add_argument("bundle"); p.add_argument("--apply", action="store_true"); p.set_defaults(fn=cmd_import)
    p = sub.add_parser("mcp", help="list MCP servers per agent and flag drift")
    p.set_defaults(fn=cmd_mcp)
    p = sub.add_parser("watch", help="auto-backup whenever an agent config changes")
    p.add_argument("--interval", type=int, default=30); p.set_defaults(fn=cmd_watch)
    p = sub.add_parser("git", help="commit a snapshot of your setup to a local git store")
    p.set_defaults(fn=cmd_git)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
