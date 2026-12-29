"""Canonical-mode routing tables; dispatch() consults them at its single mode branch."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path

from spec_dock.runtime.application.canonical_artifact_write import create_artifact
from spec_dock.runtime.application.canonical_branches import branch_operation
from spec_dock.runtime.application.canonical_check import check_canonical_commit
from spec_dock.runtime.application.canonical_dependency_write import mutate_dependency
from spec_dock.runtime.application.canonical_hold import run_canonical_accept, run_canonical_restore
from spec_dock.runtime.application.canonical_link import run_canonical_link
from spec_dock.runtime.application.canonical_pause import pause_work
from spec_dock.runtime.application.canonical_remove import run_canonical_remove
from spec_dock.runtime.application.canonical_resume import run_canonical_resume
from spec_dock.runtime.application.canonical_scope_change import delete_scope, edit_scope, lifecycle_scope, move_scope
from spec_dock.runtime.application.canonical_scope_check import check_scope
from spec_dock.runtime.application.canonical_scope_create import create_scope, import_scope
from spec_dock.runtime.application.canonical_scope_read import (
    clear_active,
    list_scope,
    query_artifact,
    query_dependencies,
    set_active,
    show_active,
    show_scope,
)
from spec_dock.runtime.application.canonical_scope_render import render_scope_command
from spec_dock.runtime.application.canonical_status import run_canonical_status
from spec_dock.runtime.application.canonical_sync import run_canonical_sync, run_registered_sync
from spec_dock.runtime.application.canonical_unregister import run_unregister
from spec_dock.runtime.application.canonical_work import finish_work, start_work
from spec_dock.runtime.application.canonical_workspace import (
    diagnose_workspace,
    sync_workspace,
    validate_workspace,
)
from spec_dock.runtime.application.canonical_worktrees import (
    bootstrap_worktree,
    create_worktree_and_link,
    list_worktrees,
    remove_worktree,
    show_worktree,
)
from spec_dock.runtime.application.dashboard_commands import (
    list_repositories,
    mark_checkout,
    mark_named,
    sender,
    serve,
)
from spec_dock.runtime.application.dashboard_service import (
    install as install_service,
    status as service_status,
    uninstall as uninstall_service,
)
from spec_dock.runtime.application.dashboard_summary import summarize_checkout, summarize_named
from spec_dock.runtime.application.experiment_adopt import run_adoption
from spec_dock.runtime.application.experiment_history import run_history
from spec_dock.runtime.application.experiments import run_experiment
from spec_dock.runtime.application.project_context import ProjectContext
from spec_dock.runtime.application.todo_aggregate import list_all, show_ref
from spec_dock.runtime.application.todo_check import check_todos
from spec_dock.runtime.application.todo_commands import (
    add_todo,
    cancel_todo,
    collect_todo,
    done_todo,
    reask_todo,
    reopen_todo,
    snooze_todo,
    update_todo,
)
from spec_dock.runtime.application.todo_list import list_todos, show_todo
from spec_dock.runtime.application.todo_settings import show_settings
from spec_dock.runtime.application.todo_summary import summary_command
from spec_dock.runtime.cli.catalog import MUTATING_LEAF_PATHS
from spec_dock.runtime.commands.pr import run_pr
from spec_dock.runtime.presentation.envelope import OperationResult

CanonicalHandler = Callable[[argparse.Namespace, ProjectContext], OperationResult[object]]
RepositoryIndependentHandler = Callable[[argparse.Namespace, Path], OperationResult[object] | None]

# Keyed by public leaf path: every leaf that dispatch() does not route before the mode branch (Epic G7, iss-00436).
CANONICAL_HANDLERS: dict[str, CanonicalHandler] = {
    "canonical link": run_canonical_link,
    "canonical status": run_canonical_status,
    "experiment create": run_experiment,
    "experiment list": run_experiment,
    "experiment show": run_experiment,
    "experiment compare": run_adoption,
    "experiment adopt": run_adoption,
    "experiment diff": run_experiment,
    "experiment remove": run_experiment,
    "experiment request": run_history,
    "experiment record": run_history,
    "experiment history": run_history,
    "worktree create": create_worktree_and_link,
    "canonical sync": run_canonical_sync,
    "canonical accept": run_canonical_accept,
    "canonical restore": run_canonical_restore,
    "canonical resume": run_canonical_resume,
    "canonical remove": run_canonical_remove,
    "scope show": show_scope,
    "scope check": check_scope,
    "scope render": render_scope_command,
    "scope list": list_scope,
    "dependency list": query_dependencies,
    "dependency check": query_dependencies,
    "active show": show_active,
    "active set": set_active,
    "active clear": clear_active,
    "artifact list": query_artifact,
    "artifact show": query_artifact,
    "branch show": branch_operation,
    "branch create": branch_operation,
    "branch switch": branch_operation,
    "worktree list": list_worktrees,
    "worktree show": show_worktree,
    "worktree remove": remove_worktree,
    "worktree bootstrap": bootstrap_worktree,
    "workspace sync": sync_workspace,
    "workspace validate": validate_workspace,
    "workspace doctor": diagnose_workspace,
    "scope create initiative": create_scope,
    "scope create epic": create_scope,
    "scope create issue": create_scope,
    "scope import github initiative": import_scope,
    "scope import github epic": import_scope,
    "scope import github issue": import_scope,
    "scope edit": edit_scope,
    "scope move": move_scope,
    "scope close": lifecycle_scope,
    "scope reopen": lifecycle_scope,
    "scope delete": delete_scope,
    "dependency add": mutate_dependency,
    "dependency remove": mutate_dependency,
    "artifact create": create_artifact,
    "artifact import file": create_artifact,
    "work start": start_work,
    "work pause": pause_work,
    "work finish": finish_work,
    "dashboard summary": summarize_checkout,
    "dashboard hide": mark_checkout,
    "dashboard show": mark_checkout,
    "todo add": add_todo,
    "todo list": list_todos,
    "todo show": show_todo,
    "todo update": update_todo,
    "todo done": done_todo,
    "todo collect": collect_todo,
    "todo reask": reask_todo,
    "todo snooze": snooze_todo,
    "todo cancel": cancel_todo,
    "todo reopen": reopen_todo,
    **dict.fromkeys(
        ("todo summary create", "todo summary edit", "todo summary list", "todo summary show"), summary_command
    ),
    "todo check": check_todos,
}


class _SettingsHandler:
    """Settings alone can discover a checkout after independent dispatch."""

    def __call__(
        self, namespace: argparse.Namespace, cwd: Path, *, on_resolved: Callable[[Path], None] | None = None
    ) -> OperationResult[object]:
        return show_settings(namespace, cwd, on_resolved=on_resolved)


# Consulted before resolve_context: commands that work without a repository (canonical sync --registered)
# or that inspect the declaration themselves (canonical check). A handler returns None to decline.
REPOSITORY_INDEPENDENT_HANDLERS: dict[str, RepositoryIndependentHandler] = {
    "pr link": run_pr,
    "pr gate": run_pr,
    "canonical check": check_canonical_commit,
    "canonical sync": run_registered_sync,
    "canonical unregister": run_unregister,
    "dashboard summary": summarize_named,
    "dashboard sender": sender,
    "dashboard serve": serve,
    "dashboard hide": mark_named,
    "dashboard show": mark_named,
    "dashboard list": list_repositories,
    "dashboard service install": install_service,
    "dashboard service status": service_status,
    "dashboard service uninstall": uninstall_service,
    "todo list": list_all,
    "todo show": show_ref,
    "todo settings": _SettingsHandler(),
}


# Only the route that answered matters. A declined early handler has no policy
# effect on the subsequent checkout command.
VERSION_POLICY: dict[tuple[str, str], str] = {
    **{("canonical", path): "change" if path in MUTATING_LEAF_PATHS else "read" for path in CANONICAL_HANDLERS},
    **{("early", path): "independent" for path in REPOSITORY_INDEPENDENT_HANDLERS},
    ("early", "canonical check"): "commit",
    ("early", "todo settings"): "settings",
    ("raw", "workspace doctor"): "diagnosis",
    ("utility", "help"): "utility",
    ("utility", "completion"): "utility",
    **{("installation", f"installation {verb}"): verb for verb in ("init", "show", "update", "uninstall")},
}


def dispatch_repository_independent(
    namespace: argparse.Namespace, cwd: Path, *, on_resolved: Callable[[Path], None] | None = None
) -> OperationResult[object] | None:
    handler = REPOSITORY_INDEPENDENT_HANDLERS.get(namespace.command_path)
    if isinstance(handler, _SettingsHandler):
        return handler(namespace, cwd, on_resolved=on_resolved)
    return handler(namespace, cwd) if handler is not None else None


def dispatch_canonical(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    return CANONICAL_HANDLERS[namespace.command_path](namespace, context)
