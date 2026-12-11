"""The shared orca-web reader, using a fake external module and clock (iss-00591 T-09)."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import textwrap

import pytest

CORE = Path(__file__).resolve().parents[3] / "src/spec_dock/assets/dashboard/core"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def run_node(script: str, tmp_path: Path) -> None:
    runner = tmp_path / "check.mjs"
    runner.write_text(
        'import assert from "node:assert/strict";\n'
        + f"const {{createOrca}} = await import({json.dumps((CORE / 'orca.js').as_uri())});\n"
        + "const flush = () => new Promise((resolve) => setImmediate(resolve));\n"
        + textwrap.dedent(script)
    )
    done = subprocess.run([NODE, str(runner)], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert done.returncode == 0, done.stderr


def test_disabled_configs_have_no_external_effects(tmp_path: Path) -> None:
    run_node(
        """
        for (const config of [null, {}, {enabled: false, origin: "http://127.0.0.1:8791"}, {enabled: true}, {enabled: true, origin: 8791}]) {
          const unexpected = () => {throw new Error("disabled reader must do nothing");};
          const orca = createOrca(config, {importModule: unexpected, addStylesheet: unexpected, setTimer: unexpected});
          assert.equal(orca.status(), "off");
          assert.equal(orca.summary(), null);
          assert.equal(orca.marks(), null);
          assert.equal(orca.origin, null);
          assert.deepEqual(orca.forScope(null, "iss-00001"), []);
          orca.subscribe(unexpected)();
          orca.stop();
        }
    """,
        tmp_path,
    )


def test_one_watcher_notifies_caches_matches_and_discards_failed_reads(tmp_path: Path) -> None:
    run_node(
        """
        const origin = "http://127.0.0.1:8791";
        const imports = [], styles = [];
        let callbacks, watching = 0, stops = 0;
        const marks = {watchWorktreeSummary(base, options) {
          assert.equal(base, origin);
          watching++;
          callbacks = options;
          return {stop() {stops++;}};
        }};
        const orca = createOrca({enabled: true, origin}, {
          importModule(url) {imports.push(url); return Promise.resolve(marks);},
          addStylesheet(url) {styles.push(url);},
          // iss-00721: only the expiry of the kept summary (5 minutes) may be scheduled
          setTimer(fn, ms) {if (ms !== 10000) return 0; throw new Error("successful import must not schedule a retry");},
          clearTimer() {},
        });
        assert.equal(orca.status(), "loading");
        assert.equal(orca.summary(), null);
        assert.equal(orca.marks(), null);
        assert.deepEqual(orca.forScope({}, "iss-00001"), []);
        let notices = 0;
        orca.subscribe(() => {throw new Error("subscriber failed");});
        const unsubscribe = orca.subscribe(() => notices++);
        await flush();
        assert.deepEqual(styles, [origin + "/embed/agent-marks.css"]);
        assert.deepEqual(imports, [origin + "/embed/agent-marks.js"]);
        assert.equal(watching, 1);
        assert.equal(orca.marks(), marks);
        assert.equal(orca.origin, origin);
        const structure = {worktrees: {status: "ok", paths: ["/repo", "/one"]}, scopes: [
          {id: "iss-00001", worktrees: [{path: "/one", branch: "feature"}]},
        ]};
        const worktree = {id: "w", path: "/one", branch: "feature", project: {id: "p"}};
        const document = {schema: "orca-web.worktree-summary/v1", connection: {state: "connected"}, worktrees: [worktree]};
        callbacks.onDocument(document);
        assert.equal(orca.status(), "ok");
        assert.equal(orca.summary(), document);
        assert.equal(notices, 1);
        callbacks.onDocument(document);
        assert.equal(notices, 1);
        const matched = orca.forScope(structure, "iss-00001");
        assert.deepEqual(matched, [worktree]);
        assert.equal(orca.forScope(structure, "iss-00001"), matched);
        assert.notEqual(orca.forScope({...structure}, "iss-00001"), matched);
        const cached = orca.forScope(structure, "iss-00001");
        callbacks.onDocument({...document});
        assert.equal(notices, 2);
        assert.notEqual(orca.forScope(structure, "iss-00001"), cached);
        callbacks.onDocument({...document, connection: {state: "starting"}});
        assert.equal(orca.status(), "orca-starting");
        assert.equal(orca.summary(), null);
        assert.deepEqual(orca.forScope(structure, "iss-00001"), []);
        callbacks.onDocument({...document, connection: {state: "unreachable"}});
        assert.equal(orca.status(), "orca-unreachable");
        callbacks.onDocument({schema: "different", worktrees: []});
        assert.equal(orca.status(), "unreachable");
        callbacks.onDocument(document);
        callbacks.onError(new Error("offline"));
        assert.equal(orca.status(), "unreachable");
        assert.equal(orca.summary(), null);
        assert.deepEqual(orca.forScope(structure, "iss-00001"), []);
        const before = notices;
        callbacks.onError(new Error("still offline"));
        assert.equal(notices, before);
        unsubscribe();
        callbacks.onDocument(document);
        assert.equal(notices, before);
        orca.stop();
        orca.stop();
        assert.equal(stops, 1);
        callbacks.onError(new Error("late error"));
        assert.equal(orca.status(), "ok");
    """,
        tmp_path,
    )


def test_failed_imports_retry_with_fresh_urls_and_stop_cancels_pending_retry(tmp_path: Path) -> None:
    run_node(
        """
        const origin = "http://127.0.0.1:8791";
        const imports = [], styles = [], timers = new Map(), cleared = [];
        let nextId = 0, watches = 0, stops = 0;
        const deps = {
          importModule(url) {
            imports.push(url);
            if (imports.length < 3) throw new Error("import failed");
            return Promise.resolve({watchWorktreeSummary() {watches++; return {stop() {stops++;}};}});
          },
          addStylesheet(url) {styles.push(url);},
          setTimer(fn, ms) {assert.equal(ms, 10000); timers.set(nextId, fn); return nextId++;},
          clearTimer(id) {cleared.push(id); timers.delete(id);},
        };
        const orca = createOrca({enabled: true, origin}, deps);
        await flush();
        assert.equal(orca.status(), "unreachable");
        assert.equal(orca.summary(), null);
        assert.equal(watches, 0);
        assert.equal(timers.size, 1);
        const tick = async () => {const [id, fn] = timers.entries().next().value; timers.delete(id); fn(); await flush();};
        await tick();
        assert.equal(timers.size, 1);
        assert.equal(watches, 0);
        await tick();
        assert.equal(timers.size, 0);
        assert.equal(watches, 1);
        assert.equal(styles.length, 1);
        assert.deepEqual(imports, [origin + "/embed/agent-marks.js", origin + "/embed/agent-marks.js?r=1", origin + "/embed/agent-marks.js?r=2"]);
        orca.stop();
        assert.equal(stops, 1);
        const pending = createOrca({enabled: true, origin}, {
          ...deps, importModule() {throw new Error("offline");}, retryMs: 25,
          setTimer(fn, ms) {assert.equal(ms, 25); timers.set(nextId, fn); return nextId++;},
        });
        await flush();
        assert.equal(timers.size, 1);
        const pendingId = timers.keys().next().value;
        pending.stop();
        pending.stop();
        assert.equal(timers.size, 0);
        assert.deepEqual(cleared, [pendingId]);
    """,
        tmp_path,
    )


def test_stop_during_pending_import_never_starts_a_watcher_or_retry(tmp_path: Path) -> None:
    run_node(
        """
        for (const succeed of [true, false]) {
          let resolve, reject;
          const importing = new Promise((yes, no) => {resolve = yes; reject = no;});
          const orca = createOrca({enabled: true, origin: "http://127.0.0.1:8791"}, {
            importModule: () => importing, addStylesheet() {},
            setTimer() {throw new Error("stopped reader must not retry");},
          });
          orca.stop();
          if (succeed) resolve({watchWorktreeSummary() {throw new Error("stopped reader must not watch");}});
          else reject(new Error("import failed after stop"));
          await flush();
          assert.equal(orca.marks(), null);
          assert.equal(orca.status(), "loading");
        }
    """,
        tmp_path,
    )


def test_async_import_failure_notifies_and_can_be_stopped_by_its_subscriber(tmp_path: Path) -> None:
    run_node(
        """
        const orca = createOrca({enabled: true, origin: "http://127.0.0.1:8791"}, {
          importModule: () => Promise.reject(new Error("offline")), addStylesheet() {},
          setTimer() {throw new Error("subscriber stopped the reader");},
        });
        let notices = 0;
        orca.subscribe(() => {notices++; orca.stop();});
        await flush();
        assert.equal(notices, 1);
        assert.equal(orca.status(), "unreachable");
        assert.equal(orca.summary(), null);
    """,
        tmp_path,
    )


# --- iss-00721 T-03: commandSummary keeps the last ok summary for a while ------------------------------------------

HOLD_HARNESS = """
const origin = "http://127.0.0.1:8791";
const connected = (n) => ({schema: "orca-web.worktree-summary/v1", connection: {state: "connected"}, worktrees: [], n});
function harness(extra = {}) {
  let clock = 1000, nextId = 0, callbacks = null, stops = 0;
  const timers = new Map(), cleared = [];
  const orca = createOrca({enabled: true, origin}, {
    importModule: () => Promise.resolve({watchWorktreeSummary(base, options) {callbacks = options; return {stop() {stops++;}};}}),
    addStylesheet() {},
    setTimer(fn, ms) {timers.set(nextId, {fn, ms, at: clock}); return nextId++;},
    clearTimer(id) {cleared.push(id); timers.delete(id);},
    now: () => clock,
    ...extra,
  });
  let notices = 0;
  orca.subscribe(() => notices++);
  return {
    orca, timers, cleared,
    get callbacks() {return callbacks;},
    get notices() {return notices;},
    advance(ms) {clock += ms;},
    // run the timers due by now, in order of their due time
    fire() {
      const due = [...timers.entries()].filter(([, t]) => t.at + t.ms <= clock).sort((a, b) => a[1].at + a[1].ms - (b[1].at + b[1].ms));
      for (const [id, t] of due) {timers.delete(id); t.fn();}
      return due.length;
    },
  };
}
"""


def run_hold(script: str, tmp_path: Path) -> None:
    run_node(HOLD_HARNESS + textwrap.dedent(script), tmp_path)


def test_hold_ms_is_five_minutes(tmp_path: Path) -> None:
    run_node(
        f"""
        const {{HOLD_MS}} = await import({json.dumps((CORE / "orca.js").as_uri())});
        assert.equal(HOLD_MS, 300000);
    """,
        tmp_path,
    )


def test_command_summary_keeps_the_last_ok_summary_while_not_ok(tmp_path: Path) -> None:
    """R-02: an error, starting, unreachable or a malformed summary after an ok one keep it for the lines and bands,
    while status(), summary() and forScope stay as today; a new ok summary replaces it."""
    run_hold(
        """
        const h = harness();
        await flush();
        assert.equal(h.orca.commandSummary(), null);  // F-01: never ok yet
        const first = connected(1);
        h.callbacks.onDocument(first);
        assert.equal(h.orca.commandSummary(), first);
        assert.equal(h.timers.size, 0);  // nothing to expire while ok
        const notices = h.notices;
        h.advance(1000);
        h.callbacks.onError(new Error("offline"));
        assert.equal(h.orca.status(), "unreachable");
        assert.equal(h.orca.summary(), null);
        assert.deepEqual(h.orca.forScope({worktrees: {status: "ok", paths: []}, scopes: []}, "iss-00001"), []);
        assert.equal(h.orca.commandSummary(), first);
        assert.equal(h.notices, notices + 1);  // the status changed: today's notice
        assert.equal(h.timers.size, 1);
        assert.equal([...h.timers.values()][0].ms, 299000);  // from the time the ok summary came
        for (const doc of [
          {...first, connection: {state: "starting"}},
          {...first, connection: {state: "unreachable"}},
          {schema: "different", worktrees: []},
        ]) {
          h.callbacks.onDocument(doc);
          assert.notEqual(h.orca.status(), "ok");
          assert.equal(h.orca.summary(), null);
          assert.equal(h.orca.commandSummary(), first);
        }
        assert.equal(h.timers.size, 1);  // one expiry, not one a read
        const second = connected(2);
        h.callbacks.onDocument(second);
        assert.equal(h.orca.status(), "ok");
        assert.equal(h.orca.commandSummary(), second);
        assert.equal(h.timers.size, 0);  // back to ok: the expiry is cancelled
        assert.equal(h.cleared.length, 1);
        h.callbacks.onDocument({...second, connection: {state: "starting"}});
        assert.equal(h.orca.commandSummary(), second);
    """,
        tmp_path,
    )


def test_command_summary_expires_after_the_hold_and_notifies_once(tmp_path: Path) -> None:
    """R-03: past the hold from the last ok, commandSummary() is null and the subscribers hear it once; a subscriber's
    error does not stop the others."""
    run_hold(
        """
        const h = harness();
        await flush();
        h.orca.subscribe(() => {throw new Error("subscriber failed");});
        let later = 0;
        h.orca.subscribe(() => later++);
        const first = connected(1);
        h.callbacks.onDocument(first);
        h.advance(60000);
        h.callbacks.onError(new Error("offline"));
        const notices = h.notices, laterBefore = later;
        h.advance(239999);
        assert.equal(h.fire(), 0);
        assert.equal(h.orca.commandSummary(), first);
        h.advance(1);
        assert.equal(h.fire(), 1);
        assert.equal(h.orca.commandSummary(), null);
        assert.equal(h.notices, notices + 1);
        assert.equal(later, laterBefore + 1);
        assert.equal(h.timers.size, 0);
        h.callbacks.onError(new Error("still offline"));
        assert.equal(h.timers.size, 0);  // nothing held, nothing to expire
        assert.equal(h.notices, notices + 1);
        assert.equal(h.orca.commandSummary(), null);
    """,
        tmp_path,
    )


def test_command_summary_is_null_past_the_hold_even_before_the_timer_runs(tmp_path: Path) -> None:
    """R-03: a late timer does not keep an old summary; an early timer waits for the rest of the hold."""
    run_hold(
        """
        const h = harness({holdMs: 1000});
        await flush();
        const first = connected(1);
        h.callbacks.onDocument(first);
        h.callbacks.onError(new Error("offline"));
        h.advance(1000);
        assert.equal(h.orca.commandSummary(), null);
        // a timer that runs early schedules the rest instead of expiring
        const [[id, t]] = [...h.timers.entries()];
        h.timers.delete(id);
        h.advance(-400);
        const notices = h.notices;
        t.fn();
        assert.equal(h.notices, notices);
        assert.equal(h.orca.commandSummary(), first);
        assert.equal(h.timers.size, 1);
        assert.equal([...h.timers.values()][0].ms, 400);
        h.advance(400);
        assert.equal(h.fire(), 1);
        assert.equal(h.orca.commandSummary(), null);
        assert.equal(h.notices, notices + 1);
    """,
        tmp_path,
    )


def test_command_summary_back_to_ok_before_the_hold_never_expires(tmp_path: Path) -> None:
    """R-03: an ok summary before the hold ends cancels the expiry; no notice comes from it."""
    run_hold(
        """
        const h = harness();
        await flush();
        h.callbacks.onDocument(connected(1));
        h.callbacks.onError(new Error("offline"));
        const [id] = h.timers.keys();
        h.advance(100000);
        const again = connected(2);
        h.callbacks.onDocument(again);
        assert.deepEqual(h.cleared, [id]);
        const notices = h.notices;
        h.advance(300000);
        assert.equal(h.fire(), 0);
        assert.equal(h.notices, notices);
        assert.equal(h.orca.commandSummary(), again);
    """,
        tmp_path,
    )


def test_stop_cancels_the_expiry(tmp_path: Path) -> None:
    """F-03: stop() cancels the expiry; nothing is notified after it."""
    run_hold(
        """
        const h = harness();
        await flush();
        h.callbacks.onDocument(connected(1));
        h.callbacks.onError(new Error("offline"));
        const [id] = h.timers.keys();
        const notices = h.notices;
        h.orca.stop();
        assert.ok(h.cleared.includes(id));
        assert.equal(h.timers.size, 0);
        assert.equal(h.notices, notices);
    """,
        tmp_path,
    )


def test_command_summary_is_null_when_off_or_never_ok(tmp_path: Path) -> None:
    """F-01, F-02: off is always null; a reader that never had an ok summary is null and schedules nothing."""
    run_hold(
        """
        for (const config of [null, {enabled: false, origin}]) {
          assert.equal(createOrca(config).commandSummary(), null);
        }
        const h = harness();
        assert.equal(h.orca.commandSummary(), null);  // loading
        await flush();
        h.callbacks.onDocument({...connected(1), connection: {state: "starting"}});
        h.callbacks.onError(new Error("offline"));
        assert.equal(h.orca.commandSummary(), null);
        assert.equal(h.timers.size, 0);
    """,
        tmp_path,
    )
