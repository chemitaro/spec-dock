import { gantt } from "../core/api.js";
import { esc } from "../core/ui.js";
import { RANGES } from "./graph/draw.js";
import { accept, available } from "./gantt/data.js";

let screen;
function mount(root, ctx) {
  const repository = ctx.repository;
  let range = "now", revision, token, chart, message;
  const current = () => {
    const live = ctx.current();
    return live?.route.view === "gantt" && live.repository === repository && available(live)
      && live.data.revision === revision;
  };
  function draw() {
    const tabs = RANGES.map(([key, label, , hint]) =>
      `<button data-range="${key}" title="${hint}" aria-pressed="${key === range}">${label}</button>`).join("");
    const age = chart && (chart.snapshot.stale || chart.notices.some(n => n.code === "SNAPSHOT_STALE"));
    root.innerHTML = `<div class="gt-tools">${tabs}${chart ? esc(chart.snapshot.fetched_at) + (age ? " 古い観測" : "") : ""}</div>`
      + (chart ? (chart.nodes.length ? chart.nodes.map(n => esc(n.title)).join(" ") : "対象なし")
        : message ? `<p role="alert">${esc(message)} <button data-retry>再試行</button></p>` : "読込中…");
  }
  async function request() {
    const task = token = {};
    message = chart = null;
    draw();
    try {
      const doc = await gantt(repository, range);
      if (task !== token || !current()) return;
      chart = accept(doc, ctx.data, range);
    } catch (error) {
      if (task !== token || !current()) return;
      message = `工程表を取得できません（${error.status || ""} ${error.message}）`;
    }
    draw();
  }
  function click(event) {
    if (!current()) return;
    const button = event.target.closest("button");
    if (button?.hasAttribute("data-retry")) request();
    else if (button?.dataset.range && range !== button.dataset.range) {
      range = button.dataset.range;
      request();
    }
  }
  root.addEventListener("click", click);
  return {
    repository,
    update(next) {
      ctx = next;
      if (!available(ctx)) {
        token = chart = null;
        root.textContent = "構造を取得できません。ページを再読込してください。";
      } else if (!token || revision !== ctx.data.revision) {
        revision = ctx.data.revision;
        request();
      } else draw();
    },
    dispose() {
      token = null;
      root.removeEventListener("click", click);
    },
  };
}
export default {
  id: "gantt", title: "工程表", icon: "table", styles: ["/assets/views/gantt.css"],
  render(root, ctx) {
    if (screen?.repository !== ctx.repository) {
      screen?.dispose();
      screen = mount(root, ctx);
    }
    screen.update(ctx);
  },
  dispose() { screen?.dispose(); screen = null; },
};
