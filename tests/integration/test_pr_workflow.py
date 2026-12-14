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
