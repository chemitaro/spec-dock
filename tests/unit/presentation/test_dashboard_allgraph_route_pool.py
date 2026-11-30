"""The routing workers' pool after failures (iss-00693 T-13, R-09, D-09), with a fake Worker and a fake clock in node."""

from __future__ import annotations

import json
import subprocess
from typing import Any

from tests.unit.presentation.test_dashboard_graph_js import ASSETS, _node

POOL = ASSETS / "views" / "allgraph" / "route_pool.js"

# The fake Worker answers as the test says ("ok", "fail" (ok false), "error" (the error event)), or throws when made
# (`throwOnMake`). The fake clock holds the pool's timers; `advance(ms)` runs those due. Every routing is recorded with
# the time it was asked, the worker made with the time it was made.
_PRELUDE = """
let now = 0;
const timers = [];
globalThis.setTimeout = (fn, ms = 0) => (timers.push({ at: now + ms, fn, ms }), timers.length);
globalThis.clearTimeout = (id) => { if (id) timers[id - 1] = null; };
const delays = [];
const realPush = timers.push.bind(timers);
timers.push = (t) => (delays.push(t.ms), realPush(t));
function advance(ms) {
  const end = now + ms;
  for (;;) {
    const due = timers.map((t, i) => [t, i]).filter(([t]) => t && t.at <= end).sort((a, b) => a[0].at - b[0].at)[0];
    if (!due) break;
    timers[due[1]] = null;
    now = due[0].at;
    due[0].fn();
  }
  now = end;
}
const made = [];
const asked = [];
let throwOnMake = false;
Object.defineProperty(globalThis, "navigator", { value: { hardwareConcurrency: 4 }, configurable: true });
globalThis.Worker = class {
  constructor() {
    if (throwOnMake) throw new Error("no worker");
    made.push(now);
  }
  postMessage(data) { asked.push({ w: this, id: data.id, at: now }); }
  terminate() { terminated.push(now); }
};
const terminated = [];
function reply(mode) {
  const { w, id } = asked.shift();
  if (mode === "error") w.onerror?.({});
  else if (mode === "fail") w.onmessage?.({ data: { id, ok: false, error: "fake" } });
  else w.onmessage?.({ data: { id, ok: true, eg: { ok: 1 } } });
}
const flush = () => new Promise((r) => setImmediate(r));
const outcome = (p) => p.then(() => "ok", () => "rejected");
"""


def _run(body: str) -> dict[str, Any]:
    script = f"{_PRELUDE}\nconst {{ createRoutePool }} = await import({json.dumps(POOL.as_uri())});\n{body}"
    result = subprocess.run(
        [_node(), "--input-type=module", "-e", script], capture_output=True, text=True, timeout=60, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_failures_in_a_row_wait_longer_before_a_worker_is_made_again_then_stop() -> None:
    """R-09: one worker; each failure waits 250, 500 ms before the worker is made again; the third in a row breaks the
    pool: the waiting routing and every later one are rejected at once and no worker is made."""
    out = _run(
        """
        const pool = createRoutePool({ size: 1 });
        const res = [];
        const a = outcome(pool.route([], [], {}));
        const b = outcome(pool.route([], [], {})); // waits in the queue for the one worker
        reply("fail");
        await flush();
        res.push(await a);
        const madeAfterFirst = made.length;
        advance(249);
        const before250 = { made: made.length, asked: asked.length };
        advance(1);
        const at250 = { made: made.length, asked: asked.length, at: asked[0]?.at };
        reply("error");
        await flush();
        res.push(await b);
        const c = outcome(pool.route([], [], {}));
        advance(499);
        const before500 = { made: made.length, asked: asked.length };
        advance(1);
        const at500 = { made: made.length, asked: asked.length };
        reply("fail");
        await flush();
        res.push(await c);
        const madeBroken = made.length;
        const d = outcome(pool.route([], [], {}));
        await flush();
        res.push(await d);
        advance(10000);
        process.stdout.write(JSON.stringify({
          res, madeAfterFirst, before250, at250, before500, at500, madeBroken, madeEnd: made.length,
          askedEnd: asked.length, broken: pool.broken, size: pool.size, delays: delays.filter((ms) => ms > 0),
        }));
        """
    )
    assert out["res"] == ["rejected", "rejected", "rejected", "rejected"]
    assert out["madeAfterFirst"] == 1  # not made again at once
    assert out["before250"] == {"made": 1, "asked": 0}
    assert out["at250"] == {"made": 2, "asked": 1, "at": 250}  # made again after 250 ms, then the queued routing
    assert out["before500"] == {"made": 2, "asked": 0}
    assert out["at500"] == {"made": 3, "asked": 1}
    assert out["madeBroken"] == 3 and out["madeEnd"] == 3 and out["askedEnd"] == 0
    assert out["broken"] is True and out["size"] == 1
    assert out["delays"] == [250, 500]


def test_a_success_between_failures_counts_again() -> None:
    """R-09: fail, fail, ok, fail, fail: the pool still routes; the wait after the success starts again at 250 ms."""
    out = _run(
        """
        const pool = createRoutePool({ size: 1 });
        const res = [];
        for (const mode of ["fail", "fail", "ok", "fail", "fail"]) {
          const p = outcome(pool.route([], [], {}));
          advance(5000);
          reply(mode);
          await flush();
          res.push(await p);
        }
        const last = outcome(pool.route([], [], {}));
        advance(5000);
        const askedNow = asked.length;
        process.stdout.write(JSON.stringify({ res, askedNow, broken: pool.broken, delays: delays.filter((ms) => ms > 0) }));
        """
    )
    assert out["res"] == ["rejected", "rejected", "ok", "rejected", "rejected"]
    assert out["askedNow"] == 1 and out["broken"] is False
    assert out["delays"] == [250, 500, 250, 500]


def test_a_worker_that_cannot_be_made_again_counts_as_a_failure() -> None:
    """R-09, D-09: the making's exception is a failure too: after it the pool breaks and rejects at once."""
    out = _run(
        """
        const pool = createRoutePool({ size: 1 });
        const a = outcome(pool.route([], [], {}));
        reply("fail");
        await flush();
        throwOnMake = true;
        const b = outcome(pool.route([], [], {}));
        advance(250); // made again: throws (2nd failure)
        advance(500); // again: throws (3rd): broken
        await flush();
        const res = [await a, await b];
        const c = await outcome(pool.route([], [], {}));
        process.stdout.write(JSON.stringify({ res, c, broken: pool.broken, made: made.length }));
        """
    )
    assert out == {"res": ["rejected", "rejected"], "c": "rejected", "broken": True, "made": 1}


def test_other_free_workers_take_routings_while_one_waits_to_be_made_again() -> None:
    """D-09: during the wait the broken slot takes nothing; a free worker routes the queue."""
    out = _run(
        """
        const pool = createRoutePool({ size: 2 });
        const a = outcome(pool.route([], [], {}));
        const b = outcome(pool.route([], [], {}));
        reply("fail"); // the first worker's
        await flush();
        reply("ok");
        await flush();
        const c = outcome(pool.route([], [], {}));
        const askedNow = asked.length;
        reply("ok");
        await flush();
        process.stdout.write(JSON.stringify({ res: [await a, await b, await c], askedNow, made: made.length }));
        """
    )
    assert out == {"res": ["rejected", "ok", "ok"], "askedNow": 1, "made": 2}


# --- iss-00696 T-10 (R-08, D-08): a touch device's one worker, stopped while it has no work -------------------------


def test_an_idle_worker_is_stopped_after_idle_ms_and_made_again_for_the_next_routing() -> None:
    """The first worker with no work stops after idleMs; one that worked stops idleMs after its answer; the next
    routing makes it again and gets its answer; alive counts the workers there."""
    out = _run(
        """
        const pool = createRoutePool({ size: 1, idleMs: 3000 });
        const alive0 = pool.alive;
        advance(2999);
        const before = { terminated: terminated.length, alive: pool.alive };
        advance(1);
        const first = { terminated: [...terminated], alive: pool.alive };
        const a = outcome(pool.route([], [], {}));
        const remade = { made: [...made], asked: asked.length, alive: pool.alive };
        advance(10000); // working: never stopped while it routes
        const working = { terminated: terminated.length, alive: pool.alive };
        reply("ok");
        await flush();
        const res = await a;
        advance(2999);
        const idleBefore = terminated.length;
        advance(1);
        process.stdout.write(JSON.stringify({ alive0, before, first, remade, working, res, idleBefore,
          end: { terminated: [...terminated], alive: pool.alive, broken: pool.broken } }));
        """
    )
    assert out["alive0"] == 1
    assert out["before"] == {"terminated": 0, "alive": 1}
    assert out["first"] == {"terminated": [3000], "alive": 0}
    assert out["remade"] == {"made": [0, 3000], "asked": 1, "alive": 1}
    assert out["working"] == {"terminated": 1, "alive": 1}
    assert out["res"] == "ok"
    assert out["idleBefore"] == 1
    assert out["end"] == {"terminated": [3000, 16000], "alive": 0, "broken": False}


def test_a_queued_routing_keeps_the_worker_and_a_new_routing_cancels_the_stop() -> None:
    """A routing asked before idleMs passes cancels the stop: the same worker routes it (no new one)."""
    out = _run(
        """
        const pool = createRoutePool({ size: 1, idleMs: 3000 });
        const a = outcome(pool.route([], [], {}));
        const b = outcome(pool.route([], [], {})); // queued
        reply("ok");
        await flush();
        advance(2000);
        const mid = { terminated: terminated.length, asked: asked.length };
        reply("ok");
        await flush();
        advance(2000);
        const c = outcome(pool.route([], [], {}));
        advance(2000);
        reply("ok");
        await flush();
        process.stdout.write(JSON.stringify({ res: [await a, await b, await c], mid, made: made.length,
          terminated: terminated.length }));
        """
    )
    assert out == {"res": ["ok", "ok", "ok"], "mid": {"terminated": 0, "asked": 1}, "made": 1, "terminated": 0}


def test_stopping_an_idle_worker_is_not_a_failure() -> None:
    """Stops between routings never count: after many stops the pool breaks only at the third failure in a row."""
    out = _run(
        """
        const pool = createRoutePool({ size: 1, idleMs: 3000 });
        const res = [];
        for (let i = 0; i < 4; i++) {
          advance(5000); // stopped
          const p = outcome(pool.route([], [], {}));
          reply("ok");
          await flush();
          res.push(await p);
        }
        const stops = terminated.length;
        for (const mode of ["fail", "fail"]) {
          const p = outcome(pool.route([], [], {}));
          advance(5000);
          reply(mode);
          await flush();
          res.push(await p);
        }
        const brokenAfterTwo = pool.broken;
        const p = outcome(pool.route([], [], {}));
        advance(5000);
        reply("fail");
        await flush();
        res.push(await p);
        process.stdout.write(JSON.stringify({ res, stops, brokenAfterTwo, broken: pool.broken }));
        """
    )
    assert out["stops"] >= 4
    assert out["res"] == ["ok"] * 4 + ["rejected"] * 3
    assert out["brokenAfterTwo"] is False and out["broken"] is True


def test_without_idle_ms_a_worker_is_never_stopped() -> None:
    out = _run(
        """
        const pool = createRoutePool({ size: 1 });
        advance(60000);
        const a = outcome(pool.route([], [], {}));
        reply("ok");
        await flush();
        advance(60000);
        process.stdout.write(JSON.stringify({ res: await a, terminated: terminated.length, made: made.length,
          alive: pool.alive }));
        """
    )
    assert out == {"res": "ok", "terminated": 0, "made": 1, "alive": 1}


def test_closing_the_pool_clears_the_idle_clock() -> None:
    out = _run(
        """
        const pool = createRoutePool({ size: 1, idleMs: 3000 });
        pool.terminate();
        const n = terminated.length;
        advance(10000);
        process.stdout.write(JSON.stringify({ n, terminated: terminated.length, alive: pool.alive }));
        """
    )
    assert out == {"n": 1, "terminated": 1, "alive": 0}
