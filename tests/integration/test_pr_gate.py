"""Exercise the packaged commands outside a checkout with only a local gh fixture."""

import json
import os
from pathlib import Path
import subprocess
import sys


def test_pr_gate_installed(tmp_path):
    root = Path(__file__).resolve().parents[2]
    dist = tmp_path / "dist"
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(dist)], cwd=root, check=True, capture_output=True)
    venv = tmp_path / "env"
    subprocess.run(["uv", "venv", "--python", sys.executable, str(venv)], check=True, capture_output=True)
    subprocess.run(
        ["uv", "pip", "install", "--python", str(venv / "bin/python"), str(next(dist.glob("*.whl")))],
        check=True,
        capture_output=True,
    )
    console = venv / "bin/spec-dock"
    outside = tmp_path / "outside"
    outside.mkdir()
    gh = tmp_path / "gh"
    gh.write_text(
        f"#!{sys.executable}\n"
        + """
import json,sys
def page(nodes):
    return {"nodes":nodes,"totalCount":len(nodes),"pageInfo":{"hasNextPage":False,"endCursor":None}}
base,head="a"*40,"b"*40
if "graphql" in sys.argv:
    q=json.load(sys.stdin)["query"]
    assert "excludeUserLinked:false" in q and "userLinkedOnly:true" in q and "mutation" not in q
    pr=dict(number=1,state="OPEN",updatedAt="v1",headRefName="deps",headRefOid=head,baseRefName="dev",
        baseRefOid=base,title="secret title",body="",headRepository={"id":"r"},commits={"totalCount":1},
        labels=page([{"name":"spec-dock:no-close"}]),closing=page([]),manual=page([]))
    data={"data":{"repository":{"id":"r","nameWithOwner":"o/r","defaultBranchRef":{"name":"dev","target":{"oid":base}},"pullRequests":page([pr])}}}
else:
    assert "GET" in sys.argv and "/compare/" in sys.argv[-1]
    data={"base_commit":{"sha":base},"total_commits":1,"ahead_by":1,"commits":[{"sha":head,"commit":{"message":"ok"}}]}
print("HTTP/2.0 200 OK\\n")
print(json.dumps(data))
"""
    )
    gh.chmod(0o755)
    env = {"PATH": str(tmp_path) + os.pathsep + os.defpath, "HOME": str(tmp_path)}
    for args in (["link", "--branch", "iss-00003"], ["gate", "--repo", "o/r", "--pr", "1"]):
        run = subprocess.run(
            [str(console), "pr", *args, "--json"], cwd=outside, env=env, capture_output=True, text=True, check=False
        )
        assert run.returncode == 0 and not run.stderr, run
        assert "secret title" not in run.stdout and json.loads(run.stdout)["effects"] == []
    assert not list(outside.iterdir())
