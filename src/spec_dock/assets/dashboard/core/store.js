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

export function readCard(repository, signal) {
  return limited(async () => {
    const document = await api.card(repository, signal);
    cards.set(repository, document);
    return document;
  }, signal);
}
