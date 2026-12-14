"""Confirm consumption, push and content after releasing publication locks."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from spec_dock.runtime.application import canonical_work
from spec_dock.runtime.application.canonical_catalog import require_linked
from spec_dock.runtime.application.canonical_errors import CANONICAL_SAVE_UNCONFIRMED, CanonicalCommandError
from spec_dock.runtime.application.experiment_compare import identity
from spec_dock.runtime.application.experiment_plan import evaluate, sync_ready
from spec_dock.runtime.infra.catalog_lock import CatalogLock
from spec_dock.runtime.infra.experiment_current import require_ancestor, saved_files
from spec_dock.runtime.infra.experiment_git import git_timeout, head
from spec_dock.runtime.infra.state_root import resolve_state_root
from spec_dock.runtime.presentation.envelope import Effect

if TYPE_CHECKING:
    from spec_dock.runtime.application.experiment_plan import Plan
    from spec_dock.runtime.application.experiment_publish import Journal
    from spec_dock.runtime.application.project_context import ProjectContext


def confirm_save(context: ProjectContext, plan: Plan, journal: Journal, timeout: float) -> None:
    root = resolve_state_root()
    catalog = plan.comparison.catalog
    places = (plan.place,)
    started = datetime.now(timezone.utc).replace(microsecond=0)
    if not journal.changeset:
        raise ValueError("Missing changeset")
    journal.stage = "sync"
    journal.effects.append(Effect("catalog.save_confirm", "unknown", None))
    try:
        canonical_work._wait_saved(root, catalog, places, journal.changeset, timeout=timeout)
    except canonical_work._SaveStopped as exc:
        raise exc.error from exc
    journal.stage = "postcheck"

    def verify(saved: str) -> None:
        if require_linked(context, timeout=timeout).catalog != catalog or identity(catalog) != plan.comparison.identity:
            raise ValueError("Catalog changed")
        sync_ready(context, catalog, plan.place, timeout)
        state = canonical_work._read_sync_state(root, catalog)
        if (
            state is None
            or state.head != saved
            or not canonical_work._saved(state, catalog, places, journal.changeset, started, timeout=timeout)
        ):
            raise CanonicalCommandError(CANONICAL_SAVE_UNCONFIRMED, "Sync changed")
        files = saved_files(catalog, saved, [plan.place])
        if any(files.get(p) != value for p, value in plan.candidate.items()):
            raise ValueError("Saved documents differ")
        explanation = plan.place + "/explanation.html"
        if files.get(explanation) != plan.comparison.current.get(explanation) or any(
            plan.place + "/" + name + ".md" in files for name in ("requirement", "design", "plan")
        ):
            raise ValueError("Validation inputs changed")

    with git_timeout(timeout), CatalogLock(catalog):
        saved = head(catalog)
        require_ancestor(catalog, str(plan.result["current"]), saved)
        journal.saved_head = saved
        journal.effects[-1] = Effect("catalog.save_confirm", "failed", saved)
        verify(saved)
        combined = {**plan.comparison.current, **plan.candidate}
        types, version, changes, _ = evaluate(
            context.root, plan.place, [plan.comparison.base, plan.comparison.current, combined], timeout
        )
        if (types, version, changes) != (
            plan.result["types_sha256"],
            plan.result["cue_version"],
            plan.result["acceptance_changes"],
        ):
            raise ValueError("Validation changed")
        verify(saved)
    journal.effects[-1] = Effect("catalog.save_confirm", "succeeded", saved)
