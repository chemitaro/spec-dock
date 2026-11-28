import { ARRANGE, chooseWidth, scaleOf } from "../graph/arrange.js";
import { REPO, bodyWidth, compose } from "./compose.js";

/**
 * Select each graph's fold width, then each shelf's wrapping width, from the leaves outwards.
 * Each visible graph supplies its current fold width and a measure(width) returning {width, height, key}.
 * The previous plan supplies the current shelf widths, if available.
 */
export function planArrange({ repos, sizes, options, graphs, view, prev }) {
  const { budget, maxScale } = ARRANGE;
  const choose = (measure, current) => chooseWidth({ measure, view, current, area: 0, maxScale, budget });
  const sizes2 = new Map(sizes instanceof Map ? sizes : Object.entries(sizes));
  const counts = { layouts: 0, composes: 0 };
  const graph = {};
  const wraps = {};
  for (const key of Object.keys(graphs).sort()) {
    const { measure, current } = graphs[key];
    const selected = choose(measure, current);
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
    limits[key] = choose(measure, current).width;
  }

  let outer = options.width - 2 * REPO.margin;
  if (base.rows[""]?.ids.length >= 2) {
    const measure = (width) => {
      const candidate = composeAt({ outer: width, limits });
      return { width: candidate.width, height: candidate.height, key: JSON.stringify(candidate.rows[""].starts) };
    };
    outer = choose(measure, prev?.outer ?? outer).width;
  }

  const final = composeAt({ outer, limits });
  return {
    outer,
    graph,
    limits,
    breaks: final.rows,
    predicted: { width: final.width, height: final.height, scale: scaleOf(final, view, maxScale) },
    wraps,
    counts,
  };
}
