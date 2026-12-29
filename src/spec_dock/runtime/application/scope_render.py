"""Draw one CUE Scope as HTML (iss-00476; the drawing entry of contract K5, epic-00425 R-F1).

Entry for hosts such as the dashboard server (epic-00427)::

    from spec_dock.runtime.application.scope_render import ScopeRenderSource, render_scope_html

    html = render_scope_html(
        ScopeRenderSource(scope_id="iss-00476", kind="issue", title="Render CUE Specs As HTML",
                          directory=<the Scope directory>, repository_root=<the checkout root>),
        design_system_base="/design-system/",  # URL head that serves ds.css and ds.js (spec-dock/design-system/)
        vendor_base="/vendor/",                # URL head of the bundled diagram parts, or None for the CDN
    )

`embed_design_system=<the spec-dock/design-system directory>` (iss-00489) carries ds.css, ds.js,
code-block.js, vendor/marked.umd.js and the matching notices inside the page. An incomplete or unverified
set stops with DESIGN_SYSTEM_MISSING (exit 3). The default None keeps the links.

The Scope is evaluated once by I-2's check (contract K1; `cue` v0.17.1 or later on PATH, no network), and the
evaluation is laid out by `presentation.spec_page` in the thin explanation shape. Nothing is written.

Stops with CanonicalCommandError: SCOPE_NOT_CUE (exit 7) for a Markdown Scope, and the codes of `scope check`
(CUE_NOT_FOUND, CUE_VERSION_UNSUPPORTED, CUE_SCHEMA_UNSUPPORTED exit 3; CUE_TIMEOUT, CUE_FAILED exit 5).
A Scope whose evaluation fails (shape errors, both formats) gives a page of its check results only
(`RenderedScope.complete` is False); connection findings are shown at the top of a complete page.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from typing import TYPE_CHECKING, Final

from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
from spec_dock.runtime.application.scope_check import SPEC_FINDINGS, check_scope_documents
from spec_dock.runtime.infra.file_publication import read_regular_file
from spec_dock.runtime.infra.static_assets import classify_static_digest, package_static_assets
from spec_dock.runtime.presentation.spec_page import EmbeddedDesignSystem, page_title, spec_markdown, wrap_page

if TYPE_CHECKING:
    from pathlib import Path

    from spec_dock.runtime.application.scope_check import ScopeCheckReport
    from spec_dock.runtime.presentation.envelope import Diagnostic

SCOPE_NOT_CUE: Final = "SCOPE_NOT_CUE"
SCOPE_RENDER_INCOMPLETE: Final = "SCOPE_RENDER_INCOMPLETE"
DESIGN_SYSTEM_MISSING: Final = "DESIGN_SYSTEM_MISSING"
EMBEDDED_FILES: Final = ("ds.css", "vendor/marked.umd.js", "code-block.js", "ds.js")
_MARKED_NOTICE: Final = "vendor/marked.LICENSE.md"
_PREFIX: Final = "spec-dock/design-system/"
_DESIGN_SOURCE: Final = (
    "Runtime, CSS and Marked 18.0.14 from document-design v1.2.0\n"
    "https://github.com/chemitaro/document-design/tree/b6f65956243699567544c2afa69fa801d23f62e9"
)
_PREVIOUS_SOURCE: Final = (
    "CSS and Marked 18.0.14 from document-design v1.1.1\n"
    "https://github.com/chemitaro/document-design/tree/53bd2e406f7ef425d24885220c82b28685818c2c"
)
# The last renderer before the shared runtime was shipped with both CSS/Marked pairs.
# Its predecessor predates code-block.js, so it is not a valid four-file set.
_PREVIOUS_RENDERER: Final = "1597eff4314b940c9bac031a02c00f28b11dd6a3b8c581f069722eecdca0dc4b"
_INSTALL_STEP: Final = "Run spec-dock installation update in this checkout."
_NOT_CUE_STEP: Final = (
    "Read requirement.md, design.md and plan.md directly; scope render draws only CUE Scopes (requirement.cue)."
)


@dataclass(frozen=True)
class ScopeRenderSource:
    """One Scope to draw. `kind` comes from GitHub, the structure authority (passed to `cue` as -t kind)."""

    scope_id: str
    kind: str
    title: str | None
    directory: Path
    repository_root: Path
    shown: str | None = None  # how errors name the Scope directory; default: relative to repository_root


@dataclass(frozen=True)
class RenderedScope:
    html: str
    report: ScopeCheckReport
    complete: bool  # the evaluation passed and the whole body was drawn
    errors: tuple[Diagnostic, ...]  # errors shown on the page (not findings, not the explanation check)


def render_scope(
    source: ScopeRenderSource,
    *,
    design_system_base: str,
    vendor_base: str | None,
    timeout: float = 30.0,
    embed_design_system: Path | None = None,
) -> RenderedScope:
    """Evaluate and draw one Scope; see the module docstring for the stops."""
    embedded = None if embed_design_system is None else read_design_system(embed_design_system)
    report = check_scope_documents(
        source.directory,
        kind=source.kind,
        shown=source.shown or _shown(source),
        repository_root=source.repository_root,
        timeout=timeout,
    )
    if report.format == "markdown":
        raise CanonicalCommandError(
            SCOPE_NOT_CUE,
            f"{source.scope_id} is a Markdown Scope; scope render draws only CUE Scopes",
            exit_code=7,
            recovery=(_NOT_CUE_STEP,),
            details={"scope_id": source.scope_id, "next_step": _NOT_CUE_STEP},
        )
    errors = tuple(
        error for error in report.errors if error.code != SPEC_FINDINGS and not error.code.startswith("EXPLANATION_")
    )
    evaluation = report.evaluation
    # The level is read from requirement.cue alone, as scope show and scope check read it (K3, R-C2).
    reading = report.assurance
    assurance = {"level": reading.level, "reason": reading.reason} if reading.source == "cue" else None
    title = page_title(source.scope_id, source.title)
    markdown = spec_markdown(
        scope_id=source.scope_id, title=source.title, evaluation=evaluation, assurance=assurance, errors=errors
    )
    page = wrap_page(
        markdown,
        title=title,
        design_system_base=design_system_base,
        vendor_base=vendor_base,
        embedded=embedded,
        legacy_source=embedded is None and design_system_base.startswith("file:") and _old_checkout(source),
    )
    return RenderedScope(page, report, evaluation is not None, errors)


def render_scope_html(
    source: ScopeRenderSource,
    *,
    design_system_base: str,
    vendor_base: str | None,
    timeout: float = 30.0,
    embed_design_system: Path | None = None,
) -> str:
    """The HTML of one CUE Scope (the documented entry of contract K5); see the module docstring."""
    return render_scope(
        source,
        design_system_base=design_system_base,
        vendor_base=vendor_base,
        timeout=timeout,
        embed_design_system=embed_design_system,
    ).html


def _old_checkout(source: ScopeRenderSource) -> bool:
    """Only file links use the checkout's renderer. The Dashboard serves its own."""
    name = _PREFIX + "ds.js"
    try:
        script = read_regular_file(source.repository_root / name).payload
    except (OSError, ValueError):
        # Linking a missing file is still allowed. The command reports the missing installation.
        return False
    asset = next(a for a in package_static_assets() if a.path == name)
    return classify_static_digest(asset, hashlib.sha256(script).hexdigest()) == "known-old"


def read_design_system(directory: Path) -> EmbeddedDesignSystem:
    """Read the assets and their notices, or stop before evaluating the Scope."""
    try:
        root = directory.absolute()
        shipped = {a.path.removeprefix(_PREFIX): a for a in package_static_assets() if a.path.startswith(_PREFIX)}
        parts = {name: read_regular_file(root / name).payload for name in EMBEDDED_FILES}
        digests = {name: hashlib.sha256(payload).hexdigest() for name, payload in parts.items()}
        versions = {name: classify_static_digest(shipped[name], digest) for name, digest in digests.items()}
        for name, version in versions.items():
            if version == "unknown":
                raise ValueError(f"unverified design-system file: {name}")
        if versions["ds.css"] != versions["vendor/marked.umd.js"]:
            raise ValueError("mixed versions of ds.css and vendor/marked.umd.js")
        previous = digests["ds.js"] == _PREVIOUS_RENDERER
        if previous:
            if versions["code-block.js"] != "known-old":
                raise ValueError("mixed versions of ds.js and code-block.js")
        elif any(version != "current" for version in versions.values()):
            raise ValueError("incompatible design-system files")
        required: tuple[str, ...]
        if versions["ds.css"] == "current":
            notices = [_PREVIOUS_SOURCE if previous else _DESIGN_SOURCE]
            required = ("LICENSE", "THIRD_PARTY_NOTICES.md", _MARKED_NOTICE)
        else:
            # The original CSS and Marked are the only previous pair in the inventory.
            notices = ["japanese-explanatory-html 1.0.0 / Marked 18.0.14"]
            required = (_MARKED_NOTICE,)
        css, *scripts = parts.values()
        text = css.decode("utf-8")
        for name in required:
            notice = read_regular_file(root / name).payload
            if notice != shipped[name].payload:
                raise ValueError(f"unverified design-system notice: {name}")
            notices.extend((name, notice.decode("utf-8")))
    except (OSError, ValueError, KeyError) as error:
        raise CanonicalCommandError(
            DESIGN_SYSTEM_MISSING,
            f"the design system cannot be embedded from {directory}: {error}",
            exit_code=3,
            recovery=(_INSTALL_STEP,),
            details={"path": os.fspath(directory), "next_step": _INSTALL_STEP},
        ) from error
    return EmbeddedDesignSystem(text, tuple(scripts), "\n".join(notices), legacy_source=previous)


def _shown(source: ScopeRenderSource) -> str:
    try:
        return source.directory.relative_to(source.repository_root).as_posix()
    except ValueError:
        return os.fspath(source.directory)
