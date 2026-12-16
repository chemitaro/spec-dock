"""Strict argument parser for the vNext command catalog."""

from __future__ import annotations

import argparse
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from io import StringIO
import math
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.cli.catalog import (
    HELP_EFFECTS,
    HELP_SPECS,
    LEAF_ARGUMENTS,
    LEAF_PATHS,
    MUTATING_LEAF_PATHS,
)
from spec_dock.runtime.cli.legacy import LegacyCommandError, RetiredArgumentError, reject_legacy_root
from spec_dock.runtime.domain.selectors import ScopeIdSelector, parse_scope_selector
from spec_dock.runtime.presentation.envelope import (
    Diagnostic,
    OperationResult,
    redact_text,
    render_diagnostic_json,
    render_json,
    render_utility_json,
)
from spec_dock.runtime.presentation.errors import CliMessageData, VersionData

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True)
class ParseOutcome:
    namespace: argparse.Namespace | None
    exit_code: int | None
    stdout: str
    stderr: str


_COMMON_SWITCHES = {
    "--json": "json",
    "--non-interactive": "non_interactive",
    "--yes": "yes",
    "-y": "yes",
    "--dry-run": "dry_run",
    "--offline": "offline",
}
# The dashboard service changes the user's service manager at once; it has no plan-only form (iss-00530).
_NO_PLAN_LEAVES = frozenset({
    "canonical sync",
    "canonical accept",
    "canonical restore",
    "canonical resume",
    "dashboard service install",
    "dashboard service uninstall",
})
_COMMON_VALUES = {
    "--project": "project",
    "--expect-current": "expect_current",
    "--expect-backend": "expect_backend",
    "--lock-timeout": "lock_timeout",
    "--timeout": "timeout",
    "--color": "color",
}
_NO_OFFLINE_LEAVES = frozenset({"canonical sync", "canonical resume"})
_LOCK_TIMEOUT_LEAVES = frozenset({"work start", "branch switch"})
# Shown under each leaf's `common options`; parse_vnext strips these before argparse, so they only describe.
_COMMON_HELP: tuple[tuple[tuple[str, ...], str | None, str], ...] = (
    (("--json",), None, "print one JSON envelope (implies --non-interactive)"),
    (("--non-interactive",), None, "never prompt"),
    (("--yes", "-y"), None, "skip the CLI confirmation; guards still apply"),
    (("--dry-run",), None, "plan only; change nothing"),
    (("--offline",), None, "do not contact GitHub; use saved observations"),
    (("--project",), "ROOT", "the exact worktree root to use"),
    (("--expect-current",), "TARGET", "stop unless the direct selection is TARGET"),
    (("--expect-backend",), "{github,local}", "stop unless the target Scope's backend matches"),
    (("--lock-timeout",), "SECONDS", "wait up to SECONDS for the Start lock (default 5)"),
    (("--timeout",), "SECONDS", "time limit for external calls"),
    (("--color",), "{auto,always,never}", "text color mode"),
)


def accepts_common_option(leaf: str, name: str) -> bool:
    """Whether `leaf` accepts the common option `name`; parse_vnext refuses the others."""
    if leaf.startswith("experiment ") and name in ("--expect-current", "--expect-backend"):
        return False
    if leaf == "canonical unregister" and name in ("--project", "--expect-current", "--expect-backend"):
        return False
    if name in ("--yes", "-y"):
        return leaf in MUTATING_LEAF_PATHS
    if name == "--dry-run":
        return leaf not in _NO_PLAN_LEAVES
    if name == "--offline":
        return leaf not in _NO_OFFLINE_LEAVES
    if name == "--lock-timeout":
        return leaf in _LOCK_TIMEOUT_LEAVES
    return name in _COMMON_SWITCHES or name in _COMMON_VALUES


def _default_timeout(leaf: str) -> float:
    return 300.0 if leaf == "worktree bootstrap" else 30.0


def _add_common_help(parser: argparse.ArgumentParser, leaf: str) -> None:
    group = parser.add_argument_group("common options")
    for names, metavar, text in _COMMON_HELP:
        if not accepts_common_option(leaf, names[0]):
            continue
        options: dict[str, Any] = {"dest": f"_common_{names[0][2:].replace('-', '_')}", "default": argparse.SUPPRESS}
        if metavar is None:
            options["action"] = "store_true"
        else:
            options["metavar"] = metavar
        if names[0] == "--timeout":
            text += f" (default {_default_timeout(leaf):g})"
        group.add_argument(*names, help=text, **options)


class _StrictParser(argparse.ArgumentParser):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("allow_abbrev", False)
        kwargs.setdefault("formatter_class", argparse.RawDescriptionHelpFormatter)
        super().__init__(*args, **kwargs)


def _recovery_help(leaf: str) -> str:
    if leaf.startswith("experiment "):
        return "Stop editing. Have the coordinator compare records, Git inventory, both markers and saved copies. Copy remaining files elsewhere before cleanup. Never repair the link or force-clean."
    if leaf.startswith("installation "):
        return "Inspect installed and remaining static paths before a new operation; no replay, resume or automatic rollback."
    if leaf.startswith("artifact "):
        return "Inspect the owner catalog and retained candidate files before a new explicit operation; uncertain publications are not automatically repeated."
    if leaf == "scope delete":
        return "Inspect the retained backup and applied or remaining paths before a new explicit operation; changes are not automatically undone."
    if leaf == "scope edit":
        return "Inspect the exact Scope Issue before a new explicit edit; do not automatically revert applied changes."
    if leaf in ("scope close", "scope reopen"):
        return "Inspect the exact Scope and its backend state before a new explicit operation; do not blindly repeat a mutation."
    if leaf.startswith("scope import github "):
        return "Inspect the exact GitHub Issue and its catalog directory before a new explicit import."
    if leaf.startswith("scope create "):
        return (
            "Inspect GitHub and the catalog directory before a new explicit operation. "
            "After an uncertain creation, identify the exact Issue and use scope import github."
        )
    if leaf == "work start":
        return (
            "Inspect the current Git branch, HEAD, worktree status, and direct selection before a new explicit Start."
        )
    if leaf == "work pause":
        return "Check GitHub, scope show ID and active show in each worktree before retrying."
    if leaf == "work finish":
        return (
            "Inspect current completion and direct selection, then issue a new explicit Finish; no journal or rollback."
        )
    if leaf.startswith("branch "):
        return "Inspect the Git ref, HEAD, and worktree status before a new explicit operation; no journal or rollback."
    if leaf.startswith("dependency "):
        return "Inspect the GitHub dependencies and validate the dependency graph before a new explicit operation."
    if leaf.startswith("worktree "):
        return "Inspect the native Git inventory, ref, target path and observed effects before a new explicit operation; no registry, receipt or automatic rollback."
    if leaf == "workspace sync":
        return "No mutation to recover; inspect incomplete observations and issue a new Sync."
    if leaf == "canonical unregister":
        return "Quiesce sync and back up the registry and target state first if needed. Avoid concurrent edits, remove, manual sync or relinking. Inspect both paths after failure. Restore checkout and declaration, inspect history and unsaved files, then use spec-dock canonical link to register again. This does not restore old holds or the baseline."
    if leaf == "canonical link":
        return "Run spec-dock canonical link again; it continues from the current state and never deletes what it did not create."
    if leaf in MUTATING_LEAF_PATHS:
        return "Inspect the target and observed effects before retrying; there is no --resume."
    return "No mutation to recover; correct the reported input or environment and rerun."


def _reject_retired_start(argv: list[str]) -> None:
    start = argv[:2] == ["work", "start"]
    finish = argv[:2] == ["work", "finish"]
    sync = argv[:2] == ["workspace", "sync"]
    create = argv[:2] == ["scope", "create"]
    imported = argv[:3] == ["scope", "import", "github"]
    lifecycle = len(argv) >= 2 and argv[0] == "scope" and argv[1] in ("close", "reopen")
    delete = argv[:2] == ["scope", "delete"]
    dependency = len(argv) >= 2 and argv[0] == "dependency"
    artifact = len(argv) >= 2 and argv[0] == "artifact"
    worktree = len(argv) >= 2 and argv[0] == "worktree"
    installation_init = len(argv) >= 2 and argv[0] == "installation"
    branch = len(argv) >= 2 and argv[0] == "branch" and argv[1] in ("show", "create", "switch")
    active = len(argv) >= 2 and argv[0] == "active" and argv[1] in ("set", "clear")
    if (
        not start
        and not finish
        and not branch
        and not active
        and not sync
        and not create
        and not imported
        and not lifecycle
        and not delete
        and not dependency
        and not artifact
        and not worktree
        and not installation_init
    ):
        return
    index = 2
    while index < len(argv):
        token = argv[index]
        if token == "--":
            return
        name, separator, value = token.partition("=")
        if (
            name in ("--resume", "--rollback")
            or ((start or dependency) and name == "--allow-stale")
            or (worktree and name == "--recover")
        ):
            raise RetiredArgumentError(
                f"{name} was retired; inspect the current state and issue a new explicit operation"
            )
        if installation_init and name in (
            "--version",
            "--commit",
            "--maintenance",
            "--finalize",
            "--activate-engine",
            "--from-update",
        ):
            raise RetiredArgumentError(
                f"{name} was retired; update the external package and apply only this worktree's known static assets"
            )
        if active and argv[1] == "set" and name == "--from-branch":
            raise RetiredArgumentError("--from-branch was retired; only work start can acquire a direct selection")
        if name in (
            "--branch",
            "--base",
            "--source",
            "--name",
            "--from",
            "--to",
            "--backend",
            "--title",
            "--slug",
            "--parent",
            "--github-repo",
            "--reason",
            "--backup-dir",
            "--scope",
            "--type",
            "--root",
        ):
            if not separator and index + 1 < len(argv):
                index += 1
                value = argv[index]
            if start and name == "--source" and value == "cache":
                raise RetiredArgumentError("--source cache was retired; Start uses live GitHub readiness")
            if (sync or dependency) and name == "--source" and value == "cache":
                raise RetiredArgumentError("--source cache was retired; omit --source or use --source github")
            if create and name == "--backend" and value == "local":
                raise RetiredArgumentError("--backend local was retired; new Scopes require GitHub-issued numbers")
        index += 1


def build_vnext_parser() -> argparse.ArgumentParser:
    parser = _StrictParser(prog="spec-dock")
    parents: dict[tuple[str, ...], argparse.ArgumentParser] = {(): parser}
    for leaf in LEAF_PATHS:
        parts = tuple(leaf.split())
        for depth in range(1, len(parts) + 1):
            path = parts[:depth]
            if path in parents:
                continue
            parent = parents[path[:-1]]
            subparsers = next(
                (action for action in parent._actions if isinstance(action, argparse._SubParsersAction)),
                None,
            )
            if subparsers is None:
                subparsers = parent.add_subparsers(dest=f"level_{depth}", required=True, parser_class=_StrictParser)
            parents[path] = subparsers.add_parser(path[-1])
        parents[parts].set_defaults(command_path=leaf)
        for argument in LEAF_ARGUMENTS[leaf]:
            parents[parts].add_argument(*argument.names, **argument.options)
        _add_common_help(parents[parts], leaf)
        help_spec = HELP_SPECS[leaf]
        sections = (
            ("Target", help_spec.target),
            ("Reads", help_spec.reads),
            ("Writes", help_spec.writes),
            ("Does not", help_spec.does_not),
            ("Preconditions", help_spec.preconditions),
            ("Confirmation", help_spec.confirmation),
            ("Effects", HELP_EFFECTS[leaf]),
            ("Recovery", _recovery_help(leaf)),
            ("JSON", help_spec.json),
            ("Examples", help_spec.examples),
        )
        parents[parts].epilog = "\n\n".join(f"{label}:\n  {value}" for label, value in sections)
    return parser


def explicit_help(command_path: Sequence[str]) -> str:
    """Render a known command or group from the same parser as execution."""
    current = build_vnext_parser()
    for component in command_path:
        action = next((item for item in current._actions if isinstance(item, argparse._SubParsersAction)), None)
        if action is None or component not in action.choices:
            raise ValueError("help target is not a known command path")
        current = action.choices[component]
    return current.format_help()


def completion_script(shell: str) -> str:
    """Generate command-name completion from the canonical leaf catalog."""
    if shell not in {"bash", "zsh", "fish"}:
        raise ValueError("completion shell is unsupported")
    children: dict[str, set[str]] = {}
    for leaf in LEAF_PATHS:
        parts = leaf.split()
        for index, word in enumerate(parts):
            children.setdefault(" ".join(parts[:index]), set()).add(word)
        children.setdefault(leaf, set()).update(
            name
            for argument in LEAF_ARGUMENTS[leaf]
            if argument.options.get("help") is not argparse.SUPPRESS  # internal (`dashboard serve --service`)
            for name in argument.names
            if name.startswith("-")
        )
        children[leaf].update(
            name
            for name in (*_COMMON_SWITCHES, *_COMMON_VALUES, "--help")
            if (name not in {"--yes", "-y"} or leaf in MUTATING_LEAF_PATHS)
            and (leaf != "canonical unregister" or name == "--help" or accepts_common_option(leaf, name))
            and (name != "--lock-timeout" or leaf == "work start")
            and (not leaf.startswith("experiment ") or accepts_common_option(leaf, name) or name == "--help")
        )
    entries = [(key, " ".join(sorted(values))) for key, values in sorted(children.items())]
    common_values = "|".join(sorted(_COMMON_VALUES))
    paths = [path for path, _words in entries if path]
    command_paths = "|".join(f'"{path}"' for path in paths)
    leaf_paths = "|".join(f'"{path}"' for path in LEAF_PATHS)
    fish_command_paths = " ".join(f'"{path}"' for path in paths)
    fish_leaf_paths = " ".join(f'"{path}"' for path in LEAF_PATHS)
    leaf_values = [
        f"{leaf}|{name}"
        for leaf in LEAF_PATHS
        for argument in LEAF_ARGUMENTS[leaf]
        if argument.options.get("action") != "store_true"
        for name in argument.names
        if name.startswith("-")
    ]
    leaf_value_cases = "|".join(f'"{entry}"' for entry in leaf_values)
    fish_leaf_value_cases = " ".join(f'"{entry}"' for entry in leaf_values)
    option_step = f'    case "$key|$word" in {leaf_value_cases}) skip_value=1; continue ;; esac\n'
    operand_step = f'    if [[ "$word" == -- ]]; then case "$key" in {leaf_paths}) break ;; *) return 0 ;; esac; fi\n'
    path_step = (
        '    [[ "$word" == -* ]] && continue\n'
        '    next="${key:+$key }$word"\n'
        f'    case "$next" in\n      {command_paths}) key="$next" ;;\n'
        f'      *) case "$key" in {leaf_paths}) ;; *) return 0 ;; esac ;;\n'
        "    esac\n"
    )
    if shell == "fish":
        lines = [
            "function __spec_dock_path_is",
            "  set -l seen (commandline -opc)",
            "  set -l key ''",
            "  set -l skip_value 0",
            "  for word in $seen[2..]",
            "    if test $skip_value = 1",
            "      set skip_value 0",
            "      continue",
            "    end",
            '    if test "$word" = --',
            '      switch "$key"',
            f"        case {fish_leaf_paths}",
            "          break",
            "        case '*'",
            "          return 1",
            "      end",
            "    end",
            "    switch $word",
            f"      case {' '.join(sorted(_COMMON_VALUES))}",
            "        set skip_value 1",
            "        continue",
            "    end",
            '    switch "$key|$word"',
            f"      case {fish_leaf_value_cases}",
            "        set skip_value 1",
            "        continue",
            "    end",
            "    switch $word",
            "      case '-*'",
            "        continue",
            "    end",
            '    set -l next "$word"',
            '    if test -n "$key"',
            '      set next "$key $word"',
            "    end",
            '    switch "$next"',
            f"      case {fish_command_paths}",
            '        set key "$next"',
            "      case '*'",
            '        switch "$key"',
            f"          case {fish_leaf_paths}",
            "            continue",
            "          case '*'",
            "            return 1",
            "        end",
            "    end",
            "  end",
            '  test $skip_value = 0; and test "$key" = "$argv[1]"',
            "end",
            "complete -c spec-dock -f",
        ]
        for path, words in entries:
            lines.append(f"complete -c spec-dock -n '__spec_dock_path_is \"{path}\"' -a '{words}'")
        return "\n".join(lines) + "\n"
    cases = "\n".join(f'    "{path}") choices="{words}" ;;' for path, words in entries)
    if shell == "bash":
        return (
            "_spec_dock_complete() {\n"
            '  local key="" choices="" word next i skip_value=0\n'
            "  COMPREPLY=()\n"
            "  for ((i=1; i<COMP_CWORD; i++)); do\n"
            '    word="${COMP_WORDS[i]}"\n'
            "    if ((skip_value)); then skip_value=0; continue; fi\n"
            f"{operand_step}"
            f'    case "$word" in {common_values}) skip_value=1; continue ;; esac\n'
            f"{option_step}"
            f"{path_step}"
            "  done\n"
            "  ((skip_value)) && return 0\n"
            f'  case "$key" in\n{cases}\n  esac\n'
            '  COMPREPLY=( $(compgen -W "$choices" -- "${COMP_WORDS[COMP_CWORD]}") )\n'
            "}\ncomplete -F _spec_dock_complete spec-dock\n"
        )
    return (
        "#compdef spec-dock\n_spec_dock_complete() {\n"
        '  local key="" choices="" word next i skip_value=0\n'
        "  for ((i=2; i<CURRENT; i++)); do\n"
        '    word="${words[i]}"\n'
        "    if ((skip_value)); then skip_value=0; continue; fi\n"
        f"{operand_step}"
        f'    case "$word" in {common_values}) skip_value=1; continue ;; esac\n'
        f"{option_step}"
        f"{path_step}"
        "  done\n"
        "  ((skip_value)) && return 0\n"
        f'  case "$key" in\n{cases}\n  esac\n'
        "  compadd -- ${(z)choices}\n}\ncompdef _spec_dock_complete spec-dock\n"
    )


def parse_vnext(argv: Sequence[str]) -> argparse.Namespace:
    error_parser = _StrictParser(prog="spec-dock")
    remaining: list[str] = []
    common: dict[str, str | bool | float] = {}
    yes_count = 0
    help_requested = False
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--":
            remaining.extend(argv[index:])
            break
        name, separator, inline_value = arg.partition("=") if arg.startswith("--") else (arg, "", "")
        if name in _COMMON_SWITCHES:
            if separator:
                error_parser.error(f"{name} does not take a value")
            yes_count += int(name in ("--yes", "-y"))
            common[_COMMON_SWITCHES[name]] = True
        elif name in ("--help", "-h"):
            help_requested = True
        elif name in _COMMON_VALUES:
            if separator:
                value = inline_value
            else:
                index += 1
                if index >= len(argv):
                    error_parser.error(f"{name} requires a value")
                value = argv[index]
            if not value:
                error_parser.error(f"{name} requires a nonempty value")
            key = _COMMON_VALUES[name]
            normalized_value: str | float = value
            if key in ("lock_timeout", "timeout"):
                try:
                    duration = float(value)
                except ValueError:
                    error_parser.error(f"{name} requires a number")
                if (
                    not math.isfinite(duration)
                    or duration < 0
                    or duration > 300
                    or (key == "timeout" and duration == 0)
                ):
                    error_parser.error(f"{name} requires a finite value up to 300 seconds")
                normalized_value = duration
            if key in common and common[key] != normalized_value:
                error_parser.error(f"conflicting duplicate {name}")
            if key == "expect_backend" and value not in ("github", "local"):
                error_parser.error("--expect-backend must be github or local")
            if key == "color" and value not in ("auto", "always", "never"):
                error_parser.error("--color must be auto, always, or never")
            common[key] = normalized_value
        else:
            remaining.append(arg)
        index += 1
    if help_requested:
        remaining.append("--help")
    reject_legacy_root(remaining)
    _reject_retired_start(remaining)
    parser = build_vnext_parser()
    parsed = parser.parse_args(remaining)
    if parsed.command_path.startswith("experiment "):
        names = [word.partition("=")[0] for word in remaining]
        if yes_count > 1 or any(
            names.count(flag) > 1
            for flag in ("--path", "--base", "--save", "--discard", "--decision", "--review", "--stdin", "--ref")
        ):
            parser.error("duplicate experiment option")
        if "expect_current" in common or "expect_backend" in common:
            parser.error("experiment does not accept --expect-current or --expect-backend")
        if parsed.command_path in ("experiment create", "experiment remove") and not Path(parsed.path).is_absolute():
            parser.error("--path requires an absolute worktree path")
        if parsed.command_path == "experiment remove" and parsed.save and parsed.discard:
            parser.error("choose only one of --save or --discard")
        if parsed.command_path != "experiment list" and not re.fullmatch(
            r"exp-[a-z0-9][a-z0-9-]{0,58}", parsed.experiment_id
        ):
            parser.error(
                "expected exp- followed by 1-59 lowercase letters, digits or hyphens, starting with a letter or digit"
            )
        if (
            parsed.command_path == "experiment history"
            and parsed.ref is not None
            and not re.fullmatch(r"[0-9a-f]{64}", parsed.ref)
        ):
            parser.error("--ref requires a lowercase SHA-256")
        if parsed.command_path == "experiment adopt":
            if any(not Path(f).is_absolute() for f in (parsed.decision, parsed.review) if f is not None):
                parser.error("record paths must be absolute")
            if common.get("offline") and common.get("yes") and not common.get("dry_run"):
                parser.error("adoption execution requires sync")
        if parsed.command_path == "experiment create":
            try:
                selector = parse_scope_selector(parsed.issue)
            except ValueError as exc:
                parser.error(str(exc))
            if not isinstance(selector, ScopeIdSelector) or selector.kind != "issue" or "-local-" in selector.id:
                parser.error("experiment create requires an Issue")
            parsed.issue = selector.id
    if (
        parsed.command_path in ("worktree show", "worktree remove", "worktree bootstrap")
        and not Path(parsed.worktree_ref).expanduser().is_absolute()
    ):
        parser.error("worktree reference requires an absolute path; registered aliases were retired")
    if parsed.command_path == "active clear" and bool(parsed.from_target) == bool(parsed.all):
        parser.error("active clear requires exactly one of --from or --all")
    if parsed.command_path == "canonical unregister":
        from spec_dock.runtime.domain.canonical_layout import exact_absolute_path

        if any(key in common for key in ("project", "expect_current", "expect_backend")):
            parser.error("canonical unregister does not accept --project, --expect-current or --expect-backend")
        for option, paths in (("--catalog", parsed.catalog), ("--state-root", parsed.state_root)):
            if paths is not None and (len(paths) != 1 or not exact_absolute_path(paths[0])):
                parser.error(f"{option} requires one exact absolute path")
        parsed.catalog = parsed.catalog[0]
        parsed.state_root = parsed.state_root[0] if parsed.state_root else None
    if parsed.command_path == "canonical sync":
        if parsed.loop and not parsed.registered:
            parser.error("--loop applies only with --registered")
        if parsed.detach and not parsed.loop:
            parser.error("--detach applies only with --loop")
        if parsed.state_root is not None and not Path(parsed.state_root).is_absolute():
            parser.error("--state-root requires an absolute path")
    if not accepts_common_option(parsed.command_path, "--dry-run") and common.get("dry_run"):
        # These leaves have no planning mode; refusing is safer than silently saving, pushing or restoring.
        parser.error(f"{parsed.command_path} has no --dry-run; spec-dock canonical status shows the current state")
    if not accepts_common_option(parsed.command_path, "--offline") and common.get("offline"):
        parser.error(f"{parsed.command_path} needs origin; it has no --offline mode")
    if parsed.command_path == "canonical resume" and parsed.adopt_remote and parsed.push_local:
        parser.error("canonical resume takes one of --adopt-remote or --push-local")
    if parsed.command_path == "canonical accept" and not parsed.paths and not parsed.deletions:
        parser.error("canonical accept requires paths or --deletions")
    if parsed.command_path == "branch create" and not parsed.base:
        parser.error("branch create requires --base")
    if not accepts_common_option(parsed.command_path, "--yes") and common.get("yes"):
        parser.error("--yes applies only to changing commands")
    for key in (*_COMMON_SWITCHES.values(), *_COMMON_VALUES.values()):
        setattr(parsed, key, common.get(key, False if key in _COMMON_SWITCHES.values() else None))
    if not accepts_common_option(parsed.command_path, "--lock-timeout") and parsed.lock_timeout is not None:
        parser.error("--lock-timeout applies only to work start and branch switch")
    parsed.non_interactive = bool(parsed.non_interactive or parsed.json)
    parsed.lock_timeout = 5.0 if parsed.lock_timeout is None else parsed.lock_timeout
    parsed.timeout = _default_timeout(parsed.command_path) if parsed.timeout is None else parsed.timeout
    return parsed


def parse_vnext_output(
    argv: Sequence[str], *, engine_version: str | None = None, engine_digest: str | None = None, public_v2: bool = False
) -> ParseOutcome:
    json_mode = _json_requested(argv)
    result: OperationResult[object]
    if _version_arguments(argv) in (["--version"], ["-V"]):
        if engine_version is None:
            return _parse_failure("ENGINE_VERSION_UNAVAILABLE", "engine version is unavailable", json_mode, public_v2)
        if json_mode:
            if public_v2:
                return ParseOutcome(None, 0, render_utility_json("version", "", version=engine_version), "")
            result = OperationResult(
                command="version",
                status="succeeded",
                data=VersionData(engine_version, engine_digest),
                exit_code=0,
            )
            return ParseOutcome(None, 0, render_json(result), "")
        return ParseOutcome(None, 0, f"spec-dock {engine_version}\n", "")
    captured_stdout = StringIO()
    captured_stderr = StringIO()
    try:
        with redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
            namespace = parse_vnext(argv)
    except LegacyCommandError as error:
        return _parse_failure(error.error_code, str(error), json_mode, public_v2)
    except SystemExit as error:
        code = int(error.code or 0)
        if code == 0:
            help_text = captured_stdout.getvalue()
            if json_mode:
                if public_v2:
                    return ParseOutcome(None, 0, render_utility_json("help", help_text), "")
                result = OperationResult(
                    command="help",
                    status="succeeded",
                    data=CliMessageData(help_text),
                    exit_code=0,
                )
                return ParseOutcome(None, 0, render_json(result), "")
            return ParseOutcome(None, 0, help_text, "")
        message = captured_stderr.getvalue().strip().splitlines()[-1]
        return _parse_failure("USAGE_ERROR", message, json_mode, public_v2)
    return ParseOutcome(namespace, None, "", "")


def _version_arguments(argv: Sequence[str]) -> list[str]:
    """Permit a project hint for a utility without resolving that project."""
    remaining: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "--":
            remaining.extend(argv[index:])
            break
        if token == "--json":
            index += 1
            continue
        if token == "--project" and index + 1 < len(argv) and argv[index + 1]:
            index += 2
            continue
        if token.startswith("--project=") and token[len("--project=") :]:
            index += 1
            continue
        remaining.append(token)
        index += 1
    return remaining


def _json_requested(argv: Sequence[str]) -> bool:
    for token in argv:
        if token == "--":
            return False
        if token == "--json":
            return True
    return False


def _parse_failure(code: str, message: str, json_mode: bool, public_v2: bool = False) -> ParseOutcome:
    if json_mode:
        if public_v2:
            return ParseOutcome(None, 2, render_diagnostic_json("cli.parse", code, message, exit_code=2), "")
        result = OperationResult(
            command="cli.parse",
            status="failed",
            data=CliMessageData(None),
            exit_code=2,
            error=Diagnostic(code, message, {}),
        )
        return ParseOutcome(None, 2, render_json(result), "")
    return ParseOutcome(None, 2, "", f"error [{code}] {redact_text(message)}\n")
