"""Run a single user-selected executable outside the checkout."""

from __future__ import annotations

from contextlib import suppress
import json
import os
from pathlib import Path
import signal
import subprocess


def send(command: Path, event: dict[str, object]) -> str:
    environment = {
        name: value
        for name in ("HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME")
        if (value := os.environ.get(name)) and Path(value).is_absolute()
    }
    payload = json.dumps(event, ensure_ascii=False).encode("utf-8")
    with subprocess.Popen(
        [command],
        cwd="/",
        env=environment,
        start_new_session=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        try:
            process.communicate(payload, timeout=2)
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            return "command_timeout"
        return "command_accepted" if process.returncode == 0 else "command_failed"
