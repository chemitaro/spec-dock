"""Filename bytes in installation update output must survive as safe display text."""

import json
import os

import pytest

from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult, render_json_v2, render_text


@pytest.mark.parametrize("mode", ["json", "text"])
@pytest.mark.parametrize("phase", ["planned", "succeeded", "partial", "failed"])
def test_update_filename_bytes_after_redaction(mode, phase) -> None:
    path = os.fsdecode(b"/external/\xffghp_fakecredential/\x80saved")
    display = r"/external/\xff[redacted]/\x80saved"
    if phase == "failed":
        error = Diagnostic(
            "PRECONDITION_FAILED", f"cannot verify protected root {path}. Restore access to the root", {}
        )
        result = OperationResult("installation update", phase, FamilyData("installation", {}), 3, error=error)
    else:
        result = OperationResult(
            "installation update",
            phase,
            FamilyData("installation", {"backup_path": path}),
            6 if phase == "partial" else 0,
            error=Diagnostic("INSTALLATION_INCOMPLETE", "inspect backup", {}) if phase == "partial" else None,
            effects=(Effect("backup", "unknown" if phase == "partial" else phase, path),),
        )
    if mode == "json":
        wire = render_json_v2(result).encode("utf-8", "surrogateescape")
        assert b"fakecredential" not in wire
        payload = json.loads(wire.decode("utf-8"))
        if phase == "failed":
            assert display in payload["error"]["message"]
            assert "Restore access" in payload["error"]["message"]
            assert payload["error"]["details"]["redacted"] is True
        else:
            assert payload["data"]["result"]["backup_path"] == display
            assert payload["effects"][0]["target"] == display
    else:
        stdout, stderr = render_text(result)
        (stdout + stderr).encode("utf-8")
        assert "fakecredential" not in stdout + stderr
        if phase == "failed":
            assert display in stderr and "Restore access" in stderr
        else:
            assert json.dumps(display) in stdout
            assert f"target={display}" in stdout
