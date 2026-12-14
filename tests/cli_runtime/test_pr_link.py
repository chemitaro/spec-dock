import json

import pytest

from spec_dock.cli import main


@pytest.mark.parametrize("branch", ["iss-02476", "team/iss-02476", "team/iss-02476-staging"])
def test_pr_link(branch, capsys):
    assert main(["pr", "link", "--branch", branch, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["result"] == {
        "target": "iss-02476",
        "line": "Closes #2476",
        "labels": [],
    }


@pytest.mark.parametrize(
    "branch",
    [
        "iss-1",
        "ISS-00001",
        "iss-00000",
        "iss-00001-",
        "iss-00001/x",
        "x-iss-00001",
        "iss-00001-init-00002",
        "iss-00001/epic-00003",
    ],
)
@pytest.mark.parametrize("mode", [[], ["--no-close"]])
def test_pr_link_ambiguous(branch, mode, capsys):
    assert main(["pr", "link", "--branch", branch, *mode, "--json"]) != 0
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "PR_BRANCH_INVALID"


@pytest.mark.parametrize("branch", ["epic-00001", "team/init-00001-part", "dependabot/update"])
def test_pr_link_no_close(branch, capsys):
    assert main(["pr", "link", "--branch", branch, "--json"]) != 0
    capsys.readouterr()
    assert main(["pr", "link", "--branch", branch, "--no-close", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)["data"]["result"]
    assert result["labels"] == ["spec-dock:no-close"]
    assert result["line"] == ("" if branch.startswith("dependabot") else "Refs #1")
