// Orthogonal routing of the dependency lines (iss-00532 D-02), moved from the adopted prototype d2's ROUTER
// (epic-00427/artifacts/20261103t150110z--dashboard-design-d2.html). Pure computation: no DOM, so the same code
// runs in the page and in the node check of the tests.
//
// Input G = { obs: [{x1, y1, x2, y2, p1, p2, key, lane?}], frames: [{x1, y1, x2, y2, cls}], edges: [{a, z}], bounds, nested? }
//   obs    rectangles a line must not cross (boxes, frame headings, folded groups); p1-p2 is where lines may leave or
//          enter on the side. `lane: "v"` marks a rectangle that blocks only vertical runs (a tree's parent line).
//   edges  leave the right side of obs[a] and enter the left side of obs[z].
// Steps (a small form of libavoid's ideas): 1. ports spread on each side, 2. a sparse orthogonal visibility grid of
// the obstacles inflated by M0, 3. A* with the direction in the state and penalties for bends, frame crossings,
// sharing and crossing earlier lines, 4. nudging: overlapping segments of one direction are ordered to cross less
// and spread S apart in their channel; a channel that is too narrow is returned as `widen`, 5. drawing: corners of
// radius R and a cut in the lower line at each crossing.
export const C = { M0: 4, M: 10, S: 8, PORT: 10, R: 7, AH: 7, BEND: 40, FRAME: 30, SHARE: 0.6, CROSS: 12, MINSEG: 2, WIDE: 160 };
const EPS = 0.01;
const uniq = a => { a.sort((p, q) => p - q); const o = []; for (const v of a) if (!o.length || v - o[o.length - 1] > EPS) o.push(v); return o; };
const lb = (arr, v) => { let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] < v - EPS) lo = m + 1; else hi = m; } return lo; };

/* 1. 出入りの位置：出口（右の辺）は 2S の格子の上、入口（左の辺）はそれから S ずらした格子の上に置く。
   どの出口の線分も、どの入口の線分と S 以上離れるので、寄せでは動かない端の線分どうしが重ならない */
const PORT_GRID = 2 * C.S;
function slots(o, offset) {
  const out = [];
  for (let y = Math.ceil((o.p1 - offset) / PORT_GRID) * PORT_GRID + offset; y <= o.p2 + EPS; y += PORT_GRID) out.push(y);
  return out;
}
/* 線の多い入口の辺（iss-00578）：2S の格子に入りきらない入口は、S おきに置く。ただし、出口の格子の高さには、
   左で向かい合う障害物（その高さで、辺のすぐ左にある障害物）がその高さに出口を持つときは置かない（どちらも寄せで
   動かない端の線分なので、重なると解けない）。入口を S おきにすると、線の多い箱が 2S おきの分まで高くならず、
   その行のほかの列に、間の広い横の線の帯ができない */
const sidesOf = G => {
  const sides = new Map();
  const add = (k, it) => { if (!sides.has(k)) sides.set(k, []); sides.get(k).push(it); };
  G.edges.forEach(e => { add(e.a + "R", { e, end: 0 }); add(e.z + "L", { e, end: 1 }); });
  return sides;
};
function facing(G, Z, y) {
  let best = -1;
  G.obs.forEach((o, i) => { if (!o.lane && o !== Z && o.x2 <= Z.x1 + EPS && o.y1 - EPS <= y && y <= o.y2 + EPS && (best < 0 || o.x2 > G.obs[best].x2)) best = i; });
  return best;
}
function entrySlots(G, Z, k, exits) {
  const coarse = slots(Z, C.S);
  if (coarse.length >= k || !G.nested) return coarse;
  const fine = [];
  for (let y = Math.ceil((Z.p1 - EPS) / C.S) * C.S; y <= Z.p2 + EPS; y += C.S) {
    if (Math.round(y / C.S) % 2 !== 0) { fine.push(y); continue; }   // 入口の格子
    const f = facing(G, Z, y);
    if (f < 0 || !(exits.get(f) || []).some(v => Math.abs(v - y) < C.S - 0.5)) fine.push(y);
  }
  return fine.length > coarse.length ? fine : coarse;
}
const mid = o => (o.p1 + o.p2) / 2;
// 1つの辺の線を、向こうの端の高さの順に並べ、枠から中央に近い k 個の続いた枠を選ぶ（足りなければ辺に詰める）
function place(G, o, list, end, free) {
  const oth = it => G.obs[it.end ? it.e.a : it.e.z];
  list.sort((p, q) => mid(oth(p)) - mid(oth(q)) || oth(p).x1 - oth(q).x1);
  const k = list.length;
  if (free.length >= k) {
    let best = 0;
    for (let s = 0; s + k <= free.length; s++) if (Math.abs((free[s] + free[s + k - 1]) / 2 - mid(o)) < Math.abs((free[best] + free[best + k - 1]) / 2 - mid(o))) best = s;
    return free.slice(best, best + k);
  }
  // 枠が足りない（配置が箱を高くするまでの間）：辺に詰めて並べる（検査が数える）
  const sp = k > 1 ? Math.max(0, o.p2 - o.p1) / (k - 1) : 0;
  return list.map((_, i) => (k > 1 ? o.p1 + i * sp : mid(o)));
}
// 出口の高さ（障害物の番号ごと）
function exitPorts(G, sides) {
  const exits = new Map();
  sides.forEach((list, key) => {
    if (!key.endsWith("R")) return;
    const i = parseInt(key, 10);
    exits.set(i, place(G, G.obs[i], list, 0, slots(G.obs[i], 0)));
  });
  return exits;
}
function assignPorts(G) {
  const sides = sidesOf(G), exits = exitPorts(G, sides);
  // 出口を先に置き、入口は、向かいの出口の高さを知って置く
  sides.forEach((list, key) => {
    const i = parseInt(key, 10), o = G.obs[i], end = key.endsWith("L") ? 1 : 0;
    const ys = end ? place(G, o, list, 1, entrySlots(G, o, list.length, exits)) : exits.get(i);
    list.forEach((it, j) => { it.e[end ? "y2" : "y1"] = ys[j]; it.e[end ? "k2" : "k1"] = list.length; });
  });
  // まっすぐ届く線：入口の辺にその線だけなら、入口を出口の高さにそろえて、段差のない1本にする
  // ただし、入口の辺のすぐ左で向かい合う障害物（線の出る箱でない）がその高さに出口を持つときはそろえない（iss-00627 D-05）。
  // どちらも寄せで動かない端の線分なので、同じ高さだと重なったまま解けない
  G.edges.forEach(e => {
    const Z = G.obs[e.z];
    if (!(e.k2 === 1 && e.y1 >= Z.p1 && e.y1 <= Z.p2)) return;
    const f = facing(G, Z, e.y1);
    if (f >= 0 && f !== e.a && (exits.get(f) || []).some(v => Math.abs(v - e.y1) < C.S - 0.5)) return;
    e.y2 = e.y1;
  });
}

/** 1つの辺に k 本の線を出し入れするのに要る、出入りの範囲の長さ（2S の格子） */
export const portSpan = k => (k - 1) * PORT_GRID + PORT_GRID;

/**
 * 出入りの位置が足りない辺ごとに、箱（または枠の見出し）をどれだけ高くすればよいか（px）。キーは障害物の番号。
 * 出口の辺は 2S の格子、入口の辺は entrySlots の枠（線が多ければ S おき）で数える（iss-00578）。
 */
export function portNeed(G) {
  const sides = sidesOf(G), exits = exitPorts(G, sides), need = new Map();
  sides.forEach((list, key) => {
    const i = parseInt(key, 10), o = G.obs[i], k = list.length;
    if (k < 2 || o.lane) return;
    let extra;
    if (key.endsWith("R")) extra = portSpan(k) - (o.p2 - o.p1);
    else {
      const have = entrySlots(G, o, k, exits).length;
      if (have >= k) return;
      const per = Math.max(have, 1) / Math.max(C.S, o.p2 - o.p1);   // 1px あたりの枠の数
      extra = Math.min(portSpan(k) - (o.p2 - o.p1), (k - have) / per);
    }
    if (extra > 0.5) need.set(i, Math.max(need.get(i) || 0, Math.ceil(extra)));
  });
  return need;
}

/* 2. 疎な直交の格子（可視グラフ） */
function buildGrid(G) {
  const B = G.bounds, M0 = C.M0;
  const inf = G.obs.map(o => ({ lane: o.lane, x1: Math.max(B.x1, o.x1 - M0), y1: Math.max(B.y1, o.y1 - M0), x2: Math.min(B.x2, o.x2 + M0), y2: Math.min(B.y2, o.y2 + M0) }));
  const xs = [B.x1, B.x2], ys = [B.y1, B.y2];
  inf.forEach(q => { xs.push(q.x1, q.x2); ys.push(q.y1, q.y2); });
  G.edges.forEach(e => ys.push(e.y1, e.y2));
  const X = uniq(xs), Y = uniq(ys), nx = X.length, ny = Y.length, N = nx * ny;
  const vb = new Uint8Array(N), hb = new Uint8Array(N), vl = new Uint8Array(N), fid = new Int16Array(N);
  const rx = inf.map(q => [lb(X, q.x1), lb(X, q.x2)]);
  for (let j = 0; j < ny; j++) {
    const y = Y[j], ym = j < ny - 1 ? (y + Y[j + 1]) / 2 : NaN, row = j * nx;
    for (let t = 0; t < inf.length; t++) {
      const q = inf[t], a = rx[t][0], b = rx[t][1];
      if (!q.lane && q.y1 + EPS < y && y < q.y2 - EPS) { for (let i = a + 1; i < b; i++) vb[row + i] = 1; for (let i = a; i < b; i++) hb[row + i] = 1; }
      if (q.lane !== "h" && q.y1 < ym && ym < q.y2) for (let i = a + 1; i < b; i++) vl[row + i] = 1;
    }
  }
  // 各点がどの枠の中か（いちばん内側）。枠を出入りする線に罰則を付けるため
  G.frames.map((f, k) => [f, k]).sort((p, q) => (q[0].x2 - q[0].x1) * (q[0].y2 - q[0].y1) - (p[0].x2 - p[0].x1) * (p[0].y2 - p[0].y1)).forEach(([f, k]) => {
    const a = lb(X, f.x1), b = lb(X, f.x2 + 2 * EPS) - 1, c = lb(Y, f.y1), d = lb(Y, f.y2 + 2 * EPS) - 1;
    for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) fid[j * nx + i] = k + 1;
  });
  return { B, X, Y, nx, ny, N, vb, hb, vl, fid, uh: new Uint16Array(N), uv: new Uint16Array(N), ph: new Uint8Array(N), pv: new Uint8Array(N) };
}

/* 3. A*（向きを状態に持ち、曲がりに罰則） */
function heap() {
  let k = [], v = [];
  return {
    get size() { return k.length; },
    // Move each parent/child once, then fill the hole. Keep the left child on ties
    // and never move an equal key past the inserted one: A* ties choose visible paths.
    push(key, val) {
      let i = k.length;
      while (i > 0) {
        const p = (i - 1) >> 1;
        if (k[p] <= key) break;
        k[i] = k[p];
        v[i] = v[p];
        i = p;
      }
      k[i] = key;
      v[i] = val;
    },
    pop() {
      const top = v[0], lk = k.pop(), lv = v.pop();
      if (k.length) {
        let i = 0;
        while (2 * i + 1 < k.length) {
          let child = 2 * i + 1;
          if (child + 1 < k.length && k[child + 1] < k[child]) child++;
          if (k[child] >= lk) break;
          k[i] = k[child];
          v[i] = v[child];
          i = child;
        }
        k[i] = lk;
        v[i] = lv;
      }
      return top;
    }
  };
}
function routeOne(g, G, e) {
  const A = G.obs[e.a], Z = G.obs[e.z], { X, Y, nx, ny } = g;
  const s = lb(Y, e.y1) * nx + lb(X, Math.min(g.B.x2, A.x2 + C.M0));
  const t = lb(Y, e.y2) * nx + lb(X, Math.max(g.B.x1, Z.x1 - C.M0));
  const NS = g.N * 4;
  if (!g.gs) { g.gs = new Float64Array(NS); g.pr = new Int32Array(NS); g.st = new Uint32Array(NS); g.cl = new Uint32Array(NS); g.run = 0; }
  const run = ++g.run, GV = st => (g.st[st] === run ? g.gs[st] : Infinity);
  const tx = X[t % nx], ty = Y[(t / nx) | 0];
  const H = v => Math.abs(X[v % nx] - tx) + Math.abs(Y[(v / nx) | 0] - ty);
  const hp = heap(); const s0 = s * 4;
  g.st[s0] = run; g.gs[s0] = 0; g.pr[s0] = -1; hp.push(H(s), s0);
  let best = -1;
  while (hp.size) {
    const st = hp.pop(); if (g.cl[st] === run) continue; g.cl[st] = run;
    const v = st >> 2, d = st & 3;
    if (v === t) { best = st; break; }
    const i = v % nx, j = (v / nx) | 0, gv = g.gs[st];
    for (let nd = 0; nd < 4; nd++) {
      if (nd === (d ^ 1)) continue;   // 逆戻りはしない（0 東, 1 西, 2 南, 3 北）
      let w, len, li;
      if (nd === 0) { if (i >= nx - 1 || g.hb[v]) continue; w = v + 1; len = X[i + 1] - X[i]; li = v; }
      else if (nd === 1) { if (i === 0 || g.hb[v - 1]) continue; w = v - 1; len = X[i] - X[i - 1]; li = v - 1; }
      else if (nd === 2) { if (j >= ny - 1 || g.vl[v]) continue; w = v + nx; len = Y[j + 1] - Y[j]; li = v; }
      else { if (j === 0 || g.vl[v - nx]) continue; w = v - nx; len = Y[j] - Y[j - 1]; li = v - nx; }
      if (g.vb[w] && w !== t) continue;
      let c = len + (nd !== d ? C.BEND : 0) + (g.fid[v] !== g.fid[w] ? C.FRAME : 0);
      c += C.SHARE * len * (nd < 2 ? g.uh[li] : g.uv[li]);
      if (nd < 2 ? g.pv[w] : g.ph[w]) c += C.CROSS;
      if (w === t) c += nd === 0 ? 0 : nd === 1 ? 1e6 : C.BEND;   // 終点の辺へは東向きに入る
      const ns = w * 4 + nd, ng = gv + c;
      if (ng < GV(ns)) { g.st[ns] = run; g.gs[ns] = ng; g.pr[ns] = st; hp.push(ng + H(w), ns); }
    }
  }
  const P = [{ x: A.x2, y: e.y1 }];
  if (best < 0) {   // 見つからないとき（検査で数える）
    const mx = (A.x2 + Z.x1) / 2; P.push({ x: mx, y: e.y1 }, { x: mx, y: e.y2 }, { x: Z.x1, y: e.y2 });
    return { pts: simplify(P), failed: true };
  }
  const vs = []; for (let st = best; st >= 0; st = g.pr[st]) vs.push(st >> 2);
  vs.reverse();
  for (let q = 0; q < vs.length; q++) {
    const v = vs[q]; P.push({ x: X[v % nx], y: Y[(v / nx) | 0] });
    if (q) { const u = vs[q - 1]; if (Math.abs(u - v) === 1) { g.uh[Math.min(u, v)]++; g.ph[u] = g.ph[v] = 1; } else { g.uv[Math.min(u, v)]++; g.pv[u] = g.pv[v] = 1; } }
  }
  P.push({ x: Z.x1, y: e.y2 });
  return { pts: simplify(P), failed: false };
}
const SNAP = 0.5;
function simplify(P) {
  const a = [];
  for (const p of P) a.push({ x: p.x, y: p.y });
  // 0.5px より小さいずれで続く点は、同じ縦（横）の線にそろえる。端の点（出入りの位置）は動かさない
  for (const c of ["x", "y"]) {
    for (let i = 0; i < a.length - 1;) {
      let j = i;
      while (j + 1 < a.length && Math.abs(a[j + 1][c] - a[i][c]) < SNAP) j++;
      if (j > i) { const ref = j === a.length - 1 ? a[j][c] : a[i][c]; for (let k = i; k <= j; k++) if (k > 0 && k < a.length - 1) a[k][c] = ref; }
      i = j + 1;
    }
  }
  const b = [];
  for (const p of a) { const l = b[b.length - 1]; if (l && Math.abs(l.x - p.x) < EPS && Math.abs(l.y - p.y) < EPS) continue; b.push(p); }
  a.length = 0; a.push(...b);
  // 一直線の中の点を消す。行って戻る折り返しを消すと、その前後がまた一直線になるので、変わらなくなるまで繰り返す
  for (let changed = true; changed;) {
    changed = false;
    for (let k = a.length - 2; k >= 1; k--) {
      const p = a[k - 1], q = a[k], r = a[k + 1];
      if ((Math.abs(p.x - q.x) < EPS && Math.abs(q.x - r.x) < EPS) || (Math.abs(p.y - q.y) < EPS && Math.abs(q.y - r.y) < EPS)) { a.splice(k, 1); changed = true; }
    }
  }
  return a;
}

/* 4. nudging：重なる線分を車線に分ける */
function segs(routes, V) {
  const out = [], oc = V ? "x" : "y", pc = V ? "y" : "x";
  routes.forEach((rt, ri) => {
    const P = rt.pts, n = P.length;
    for (let k = 0; k < n - 1; k++) {
      const p = P[k], q = P[k + 1], isV = Math.abs(p.x - q.x) < EPS;
      if (isV !== V) continue;
      const pos = p[oc], lowP = p[pc] <= q[pc];
      const nP = k > 0 ? Math.sign(P[k - 1][oc] - pos) : 0, nQ = k + 2 < n ? Math.sign(P[k + 2][oc] - pos) : 0;
      out.push({ ri, k, pos, a: Math.min(p[pc], q[pc]), b: Math.max(p[pc], q[pc]), da: lowP ? nP : nQ, db: lowP ? nQ : nP,
        fars: [k > 0 ? P[k - 1][oc] : null, k + 2 < n ? P[k + 2][oc] : null], movable: k > 0 && k < n - 2 });
    }
  });
  return out;
}
function range(sg, G, V) {
  let lo = V ? G.bounds.x1 : G.bounds.y1, hi = V ? G.bounds.x2 : G.bounds.y2, lob = -1, hib = -1;
  G.obs.forEach((o, i) => {
    if ((o.lane === "v" && !V) || (o.lane === "h" && V)) return;   // 一方の向きだけを塞ぐ障害物は、もう一方の線分を縛らない
    const q1 = (V ? o.y1 : o.x1) - C.M0, q2 = (V ? o.y2 : o.x2) + C.M0;
    if (!(q1 < sg.b - EPS && q2 > sg.a + EPS)) return;
    const r1 = (V ? o.x1 : o.y1) - C.M0, r2 = (V ? o.x2 : o.y2) + C.M0;
    if (r2 <= sg.pos + EPS) { if (r2 > lo) { lo = r2; lob = i; } }
    else if (r1 >= sg.pos - EPS) { if (r1 < hi) { hi = r1; hib = i; } }
  });
  for (const f of sg.fars) {
    if (f == null) continue;
    if (f < sg.pos - EPS) { if (f + C.MINSEG > lo) { lo = f + C.MINSEG; lob = -2; } }
    else if (f > sg.pos + EPS) { if (f - C.MINSEG < hi) { hi = f - C.MINSEG; hib = -2; } }
  }
  const pad = C.M - C.M0;
  let dlo0 = lob === -2 ? lo : lo + pad, dhi0 = hib === -2 ? hi : hi - pad;
  // 目指す範囲は、線分を丸ごと含むいちばん内側の枠の中に限る（iss-00578）。枠は障害物ではないので、箱のない高さ
  // （幅）では lo〜hi が枠の外まで広がり、寄せが線を枠の外へ出して戻すことがある。詰めがあふれたときだけ外へ出る
  let home = null;
  for (const f of G.frames || []) {
    const p1 = V ? f.x1 : f.y1, p2 = V ? f.x2 : f.y2, s1 = V ? f.y1 : f.x1, s2 = V ? f.y2 : f.x2;
    if (p1 < sg.pos && sg.pos < p2 && s1 <= sg.a + EPS && sg.b <= s2 + EPS && (!home || (f.x2 - f.x1) * (f.y2 - f.y1) < (home.x2 - home.x1) * (home.y2 - home.y1))) home = f;
  }
  if (home) {
    dlo0 = Math.max(dlo0, Math.min((V ? home.x1 : home.y1) + C.M, sg.pos));
    dhi0 = Math.min(dhi0, Math.max((V ? home.x2 : home.y2) - C.M, sg.pos));
  }
  // 範囲が箱1つ分より広い線分（隣の列や行に箱のない所を通る）は、A* の位置にとどめる（iss-00578）。範囲の端や
  // 範囲の中央は A* の位置から遠く、線が遠回りになる。ほかの線分との間隔を守るときだけ lo〜hi の中で動く
  const wide = !!G.nested && hi - lo > C.WIDE;   // 木では左の狭い所に長い線が並ぶので、寄せて車線を分ける
  const flo0 = dlo0, fhi0 = dhi0;   // 縮める前の目指す範囲（iss-00627 D-04：近い組が残る束は、これで並べ直す）
  if (wide) dlo0 = dhi0 = Math.min(Math.max(sg.pos, dlo0), dhi0);
  return { flo0, fhi0, lo, hi, lob, hib, wide, dlo: lob === -2 ? lo : Math.min(lo + pad, Math.max(lo, sg.pos)), dhi: hib === -2 ? hi : Math.max(hi - pad, Math.min(hi, sg.pos)), dlo0, dhi0 };
}
function crossCount(A, B) {   // A を B の手前（左・上）に置いたときの交差の数
  let c = 0;
  if (A.da > 0 && A.a > B.a + 0.5 && A.a < B.b - 0.5) c++;
  if (A.db > 0 && A.b > B.a + 0.5 && A.b < B.b - 0.5) c++;
  if (B.da < 0 && B.a > A.a + 0.5 && B.a < A.b - 0.5) c++;
  if (B.db < 0 && B.b > A.a + 0.5 && B.b < A.b - 0.5) c++;
  // A の端から奥へ向かう線分と、B の端から手前へ向かう線分が同じ高さ（位置）にあると、A を手前に置けば2つが重なる（直交ではない重なり）
  const fwd = [[A.a, A.da], [A.b, A.db]].filter(([, d]) => d > 0), back = [[B.a, B.da], [B.b, B.db]].filter(([, d]) => d < 0);
  for (const [p] of fwd) for (const [q] of back) if (Math.abs(p - q) < C.S - 0.5) c += 10;
  return c;
}
/* 通り道ごとの不足（iss-00578）：束は、箱の上下の空きを通る範囲の広い線分を介して、別々の列の間の線分をまとめる
   ことがある。束の詰めの超えは、別の通り道の鎖を含むので、広げの量にしない。並びの順に、線分ごとに、自分の通り道
   （動ける範囲 lo〜hi）の中にある手前の線分だけの鎖を数え直し、望む上端を超えた分を、その線分の両側の障害物の間の
   不足とする（-1 は図の端。端も広げられる。-2 は線の自分の曲がりで、広げても足りない） */
function lacking(ord, conf, V, crowded, x, nb, packed = false) {
  const need = new Map(), chain = new Map();
  const ask = (sg, amount) => {
    if (!sg.movable || sg.wide || sg.lob < -1 || sg.hib < -1 || amount <= 0.5) return;   // 広い線分は本来の範囲に余地がある
    const key = `${sg.lob}|${sg.hib}`;
    if (!need.has(key) || need.get(key).amount < amount) need.set(key, { axis: V ? "x" : "y", oa: sg.lob, ob: sg.hib, amount });
  };
  // 寄せの後に、重なる2本が車線の間隔より近く残れば（範囲の端に止められた）、その通り道の不足とする
  ord.forEach(sg => { for (const t of nb.get(sg)) if (t.ri !== sg.ri && Math.min(sg.b, t.b) - Math.max(sg.a, t.a) > 0.5) { const d = Math.abs(x.get(sg) - x.get(t)); if (d < C.S - 0.5) ask(sg, C.S - d); } });
  if (!crowded) return [...need.values()];
  // 空いた位置に詰めた束（packFree）は、置いた位置の超えが、その線分の通り道の不足（手前の鎖は数え直さない）
  if (packed) { ord.forEach(sg => ask(sg, x.get(sg) - sg.dhi0)); return [...need.values()]; }
  ord.forEach((sg, i) => {
    let req = sg.movable ? sg.dlo0 : sg.pos;
    for (let t = 0; t < i; t++) {
      const p = ord[t];
      if (!conf(p, sg)) continue;
      const inside = p.movable
        ? p.lo >= sg.lo - EPS && (p.hi <= sg.hi + EPS || chain.get(p) <= sg.hi + EPS)
        : p.pos >= sg.lo - EPS && p.pos <= sg.hi + EPS;
      if (inside) req = Math.max(req, chain.get(p) + C.S);
    }
    chain.set(sg, req);
    ask(sg, req - sg.dhi0);
  });
  return [...need.values()];
}
// 中央へ寄せる：余りの半分だけ奥へ動かし、奥から順に間隔と上端を守る（ord は位置の順）
// 広い線分は寄せない（A* の位置にとどめる）ので、余りに数えない
function centre(ord, x, conf) {
  let slack = Infinity; ord.forEach(sg => { if (sg.movable && !sg.wide) slack = Math.min(slack, sg.dhi0 - x.get(sg)); });
  const sh = slack > 0 && isFinite(slack) ? slack / 2 : 0;
  for (let i = ord.length - 1; i >= 0; i--) {
    const sg = ord[i]; if (!sg.movable) continue;
    // 目指す範囲からあふれた線分は、重ねずに本来の範囲（lo〜hi）へはみ出す（iss-00578）
    const cap = sg.wide || x.get(sg) > sg.dhi0 + 0.5 ? sg.hi : sg.dhi0;
    let v = x.get(sg) + (sg.wide ? 0 : sh); v = Math.min(v, Math.max(cap, sg.lo));
    for (let t = i + 1; t < ord.length; t++) if (conf(ord[t], sg)) v = Math.min(v, x.get(ord[t]) - C.S);
    v = Math.max(v, sg.lo); v = Math.min(v, sg.hi);
    x.set(sg, v);
  }
}
/* 木の表示の束の詰め直し（iss-00633）。並びの順は重なる組のすべてに前後を決めるので、範囲の少しずつずれる長い
   線分が鎖につながると（木の長い通り道）、同時に重なる本数より多い車線を階段に積む。交差の数で前後の決まる組の順
   だけを守り、ほかの組は離れていればどちらに置いてもよいとして、空いた最初の位置に詰める */
// 2本の前後：A を手前に置くべきなら -1、奥なら 1、決まらなければ 0（動く線分と動かない線分は arrange の cmp と同じ側）
function prefer(A, B) {
  if (A.movable !== B.movable) {
    const m = A.movable ? A : B, f = A.movable ? B : A;
    const before = m.dlo0 + C.S <= f.pos + 0.5, after = f.pos + C.S <= m.dhi0 + 0.5;
    return before === after ? 0 : (before ? -1 : 1) * (A.movable ? 1 : -1);
  }
  if (!A.movable) return 0;
  const ab = crossCount(A, B), ba = crossCount(B, A);
  return ab === ba ? 0 : ab < ba ? -1 : 1;
}
// 前後の決まる組の順に、範囲の始まりの小さいものから、重なる線分のどれとも S − 0.5 以上離れた最初の位置に置く。
// 前後の決まりを守ると目指す範囲からあふれるときは、それを捨てる（交差が1つ増えても、重ならないほうを採る）
function packFree(gr, nb, conf) {
  const m = gr.length, idx = new Map(gr.map((sg, i) => [sg, i])), before = gr.map(() => []), after = gr.map(() => []), indeg = new Array(m).fill(0);
  gr.forEach((sg, i) => nb.get(sg).forEach(t => {
    const j = idx.get(t), p = j > i ? prefer(sg, t) : 0;
    if (p) { const [u, w] = p < 0 ? [i, j] : [j, i]; before[w].push(u); after[u].push(w); indeg[w]++; }
  }));
  const x = new Map(); gr.forEach(sg => { if (!sg.movable) x.set(sg, sg.pos); });
  const used = new Array(m).fill(false), byStart = (i, j) => gr[i].a - gr[j].a || gr[i].pos - gr[j].pos || gr[i].ri - gr[j].ri;
  let over = 0;
  for (let n = 0; n < m; n++) {
    let cand = []; for (let i = 0; i < m; i++) if (!used[i] && indeg[i] === 0) cand.push(i);
    if (!cand.length) for (let i = 0; i < m; i++) if (!used[i]) cand.push(i);   // 閉路が残るとき
    cand.sort(byStart); const i = cand[0], sg = gr[i]; used[i] = true; after[i].forEach(j => indeg[j]--);
    if (!sg.movable) continue;
    let req = sg.dlo0;
    for (const j of before[i]) if (x.has(gr[j])) req = Math.max(req, x.get(gr[j]) + C.S);
    const placed = nb.get(sg).filter(t => x.has(t)).map(t => x.get(t));
    const free = from => [from, ...placed.map(w => w + C.S).filter(w => w > from)].sort((p, q) => p - q).find(v => placed.every(w => Math.abs(w - v) >= C.S - 0.5));
    let v = free(req);
    if (v > sg.dhi0 + 0.5 && req > sg.dlo0) v = Math.min(v, free(sg.dlo0));
    x.set(sg, v);
    over = Math.max(over, v - sg.dhi0);
  }
  const ord = gr.slice().sort((p, q) => x.get(p) - x.get(q) || p.ri - q.ri);
  centre(ord, x, conf);
  return { ord, x, over, nb, packed: true };
}
function nudgePass(G, routes, V, widen) {
  const L = segs(routes, V), oc = V ? "x" : "y";
  L.forEach(sg => Object.assign(sg, sg.movable ? range(sg, G, V) : { lo: sg.pos, hi: sg.pos, dlo: sg.pos, dhi: sg.pos, dlo0: sg.pos, dhi0: sg.pos, lob: -2, hib: -2 }));
  // 端どうしが近く、片方の端が奥へ、もう片方の端が手前へ曲がる2本も、並べ方で重なりが決まるので同じ束に入れる
  const ends = sg => [[sg.a, sg.da], [sg.b, sg.db]];
  const near = (p, q) => ends(p).some(([u, du]) => du !== 0 && ends(q).some(([w, dw]) => dw === -du && Math.abs(u - w) < C.S - 0.5));
  const conf = (p, q) => p.ri !== q.ri && (Math.min(p.b, q.b) - Math.max(p.a, q.a) > -1 || near(p, q)) && p.lo < q.hi + C.S && q.lo < p.hi + C.S;
  const par = L.map((_, i) => i), find = i => (par[i] === i ? i : (par[i] = find(par[i])));
  for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) if (conf(L[i], L[j])) par[find(i)] = find(j);
  const groups = new Map(); L.forEach((sg, i) => { const r = find(i); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(sg); });
  // 並べた結果で、重なる2本（別の線、どちらかが動く）の位置の差が S − 0.5 より小さい組の数（iss-00627）
  const closePairs = r => {
    let n = 0;
    r.ord.forEach(sg => r.nb.get(sg).forEach(t => {
      if (t.ri === sg.ri || !(sg.movable || t.movable) || r.x.get(sg) > r.x.get(t) || (r.x.get(sg) === r.x.get(t) && r.ord.indexOf(sg) > r.ord.indexOf(t))) return;
      if (Math.min(sg.b, t.b) - Math.max(sg.a, t.a) > 0.5 && Math.abs(r.x.get(sg) - r.x.get(t)) < C.S - 0.5) n++;
    }));
    return n;
  };
  groups.forEach(gr => {
    if (!gr.some(sg => sg.movable)) return;
    // 並べて詰め、中央へ寄せる（今の並べ方）。{ord, x, over, nb} を返す
    const arrange = () => {
      const cmp = (A, B) => {
        // 動かない線分との前後は、動く線分が入れる側（片方だけなら）にする（iss-00578）
        if (A.movable !== B.movable) {
          const m = A.movable ? A : B, f = A.movable ? B : A;
          const before = m.dlo0 + C.S <= f.pos + 0.5, after = f.pos + C.S <= m.dhi0 + 0.5;
          if (before !== after) return (before ? -1 : 1) * (A.movable ? 1 : -1);
        }
        if (!A.movable || !B.movable) return A.pos - B.pos || A.ri - B.ri;
        const ab = crossCount(A, B), ba = crossCount(B, A);
        return ab !== ba ? ab - ba : (A.pos - B.pos || A.ri - B.ri);
      };
      // 並びの順：重なる組ごとに「交差の少ないほうの前後」を決め、その前後関係で並べる（閉路は位置の小さいものから切る）
      const m = gr.length, after = gr.map(() => []), indeg = new Array(m).fill(0), nb = new Map(gr.map(sg => [sg, []]));
      for (let i = 0; i < m; i++) for (let j = i + 1; j < m; j++) {
        if (!conf(gr[i], gr[j])) continue;
        nb.get(gr[i]).push(gr[j]); nb.get(gr[j]).push(gr[i]);
        if (cmp(gr[i], gr[j]) <= 0) { after[i].push(j); indeg[j]++; } else { after[j].push(i); indeg[i]++; }
      }
      const ord = [], used = new Array(m).fill(false), byPos = (i, j) => gr[i].pos - gr[j].pos || gr[i].ri - gr[j].ri;
      while (ord.length < m) {
        let cand = []; for (let i = 0; i < m; i++) if (!used[i] && indeg[i] === 0) cand.push(i);
        if (!cand.length) for (let i = 0; i < m; i++) if (!used[i]) cand.push(i);
        cand.sort(byPos); const i = cand[0]; used[i] = true; ord.push(gr[i]);
        after[i].forEach(j => indeg[j]--);
      }
      // 詰める：手前から、望む範囲の下端と、手前の重なる線分 + S のうち大きいほう
      // 並びの順は通り道の範囲を見ないので、範囲の広い線分が、別の通り道の鎖に押されたまま、狭い線分や動かない線分の
      // 手前に並ぶことがある（iss-00578）。押されて自分の上端（動かない線分は自分の位置）を超える線分があれば、それを
      // 押している鎖を手前へたどり、それより奥へ逃げられる線分（範囲がそれより奥まであり、それの奥に入る余地がある）を、
      // それのすぐ奥へ回して詰め直す（12回まで。押されの合計が減らなければ、その前の並びに戻してやめる）
      let x = new Map(), over = 0, prev = null;
      const by = new Map(), at = new Map();
      for (let tries = 0; ; tries++) {
        over = 0; let move = null, total = 0;
        ord.forEach((sg, i) => at.set(sg, i));
        ord.forEach((sg, i) => {
          let req = sg.dlo0, push = null;
          for (const t of nb.get(sg)) if (at.get(t) < i && x.get(t) + C.S > req) { req = x.get(t) + C.S; push = t; }
          by.set(sg, push);
          const cap = sg.movable ? (sg.wide ? sg.hi : sg.dhi0) : sg.pos, top = sg.movable ? sg.hi : sg.pos;
          over = Math.max(over, req - cap);
          if (req > cap + 0.5) total += req - cap;
          x.set(sg, sg.movable ? req : sg.pos);
          if (move || tries >= 12 || req <= cap + 0.5) return;
          const base = sg.movable ? sg.dlo0 : sg.pos;
          for (let p = push; p && !move; p = by.get(p)) if (p.movable && p.hi > top + EPS && base + C.S <= p.dhi0 + 0.5) move = { sg, p };
        });
        if (prev && total >= prev.total - 0.5) { ord.splice(0, ord.length, ...prev.ord); x = prev.x; over = prev.over; break; }
        if (!move) break;
        prev = { ord: ord.slice(), x: new Map(x), over, total };
        const rest = ord.filter(t => t !== move.p), k = rest.indexOf(move.sg) + 1;
        ord.splice(0, ord.length, ...rest.slice(0, k), move.p, ...rest.slice(k));
      }
      centre(ord, x, conf);
      return { ord, x, over, nb };
    };
    let res = arrange(), close = closePairs(res);
    // iss-00627 D-04：近い組（重なる2本が S − 0.5 より近い）が残る束だけを並べ直す。
    // (a) 広い線分を A* の位置に留めた並べ方が近い組を残すなら、広い線分も目指す範囲の全体で並べ直す
    if (close && gr.some(sg => sg.wide)) {
      gr.forEach(sg => { if (sg.wide) { sg.wide = false; sg.dlo0 = sg.flo0; sg.dhi0 = sg.fhi0; } });
      res = arrange(); close = closePairs(res);
    }
    // (b) それでも残るなら、動く線分を、並びの順に、手前の動く線分 + S と、動かない線分から S 以上離れた位置へ飛ばす。
    // 入口の辺に S おきに並ぶ動かない線分（櫛）の間に挟まった線分を、櫛の外へ出す。範囲の内に収まり、近い組が減るときだけ採る
    if (close) {
      const x = new Map(); let over = 0;
      res.ord.forEach(sg => { if (!sg.movable) x.set(sg, sg.pos); });
      for (const sg of res.ord) {
        if (!sg.movable) continue;
        let req = sg.dlo0;
        for (let moved = true; moved;) {
          moved = false;
          for (const t of res.nb.get(sg)) {
            if (!x.has(t)) continue;
            const xt = x.get(t);
            if (t.movable ? xt + C.S > req : Math.abs(xt - req) < C.S - 0.5) { req = xt + C.S; moved = true; }
          }
        }
        over = Math.max(over, req - sg.dhi0);
        x.set(sg, req);
      }
      const alt = { ord: res.ord.slice().sort((p, q) => x.get(p) - x.get(q)), x, over, nb: res.nb };
      const fits = alt.ord.every(sg => !sg.movable || x.get(sg) <= sg.hi + EPS), c2 = closePairs(alt);
      if (fits && c2 < close) { res = alt; close = c2; }
    }
    // (c) 木の表示で詰めが目指す範囲からあふれる束は、空いた位置に詰め直す（iss-00633 D-01）。あふれが小さく、
    // 近い組が増えないときだけ採る。入れ子の束は短い通り道で今の並べ方で解けているので、使わない
    if (!G.nested && res.over > 0.5) {
      const alt = packFree(gr, res.nb, conf);
      if (alt.over < res.over - 0.5 && closePairs(alt) <= close) { res = alt; close = closePairs(alt); }
    }
    const { ord, x, over, nb } = res;
    ord.forEach(sg => { if (!sg.movable) return; const P = routes[sg.ri].pts, v = x.get(sg); P[sg.k][oc] = v; P[sg.k + 1][oc] = v; });
    widen.push(...lacking(ord, conf, V, over > 0.5, x, nb, res.packed));
  });
}
export function route(G) {
  return routeOnce(G);
}

function routeOnce(G) {
  assignPorts(G);
  const g = buildGrid(G);
  const order = G.edges.map((e, i) => i).sort((i, j) => {
    const d = k => { const e = G.edges[k]; return Math.abs(G.obs[e.z].x1 - G.obs[e.a].x2) + Math.abs(e.y2 - e.y1); };
    return d(i) - d(j);
  });
  const routes = new Array(G.edges.length);
  order.forEach(i => { routes[i] = Object.assign(routeOne(g, G, G.edges[i]), { ei: i }); });
  let widen = [];
  // Four passes (the prototype had three): with every stage on one row (iss-00556), a long line can keep a 2px jog
  // of its own after three passes, which pins its run next to another line's.
  for (let round = 0; round < 4; round++) {
    widen = [];
    nudgePass(G, routes, true, widen); routes.forEach(rt => (rt.pts = simplify(rt.pts)));
    nudgePass(G, routes, false, widen); routes.forEach(rt => (rt.pts = simplify(rt.pts)));
  }
  return { routes, widen, grid: { nx: g.nx, ny: g.ny } };
}

/* 5. 描画：角を丸め、交差では下の線を背景色で切る */
const f1 = v => Math.round(v * 10) / 10;
function pathD(P) {
  const n = P.length, len = k => Math.abs(P[k + 1].x - P[k].x) + Math.abs(P[k + 1].y - P[k].y);
  const room = k => (k === 0 ? len(k) : k === n - 2 ? len(k) - C.AH - 1 : len(k) / 2);
  let d = `M${f1(P[0].x)} ${f1(P[0].y)}`;
  for (let k = 1; k < n - 1; k++) {
    const a = P[k - 1], b = P[k], c = P[k + 1];
    const r = Math.max(0, Math.min(C.R, room(k - 1), room(k)));
    const ux = Math.sign(b.x - a.x), uy = Math.sign(b.y - a.y), vx = Math.sign(c.x - b.x), vy = Math.sign(c.y - b.y);
    d += ` L${f1(b.x - ux * r)} ${f1(b.y - uy * r)}` + (r > 0 ? ` A${f1(r)} ${f1(r)} 0 0 ${ux * vy - uy * vx > 0 ? 1 : 0} ${f1(b.x + vx * r)} ${f1(b.y + vy * r)}` : "");
  }
  const z = P[n - 1]; d += ` L${f1(z.x - C.AH + 1)} ${f1(z.y)}`;
  return d;
}
const WID = c => (/is-p1/.test(c) ? 3 : /is-p2/.test(c) ? 2 : /is-done/.test(c) ? 1.2 : 1.6);
const RANK = c => (/is-p1/.test(c) ? 3 : /is-p2/.test(c) ? 2 : /is-off/.test(c) ? 0 : 1);
export function edgePaths(P) {
  const z = P[P.length - 1];
  return `<path class="ln" d="${pathD(P)}"/><path class="ah" d="M${f1(z.x)} ${f1(z.y)} l${-C.AH} ${-C.AH / 2 - .5} v${C.AH + 1}z"/>`;
}

export function svg(G, routes, classes) {
  const ord = routes.map((rt, i) => i).sort((i, j) => RANK(classes[i]) - RANK(classes[j]));
  let lines = "", cuts = "", tops = "";
  ord.forEach(i => {
    lines += `<g class="e ${classes[i]}">${edgePaths(routes[i].pts)}</g>`;
  });
  // 交差：強調の強いほう、同じなら水平の線を上にする
  const segL = [];
  routes.forEach((rt, i) => { const P = rt.pts; for (let k = 0; k < P.length - 1; k++) { const p = P[k], q = P[k + 1]; segL.push({ i, V: Math.abs(p.x - q.x) < EPS, x1: Math.min(p.x, q.x), x2: Math.max(p.x, q.x), y1: Math.min(p.y, q.y), y2: Math.max(p.y, q.y) }); } });
  const bg = (x, y) => { let best = null; G.frames.forEach(f => { if (x > f.x1 && x < f.x2 && y > f.y1 && y < f.y2 && (!best || (f.x2 - f.x1) * (f.y2 - f.y1) < (best.x2 - best.x1) * (best.y2 - best.y1))) best = f; }); return best ? best.cls : "view"; };
  segL.forEach(h => { if (h.V) return; segL.forEach(v => {
    if (!v.V || v.i === h.i) return;
    const cx = v.x1, cy = h.y1;
    if (!(cx > h.x1 + C.R && cx < h.x2 - C.R && cy > v.y1 + C.R && cy < v.y2 - C.R)) return;
    const hUp = RANK(classes[h.i]) > RANK(classes[v.i]) || (RANK(classes[h.i]) === RANK(classes[v.i]));
    const up = hUp ? h : v, lo = hUp ? v : h, wu = WID(classes[up.i]), wl = WID(classes[lo.i]), gap = 2.5;
    const along = wu / 2 + gap, across = wl / 2 + 1;
    cuts += lo.V ? `<rect class="cut is-${bg(cx, cy)}" x="${f1(cx - across)}" y="${f1(cy - along)}" width="${f1(across * 2)}" height="${f1(along * 2)}"/>`
                 : `<rect class="cut is-${bg(cx, cy)}" x="${f1(cx - along)}" y="${f1(cy - across)}" width="${f1(along * 2)}" height="${f1(across * 2)}"/>`;
    const L2 = along + 1;
    tops += `<g class="e ${classes[up.i]}"><path class="ln" d="${up.V ? `M${f1(cx)} ${f1(cy - L2)}V${f1(cy + L2)}` : `M${f1(cx - L2)} ${f1(cy)}H${f1(cx + L2)}`}" style="stroke-dasharray:none"/></g>`;
  }); });
  return `<g class="lines">${lines}</g><g class="cuts">${cuts}</g><g class="tops">${tops}</g>`;
}

// The lite view groups the same paths by class and skips the crossing overlays.
export function svgMerged(_G, routes, classes) {
  const order = routes.map((_, i) => i).sort((i, j) => RANK(classes[i]) - RANK(classes[j]));
  const groups = new Map();
  for (const i of order) {
    const cls = classes[i];
    if (!groups.has(cls)) groups.set(cls, { lines: [], arrows: [] });
    const { lines, arrows } = groups.get(cls);
    const points = routes[i].pts;
    const z = points[points.length - 1];
    lines.push(pathD(points));
    arrows.push(`M${f1(z.x)} ${f1(z.y)} l${-C.AH} ${-C.AH / 2 - .5} v${C.AH + 1}z`);
  }
  let content = "";
  for (const [cls, { lines, arrows }] of groups) {
    content += `<g class="e ${cls}"><path class="ln" d="${lines.join(" ")}"/><path class="ah" d="${arrows.join(" ")}"/></g>`;
  }
  return `<g class="lines">${content}</g>`;
}

/* 機械の検査：(1) 始点・終点以外の箱の矩形（余白 margin）と交わる線分、(2) 自分の始点・終点の箱の内側に入る線分、
   (3) 別の線の、同じ向きで間隔 lane 未満かつ範囲が重なる線分の組、(4) 斜めの線分、(5) 近すぎる出入り、
   (6) 枠の外を通る線（o.frames を渡したとき） */
export function audit(routes, obs, o = {}) {
  const m = o.margin == null ? 3 : o.margin, lane = o.lane == null ? C.S : o.lane;
  const all = []; let diagonal = 0;
  routes.forEach((rt, ri) => { const P = rt.pts; for (let k = 0; k < P.length - 1; k++) {
    const p = P[k], q = P[k + 1], V = Math.abs(p.x - q.x) < EPS, Hh = Math.abs(p.y - q.y) < EPS;
    if (!V && !Hh) diagonal++;
    all.push({ ri, k, V, x1: Math.min(p.x, q.x), x2: Math.max(p.x, q.x), y1: Math.min(p.y, q.y), y2: Math.max(p.y, q.y) });
  } });
  let boxHits = 0, ownHits = 0, overlaps = 0; const list = [];
  let trunkOverlaps = 0;
  all.forEach(s => obs.forEach(b => {
    if (b.lane) {   // 一方の向きだけを塞ぐ障害物（木の親子の線）：それに沿う同じ向きの線分だけを数える
      const along = b.lane === "v"
        ? s.V && s.x1 > b.x1 - m && s.x1 < b.x2 + m && Math.min(s.y2, b.y2) - Math.max(s.y1, b.y1) > 0.5
        : !s.V && s.y1 > b.y1 - m && s.y1 < b.y2 + m && Math.min(s.x2, b.x2) - Math.max(s.x1, b.x1) > 0.5;
      if (along) { trunkOverlaps++; if (list.length < 20) list.push(`trunk r${s.ri}#${s.k} ${b.key}`); }
      return;
    }
    const own = b.key === routes[s.ri].ka || b.key === routes[s.ri].kz, mm = own ? -0.5 : m;
    if (s.x2 > b.x1 - mm && s.x1 < b.x2 + mm && s.y2 > b.y1 - mm && s.y1 < b.y2 + mm) { if (own) ownHits++; else boxHits++; if (list.length < 20) list.push(`${own ? "own" : "box"} r${s.ri}#${s.k} ${b.key}`); }
  }));
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) {
    const s = all[i], t = all[j]; if (s.ri === t.ri || s.V !== t.V) continue;
    const dist = s.V ? Math.abs(s.x1 - t.x1) : Math.abs(s.y1 - t.y1);
    const ov = s.V ? Math.min(s.y2, t.y2) - Math.max(s.y1, t.y1) : Math.min(s.x2, t.x2) - Math.max(s.x1, t.x1);
    if (dist < lane - 0.5 && ov > 0.5) { overlaps++; if (list.length < 40) list.push(`lane r${s.ri}#${s.k}~r${t.ri}#${t.k} d=${dist.toFixed(1)} ov=${ov.toFixed(1)}`); }
  }
  // (5) 同じ箱の同じ辺で、出入りの位置が間隔 lane 未満の組
  let portShare = 0; const ends = [];
  routes.forEach(rt => { const P = rt.pts; ends.push([rt.ka + "R", P[0].y], [rt.kz + "L", P[P.length - 1].y]); });
  for (let i = 0; i < ends.length; i++) for (let j = i + 1; j < ends.length; j++) if (ends[i][0] === ends[j][0] && Math.abs(ends[i][1] - ends[j][1]) < lane - 0.5) portShare++;
  // (6) 両端が同じ枠の中にある線が、その枠（両端を含むいちばん内側の枠）の外へ、余白 C.M と2車線より遠く出る
  // （iss-00578。o.frames があるとき）。枠の下の余白に車線が入りきらず、枠の線のすぐ外を通るものは数えない
  let frameExits = 0;
  if (o.frames) routes.forEach((rt, ri) => {
    const P = rt.pts, s = P[0], t = P[P.length - 1];
    const has = (f, p, m) => p.x >= f.x1 - m && p.x <= f.x2 + m && p.y >= f.y1 - m && p.y <= f.y2 + m;
    let home = null;
    for (const f of o.frames) if (has(f, s, 0.5) && has(f, t, 0.5) && (!home || (f.x2 - f.x1) * (f.y2 - f.y1) < (home.x2 - home.x1) * (home.y2 - home.y1))) home = f;
    if (home && P.some(p => !has(home, p, C.M + 2 * C.S))) { frameExits++; if (list.length < 40) list.push(`frame r${ri} ${home.id ?? ""}`); }
  });
  return { segments: all.length, boxHits, ownHits, overlaps, diagonal, portShare, trunkOverlaps, frameExits, failed: routes.filter(r => r.failed).length, list };
}
