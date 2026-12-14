from __future__ import annotations

import hashlib
from itertools import product
import json
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application.project_context import resolve_context
from tests.cli_runtime.experiments.test_issue716_diff import contents, restore
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld


def test_compare_cartesian_table() -> None:
    from spec_dock.runtime.domain.experiment_comparison import compare_rows

    path = "02000-02999/iss-02003/design.cue"
    values = [None, ("100644", b""), ("100644", b"a"), ("100644", b"b"), ("100755", b"a")]
    table = {
        (True, True, True): "unchanged",
        (False, True, False): "current_only",
        (True, False, False): "experiment_only",
        (False, False, True): "same_change",
        (False, False, False): "conflict",
    }
    for b, c, e in product(values, repeat=3):
        rows = compare_rows("iss-02003", *[{path: v} if v else {} for v in (b, c, e)])
        if b is c is e is None:
            assert not rows
            continue
        expected = table[b == c, b == e, c == e]
        assert rows[0]["classification"] == expected
        assert rows[0]["eligible"] == (expected == "experiment_only" and b in values[1:4] and e in values[1:4])


def test_compare_disk(world: CanonicalWorld, created: Path, base: str) -> None:
    from spec_dock.runtime.application.experiment_compare import compare

    context = resolve_context(str(world.main), world.main)
    other = created.with_name("exp-b")
    assert world.run("experiment", "create", "exp-b", "iss-2003", "--path", str(other), "--base", base, "--yes")[0] == 0
    side = created / "spec-dock/.agent/experiment-spec"
    configure(side)
    initial = contents(side)
    issue = world.relative("issue", 2003)
    (side / issue / "plan.md").write_text("first")
    git(side, "commit", "-qam", "edit")
    (side / issue / "design.md").write_text("stage")
    git(side, "add", "-A")
    (side / issue / "design.md").write_bytes(initial[str(issue / "design.md")][1])
    (side / issue / "plan.md").write_bytes(b"disk")
    (side / issue / "a\nb").write_bytes(b"\xff")
    (side / issue / ".workbench").mkdir()
    (side / issue / ".workbench/memo").write_text("ignored")
    before = fingerprint(world.main, created, other, world.state)
    patch = world.run("experiment", "diff", "exp-a")[1]["data"]["result"]["patch"]
    files = restore(initial, patch)
    values = [
        {"path": k, "mode": m, "sha256": hashlib.sha256(raw).hexdigest()} for k, (m, raw) in sorted(files.items())
    ]
    result = compare(context, "exp-a", 30).result
    assert (
        result["experiment_sha256"]
        == hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    )
    assert result["current"] == base
    assert result == compare(context, "exp-a", 30).result
    assert before == fingerprint(world.main, created, other, world.state)
    (world.catalog / issue / "plan.md").write_text("advance")
    with pytest.raises(ValueError):
        compare(context, "exp-a", 30)
    git(world.catalog, "commit", "-qam", "advance")
    after = compare(context, "exp-a", 30)
    assert after.result["comparison_sha256"] != result["comparison_sha256"]
    assert any(r["classification"] == "conflict" for r in after.rows)
    assert world.run("experiment", "diff", "exp-a")[1]["data"]["result"]["patch"] == patch


def test_compare_omitted_and_exclusions() -> None:
    from spec_dock.runtime.domain.experiment_comparison import compare_rows

    link = ("120000", b"target")
    item = ("100644", b"")
    paths = ["02000-02999/iss-02003/report.md", "01000-01999/epic-01002/design.cue", "a\nb"]
    rows = compare_rows("iss-02003", {"link": link}, {"link": link}, dict.fromkeys(paths, item))
    assert [r["path"] for r in rows] == sorted([*paths, "link"])
    assert all(not r["eligible"] for r in rows)
    assert rows[-1]["omitted"] and rows[-1]["classification"] == "unchanged"


def test_compare_invalid_inputs(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application.experiment_compare import compare

    context = resolve_context(str(world.main), world.main)
    relative = world.relative("issue", 2003) / "plan.md"
    path = world.catalog / relative
    original = path.read_bytes()
    git(world.catalog, "update-index", "--assume-unchanged", str(relative))
    path.write_bytes(b"hidden")
    with pytest.raises(ValueError):
        compare(context, "exp-a", 30)
    path.write_bytes(original)
    unsafe = path.with_name("plan.cue")
    unsafe.mkdir()
    with pytest.raises(ValueError):
        compare(context, "exp-a", 30)
    unsafe.rmdir()
    conflict = path.with_name("plan.conflict-local.md")
    conflict.touch()
    with pytest.raises(ValueError):
        compare(context, "exp-a", 30)
    conflict.unlink()
    record = world.main / ".git/spec-dock-experiments/v1/records/exp-a.json"
    raw = record.read_bytes()
    for key, value in [
        ("omitted_links", ["fake"]),
        ("base", "0" * 40),
        ("phase", "removing"),
        ("ancestors", ["epic-01002", "init-00002"]),
    ]:
        record.write_text(json.dumps({**json.loads(raw), key: value}))
        with pytest.raises(ValueError):
            compare(context, "exp-a", 30)
    record.write_bytes(raw)
    git(created / "spec-dock/.agent/experiment-spec", "remote", "add", "extra", "file:///unused")
    with pytest.raises(ValueError):
        compare(context, "exp-a", 30)


def test_compare_ignored_scratch_is_not_input(world: CanonicalWorld, created: Path) -> None:
    issue = world.catalog / world.relative("issue", 2003)
    (issue / ".workbench").mkdir()
    (issue / ".workbench/notes.md").write_text("ignored scratch")
    code, p = world.run("experiment", "compare", "exp-a")
    assert code == 0 and "notes.md" not in str(p), p
