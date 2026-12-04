"""Pure VS Code link decisions under node (iss-00709 T-07)."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import textwrap

import pytest

SHARED = Path(__file__).resolve().parents[3] / "src/spec_dock/assets/dashboard/views/_shared"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def run_node(script: str, tmp_path: Path) -> None:
    runner = tmp_path / "check.mjs"
    runner.write_text(
        'import assert from "node:assert/strict";\n'
        + f"const logic = await import({json.dumps((SHARED / 'vscode_logic.js').as_uri())});\n"
        + textwrap.dedent(script)
    )
    done = subprocess.run([NODE, str(runner)], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert done.returncode == 0, done.stderr


def test_folder_path_encodes_each_segment_and_ends_with_one_slash(tmp_path: Path) -> None:
    run_node(
        """
        assert.equal(logic.folderPath("/Users/me/work"), "/Users/me/work/");
        assert.equal(logic.folderPath("/Users/me/work/"), "/Users/me/work/");
        assert.equal(logic.folderPath("/Users/me/work///"), "/Users/me/work/");
        assert.equal(logic.folderPath("/a b/仕様/x#1/50%/q?"),
          "/a%20b/%E4%BB%95%E6%A7%98/x%231/50%25/q%3F/");
        for (const bad of ["", "relative/path", "./x", "/a/../b", "/a/..", "/a\\u0000b", null, undefined, 3, {}]) {
          assert.equal(logic.folderPath(bad), null, String(bad));
        }
        assert.equal(logic.folderPath("/a/..b/c.."), "/a/..b/c../");
        assert.equal(logic.folderPath("/"), "/");
        """,
        tmp_path,
    )


def test_pick_worktree_takes_the_first_usable_in_structure_order(tmp_path: Path) -> None:
    run_node(
        """
        const structure = (status, paths, worktrees) => ({
          worktrees: {status, paths},
          scopes: [{id: "iss-00001", worktrees}, {id: "iss-00002", worktrees: [{path: "/other", branch: "o"}]}],
        });
        const both = [{path: "/w/one/", branch: "a"}, {path: "/w/two", branch: "b"}];
        assert.equal(logic.pickWorktree(structure("ok", ["/w/one", "/w/two"], both), "iss-00001"), "/w/one/");
        assert.equal(logic.pickWorktree(structure("ok", ["/w/two/"], both), "iss-00001"), "/w/two");
        assert.equal(logic.pickWorktree(structure("ok", [], both), "iss-00001"), null);
        for (const status of ["failed", "missing", undefined]) {
          assert.equal(logic.pickWorktree(structure(status, ["/w/one"], both), "iss-00001"), null);
        }
        assert.equal(logic.pickWorktree(structure("ok", ["/w/one"], []), "iss-00001"), null);
        assert.equal(logic.pickWorktree(structure("ok", ["/w/one"], undefined), "iss-00001"), null);
        assert.equal(logic.pickWorktree(structure("ok", ["/w/one"], both), "iss-09999"), null);
        assert.equal(logic.pickWorktree(structure("ok", ["/other"], both), "iss-00002"), "/other");
        assert.equal(logic.pickWorktree(structure("ok", ["/w/one"], [null, {path: 3}, {path: "/w/one"}]), "iss-00001"), "/w/one");
        assert.equal(logic.pickWorktree(null, "iss-00001"), null);
        assert.equal(logic.pickWorktree({worktrees: {status: "ok"}, scopes: []}, "iss-00001"), null);
        """,
        tmp_path,
    )


def test_vscode_link_builds_local_and_remote_urls(tmp_path: Path) -> None:
    run_node(
        """
        const structure = {worktrees: {status: "ok", paths: ["/Users/me/wt/iss 1"]},
          scopes: [{id: "iss-00001", worktrees: [{path: "/Users/me/wt/iss 1", branch: "iss-00001"}]},
                   {id: "iss-00002", worktrees: []}]};
        const input = (vscode, extra = {}) => ({vscode, structure, scopeId: "iss-00001", embed: false, ...extra});
        const local = logic.vscodeLink(input({enabled: true, client: "local", authority: null, problem: null}));
        assert.equal(local.href, "vscode://file/Users/me/wt/iss%201/");
        assert.equal(local.title, "VS Code で開く");
        assert.equal(typeof local.key, "string");
        const localWithAuthority = logic.vscodeLink(input({enabled: true, client: "local", authority: "host.example.ts.net"}));
        assert.equal(localWithAuthority.href, local.href);
        const remote = logic.vscodeLink(input({enabled: true, client: "remote", authority: "me@host.example.ts.net"}));
        assert.equal(remote.href, "vscode://vscode-remote/ssh-remote+me@host.example.ts.net/Users/me/wt/iss%201/");
        assert.equal(remote.title, "VS Code（SSH: me@host.example.ts.net）で開く");
        assert.notEqual(remote.key, local.key);
        assert.equal(logic.vscodeLink(input({enabled: true, client: "remote", authority: null, problem: "x"})), null);
        assert.equal(logic.vscodeLink(input({enabled: true, client: "remote", authority: ""})), null);
        assert.equal(logic.vscodeLink(input({enabled: false, client: "local", authority: null})), null);
        assert.equal(logic.vscodeLink(input(null)), null);
        assert.equal(logic.vscodeLink(input(undefined)), null);
        assert.equal(logic.vscodeLink(input({enabled: true, client: "local"}, {embed: true})), null);
        assert.equal(logic.vscodeLink(input({enabled: true, client: "local"}, {scopeId: "iss-00002"})), null);
        assert.equal(logic.vscodeLink(input({enabled: true, client: "local"}, {structure: null})), null);
        const bad = {...structure, scopes: [{id: "iss-00001", worktrees: [{path: "/Users/me/../etc"}]}],
          worktrees: {status: "ok", paths: ["/Users/me/../etc"]}};
        assert.equal(logic.vscodeLink(input({enabled: true, client: "local"}, {structure: bad})), null);
        const same = logic.vscodeLink(input({enabled: true, client: "local", authority: null, problem: null}));
        assert.equal(same.key, local.key);
        """,
        tmp_path,
    )
