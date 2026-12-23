// The agents tab (iss-00593 D-02〜D-05): one strip of the Scope's agents over the chosen agent's orca-web frame.
// The choice itself is agents_logic.js; this module gathers its inputs from an env, draws the tab's contents as a
// string that depends only on the Scope, the chosen agent, the theme and the reason (so a redraw leaves the frame
// alone), and paints the strip into its slot afterwards. It never calls orca-web's write endpoints.
import { AGENT_SANDBOX, agentFrame, agentName, agentTypeLabel, agentsVisibility, createAgentMemory, forgetGone, memoryFor, noteDrift, noteGone, noteShown, pickAgent, scopeAgents, stripForm } from "./agents_logic.js";
import { withoutEmbed } from "./logic.js";
import { agentNameHtml, esc, icon } from "./parts.js";
import { frameBar } from "./scope_tabs.js";

// One memory for the page: the panel and the detail screen show one Scope at a time (D-02). A reload clears it.
export const mem = createAgentMemory();

const states = new WeakMap(); // env -> the inputs and the visibility, decided once per env
const picks = new WeakMap(); // env -> the pickAgent result the contents were drawn with

export function currentTheme() {
  const set = document.documentElement.dataset.theme;
  if (set === "light" || set === "dark") return set;
  return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

// The inputs of the agents tab for one env (D-02). It never keeps a choice: another tab may be showing.
export function agentsState(env) {
  const known = states.get(env);
  if (known) return known;
  const { ctx, scope, byId } = env;
  const orca = ctx.orca;
  const status = orca?.status() ?? "off";
  const problem = ctx.orcaProblem ?? null;
  const embed = ctx.embed === true;
  const records = ctx.data?.worktrees?.status === "ok" ? (byId.get(scope.id)?.worktrees?.length ?? 0) : 0;
  const { agents, invalid, invalidIds } = scopeAgents(orca?.forScope(ctx.data, scope.id) ?? []);
  memoryFor(mem, scope.id);
  // Without a choice in the query or the Map (a panel opened again, a path without agent=), the agent placed last
  // in this Scope stands in, so another one left alone never opens by itself (FQG attempt 1).
  const asked = env.param("agent");
  const wanted = asked ?? mem.last;
  const fromLast = asked == null && mem.last != null;
  const goneIds = mem.gone;
  const visibility = agentsVisibility({ status, problem, records, agents, invalid, invalidIds, wanted, goneIds, embed });
  // A loss only when the match is known: ok, readable records and no shape notice (FQG attempt 1, F-04).
  if (visibility.reason === null && visibility.show && wanted && !wanted.startsWith("gone:") && !agents.some((item) => item.id === wanted) && !invalidIds.has(wanted)) {
    noteGone(mem, wanted, { stale: false });
  }
  const state = { ...visibility, agents, invalid, invalidIds, wanted, fromLast, goneIds };
  states.set(env, state);
  return state;
}

// Function declarations: scope_tabs.js reads these while the two modules load each other.
export function agentsVisible(env) {
  return agentsState(env).show;
}

export function agentsCount(env) {
  const state = agentsState(env);
  return state.reason === null ? state.agents.length : null;
}

// One notice. The heading and the lines are HTML whose texts the callers already escaped.
function callout(tone, code, headingHtml, lines = []) {
  const mark = icon(tone === "note" ? "info" : "alert");
  return `<div class="sd-callout" data-tone="${tone}" data-code="${code}">${mark}<div><p class="sd-callout__title">${headingHtml}</p>${lines.map((line) => `<p>${line}</p>`).join("")}</div></div>`;
}

const outside = (scope) => `<a href="${esc(withoutEmbed(scope.path))}" target="_blank" rel="noopener">${icon("external")}SpecDock を新しいタブで開く</a>`;

// The notices of D-05: no frame and no strip.
function notice(env, state) {
  const { ctx, scope } = env;
  switch (state.reason) {
    case "loading":
      return callout("note", "orca-loading", "orca-web を読んでいる");
    case "unreachable":
      return callout("warning", "orca-unreachable", `orca-web（${esc(ctx.orca?.origin ?? "")}）に届かない`, [
        `orca-web が動いているか、orca-web の ORCA_WEB_READ_ORIGINS がこの画面のオリジン（${esc(globalThis.location?.origin ?? "")}）を許しているかを確かめる`,
      ]);
    case "shape":
      return callout("warning", "orca-shape", `orca-web の要約のエージェントの項目の形が違う（${state.invalid}件）。orca-web の版を確かめる`);
    case "orca-unreachable":
      return callout("warning", "orca-orca-unreachable", "orca-web は動いているが、Orca に届いていない（connection.state：unreachable）");
    case "orca-starting":
      return callout("warning", "orca-orca-starting", "orca-web が Orca を読み始めたところ（connection.state：starting）");
    case "config":
      return callout("warning", "orca-config", `設定の orca_web の節を読めない：${esc(ctx.orcaProblem)}`, [
        "直すファイル：<code>config.json</code>（<code>spec-dock dashboard list</code> の <code>config_problems</code> に道が出る）",
        ...(ctx.embed === true ? [outside(scope)] : []),
      ]);
    case "embed":
      return callout("warning", "orca-embed", "埋め込みの画面ではチャットを開けない", [outside(scope)]);
    default:
      return "";
  }
}

// The tab's contents (D-03). Only the Scope, the reason, the chosen agent's frame (id, kind, branch, theme) and the
// gone or choose notice go into the string; the strip is painted into its slot afterwards (paintAgentList).
export function agentsTab(env) {
  const state = agentsState(env);
  if (state.reason !== null) return notice(env, state);
  const pick = pickAgent(state.agents, state.wanted, state.goneIds);
  if (pick.addGone) noteGone(mem, pick.addGone, { stale: pick.addGoneStale });
  // The agent opened from the memory is written as the choice too, so pressing it in the strip is no move and its
  // frame stays (iss-00602 D-02). A loss (gone:<id>) from pickAgent comes first (F-01).
  const remember = pick.remember ?? (state.fromLast && pick.selected ? pick.selected.id : null);
  if (remember) env.keep("agent", remember);
  picks.set(env, pick);
  const { ctx, scope } = env;
  const selected = pick.selected;
  let main;
  if (selected && mem.drift === selected.id) {
    main = callout("warning", "orca-agent-drift", "チャットの中のリンクで、選んだのと別のエージェントに移ったので閉じた。このタブでは選んだエージェントだけを開く", [
      `<a data-agent-pick="${esc(selected.id)}" ${env.paramLink("agent", selected.id)}>選んだエージェントに戻す</a>`,
    ]);
  } else if (selected) {
    const frame = agentFrame(ctx.orca?.origin, selected, currentTheme(), ctx.orca?.marks?.() ?? null);
    if (frame) noteShown(mem, selected.id);
    main = frame ? `<iframe class="sd-agent" src="${esc(frame.src)}" sandbox="${AGENT_SANDBOX}" referrerpolicy="no-referrer" title="${esc(frame.title)}"></iframe>` : "";
  } else if (pick.gone) {
    main = callout("warning", "orca-agent-gone", "選んでいたエージェントはいなくなった。上から選び直す");
  } else {
    main = callout("note", "orca-agent-choose", "エージェントを選ぶ");
  }
  return `<div class="sd-framebox" data-frame="agents">${frameBar(`<div class="sd-agents" data-orca-agents="${esc(scope.id)}"></div>`)}${main}</div>`;
}

function stripHtml(env, state, pick) {
  const form = stripForm(state.agents, pick.selected, pick.gone);
  const marks = env.ctx.orca?.marks?.() ?? null;
  const inner = (agent) => {
    const mark = `<span class="sd-agentpick__mark" data-orca-agent="${esc(agent.id)}"></span>`;
    const name = agentName(agent.raw, agent.branch);
    return mark + (name ? agentNameHtml(name) : kindAndBranch(agent));
  };
  const kindAndBranch = (agent) =>
    `<span>${esc(agentTypeLabel(marks, agent.agentType, "種類不明"))}</span><span class="sd-mono">${esc(agent.branch ?? "ブランチ不明")}</span>`;
  let html =
    form === "label"
      ? `<span class="sd-agentpick" aria-current="true">${inner(state.agents[0])}</span>`
      : state.agents
          .map((agent) => {
            const current = !pick.gone && pick.selected?.id === agent.id ? ' aria-current="true"' : "";
            return `<a class="sd-agentpick" data-agent-pick="${esc(agent.id)}" ${env.paramLink("agent", agent.id)}${current}>${inner(agent)}</a>`;
          })
          .join("");
  if (state.invalid > 0) html += `<span class="sd-muted">形の違う ${state.invalid}件は出していない</span>`;
  return html;
}

function paintMarks(strip, env, state) {
  const marks = env.ctx.orca?.marks?.() ?? null;
  if (!marks) return;
  const byId = new Map(state.agents.map((agent) => [agent.id, agent]));
  const now = Date.now(); // one moment for the comparison and the drawing, so the elapsed time moves (FQG-002)
  for (const slot of strip.querySelectorAll("[data-orca-agent]")) {
    const agent = byId.get(slot.dataset.orcaAgent);
    if (!agent) continue;
    try {
      const doc = { agents: [agent.raw] };
      const key = JSON.stringify(marks.buildMarks(doc, { max: 1, now }));
      if (slot.dataset.marks === key) continue;
      marks.renderAgentMarks(slot, doc, { size: "sm", max: 1, now });
      slot.dataset.marks = key;
    } catch {
      // a broken part leaves the mark empty; the rest of the strip still draws
    }
  }
}

// Keep the chosen item inside the strip's visible part, so its branch can be checked before sending (R-05). Only the
// strip scrolls (scrollIntoView would move the page or the panel too), and only when the item is outside.
function revealChosen(strip, watch) {
  const item = strip.querySelector?.('[aria-current="true"]');
  if (item && strip.getBoundingClientRect) {
    const box = strip.getBoundingClientRect();
    const rect = item.getBoundingClientRect();
    if (rect.left < box.left) strip.scrollLeft -= box.left - rect.left;
    else if (rect.right > box.right) strip.scrollLeft += rect.right - box.right;
  }
  watch.expected = strip.scrollLeft; // a scroll event at this position is the strip's own
}

// The view's stylesheet and the marks keep changing the items' widths after the first paint (an earlier item's
// elapsed time can push the chosen one out), so the strip reveals the chosen item again on every paint and on every
// resize of the strip or an item, until the person scrolls it by hand. A new choice follows again; another Scope
// draws a new strip.
const followers = new WeakMap(); // strip -> {follow, expected, items, observer}
function watchStrip(strip) {
  let watch = followers.get(strip);
  if (watch) return watch;
  watch = { follow: true, expected: strip.scrollLeft, items: [], observer: null };
  if (typeof ResizeObserver === "function") {
    watch.observer = new ResizeObserver(() => {
      if (watch.follow) revealChosen(strip, watch);
    });
    watch.observer.observe(strip);
  }
  strip.addEventListener(
    "scroll",
    () => {
      if (Math.abs(strip.scrollLeft - watch.expected) > 1) watch.follow = false;
    },
    { passive: true },
  );
  followers.set(strip, watch);
  return watch;
}

function observeItems(strip, watch) {
  if (!watch.observer) return;
  for (const item of watch.items) watch.observer.unobserve(item);
  const current = strip.querySelector?.('[aria-current="true"]');
  watch.items = [...(strip.querySelectorAll?.(".sd-agentpick") ?? []), ...(current ? [current] : [])];
  for (const item of new Set(watch.items)) watch.observer.observe(item);
}

// The strip, painted after the contents (D-04). It writes only its slot and never touches the frame next to it.
export function paintAgentList(root, env, { redraw } = {}) {
  const strip = root.querySelector("[data-orca-agents]");
  if (!strip) return;
  const state = agentsState(env);
  const pick = picks.get(env) ?? pickAgent(state.agents, state.wanted, state.goneIds);
  const html = stripHtml(env, state, pick);
  const chosen = pick.gone ? "" : (pick.selected?.id ?? "");
  const moved = strip.dataset.strip !== html || strip.dataset.chosen !== chosen;
  if (strip.dataset.strip !== html) {
    strip.innerHTML = html;
    strip.dataset.strip = html;
  }
  strip.dataset.chosen = chosen;
  paintMarks(strip, env, state); // the marks widen the items: reveal after them
  const watch = watchStrip(strip);
  if (moved) {
    watch.follow = true;
    observeItems(strip, watch);
  }
  if (watch.follow) revealChosen(strip, watch);

  // The person's pick forgets the losses of this Scope before the click's own handling redraws (R-05). A modified or
  // non-primary press opens a new tab and leaves this page's memory alone (iss-00602 D-04).
  const box = root.querySelector('.sd-framebox[data-frame="agents"]');
  if (box && !box.dataset.pickWatch) {
    box.dataset.pickWatch = "1";
    box.addEventListener(
      "click",
      (event) => {
        const item = event.target?.closest?.("[data-agent-pick]");
        const plain = event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey;
        if (item && plain) forgetGone(mem, item.dataset.agentPick);
      },
      true,
    );
  }

  // A second load means a link inside the frame opened another agent's screen: close it (F-08).
  const frame = root.querySelector("iframe.sd-agent");
  const id = pick.selected?.id ?? null;
  // The name goes on the frame here, not in the tab's string: a rename must not load the chat again.
  const name = agentName(pick.selected?.raw);
  if (frame && name) frame.title = "エージェント：" + name.text;
  if (frame && id !== null && !frame.dataset.loadWatch) {
    frame.dataset.loadWatch = "1";
    let loads = 0;
    frame.addEventListener("load", () => {
      loads += 1;
      if (loads < 2) return;
      noteDrift(mem, id);
      if (redraw) redraw();
      else frame.remove();
    });
  }
}
