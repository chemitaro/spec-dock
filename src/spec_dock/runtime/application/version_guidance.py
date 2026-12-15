"""Installation and checkout version diagnostics."""

from __future__ import annotations

import shlex
from typing import TYPE_CHECKING

import spec_dock
from spec_dock.runtime.domain.installation_version import compare_versions
from spec_dock.runtime.infra import version_marker
from spec_dock.runtime.infra.version_marker import VERSION_FILE
from spec_dock.runtime.presentation.envelope import Diagnostic, redact_text

if TYPE_CHECKING:
    from pathlib import Path

    from spec_dock.runtime.domain.installation_version import VersionComparison
    from spec_dock.runtime.infra.version_marker import MarkerObservation


def compare_observation(package: str, observation: MarkerObservation) -> VersionComparison:
    if observation.snapshot is not None:
        return compare_versions(package, observation.snapshot.payload)
    assert observation.reason is not None
    return compare_versions(package, observation.reason)


def read_guidance(root: Path) -> Diagnostic | None:
    version = compare_observation(spec_dock.__version__, version_marker.observe_marker(root))
    if version.relation == "match":
        return None
    return version_diagnostic(root, version, reading=True)


def version_diagnostic(
    root: Path,
    version: VersionComparison,
    *,
    uninstalled: bool = False,
    can_update: bool = False,
    reading: bool = False,
) -> Diagnostic:
    target = str(root)
    # Redaction can also consume the next token across the argument boundary.
    context = f"{shlex.quote(target)} --dry-run"
    safe = target.isprintable() and redact_text(target) == target and redact_text(context) == context
    argument = shlex.quote(target) if safe else '"$ROOT"'
    if version.reason == "package_invalid" or version.relation == "package_older":
        step = '環境担当が対象と現物を手動照合し、検証済みの対応 wheel を設定した場合のみ uv tool install --reinstall "$WHEEL" を実行し spec-dock --version で確認'
    elif uninstalled:
        step = "spec-dock installation init --help で前提を確認"
    elif (reading or can_update) and version.relation == "checkout_older":
        condition = (
            f"spec-dock installation show --target {argument} --json で照合。凍結・未確認・改変を除き更新可能と確認した対象だけ"
            if reading
            else "凍結・未確認を除く更新対象なら"
        )
        step = (
            f"{condition} spec-dock installation update --target {argument} --dry-run で確認、"
            '承認後は --dry-run を --backup-dir "$BACKUP" --yes に変更。BACKUP は全 worktree・Git 管理領域・パッケージ領域外の物理親に置く未使用の絶対パス'
        )
    elif reading:
        step = f"実体と権限を確認し spec-dock installation show --target {argument} --json で照合"
    else:
        step = f"退避・手動照合し、実体と権限を復旧後 spec-dock installation show --target {argument} --json で確認。欠損補充は対象と許可を確認後に行う"
    if not safe:
        step = "確認した対象を ROOT に別途設定。" + step
    return Diagnostic(
        "SPEC_DOCK_VERSION_UNVERIFIED" if version.reason else "SPEC_DOCK_VERSION_MISMATCH",
        f"target={argument} package={version.package or '不明'} checkout={version.checkout or '不明'} {version.reason or version.relation}。{step}",
        {
            # As in commit_tree, display undecodable filename bytes as \xNN.
            # Keep the original for the safety check so this is never a shell argument.
            "target": target.encode("utf-8", "surrogateescape").decode("utf-8", "backslashreplace"),
            "path": VERSION_FILE,
            "expected": version.package,
            "actual": version.checkout,
            "relation": version.relation,
            "reason": version.reason,
            "next_step": step,
        },
    )
