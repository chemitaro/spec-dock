import os
from pathlib import Path

import pytest

from spec_dock.runtime.infra.version_marker import observe_marker

MARKER = "spec-dock/system/spec-dock-version"


@pytest.mark.parametrize("size", [0, 7, 64, 65, 1000000])
def test_short_reads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, size: int) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    path.write_bytes(b"x" * size)
    read = os.read
    total = 0

    def short(fd: int, count: int) -> bytes:
        nonlocal total
        assert 0 < count <= 65 - total
        data = read(fd, min(count, 3))
        total += len(data)
        return data

    monkeypatch.setattr(os, "read", short)
    result = observe_marker(tmp_path)
    assert total == min(size, 65)
    if size > 64:
        assert result.reason == "invalid" and result.snapshot is None
    else:
        assert result.snapshot and result.snapshot.payload == b"x" * size


@pytest.mark.parametrize("level", [0, 1, 2])
@pytest.mark.parametrize("kind", ["missing", "link", "broken", "wrong"])
def test_components(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, level: int) -> None:
    path = tmp_path.joinpath(*Path(MARKER).parts[: level + 1])
    path.parent.mkdir(parents=True, exist_ok=True)
    if kind in ("link", "broken"):
        dest = tmp_path / "other"
        if kind == "link":
            dest.write_bytes(b"1.0.0\n")
        path.symlink_to(dest)
    elif kind == "wrong":
        if level == 2:
            path.mkdir()
        else:
            path.touch()
    monkeypatch.setattr(os, "read", lambda *_: pytest.fail("unsafe read"))
    assert observe_marker(tmp_path).reason == ("missing" if kind == "missing" else "unsafe")


@pytest.mark.parametrize("kind", ["fifo", "hardlink", "io", "denied", "replace", "edit", "parent", "remove", "appear"])
def test_injected_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    if kind == "fifo":
        os.mkfifo(path)
    elif kind == "appear":
        original = os.stat

        def probe(name, *args, **kwargs):
            try:
                return original(name, *args, **kwargs)
            except FileNotFoundError:
                if name == path.name:
                    path.touch()
                raise

        monkeypatch.setattr(os, "stat", probe)
    else:
        path.write_bytes(b"1.0.0\n")
        if kind == "hardlink":
            os.link(path, tmp_path / "another")
    read = os.read

    def inject(fd: int, count: int) -> bytes:
        assert kind not in ("fifo", "hardlink")
        if kind == "io":
            raise OSError
        if kind == "denied":
            raise PermissionError
        data = read(fd, count)
        if count == 65:
            if kind == "replace":
                other = tmp_path / "new"
                other.write_bytes(data)
                other.replace(path)
            if kind == "parent":
                path.parent.rename(tmp_path / "old")
                path.parent.mkdir()
                path.write_bytes(data)
            if kind == "remove":
                path.unlink()
            if kind == "edit":
                path.write_bytes(b"new")
        return data

    monkeypatch.setattr(os, "read", inject)
    result = observe_marker(tmp_path)
    assert result.snapshot is None
    assert result.reason == {"fifo": "unsafe", "hardlink": "unsafe", "io": "unreadable", "denied": "unreadable"}.get(
        kind, "changed"
    )
    if kind == "denied":
        assert isinstance(result.error, PermissionError)


def test_swap_before_open(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    path.write_bytes(b"1.0.0\n")
    replacement = tmp_path / "replacement"
    replacement.write_bytes(path.read_bytes())
    original = os.open

    def swap(name, flags, **kwargs):
        if name == path.name:
            replacement.replace(path)
        return original(name, flags, **kwargs)

    monkeypatch.setattr(os, "open", swap)
    monkeypatch.setattr(os, "read", lambda *_: pytest.fail("replacement read"))
    assert observe_marker(tmp_path).reason == "changed"
