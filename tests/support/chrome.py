"""Pass only the pre-isolation HOME to Chrome, never the pre-isolation environment."""

from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping


def executable() -> str:
    # Fake launches replace this resolver entirely, so they cannot fall back to installed Chrome.
    return (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    )


def node_version(node: str) -> int:
    env = {"HOME": os.environ["HOME"], "PATH": os.environ["PATH"]}
    return int(subprocess.check_output([node, "-v"], env=env)[1:].split(b".")[0])


def chrome_env(home: str, isolated: Mapping[str, str]) -> dict[str, str]:
    if not Path(home).is_absolute() or Path(home).resolve() == Path(isolated["HOME"]).resolve():
        raise ValueError("Chrome needs the original HOME and a separate test HOME")
    keys = ("PATH", "TMPDIR", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "LANG", "LC_ALL", "TZ")
    return {"HOME": home, **{key: isolated[key] for key in keys if key in isolated}}


def node_env(home: str, isolated: Mapping[str, str]) -> dict[str, str]:
    # Node creates the disposable profile in the test HOME. Only its Chrome child switches HOME.
    env = chrome_env(home, isolated)
    env["SPEC_DOCK_CHROME_HOME"] = env["HOME"]
    env["HOME"] = isolated["HOME"]
    for key in ("TODO_SHOTS", "TODO_CAPTURE", "SPECDOCK_SHOT", "TODO_TIMEOUT_MS", "TODO_CLOSE_MS"):
        if key in isolated:
            env[key] = isolated[key]
    return env


@contextmanager
def playwright_chrome(pw: Any, home: str, **options: object) -> Iterator[Any]:
    # Non-persistent launch supplies its own fresh --user-data-dir and private debugging pipe.
    browser = pw.chromium.launch(
        **options,
        env=chrome_env(home, os.environ),
        args=[
            "--disable-features=MacAppCodeSignClone",
            "--use-mock-keychain",
            "--password-store=basic",
            "--disable-background-networking",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
        ],
    )
    cdp = browser.new_browser_cdp_session()
    try:
        yield browser
    finally:
        cdp.send("Browser.close")
