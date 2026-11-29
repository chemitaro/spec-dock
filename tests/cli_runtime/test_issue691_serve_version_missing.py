"""Dashboard serve rechecks package availability after a missing version read (iss-00691)."""

from __future__ import annotations

import argparse
import json
import threading
from typing import TYPE_CHECKING
from urllib.request import ProxyHandler, build_opener

import pytest

from spec_dock.runtime.application.dashboard_commands import ServeTiming, serve
from spec_dock.runtime.infra.dashboard_files import read_server_url
from spec_dock.runtime.infra.dashboard_store import read_server_record
from tests.support.canonical_repo import isolate_user_state

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from spec_dock.runtime.presentation.envelope import OperationResult

NOTICE = "dashboard: spec-dock is no longer found where this server started; restart"


class ServeClock(threading.Event):
    """Advance the test clock on each wait and bound a run that never exits."""

    now = 0.0
    stop_at = 41.0

    def read(self) -> float:
        return self.now

    def wait(self, timeout: float | None = None) -> bool:
        assert timeout is not None
        self.now += timeout
        return self.is_set() or self.now >= self.stop_at


@pytest.fixture
def state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    isolate_user_state(monkeypatch, tmp_path)
    return tmp_path / "state"


def _serve(
    state: Path, clock: ServeClock, version: Callable[[], str | None], *, service: bool = True
) -> OperationResult[object]:
    namespace = argparse.Namespace(
        command_path="dashboard serve", project=None, timeout=5, port=0, tailscale=False, service=service
    )
    return serve(
        namespace,
        state.parent,
        state_root=state,
        timing=ServeTiming(version_check=10, tick=1),
        version_reader=version,
        clock=clock.read,
        stop=clock,
    )


def test_service_exits_75_after_confirmed_package_disappearance(state: Path) -> None:
    clock = ServeClock()
    checked_at: list[float] = []

    def version() -> str | None:
        if clock.now == 0:
            return "0.9.10"
        assert read_server_record(state) is not None
        checked_at.append(clock.now)
        return None

    with pytest.raises(SystemExit) as ended:
        _serve(state, clock, version)

    assert ended.value.code == 75
    assert checked_at == [10, 15]
    assert read_server_record(state) is None


@pytest.mark.parametrize(
    ("versions", "expected_checks"),
    [(("1", "2"), [0, 10]), (("1", None, "2"), [0, 10, 15])],
    ids=["direct-change", "change-on-confirmation"],
)
def test_service_exits_75_as_soon_as_it_reads_a_different_version(
    state: Path, versions: tuple[str | None, ...], expected_checks: list[float]
) -> None:
    clock = ServeClock()
    answers = iter(versions)
    checked_at: list[float] = []

    def version() -> str | None:
        checked_at.append(clock.now)
        return next(answers, versions[-1])

    with pytest.raises(SystemExit) as ended:
        _serve(state, clock, version)

    assert ended.value.code == 75
    assert clock.now == expected_checks[-1]
    assert checked_at == expected_checks
    assert read_server_record(state) is None


def test_service_keeps_running_when_the_same_version_returns_on_confirmation(state: Path) -> None:
    clock = ServeClock()
    checked_at: list[float] = []

    def version() -> str | None:
        checked_at.append(clock.now)
        return None if clock.now == 10 else "1"

    assert _serve(state, clock, version).exit_code == 0
    assert checked_at == [0, 10, 15, 25, 35]
    assert read_server_record(state) is None


@pytest.mark.parametrize("service", [False, True], ids=["foreground", "service"])
def test_serve_keeps_running_without_a_starting_version(
    state: Path, service: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    clock = ServeClock()

    assert _serve(state, clock, lambda: None, service=service).exit_code == 0
    assert clock.now == 41
    assert NOTICE not in capsys.readouterr().err
    assert read_server_record(state) is None


def test_foreground_notifies_once_and_reports_missing_until_the_started_version_returns(
    state: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clock = ServeClock()
    clock.stop_at = 51
    opener = build_opener(ProxyHandler({}))
    versions_seen: dict[float, tuple[str | None, bool]] = {}

    def version() -> str | None:
        if clock.now == 0:
            return "0.5.0"
        local = read_server_url(state)
        assert local is not None
        with opener.open(local + "api/v1/repositories", timeout=5) as response:
            server = json.load(response)["server"]
        versions_seen[clock.now] = (server["installed_version"], server["restart_required"])
        return "0.5.0" if clock.now >= 35 else None

    assert _serve(state, clock, version, service=False).exit_code == 0
    assert versions_seen == {
        10: ("0.5.0", False),
        15: ("0.5.0", False),
        25: (None, True),
        35: (None, True),
        45: ("0.5.0", False),
    }
    assert capsys.readouterr().err.count(NOTICE) == 1
