"""Normal package command dispatch, with no common control or operation journal."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
from typing import TYPE_CHECKING

from spec_dock.runtime.application.worktree_inventory import InventoryChanged
from spec_dock.runtime.cli.catalog import MUTATING_LEAF_PATHS
from spec_dock.runtime.presentation.command_data import DiagnosticData, FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, OperationResult, render_json_v2, render_text

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.infra.experiment_marker import ExperimentMarker


def dispatch(namespace: argparse.Namespace, cwd: Path) -> tuple[int, str, str]:
    command = namespace.command_path
    if sys.platform not in ("linux", "darwin"):
        return _render_result(
            namespace,
            failure(command, "UNSUPPORTED_PLATFORM", "business commands support Linux and macOS", 3),
        )
    from spec_dock.runtime.application.canonical_errors import (
        CANONICAL_EXPERIMENT_CHECKOUT,
        CANONICAL_EXPERIMENT_PROTECTED,
        CanonicalCommandError,
        canonical_not_migrated,
        github_error_result,
    )
    from spec_dock.runtime.application.canonical_experiment import (
        ExperimentAdmission,
        experiment_warning,
        redirect_experiment_guidance,
        redirect_link_guidance,
    )
    from spec_dock.runtime.application.project_context import (
        WorkspaceNotMigrated,
        git_checkout_root,
        require_migrated,
        resolve_context,
    )
    from spec_dock.runtime.application.version_guidance import change_guidance, read_guidance, version_stop
    from spec_dock.runtime.commands.canonical_dispatch import (
        VERSION_POLICY,
        dispatch_canonical,
        dispatch_repository_independent,
    )
    from spec_dock.runtime.infra.git_process import GitProcessError
    from spec_dock.runtime.infra.github_structure import GithubStructureError

    result: OperationResult[object]
    admission = ExperimentAdmission(command, None)
    version_warning: Diagnostic | None = None

    def observe(root: Path) -> None:
        nonlocal version_warning
        if admission.marker is None:
            version_warning = read_guidance(root)

    def render(result: OperationResult[object]) -> tuple[int, str, str]:
        marker = admission.marker
        if marker is not None and not any(item.code == CANONICAL_EXPERIMENT_CHECKOUT for item in result.warnings):
            result = replace(result, warnings=(*result.warnings, experiment_warning(marker.details())))
        if marker is not None or (result.error is not None and result.error.code == CANONICAL_EXPERIMENT_CHECKOUT):
            result = redirect_experiment_guidance(redirect_link_guidance(result))
        elif result.error is not None and result.error.code == CANONICAL_EXPERIMENT_PROTECTED:
            # Values copied from the marker follow R-04 here too (R-01); the protected recovery stays.
            result = redirect_link_guidance(result)
        elif version_warning is not None:
            result = replace(result, warnings=(*result.warnings, version_warning))
        return _render_result(namespace, result)

    try:
        cwd_root = git_checkout_root(cwd, timeout=namespace.timeout)
        admission.marker = _entry_experiment(namespace, cwd, cwd_root)
        if VERSION_POLICY.get(("early", command)) == "settings":
            independent = dispatch_repository_independent(namespace, cwd, on_resolved=observe)
        else:
            independent = dispatch_repository_independent(namespace, cwd)
        if independent is not None:
            return render(independent)
        if command.startswith("installation "):
            from spec_dock.runtime.application.direct_installation import install_static_assets, installation_context

            target = installation_context(namespace, cwd, admit_root=admission.check_root)
            require_migrated(target.root)
            if VERSION_POLICY.get(("installation", command)) == "uninstall":
                refusal = change_guidance(target.root)
                if refusal is not None:
                    return render(version_stop(command, refusal))
            if namespace.expect_current is not None:
                from spec_dock.runtime.application.canonical_worktrees import install_with_expectation

                result = install_with_expectation(namespace, target)
            else:
                result = install_static_assets(namespace, target)
            return render(result)
        if command == "workspace doctor" and namespace.raw:
            from spec_dock.runtime.application.project_context import declares_schema_4, resolve_git_context

            git = resolve_git_context(
                namespace.project, cwd, timeout=namespace.timeout, admit_root=admission.check_root
            )
            require_migrated(git.root)
            if not declares_schema_4(git.root):
                from spec_dock.runtime.application.direct_diagnostics import diagnose_raw_workspace

                return render(diagnose_raw_workspace(namespace, git))
        try:
            context = resolve_context(
                namespace.project, cwd, timeout=namespace.timeout, admit_root=admission.check_root
            )
        except WorkspaceNotMigrated:
            raise
        except ValueError:
            from spec_dock.runtime.application.canonical_catalog import inside_catalog, inside_catalog_error

            # Only on this failure path: a catalog worktree has no declaration; name the next step.
            catalog = inside_catalog(namespace.project, cwd, timeout=namespace.timeout)
            if catalog is not None:
                raise inside_catalog_error(catalog) from None
            raise
        if VERSION_POLICY.get(("canonical", command)) == "read":
            observe(context.root)
        elif VERSION_POLICY.get(("canonical", command)) == "change":
            refusal = change_guidance(context.root)
            if refusal is not None:
                if (
                    command == "active clear"
                    and refusal.code == "SPEC_DOCK_VERSION_MISMATCH"
                    and refusal.details.get("relation") == "checkout_older"
                    and namespace.project
                    and getattr(namespace, "all", False)
                    and (namespace.dry_run or namespace.yes)
                    and namespace.from_target is None
                    and namespace.expect_current is None
                    and namespace.expect_backend is None
                ):
                    from spec_dock.runtime.application.canonical_scope_read import clear_older

                    return render(clear_older(namespace, context, refusal))
                return render(version_stop(command, refusal))
        result = dispatch_canonical(namespace, context)
    except WorkspaceNotMigrated:
        result = canonical_not_migrated(command)
    except GitProcessError as error:
        result = OperationResult(
            command, "failed", DiagnosticData(), 5, error=Diagnostic("GIT_FAILED", str(error), error.details())
        )
    except CanonicalCommandError as error:
        result = error.result(command)
    except GithubStructureError as error:
        result = github_error_result(command, error)
    except FileNotFoundError as error:
        result = failure(command, "LOCAL_TARGET_NOT_FOUND", str(error), 4)
    except LookupError as error:
        result = failure(command, "SCOPE_NOT_FOUND", str(error), 4)
    except InventoryChanged as error:
        result = OperationResult(
            command, "failed", DiagnosticData(), 3, error=Diagnostic("PRECONDITION_FAILED", str(error), error.details)
        )
    except ValueError as error:
        result = failure(command, "PRECONDITION_FAILED", str(error), 3)
    except (OSError, RuntimeError) as error:
        result = failure(command, "LOCAL_IO_FAILED", str(error), 5)
    return render(result)


def _entry_experiment(namespace: argparse.Namespace, cwd: Path, cwd_root: Path | None) -> ExperimentMarker | None:
    from spec_dock.runtime.application.canonical_experiment import (
        EXPERIMENT_ALLOWED_PATHS,
        experiment_error,
        find_experiment,
        find_experiment_in_ancestors,
    )

    command = namespace.command_path
    project = _explicit_root(namespace.project, cwd)
    installation = None
    if command.startswith("installation "):
        installation = _explicit_root(namespace.path if command == "installation init" else namespace.target, cwd)
    if cwd_root is None:
        if (marker := find_experiment_in_ancestors(cwd, project, installation)) is not None:
            raise experiment_error(marker)
        return None
    marker = find_experiment(cwd_root, project, installation)
    if marker is not None:
        if command not in EXPERIMENT_ALLOWED_PATHS or (namespace.project is not None and project is None):
            raise experiment_error(marker)
        target = project or cwd_root
        if target != marker.checkout and find_experiment(target) is None:
            raise experiment_error(marker)
    return marker


def _explicit_root(value: str | None, cwd: Path) -> Path | None:
    if value is None:
        return None
    try:
        return cwd / Path(value).expanduser()
    except RuntimeError:
        return None


def _render_result(namespace: argparse.Namespace, result: OperationResult[object]) -> tuple[int, str, str]:
    command = namespace.command_path
    if namespace.dry_run and command not in MUTATING_LEAF_PATHS:
        if isinstance(result.data, FamilyData):
            result = replace(
                result,
                data=FamilyData(
                    result.data.kind,
                    {
                        **result.data.result,
                        "can_apply": result.exit_code == 0,
                        "blockers": result.data.result.get("blockers", (result.error,) if result.error else ()),
                    },
                ),
            )
        if result.exit_code == 0:
            result = replace(result, status="planned")
    if namespace.json:
        return result.exit_code, render_json_v2(result), ""
    stdout, stderr = render_text(result, native_git=True, dependency_view=getattr(namespace, "view", None))
    return result.exit_code, stdout, stderr


def failure(command: str, code: str, message: str, exit_code: int) -> OperationResult[DiagnosticData]:
    return OperationResult(command, "failed", DiagnosticData(), exit_code, error=Diagnostic(code, message, {}))
