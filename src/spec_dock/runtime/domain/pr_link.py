"""Branch identity shared by PR suggestions and live checks."""

from dataclasses import dataclass
import re

from spec_dock.runtime.domain.canonical_structure import branch_names_scope, parse_scope_id, scope_id

NO_CLOSE = "spec-dock:no-close"


def branch_target(branch: str, no_close: bool) -> str | None:
    candidates = re.findall(r"(?:iss|epic|init)-\d+", branch, re.I)
    if not branch.strip() or len(candidates) > 1:
        raise ValueError
    if not candidates:
        if no_close:
            return None
        raise ValueError
    target = candidates[0]
    kind, number = parse_scope_id(target)
    if (
        target != scope_id(kind, number)
        or not branch_names_scope(branch, target)
        or branch.rpartition("/")[2] == target + "-"
        or (not no_close and kind != "issue")
    ):
        raise ValueError
    return target


_VERB = re.compile(r"\b(?:close[sd]?|fix(?:es|ed)?|resolve[sd]?)\b\s*:?\s*", re.I)
_REPO = r"[\w.-]+/[\w.-]+"
_REFERENCE = re.compile(rf"(?:(?:(?P<slug>{_REPO}))?#|https://github\.com/(?P<url>{_REPO})/issues/)([0-9]+)", re.I)
_NEXT = re.compile(r"\s*(?:,\s*(?:and\b\s*)?|and\b\s*|\s+)", re.I)
_HEADING = re.compile(r"#{1,6}(?:\s|$)")
_SUSPECT = re.compile(r"(?:#|[\w./:-]*?(?:#\d|/issues/\d))", re.I)


@dataclass(frozen=True)
class Directives:
    numbers: frozenset[int]
    foreign: bool
    ambiguous: bool
    spans: tuple[tuple[int, int], ...]


def directives(text: str, repo: str) -> Directives:
    # Preserve offsets used to distinguish copied body directives from new joins.
    text = re.sub(r"(?m)^[ \t]*(?:>[ \t]*)+", lambda match: " " * len(match[0]), text)
    numbers: set[int] = set()
    spans = []
    foreign = ambiguous = False
    for verb in _VERB.finditer(text):
        separator: re.Match[str] | None = verb
        while separator is not None:
            pos = separator.end()
            if "\n" in separator[0] and _HEADING.match(text, pos):
                break
            ref = _REFERENCE.match(text, pos)
            if not ref:
                ambiguous |= bool(_SUSPECT.match(text, pos))
                break
            slug = ref["slug"] or ref["url"] or repo
            digits = ref[3]
            if len(digits) > 10 or not int(digits) or re.match(r"[\w/]", text[ref.end() : ref.end() + 1]):
                ambiguous = True
            elif slug.lower() == repo.lower():
                numbers.add(int(digits))
            else:
                foreign = True
            spans.append((verb.start(), ref.end()))
            separator = _NEXT.match(text, ref.end())
    return Directives(frozenset(numbers), foreign, ambiguous, tuple(spans))
