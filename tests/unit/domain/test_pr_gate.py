import pytest


@pytest.mark.parametrize(
    "word", ["close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved"]
)
@pytest.mark.parametrize("ref", ["#1", "Org/Repo#1", "https://github.com/ORG/repo/issues/1"])
def test_pr_gate_directives(word, ref):
    from spec_dock.runtime.domain.pr_link import directives

    assert directives(f"> {word.upper()}:\n{ref}, #2 and #3. Refs #4 prefixes #5", "org/repo").numbers == {1, 2, 3}


def test_pr_gate_commit_only_conflict():
    from spec_dock.runtime.domain.pr_gate import Pull, assess

    normal = Pull(
        11,
        "iss-00001",
        "develop",
        "a" * 40,
        "b" * 40,
        "Title",
        "Closes #1",
        frozenset(),
        frozenset({1}),
        frozenset(),
        (("b" * 40, "ok"),),
    )
    other = Pull(
        15,
        "misc",
        "main",
        "a" * 40,
        "c" * 40,
        "Other",
        "Refs #1",
        frozenset({"spec-dock:no-close"}),
        frozenset(),
        frozenset(),
        (("c" * 40, "subject\nFixes #1"),),
    )
    assert assess((normal,), "org/repo", "develop")[11].reason is None
    results = assess((normal, other), "org/repo", "develop")
    assert results[11].reason == "CONFLICT"
    assert results[15].reason == "INDEPENDENT_DIRECTIVE"


@pytest.mark.parametrize(
    "word", ["close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved"]
)
@pytest.mark.parametrize(
    "ref",
    [
        "#1",
        "Org/Repo#1",
        "https://github.com/ORG/repo/issues/1",
        "other/repo#1",
        "https://github.com/org/else/issues/1",
    ],
)
@pytest.mark.parametrize("where", ["body", "title", "first", "last", "join"])
def test_pr_gate_sources(word, ref, where):
    from spec_dock.runtime.domain.pr_gate import Pull, assess

    text = f"{word}:\n{ref}"
    pr = Pull(
        11,
        "iss-00001",
        "develop",
        "a" * 40,
        "c" * 40,
        text if where == "title" else "ok",
        text if where == "body" else "Closes #1",
        frozenset(),
        frozenset({1}),
        frozenset(),
        (
            ("b" * 40, text if where == "first" else word if where == "join" else "ok"),
            ("c" * 40, text if where == "last" else ref if where == "join" else "ok"),
        ),
    )
    result = assess((pr,), "org/repo", "develop")[11]
    assert (result.reason is None) == (where == "body" and "other" not in ref and "else" not in ref)


def test_pr_gate_squash_title_and_commit_body():
    from spec_dock.runtime.domain.pr_gate import Pull, assess

    pr = Pull(
        11,
        "iss-00001",
        "develop",
        "a" * 40,
        "c" * 40,
        "Fixes",
        "Closes #1",
        frozenset(),
        frozenset({1}),
        frozenset(),
        (("b" * 40, "subject\n\n#1"),),
    )
    assert assess((pr,), "org/repo", "develop")[11].reason == "INDEPENDENT_DIRECTIVE"
