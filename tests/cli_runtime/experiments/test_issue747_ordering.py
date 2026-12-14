from __future__ import annotations

import json
from typing import TYPE_CHECKING

from spec_dock.cli import main
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


def test_ordering(world: CanonicalWorld, base: str) -> None:
    directory = world.main / ".git/spec-dock-experiments/v1/records"

    def inventory() -> list[dict]:
        before = fingerprint(directory)
        code, data = world.run("experiment", "list")
        assert code == 0
        assert main(["--project", str(world.main), "experiment", "list"]) == 0
        out, err = world.capsys.readouterr()
        assert not err and json.loads(out[out.index("{") :]) == data["data"]
        assert before == fingerprint(directory)
        return data["data"]["result"]["items"]

    assert not inventory()
    ids = ["exp-a", "exp-a-b", "exp-a0", "exp-b"]
    for name in reversed([*ids, "exp-z"]):
        w = world.tmp_path.resolve() / name
        assert world.run("experiment", "create", name, "iss-2003", "--path", str(w), "--base", base, "--yes")[0] == 0
        if name == "exp-z":
            assert world.run("experiment", "remove", name, "--path", str(w), "--yes")[0] == 0
        elif name == "exp-a0":
            w.rename(w.with_name("missing"))
        elif name == "exp-a-b":
            path = directory / (name + ".json")
            path.write_text(json.dumps(dict(json.loads(path.read_text()), phase="removing", disposition="clean")))
    items = inventory()
    assert [item["experiment_id"] for item in items] == ids
    assert [item["state"] for item in items] == ["ready", "removing", "missing", "ready"]
