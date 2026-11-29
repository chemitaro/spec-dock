// iss-00693 D-03: a few routing workers (route_worker.js) for the cross-repository structure. createRoutePool() is null
// where module workers cannot be made; the page then routes on its own thread as before (F-01).
const MAX_WORKERS = 3;
// D-09: a failed worker is made again after a wait that doubles with each failure in a row; the third failure in a row
// with no success between breaks the pool (every routing is then rejected at once and the page routes it, F-01).
const MAX_FAILURES = 3;
const retryDelay = (failures) => Math.min(4000, 250 * 2 ** (failures - 1));

const spawn = () => new Worker(new URL("./route_worker.js", import.meta.url), { type: "module" });

// iss-00696 D-08: idleMs (a positive number) stops a worker with no work after that long and makes it again for the
// next routing (a touch device's one worker gives its heap back); a stop is not a failure. Without it nothing stops.
export function createRoutePool({ size, idleMs } = {}) {
  if (typeof globalThis.Worker !== "function") return null;
  let first;
  try {
    first = spawn();
  } catch {
    return null;
  }
  const cores = globalThis.navigator?.hardwareConcurrency || 2;
  const limit = size ?? Math.min(MAX_WORKERS, Math.max(1, cores - 1));
  const slots = []; // {worker, job, timer, idle}: timer while the slot waits to make its worker again, idle its stop
  const resting = idleMs > 0;
  const queue = []; // jobs waiting for a free worker
  let seq = 0;
  let closed = false;
  let broken = false;
  let failures = 0; // failures in a row with no success between

  const settle = (slot, fn) => {
    const job = slot.job;
    slot.job = null;
    if (job) fn(job);
    pump();
    rest(slot);
  };
  // iss-00696 D-08: a slot with a worker and no work, and nothing queued, stops its worker after idleMs
  const rest = (slot) => {
    if (!resting || closed || broken || slot.job || !slot.worker || queue.length) return;
    clearTimeout(slot.idle);
    slot.idle = setTimeout(() => {
      slot.idle = 0;
      if (closed || slot.job || !slot.worker) return;
      try {
        slot.worker.terminate();
      } catch {
        // already gone
      }
      slot.worker = null; // made again by pump() for the next routing; failures are not touched
    }, idleMs);
  };
  const wake = (slot) => {
    clearTimeout(slot.idle);
    slot.idle = 0;
  };
  const rejectQueue = (reason) => {
    for (const job of queue.splice(0)) job.reject(new Error(reason));
  };
  // A failure of a slot's worker (its message, its error, or its making): the slot waits, then makes it again.
  const failed = (slot) => {
    failures++;
    if (failures >= MAX_FAILURES) {
      broken = true;
      for (const s of slots) {
        clearTimeout(s.timer);
        s.timer = 0;
      }
      rejectQueue("routing workers broken");
      return;
    }
    slot.timer = setTimeout(() => {
      slot.timer = 0;
      if (closed || broken) return;
      if (!slot.worker) {
        try {
          attach(slot, spawn());
        } catch {
          failed(slot);
          return;
        }
      }
      pump();
      rest(slot);
    }, retryDelay(failures));
  };
  // A broken worker: its job fails (the page routes it itself) and a new worker takes its place after the wait.
  const renew = (slot, reason) => {
    try {
      slot.worker.terminate();
    } catch {
      // already gone
    }
    slot.worker = null;
    if (!closed) failed(slot);
    settle(slot, (job) => job.reject(new Error(reason)));
  };
  const attach = (slot, worker) => {
    slot.worker = worker;
    worker.onmessage = (event) => {
      const msg = event.data || {};
      if (!slot.job || msg.id !== slot.job.id) return;
      if (msg.ok) {
        failures = 0;
        settle(slot, (job) => job.resolve(msg.eg));
      } else renew(slot, msg.error || "routing failed");
    };
    worker.onerror = () => renew(slot, "worker error");
    worker.onmessageerror = () => renew(slot, "worker message error");
  };
  attach((slots[0] = { worker: null, job: null, timer: 0, idle: 0 }), first);
  rest(slots[0]);

  function pump() {
    while (!closed && !broken && queue.length) {
      let slot = slots.find((s) => !s.job && !s.timer);
      if (!slot && slots.length < limit) slots.push((slot = { worker: null, job: null, timer: 0, idle: 0 }));
      if (!slot) return;
      wake(slot);
      if (!slot.worker) {
        try {
          attach(slot, spawn());
        } catch (error) {
          queue.shift().reject(error); // F-01: this job is routed on the page
          failed(slot);
          continue;
        }
      }
      const job = queue.shift();
      slot.job = job;
      try {
        slot.worker.postMessage({ id: job.id, scopes: job.scopes, cleanup: job.cleanup, options: job.options });
      } catch (error) {
        renew(slot, String(error?.message ?? error));
      }
    }
  }

  return {
    size: limit,
    get broken() {
      return broken;
    },
    get alive() {
      return slots.filter((s) => s.worker).length;
    },
    route(scopes, cleanup, options) {
      if (closed) return Promise.reject(new Error("closed"));
      if (broken) return Promise.reject(new Error("routing workers broken"));
      return new Promise((resolve, reject) => {
        queue.push({ id: ++seq, scopes, cleanup, options, resolve, reject });
        pump();
      });
    },
    terminate() {
      closed = true;
      rejectQueue("closed");
      for (const slot of slots) {
        clearTimeout(slot.timer);
        slot.timer = 0;
        wake(slot);
        const job = slot.job;
        slot.job = null;
        try {
          slot.worker?.terminate();
        } catch {
          // already gone
        }
        slot.worker = null;
        job?.reject(new Error("closed"));
      }
    },
  };
}
