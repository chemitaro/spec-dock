"""Pause keeps the Issue open and releases only the selected record we observed."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.application.active_links import sync_selection_links
from spec_dock.runtime.application.canonical_work import canonical_worktree_rows
from spec_dock.runtime.application.canonical_writes import (
    WRITE_FAILURES,
    check_expectations,
    open_write_session,
    selection_unchanged,
)
from spec_dock.runtime.application.start_plan import check_inventory
from spec_dock.runtime.application.version_guidance import change_guidance, version_stop
from spec_dock.runtime.application.work_start import _resolve_bound_context, _verify_inventory
from spec_dock.runtime.domain.canonical_structure import (
    IN_PROGRESS_LABEL,
    UpsertIssue,
    kind_from_labels,
    parse_scope_id,
)
from spec_dock.runtime.domain.selectors import ScopeIdSelector, parse_scope_selector
from spec_dock.runtime.infra.github_structure import GITHUB_EFFECT_UNKNOWN, GithubStructureError
from spec_dock.runtime.infra.identity import DirectoryIdentity
from spec_dock.runtime.infra.start_lock import StartLock
from spec_dock.runtime.infra.work_target_store import SelectionRemovalUnknown, WorkTargetStore
from spec_dock.runtime.presentation.command_data import PauseData
from spec_dock.runtime.presentation.envelope import Effect, OperationResult

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.canonical_writes import WriteSession
    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.application.worktree_observation import SelectionObservation
    from spec_dock.runtime.domain.canonical_structure import IssueFacts


def _live(session: WriteSession, scope_id: str) -> IssueFacts:
    kind, number = parse_scope_id(scope_id)
    issue = session.client.get_issue(number)
    if issue.number != number or kind_from_labels(issue.labels)[0] != kind or issue.state != "open":
        raise ValueError(f"GitHub did not confirm an open {scope_id} of the expected kind")
    return issue


def _remove_mark(session: WriteSession, number: int) -> None:
    try:
        session.client.remove_label(number, IN_PROGRESS_LABEL)
    except UnicodeDecodeError as error:
        raise GithubStructureError(
            GITHUB_EFFECT_UNKNOWN, "Could not decode the label removal response", uncertain=True
        ) from error


def _confirm_unmarked(session: WriteSession, scope_id: str, issue: IssueFacts) -> None:
    if IN_PROGRESS_LABEL in issue.labels:
        raise ValueError("GitHub still reports the in-progress label")
    reflection = session.service.reflect_writes([UpsertIssue(issue)], command=session.command)
    node = reflection.snapshot.find(scope_id) if reflection.snapshot else None
    if (
        not session.service.store.persisted
        or reflection.skipped
        or node is None
        or node.state != "open"
        or node.in_progress
        or IN_PROGRESS_LABEL in node.labels
    ):
        raise ValueError("snapshot did not confirm the open, unmarked Scope")


def _check_selection(session: WriteSession, captured: SelectionObservation) -> None:
    if not selection_unchanged(captured, session.selection()):
        raise ValueError("direct selection changed during pause")


def pause_work(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    context.require_writer()
    selector = parse_scope_selector(namespace.target)
    if not isinstance(selector, ScopeIdSelector):
        raise ValueError("work pause requires an explicit Scope ID")
    parse_scope_id(selector.id)
    if not namespace.yes and not namespace.dry_run:
        raise ValueError("work pause requires --yes")
    session = open_write_session(context, namespace, link=False)
    captured = session.selection()
    target = session.resolve(namespace.target, captured)
    session.require_kind_unchanged(target.id)
    check_expectations(session, namespace, captured, target)
    data = PauseData(target.id)
    handle = captured.handle
    token = handle.token if handle else None
    pending = [("selection.clear", token)]
    try:
        if captured.status != "empty" and not (
            captured.status == "selected" and handle and captured.record and captured.record.scope_id == target.id
        ):
            raise ValueError("pause requires an empty or matching direct selection")
        with (
            DirectoryIdentity(context.root) as root,
            StartLock(context.common_dir, timeout=namespace.lock_timeout) as lock,
        ):
            if root.identity != context.worktree_identity or lock.identity != context.clone_identity:
                raise ValueError("project physical identity changed")
            current = _resolve_bound_context(context, root, lock, timeout=namespace.timeout)
            current.require_writer()
            session.require_same_repository(namespace.timeout)
            rows = canonical_worktree_rows(current, session.scopes.views, timeout=namespace.timeout, target=target)
            check_inventory(current, rows, target)
            _check_selection(session, captured)
            issue = _live(session, target.id)
            marked = IN_PROGRESS_LABEL in issue.labels
            # A live GET can outlast an independent change to the clone or repository.
            latest_rows = canonical_worktree_rows(
                current, session.scopes.views, timeout=namespace.timeout, target=target
            )
            check_inventory(current, latest_rows, target)
            _verify_inventory(current, rows, latest_rows)
            session.require_same_repository(namespace.timeout)
            refusal = change_guidance(current.root)
            if refusal:
                return version_stop(session.command, refusal)
            root.verify()
            lock.verify()
            _check_selection(session, captured)
            if namespace.dry_run:
                return session.result(
                    "planned",
                    data,
                    effects=[
                        Effect("github.issue.label", "planned" if marked else "unchanged", target.id),
                        Effect("selection.clear", "planned" if handle else "unchanged", token),
                    ],
                )
            if marked:
                session.write(
                    "github.issue.label",
                    target.id,
                    lambda: _remove_mark(session, issue.number),
                )
                issue = _live(session, target.id)
            else:
                session.effects.append(Effect("github.issue.label", "unchanged", target.id))
            _confirm_unmarked(session, target.id, issue)
            root.verify()
            lock.verify()
            _check_selection(session, captured)
            pending.clear()
            if handle:
                try:
                    with WorkTargetStore(context.root, root_handle=root) as store:
                        if store.remove_observed(handle) != "removed":
                            raise ValueError("captured selection changed")
                except (ValueError, OSError, RuntimeError) as error:
                    session.effects.append(
                        Effect(
                            "selection.clear",
                            "unknown" if isinstance(error, SelectionRemovalUnknown) else "failed",
                            token,
                        )
                    )
                    raise
            session.effects.append(Effect("selection.clear", "succeeded" if handle else "unchanged", token))
    except WRITE_FAILURES as error:
        return session.incomplete(
            data,
            error,
            pending=pending,
            code="WORK_PAUSE_INCOMPLETE",
            recovery=(
                f"Check GitHub, spec-dock scope show {target.id} and spec-dock active show in every worktree. "
                f"Confirm no work on another PC before retrying spec-dock work pause {target.id} --yes.",
            ),
        )
    if handle:
        effects, warnings = sync_selection_links(
            context,
            session.scopes.views,
            None,
            follow_latest=True,
            dry_run=False,
            timeout=namespace.timeout,
        )
        session.effects.extend(effects)
        session.warnings.extend(warnings)
    return session.result("succeeded" if marked or handle else "unchanged", data)
