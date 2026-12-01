import { ARRANGE, chooseWidth, scaleOf } from "../graph/arrange.js";
import { REPO, bodyWidth, compose, frameBox, pack, worldBox } from "./compose.js";

const ARRANGE_BEAM = Object.freeze({ graph: 8, frame: 8, states: 256 });
const SCALE_EPSILON = 1e-9;
const choose = (measure, current, view) => chooseWidth({
  measure, view, current, area: 0, maxScale: ARRANGE.maxScale, budget: ARRANGE.budget,
});

function selectGraphs(graphs, view) {
  return new Map(Object.keys(graphs).sort().map((key) => {
    const { measure, current } = graphs[key];
    return [key, choose(measure, current, view)];
  }));
}

/**
 * Select each graph's fold width, then each shelf's wrapping width, from the leaves outwards.
 * Each visible graph supplies its current fold width and a measure(width) returning {width, height, key}.
 * The previous plan supplies the current shelf widths, if available.
 */
export function planArrangeBase({ repos, sizes, options, graphs, view, prev }, selectedGraphs = selectGraphs(graphs, view)) {
  const sizes2 = new Map(sizes instanceof Map ? sizes : Object.entries(sizes));
  const counts = { layouts: 0, composes: 0 };
  const graph = {};
  const wraps = {};
  for (const [key, selected] of selectedGraphs) {
    graph[key] = selected.width;
    wraps[key] = selected.key;
    sizes2.set(key, { ...sizes2.get(key), w: selected.size.width, h: selected.size.height });
    counts.layouts += selected.count;
  }

  const composeAt = (plan) => {
    counts.composes++;
    return compose(repos, sizes2, { ...options, plan });
  };
  const limits = {};
  const base = composeAt({ limits });
  // A parent's search uses the widths already selected for all of its descendants.
  for (const key of [...base.order].reverse()) {
    if (!(base.rows[key]?.ids.length >= 2)) continue;
    const measure = (width) => {
      const candidate = composeAt({ limits: { ...limits, [key]: width } });
      const frame = candidate.frames.get(key);
      return {
        width: frame.x2 - frame.x1,
        height: frame.y2 - frame.y1,
        key: JSON.stringify(candidate.rows[key]?.starts ?? []),
      };
    };
    const current = prev?.limits?.[key] ?? bodyWidth(options.width, base.frames.get(key).depth);
    limits[key] = choose(measure, current, view).width;
  }

  let outer = options.width - 2 * REPO.margin;
  if (base.rows[""]?.ids.length >= 2) {
    const measure = (width) => {
      const candidate = composeAt({ outer: width, limits });
      return { width: candidate.width, height: candidate.height, key: JSON.stringify(candidate.rows[""].starts) };
    };
    outer = choose(measure, prev?.outer ?? outer, view).width;
  }

  const final = composeAt({ outer, limits });
  return {
    outer,
    graph,
    limits,
    breaks: final.rows,
    predicted: { width: final.width, height: final.height, scale: scaleOf(final, view) },
    wraps,
    counts,
  };
}

const byWidth = (a, b) => a.w - b.w || a.h - b.h;

function pareto(candidates) {
  let lowest = Infinity;
  return [...candidates].sort(byWidth).filter(({ h }) => {
    if (h >= lowest) return false;
    lowest = h;
    return true;
  });
}

function evenlySpaced(values, count) {
  if (values.length <= count) return values;
  if (count === 1) return [values[Math.floor(values.length / 2)]];
  return Array.from({ length: count }, (_, i) => values[Math.round(i * (values.length - 1) / (count - 1))]);
}

function graphCandidates({ evals, key }, current) {
  const byFold = new Map();
  const currentWidth = Math.max(1, Math.round(current));
  let currentFold;
  for (const { W, width: w, height: h, key: fold } of evals) {
    if (W === currentWidth) currentFold = fold;
    if (!byFold.has(fold) || W < byFold.get(fold).W) byFold.set(fold, { W, w, h, fold });
  }
  const distinct = [...byFold.values()].sort(byWidth);
  const required = new Set([distinct[0], distinct.at(-1), byFold.get(key), byFold.get(currentFold)].filter(Boolean));
  const others = pareto(distinct).filter((candidate) => !required.has(candidate));
  return [...required, ...evenlySpaced(others, ARRANGE_BEAM.graph - required.size)].sort(byWidth);
}

function frameCandidates(candidates) {
  const front = pareto(candidates);
  const count = ARRANGE_BEAM.frame;
  if (front.length <= count) return front;
  const aspects = front.map(({ w, h }) => Math.log(w / h));
  const selected = [front[0]];
  let index = 0;
  for (let slot = 1; slot < count - 1; slot++) {
    const target = aspects[0] + slot * (aspects.at(-1) - aspects[0]) / (count - 1);
    const last = front.length - (count - slot);
    index++;
    while (index < last && Math.abs(aspects[index + 1] - target) < Math.abs(aspects[index] - target)) index++;
    selected.push(front[index]);
  }
  return [...selected, front.at(-1)];
}

function shelfCandidates(ids, items, counts) {
  let states = [{ x: 0, rowH: 0, y: 0, w: 0, used: 0, maxLimit: Infinity, sequence: 0 }];
  for (const [index, candidates] of items.entries()) {
    const next = [];
    for (const state of states) {
      for (const item of candidates) {
        const used = state.used + item.w * item.h;
        const x = state.x > 0 ? state.x + REPO.gap + item.w : item.w;
        const sameRowWidth = Math.max(state.w, x);
        if (sameRowWidth < state.maxLimit) {
          next.push({
            x, rowH: Math.max(state.rowH, item.h), y: state.y, w: sameRowWidth,
            used, maxLimit: state.maxLimit, sequence: next.length, item, previous: state, startsRow: index === 0,
          });
        }
        if (state.x > 0) {
          // A greedy row break remains possible only while the shelf limit is below the width before that break.
          const maxLimit = Math.min(state.maxLimit, x);
          const w = Math.max(state.w, item.w);
          if (w < maxLimit) {
            next.push({
              x: item.w, rowH: item.h, y: state.y + state.rowH + REPO.gap, w,
              used, maxLimit, sequence: next.length, item, previous: state, startsRow: true,
            });
          }
        }
      }
    }
    counts.states += next.length;
    // With this order, a state can only be dominated by one that precedes it.
    next.sort((a, b) => a.w - b.w || a.x - b.x || a.rowH - b.rowH || a.y - b.y || b.used - a.used);
    const front = [];
    for (const state of next) {
      if (front.some((other) =>
        other.x <= state.x && other.rowH <= state.rowH && other.y <= state.y
        && (other.w < state.w || other.x < state.x || other.rowH < state.rowH || other.y < state.y
          || other.maxLimit >= state.maxLimit),
      )) continue;
      front.push(state);
    }
    states = evenlySpaced(front, ARRANGE_BEAM.states);
  }
  return states.sort((a, b) => a.sequence - b.sequence).flatMap((state) => {
    const picks = [];
    const starts = [];
    let step = state;
    for (let i = ids.length - 1; i >= 0; i--, step = step.previous) {
      picks[i] = step.item;
      if (step.startsRow) starts.push(ids[i]);
    }
    starts.reverse();
    const replay = pack(picks, state.w, ids);
    return replay.starts.length === starts.length && replay.starts.every((id, i) => id === starts[i])
      ? [{ w: state.w, h: replay.h, used: state.used, picks, starts }]
      : [];
  });
}

function predict(world, view) {
  const { width, height, frames, rows } = world;
  const used = (rows[""]?.ids ?? []).reduce((sum, key) => {
    const { x1, y1, x2, y2 } = frames.get(key);
    return sum + (x2 - x1) * (y2 - y1);
  }, 0);
  return { width, height, scale: scaleOf(world, view), fill: used / (width * height) };
}

function outerShelf({ frames, order, rows }, graphs, options, view, counts) {
  const candidates = new Map();
  for (const key of [...order].reverse()) {
    const frame = frames.get(key);
    const { body } = frame;
    const ids = rows[key]?.ids ?? [];
    const items = ids.map((id, i) =>
      i === 0 && body.kind === "graph" ? graphs.get(key) ?? [body] : candidates.get(id));
    const shelves = ids.length ? shelfCandidates(ids, items, counts) : [null];
    const boxes = shelves.map((shelf) => ({
      // iss-00704 D-04: from the band's top, so each candidate wraps the band at its own contents' width
      ...frameBox(body, frame.band.y1 - frame.y1, options.bands?.[key], shelf),
      ids, shelf,
    }));
    candidates.set(key, frameCandidates(boxes));
  }

  const ids = rows[""]?.ids ?? [];
  const scored = shelfCandidates(ids, ids.map((id) => candidates.get(id)), counts).map((shelf) => {
    const world = worldBox(shelf, options.other);
    const scale = scaleOf(world, view);
    const fill = shelf.used / (world.width * world.height);
    return { shelf, scale, fill };
  });
  // Anchor the tie to the highest scale so near-equal scales do not form a comparison cycle.
  const bestScale = Math.max(...scored.map(({ scale }) => scale));
  let best;
  for (const candidate of scored) {
    if (bestScale - candidate.scale <= SCALE_EPSILON && (!best || candidate.fill > best.fill)) best = candidate;
  }
  return best && { ids, shelf: best.shelf };
}

/** Search graph dimensions and shelf widths together, keeping the original search as a fallback. */
export function planArrange(input) {
  const { repos, sizes, options, graphs, view } = input;
  const selected = selectGraphs(graphs, view);
  const base = planArrangeBase(input, selected);
  const counts = { ...base.counts, states: 0 };
  const sizes2 = new Map(sizes instanceof Map ? sizes : Object.entries(sizes));
  const resize = (key, w, h) => sizes2.set(key, { ...sizes2.get(key), w, h });
  const composeAt = (plan) => {
    counts.composes++;
    return compose(repos, sizes2, { ...options, plan });
  };
  const graphOptions = new Map();
  for (const [key, result] of selected) {
    graphOptions.set(key, graphCandidates(result, graphs[key].current));
    resize(key, result.size.width, result.size.height);
  }
  const fallback = { ...base, predicted: predict(composeAt(base), view), source: "base", counts };
  const outer = outerShelf(composeAt(), graphOptions, options, view, counts);
  if (!outer) return fallback;

  const graph = { ...base.graph };
  const wraps = { ...base.wraps };
  const limits = {};
  const breaks = {};
  const readShelf = (key, ids, shelf) => {
    if (!shelf || !ids.length) return;
    breaks[key] = { ids, starts: shelf.starts };
    if (key !== "") limits[key] = shelf.w;
    ids.forEach((id, i) => {
      const item = shelf.picks[i];
      if (item.shelf === undefined) {
        if (item.W === undefined) return;
        graph[key] = item.W;
        wraps[key] = item.fold;
        resize(key, item.w, item.h);
      } else {
        readShelf(id, item.ids, item.shelf);
      }
    });
  };
  readShelf("", outer.ids, outer.shelf);
  const plan = { outer: outer.shelf.w, graph, limits, breaks };
  const final = composeAt(plan);
  const predicted = predict(final, view);
  const difference = predicted.scale - fallback.predicted.scale;
  return difference > SCALE_EPSILON || (Math.abs(difference) <= SCALE_EPSILON && predicted.fill > fallback.predicted.fill)
    ? { ...plan, breaks: final.rows, predicted, wraps, source: "beam", counts }
    : fallback;
}
