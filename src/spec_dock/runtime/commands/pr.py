"""Checkout-independent PR commands."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.domain.canonical_structure import parse_scope_id
from spec_dock.runtime.domain.pr_link import NO_CLOSE, branch_target
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, OperationResult

if TYPE_CHECKING:
    import argparse
    from pathlib import Path


def run_pr(args: argparse.Namespace, cwd: Path) -> OperationResult[FamilyData]:
    from spec_dock.runtime.application.project_context import git_checkout_root, require_migrated

    root = cwd / args.project if args.project else git_checkout_root(cwd, timeout=args.timeout)
    if root is not None:
        require_migrated(root)
    command = args.command_path
    if command == "pr gate":
        return _gate(args)
    try:
        target = branch_target(args.branch, args.no_close)
    except ValueError:
        return OperationResult(
            command,
            "failed",
            FamilyData("pr", {}),
            3,
            error=Diagnostic(
                "PR_BRANCH_INVALID", "Use one canonical Issue branch or --no-close without an ambiguous ID.", {}
            ),
        )
    keyword = "Refs" if args.no_close else "Closes"
    line = f"{keyword} #{parse_scope_id(target)[1]}" if target else ""
    return OperationResult(
        command,
        "succeeded",
        FamilyData("pr", {"target": target, "line": line, "labels": [NO_CLOSE] if args.no_close else []}),
        0,
    )


def _gate(args: argparse.Namespace) -> OperationResult[FamilyData]:
    from spec_dock.runtime.application.pr_gate import Verdict, evaluate_batch
    from spec_dock.runtime.domain.canonical_structure import format_timestamp
    from spec_dock.runtime.infra.github_structure import GithubApi, GithubRepository, GithubStructureClient

    try:
        repo = GithubRepository.parse(args.repo)
        if (
            repo.slug != args.repo.lower()
            or not args.pr.isascii()
            or not args.pr.isdecimal()
            or int(args.pr) <= 0
            or args.offline
        ):
            raise ValueError
        number = int(args.pr)
    except ValueError:
        return OperationResult(
            "pr gate",
            "failed",
            FamilyData("pr", {}),
            2,
            error=Diagnostic("USAGE_ERROR", "Use --repo OWNER/REPO --pr N with online access.", {}),
        )
    api = GithubApi(timeout=args.timeout)
    batch = evaluate_batch(GithubStructureClient(repo, api))
    verdict = batch.results.get(number, Verdict(None, None, "PR_UNAVAILABLE", True))
    pr = verdict.pull
    result: dict[str, object] = {
        "pr": number,
        "head": pr.head if pr else None,
        "base": pr.base_sha if pr else None,
        "mode": ("no-close" if pr.no_close else "close") if pr and not pr.mode_unknown else None,
        "target": verdict.target,
        "canonical_sha": verdict.canonical_sha,
        "observed_at": format_timestamp(api.clock.now()),
        "verdict": "unknown" if verdict.unknown else "fail" if verdict.reason else "pass",
        "blockers": verdict.blockers,
        "reason": verdict.reason,
        "warnings": verdict.warnings,
    }
    data = FamilyData("pr", result)
    if not verdict.reason:
        return OperationResult("pr gate", "succeeded", data, 0)
    code, message, exit_code = (
        ("PR_GATE_UNKNOWN", "Check access and completeness, then retry the live check.", 5)
        if verdict.unknown
        else ("PR_GATE_REJECTED", "Correct links, commit messages, dependencies or documents and rerun.", 3)
    )
    return OperationResult("pr gate", "failed", data, exit_code, error=Diagnostic(code, message, {}))
