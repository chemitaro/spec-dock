// What the repositories' screens read, kept between the tabs. A repository already read is read again only when its
// revision changed. At most LIMIT reads run at once; a screen that is left aborts its signal and drops the rest.
import * as api from "./api.js";

export const LIMIT = 3;
const structures = new Map(); // repository -> its structure
const cards = new Map(); // repository -> its light summary
const listeners = new Set(); // told when a structure was read
const waiting = [];
let running = 0;

function next() {
  while (running < LIMIT && waiting.length) {
    const { task, signal, resolve, reject } = waiting.shift();
    if (signal?.aborted) {
      reject(signal.reason);
      continue;
    }
    running++;
    task().then(resolve, reject).finally(() => {
      running--;
      next();
    });
  }
}
export function limited(task, signal) {
  return new Promise((resolve, reject) => {
    waiting.push({ task, signal, resolve, reject });
    next();
  });
}

export const onStructure = (listener) => void listeners.add(listener);
export function forget() {
  structures.clear();
  cards.clear();
  schedules.clear();
}
export const structureOf = (repository) => structures.get(repository) ?? null;
export const cardOf = (repository) => cards.get(repository) ?? null;

export function readStructure(repository, signal) {
  return limited(async () => {
    const kept = structures.get(repository);
    if (kept && (await api.revision(repository, signal)).revision === kept.revision) return kept;
    const document = await api.structure(repository, null, signal);
    structures.set(repository, document);
    for (const listener of listeners) listener();
    return document;
  }, signal);
}

// A repository's schedule in one range, kept while the structure has the same revision. Each caller gets its own copy.
const schedules = new Map(); // "repository range" -> its document
export function readGantt(repository, range, revision, signal) {
  const key = `${repository} ${range}`;
  const kept = schedules.get(key);
  if (kept?.revision === revision) return Promise.resolve(structuredClone(kept));
  return limited(async () => {
    const document = await api.gantt(repository, range, signal);
    if (document?.revision === revision) schedules.set(key, structuredClone(document));
    return document;
  }, signal);
}

// A document the schedule could not draw is read again, not kept.
export const dropGantt = (repository, range) => void schedules.delete(`${repository} ${range}`);

export function readCard(repository, signal) {
  return limited(async () => {
    const document = await api.card(repository, signal);
    cards.set(repository, document);
    return document;
  }, signal);
}

// The structures a screen of several repositories draws: each is read once, then again when its revision changed.
// `news(repository)` follows every answer that changed something. stop() drops what is still waiting.
const REFRESH_MS = 5000;
export function watchStructures(news) {
  const rows = new Map(); // repository -> {data, error}; no row: not answered yet
  const reading = new Map(); // repository -> controller, only while this read belongs to the selection
  function cancel(key) {
    reading.get(key)?.abort(new Error("left"));
    reading.delete(key);
  }
  let keys = [];
  async function read(key) {
    if (reading.has(key)) return;
    const abort = new AbortController();
    reading.set(key, abort);
    const before = rows.get(key);
    let row;
    try {
      row = { data: await readStructure(key, abort.signal), error: null };
    } catch (error) {
      row = { data: before?.data ?? structureOf(key), error: error.message };
    }
    if (abort.signal.aborted) return;
    reading.delete(key);
    rows.set(key, row);
    if (!before || row.data !== before.data || row.error !== before.error) news(key);
  }
  const tick = () => {
    if (!document.hidden) keys.forEach(read);
  };
  const timer = setInterval(tick, REFRESH_MS);
  document.addEventListener("visibilitychange", tick);
  return {
    follow(next) {
      for (const key of reading.keys()) if (!next.includes(key)) cancel(key);
      const fresh = next.filter((key) => !keys.includes(key));
      keys = next;
      fresh.forEach(read);
    },
    row: (key) => rows.get(key) ?? { data: structureOf(key), error: null },
    answered: (key) => rows.has(key),
    stop() {
      for (const key of reading.keys()) cancel(key);
      clearInterval(timer);
      document.removeEventListener("visibilitychange", tick);
    },
  };
}
