// The repositories one page shows (exclusions and an optional sibling order), shared by all its screens.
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

// The choice in a page's address, short and readable:
//   ?repos=all-owner/a,b,other/c&repos_order=owner/b,a;owner/a:x,y
// `repos` names what is NOT shown, so a repository registered later is shown. `repos_order` has one group per parent
// (`parent:children`, no parent for the roots). A name without an owner has the owner of the name before it.
const PARAM = "repos";
const ORDER = "repos_order";
const NAME = /^github\.com\/([\w.-]+)\/([\w.-]+)$/;

function pack(keys) {
  let last = null;
  return keys.map((key) => NAME.exec(key)).filter(Boolean).map(([, owner, name]) => {
    const text = owner === last ? name : `${owner}/${name}`;
    last = owner;
    return text;
  });
}
function unpack(names) {
  let last = null;
  return names.map((text) => {
    const parts = text.split("/");
    if (parts.length === 2) last = parts[0];
    const key = `github.com/${last}/${parts.at(-1)}`;
    return last && parts.length <= 2 && NAME.test(key) ? key : null;
  });
}

function encodeChoice({ excluded, order }) {
  const names = pack(excluded).join(",");
  const groups = (order || []).map(({ parent, keys }) => {
    if (parent === null) return pack(keys).join(",");
    const [head, ...rest] = pack([parent, ...keys]);
    return NAME.test(parent) && rest.length ? `${head}:${rest.join(",")}` : "";
  }).filter(Boolean).join(";");
  return `${PARAM}=all${names && `-${names}`}${groups && `&${ORDER}=${groups}`}`;
}

/** The choice a query string carries, or null when it has none that can be read. */
export function choiceOf(search) {
  const params = new URLSearchParams(search);
  const hidden = /^all(?:-(.*))?$/.exec(params.get(PARAM) ?? "");
  if (!hidden) return null;
  const order = (params.get(ORDER) || "").split(";").map((group) => {
    const [first, ...rest] = unpack(group.split(/[:,]/));
    return group.includes(":") ? (first && { parent: first, keys: rest }) : { parent: null, keys: [first, ...rest] };
  });
  return normalize({ excluded: unpack((hidden[1] || "").split(",")), order });
}

/** A query string without the choice; the rest stays as it is written. */
export function withoutChoice(search) {
  const rest = search.replace(/^\?/, "").split("&").filter((item) => item && ![PARAM, ORDER].includes(item.split("=")[0]));
  return rest.length ? `?${rest.join("&")}` : "";
}

/** The same path with this choice as the last part of its query. */
export function withChoice(path, prefs) {
  const [, name, search, hash] = /^([^?#]*)(\?[^#]*)?(#.*)?$/.exec(path);
  const rest = withoutChoice(search || "");
  return `${name}${rest ? `${rest}&` : "?"}${encodeChoice(prefs)}${hash || ""}`;
}

// Each page has its own choice. It starts from the address, else from this tab's sessionStorage, else from the last
// choice made in any page (localStorage), and then never follows another page. The shell keeps it in the address.
export function repositoryPreferences() {
  const listeners = new Set();
  let unavailable = false;
  function load(area) {
    try {
      const raw = window[area].getItem(KEY);
      try {
        const value = JSON.parse(raw);
        return value && typeof value === "object" ? normalize(value) : null;
      } catch {
        return null;
      }
    } catch {
      unavailable = true;
      return null;
    }
  }
  function save(areas) {
    unavailable = false;
    for (const area of areas) {
      try {
        window[area].setItem(KEY, JSON.stringify(prefs));
      } catch {
        unavailable = true;
      }
    }
  }
  function start() {
    const linked = choiceOf(location.search);
    const kept = load("sessionStorage");
    // Back and forward reach an address written before the latest change in this tab. The same choice in the tab
    // also has what the address leaves out (the selection before).
    const back = performance.getEntriesByType("navigation")[0]?.type === "back_forward";
    if (linked && !(kept && (back || encodeChoice(kept) === encodeChoice(linked)))) return linked;
    return kept ?? load("localStorage") ?? normalize(null);
  }
  let prefs = start();
  save(["sessionStorage"]);
  const notify = () => listeners.forEach((listener) => listener());
  return {
    get value() { return prefs; },
    get unavailable() { return unavailable; },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    // A person's change is also where the next new page starts; what a page adds by itself is not (`own`).
    update(change, { own = false } = {}) {
      const patch = change(prefs);
      if (patch) {
        prefs = normalize({ ...prefs, ...patch });
        save(own ? ["sessionStorage"] : ["sessionStorage", "localStorage"]);
      }
      notify();
    },
    // The browser shows this page again as it was left: take the choice made in this tab since then.
    resume() {
      prefs = load("sessionStorage") ?? prefs;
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
export function moveSibling(projection, parent, from, to) {
  const live = projection.siblings.get(parent);
  const next = [...live];
  if (from === to || !next.includes(from) || !next.includes(to)) return null;
  const after = next.indexOf(from) < next.indexOf(to);
  next.splice(next.indexOf(from), 1);
  next.splice(next.indexOf(to) + (after ? 1 : 0), 0, from);
  const present = new Set(live);
  let i = 0;
  return projection.order.map(row => row.parent !== parent ? row :
    { parent, keys: row.keys.map(key => present.has(key) ? next[i++] : key) });
}
