"""The default-branch check judges one commit tree by the six rules of Epic design chapter 8."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application.canonical_check import evaluate_commit_tree
from spec_dock.runtime.infra.commit_tree import TreeEntry, TreeEntryKind
from spec_dock.runtime.infra.static_assets import StaticAsset

if TYPE_CHECKING:
    from collections.abc import Mapping

    from spec_dock.runtime.application.canonical_check import CheckOutcome

VERSION = "0.3.0"
IGNORE = b"# spec-dock runtime\n.agent/\n/.canonical/\n/initiatives\n!/initiatives/\n"
OLD_IGNORE = b"# spec-dock runtime\n.agent/\n"
DECLARATION = json.dumps({"schema_version": 4, "writer_protocol": "specdock.worktree-writer/v1"}).encode()


def _asset(path: str, payload: bytes, *, init_only: bool = False, old: tuple[bytes, ...] = ()) -> StaticAsset:
    digest = hashlib.sha256(payload).hexdigest()
    return StaticAsset(path, payload, digest, 0o644, init_only, tuple(hashlib.sha256(item).hexdigest() for item in old))


ASSETS = (
    _asset("spec-dock/.gitignore", IGNORE, old=(OLD_IGNORE,)),
    _asset("spec-dock/docs/README.md", b"current docs\n", old=(b"old docs\n",)),
    _asset("spec-dock/system/spec-dock-version", f"{VERSION}\n".encode(), old=(b"0.2.4\n",)),
    _asset("spec-dock/workspace.json", b'{"schema_version":4}\n', init_only=True),
)


def _valid_files() -> dict[str, bytes]:
    files = {asset.path: asset.payload for asset in ASSETS if not asset.init_only}
    files["spec-dock/workspace.json"] = DECLARATION
    files["src/app.py"] = b"print('code')\n"
    return files


def _evaluate(
    files: Mapping[str, bytes],
    kinds: Mapping[str, TreeEntryKind] | None = None,
    *,
    running_version: str = VERSION,
) -> CheckOutcome:
    kinds = kinds or {}
    blobs = {f"oid-{index}": payload for index, payload in enumerate(files.values())}
    entries = tuple(TreeEntry(path, kinds.get(path, "regular"), f"oid-{index}") for index, path in enumerate(files))
    ordered = tuple(sorted(entries, key=lambda entry: entry.path.encode()))
    return evaluate_commit_tree(
        ordered, lambda entry: blobs[entry.object_id], assets=ASSETS, running_version=running_version
    )


def test_a_tree_without_specs_and_with_intact_static_files_passes() -> None:
    outcome = _evaluate(_valid_files())
    assert outcome.failures == () and outcome.warnings == ()
    assert outcome.version_file == VERSION


def _codes(outcome: CheckOutcome) -> list[tuple[str, object]]:
    return [(failure.code, failure.details["path"]) for failure in outcome.failures]


@pytest.mark.parametrize(
    ("added", "kind"),
    [
        (("spec-dock/initiatives/init-00001-plan/requirement.md", "spec-dock/initiatives/README.md"), "regular"),
        (("spec-dock/initiatives",), "symlink"),
        (("spec-dock/initiatives",), "gitlink"),
    ],
)
def test_every_spec_path_is_one_failure_with_its_path_and_next_step(added: tuple[str, ...], kind: str) -> None:
    files = _valid_files()
    files.update(dict.fromkeys(added, b"spec\n"))
    outcome = _evaluate(files, dict.fromkeys(added, kind))  # type: ignore[arg-type]
    assert _codes(outcome) == [("SPEC_PATH_TRACKED", path) for path in sorted(added, key=str.encode)]
    for failure in outcome.failures:
        assert failure.details["entry"] == kind
        assert "git rm -r --cached -- spec-dock/initiatives" in str(failure.details["next_step"])


def test_catalog_paths_and_scope_metadata_are_reported_once_in_rule_order() -> None:
    files = _valid_files()
    files.update({
        "spec-dock/.canonical": b"",
        "spec-dock/.meta.json": b"{}",
        "spec-dock/artifacts/old/.meta.json": b"{}",
        "spec-dock/initiatives/init-00001-plan/.meta.json": b"{}",
        "src/.meta.json": b"{}",
        "spec-dock/.canonicalx/file": b"not the catalog",
    })
    outcome = _evaluate(files, {"spec-dock/.canonical": "gitlink"})
    assert _codes(outcome) == [
        ("SPEC_PATH_TRACKED", "spec-dock/initiatives/init-00001-plan/.meta.json"),
        ("CATALOG_PATH_TRACKED", "spec-dock/.canonical"),
        ("SCOPE_METADATA_TRACKED", "spec-dock/.meta.json"),
        ("SCOPE_METADATA_TRACKED", "spec-dock/artifacts/old/.meta.json"),
    ]
    catalog, metadata = outcome.failures[1], outcome.failures[2]
    assert catalog.details["entry"] == "gitlink"
    assert "git rm -r --cached -- spec-dock/.canonical" in str(catalog.details["next_step"])
    assert "git rm --cached" in str(metadata.details["next_step"])


def test_a_schema_three_declaration_is_one_failure_and_the_other_rules_still_run() -> None:
    files = _valid_files()
    files["spec-dock/workspace.json"] = json.dumps({"schema_version": 3, "writer_protocol": "unknown/v0"}).encode()
    files["spec-dock/initiatives/init-00001-plan/.meta.json"] = b"{}"
    outcome = _evaluate(files)
    assert _codes(outcome) == [
        ("SPEC_PATH_TRACKED", "spec-dock/initiatives/init-00001-plan/.meta.json"),
        ("WORKSPACE_NOT_MIGRATED", "spec-dock/workspace.json"),
    ]
    migrated = outcome.failures[1]
    assert migrated.details["schema_version"] == 3
    assert "scripts/migrate-to-canonical/README.md" in str(migrated.details["next_step"])


@pytest.mark.parametrize(
    ("payload", "kind", "reason", "next_step"),
    [
        (None, "regular", "missing", "Commit spec-dock/workspace.json as"),
        (DECLARATION, "symlink", "not-regular", "Commit spec-dock/workspace.json as"),
        (b"{not json", "regular", "invalid-json", "Commit spec-dock/workspace.json as"),
        (b"\xff\xfe", "regular", "invalid-json", "Commit spec-dock/workspace.json as"),
        (b"[4]", "regular", "invalid-json", "Commit spec-dock/workspace.json as"),
        (
            b'{"schema_version": 4, "schema_version": 4, "writer_protocol": "specdock.worktree-writer/v1"}',
            "regular",
            "duplicate-member",
            "Commit spec-dock/workspace.json as",
        ),
        (
            b'{"schema_version": 3, "writer_protocol": "x", "writer_protocol": "y"}',
            "regular",
            "duplicate-member",
            "Commit spec-dock/workspace.json as",
        ),
        (
            b'{"schema_version": 4, "writer_protocol": "specdock.worktree-writer/v1", "x": {"a": 1, "a": 2}}',
            "regular",
            "duplicate-member",
            "Commit spec-dock/workspace.json as",
        ),
        (
            b'{"schema_version": true, "writer_protocol": "specdock.worktree-writer/v1"}',
            "regular",
            "unknown-schema",
            "Commit spec-dock/workspace.json as",
        ),
        (
            b'{"schema_version": "4", "writer_protocol": "specdock.worktree-writer/v1"}',
            "regular",
            "unknown-schema",
            "Commit spec-dock/workspace.json as",
        ),
        (
            b'{"schema_version": 5, "writer_protocol": "specdock.worktree-writer/v1"}',
            "regular",
            "unknown-schema",
            "Install the SpecDock version named by spec-dock/system/spec-dock-version",
        ),
        (
            b'{"schema_version": 4, "writer_protocol": "specdock.unknown/v9"}',
            "regular",
            "unknown-writer-protocol",
            "Commit spec-dock/workspace.json as",
        ),
    ],
)
def test_an_unusable_declaration_names_its_reason_and_next_step(
    payload: bytes | None, kind: TreeEntryKind, reason: str, next_step: str
) -> None:
    files = _valid_files()
    if payload is None:
        del files["spec-dock/workspace.json"]
    else:
        files["spec-dock/workspace.json"] = payload
    outcome = _evaluate(files, {"spec-dock/workspace.json": kind})
    assert _codes(outcome) == [("WORKSPACE_DECLARATION_INVALID", "spec-dock/workspace.json")]
    assert outcome.failures[0].details["reason"] == reason
    assert str(outcome.failures[0].details["next_step"]).startswith(next_step)


def test_the_old_writer_protocol_fails_because_writing_commands_require_the_worktree_writer() -> None:
    files = _valid_files()
    files["spec-dock/workspace.json"] = b'{"schema_version": 4, "writer_protocol": "specdock.writer/v1"}'
    outcome = _evaluate(files)
    assert _codes(outcome) == [("WORKSPACE_DECLARATION_INVALID", "spec-dock/workspace.json")]
    assert outcome.failures[0].details["reason"] == "unknown-writer-protocol"
    assert "specdock.worktree-writer/v1" in outcome.failures[0].message
    assert str(outcome.failures[0].details["next_step"]).startswith("Commit spec-dock/workspace.json as")


@pytest.mark.parametrize(
    ("change", "classification"),
    [("modified", "unknown"), ("deleted", "missing"), ("symlink", "unsafe"), ("gitlink", "unsafe")],
)
def test_a_broken_static_asset_is_one_failure_with_its_classification(change: str, classification: str) -> None:
    files = _valid_files()
    kinds: dict[str, TreeEntryKind] = {}
    path = "spec-dock/docs/README.md"
    if change == "modified":
        files[path] = b"locally edited docs\n"
    elif change == "deleted":
        del files[path]
    else:
        kinds[path] = change  # type: ignore[assignment]
    outcome = _evaluate(files, kinds)
    assert _codes(outcome) == [("STATIC_ASSET_INVALID", path)]
    failure = outcome.failures[0]
    assert failure.details["classification"] == classification
    assert "spec-dock installation update" in str(failure.details["next_step"])


def test_known_old_assets_pass_and_init_only_assets_are_left_to_the_declaration_rule() -> None:
    files = _valid_files()
    files["spec-dock/docs/README.md"] = b"old docs\n"
    assert files["spec-dock/workspace.json"] != ASSETS[-1].payload
    assert _evaluate(files).failures == ()


def test_a_known_old_gitignore_without_the_three_lines_is_one_failure() -> None:
    files = _valid_files()
    files["spec-dock/.gitignore"] = OLD_IGNORE
    outcome = _evaluate(files)
    assert _codes(outcome) == [("IGNORE_RULES_MISSING", "spec-dock/.gitignore")]
    failure = outcome.failures[0]
    assert failure.details["missing_lines"] == ["/.canonical/", "/initiatives", "!/initiatives/"]
    assert failure.details["misordered"] is False
    # A known older shipped file is replaced by installation update; a hand edit would make it unknown.
    assert "spec-dock installation update" in str(failure.details["next_step"])


def test_the_negation_must_follow_the_link_rule_or_real_spec_directories_would_be_ignored() -> None:
    files = _valid_files()
    files["spec-dock/.gitignore"] = b".agent/\n!/initiatives/\n/.canonical/\n/initiatives\n"
    outcome = _evaluate(files)
    assert _codes(outcome) == [
        ("STATIC_ASSET_INVALID", "spec-dock/.gitignore"),
        ("IGNORE_RULES_MISSING", "spec-dock/.gitignore"),
    ]
    assert outcome.failures[1].details["missing_lines"] == []
    assert outcome.failures[1].details["misordered"] is True
    next_step = str(outcome.failures[1].details["next_step"])
    assert (
        "Merge the shipped spec-dock/.gitignore" in next_step
        and "/.canonical/, /initiatives, !/initiatives/" in next_step
    )


def test_line_endings_and_trailing_spaces_do_not_hide_the_three_lines() -> None:
    files = _valid_files()
    files["spec-dock/.gitignore"] = IGNORE.replace(b"\n", b"  \r\n")
    assert _codes(_evaluate(files)) == [("STATIC_ASSET_INVALID", "spec-dock/.gitignore")]


def test_a_missing_gitignore_is_reported_once_as_a_missing_asset() -> None:
    files = _valid_files()
    del files["spec-dock/.gitignore"]
    assert _codes(_evaluate(files)) == [("STATIC_ASSET_INVALID", "spec-dock/.gitignore")]


def test_a_different_running_version_is_a_warning_not_a_failure() -> None:
    outcome = _evaluate(_valid_files(), running_version="0.4.0")
    assert outcome.failures == ()
    (warning,) = outcome.warnings
    assert warning.code == "SPEC_DOCK_VERSION_MISMATCH"
    assert warning.details["path"] == "spec-dock/system/spec-dock-version"
    assert (warning.details["expected"], warning.details["actual"]) == ("0.4.0", VERSION)
    assert "spec-dock/system/spec-dock-version" in str(warning.details["next_step"])


def test_a_missing_version_file_fails_as_an_asset_without_a_version_warning() -> None:
    files = _valid_files()
    del files["spec-dock/system/spec-dock-version"]
    outcome = _evaluate(files, running_version="0.4.0")
    assert _codes(outcome) == [("STATIC_ASSET_INVALID", "spec-dock/system/spec-dock-version")]
    assert outcome.warnings == () and outcome.version_file is None


def test_an_unreadable_version_file_warns_with_no_actual_version() -> None:
    files = _valid_files()
    files["spec-dock/system/spec-dock-version"] = b"\xff\n"
    outcome = _evaluate(files)
    assert _codes(outcome) == [("STATIC_ASSET_INVALID", "spec-dock/system/spec-dock-version")]
    (warning,) = outcome.warnings
    assert warning.details["actual"] is None and outcome.version_file is None


def test_a_known_older_version_file_is_only_a_warning_and_an_unknown_one_also_fails() -> None:
    files = _valid_files()
    files["spec-dock/system/spec-dock-version"] = b"0.2.4\n"
    outcome = _evaluate(files)
    assert outcome.failures == () and [warning.details["actual"] for warning in outcome.warnings] == ["0.2.4"]
    files["spec-dock/system/spec-dock-version"] = b"0.2.9\n"
    outcome = _evaluate(files)
    assert _codes(outcome) == [("STATIC_ASSET_INVALID", "spec-dock/system/spec-dock-version")]
    assert [warning.details["actual"] for warning in outcome.warnings] == ["0.2.9"]


def test_a_deeply_nested_declaration_is_one_invalid_declaration_not_a_crash() -> None:
    files = _valid_files()
    files["spec-dock/workspace.json"] = b"[" * 100_000
    files["spec-dock/initiatives/README.md"] = b"spec"
    outcome = _evaluate(files)
    assert _codes(outcome) == [
        ("SPEC_PATH_TRACKED", "spec-dock/initiatives/README.md"),
        ("WORKSPACE_DECLARATION_INVALID", "spec-dock/workspace.json"),
    ]
    assert outcome.failures[1].details["reason"] == "invalid-json"


def test_the_check_uses_the_c3_ignore_lines_of_canonical_link() -> None:
    from spec_dock.runtime.application.canonical_check import SPEC_DOCK_IGNORE_LINES
    from spec_dock.runtime.domain.canonical_layout import GITIGNORE_LINES

    assert SPEC_DOCK_IGNORE_LINES is GITIGNORE_LINES


def test_only_the_design_system_shipped_before_both_notices_can_lack_them() -> None:
    from dataclasses import replace

    from spec_dock.runtime.application import canonical_check
    from spec_dock.runtime.infra.static_assets import package_static_assets

    # Use real inventory fingerprints so the test also runs from a shallow clone without the old vendor files.
    prefix = "spec-dock/design-system/"
    assets = {a.path: a for a in package_static_assets() if not a.init_only}
    original = {path: a.sha256 for path, a in assets.items()}
    notices = (prefix + "LICENSE", prefix + "THIRD_PARTY_NOTICES.md")
    legacy = {path: digest for path, digest in original.items() if path not in notices}
    for name, index in (("ds.css", 0), ("vendor/marked.umd.js", 0), ("ds.js", 1), ("code-block.js", 0)):
        legacy[prefix + name] = assets[prefix + name].known_old_sha256[index]

    def check(digests: dict[str, str], kinds: Mapping[str, TreeEntryKind] | None = None) -> tuple[set[str], list[str]]:
        entries = {p: TreeEntry(p, (kinds or {}).get(p, "regular"), p) for p in digests}
        failures, warnings = canonical_check.evaluate_static_assets(
            tuple(assets.values()), entries, lambda entry: digests[entry.path]
        )
        for failure in failures:
            assert failure.code == "STATIC_ASSET_INVALID"
        for warning in warnings:
            assert "installation show" in str(warning.details["next_step"])
            assert warning.details["paths"] == list(notices)
        return {str(f.details["path"]) for f in failures}, [w.code for w in warnings]

    assert check(original) == (set(), [])
    assert check(legacy) == (set(), ["STATIC_ASSET_UPDATE_AVAILABLE"])
    prior = "spec-dock/docs/README.md"
    assert check({**legacy, prior: assets[prior].known_old_sha256[0]}) == (set(), ["STATIC_ASSET_UPDATE_AVAILABLE"])

    for missing, present in (notices, notices[::-1]):
        assert check({**legacy, present: original[present]})[0] == {missing}
        assert check({**legacy, present: "bad"})[0] == set(notices)
        assert check({**legacy, present + "/child": "data"})[0] == set(notices)
        for kind in ("symlink", "gitlink", "other"):
            assert check({**legacy, present: original[present]}, {present: kind})[0] == set(notices)
    for path in (prefix + "code-block.js", prefix + "vendor/marked.LICENSE.md", prior):
        assert path in check({k: v for k, v in legacy.items() if k != path})[0]
        assert path in check({**legacy, path: "modified"})[0]
        assert path in check(legacy, {path: "symlink"})[0]
    for name in ("ds.css", "vendor/marked.umd.js", "ds.js", "code-block.js"):
        path = prefix + name
        assert check({**legacy, path: original[path]})[0] == set(notices)
    renderer = prefix + "ds.js"
    assert check({**legacy, renderer: assets[renderer].known_old_sha256[0]})[0] == set(notices)
    # A subsequent inventory may recognize today's bytes as old. They still need both notices.
    for path, asset in assets.items():
        if path.startswith(prefix):
            assets[path] = replace(asset, sha256="f" * 64, known_old_sha256=(*asset.known_old_sha256, asset.sha256))
    assert check({p: d for p, d in original.items() if p not in notices}) == (set(notices), [])
    assert check(legacy) == (set(), ["STATIC_ASSET_UPDATE_AVAILABLE"])
