from __future__ import annotations

import json
from pathlib import Path
import shlex

import pytest

from spec_dock.runtime.application.version_guidance import version_diagnostic
from spec_dock.runtime.domain.installation_version import compare_versions
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import OperationResult, render_json_v2, render_text


@pytest.mark.parametrize("command", ["scope render", "scope show"])
@pytest.mark.parametrize(
    "name",
    ["a 'b\" \\ $(false);$HOME", "line\nbreak", "a\u2028b", "ghp_fakecredential", "repo-BEARER", "hidden\u200bpath"],
)
@pytest.mark.parametrize(
    "package,marker", [("1.0.0", b"0.9.9\n"), ("0.9.9", b"1.0.0\n"), ("unknown", b"1.0.0\n"), ("1.0.0", b"bad-secret")]
)
def test_checkout_warning(command: str, name: str, package: str, marker: bytes) -> None:
    root = Path("/tmp") / name
    warning = version_diagnostic(root, compare_versions(package, marker), reading=True)
    result = OperationResult(command, "succeeded", FamilyData("scope", {"html": "<html/>"}), 0, warnings=(warning,))
    out, err = render_text(result)
    if command == "scope render":
        assert out == "<html/>"
    assert err.splitlines() == [f"warning [{warning.code}] {warning.message}"]
    encoded = render_json_v2(result)
    [item] = json.loads(encoded)["warnings"]
    assert item["message"] == warning.message and item["details"]["next_step"] in err
    assert "bad-secret" not in encoded + err
    if name.startswith("a "):
        assert shlex.split(err.split("target=", 1)[1].split(" package=", 1)[0]) == [str(root)]
        for part in err.split("--target ")[1:]:
            assert shlex.split(part.split(" --", 1)[0]) == [str(root)]
    else:
        assert 'target="$ROOT"' in err and "ROOT に別途設定" in err
        if name.startswith("ghp"):
            assert name not in encoded + err


@pytest.mark.parametrize("marker", ["missing", b"0.9.9\n", b"1.0.1\n"])
def test_non_utf8_checkout_warning_is_utf8_json(marker) -> None:
    import os

    root = Path(os.fsdecode(b"/tmp/repo-\xff-\x80"))
    warning = version_diagnostic(root, compare_versions("1.0.0", marker), reading=True)
    result = OperationResult(
        "dashboard show", "succeeded", FamilyData("dashboard", {"hidden": False}), 0, warnings=(warning,)
    )
    wire = render_json_v2(result).encode("utf-8", "surrogateescape")
    value = json.loads(wire.decode("utf-8"))
    [notice] = value["warnings"]
    assert notice["details"]["target"] == r"/tmp/repo-\xff-\x80"
    assert 'target="$ROOT"' in notice["message"]
    assert "repo-" not in notice["message"]


@pytest.mark.parametrize("byte", [b"\xff", b"\x80"])
@pytest.mark.parametrize("marker", ["missing", b"0.9.9\n", b"1.0.1\n"])
def test_redact_before_displaying_filename_bytes(byte: bytes, marker) -> None:
    import os

    root = Path(os.fsdecode(b"/tmp/repo-" + byte + b"ghp_fakecredential"))
    warning = version_diagnostic(root, compare_versions("1.0.0", marker), reading=True)
    result = OperationResult("dashboard show", "succeeded", FamilyData("dashboard", {}), 0, warnings=(warning,))
    wire = render_json_v2(result).encode("utf-8")
    assert b"fakecredential" not in wire
    [notice] = json.loads(wire.decode("utf-8"))["warnings"]
    assert notice["details"]["target"] == f"/tmp/repo-\\x{byte.hex()}[redacted]"
    assert 'target="$ROOT"' in notice["message"]
    assert notice["details"]["redacted"] is True
    assert notice["details"]["redaction_reasons"] == ["credential"]
    assert "fakecredential" not in render_text(result)[1]
