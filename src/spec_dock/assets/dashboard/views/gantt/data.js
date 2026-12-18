const positive = n => Number.isSafeInteger(n) && n > 0;
const string = s => typeof s === "string";
const bool = b => typeof b === "boolean";
const list = (a, check) => Array.isArray(a) && a.every(check);
const stage = s => s === null || positive(s);
const schema = "specdock.dashboard/v1";
export const boundaries = {
  same_epic: "同じ Epic", other_epic: "別 Epic", other_initiative: "別 Initiative",
  unknown: "所属不明", external: "通常 Issue", missing: "欠落",
};
export function available(ctx) {
  const d = ctx.data;
  return d?.schema === schema && d.repository === ctx.repository && d.snapshot?.status === "ok"
    && string(d.revision) && Array.isArray(d.scopes);
}

function requireValid(ok) {
  if (!ok) throw Error("工程表の形式または対象が一致しません");
}

export function accept(doc, data, range) {
  requireValid(doc?.schema === schema && doc.repository === data.repository && string(doc.revision)
    && doc.snapshot?.status === "ok" && string(doc.snapshot.fetched_at) && bool(doc.snapshot.stale)
    && list(doc.notices, n => string(n?.code)) && doc.gantt?.range === range);
  if (doc.revision !== data.revision) throw Error("構造の図と同期待ちです");
  const { nodes, edges, focus } = doc.gantt;
  requireValid(Array.isArray(nodes) && Array.isArray(edges) && Array.isArray(focus));
  requireValid(available({data,repository:doc.repository}) && data.snapshot.fetched_at === doc.snapshot.fetched_at);
  const byId = new Map();
  const numbers = new Set();
  for (const s of data.scopes) {
    requireValid(string(s?.id) && !byId.has(s.id) && positive(s.number) && !numbers.has(s.number)
      && ["initiative","epic","issue"].includes(s.kind) && ["ready","doing","blocked","unknown","done"].includes(s.state)
      && /^(init|epic|iss)-[0-9]+$/.test(s.id));
    byId.set(s.id,s);
    numbers.add(s.number);
  }
  // The summary includes direct children outside the current range.
  const direct = new Map();
  for (const child of byId.values()) {
    // A hidden Epic has no summary. Check references only, never infer parentage.
    requireValid(list(child.children, id => byId.has(id)));
    const parent = byId.get(child.parent_id);
    if (parent && parent.kind === ({issue:"epic", epic:"initiative"})[child.kind])
      direct.set(parent.id, (direct.get(parent.id) ?? 0) + 1);
  }
  const byNumber = new Map();
  const scopes = new Set();
  for (const n of nodes) {
    requireValid(positive(n?.number) && !byNumber.has(n.number) && string(n.title) && stage(n.stage)
      && n.stage <= nodes.length && string(n.lifecycle) && list(n.diagnostics, d => string(d?.code) && positive(d.cause)));
    byNumber.set(n.number, n);
    if (n.id === null) {
      requireValid(["external", "missing"].includes(n.kind) && n.parent === null && n.stage === null
        && !Object.hasOwn(n, "state") && !Object.hasOwn(n, "summary"));
      continue;
    }
    const s = byId.get(n.id), r = n.readiness, m = n.summary;
    requireValid(string(n.id) && /^(init|epic|iss)-[0-9]+$/.test(n.id) && s?.number === n.number && s.kind === n.kind && ["initiative","epic","issue"].includes(n.kind)
      && n.state === s.state && string(n.reason?.text)
      && string(n.reason.code) && list(n.reason.numbers, positive) && bool(n.keep_visible) && list(n.cleanupCodes, string)
      && r?.number === n.number && r.scope_id === n.id && string(r.state) && bool(r.ready) && bool(r.in_progress)
      && list(r.blockers, b => positive(b?.number) && string(b.role)) && list(r.unknown, u => string(u?.code) && string(u.message)));
    if (n.kind === "issue") requireValid(!m);
    else requireValid(bool(m?.empty) && bool(m.closing) && stage(m.minStage) && stage(m.maxStage)
      && Number.isSafeInteger(m.unplaced) && ["open","completed","not-planned","unknown"].every(k =>
        Number.isSafeInteger(m.counts?.[k]) && m.counts[k] >= 0));
    if (m) requireValid((direct.get(n.id) ?? 0) ===
      m.counts.open + m.counts.completed + m.counts["not-planned"] + m.counts.unknown);
    scopes.add(n.number);
  }
  for (const n of nodes) if (n.parent !== null) {
    const parent = byNumber.get(n.parent);
    requireValid(parent && parent.kind === ({issue:"epic", epic:"initiative"})[n.kind]
      && byId.get(n.id).parent_id === parent.id);
  }
  for (const e of edges) requireValid(byNumber.has(e?.from) && scopes.has(e.to) && byNumber.has(e.declaredBy)
    && bool(e.inherited) && string(e.boundary) && Object.hasOwn(boundaries, e.boundary));
  for (const f of focus) requireValid(scopes.delete(f?.number) && [f.direct, f.indirect, f.childrenOfPrerequisites]
    .every(a => list(a, v => byNumber.has(v)) && new Set(a).size === a.length));
  requireValid(!scopes.size);
  return { ...doc.gantt, byNumber, byId, snapshot: doc.snapshot, notices: doc.notices };
}
