// The moving of a new arrangement (iss-00682 D-04, iss-00683 D-06), shared by the structure graph and the
// cross-repository structure: every item goes from where it was to its new place in MOVE_MS (ease out, 1 − (1 − t)^3),
// the new ones fade in, and the camera carries the anchor (a point of the world) from its old place on the screen to its
// new one while the zoom goes from the old to the new. `world` has `is-arranging` while it moves, so the page's CSS can
// hide the lines.

export const MOVE_MS = 200;
export const reducedMotion = () => !!globalThis.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;

/**
 * Start the moving.
 * @param world  the element that carries `is-arranging`
 * @param items  [{el, dx, dy}] (translated from (dx, dy) to its place) or [{el, fade: true}] (shown from transparent)
 * @param from   the camera {s, tx, ty} it starts with; `to` the one it ends with
 * @param anchor {old: {x, y}, now: {x, y}} the anchor's world point before and after, or null (the camera interpolated)
 * @param apply  called with every camera on the way and with `to` at the end
 * @param onEnd  called once after the end's apply (not after cancel)
 * @returns {finish, cancel}: finish jumps to the end (apply(to), onEnd()); cancel stops without calling anything
 */
export function moveItems({ world, items, from, to, anchor, apply, onEnd }) {
  const step = (e) => {
    for (const it of items) {
      if (it.fade) it.el.style.opacity = String(e);
      else it.el.style.transform = `translate(${it.dx * (1 - e)}px, ${it.dy * (1 - e)}px)`;
    }
    const s = from.s + (to.s - from.s) * e;
    if (anchor) {
      const ax = anchor.now.x + (anchor.old.x - anchor.now.x) * (1 - e);
      const ay = anchor.now.y + (anchor.old.y - anchor.now.y) * (1 - e);
      const p0 = { x: from.tx + from.s * anchor.old.x, y: from.ty + from.s * anchor.old.y };
      const p1 = { x: to.tx + to.s * anchor.now.x, y: to.ty + to.s * anchor.now.y };
      apply({ s, tx: p0.x + (p1.x - p0.x) * e - s * ax, ty: p0.y + (p1.y - p0.y) * e - s * ay });
    } else {
      apply({ s, tx: from.tx + (to.tx - from.tx) * e, ty: from.ty + (to.ty - from.ty) * e });
    }
  };
  let raf = 0;
  let done = false;
  const finish = () => {
    if (done) return;
    done = true;
    if (raf) cancelAnimationFrame(raf);
    for (const it of items) {
      it.el.style.transform = "";
      it.el.style.opacity = "";
    }
    // Settle the cleared style while `is-arranging` still holds `transition: none` (one read, iss-00690 D-01), so that
    // removing it changes no computed transform or opacity and starts no CSS transition on the moved items.
    void world.offsetWidth;
    world.classList.remove("is-arranging");
    apply(to);
    onEnd();
  };
  const start = performance.now();
  const tick = (t) => {
    raf = 0;
    if (done) return; // a frame asked for before the end or the cancel
    const k = Math.min(1, (t - start) / MOVE_MS);
    if (k >= 1) return finish();
    step(1 - (1 - k) ** 3);
    raf = requestAnimationFrame(tick);
  };
  const cancel = () => {
    done = true;
    if (raf) cancelAnimationFrame(raf);
  };
  world.classList.add("is-arranging");
  step(0);
  raf = requestAnimationFrame(tick);
  return { finish, cancel };
}
