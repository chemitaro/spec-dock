from __future__ import annotations

import errno
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.infra import experiment_store as store
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


@pytest.mark.parametrize("fault", ["file", "dir", "wrong", "dangling", "missing", "einval", "denied", "lstat"])
def test_link(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    link = created / store.LINK
    outside = world.tmp_path / "outside"
    outside.mkdir()
    (outside / "keep").write_text("untouched")
    assert world.run("experiment", "show", "exp-a")[1]["data"]["result"]["editable"]
    if fault in ("einval", "denied", "lstat"):
        original = os.readlink
        lstat = Path.lstat

        def read(path: Path, *args: Any, **kwargs: Any) -> str:
            if path == link:
                raise OSError(errno.EINVAL if fault == "einval" else errno.EACCES, "failure")
            return original(path, *args, **kwargs)

        def denied(path: Path) -> os.stat_result:
            if path == link:
                raise PermissionError
            return lstat(path)

        if fault != "lstat":
            monkeypatch.setattr(os, "readlink", read)
    else:
        link.unlink()
        if fault == "file":
            link.write_text("untouched")
        elif fault == "dir":
            link.mkdir()
        elif fault != "missing":
            link.symlink_to(outside if fault == "wrong" else outside / "missing")
    before = fingerprint(created, outside)
    if fault == "lstat":
        monkeypatch.setattr(Path, "lstat", denied)
    item = world.run("experiment", "show", "exp-a")[1]["data"]["result"]
    assert not item["editable"] and item["state"] == ("missing" if fault == "missing" else "invalid")
    assert world.run("experiment", "list")[1]["data"]["result"]["items"] == [item]
    expected = 5 if fault in ("denied", "lstat") else 3
    commands = [["diff", "exp-a"]]
    for action in ([], ["--save"], ["--discard"]):
        for flags in ([], ["--yes"]):
            commands.append(["remove", "exp-a", "--path", str(created), *action, *flags])
    for args in commands:
        code, data = world.run("experiment", *args)
        assert code == expected and not data["effects"], data
        assert data["error"]["code"] == ("EXPERIMENT_BLOCKED" if expected == 3 else "EXPERIMENT_IO_FAILED")
    if fault == "lstat":
        monkeypatch.setattr(Path, "lstat", lstat)
    assert created.exists() and fingerprint(created, outside) == before


def test_link_after_removing(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write = store.write_record
    link = created / store.LINK

    def replace(path: Path, record: store.Record) -> None:
        write(path, record)
        link.unlink()
        link.write_text("keep")

    monkeypatch.setattr(store, "write_record", replace)
    code, data = world.run("experiment", "remove", "exp-a", "--path", str(created), "--yes")
    assert code == 6 and data["error"]["code"] == "EXPERIMENT_BLOCKED"
    assert data["error"]["details"]["stage"] == "verify" and link.read_text() == "keep"
    assert [e["kind"] for e in data["effects"]] == ["experiment.removing"]
