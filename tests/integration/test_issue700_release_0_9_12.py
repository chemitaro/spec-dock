"""SpecDock 0.9.12 release and upgrade coverage (iss-00700)."""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SCAFFOLD = ROOT / "src/spec_dock/assets/spec_dock"


def test_the_version_is_0_9_12_in_every_place() -> None:
    project = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text("utf-8"), re.M)
    assert project is not None and project.group(1) == "0.9.12"
    locked = re.search(
        r'\[\[package\]\]\nname = "spec-dock"\nversion = "([^"]+)"', (ROOT / "uv.lock").read_text("utf-8")
    )
    assert locked is not None and locked.group(1) == "0.9.12"
    assert (SCAFFOLD / "system/spec-dock-version").read_bytes() == b"0.9.12\n"
    assert (ROOT / "spec-dock/system/spec-dock-version").read_bytes() == b"0.9.12\n"
