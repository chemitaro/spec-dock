// Shared by cross-repository views. Persist exclusions and optional sibling order.
const KEY = "specdock.repositories.v1";
const strings = (values) => [...new Set(values.filter((key) => typeof key === "string" && key))];

function normalize(value) {
  const order = Array.isArray(value?.order) ? value.order
    .filter((row) => (row?.parent === null || (typeof row?.parent === "string" && row.parent.trim())) && Array.isArray(row.keys))
    .map(({ parent, keys }) => ({ parent, keys: strings(keys).filter(key => key.trim() && key !== parent) }))
    .filter(row => row.keys.length) : [];
  const out = { excluded: Array.isArray(value?.excluded) ? strings(value.excluded) : [], order: order.length ? order : null };
  if (Array.isArray(value?.previous)) out.previous = strings(value.previous); // the selection before the last change
  return out;
}

export function repositoryPreferences() {
  const listeners = new Set();
  let prefs = normalize(null);
  let unavailable = false;
  const pendingOrder = [];
  const pendingExcluded = new Map();
  function read() {
    try {
      const raw = localStorage.getItem(KEY);
      unavailable = false;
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
    if (!unavailable) { pendingExcluded.clear(); pendingOrder.length = 0; }
    notify();
  });
  return {
    get value() { return prefs; },
    get unavailable() { return unavailable; },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    update(change, targets = [], replayOrder) {
      // A denied read hides even absent repositories. Replay only explicit choices.
      read();
      const before = new Set(prefs.excluded);
      for (const [key, excluded] of pendingExcluded) {
        if (excluded) before.add(key);
        else before.delete(key);
      }
      const current = { ...prefs, excluded: [...before] };
      // A failed read leaves the page's choices in prefs. After a successful
      // read replay only the operations, preserving unknown slots and groups.
      if (!unavailable) {
        for (const replay of pendingOrder) current.order = replay(current);
      }
      const patch = change(current);
      if (!patch) {
        prefs = current;
        notify();
        return;
      }
      prefs = normalize({ ...current, ...patch });
      if (!unavailable) {
        try {
          localStorage.setItem(KEY, JSON.stringify(prefs));
          pendingExcluded.clear();
          pendingOrder.length = 0;
        } catch {
          unavailable = true;
        }
      }
      if (unavailable) {
        if ("order" in patch) {
          if (patch.order === null) pendingOrder.length = 0;
          pendingOrder.push(replayOrder ?? (saved => change(saved)?.order ?? saved.order));
        }
        const after = new Set(prefs.excluded);
        for (const key of targets) pendingExcluded.set(key, after.has(key));
        for (const key of before) if (!after.has(key)) pendingExcluded.set(key, false);
        for (const key of after) if (!before.has(key)) pendingExcluded.set(key, true);
      }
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
  const tree = (rows, visible) => rows.filter((row) => visible.has(row.repository))
    .map((row) => ({ ...row, parent: ancestor(row.repository, visible) }));
  const all = tree(listing, parents);
  const groups = new Map();
  for (const { parent, keys } of prefs.order || []) {
    if (!groups.has(parent)) groups.set(parent, new Set());
    for (const key of keys) groups.get(parent).add(key);
  }
  const byKey = new Map(all.map(row => [row.repository, row]));
  for (const { repository, parent } of all) {
    if (!groups.has(parent)) groups.set(parent, new Set());
    groups.get(parent).add(repository);
  }
  const order = Array.from(groups, ([parent, set]) => ({ parent, keys: [...set] }));
  const siblings = new Map(order.map(({parent, keys}) =>
    [parent, keys.filter(key => byKey.get(key)?.parent === parent)]));
  const ordered = [];
  function visit(parent) {
    for (const key of siblings.get(parent) || []) {
      ordered.push(byKey.get(key));
      visit(key);
    }
  }
  visit(null);
  const source = prefs.order ? ordered : listing;
  const selected = tree(source, keys);
  return { all: ordered, siblings, order, manual: !!prefs.order, selected, excluded: tree(source, excluded), overview: selected, keys,
    total: parents.size, count: keys.size };
}

// The short name of each repository: the name alone, with the owner when two share it.
export function shortNames(listing) {
  const seen = new Map();
  for (const { name } of listing) seen.set(name, (seen.get(name) || 0) + 1);
  return new Map(listing.map(({ repository, owner, name }) => [repository, seen.get(name) > 1 ? `${owner}/${name}` : name]));
}

// The next stored selection, remembering the one before it; null when nothing changes.
export function reselect({ excluded }, next) {
  const after = new Set(next);
  if (after.size === excluded.length && excluded.every((key) => after.has(key))) return null;
  return { excluded: [...after], previous: excluded };
}
const keysOf = (listing) => listing.map((row) => row.repository);
export const show = (prefs, keys) => reselect(prefs, prefs.excluded.filter((key) => !keys.includes(key)));
export const hide = (prefs, keys) => reselect(prefs, [...prefs.excluded, ...keys]);
export const only = (prefs, listing, key) =>
  reselect(prefs, [...prefs.excluded, ...keysOf(listing)].filter((other) => other !== key));
export const back = (prefs) => (prefs.previous ? reselect(prefs, prefs.previous) : null);

// Replace only occupied slots. Missing siblings keep their position until they return.
export function moveSibling(projection, parent, from, to, after) {
  const live = projection.siblings.get(parent);
  const next = [...live];
  if (from === to || !next.includes(from) || !next.includes(to)) return null;
  // On replay the stored order can already place from on the intended side.
  // Resolve the insertion side on the original screen, never from that stored order.
  after ??= next.indexOf(from) < next.indexOf(to);
  next.splice(next.indexOf(from), 1);
  next.splice(next.indexOf(to) + (after ? 1 : 0), 0, from);
  const present = new Set(live);
  let i = 0;
  return projection.order.map(row => row.parent !== parent ? row :
    { parent, keys: row.keys.map(key => present.has(key) ? next[i++] : key) });
}
