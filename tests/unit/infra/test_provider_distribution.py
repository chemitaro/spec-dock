"""Shipped static assets match a fresh installation before dogfood cutover."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo"}
    }


def test_provider_matches_fresh_consumer_managed_assets(installed_static_consumer: Path) -> None:
    for provider, consumer in (
        ("src/spec_dock/assets/spec_dock/docs", "spec-dock/docs"),
        ("src/spec_dock/assets/install_root/.agents/skills", ".agents/skills"),
    ):
        assert _files(ROOT / provider) == _files(installed_static_consumer / consumer)
    assert not (installed_static_consumer / ".claude").exists()


def test_skill_projection_is_unredirected_regular_files(installed_static_consumer: Path) -> None:
    provider = _files(ROOT / "src/spec_dock/assets/install_root/.agents/skills")
    assert len(provider) == 4
    for relative in provider:
        path = installed_static_consumer / ".agents/skills" / relative
        chain = (path, *path.relative_to(installed_static_consumer).parents)
        assert not any((installed_static_consumer / item).is_symlink() for item in chain), path
        assert path.is_file() and path.stat().st_nlink == 1, path


def test_provider_scripts_contain_only_the_static_entrypoint_assets() -> None:
    provider = _files(ROOT / "src/spec_dock/assets/spec_dock/scripts")
    assert set(provider) == {"README.md", "spec-dock"}


def test_provider_shim_matches_the_standalone_external_console_delegator() -> None:
    assert (ROOT / "src/spec_dock/assets/spec_dock/scripts/spec-dock").read_bytes() == (
        ROOT / "src/spec_dock/shim_vnext.py"
    ).read_bytes()


def test_wheel_decision_help_and_docs(tmp_path: Path) -> None:
    """Read the candidate console and its installed files without a checkout import."""
    import hashlib
    import json
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV")}

    def run(*args: str | Path, cwd: Path = tmp_path) -> str:
        return subprocess.check_output(args, cwd=cwd, env=env, text=True)

    run("uv", "build", "--wheel", "--out-dir", tmp_path / "dist", cwd=ROOT)
    (wheel,) = (tmp_path / "dist").glob("*.whl")
    venv = tmp_path / "venv"
    run("uv", "venv", "--python", sys.executable, venv)
    bin_dir = venv / ("Scripts" if os.name == "nt" else "bin")
    run("uv", "pip", "install", "--python", bin_dir / "python", "--no-index", "--no-deps", wheel)
    console = bin_dir / ("spec-dock.exe" if os.name == "nt" else "spec-dock")
    consumer = tmp_path / "consumer"
    run("git", "init", "-q", "--initial-branch=main", consumer)
    run(console, "installation", "init", consumer, "--yes", "--json")
    for leaf in ("add", "update", "done", "snooze", "cancel", "reopen"):
        help_text = " ".join(run(console, "todo", leaf, "--help", cwd=consumer).split())
        for term in ("--by human", "--by agent", "stdin is a terminal", "--json", "--non-interactive", "--yes", "-y"):
            assert term in help_text, (leaf, term)
        assert "human, the default" not in help_text
        if leaf == "add":
            assert "spec-dock todo add --by agent --role worker --kind check" in help_text
    for leaf, terms in {
        "add": ("both humans and agents", "at least two", "--body-file", "--recommend KEY --reason TEXT"),
        "update": ("resulting decide", "replace all options", "unchanged", "--body-file", "--reason"),
        "check": ("open", "snoozed", "TODO_CONTENT_MISSING", "exit 0"),
    }.items():
        help_text = " ".join(run(console, "todo", leaf, "--help", cwd=consumer).split())
        if leaf == "add":
            assert "--clear-options" not in help_text and "--clear-recommendation" not in help_text
        if leaf == "update":
            for phrase in (
                "--clear-options removes both options and recommendation",
                "--clear-recommendation removes only the recommendation",
                "--kind alone keeps both",
                "pending",
                "collected",
                "todo update ID --kind check --clear-options",
                "--note alone",
                "task or subtask",
                "one history entry",
                "without --note",
                "--dry-run previews",
                "without saving",
            ):
                assert phrase in help_text
        for term in terms:
            assert term in help_text, (leaf, term)

    for leaf in ("add", "remove", "list", "check"):
        help_data = json.loads(run(console, "help", "dependency", leaf, "--json", cwd=consumer))
        assert ("would_change" in help_data["data"]["text"]) == (leaf in ("add", "remove"))

    assets = ROOT / "src/spec_dock/assets"
    entries = {e["path"]: e for e in json.loads((assets / "static-inventory.json").read_bytes())["files"]}
    # Unmodified consumers at 6b8c9b46b must remain eligible for a same-version refresh.
    previous = {
        ".agents/skills/spec-dock/SKILL.md": "2f30d4453e2715c8ee714c0bb0ad4fdd1c7b9f4def486bf552f19521216e3d56",
        "spec-dock/docs/reference_cli.md": "9871522f8d8410dc9d9a9175ec75ae16bab43c7b0e271415507c79d9880e0345",
    }
    for path, digest in previous.items():
        assert entries[path]["known_old_sha256"].count(digest) == 1, path
    before_clear = {
        ".agents/skills/spec-dock/SKILL.md": "4da6956edb901b0b4f4c387213794e58ef3d2f238707f690e3fc91942564896a",
        "spec-dock/docs/reference_cli.md": "48d35fba9d50bc28298771d5035d3e9235c0746398856701c1874192a05c65f6",
        "spec-dock/docs/todo.md": "4f890b4997cd10612095573858debae7e197efc0a5eaa89e9e22e7e6bbb3571b",
    }
    for path, old_digest in before_clear.items():
        assert entries[path]["known_old_sha256"].count(old_digest) == 1, path
        entry = entries[path]
        data = (consumer / path).read_bytes()
        assert data == (assets / entry["source"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        assert data == (ROOT / path).read_bytes()
        doc = data.decode()
        for term in ("todo update ID --kind check --clear-options", "--clear-recommendation", "未回収", "回収後"):
            assert term in doc, (path, term)
        for term in ("--body-file", "--option", "--recommend", "--reason", "全置換", "TODO_CONTENT_MISSING", "snoozed"):
            assert term in doc, (path, term)
        if not path.endswith("todo.md"):
            prefix = "| C65 |" if path.endswith("reference_cli.md") else "- `todo update`"
            update = next(line for line in doc.splitlines() if line.startswith(prefix))
            for term in (
                "親もサブタスクも",
                "`--note` だけ",
                "履歴に1件",
                "未指定",
                "unchanged",
                "--dry-run",
                "予定",
                "保存しません",
            ):
                assert term in update, (path, term)
        if path.endswith("reference_cli.md"):
            assert "9871522f8d8410dc9d9a9175ec75ae16bab43c7b0e271415507c79d9880e0345" in entry["known_old_sha256"]
            for row in ("C23", "C24"):
                assert "would_change" in next(line for line in doc.splitlines() if line.startswith(f"| {row} |"))
            for row, term in (("C62", "異なるキー"), ("C65", "全置換"), ("C70", "TODO_CONTENT_MISSING")):
                assert term in next(line for line in doc.splitlines() if line.startswith(f"| {row} |"))
        else:
            for term in ("背景と根拠", "各案の影響", "推奨理由", "止まる仕事", "続ける仕事", "期限", "回答後"):
                assert term in doc
    assert "--option a=JSON --option b=YAML --recommend a --reason" in (consumer / "spec-dock/docs/todo.md").read_text(
        encoding="utf-8"
    )
