// The top band (Epic D-07, R-03, R-09, R-17): the brand, the one button that chooses and orders the repositories of
// every screen, the tabs and a search slot; the change count and the fetch time on a repository's own pages. Notices
// go below the band.
import { ago, esc, ic } from "./ui.js";
import { repositoryPath, settingsPath, withEmbed } from "./route.js";
import { moveSibling, shortNames } from "./repositories.js";

export const TABS = [
  ["overview", "/", "トップ", "globe"],
  ["allgraph", "/graph", "構造", "layers"],
  ["gantt", null, "工程表", "table"],
  ["board", null, "ボード", "table"],
  ["timeline", null, "時間の軸", "history"],
  ["todos", "/todos", "人のタスク", "person"], // iss-00554
];

export function renderTop(target, mobileTabs, state) {
  const { route, data } = state;
  const repo = route.repository;
  const current = route.view;
  // The schedule, the board and the timeline still show one repository: the one on the page, else the first chosen.
  const first = repo ?? state.repositories?.[0]?.repository;
  const tabs = TABS.map(([view, path, label, icon]) => {
    const to = path ?? (first ? repositoryPath(first, view) : "/");
    return `<a class="tab" role="tab" data-nav href="${esc(withEmbed(to, route.embed))}" aria-selected="${current === view}">${ic(icon)}<span>${label}</span></a>`;
  }).join("");
  const chooser = current !== "settings" && state.projection && !(repo && route.embed);
  const kept = chooser ? target.querySelector("#repo-panel") : null;
  const scroll = kept?.scrollTop;
  const focus = kept?.contains(document.activeElement) ? document.activeElement : null;
  const snapshot = data?.snapshot;
  const age = snapshot?.age_seconds == null ? null : snapshot.age_seconds + Math.max(0, (performance.now() - (state.loadedAt || 0)) / 1000);
  const stale = snapshot && (snapshot.stale || snapshot.status !== "ok" || (age != null && age > 30 * 60));
  const changes = data?.changes_count || 0;
  target.innerHTML =
    `<span class="brand embed-hide"><a href="/" data-nav class="brand__link" aria-label="トップ"><span class="brand__mark">S</span></a></span>` +
    (chooser ? `<button type="button" class="repo-btn" id="repo-filter" aria-controls="repo-panel" aria-expanded="false"></button>` : "") +
    `<nav class="tabs" role="tablist" aria-label="画面の切り替え">${tabs}</nav>` +
    `<div class="top__right">` +
    `<div class="search-slot" id="search-slot"></div>` +
    (repo
      ? `<span class="iconbtn changes" title="前回見たときからの変化" aria-label="前回から変化 ${changes}件">${ic("bell")}${changes ? `<span class="num">${changes}</span>` : ""}</span>` +
        `<span class="status"${stale ? ' data-state="stale"' : ""} title="GitHub から構造を取得した時刻${snapshot?.fetched_at ? `：${esc(snapshot.fetched_at)}` : ""}"><span>${snapshot?.fetched_at ? esc(ago(age)) : "取得なし"}<span class="status__w">に取得</span></span></span>`
      : "") +
    (state.standalone
      ? `<a class="iconbtn embed-hide" id="settings-link" href="${settingsPath}" aria-label="全体の設定" title="全体の設定"${current === "settings" ? ' aria-current="page"' : ""}>${ic("gear")}</a>`
      : "") +
    `</div>`;
  if (chooser) {
    renderChooser(target, state, kept, focus);
    if (kept) kept.scrollTop = scroll;
  }
  mobileTabs.innerHTML = tabs;
}

// The listing supplies only the nearest parent. A missing parent starts a new root.
export function repositoryRows(items) {
  const keys = new Set(items.map((item) => item.repository));
  const children = new Map();
  for (const item of items) {
    const parent = keys.has(item.parent) ? item.parent : null;
    if (!children.has(parent)) children.set(parent, []);
    children.get(parent).push(item);
  }
  const rows = [];
  function visit(parent, depth) {
    const siblings = children.get(parent) || [];
    for (const item of siblings) {
      rows.push({ item, depth });
      visit(item.repository, depth + 1);
    }
  }
  visit(null, 0);
  return rows;
}

// The foreground `serve` keeps running after a package update (iss-00530); ask for a restart (iss-00535 R-05).
export function restartNotice(server) {
  if (!server?.restart_required) return null;
  const installed = server.installed_version ? ` ${server.installed_version}` : "";
  return {
    code: "SERVER_RESTART_REQUIRED",
    level: "warning",
    text: `SpecDock が${installed} に更新されました。このサーバーは ${server.version} のまま動いています。前面の serve を止めて起動し直すと、新しい版で表示します。`,
    next_steps: ["spec-dock dashboard serve"],
  };
}

export function renderNotices(target, data, error, server) {
  const notices = [...(data?.notices || [])];
  if (error) notices.unshift({ code: "LOAD_FAILED", level: "error", text: error, next_steps: ["spec-dock dashboard list"] });
  const restart = restartNotice(server);
  if (restart) notices.unshift(restart);
  target.innerHTML = notices
    .map(
      (item) =>
        `<div class="notice" data-level="${esc(item.level)}" data-code="${esc(item.code)}">${ic(item.level === "info" ? "info" : "zap")}<p>${esc(item.text)}${
          item.next_steps?.length ? ` <span class="notice__next">次の1手：${item.next_steps.map((step) => `<code>${esc(step)}</code>`).join("、")}</span>` : ""
        }</p></div>`,
    )
    .join("");
  target.hidden = notices.length === 0;
}

// --- The chooser: search, select, select only one, go back, and order by dragging ---------------------------------
// One panel for every screen. It is kept across redraws so a check never interrupts typing, scrolling or a drag.

function chooserPanel() {
  const panel = document.createElement("section");
  panel.id = "repo-panel";
  panel.hidden = true;
  panel.setAttribute("aria-label", "表示するリポジトリ");
  panel.innerHTML = `<input type="search" id="repo-search" aria-label="名前で探す" placeholder="名前で探す">
    <div class="rp-acts"><button type="button" id="repo-all">すべて選ぶ</button><button type="button" id="repo-none">すべて外す</button><button type="button" id="repo-back">一つ前の選択に戻す</button></div>
    <div id="repo-choices"></div>
    <p class="rp-note"><span>⠿ を動かすと並び順が変わる。選択と並び順は全画面に同じものを使う。</span><button type="button" id="repo-name-order">名前順に戻す</button></p>
    <a id="repo-hidden" href="${settingsPath}"></a>`;
  let state;
  let drag = null;
  const row = (key) => [...panel.querySelectorAll("[data-repo]")].find((el) => el.dataset.repo === key);
  const parentOf = (key) => state.projection.all.find((item) => item.repository === key)?.parent ?? null;
  function move(key, to) {
    const order = moveSibling(state.projection, parentOf(key), key, to);
    if (order) state.reorder(order, parentOf(key), key, to);
  }
  function drop() {
    drag?.classList.remove("dragging");
    drag = null;
  }
  const search = panel.querySelector("#repo-search");
  search.oninput = () => {
    const text = search.value.trim().toLowerCase();
    for (const el of panel.querySelectorAll("[data-repo]")) el.hidden = !el.dataset.repo.toLowerCase().includes(text);
  };
  panel.onchange = ({ target }) => {
    if (target.type === "checkbox") state.choose(target.checked, target.value);
  };
  panel.onclick = ({ target }) => {
    const only = target.closest("[data-only]");
    if (only) {
      closeChooser();
      state.only(only.dataset.only);
    } else if (target.id === "repo-all") state.choose(true);
    else if (target.id === "repo-none") state.choose(false);
    else if (target.id === "repo-back") state.back();
    else if (target.id === "repo-name-order") state.reorder(null);
  };
  panel.onpointerdown = (event) => {
    const grip = event.target.closest(".grip");
    if (!grip || event.button || !event.isPrimary) return;
    event.preventDefault();
    grip.focus({ preventScroll: true });
    panel.setPointerCapture(event.pointerId);
    drag = grip.closest("[data-repo]");
    drag.classList.add("dragging");
  };
  panel.onpointerup = (event) => {
    if (!drag) return;
    const from = drag.dataset.repo;
    const to = document.elementFromPoint(event.clientX, event.clientY)?.closest("#repo-choices [data-repo]")?.dataset.repo;
    drop();
    if (to) move(from, to);
  };
  panel.onlostpointercapture = drop;
  panel.onkeydown = (event) => {
    const grip = event.target.closest(".grip");
    if (event.key === "Escape") {
      if (drag) drop();
      else {
        closeChooser();
        document.getElementById("repo-filter").focus();
      }
    } else if (grip && (event.key === "ArrowUp" || event.key === "ArrowDown")) {
      const key = grip.closest("[data-repo]").dataset.repo;
      const siblings = state.projection.siblings.get(parentOf(key));
      const to = siblings[siblings.indexOf(key) + (event.key === "ArrowUp" ? -1 : 1)];
      if (to) move(key, to);
      row(key).querySelector(".grip").focus({ preventScroll: true });
    } else return;
    event.preventDefault();
    event.stopPropagation();
  };
  panel.update = (next, focus) => {
    state = next;
    const { all, keys, manual } = state.projection;
    const choices = panel.querySelector("#repo-choices");
    const signature = JSON.stringify(all.map(({ repository, parent }) => [repository, parent]));
    if (choices.dataset.list !== signature) {
      const focused = focus?.closest("[data-repo]")?.dataset.repo;
      const kind = focus?.classList.contains("grip") ? ".grip" : "input";
      drop();
      choices.dataset.list = signature;
      const names = shortNames(all);
      choices.innerHTML = repositoryRows(all).map(({ item, depth }) => {
        const key = esc(item.repository);
        const name = esc(names.get(item.repository));
        return `<div data-repo="${key}" style="--depth:${depth}"><button type="button" class="grip" aria-label="${name}の並び順（上下の矢印キーで動かす）">⠿</button>` +
          `<label title="${key}"><input type="checkbox" value="${key}"><span>${name}</span></label>` +
          `<button type="button" class="only" data-only="${key}" aria-label="${name}だけ表示">これだけ表示</button></div>`;
      }).join("");
      search.oninput();
      if (focused) focus = row(focused)?.querySelector(kind);
    }
    for (const box of choices.querySelectorAll("input")) box.checked = keys.has(box.value);
    panel.querySelector("#repo-back").disabled = !state.canGoBack;
    panel.querySelector("#repo-name-order").hidden = !manual;
    // iss-00821: the hidden ones are only counted, and only a standalone tab links to the settings.
    const hidden = panel.querySelector("#repo-hidden");
    const count = state.standalone && Number.isInteger(state.hiddenCount) ? state.hiddenCount : 0;
    hidden.hidden = !count;
    hidden.textContent = `表示しない ${count}件（全体の設定）`;
    if (!panel.hidden) focus?.focus({ preventScroll: true });
  };
  return panel;
}

function renderChooser(target, state, kept, focus) {
  const { count, total } = state.projection;
  const button = target.querySelector("#repo-filter");
  button.innerHTML = `<span><span class="repo-btn__w">表示中 </span>${count} / ${total}<span class="repo-btn__w"> リポジトリ</span></span>${ic("chevronDown")}`;
  button.setAttribute("aria-label", `表示するリポジトリ（${total}件のうち${count}件を表示中）`);
  button.disabled = !total && !state.hiddenCount; // with every repository hidden, the panel still leads to the settings
  const panel = kept ?? chooserPanel();
  if (button.disabled) panel.hidden = true;
  button.after(panel);
  button.setAttribute("aria-expanded", String(!panel.hidden));
  button.onclick = () => {
    panel.hidden = !panel.hidden;
    button.setAttribute("aria-expanded", String(!panel.hidden));
    panel.style.setProperty("--left", `${button.offsetLeft}px`);
    if (!panel.hidden) panel.querySelector("input").focus();
  };
  panel.update(state, focus);
}

function closeChooser() {
  const panel = document.getElementById("repo-panel");
  if (!panel || panel.hidden) return;
  panel.hidden = true;
  document.getElementById("repo-filter")?.setAttribute("aria-expanded", "false");
}
function dismiss(event) {
  const path = event.composedPath();
  if (!path.includes(document.getElementById("repo-panel")) && !path.includes(document.getElementById("repo-filter"))) closeChooser();
}
document.addEventListener("pointerdown", dismiss);
document.addEventListener("focusin", dismiss);
