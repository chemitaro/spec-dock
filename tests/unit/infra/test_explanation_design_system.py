"""iss-00475 R-01〜R-04: the shipped explanation design system and its thin skeleton."""

from __future__ import annotations

import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from spec_dock.runtime.infra.static_assets import package_static_assets

REPO_ROOT = Path(__file__).resolve().parents[3]
PROVIDER_ROOT = REPO_ROOT / "src/spec_dock/assets/spec_dock/design-system"
DOGFOOD_ROOT = REPO_ROOT / "spec-dock/design-system"
VENDOR_MANIFEST = REPO_ROOT / "src/spec_dock/assets/vendor/manifest.json"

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
# Raw Git blobs from chemitaro/document-design v1.2.0, independent of the installation inventory.
UPSTREAM_COPY_SHA256 = {
    "LICENSE": "ab83c43e6abe9389118fc86c34298e08283b7d7d3c2452fa619ebe6fd43e9bdd",
    "THIRD_PARTY_NOTICES.md": "762be237fa8babd562291ad562faa449e4c0b8c3f87da082ef216274ed2f23f4",
    "ds.css": "102652645d3ad98420a52ec20fccf69ec1e9e26a6518c82b0512d5f5e46ce792",
    "vendor/marked.umd.js": "c9bfda1cfc29c9823208540eebda1480d68f842a97c07e408fd0974f907972f8",
    "vendor/marked.LICENSE.md": "8e3a3f82f59a60958f56ca08f445647c32a4733dc7ca6c2c46f6eb898471ab9c",
}
KNOWN_OLD = {
    "code-block.js": ("88edeaf298fea07318fb01720ff6e113dd3d2be77faf2333965cb76e396a099d",),
    "ds.css": ("b6fb9e3ea931e3593ad93d61b0ace454287e93a4502680cb0755811302ff2d24",),
    "ds.js": (
        "62fdbae5e67ed6b033c09c5dcb2fc8dea7cadad4c024cb4a0b9f16e93dc3698f",
        "1597eff4314b940c9bac031a02c00f28b11dd6a3b8c581f069722eecdca0dc4b",
    ),
    "vendor/marked.umd.js": ("21568877a938d2c4e7d74e27f18e60da96bb73a68809610ca39216e1efebae62",),
}
SKELETON_MARKER = "<!-- spec-dock:explanation-skeleton -->"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_design_system_files_are_static_assets_in_the_package() -> None:
    shipped = {a.path: a for a in package_static_assets() if a.path.startswith("spec-dock/design-system/")}
    assert sorted(shipped) == [f"spec-dock/design-system/{name}" for name in DESIGN_SYSTEM_FILES]
    for name in DESIGN_SYSTEM_FILES:
        asset = shipped[f"spec-dock/design-system/{name}"]
        assert asset.payload == (PROVIDER_ROOT / name).read_bytes()
        assert asset.mode == 0o644 and not asset.init_only
        assert asset.known_old_sha256 == KNOWN_OLD.get(name, ())


@pytest.mark.parametrize("name", DESIGN_SYSTEM_FILES)
def test_dogfood_copy_matches_the_provider_byte_exact(name: str) -> None:
    assert (DOGFOOD_ROOT / name).read_bytes() == (PROVIDER_ROOT / name).read_bytes()


@pytest.mark.parametrize("name", sorted(UPSTREAM_COPY_SHA256))
def test_unmodified_files_match_the_upstream_copy(name: str) -> None:
    assert _sha256(PROVIDER_ROOT / name) == UPSTREAM_COPY_SHA256[name]


def _js_constant(source: str, name: str) -> str:
    match = re.search(rf'const {name} = "([^"]+)";', source)
    assert match, name
    return match.group(1)


def test_ds_js_part_versions_match_the_bundled_manifest() -> None:
    source = (PROVIDER_ROOT / "ds.js").read_text(encoding="utf-8")
    manifest = json.loads(VENDOR_MANIFEST.read_text(encoding="utf-8"))
    versions = {p["name"]: p["version"] for p in manifest["packages"]}
    assert _js_constant(source, "PLANTUML_URL") == f"https://unpkg.com/@plantuml/core@{versions['@plantuml/core']}"
    assert _js_constant(source, "HLJS_URL") == (
        f"https://unpkg.com/@highlightjs/cdn-assets@{versions['@highlightjs/cdn-assets']}/highlight.min.js"
    )
    for package in manifest["packages"]:
        assert f'"{package["directory"]}/"' in source
    scripts = {Path(f["path"]).name: f["sha256"] for f in manifest["files"] if f["path"].endswith(".js")}
    assert set(scripts) == {"highlight.min.js", "plantuml.js", "viz-global.js", "emoji.js", "openiconic.js"}
    for name, digest in scripts.items():
        integrity = base64.b64encode(bytes.fromhex(digest)).decode("ascii")
        assert f'"{name}": "sha256-{integrity}"' in source


def test_ds_js_is_exactly_the_manual_runtime_and_host() -> None:
    script = (PROVIDER_ROOT / "ds.js").read_bytes()
    host = (REPO_ROOT / "scripts/design-system-host.js").read_bytes()
    assert host and script.endswith(host)
    runtime = script[: -len(host)]
    assert hashlib.sha256(runtime).hexdigest() == "4faf1e664076ff34f426adee7f07b2318f416164325b7fc704199ec35aa9ad33"
    assert _js_constant(runtime.decode(), "VERSION") == "1.2.0"


def test_design_system_in_node() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is required for the design system tests")
    subprocess.run([node, REPO_ROOT / "tests/js/design_system.mjs"], check=True, timeout=30)


def test_one_code_block_draws_the_pages_and_the_human_tasks() -> None:
    part = (PROVIDER_ROOT / "code-block.js").read_text(encoding="utf-8")
    assert "ds-code__copy" in part and "ds-code__raw" in part and 'execCommand("copy")' in part
    body = (REPO_ROOT / "src/spec_dock/assets/dashboard/views/todos/body.js").read_text(encoding="utf-8")
    page = (PROVIDER_ROOT / "ds.js").read_text(encoding="utf-8")
    assert "DSCode.element(" in body and "codeTools.html(text, info, pins)" in page
    assert "codeTools.hydrate(fig)" in page
    assert "ds-code__raw" not in body and "execCommand" not in body


class _Shape(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.sources: list[str] = []
        self._in_source = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        self.tags.append((tag, attributes))
        if tag == "script" and attributes.get("id") == "ds-source":
            self._in_source = True
            self.sources.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._in_source = False

    def handle_data(self, data: str) -> None:
        if self._in_source:
            self.sources[-1] += data


@pytest.fixture(scope="module")
def skeleton() -> tuple[str, _Shape]:
    text = (PROVIDER_ROOT / "explanation-skeleton.html").read_text(encoding="utf-8")
    shape = _Shape()
    shape.feed(text)
    return text, shape


def test_skeleton_has_exactly_one_markdown_source_with_a_title(skeleton: tuple[str, _Shape]) -> None:
    _text, shape = skeleton
    sources = [a for t, a in shape.tags if t == "script" and a.get("id") == "ds-source"]
    assert len(sources) == 1 and sources[0].get("type") == "text/markdown"
    body = shape.sources[0].lstrip("\n")
    front = re.match(r"---\n(.*?)\n---\n", body, re.S)
    assert front and re.search(r"^title: \S", front.group(1), re.M)


def test_skeleton_loads_only_the_shared_design_system(skeleton: tuple[str, _Shape]) -> None:
    text, shape = skeleton
    styles = [a for t, a in shape.tags if t == "link" and a.get("rel") == "stylesheet"]
    scripts = [a for t, a in shape.tags if t == "script" and a.get("id") != "ds-source"]
    assert [a.get("href") for a in styles] == ["../../../design-system/ds.css"]
    assert [a.get("src") for a in scripts] == ["../../../design-system/ds.js"]
    assert not [t for t, _a in shape.tags if t == "style"]
    assert "http://" not in text and "https://" not in text


def test_skeleton_carries_the_marker_a_diagram_and_a_code_block_without_placeholders(
    skeleton: tuple[str, _Shape],
) -> None:
    _text, shape = skeleton
    body = shape.sources[0]
    assert body.count(SKELETON_MARKER) == 1
    assert len(re.findall(r"^```plantuml\b", body, re.M)) == 1
    assert re.search(r"^```(?!plantuml)[a-z]+\s*$", body, re.M)
    assert not re.search(r"<[A-Z_]+>|\{\{", body)
