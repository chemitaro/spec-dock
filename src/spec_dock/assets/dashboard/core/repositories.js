// Shared by cross-repository views. Persist exceptions, never a snapshot of the catalog.
const KEY = "specdock.repositories.v1";
const strings = (values) => [...new Set(values.filter((key) => typeof key === "string" && key))];

function normalize(value) {
  const order = Array.isArray(value?.order) ? value.order
    .filter((row) => (row?.parent === null || typeof row?.parent === "string") && Array.isArray(row.keys))
    .map(({ parent, keys }) => ({ parent, keys: strings(keys) })) : [];
  return { excluded: Array.isArray(value?.excluded) ? strings(value.excluded) : [], order: order.length ? order : null };
}

export function repositoryPreferences() {
  const listeners = new Set();
  let prefs = normalize(null);
  let unavailable = false;
  let pendingExcluded = null;
  function read() {
    try {
      const raw = localStorage.getItem(KEY);
      unavailable = false;
      pendingExcluded = null;
      try {
        prefs = normalize(JSON.parse(raw));
      } catch {
        prefs = normalize(null);
      }
    } catch {
      unavailable = true;
    }
  }
  function notify() {
    for (const listener of listeners) listener();
  }
  read();
  window.addEventListener("storage", (event) => {
    if (event.key !== KEY && event.key !== null) return;
    if (event.storageArea === window.sessionStorage) return;
    read();
    notify();
  });
  return {
    get value() { return prefs; },
    get unavailable() { return unavailable; },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    update(change) {
      // Retry each operation, keeping unsaved choices while refreshing other fields.
      const pending = pendingExcluded;
      read();
      if (pending) prefs = { ...prefs, excluded: pending };
      prefs = normalize({ ...prefs, ...change(prefs) });
      if (!unavailable) {
        try {
          localStorage.setItem(KEY, JSON.stringify(prefs));
        } catch {
          unavailable = true;
        }
      }
      if (unavailable) pendingExcluded = prefs.excluded;
      notify();
    },
  };
}

export function project(listing, prefs) {
  const parents = new Map(listing.map((row) => [row.repository, row.parent]));
  const excluded = new Set(prefs.excluded);
  const keys = new Set([...parents.keys()].filter((key) => !excluded.has(key)));
  function ancestor(key, visible) {
    const seen = new Set([key]);
    let nearest = null;
    for (let parent = parents.get(key); parents.has(parent); parent = parents.get(parent)) {
      if (seen.has(parent)) return null;
      seen.add(parent);
      if (nearest === null && visible.has(parent)) nearest = parent;
    }
    return nearest;
  }
  const tree = (visible) => listing.filter((row) => visible.has(row.repository))
    .map((row) => ({ ...row, parent: ancestor(row.repository, visible) }));
  const selected = tree(keys);
  return { all: tree(parents), selected, excluded: tree(excluded), overview: selected, keys,
    total: parents.size, count: keys.size };
}
