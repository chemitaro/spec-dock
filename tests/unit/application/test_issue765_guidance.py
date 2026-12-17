from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

import spec_dock
from spec_dock.runtime.application import version_guidance
from spec_dock.runtime.infra import version_marker

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize(
    ("payload", "package", "relation", "reason"),
    [
        (b"0.9.10\n", "0.9.10", "match", None),
        (b"0.9.9\n", "0.9.10", "checkout_older", None),
        (b"0.9.10\n", "0.9.9", "package_older", None),
        (b"0.1.123456\n", "0.9.10", "checkout_older", None),
        (b"0.9.9", "0.9.10", "undetermined", "invalid"),
        (b"1.0." + b"1" * 59 + b"\n", "0.9.10", "package_older", None),
        (b"1.0." + b"1" * 60 + b"\n", "0.9.10", "undetermined", "invalid"),
        (b"bad-secret\xff", "0.9.10", "undetermined", "invalid"),
        (None, "0.9.10", "undetermined", "missing"),
        (None, "0.0.0+unknown", "undetermined", "package_invalid"),
        (b"0.9.9\n", "0.0.0+unknown", "undetermined", "package_invalid"),
        (None, "0.9.10", "undetermined", "unsafe"),
        (b"0.9.10\n", "0.9.10", "undetermined", "unreadable"),
        (b"0.9.10\n", "0.9.10", "undetermined", "changed"),
    ],
)
@pytest.mark.parametrize("changing", [False, True])
def test_checkout_guidance(
    changing: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    payload: bytes | None,
    package: str,
    relation: str,
    reason: str | None,
) -> None:
    from spec_dock.runtime.infra import static_assets

    monkeypatch.setattr(static_assets, "package_static_assets", lambda: pytest.fail("unexpected asset scan"))
    marker = tmp_path / version_marker.VERSION_FILE
    marker.parent.mkdir(parents=True)
    (marker.parent / "other").write_text("modified")
    if payload:
        marker.write_bytes(payload)
    elif reason == "unsafe":
        marker.symlink_to("other")
    monkeypatch.setattr(spec_dock, "__version__", package)
    calls: list[Path] = []
    observe = version_marker.observe_marker
    read = os.read

    def once(root: Path) -> version_marker.MarkerObservation:
        calls.append(root)
        return observe(root)

    def inject(fd: int, size: int) -> bytes:
        assert size <= 65
        if reason == "unreadable":
            raise PermissionError("bad-secret")
        data = read(fd, size)
        if reason == "changed" and data:
            marker.unlink()
        return data

    monkeypatch.setattr(version_marker, "observe_marker", once)
    monkeypatch.setattr(os, "read", inject)
    item = version_guidance.change_guidance(tmp_path) if changing else version_guidance.read_guidance(tmp_path)
    assert calls == [tmp_path]
    if relation == "match":
        assert item is None
        return
    assert item is not None
    assert item.code == ("SPEC_DOCK_VERSION_UNVERIFIED" if reason else "SPEC_DOCK_VERSION_MISMATCH")
    assert "bad-secret" not in str(item)
    step = str(item.details["next_step"])
    assert item.details == {
        **({"location": "source"} if changing else {}),
        "target": str(tmp_path),
        "path": "spec-dock/system/spec-dock-version",
        "expected": None if reason == "package_invalid" else package,
        "actual": payload.decode().strip() if payload and reason in (None, "package_invalid") else None,
        "reason": reason,
        "relation": relation,
        "next_step": step,
    }
    if relation == "checkout_older":
        assert step.index("installation show") < step.index("installation update")
        assert all(
            part in step
            for part in (
                "凍結",
                "未確認",
                "改変",
                "--dry-run",
                "承認",
                '--backup-dir "$BACKUP" --yes',
                "物理親",
                "未使用",
                "絶対パス",
            )
        )
    else:
        assert "installation update" not in step
        if relation == "package_older" or reason == "package_invalid":
            assert 'uv tool install --reinstall "$WHEEL"' in step and "spec-dock --version" in step
        else:
            assert "installation show" in step and "権限" in step


@pytest.mark.parametrize("reading", [True, False])
def test_checkout_older_freeze_guidance(tmp_path: Path, reading: bool) -> None:
    from spec_dock.runtime.domain.installation_version import compare_versions

    version = compare_versions("0.9.18", b"0.9.17\n")
    item = version_guidance.version_diagnostic(tmp_path, version, reading=reading, can_update=True)
    for text in (item.message, str(item.details["next_step"])):
        assert "共有先に台帳がないと確認できた場合と、正常な台帳に対象行がない場合は未凍結として進める。" in text
        assert "凍結・破損・矛盾・競合・確認不能なら変更を止める。" in text
        assert "凍結・未確認" not in text
        assert ("installation show" in text) == reading
        assert ("改変" in text) == reading
        assert "承認" in text and '--backup-dir "$BACKUP" --yes' in text
