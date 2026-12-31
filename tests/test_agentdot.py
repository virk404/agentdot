import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agentdot import cli


def make_home(tmp: Path) -> Path:
    (tmp / ".claude" / "skills" / "demo").mkdir(parents=True)
    (tmp / ".claude" / "skills" / "demo" / "SKILL.md").write_text("# demo v2\n")
    (tmp / ".claude" / "settings.json").write_text('{"model": "x"}')
    (tmp / ".codex" / "skills" / "demo").mkdir(parents=True)
    (tmp / ".codex" / "skills" / "demo" / "SKILL.md").write_text("# demo v1\n")
    (tmp / ".codex" / "config.toml").write_text('api_key = "sk-FAKEFAKEFAKEFAKE1234"\n')
    return tmp


def test_discover(tmp_path):
    found = cli.discover(make_home(tmp_path))
    assert set(found) == {"claude-code", "codex"}
    assert sum(len(v) for v in found.values()) == 4


def test_secret_detection(tmp_path):
    home = make_home(tmp_path)
    assert cli.has_secret(home / ".codex" / "config.toml")
    assert not cli.has_secret(home / ".claude" / "settings.json")


def test_snapshot_skips_secrets(tmp_path):
    home = make_home(tmp_path)
    dest = cli.snapshot("test", base=home, dest_root=tmp_path / "backups")
    manifest = json.loads((dest / "manifest.json").read_text())
    by_path = {f["path"]: f for f in manifest["files"]}
    assert by_path[".codex/config.toml"]["copied"] is False
    assert by_path[".claude/settings.json"]["copied"] is True
    assert (dest / ".claude" / "settings.json").exists()
    assert not (dest / ".codex" / "config.toml").exists()


def test_sync_copies_whole_skill_folder(tmp_path, monkeypatch):
    home = make_home(tmp_path)
    (home / ".claude" / "skills" / "demo" / "scripts").mkdir()
    (home / ".claude" / "skills" / "demo" / "scripts" / "run.py").write_text("print(1)\n")
    import os, time
    newer = time.time() + 10
    os.utime(home / ".claude" / "skills" / "demo" / "SKILL.md", (newer, newer))
    monkeypatch.setattr(cli, "home", lambda: home)
    monkeypatch.setattr(cli, "store_dir", lambda: tmp_path / "store")
    class A: apply = True
    assert cli.cmd_sync(A()) == 0
    assert (home / ".codex" / "skills" / "demo" / "scripts" / "run.py").exists()
    assert (home / ".codex" / "skills" / "demo" / "SKILL.md").read_text() == "# demo v2\n"
