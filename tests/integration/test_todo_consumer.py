"""Exercise the published decision example against installed wheels (iss-00785)."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import threading
import time
from typing import TYPE_CHECKING, Any
from urllib.request import ProxyHandler, build_opener
from uuid import UUID
from zipfile import ZipFile

import pytest

from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry, SyncRegistry
from spec_dock.runtime.infra.canonical_registry import read_registry, write_registry_locked
from tests.integration.test_cue_schema_wheel import ROOT, _clean_source
from tests.integration.test_todo_answer_http import post
from tests.support import chrome
from tests.support.dashboard_site import register, sample, scope_dir, write_snapshot
from tests.unit.application.test_dashboard_todos import put

if TYPE_CHECKING:
    from collections.abc import Iterator

LOCAL = build_opener(ProxyHandler({}))
OLD = "42e65fb6d296ebf47fed87f65513da06cc3c2161"
MAIN = "github.com/example/repo"
OTHER = "github.com/example/other"


def build(work: Path, old: bool) -> Path:
    if old:
        source = work / "source"
        source.mkdir()
        archive = work / "old.tar"
        subprocess.run(["git", "archive", "-o", archive, OLD], cwd=ROOT, check=True)
        subprocess.run(["tar", "-xf", archive], cwd=source, check=True)
    else:
        source = _clean_source(work)
    subprocess.run(["uv", "build", "--offline", "--wheel"], cwd=source, check=True)
    (wheel,) = (source / "dist").glob("*.whl")
    venv = work / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", venv], check=True)
    python = venv / "bin/python"
    subprocess.run(["uv", "pip", "install", "--no-index", "--python", python, wheel], check=True)
    origin, version = subprocess.check_output(
        [python, "-I", "-c", "import spec_dock as s; print(s.__file__,s.__version__)"], cwd=work, text=True
    ).split()
    assert Path(origin).is_relative_to(venv) and wheel.name.startswith(f"spec_dock-{version}-")
    print("old" if old else "candidate", version, hashlib.sha256(wheel.read_bytes()).hexdigest(), wheel.stat().st_size)
    # The console may accept loopback traffic, but must never initiate an external connection.
    guard = Path(origin).parents[1] / "sitecustomize.py"
    guard.write_text("""import sys
from pathlib import Path

def audit(event, args):
    if event in ("socket.connect", "socket.getaddrinfo"):
        address = args[1] if event == "socket.connect" else args[0]
        if isinstance(address, tuple):
            address = address[0]
        if address not in ("127.0.0.1", "::1", "localhost"):
            with (Path.home() / "requests").open("a") as record:
                print(event, address, file=record)
            raise PermissionError(event)

sys.addaudithook(audit)
""")
    return venv / "bin/spec-dock"


@pytest.fixture(scope="module")
def wheels(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    return build(tmp_path_factory.mktemp("candidate"), False), build(tmp_path_factory.mktemp("previous"), True)


def example(repo: Path) -> tuple[str, list[str]]:
    def read(name: str) -> tuple[str, list[str]]:
        doc = (repo / name).read_text()
        body, tail = doc.split("~~~markdown\n", 1)[1].split("~~~", 1)
        command = tail.split("spec-dock todo add ", 1)[1].split("\n```", 1)[0]
        return body, shlex.split(command.replace("\\\n", " "))

    result = read("spec-dock/docs/todo.md")
    assert result == read(".agents/skills/spec-dock/SKILL.md")
    return result


class Consumer:
    def __init__(self, root: Path, wheels: tuple[Path, Path]):
        self.root = root
        self.cli, self.old = wheels
        self.state = root / "state/spec-dock"
        self.chrome_home = os.environ["HOME"]
        self.env = {
            "HOME": str(root),
            "TMPDIR": str(root),
            "XDG_CONFIG_HOME": str(root / "config"),
            "XDG_STATE_HOME": str(root / "state"),
            "PATH": str(root) + os.pathsep + os.environ["PATH"],
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_ALLOW_PROTOCOL": "file",
            "PYTHONNOUSERSITE": "1",
            "GIT_TERMINAL_PROMPT": "0",
        }
        # Chrome also inherits the guarded PATH. Keep any calls next to the stubs, regardless of HOME.
        for tool in ("launchctl", "systemctl", "loginctl", "gh", "tailscale", "orca"):
            stub = root / tool
            stub.write_text('#!/bin/sh\necho "$0" >> "${0%/*}/requests"\nexit 1\n')
            stub.chmod(0o755)

    def call(self, repo: Path, *args: str, old: bool = False, code: int = 0) -> dict[str, Any]:
        proc = subprocess.run(
            [self.old if old else self.cli, *args, "--json"],
            cwd=repo,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=45,
        )
        assert proc.returncode == code, (args, proc.stdout, proc.stderr)
        payload = json.loads(proc.stdout)
        return payload if code else payload["data"]["result"]

    def install(self, name: str, upgrade: bool = False) -> Path:
        repo = self.root / name
        repo.mkdir()

        def git(*args: str) -> None:
            subprocess.run(["git", *args], cwd=repo, env=self.env, check=True)

        git("init", "-q", "--initial-branch=main")
        git("config", "user.name", "Fixture")
        git("config", "user.email", "fixture@example.invalid")
        self.call(repo, "installation", "init", str(repo), "--yes", old=upgrade)
        if upgrade:
            update(self, repo)
        assert_static(repo)
        git("add", "-A")
        git("commit", "-qm", "installed")
        remote = self.root / (name + ".git")
        git("clone", "-q", "--bare", ".", str(remote))
        git("remote", "add", "origin", str(remote))
        self.call(repo, "canonical", "link", "--no-schedule")
        git("remote", "set-url", "origin", f"https://github.com/example/{name}.git")
        catalog = repo / "spec-dock/.canonical"
        assert (repo / "spec-dock/initiatives").resolve() == catalog
        repository = "github.com/example/" + name
        registry = read_registry(self.state) if name == "other" else SyncRegistry(None, ())
        entry = RegistryEntry(str(catalog), str(repo), repository, str(repo / ".git"), "2026-11-01T00:00:00Z")
        write_registry_locked(self.state, registry.with_entry(entry))
        write_snapshot(self.state, sample(repository))
        scope_dir(catalog, "iss-00002")
        return repo


@contextmanager
def servers(c: Consumer, *, expect_material: bool = True) -> Iterator[tuple[str, str]]:
    config = c.root / "config/spec-dock/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text('{"schema":"specdock.config/v1","orca_web":{"enabled":false}}')
    visits = []

    class Material(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            visits.append((self.path, self.headers.get("Referer")))
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b'<title>Test material</title><link rel="icon" href="data:,">')

    with ThreadingHTTPServer(("127.0.0.1", 0), Material) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        proc = subprocess.Popen(
            [c.cli, "dashboard", "serve", "--port", "0", "--state-root", c.state], cwd=c.root, env=c.env
        )
        try:
            record = c.state / "dashboard/server.json"
            deadline = time.monotonic() + 25
            while not record.exists():
                assert proc.poll() is None and time.monotonic() < deadline
                time.sleep(0.05)
            info = json.loads(record.read_bytes())
            base = info["urls"]["local"].rstrip("/")
            assert info["pid"] == proc.pid and base.startswith("http://127.0.0.1:") and not base.endswith(":47800")
            yield base, f"http://127.0.0.1:{server.server_port}/material"
            assert visits == ([("/material", None)] if expect_material else [])
        finally:
            server.shutdown()
            thread.join()
            proc.terminate()
            assert proc.wait(timeout=15) == 0
            assert not (c.root / "requests").exists()


def browser(c: Consumer, base: str, key: str, width: int, **data: Any) -> None:
    print(width, key, data.get("group"), data.get("mode"), flush=True)
    scenario = "notify" if "notifications" in data else "consumer"
    payload = [key, "pending", data["notifications"]] if scenario == "notify" else dict(id=key, width=width, **data)
    subprocess.run(
        ["node", ROOT / "tests/browser/todo-body.mjs", chrome.executable(), base, scenario],
        input=json.dumps(payload),
        text=True,
        cwd=c.root,
        env=chrome.node_env(c.chrome_home, c.env),
        check=True,
        # Node enforces separate scenario and browser shutdown deadlines.
    )


def snapshot(cat: Path) -> dict[Path, bytes]:
    return {
        p: p.read_bytes()
        for folder in ("todos", ".runtime/changesets", "00000-00999")
        for p in (cat / folder).rglob("*")
        if p.is_file()
    }


@pytest.mark.parametrize("upgrade", [False, True], ids=["new", "updated"])
@pytest.mark.parametrize("width", [390, 1440])
def test_consumer(tmp_path: Path, wheels: tuple[Path, Path], width: int, upgrade: bool) -> None:
    c = Consumer(tmp_path, wheels)
    repo = c.install("repo", upgrade)
    other = c.install("other")
    with servers(c) as (base, material):
        distribution(c, repo, base)
        exercise(c, repo, other, width, base, material)


def exercise(c: Consumer, repo: Path, other: Path, width: int, base: str, material: str) -> None:
    body, args = example(repo)
    file = c.root / "body.md"
    body = body.replace("iss-00042", "iss-00002").replace("https://example.com/notify/comparison", material)
    file.write_text(body)
    values = {"$BODY_FILE": str(file), "$DUE": "2d", "$SCOPE": "iss-00002"}
    assert {arg for arg in args if "$" in arg} == values.keys()
    assert args.pop() == "--json"
    result = c.call(repo, "todo", "add", *(values.get(a, a) for a in args))
    initial = result["todo"]
    key = initial["id"]
    assert initial["body"] == body and initial["scopes"]["blocks"] == ["iss-00002"]
    shown = c.call(repo, "todo", "show", key)["todo"]
    assert shown["body"] == body and ":::summary" in body and ":::compare" in body
    assert datetime.fromisoformat(initial["due"].replace("Z", "+00:00")) - datetime.fromisoformat(
        initial["created_at"].replace("Z", "+00:00")
    ) == timedelta(days=2)
    reason = args[args.index("--reason") + 1]
    assert initial["recommendation"] == {"key": "a", "reason": reason}
    cat = repo / "spec-dock/.canonical"
    parent = cat / result["path"]
    second = other / "spec-dock/.canonical"
    other_parent = put(second, key, title="別の親")
    marker = cat / "00000-00999/iss-00002/requirement.cue"
    marker.write_text("package spec\n")
    original = json.loads(parent.read_bytes())
    original["future_field"] = "preserve"
    parent.write_text(json.dumps(original, ensure_ascii=False))
    unrelated = put(cat, "t-zzzz" if key != "t-zzzz" else "t-yyyy", action="done")
    saved = unrelated.read_bytes()
    untouched = snapshot(second)
    api = f"/api/v1/r/{MAIN}/todos/{key}"
    a, b, d = "甲\n最初", "乙\n訂正", "丙\n追記"
    events: list[tuple[str, str | None, str | None]] = []

    def observe(status: str, state: str, group: str, text: str | None = None) -> str:
        record = json.loads(parent.read_bytes())
        shown = c.call(repo, "todo", "show", key)
        ref = c.call(c.root, "todo", "show", f"example/repo/{key}")
        with LOCAL.open(base + api, timeout=10) as response:
            detail = json.load(response)
        assert record["future_field"] == "preserve" and record["subtasks"] == initial["subtasks"]
        assert marker.read_text() == "package spec\n"
        assert record["status"] == status
        assert (record["resolution"] is None) == (status != "done")
        history = record["history"]
        assert [
            (e["action"], e["note"], e.get("collection_id")) for e in history if e["action"].startswith("answer")
        ] == events
        for e in history:
            datetime.strptime(e["at"], "%Y-%m-%dT%H:%M:%SZ")
            if e["action"].startswith("answer"):
                assert e["by"] == ("human" if e["note"] else "agent")
        for item in (shown, ref, detail):
            assert item["todo"] == record and item["revision"] == shown["revision"]
            view = item["derived"]
            assert view["collection_id"] == next((uid for _, _, uid in reversed(events) if uid), None)
            assert view["answer_state"] == state and view["blocking"] == (status != "done")
            assert view["answer_index"] == max(
                (i for i, e in enumerate(history) if e["action"] in ("answered", "answer_edited")), default=None
            )
        for selected in ("answered", "open"):
            listing = c.call(c.root, "todo", "list", "--all-repositories", "--status", selected)
            counts = next(r["counts"] for r in listing["repositories"] if r["repository"] == MAIN)
            assert counts["open"] == counts["blocking"] == int(status != "done") and counts["answered"] == int(
                status == "answered"
            )
            rows = {r["repository"]: r for r in listing["items"]}
            assert len(rows) == len(listing["items"])
            if OTHER in rows:
                assert rows[OTHER]["todo"] == json.loads(other_parent.read_bytes())
            assert (OTHER in rows) == (selected == "open")
            assert (MAIN in rows) == (status == selected)
            if MAIN in rows:
                assert rows[MAIN]["todo"] == record
                assert rows[MAIN]["ref"] == shown["ref"] and rows[MAIN]["derived"] == shown["derived"]
        assert unrelated.read_bytes() == saved and snapshot(second) == untouched
        browser(
            c,
            base,
            key,
            width,
            group=group,
            receipts=sum(uid is not None for _, _, uid in events),
            notes=[n for _, n, _ in events if n],
            text=text,
            mode="decision" if text == a else "read",
            reason=reason,
            material=material,
            headings=[line[3:] for line in body.splitlines() if line.startswith("## ")],
            body=body,
        )
        return str(shown["revision"])

    observe("open", "none", "today", a)
    events.append(("answered", a, None))
    stale = observe("answered", "pending", "pending", b)
    events.append(("answer_edited", b, None))
    revision = observe("answered", "pending", "pending")

    def reject(error: str, *args: str) -> None:
        before = snapshot(cat)
        assert c.call(repo, "todo", *args, code=3)["error"]["code"] == error
        assert snapshot(cat) == before

    def collect(version: str) -> tuple[str, str]:
        receipt = c.call(repo, "todo", "collect", key, "--expect-revision", version)
        view = receipt["derived"]
        uid = view["collection_id"]
        assert UUID(uid).version == 4
        events.append(("answer_collected", None, uid))
        return uid, receipt["todo"]["history"][view["answer_index"]]["note"]

    reject("TODO_ANSWER_STALE", "collect", key, "--expect-revision", stale)
    u1, n1 = collect(revision)
    assert n1 == b
    observe("open", "collected", "collected", d)
    events.append(("answered", d, None))
    latest = observe("answered", "pending", "pending")
    done = ("done", key, "--by", "agent", "--expect-collection")
    reject("TODO_ANSWER_STATE", *done, u1)
    u2, n2 = collect(latest)
    assert n2 == d and u2 != u1
    observe("open", "collected", "collected")
    reject("TODO_ANSWER_STALE", *done, u1)
    source = c.root / "answers.json"
    source.write_text(json.dumps(events))
    applied = c.root / "applied.json"
    applied.write_text(json.dumps({u1: n1, u2: n2}))
    assert json.loads(applied.read_bytes()) == {u1: b, u2: d}
    c.call(repo, "todo", *done, u2, "--record", str(source))
    observe("done", "collected", "closed")
    assert json.loads(parent.read_bytes())["resolution"]["record"] == str(source)
    assert c.call(repo, "todo", "show", key, old=True, code=3)["error"]["code"] == "TODO_RECORD_INVALID"
    for target in (repo, other):
        assert c.call(target, "todo", "check")["cue"]["status"] == "checked"
    faults(c, base, cat, key, width, body)


def faults(c: Consumer, base: str, cat: Path, key: str, width: int, body: str) -> None:
    ids = iter(f"t-{i:04d}" for i in range(1, 9) if f"t-{i:04d}" != key)
    old = put(cat, next(ids), title="題だけ")
    before = snapshot(cat)
    browser(c, base, old.stem, width, mode="old")
    assert snapshot(cat) == before
    browser(c, base, old.stem, width, text="旧親に回答")
    assert json.loads(old.read_bytes())["history"][-1]["note"] == "旧親に回答"
    broken = put(
        cat,
        next(ids),
        body=body.replace("@startuml", "@startuml\n!include forbidden", 1)
        + '\n<img src="https://invalid.test/" onerror="window.ran=true">',
    )
    before = snapshot(cat)
    browser(c, base, broken.stem, width, mode="broken")
    browser(c, base, broken.stem, width, mode="embed")
    assert before == snapshot(cat)
    wrong = put(cat, next(ids))
    before = snapshot(cat)
    route = f"/api/v1/r/{MAIN}/todos/{wrong.stem}"
    with LOCAL.open(base + route, timeout=10) as response:
        version = json.load(response)["revision"]
    assert (
        post(
            int(base.split(":")[-1]),
            route + "/answer",
            json.dumps({"text": "禁止", "revision": version}).encode(),
            replace={"Origin": "https://invalid.test"},
        )[0]
        == 403
    )
    assert before == snapshot(cat)
    for mode in ("lost", "race"):
        task = put(cat, next(ids))
        browser(c, base, task.stem, width, mode=mode, text="先の回答")
        assert [e["note"] for e in json.loads(task.read_bytes())["history"] if e["action"].startswith("answer")] == [
            "先の回答"
        ]
    bad = c.root / "missing"
    register(c.state, "github.com/example/missing", bad)
    bad.rmdir()
    listing = c.call(c.root, "todo", "list", "--all-repositories", "--status", "answered")
    assert any(row["status"] == "unreadable" and row["problem"] for row in listing["repositories"])
    assert any(row["todo"]["id"] == old.stem for row in listing["items"])


ASSETS = ROOT / "src/spec_dock/assets"


def inventory(assets: Path) -> dict[str, Any]:
    return {r["path"]: r for r in json.loads((assets / "static-inventory.json").read_bytes())["files"]}


def assert_static(repo: Path) -> None:
    for name, row in inventory(ASSETS).items():
        data = (repo / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == row["sha256"], name
        assert data == (ASSETS / row["source"]).read_bytes()


def tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if ".git" not in p.relative_to(root).parts and p.is_file()
    }


def update(c: Consumer, repo: Path) -> None:
    previous = inventory(c.old.parents[2] / "source/src/spec_dock/assets")
    current = inventory(ASSETS)
    created = current.keys() - previous.keys()
    assert previous.keys() <= current.keys()
    (repo / "notes.txt").write_text("利用者の記録")
    before = tree(repo)
    changed = {}
    for name, row in current.items():
        if name in created:
            continue
        digest = hashlib.sha256(before[name]).hexdigest()
        assert digest == previous[name]["sha256"]
        if not row["init_only"] and digest != row["sha256"]:
            assert digest in row["known_old_sha256"]
            changed[name] = before[name]
    backup = c.root / "backup"
    args = ("installation", "update", "--target", str(repo))
    plan = c.call(repo, *args, "--backup-dir", str(backup), "--dry-run")
    assert changed and set(plan["planned_paths"]) == changed.keys() | created
    assert tree(repo) == before and not backup.exists()
    result = c.call(repo, *args, "--backup-dir", str(backup), "--yes")
    assert result["backup_verified"] and result["restore_verified"]
    assert set(result["changed_paths"]) == changed.keys() and set(result["created_paths"]) == created
    assert tree(backup / "static") == changed
    after = tree(repo)
    assert after.keys() == before.keys() | created
    assert {k for k in before if after[k] != before[k]} == changed.keys()
    again = c.call(repo, *args, "--dry-run")
    assert (
        not again.get("planned_retired_paths")
        and not again.get("planned_paths")
        and not any(again[k] for k in ("created_paths", "changed_paths", "retired_paths"))
    )
    assert tree(repo) == after
    print("backup", sorted(changed), "replan=0")


def distribution(c: Consumer, repo: Path, base: str) -> None:
    dashboard = ASSETS / "dashboard"
    routes = {
        "/assets/" + p.relative_to(dashboard).as_posix(): p for p in dashboard.rglob("*") if p.suffix in (".js", ".css")
    }
    vendor = ASSETS / "vendor"
    manifest = json.loads((vendor / "manifest.json").read_bytes())
    package = next(p for p in manifest["packages"] if p["name"] == "@plantuml/core")
    assert (package["version"], package["license"]) == ("1.2026.6", "MIT")
    for entry in manifest["files"]:
        name = entry["path"]
        if name.startswith("plantuml/"):
            assert hashlib.sha256((vendor / name).read_bytes()).hexdigest() == entry["sha256"]
            if name.endswith(".js"):
                routes["/vendor/" + name] = vendor / name
    marked = ASSETS / "spec_dock/design-system/vendor/marked.umd.js"
    assert b"marked v18.0.14" in marked.read_bytes()
    routes["/ds/vendor/marked.umd.js"] = marked
    licenses = [vendor / package["directory"] / "LICENSE", marked.with_name("marked.LICENSE.md")]
    copies = set(tree(repo).values())
    sizes = []
    for console in (c.old, c.cli):
        (wheel,) = (console.parents[2] / "source/dist").glob("*.whl")
        with ZipFile(wheel) as archive:
            sizes.append((wheel.stat().st_size, sum(i.file_size for i in archive.infolist())))
            if console == c.old:
                continue
            assert len(archive.namelist()) == len(set(archive.namelist()))
            for p in licenses:
                data = archive.read("spec_dock/assets/" + p.relative_to(ASSETS).as_posix())
                assert data == p.read_bytes() and b"Permission is hereby granted" in data and b"MIT" in data
            scripts = [archive.read(n) for n in archive.namelist() if n.endswith(".js")]
            for url, path in routes.items():
                data = path.read_bytes()
                assert archive.read("spec_dock/assets/" + path.relative_to(ASSETS).as_posix()) == data
                if path != marked:
                    assert data not in copies
                if path.name in ("plantuml.js", "viz-global.js", "marked.umd.js"):
                    assert scripts.count(data) == 1
                with LOCAL.open(base + url, timeout=10) as response:
                    assert response.read() == data, url
    print(
        "compressed/expanded", sizes, "delta", tuple(b - a for a, b in zip(*sizes, strict=True)), "routes", len(routes)
    )


@pytest.mark.parametrize("stall", [False, True])
def test_browser_cleanup_on_startup_failure(tmp_path: Path, stall: bool) -> None:
    # The fake browser either exits before answering or waits for CDP Browser.close.
    account = tmp_path / "account"
    account.mkdir()
    fake = tmp_path / "browser"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import os, pathlib, sys\n"
        f"if not {stall}: sys.exit(1)\n"
        "stream = b''\n"
        "while b'Browser.close' not in stream:\n"
        "    part = os.read(3, 4096)\n"
        "    if not part: sys.exit(2)\n"
        "    stream += part\n"
        "pathlib.Path('closed').touch()\n"
    )
    fake.chmod(0o755)
    isolated = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "TODO_TIMEOUT_MS": "500"}
    result = subprocess.run(
        ["node", ROOT / "tests/browser/todo-body.mjs", fake, "http://127.0.0.1", "consumer"],
        input="{}",
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env=chrome.node_env(str(account), isolated),
        timeout=20,
    )
    assert result.returncode != 0
    assert not list(tmp_path.glob("chrome-*"))
    assert (tmp_path / "closed").exists() == stall


def test_unresponsive_browser_reports_profile_and_releases_servers(
    tmp_path: Path, wheels: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    account = tmp_path / "account"
    account.mkdir()
    monkeypatch.setenv("HOME", str(account))
    c = Consumer(tmp_path, wheels)
    c.install("repo")
    fake = tmp_path / "fake-chrome"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import os, pathlib, time\n"
        "stream = b''\n"
        "while b'Browser.close' not in stream:\n"
        "    part = os.read(3, 4096)\n"
        "    if not part: raise SystemExit(2)\n"
        "    stream += part\n"
        "pathlib.Path('close-request').write_text(str(os.getpid()))\n"
        "for _ in range(160):\n"
        "    if pathlib.Path('release').exists(): break\n"
        "    time.sleep(0.05)\n"
        "pathlib.Path('exiting').touch()\n"
    )
    fake.chmod(0o755)
    c.env.update(TODO_TIMEOUT_MS="500", TODO_CLOSE_MS="500")
    monkeypatch.setattr(chrome, "executable", lambda: str(fake))
    try:
        with pytest.raises(subprocess.CalledProcessError) as failure, servers(c) as (base, material):
            browser(c, base, "t-aaaa", 390)
        assert failure.value.returncode == 3
        assert not (tmp_path / "exiting").exists()
        assert not (c.state / "dashboard/server.json").exists()
        for url in (base, material):
            with pytest.raises(OSError):
                LOCAL.open(url, timeout=1)
        (profile,) = tmp_path.glob("chrome-*")
        pid = (tmp_path / "close-request").read_text()
        assert f"Browser.close timeout pid={pid} profile={profile}" in capfd.readouterr().err
    finally:
        (tmp_path / "release").touch()
        deadline = time.monotonic() + 10
        while not (tmp_path / "exiting").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert (tmp_path / "exiting").exists()


def test_answer_notification_wheel(tmp_path: Path, wheels: tuple[Path, Path]) -> None:
    """T-06: the installed CLI, server and browser assets share one private state root."""
    c = Consumer(tmp_path, wheels)
    help_text = subprocess.check_output([c.cli, "dashboard", "sender", "--help"], cwd=tmp_path, env=c.env, text=True)
    assert "--set HANDLE" in help_text and "--clear" in help_text
    repo = c.install("repo")
    stub = tmp_path / "orca"
    assert shutil.which("orca", path=c.env["PATH"]) == str(stub)
    stub.write_text('#!/bin/sh\n[ "$HOME" = "${0%/*}" ] || exit 1\nprintf "%s\\n" "$@" >> "${0%/*}/handoffs"\n')
    parent = c.call(repo, "todo", "add", "--by", "human", "--title", "private", "--reply-to", "bot:fixture")
    key = parent["todo"]["id"]
    with servers(c, expect_material=False) as (base, _):
        configured = c.call(repo, "dashboard", "sender", "--set", "term_fixture")
        assert configured == {"configured": True, "path": str(c.state / "dashboard/orca-sender.json")}
        with LOCAL.open(base + "/assets/views/todos/logic.js", timeout=10) as response:
            assert response.read() == (ASSETS / "dashboard/views/todos/logic.js").read_bytes()
        accepted = ["Orca が通知を受け付けました"]
        browser(c, base, key, 1440, notifications=[{"saved": accepted, "reload": accepted}])
        shown = c.call(repo, "todo", "show", key)
        assert shown["derived"]["answer_state"] == "pending"
        assert shown["todo"]["history"][-1]["note"] == "回答0"
        assert (tmp_path / "handoffs").read_text().splitlines() == [
            "orchestration",
            "send",
            "--environment",
            "local",
            "--from",
            "term_fixture",
            "--to",
            "bot:fixture",
            "--type",
            "handoff",
            "--subject",
            "【SpecDock Dashboard】本人の回答を中継しました",
            "--body",
            f"SpecDock Dashboard が本人の回答を中継しました。{MAIN} {key} の最新の回答を確認してください。 {base}/r/{MAIN}/todos/{key}",
        ]
