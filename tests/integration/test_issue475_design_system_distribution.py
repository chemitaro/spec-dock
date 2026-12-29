"""iss-00475 AC-01/AC-04: installation places the design system; the wheel carries the diagram parts."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import zipfile

import pytest

from spec_dock.cli import main
from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
from spec_dock.runtime.application.scope_render import ScopeRenderSource, read_design_system, render_scope_html
from spec_dock.runtime.infra.git_process import run_git
from spec_dock.runtime.presentation.spec_page import wrap_page
from tests.support.cue import cue_executable
from tests.support.cue_scopes import place_sample

ROOT = Path(__file__).resolve().parents[2]
PROVIDER_ROOT = ROOT / "src/spec_dock/assets/spec_dock/design-system"
DESIGN_SYSTEM_FILES = (
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "code-block.js",
    "ds.css",
    "ds.js",
    "explanation-skeleton.html",
    "vendor/marked.LICENSE.md",
    "vendor/marked.umd.js",
)
PREVIOUS = "b167bf94845084897604b789e8a710600e01a7ba"
PREVIOUS_WITH_NOTICES = "0bdd6681d818abf21d05a48832c9e25d6b9f77eb"


def test_installation_init_places_the_design_system(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "consumer"
    target.mkdir()
    run_git(target, "init", "-q", "--initial-branch=main", mutation=True)
    assert main(["installation", "init", str(target), "--yes", "--json"]) == 0
    created = json.loads(capsys.readouterr().out)["data"]["result"]["created_paths"]
    for name in DESIGN_SYSTEM_FILES:
        assert f"spec-dock/design-system/{name}" in created
        assert (target / "spec-dock/design-system" / name).read_bytes() == (PROVIDER_ROOT / name).read_bytes()
    assert not (target / "spec-dock/design-system/plantuml").exists()
    assert not any(path.name == "plantuml.js" for path in target.rglob("*"))


def test_fresh_wheel_contains_the_diagram_parts_and_manifest(tmp_path: Path) -> None:
    wheel_dir = tmp_path / "wheel"
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(wheel_dir)], cwd=ROOT, check=True, capture_output=True)
    (wheel,) = wheel_dir.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        for name in DESIGN_SYSTEM_FILES:
            assert (
                archive.read(f"spec_dock/assets/spec_dock/design-system/{name}") == (PROVIDER_ROOT / name).read_bytes()
            )
        manifest = json.loads(archive.read("spec_dock/assets/vendor/manifest.json"))
        for entry in manifest["files"]:
            assert f"spec_dock/assets/vendor/{entry['path']}" in names
        assert (
            archive.read("spec_dock/assets/vendor/plantuml/1.2026.6/plantuml.js")
            == (ROOT / "src/spec_dock/assets/vendor/plantuml/1.2026.6/plantuml.js").read_bytes()
        )


@pytest.mark.parametrize("revision", [PREVIOUS, PREVIOUS_WITH_NOTICES])
def test_inline_keeps_the_previous_checkout_but_refuses_a_partial_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, revision: str
) -> None:
    # Use the actual published files, including the old Marked source map comment.
    for name in DESIGN_SYSTEM_FILES:
        if revision == PREVIOUS and name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            continue
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(
            subprocess.check_output(
                ["git", "--no-replace-objects", "cat-file", "blob", f"{revision}:spec-dock/design-system/{name}"],
                cwd=ROOT,
                env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
            )
        )
    monkeypatch.chdir(tmp_path)
    old = read_design_system(Path())
    page = wrap_page("本文", title="文書", design_system_base="", vendor_base=None, embedded=old)
    assert (tmp_path / "ds.css").read_text(encoding="utf-8") in page
    assert old.scripts[0] == (tmp_path / "vendor/marked.umd.js").read_bytes()
    assert ("document-design v1.1.1" in page) == (revision == PREVIOUS_WITH_NOTICES)
    assert "document-design v1.2.0" not in page and "Marked 18.0.14" in page
    assert "ds-source-format" not in page
    assert "Copyright (c) 2018+, MarkedJS" in page
    for name in ("code-block.js", "ds.js"):
        path = tmp_path / name
        previous = path.read_bytes()
        path.write_bytes((PROVIDER_ROOT / name).read_bytes())
        with pytest.raises(CanonicalCommandError) as raised:
            read_design_system(tmp_path)
        assert (raised.value.code, raised.value.exit_code) == ("DESIGN_SYSTEM_MISSING", 3)
        path.write_bytes(previous)
    if revision == PREVIOUS_WITH_NOTICES:
        return
    for name in ("code-block.js", "ds.js"):
        (tmp_path / name).write_bytes((PROVIDER_ROOT / name).read_bytes())
    with pytest.raises(CanonicalCommandError) as raised:
        read_design_system(tmp_path)
    assert (raised.value.code, raised.value.exit_code) == ("DESIGN_SYSTEM_MISSING", 3)
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "ds.css"):
        (tmp_path / name).write_bytes((PROVIDER_ROOT / name).read_bytes())
    with pytest.raises(CanonicalCommandError) as raised:
        read_design_system(tmp_path)
    assert (raised.value.code, raised.value.exit_code) == ("DESIGN_SYSTEM_MISSING", 3)


def test_file_link_to_an_old_checkout_preserves_its_source_format(tmp_path: Path) -> None:
    cue_executable()
    folder = place_sample(tmp_path / "scope", "issue-light-minimal")
    src = ScopeRenderSource("iss-00001", "issue", "本文", folder, tmp_path)
    ds = tmp_path / "spec-dock/design-system"
    ds.mkdir(parents=True)
    (ds / "ds.js").write_bytes(
        subprocess.check_output(
            ["git", "--no-replace-objects", "cat-file", "blob", f"{PREVIOUS}:spec-dock/design-system/ds.js"],
            cwd=ROOT,
            env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
        )
    )
    linked = render_scope_html(src, design_system_base=ds.as_uri() + "/", vendor_base=None)
    assert "ds-source-format" not in linked
    dashboard = render_scope_html(src, design_system_base="/ds/", vendor_base="/vendor/")
    assert '<meta name="ds-source-format" content="v1">' in dashboard
