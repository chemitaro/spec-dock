"""Exercise the test launchers with a disposable account and a stand-in for Chrome."""

import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

from tests.integration import test_dashboard_todo_body, test_todo_answer_http
from tests.integration.test_dashboard_repositories import run_dashboard
from tests.integration.test_todo_consumer import Consumer, browser as consumer_browser
from tests.support import chrome
from tests.support.canonical_repo import isolate_user_state

# Register both fixtures for request.getfixturevalue after the fake account is in place.
server = test_dashboard_todo_body.server
linked = test_todo_answer_http.linked

REQUIRED = {
    "--use-mock-keychain",
    "--password-store=basic",
    "--disable-features=MacAppCodeSignClone",
    "--disable-background-networking",
    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
}


@pytest.fixture
def account(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "original home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("SSH_AUTH_SOCK", "do-not-forward")
    monkeypatch.delenv("SPEC_DOCK_CHROME_HOME", raising=False)
    return home


@pytest.mark.parametrize("route", ["consumer", "server", "linked", "repositories"])
def test_node_launch(
    route: str, account: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    root = tmp_path / "home"
    root.mkdir()
    fake = tmp_path / "fake-chrome"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import json, os, pathlib, sys\n"
        "profile, = [pathlib.Path(a.split('=', 1)[1]) for a in sys.argv if a.startswith('--user-data-dir=')]\n"
        "assert profile.is_dir() and not any(profile.iterdir())\n"
        "assert 'SSH_AUTH_SOCK' not in os.environ and 'SPEC_DOCK_CHROME_HOME' not in os.environ\n"
        "launch = pathlib.Path(__file__).with_name('launch')\n"
        "launch.write_text(json.dumps([os.environ['HOME'], str(profile), sys.argv]))\n"
    )
    fake.chmod(0o755)
    monkeypatch.setattr(chrome, "executable", lambda: str(fake))
    if route == "consumer":
        cli = root / "cli"
        cli.write_text(
            f"#!{sys.executable}\n"
            "import json, os\n"
            "assert 'SPEC_DOCK_CHROME_HOME' not in os.environ\n"
            "print(json.dumps({'data': {'result': {'home': os.environ['HOME']}}}))\n"
        )
        cli.chmod(0o755)
        consumer = Consumer(root, (cli, cli))
        monkeypatch.setenv("HOME", str(root))
        assert consumer.call(root)["home"] == str(root)
        with pytest.raises(subprocess.CalledProcessError):
            consumer_browser(consumer, "http://127.0.0.1", "t-aaaa", 390)
        assert consumer.call(root)["home"] == str(root)
        # Even with Chrome's HOME, the guard must record a rejected invocation only inside the fixture.
        stub = root / "gh"
        assert subprocess.run([stub], env={"HOME": str(account)}).returncode == 1
        assert (root / "requests").read_text().strip() == str(stub)
    elif route == "repositories":
        with pytest.raises(subprocess.CalledProcessError):
            run_dashboard(tmp_path, monkeypatch, 1, "screens")
    else:
        # Resolve the fixture after setting the fake account. WriteWorld.create changes HOME.
        _, dashboard = request.getfixturevalue(route)
        with pytest.raises(subprocess.CalledProcessError):
            test_dashboard_todo_body.browser(dashboard, "old", None)
    assert os.environ["HOME"] == str(root)
    assert "SPEC_DOCK_CHROME_HOME" not in os.environ
    home, profile, args = json.loads((tmp_path / "launch").read_text())
    assert args[0] == str(fake)
    assert home == str(account)
    assert Path(profile).parent == root and not Path(profile).exists()
    assert REQUIRED <= set(args)
    if route == "repositories":
        assert {"--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1"} <= set(args)
    else:
        assert "--remote-debugging-pipe" in args
    assert "--allow-file-access-from-files" not in args
    assert not list(account.iterdir())


def test_playwright_launch(account: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = os.environ["HOME"]
    isolated = isolate_user_state(monkeypatch, tmp_path)
    pw = Mock()
    with (
        pytest.raises(RuntimeError, match="scenario failed"),
        chrome.playwright_chrome(pw, home, channel="chrome") as app,
    ):
        assert os.environ["HOME"] == str(isolated)
        assert app is pw.chromium.launch.return_value
        options = pw.chromium.launch.call_args.kwargs
        assert options["env"]["HOME"] == str(account)
        assert options["env"]["XDG_CONFIG_HOME"] == str(isolated / ".config")
        assert "SSH_AUTH_SOCK" not in options["env"]
        assert REQUIRED <= set(options["args"])
        raise RuntimeError("scenario failed")
    app.new_browser_cdp_session.return_value.send.assert_called_once_with("Browser.close")
    assert os.environ["HOME"] == str(isolated)


def test_reject_capturing_home_after_isolation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    isolate_user_state(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="original HOME"):
        chrome.node_env(os.environ["HOME"], os.environ)
