// createMotion's busy mark (iss-00724 T-03), with a fake clock, fake timers and a fake long-task observer. Run by
// tests/unit/presentation/test_dashboard_graph_command_motion.py:
//   node dashboard_graph_command_busy.mjs <assets/dashboard directory> <request.json>
// request.json: {cases: {name: {busy: {window, enter, calm, leave} | null, observe: "fake" | "none" | "throws" |
//   "default", steps: [step]}}}
// step: {tasks: [[startTime, duration], …]} (the observer reports these long tasks at the clock's time),
//       {advance: ms} (the clock and its timers), {moved: true}, {stop: true}
// observe "default" leaves createMotion's own observer (PerformanceObserver of globalThis, which the case may fake with
// "po": "none" | "nolongtask" | "ok").
// Prints {cases: {name: [state after each step: {busy, timers, watching}]}}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));

const docListeners = {};
globalThis.document = {
  visibilityState: "visible",
  addEventListener: (t, fn) => (docListeners[t] ||= []).push(fn),
  removeEventListener: (t, fn) => (docListeners[t] = (docListeners[t] || []).filter((f) => f !== fn)),
};
const CV = await import(pathToFileURL(path.join(assets, "views/graph/command_view.js")).href);

function fakeView() {
  const set = new Set(["gx-view"]);
  const changes = [];
  return {
    changes,
    classList: {
      add: (c) => (set.has(c) ? null : (set.add(c), changes.push(`+${c}`))),
      remove: (c) => (set.has(c) ? (set.delete(c), changes.push(`-${c}`)) : null),
      toggle: (c, on) => {
        const want = on === undefined ? !set.has(c) : !!on;
        if (want && !set.has(c)) (set.add(c), changes.push(`+${c}`));
        if (!want && set.has(c)) (set.delete(c), changes.push(`-${c}`));
        return want;
      },
      contains: (c) => set.has(c),
    },
  };
}

function runCase(c) {
  let now = 0;
  let seq = 0;
  const timers = new Map();
  const setTimer = (fn, ms) => {
    const id = ++seq;
    timers.set(id, { at: now + ms, fn });
    return id;
  };
  const clearTimer = (id) => timers.delete(id);
  let report = null;
  let watching = false;
  const observes = { fake: (cb) => ((report = cb), (watching = true), () => ((watching = false), (report = null))) };
  observes.throws = () => {
    throw new Error("no longtask");
  };
  delete globalThis.PerformanceObserver;
  let po = null;
  if (c.po === "ok" || c.po === "nolongtask") {
    globalThis.PerformanceObserver = class {
      static supportedEntryTypes = c.po === "ok" ? ["longtask", "mark"] : ["mark"];
      constructor(cb) {
        this.cb = cb;
        po = this;
      }
      observe() {
        watching = true;
        report = (list) => this.cb({ getEntries: () => list });
      }
      disconnect() {
        watching = false;
        report = null;
      }
    };
  }
  const busy = c.busy ? { ...c.busy } : {};
  if (c.observe === "none") busy.observe = null;
  else if (c.observe !== "default") busy.observe = observes[c.observe ?? "fake"];
  Object.assign(busy, { now: () => now, setTimer, clearTimer });
  const view = fakeView();
  const m = CV.createMotion(view, { busy });
  const shots = [];
  const shot = () => ({ busy: m.state().busy, class: view.classList.contains("is-busy"), timers: timers.size, watching, changes: [...view.changes] });
  for (const s of c.steps || []) {
    if (s.tasks) report?.(s.tasks.map(([startTime, duration]) => ({ startTime, duration, entryType: "longtask" })));
    else if (s.advance) {
      const end = now + s.advance;
      for (;;) {
        const due = [...timers.entries()].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!due) break;
        timers.delete(due[0]);
        now = due[1].at;
        due[1].fn();
      }
      now = end;
    } else if (s.at !== undefined) now = s.at;
    else if (s.moved) m.moved();
    else if (s.stop) m.stop();
    shots.push(shot());
  }
  void po;
  return shots;
}

const out = { cases: {} };
for (const [name, c] of Object.entries(request.cases || {})) out.cases[name] = runCase(c);
process.stdout.write(JSON.stringify(out));
