// iss-00693 D-03: one repository's routing (graph/layout.js routeLayout) off the page's main thread. A same-origin module
// worker: {id, scopes, cleanup, options} in, {id, ok: true, eg} or {id, ok: false, error} out (route_pool.js).
import { routeLayout } from "../graph/layout.js";

self.onmessage = (event) => {
  const { id, scopes, cleanup, options } = event.data || {};
  try {
    const t0 = performance.now();
    const res = routeLayout(scopes, cleanup, options);
    self.postMessage({ id, ok: true, eg: { ...res, ms: Math.round(performance.now() - t0) } });
  } catch (error) {
    self.postMessage({ id, ok: false, error: String(error?.message ?? error) });
  }
};
