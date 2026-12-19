"""The dashboard must never infer the sender from the calling terminal."""

from __future__ import annotations

import json
import stat
from typing import TYPE_CHECKING

from spec_dock.cli import main

if TYPE_CHECKING:
    from pathlib import Path

    import pytest

SESSION = "orca_session_id:01234567-ABcd-0123-4567-0123456789ab"


def test_sender(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    path = tmp_path / "state/spec-dock/dashboard/orca-sender.json"

    def run(*args: str, code: int = 0) -> None:
        assert main(["dashboard", "sender", *args, "--json"]) == code
        output = capsys.readouterr()
        assert SESSION not in output.out + output.err and "term_test" not in output.out + output.err
        if not code:
            result = json.loads(output.out)["data"]["result"]
            assert result["configured"] is ("--set" in args) and result["path"] == str(path)

    run("--clear")
    run("--set", SESSION, "--dry-run")
    assert not path.parent.exists()
    run("--set", SESSION)
    assert json.loads(path.read_bytes()) == {"sender": SESSION}
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    for args in ([], ["--set", SESSION, "--clear"], ["--set", SESSION, "--set", SESSION], ["--clear", "--clear"]):
        run(*args, code=2)
    for bad in ("", "term_", "term_" + "x" * 129, "term_test ", SESSION + "\n", "bot:abc", "term_ä"):
        run("--set", bad, code=2)
    assert json.loads(path.read_bytes()) == {"sender": SESSION}
    run("--set", "term_test")
    run("--clear", "--dry-run")
    assert json.loads(path.read_bytes()) == {"sender": "term_test"}
    run("--clear")
    assert not path.exists()
    path.parent.rmdir()
    path.parent.symlink_to(tmp_path, target_is_directory=True)
    run("--set", SESSION, code=3)
    assert not (tmp_path / path.name).exists()
