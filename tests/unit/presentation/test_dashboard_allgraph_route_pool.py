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
  terminate() {}
};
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
