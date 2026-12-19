"""One bounded, non-interactive handoff to the local Orca CLI."""

from contextlib import suppress
import os
from pathlib import Path
import signal
import subprocess


def send(sender: str, target: str, repository: str, task: str, url: str) -> str:
    denied = False
    for directory in os.get_exec_path():
        if not Path(directory).is_absolute():
            continue
        candidate = Path(directory) / "orca"
        try:
            candidate.stat()
        except FileNotFoundError:
            continue
        except OSError:
            denied = True
            continue
        if candidate.is_file() and os.access(candidate, os.X_OK):
            break
        denied = True
    else:
        return "launch_error" if denied else "missing"

    argv = [
        "orca",
        "orchestration",
        "send",
        "--environment",
        "local",
        "--from",
        sender,
        "--to",
        target,
        "--type",
        "handoff",
        "--subject",
        "【SpecDock Dashboard】本人の回答を中継しました",
        "--body",
        f"SpecDock Dashboard が本人の回答を中継しました。{repository} {task} の最新の回答を確認してください。 {url}",
    ]
    try:
        process = subprocess.Popen(
            argv,
            executable=candidate,
            cwd="/",
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return "launch_error"
    try:
        return "accepted" if process.wait(timeout=2) == 0 else "rejected"
    except subprocess.TimeoutExpired:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        return "timeout"
