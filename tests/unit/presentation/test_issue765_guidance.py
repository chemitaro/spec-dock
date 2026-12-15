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
