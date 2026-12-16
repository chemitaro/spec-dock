"""Protect collection, tests and teardown, including files outside the tests package."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pytest

_directory = tempfile.TemporaryDirectory(prefix="spec-dock-guard-")
_guard = Path(_directory.name)
_calls = _guard / "calls.log"
_previous = {key: os.environ.get(key) for key in ("PATH", "SPEC_DOCK_PYTEST")}
for _name in ("launchctl", "systemctl", "loginctl"):
    _script = _guard / _name
    _script.write_text(
        '#!/bin/sh\necho "${0##*/} $*" >> "${0%/*}/calls.log"\necho "BLOCKED: a test called $0" >&2\nexit 99\n',
        encoding="utf-8",
    )
    _script.chmod(0o755)
os.environ["PATH"] = f"{_guard}{os.pathsep}{os.environ.get('PATH', '')}"
os.environ["SPEC_DOCK_PYTEST"] = "1"


def pytest_configure(config: pytest.Config) -> None:
    config.add_cleanup(_restore)


def _restore() -> None:
    try:
        if _calls.exists():
            raise RuntimeError(f"tests called a real service manager:\n{_calls.read_text(encoding='utf-8')}")
    finally:
        for key, value in _previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        _directory.cleanup()
