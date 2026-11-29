// Select a fold width using measurements supplied by the caller.
export const ARRANGE = Object.freeze({ budget: 24, first: 14, near: 3, maxScale: 2, heightSlack: 0.25 });
const EPSILON = 1e-9;
const GRID_INTERVALS = 9;
const positive = (value) => Number.isFinite(value) && value > 0;

export function scaleOf(size, view, maxScale = ARRANGE.maxScale) {
  if (![size.width, size.height, view.width, view.height].every(positive)) return 0;
  return Math.min(maxScale, view.width / size.width, view.height / size.height);
}

// Whether a new size of the room keeps the chosen width (iss-00690 D-02): the same width and a height within `slack` of
// the height the width was chosen for. A phone's address bar and toolbar change the height by about 6–11%; its keyboard
// (about 35–45%), a rotation (a new width) and a new window size choose again. A height of 0 or less is never kept (F-02).
export function keepsPlan(view, now, slack = ARRANGE.heightSlack) {
  if (!view || !now || now.w !== view.w || !positive(view.h)) return false;
  return Math.abs(now.h - view.h) <= slack * view.h;
}

export function wrapsKey(wraps) {
  return JSON.stringify([...wraps].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)));
}

export function keepCurrent(before, after) {
  return after.scale < before.scale - EPSILON || after.problems > before.problems;
}

function aspectDistance({ width, height }, view) {
  if (![width, height, view.width, view.height].every(positive)) return Infinity;
  return Math.abs(Math.log((width / height) / (view.width / view.height)));
}

function rank(evaluations, view, current) {
  const currentEval = positive(current) ? evaluations.get(integerWidth(current)) : undefined;
  const distance = (W) => positive(current) ? Math.log(Math.max(W, current) / Math.min(W, current)) : 0;
  const byScale = [...evaluations.values()].sort((a, b) => b.scale - a.scale);
  // Anchor each scale tie to its highest score so near-equal scores cannot form a comparison cycle.
  const ranked = [];
  for (let start = 0; start < byScale.length;) {
    let end = start + 1;
    while (end < byScale.length && byScale[start].scale - byScale[end].scale <= EPSILON) end++;
    const group = byScale.slice(start, end);
    group.sort((a, b) =>
      aspectDistance(a, view) - aspectDistance(b, view)
      || Number(b.key === currentEval?.key) - Number(a.key === currentEval?.key)
      || distance(a.W) - distance(b.W)
      || a.W - b.W,
    );
    ranked.push(...group);
    start = end;
  }
  return ranked;
}

const integerWidth = (width) => Math.max(1, Math.round(width));
const between = (a, b) => Math.sqrt(a) * Math.sqrt(b);

function boundaryWidth(ordered, candidate, direction) {
  let inside = ordered.indexOf(candidate);
  let outside = inside + direction;
  while (ordered[outside] && ordered[outside].key === candidate.key) {
    inside = outside;
    outside += direction;
  }
  if (ordered[outside]) return between(ordered[inside].W, ordered[outside].W);
}

export function chooseWidth({ measure, view, current, area, maxScale = ARRANGE.maxScale, budget = ARRANGE.budget }) {
  const evaluations = new Map();
  const evaluate = (width) => {
    if (!(evaluations.size + 1 <= budget) || !positive(width)) return false;
    const W = integerWidth(width);
    if (evaluations.has(W)) return false;
    const { width: w, height, key } = measure(W);
    evaluations.set(W, { W, width: w, height, key, scale: scaleOf({ width: w, height }, view, maxScale) });
    return true;
  };

  evaluate(1);
  evaluate(1000000);
  const lo = Math.max(1, evaluations.get(1)?.width ?? 1);
  const hi = Math.max(lo, evaluations.get(1000000)?.width ?? lo);
  evaluate(current);
  if (positive(area)) {
    const estimate = Math.round(Math.sqrt(area * view.width / view.height));
    evaluate(Math.min(hi, Math.max(lo, estimate)));
  }
  for (let k = 0; k <= GRID_INTERVALS; k++) {
    evaluate(lo * (hi / lo) ** (k / GRID_INTERVALS));
  }

  const byWidth = () => [...evaluations.values()].sort((a, b) => a.W - b.W);
  const ranked = () => rank(evaluations, view, current);
  const first = byWidth();
  const visitedKeys = new Set();
  for (const candidate of ranked()) {
    if (visitedKeys.size === ARRANGE.near) break;
    if (visitedKeys.has(candidate.key)) continue;
    visitedKeys.add(candidate.key);
    const i = first.indexOf(candidate);
    for (const neighbor of [first[i - 1], first[i + 1]]) {
      if (neighbor && neighbor.key !== candidate.key) evaluate(between(candidate.W, neighbor.W));
    }
  }

  for (let side = -1; evaluations.size + 1 <= budget && evaluations.size;) {
    const best = ranked()[0];
    const ordered = byWidth();
    if (evaluate(boundaryWidth(ordered, best, side))) {
      side = -side;
    } else if (!evaluate(boundaryWidth(ordered, best, -side))) {
      break;
    }
  }

  const evals = [...evaluations.values()];
  const best = ranked()[0];
  const { W: width, width: w, height, key, scale } =
    best ?? { W: 1, width: 0, height: 0, key: null, scale: 0 };
  return { width, size: { width: w, height }, key, scale, evals, count: evals.length };
}
