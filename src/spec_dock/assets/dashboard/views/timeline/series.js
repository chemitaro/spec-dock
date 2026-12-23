// The time axis' data (iss-00532 D-06). Pure functions over the structure API's `timeline`: no DOM.
// The model (#528 `weekly_totals`, `recent_events`) counts; these only combine the kinds and group by day.

/**
 * Cumulative created and closed counts per week for the chosen kinds. `weeksByKind[kind]` is the model's list of
 * {week_start, created, closed} for one kind; before a kind's first week it counts 0, after its last week its last
 * value. Returns [{week_start, created, closed}] over the union of the weeks.
 */
export function mergeWeeks(weeksByKind, kinds) {
  const lists = kinds.map((kind) => weeksByKind?.[kind] || []).filter((list) => list.length);
  const weeks = [...new Set(lists.flatMap((list) => list.map((w) => w.week_start)))].sort();
  const at = lists.map(() => -1);
  return weeks.map((week) => {
    let created = 0;
    let closed = 0;
    lists.forEach((list, k) => {
      while (at[k] + 1 < list.length && list[at[k] + 1].week_start <= week) at[k]++;
      if (at[k] >= 0) {
        created += list[at[k]].created;
        closed += list[at[k]].closed;
      }
    });
    return { week_start: week, created, closed };
  });
}

/** The same over several structures: every repository's kinds are added up. */
export function mergeRepositories(structures, kinds) {
  const lists = {};
  structures.forEach((data, i) => kinds.forEach((kind) => (lists[`${i} ${kind}`] = data?.timeline?.weeks_by_kind?.[kind])));
  return mergeWeeks(lists, Object.keys(lists));
}

/** The day (YYYY-MM-DD) of an ISO time in a time zone (the browser's when omitted). */
export function dayOf(iso, timeZone) {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date(iso));
  const get = (type) => parts.find((p) => p.type === type).value;
  return `${get("year")}-${get("month")}-${get("day")}`;
}

/**
 * The recent events of the repositories (`[{name, data}]`) in one order, newest first, at most `limit`, grouped by day,
 * each with its repository's name and its Scope ({id, title, kind, path}, or null when it is not in the structure).
 */
export function groupEvents(rows, { timeZone, limit = 200 } = {}) {
  const all = rows.flatMap(({ name, data }) => {
    const byId = new Map((data?.scopes || []).map((s) => [s.id, s]));
    return (data?.timeline?.events || []).map((event) => ({ event, name, byId }));
  });
  all.sort((a, b) => Date.parse(b.event.at) - Date.parse(a.event.at));
  const groups = [];
  for (const { event, name, byId } of all.slice(0, limit)) {
    const day = dayOf(event.at, timeZone);
    let group = groups[groups.length - 1];
    if (!group || group.day !== day) {
      group = { day, items: [] };
      groups.push(group);
    }
    const scope = byId.get(event.scope_id);
    group.items.push({ ...event, repository: name, scope: scope ? { id: scope.id, title: scope.title, kind: scope.kind, path: scope.path } : null });
  }
  return groups;
}
