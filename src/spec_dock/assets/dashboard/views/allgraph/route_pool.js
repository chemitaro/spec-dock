// iss-00693 D-03: a few routing workers (route_worker.js) for the cross-repository structure. createRoutePool() is null
// where module workers cannot be made; the page then routes on its own thread as before (F-01).
const MAX_WORKERS = 3;

const spawn = () => new Worker(new URL("./route_worker.js", import.meta.url), { type: "module" });

export function createRoutePool({ size } = {}) {
  if (typeof globalThis.Worker !== "function") return null;
  let first;
  try {
    first = spawn();
  } catch {
    return null;
  }
  const cores = globalThis.navigator?.hardwareConcurrency || 2;
  const limit = size ?? Math.min(MAX_WORKERS, Math.max(1, cores - 1));
  const slots = []; // {worker, job}
  const queue = []; // jobs waiting for a free worker
  let seq = 0;
  let closed = false;

  const settle = (slot, fn) => {
    const job = slot.job;
    slot.job = null;
    if (job) fn(job);
    pump();
  };
  // A broken worker: its job fails (the page routes it itself) and a new worker takes its place.
  const renew = (slot, reason) => {
    try {
      slot.worker.terminate();
    } catch {
      // already gone
    }
    slot.worker = null;
    if (!closed) {
      try {
        attach(slot, spawn());
      } catch {
        // made again for its next job, or that job is routed on the page
      }
    }
    settle(slot, (job) => job.reject(new Error(reason)));
  };
  const attach = (slot, worker) => {
    slot.worker = worker;
    worker.onmessage = (event) => {
      const msg = event.data || {};
      if (!slot.job || msg.id !== slot.job.id) return;
      if (msg.ok) settle(slot, (job) => job.resolve(msg.eg));
      else renew(slot, msg.error || "routing failed");
    };
    worker.onerror = () => renew(slot, "worker error");
    worker.onmessageerror = () => renew(slot, "worker message error");
  };
  attach((slots[0] = { worker: null, job: null }), first);

  function pump() {
    while (!closed && queue.length) {
      let slot = slots.find((s) => !s.job);
      if (!slot && slots.length < limit) slots.push((slot = { worker: null, job: null }));
      if (!slot) return;
      const job = queue.shift();
      if (!slot.worker) {
        try {
          attach(slot, spawn());
        } catch (error) {
          job.reject(error); // F-01: this job is routed on the page
          continue;
        }
      }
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
    route(scopes, cleanup, options) {
      if (closed) return Promise.reject(new Error("closed"));
      return new Promise((resolve, reject) => {
        queue.push({ id: ++seq, scopes, cleanup, options, resolve, reject });
        pump();
      });
    },
    terminate() {
      closed = true;
      for (const job of queue.splice(0)) job.reject(new Error("closed"));
      for (const slot of slots) {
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
