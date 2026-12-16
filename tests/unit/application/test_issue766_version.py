import json
from pathlib import Path

import pytest

from spec_dock.runtime.application import version_guidance as guidance
from spec_dock.runtime.domain.installation_version import compare_versions
from spec_dock.runtime.presentation.command_data import DiagnosticData, FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, render_json_v2, render_text


@pytest.mark.parametrize("location", ["source", "bootstrap", "remove", "commit", "after_checkout"])
@pytest.mark.parametrize("payload", [b"0.9.9\n", b"0.9.11\n", b"bad-secret"])
@pytest.mark.parametrize(
    "name",
    [
        "a b'c",
        "a\nb",
        "a\udcff",
        *[
            f"{key}=sensitive-value"
            for key in (
                "token",
                "access_token",
                "CLIENT-SECRET",
                "api_key",
                "authorization",
                "cookie",
                "password",
                "secret",
            )
        ],
    ],
)
def test_stop(location: str, payload: bytes, name: str) -> None:
    oid = "a" * 40 if location in ("commit", "after_checkout") else None
    item = guidance.version_diagnostic(
        Path("/tmp") / name, compare_versions("0.9.10", payload), location=location, commit=oid
    )
    partial = location == "after_checkout"
    effects = (Effect("checkout", "succeeded", "main"), Effect("publish", "planned", None)) if partial else ()
    warning = Diagnostic("OLD", "warning", {})
    result = guidance.version_stop("work start", item, data=DiagnosticData(), effects=effects, warnings=(warning,))
    raw = render_json_v2(result)
    out = json.loads(raw.encode())
    assert out["warnings"][0]["code"] == "OLD"
    assert (out["status"], out["exit_code"]) == (("partial", 6) if partial else ("failed", 3))
    assert [e["status"] for e in out["effects"]] == (["succeeded", "not_attempted"] if partial else [])
    details = out["error"]["details"]
    assert details["location"] == location and details.get("commit") == oid
    step = details["next_step"]
    assert out["recovery"] == {"instructions": [step], "can_resume": False, "can_rollback": False}
    _, err = render_text(result)
    assert len(err.splitlines()) == 2 and err.count(step) == 1 and f"location={location}" in err
    assert "bad-secret" not in raw + err and "sensitive-value" not in raw + err
    if name != "a b'c":
        assert "ROOT" in err
    if oid:
        assert oid in err and "installation update" not in err
    if location == "commit":
        assert ("ls-tree" if payload == b"bad-secret" else "show") in step
    if partial:
        assert "HEAD" in step and "再送" in step
    if location == "remove":
        assert "保存" in step


@pytest.mark.parametrize(("operation", "action"), [("create", "add"), ("remove", "unlock")])
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("token=sensitive-value", "[redacted]"),
        ("normal", "/tmp/normal/next"),
        ("a\udcff", r"/tmp/a\xff/next"),
        ("\udcffghp_sensitivevalue", r"/tmp/\xff[redacted]/next"),
    ],
)
def test_partial_worktree(operation: str, action: str, name: str, expected: str) -> None:
    root = Path("/tmp") / name / "next"
    diagnostic = guidance.version_diagnostic(
        root, compare_versions("0.9.10", "missing"), location="remove" if action == "unlock" else "after_checkout"
    )
    result = guidance.version_stop(
        f"worktree {operation}",
        diagnostic,
        data=FamilyData("worktree", {"path": str(root), "changed": True}),
        effects=(
            Effect(f"git.worktree.{action}", "succeeded", str(root)),
            Effect("git.worktree.remove", "planned", str(root)),
        ),
    )
    raw = render_json_v2(result)
    stdout, stderr = render_text(result)
    assert b"sensitive-value" not in (raw + stdout + stderr).encode()
    out = json.loads(raw)
    assert out["exit_code"] == 6 and out["status"] == "partial"
    assert out["data"]["result"]["path"] == expected
    assert [e["target"] for e in out["effects"]] == [expected, expected]
    assert [e["status"] for e in out["effects"]] == ["succeeded", "not_attempted"]
    assert "再送" in out["recovery"]["instructions"][0]


@pytest.mark.parametrize("as_json", [True, False])
@pytest.mark.parametrize("name", ["secret=sensitive-value", "name\udcff"])
@pytest.mark.parametrize("command", ["worktree remove", "worktree create", "work start", "branch switch"])
def test_partial_output(command: str, name: str, as_json: bool) -> None:
    from spec_dock.runtime.application.branch_operations import BranchData
    from spec_dock.runtime.application.work_start import StartData

    data: object
    if command == "work start":
        data = StartData("iss-00766", False, name, name, None)
    elif command == "branch switch":
        data = BranchData({"name": name, "switched": True})
    else:
        data = FamilyData("worktree", {"branch": name, "path": "/tmp/next", "observed": {"branch": name}})
    diagnostic = guidance.version_diagnostic(
        Path("/tmp/next"), compare_versions("0.9.10", "missing"), location="source"
    )
    result = guidance.version_stop(command, diagnostic, data=data, effects=(Effect("git.checkout", "succeeded", name),))
    raw = render_json_v2(result) if as_json else "".join(render_text(result))
    assert b"sensitive-value" not in raw.encode()
    assert type(result.data) is type(data)
    expected = "[redacted]" if name.startswith("secret") else r"name\xff"
    if as_json:
        out = json.loads(raw)
        assert out["effects"][0]["target"] == expected
        payload = out["data"]
        if command == "work start":
            assert payload["branch_before"] == payload["branch_after"] == expected
        elif command == "branch switch":
            assert payload["result"]["name"] == expected
        else:
            assert payload["result"]["branch"] == payload["result"]["observed"]["branch"] == expected
    else:
        assert "status=succeeded" in raw and "再送" in raw
