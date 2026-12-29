"""Exact Orca handle allowlists for dashboard answers."""

import re

_SESSION = r"orca_session_id:[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}"
_SENDER = re.compile(_SESSION + r"|term_[A-Za-z0-9_-]{1,128}")
_BOT = r"bot:[A-Za-z0-9](?:[A-Za-z0-9_. -]{0,62}[A-Za-z0-9_.-])?"
_TARGET = re.compile(_SESSION + "|" + _BOT)


def valid_sender(value: str) -> bool:
    return _SENDER.fullmatch(value) is not None


def target_problem(value: object) -> str | None:
    if value is None or value == "":
        return "no_target"
    if not isinstance(value, str) or not _TARGET.fullmatch(value):
        return "unsupported"
    return None


STATUSES = frozenset({
    "command_accepted",
    "command_failed",
    "command_timeout",
    "sender_not_configured",
    "sender_invalid",
    "no_target",
    "unsupported",
    "accepted",
    "missing",
    "launch_error",
    "rejected",
    "timeout",
    "unknown",
})
