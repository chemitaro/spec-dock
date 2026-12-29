"""Run the reusable job's bootstrap offline, before the release is published."""

import os
from pathlib import Path
import subprocess


def test_pr_workflow_bootstrap(tmp_path):
    root = Path(__file__).resolve().parents[2]
    workflow = root / "tests/fixtures/pr-workflow/reusable.yml.in"
    text = workflow.read_text()
    assert text.count("runs-on:") == 1 and "runs-on: ubuntu-24.04" in text
    assert "timeout-minutes: 2" in text and "cancel-in-progress: false" in text
    assert "on:\n  workflow_call:\n" in text
    assert "permissions:\n  contents: read\n  pull-requests: read\n  issues: write\n  statuses: write\n" in text
    assert " uses:" not in text and "checkout" not in text and "inherit" not in text
    script = text.split("run: |\n", 1)[1].split("      - name:", 1)[0]
    assert "${{" not in script
    fake = tmp_path / "curl"
    fake.write_text("#!/bin/sh\nprintf corrupt > gate.zip\n")
    fake.chmod(0o755)
    env = {"PATH": str(tmp_path) + os.pathsep + os.defpath, "RUNNER_TEMP": str(tmp_path)}
    result = subprocess.run(
        ["bash", "-c", script.replace("@SOURCE@", "a" * 40).replace("@DIGEST@", "b" * 64)],
        env=env,
        cwd=tmp_path,
        capture_output=True,
    )
    assert result.returncode != 0 and b"FAILED" in result.stdout
    assert not list(tmp_path.rglob("python"))


def test_pr_workflow_verified_wheel(tmp_path):
    import hashlib
    import sys
    from zipfile import ZipFile

    root = Path(__file__).resolve().parents[2]
    text = (root / "tests/fixtures/pr-workflow/reusable.yml.in").read_text()
    _, install, launch = text.split("run: |\n")
    install = install.split("      - name:", 1)[0]
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(tmp_path)], cwd=root, check=True, capture_output=True)
    wheel = next(tmp_path.glob("*.whl"))
    archive = tmp_path / "release.zip"
    with ZipFile(archive, "w") as bundle:
        bundle.write(wheel, wheel.name)
        bundle.writestr("cue", b"not needed")
        bundle.writestr(
            "gh",
            f"#!{sys.executable}\n"
            + """
import json,sys
assert 'api' in sys.argv and '--hostname' in sys.argv
if "graphql" in sys.argv:
    query=json.load(sys.stdin)["query"]
    assert "mutation" not in query and "closingIssuesReferences" not in query
    empty={"nodes":[],"totalCount":0,"pageInfo":{"hasNextPage":False}}
    data={"data":{"repository":{"nameWithOwner":"o/r","defaultBranchRef":{"name":"dev"},"pullRequests":empty,"work":empty}}}
else:
    assert "GET" in sys.argv and sys.argv[-1]=="repos/o/r/labels/spec-dock%3Ano-close"
    data={"name":"spec-dock:no-close"}
print("HTTP/2.0 200 OK\\n")
print(json.dumps(data))
""",
        )
    fake = tmp_path / "curl"
    fake.write_text('#!/bin/sh\ncp "$RUNNER_TEMP/release.zip" gate.zip\n')
    fake.chmod(0o755)
    (tmp_path / "python3").write_text(f'#!/bin/sh\nexec "{Path(sys.executable).resolve()}" "$@"\n')
    (tmp_path / "python3").chmod(0o755)
    record = tmp_path / "env"
    env = {
        "PATH": str(tmp_path) + os.pathsep + os.defpath,
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_ENV": str(record),
        "HOME": str(tmp_path),
    }
    install = install.replace("@SOURCE@", "a" * 40).replace(
        "@DIGEST@", hashlib.sha256(archive.read_bytes()).hexdigest()
    )
    subprocess.run(["bash", "-c", install], cwd=tmp_path, env=env, check=True)
    directory = Path(record.read_text().strip().removeprefix("PATROL_ROOT="))
    env.update(
        PATROL_ROOT=str(directory),
        GITHUB_REPOSITORY="o/r",
        GITHUB_EVENT_NAME="workflow_dispatch",
        GITHUB_WORKFLOW_REF="o/r/.github/workflows/spec-dock-pr-gate.yml@refs/heads/dev",
        GITHUB_REF="refs/heads/dev",
        GITHUB_RUN_ID="42",
    )
    subprocess.run(["bash", "-c", launch], cwd=tmp_path, env=env, check=True)
    assert not (directory / "cue").exists()


def test_reusable_workflow_pins_published_bundle():
    root = Path(__file__).resolve().parents[2]
    template = (root / "tests/fixtures/pr-workflow/reusable.yml.in").read_text()
    workflow = (root / ".github/workflows/spec-dock-pr-gate-reusable.yml").read_text()
    assert workflow == template.replace("@SOURCE@", "396a0d96edd7680b35244b0d4108f83175eb6a32").replace(
        "@DIGEST@", "10e06ccd0cffdda9b7b9c10c4dc402ff0a86a344778b2a57390a20b86018f290"
    )
