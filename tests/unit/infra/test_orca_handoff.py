from __future__ import annotations

import json
import os
import sys
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.domain.answer_notification import target_problem, valid_sender
from spec_dock.runtime.infra.answer_state import (
    SENDER,
    configure_sender,
    notification_status,
    read_sender,
    record_notification,
)
from spec_dock.runtime.infra.orca_handoff import send

if TYPE_CHECKING:
    from pathlib import Path

SESSION = "orca_session_id:01234567-89aB-cDeF-0123-456789abcdef"


def test_handles() -> None:
    value: object
    for value in (SESSION, "bot:1", "bot:X._-" + "a" * 60, "bot:Example Team", "bot:A " + "b" * 62):
        assert target_problem(value) is None
    for value in (None, ""):
        assert target_problem(value) == "no_target"
    for value in (
        "bot:",
        "bot:_x",
        "bot:" + "x" * 65,
        "bot:A " + "b" * 63,
        "bot: Example",
        "bot:Example ",
        "bot:Example\nTeam",
        "bot:Example\r",
        "bot:Example\tTeam",
        "bot:Example\x1bTeam",
        "bot:Example --to bot:other",
        SESSION + "\n",
        " bot:a",
        "bot:ß",
        "bot:a,b",
        "run:r",
        "dispatch:1",
        "term_1",
        1,
    ):
        assert target_problem(value) == "unsupported"
    assert valid_sender(SESSION) and valid_sender("term_" + "x" * 128)


def test_private_state_survives_restrictive_umask(tmp_path: Path) -> None:
    revision = "a" * 64
    previous = os.umask(0o277)
    try:
        configure_sender(tmp_path, SESSION)
        record_notification(tmp_path, revision, "accepted")
    finally:
        os.umask(previous)
    assert read_sender(tmp_path) == SESSION
    assert notification_status(tmp_path, revision) == "accepted"


def test_invalid_sender(tmp_path: Path) -> None:
    path = tmp_path / SENDER
    assert read_sender(tmp_path) is None
    configure_sender(tmp_path, SESSION)
    assert read_sender(tmp_path) == SESSION
    for content in ("{", '{"sender":"term_a","sender":"term_b"}', '{"sender":"bot:a"}', '{"sender":"term_a","x":1}'):
        path.write_text(content)
        with pytest.raises(ValueError):
            read_sender(tmp_path)
    configure_sender(tmp_path, SESSION)
    for mode in (0, 0o644):
        path.chmod(mode)
        with pytest.raises(OSError):
            read_sender(tmp_path)
    path.chmod(0o600)
    target = path.rename(tmp_path / "other")
    path.symlink_to(target)
    with pytest.raises(OSError):
        read_sender(tmp_path)


def test_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", ".::relative")
    stub = tmp_path / "orca"
    log = tmp_path / "log"
    url = "http://127.0.0.1:2345/r/github.com/o/r/todos/t-0001"

    def invoke() -> str:
        return send("term_test", SESSION, "github.com/o/r", "t-0001", url)

    stub.write_text(
        f"#!{sys.executable}\nimport sys, json, os\nopen({str(log)!r}, 'w').write(json.dumps([os.getcwd(), *sys.argv[1:]]))\n"
    )
    stub.chmod(0o700)
    assert invoke() == "missing" and not log.exists()
    monkeypatch.setenv("PATH", str(tmp_path))
    assert invoke() == "accepted"
    expected = [
        "/",
        "orchestration",
        "send",
        "--environment",
        "local",
        "--from",
        "term_test",
        "--to",
        SESSION,
        "--type",
        "handoff",
        "--subject",
        "【SpecDock Dashboard】本人の回答を中継しました",
        "--body",
        "SpecDock Dashboard が本人の回答を中継しました。github.com/o/r t-0001 の最新の回答を確認してください。 " + url,
    ]
    assert json.loads(log.read_text()) == expected
    stub.chmod(0o600)
    assert invoke() == "launch_error"
    log.unlink()
    stub.write_text(
        f"#!{sys.executable}\nimport sys, json, os\n"
        f"with open({str(log)!r}, 'a') as out:\n"
        "    print(json.dumps([os.getcwd(), *sys.argv[1:]]), file=out)\n"
        "sys.exit(7)\n"
    )
    stub.chmod(0o700)
    assert invoke() == "rejected"
    assert [json.loads(line) for line in log.read_text().splitlines()] == [expected]
    stub.write_text(f"#!/bin/sh\necho $$ > {log}\n/bin/sleep 30\n")
    assert invoke() == "timeout"
    with pytest.raises(ProcessLookupError):
        os.kill(int(log.read_text()), 0)


def test_sender_root_link(tmp_path: Path) -> None:
    root = tmp_path / "root"
    real = tmp_path / "real"
    configure_sender(real, SESSION)
    root.symlink_to(real, target_is_directory=True)
    with pytest.raises(OSError):
        read_sender(root)
    with pytest.raises(OSError):
        configure_sender(root, None)
    assert read_sender(real) == SESSION
