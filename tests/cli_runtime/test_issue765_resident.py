"""A checkout marker never governs the shared dashboard or registered saves."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from spec_dock import __version__
from spec_dock.runtime.application import version_guidance
from spec_dock.runtime.infra.dashboard_server import DashboardServer
from spec_dock.runtime.infra.dashboard_store import read_server_record
from tests.cli_runtime.test_issue529_dashboard_server import Probe, _raw, _run
from tests.cli_runtime.test_issue765_reads import marker
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard_site import register, sample, write_snapshot

if TYPE_CHECKING:
    from pathlib import Path

# Frozen is an operational label only. It remains visible.
VERSIONS = {"current": __version__, "old": "0.9.16", "frozen": "0.9.16", "missing": None}


@pytest.fixture
def mixed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    state = tmp_path / "state/spec-dock"
    for name, version in VERSIONS.items():
        repo = f"github.com/o/{name}"
        register(state, repo, tmp_path / name / "catalog")
        write_snapshot(state, sample(repo))
        if version:
            marker(tmp_path / name, version)
    monkeypatch.setattr(version_guidance, "read_guidance", lambda *_: pytest.fail("checkout observation"))
    return state


def test_dashboard_visibility_and_seen(mixed: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def dashboard(*args: str):
        code, payload = _run(capsys, "dashboard", *args)
        assert code == 0 and "SPEC_DOCK_VERSION_" not in str(payload)
        return payload["data"]["result"]

    assert dashboard("hide", "o/old")["hidden"]
    server = DashboardServer(mixed, port=0, probe=Probe(None))
    server.start()
    try:
        assert read_server_record(mixed) is not None
        headers = {
            "Host": f"127.0.0.1:{server.port}",
            "Origin": f"http://127.0.0.1:{server.port}",
            "X-SpecDock-Dashboard": "1",
            "Content-Type": "application/json",
        }

        def listing():
            rows = dashboard("list")["repositories"]
            assert {r["repository"]: (r["hidden"], r["served"]) for r in rows} == {
                f"github.com/o/{name}": (name == "old", name != "old") for name in VERSIONS
            }
            status, body = _raw(server.port, "GET", "/api/v1/repositories", headers)
            assert status == 200
            visible = sorted(r["repository"] for r in json.loads(body)["repositories"])
            assert visible == ["github.com/o/current", "github.com/o/frozen", "github.com/o/missing"]
            for repo in visible:
                assert dashboard("summary", repo)["repository"] == repo
                code, data = _raw(server.port, "GET", f"/api/v1/r/{repo}/structure", headers)
                assert code == 200 and b"Doing" in data
            assert _raw(server.port, "GET", "/api/v1/r/github.com/o/old/structure", headers)[0] == 404
            return rows, visible

        baseline = listing()
        path = "/api/v1/r/github.com/o/frozen/seen"
        seen = mixed / "dashboard/seen.json"
        assert _raw(server.port, "POST", path, {**headers, "Origin": "http://evil.example"}, b"{}")[0] == 403
        assert not seen.exists()
        code, data = _raw(server.port, "POST", path, headers, b"{}")
        assert code == 200
        records = json.loads(seen.read_bytes())["repositories"]
        assert list(records) == ["github.com/o/frozen"]
        assert records["github.com/o/frozen"]["records"][0]["seen_id"] == json.loads(data)["seen_id"]
        for name in VERSIONS:
            marker(tmp_path / name, __version__)
        assert listing() == baseline
        assert not dashboard("show", "o/old")["hidden"]
    finally:
        server.stop()
    assert read_server_record(mixed) is None


@pytest.mark.parametrize("service", [False, True])
@pytest.mark.parametrize(
    ("answers", "change"),
    [
        (("1", "1"), None),
        (("1", None, "1"), None),
        ((None, "2"), None),
        (("1", "2"), "upgrade"),
        (("1", None, None), "missing"),
    ],
)
def test_package_watch(
    mixed: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    service: bool,
    answers: tuple[str | None, ...],
    change: str | None,
) -> None:
    from spec_dock.runtime.application.dashboard_commands import ServeTiming, serve
    from tests.cli_runtime.test_issue530_serve_service import _namespace
    from tests.cli_runtime.test_issue691_serve_version_missing import ServeClock

    class CheckoutClock(ServeClock):
        def wait(self, timeout: float | None = None) -> bool:
            if self.now == 1:
                marker(tmp_path / "old", __version__)
                marker(tmp_path / "current", "99.0.0")
            return super().wait(timeout)

    clock = CheckoutClock()
    checks: list[float] = []
    versions = iter(answers)

    def read() -> str | None:
        if clock.now:
            assert read_server_record(mixed) is not None
        checks.append(clock.now)
        return next(versions, answers[-1])

    def factory(*args, **kwargs):
        return DashboardServer(*args, probe=Probe(None), **kwargs)

    def run():
        return serve(
            _namespace(service=service),
            tmp_path,
            state_root=mixed,
            version_reader=read,
            server_factory=factory,
            stop=clock,
            clock=clock.read,
            timing=ServeTiming(version_check=10, tick=1),
        )

    if service and change:
        with pytest.raises(SystemExit) as ended:
            run()
        assert ended.value.code == 75
        assert checks == ([0, 10] if change == "upgrade" else [0, 10, 15])
    else:
        assert run().exit_code == 0 and clock.now == clock.stop_at
        assert checks == ([0, 10, 15, 25, 35] if answers[1] is None else [0, 10, 20, 30, 40])
    err = capsys.readouterr().err
    assert err.count("restart") == int(change is not None)
    if change and not service:
        assert ("no longer found" if change == "missing" else "2 is installed") in err
    assert read_server_record(mixed) is None


def test_registered_saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    from spec_dock.runtime.infra import canonical_scheduler_loop
    from spec_dock.runtime.infra.version_marker import VERSION_FILE
    from tests.support.canonical_repo import bare_remote, clone, git
    from tests.support.canonical_sync import SyncPair

    pair = SyncPair.create(tmp_path, monkeypatch, capsys, link=False)
    monkeypatch.setattr(version_guidance, "read_guidance", lambda *_: pytest.fail("checkout observation"))
    roots = {}
    remotes = {}
    for name, version in VERSIONS.items():
        remote = bare_remote(tmp_path / f"{name}.git")
        root = clone(remote, tmp_path / name)
        assert pair.run(root, "canonical", "link")[0] == 0
        # Registrations survive a subsequent change to the checkout version.
        if version:
            marker(root, version)
        else:
            (root / VERSION_FILE).unlink()
        if version != __version__:
            code, refused = pair.run(root, "canonical", "sync")
            assert code == 3 and refused["effects"] == []
            assert refused["error"]["details"]["actual"] == version
        pair.write(root, "draft.md", name)
        roots[name] = root
        remotes[name] = remote
    pair.advance(31)
    code, result = pair.run(pair.a, "canonical", "sync", "--registered")
    assert code == 0 and "SPEC_DOCK_VERSION_" not in str(result)
    rows = {row["catalog"]: row for row in result["data"]["catalogs"]}
    assert set(rows) == {str(pair.catalog(root)) for root in roots.values()}
    branch = "refs/heads/spec-dock/canonical"
    for name, root in roots.items():
        row = rows[str(pair.catalog(root))]
        assert row["pushed"] and row["saved_commit"] == git(remotes[name], "rev-parse", branch)
        assert git(remotes[name], "show", f"{branch}:draft.md") == name
        state = pair.state(root)
        assert state and state.last_cycle and state.last_cycle.result == "ok"
        pair.write(root, "draft.md", "updated-" + name)

    pair.write(roots["old"], "hold.md", "ghp_" + "Q" * 36)
    cycles = []

    def finite(root, *, cycle, version):
        assert root == pair.state_root and version == __version__
        for _ in range(2):
            pair.advance(31)
            cycles.append(cycle())
        return "stopped"

    monkeypatch.setattr(canonical_scheduler_loop, "run_loop", finite)
    code, result = pair.run(pair.a, "canonical", "sync", "--registered", "--loop")
    assert code == 0 and len(cycles) == 2
    for cycle in cycles:
        assert {row.catalog for row in cycle.catalogs} == set(rows)
    for name, root in roots.items():
        assert git(remotes[name], "show", f"{branch}:draft.md") == "updated-" + name
        state = pair.state(root)
        assert state and state.last_cycle and state.last_cycle.result == "ok"
        assert [(hold.path, hold.kind) for hold in state.holds] == ([("hold.md", "secret")] if name == "old" else [])
    assert not git(remotes["old"], "show", f"{branch}:hold.md", check=False)


@pytest.mark.parametrize(
    "command",
    ["canonical unregister", "dashboard service install", "dashboard service status", "dashboard service uninstall"],
)
def test_management_dispatch(mixed: Path, command: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.commands.canonical_dispatch import REPOSITORY_INDEPENDENT_HANDLERS
    from spec_dock.runtime.commands.runtime_dispatch import dispatch
    from spec_dock.runtime.presentation.command_data import DiagnosticData
    from spec_dock.runtime.presentation.envelope import OperationResult
    from tests.unit.commands.test_canonical_dispatch import _namespace

    monkeypatch.setitem(
        REPOSITORY_INDEPENDENT_HANDLERS, command, lambda *_: OperationResult(command, "succeeded", DiagnosticData(), 0)
    )
    code, out, err = dispatch(_namespace(command, mixed), mixed)
    assert code == 0 and not err and not json.loads(out)["warnings"]
