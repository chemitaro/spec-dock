"""Notify only from the view of a committed parent, without re-reading a later revision."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.infra import todo_notification, user_config

if TYPE_CHECKING:
    from pathlib import Path


def notify_if_configured(saved: dict[str, object], config: Path | None = None) -> str | None:
    try:
        command = user_config.read_todo_notification(config)
        if command is None:
            return None
        task, derived = saved["todo"], saved["derived"]
        assert isinstance(task, dict) and isinstance(derived, dict)
        history = task["history"]
        action = history[-1]["action"]
        # A spontaneous append retains the receipt. An explicit reask retires it.
        event = {
            "added": "created",
            "reasked": "created",
            "answered": "answer_appended" if derived["collection_id"] else "answered",
            "answer_edited": "answer_edited",
        }[action]
        return todo_notification.send(
            command,
            {
                "schema": "specdock.todo-event/v1",
                "event": event,
                "repository": saved["repository"],
                "id": task["id"],
                "created_at": task["created_at"],
                "occurred_at": history[-1]["at"],
                "history_index": len(history) - 1,
                "revision": saved["revision"],
            },
        )
    except Exception:
        # A failed command never invalidates the save or authorizes a second route.
        return "command_failed"
