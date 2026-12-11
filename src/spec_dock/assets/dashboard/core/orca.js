// One shared reader for the shell and its views (iss-00591 D-05).
import { matchWorktrees, orcaStatus } from "./orca_match.js";

function addStylesheet(href) {
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = href;
  document.head.append(link);
}

/**
 * How long the lines and bands keep the last ok summary while orca-web cannot be read or is not connected (iss-00721
 * R-02): long enough to cross a restart of orca-web or a failed read under load, short enough to come back to "no
 * lines" when Orca has really stopped.
 */
export const HOLD_MS = 300000;

export function createOrca(config, deps = {}) {
  const enabled = config?.enabled === true && typeof config.origin === "string";
  if (!enabled) return {
    origin: null,
    status: () => "off",
    summary: () => null,
    marks: () => null,
    forScope: () => [],
    commandSummary: () => null,
    subscribe: () => () => {},
    stop() {},
  };

  const origin = config.origin;
  const importModule = deps.importModule ?? ((url) => import(url));
  const setTimer = deps.setTimer ?? setTimeout;
  const clearTimer = deps.clearTimer ?? clearTimeout;
  const retryMs = deps.retryMs ?? 10000;
  const now = deps.now ?? Date.now;
  const holdMs = deps.holdMs ?? HOLD_MS;
  const subscribers = new Set();
  let read = "none";
  let last = null;
  let module = null;
  let watcher = null;
  let stopped = false;
  let timer = null;
  let attempt = 0;
  let cachedStructure = null;
  let cachedSummary = null;
  let cached = null;
  // the last summary read while ok, when it came, and the pending expiry of it (iss-00721 D-02)
  let held = null;
  let heldAt = 0;
  let expiry = null;
  const status = () => orcaStatus({ enabled, read, summary: last });

  function notify() {
    for (const fn of [...subscribers]) {
      try { fn(); } catch { /* one subscriber must not stop the others */ }
    }
  }

  function cancelExpiry() {
    if (expiry !== null) clearTimer(expiry);
    expiry = null;
  }

  function scheduleExpiry() {
    expiry = setTimer(expire, Math.max(0, heldAt + holdMs - now()));
  }

  function expire() {
    expiry = null;
    if (stopped || held === null) return;
    if (now() - heldAt < holdMs) {
      scheduleExpiry();
      return;
    }
    held = null;
    notify();
  }

  function update(nextRead, nextSummary) {
    if (stopped) return;
    const before = status();
    const previous = last;
    read = nextRead;
    last = nextSummary;
    if (status() === "ok") {
      held = last;
      heldAt = now();
      cancelExpiry();
    } else if (held !== null && expiry === null) {
      scheduleExpiry();
    }
    if (status() === before && last === previous) return;
    notify();
  }

  async function load() {
    try {
      const suffix = attempt === 0 ? "" : `?r=${attempt}`;
      attempt++;
      const loaded = await importModule(`${origin}/embed/agent-marks.js${suffix}`);
      if (stopped) return;
      module = loaded;
      watcher = loaded.watchWorktreeSummary(origin, {
        onDocument: (doc) => update("ok", doc),
        onError: () => update("failed", null),
      });
      if (stopped) watcher.stop();
    } catch {
      if (stopped) return;
      update("failed", null);
      if (!stopped) timer = setTimer(() => {
        timer = null;
        load();
      }, retryMs);
    }
  }

  (deps.addStylesheet ?? addStylesheet)(`${origin}/embed/agent-marks.css`);
  load();
  return {
    origin,
    status,
    summary: () => status() === "ok" ? last : null,
    /** The summary for the command lines and bands: the last ok one, kept for holdMs past it (iss-00721 R-02, R-03). */
    commandSummary() {
      if (status() === "ok") return last;
      return held !== null && now() - heldAt < holdMs ? held : null;
    },
    marks: () => module,
    subscribe(fn) {
      subscribers.add(fn);
      return () => subscribers.delete(fn);
    },
    forScope(structure, scopeId) {
      if (status() !== "ok") return [];
      if (cachedStructure !== structure || cachedSummary !== last) {
        cached = matchWorktrees(structure, last);
        cachedStructure = structure;
        cachedSummary = last;
      }
      return cached.byScope.get(scopeId) ?? [];
    },
    stop() {
      if (stopped) return;
      stopped = true;
      if (timer !== null) clearTimer(timer);
      timer = null;
      cancelExpiry();
      watcher?.stop();
      subscribers.clear();
    },
  };
}
