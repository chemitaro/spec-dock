"""Installation and checkout version diagnostics."""

from __future__ import annotations

from dataclasses import fields, is_dataclass, replace
import re
import shlex
from typing import TYPE_CHECKING

import spec_dock
from spec_dock.runtime.domain.installation_version import compare_versions
from spec_dock.runtime.infra import version_marker
from spec_dock.runtime.infra.version_marker import VERSION_FILE
from spec_dock.runtime.presentation.command_data import DiagnosticData
from spec_dock.runtime.presentation.envelope import (
    Diagnostic,
    Effect,
    OperationResult,
    RecoveryInstructions,
    redact_text,
)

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
    # A distribution without a Version header can report None on Python 3.11.
    version = compare_observation(spec_dock.__version__ or "", version_marker.observe_marker(root))
    if version.relation == "match":
        return None
    return version_diagnostic(root, version, reading=True)


def _sensitive_target(target: str) -> bool:
    return re.search(r"(?i)(?:token|password|secret|api[_-]?key|authorization|cookie)\s*=", target) is not None


def _display_target(target: str) -> str:
    if _sensitive_target(target):
        return "[redacted]"
    # Escape filename bytes after redaction to preserve credential word boundaries.
    return redact_text(target).encode("utf-8", "surrogateescape").decode("utf-8", "backslashreplace")


def _display_partial(value: object) -> object:
    """Preserve typed payloads while protecting every copy of a path or ref."""
    if isinstance(value, str):
        return _display_target(value)
    if isinstance(value, dict):
        return {key: _display_partial(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return tuple(_display_partial(item) for item in value)
    if isinstance(value, list):
        return [_display_partial(item) for item in value]
    if is_dataclass(value) and not isinstance(value, type):
        return replace(value, **{f.name: _display_partial(getattr(value, f.name)) for f in fields(value) if f.init})
    return value


def version_diagnostic(
    root: Path,
    version: VersionComparison,
    *,
    uninstalled: bool = False,
    can_update: bool = False,
    reading: bool = False,
    location: str | None = None,
    commit: str | None = None,
) -> Diagnostic:
    target = str(root)
    sensitive = location and _sensitive_target(target)
    if sensitive:
        target = "[redacted]"
    # Redaction can also consume the next token across the argument boundary.
    context = f"{shlex.quote(target)} --dry-run"
    safe = not sensitive and target.isprintable() and redact_text(target) == target and redact_text(context) == context
    argument = shlex.quote(target) if safe else '"$ROOT"'
    if location == "commit":
        assert commit
        check = f"ls-tree {commit} -- {VERSION_FILE}" if version.reason else f"show {commit}:{VERSION_FILE}"
        step = f"git --no-replace-objects -C {argument} {check} で確認し同版の起点を選択"
        if version.reason == "package_invalid":
            step += "。環境担当が検証済み wheel を選び spec-dock --version で確認"
    elif location == "after_checkout":
        step = f"切替先の実体と権限を確認し spec-dock installation show --target {argument} --json で照合。環境担当が検証済み同版 wheel を選び spec-dock --version で確認"
    elif version.reason == "package_invalid" or version.relation == "package_older":
        step = '環境担当が対象と現物を手動照合し、検証済みの対応 wheel を設定した場合のみ uv tool install --reinstall "$WHEEL" を実行し spec-dock --version で確認'
    elif uninstalled:
        step = "spec-dock installation init --help で前提を確認"
    elif (reading or can_update or location) and version.relation == "checkout_older":
        condition = (
            f"spec-dock installation show --target {argument} --json で照合。改変を除き更新可能と確認した対象だけ"
            if reading or location
            else "更新対象なら"
        )
        step = (
            "共有先に台帳がないと確認できた場合と、正常な台帳に対象行がない場合は未凍結として進める。"
            "凍結・破損・矛盾・競合・確認不能なら変更を止める。未確認の点は統括（いなければ利用者）に照合を依頼。"
            f"{condition} spec-dock installation update --target {argument} --dry-run で確認、"
            '承認後は --dry-run を --backup-dir "$BACKUP" --yes に変更。BACKUP は全 worktree・Git 管理領域・パッケージ領域外の物理親に置く未使用の絶対パス'
        )
    elif reading or location:
        step = f"実体と権限を確認し spec-dock installation show --target {argument} --json で照合"
    else:
        step = f"退避・手動照合し、実体と権限を復旧後 spec-dock installation show --target {argument} --json で確認。欠損補充は対象と許可を確認後に行う"
    if location == "remove":
        step = "保存状態を確認し、対象を汚さない検証済み同版本体と同版の元を選ぶことも可能。" + step
    if not safe:
        step = "確認した対象を ROOT に別途設定。" + step
    prefix = f"location={location} " if location else ""
    if commit:
        prefix += f"commit={commit} "
    return Diagnostic(
        "SPEC_DOCK_VERSION_UNVERIFIED" if version.reason else "SPEC_DOCK_VERSION_MISMATCH",
        f"{prefix}target={argument} package={version.package or '不明'} checkout={version.checkout or '不明'} {version.reason or version.relation}。{step}",
        {
            **({"location": location} if location else {}),
            **({"commit": commit} if commit else {}),
            "target": target,
            "path": VERSION_FILE,
            "expected": version.package,
            "actual": version.checkout,
            "relation": version.relation,
            "reason": version.reason,
            "next_step": step,
        },
    )


def change_guidance(root: Path, location: str = "source", *, commit: str | None = None) -> Diagnostic | None:
    version = compare_observation(spec_dock.__version__ or "", version_marker.observe_marker(root))
    if version.relation == "match":
        return None
    return version_diagnostic(root, version, location=location, commit=commit)


def version_stop(
    command: str,
    error: Diagnostic,
    *,
    data: object | None = None,
    effects: tuple[Effect, ...] = (),
    warnings: tuple[Diagnostic, ...] = (),
) -> OperationResult[object]:
    step = str(error.details["next_step"])
    partial = any(item.status in ("succeeded", "unknown") for item in effects)
    if partial:
        assert data is not None
        data = _display_partial(data)
        effects = tuple(
            replace(
                item,
                target=_display_target(item.target) if item.target is not None else None,
                status="not_attempted" if item.status == "planned" else item.status,
            )
            for item in effects
        )
        prefix = "再送せず effects と現物の HEAD・branch・選択・作成先・登録・ロック・保全物を照合。"
        error = replace(
            error,
            message=error.message.removesuffix(step) + prefix + step,
            details={**error.details, "next_step": prefix + step},
        )
        step = prefix + step
    return OperationResult(
        command,
        "partial" if partial else "failed",
        data if partial else DiagnosticData(),
        6 if partial else 3,
        effects=effects if partial else (),
        warnings=warnings,
        error=error,
        recovery=RecoveryInstructions((step,)),
    )


def commit_guidance(root: Path, tip: str, *, timeout: float) -> Diagnostic | None:
    from spec_dock.runtime.infra.commit_marker import observe_commit

    version = compare_versions(spec_dock.__version__ or "", observe_commit(root, tip, timeout=timeout))
    if version.relation == "match":
        return None
    return version_diagnostic(root, version, location="commit", commit=tip)
