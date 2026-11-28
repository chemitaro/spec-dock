// The bar's "表示" menu (iss-00685 D-03): on a phone the shape and the range are one button that opens a small menu.
// Shared by the structure graph (views/graph.js) and the cross-repository structure (views/allgraph.js).
//
// The screen draws the bar as HTML (draw.js viewMenuHtml, given isOpen()) and calls restore() after each drawing; this
// part keeps what lasts across the drawings (open, the focused item, whether its button had the focus) and opens and
// closes the drawn menu directly. Picking an item is the screen's own click on the same data-act as the PC's button; the
// menu only closes and gives the focus back to its button, again after each drawing of the bar that replaced it.

const ITEM = '[role="menuitemradio"]';

export function bindViewMenu(root) {
  let open = false;
  let focus = 0; // the focused item's number while open
  let chosen = ""; // the checked items when the menu opened: a change of them from elsewhere closes it (F-01)
  let onButton = false; // the "表示" button had the focus last (a drawing that replaces it drops the page's focus)

  const box = () => root.querySelector(".tool-view");
  const button = () => root.querySelector('[data-act="view"]');
  const items = () => [...root.querySelectorAll(`.view-menu ${ITEM}`)];
  const checked = () => items().map((el) => el.getAttribute("aria-checked")).join();

  function draw() {
    const menu = root.querySelector(".view-menu");
    if (menu) menu.hidden = !open;
    button()?.setAttribute("aria-expanded", String(open));
  }
  function show(index) {
    const list = items();
    if (!list.length) return;
    focus = (index + list.length) % list.length;
    list[focus].focus();
  }
  function openMenu() {
    open = true;
    chosen = checked();
    draw();
    show(Math.max(0, items().findIndex((el) => el.getAttribute("aria-checked") === "true")));
  }
  function close({ back = false } = {}) {
    open = false;
    draw();
    if (back) button()?.focus();
  }

  function onClick(event) {
    const t = event.target;
    if (t.closest?.('[data-act="view"]')) {
      if (open) close();
      else openMenu();
      return;
    }
    if (t.closest?.(ITEM) && open) {
      // the screen's click on the same element follows and draws the bar again: restore() gives the focus back
      close({ back: true });
    }
  }
  function onFocus(event) {
    onButton = !!event.target?.closest?.('[data-act="view"]') && root.contains(event.target);
  }
  function onKey(event) {
    if (!open) return;
    const t = event.target;
    const inside = !!box()?.contains(t);
    if (!inside) return;
    const list = items();
    const at = list.indexOf(t);
    const from = at >= 0 ? at : focus;
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation(); // the screen's Esc (the selection) stays as it is
      close({ back: true });
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      show(at >= 0 ? from + 1 : from);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      show(at >= 0 ? from - 1 : from);
    } else if (event.key === "Home") {
      event.preventDefault();
      show(0);
    } else if (event.key === "End") {
      event.preventDefault();
      show(list.length - 1);
    } else if (event.key === "Tab") close();
  }
  function onPointer(event) {
    if (!event.target?.closest?.('[data-act="view"]')) onButton = false; // the reader went elsewhere
    if (open && !box()?.contains(event.target)) close();
  }

  root.addEventListener("click", onClick);
  document.addEventListener("keydown", onKey, true);
  document.addEventListener("pointerdown", onPointer, true);
  document.addEventListener("focusin", onFocus, true);

  return {
    isOpen: () => open,
    // after the screen drew the bar: an open menu takes its focused item again; the button that had the focus (after
    // a pick, Esc, or before the drawing) takes it again when the drawing dropped it to the body. A button not drawn (the
    // PC's width) or a choice changed from elsewhere closes the menu.
    restore() {
      if (open && (!button() || button().getClientRects().length === 0 || checked() !== chosen)) close();
      else if (open) return show(focus);
      const at = document.activeElement;
      if (onButton && (!at || at === document.body || !at.isConnected)) button()?.focus();
    },
    dispose() {
      root.removeEventListener("click", onClick);
      document.removeEventListener("keydown", onKey, true);
      document.removeEventListener("pointerdown", onPointer, true);
      document.removeEventListener("focusin", onFocus, true);
      open = false;
      onButton = false;
    },
  };
}
