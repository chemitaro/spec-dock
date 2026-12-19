// The top band (Epic D-07, R-03, R-09, R-17): brand and repository switcher (hidden when embedded), the three
// screen tabs, a search slot (#531 fills it), the change count and the fetch time; notices go below the band.
import { ago, esc, ic } from "./ui.js";
import { repositoryPath, settingsPath, todosPath, withEmbed } from "./route.js";
import { moveSibling } from "./repositories.js";

export const TABS = [
  ["graph", "構造の図", "layers"],
  ["gantt", "工程表", "table"],
  ["board", "ボード", "table"],
  ["timeline", "時間の軸", "history"],
  ["todos", "人のタスク", "person"], // iss-00554
];
// Without a repository: the overview, the cross-repository structure (iss-00614) and every repository's human tasks
// (iss-00554 D-05).
export const ALL_TABS = [
  ["overview", "/", "横断の概況", "globe"],
  ["allgraph", "/graph", "横断の構造", "layers"],
  ["todos", "/todos", "人のタスク", "person"],
];

export function renderTop(target, mobileTabs, state) {
  const { route, repositories, data } = state;
  const repo = route.repository;
  const current = route.view;
  const tabs = repo
    ? TABS.map(
        ([view, label, icon]) =>
          `<a class="tab" role="tab" data-nav href="${esc(withEmbed(view === "todos" ? todosPath(repo) : repositoryPath(repo, view), route.embed))}" aria-selected="${current === view}">${ic(icon)}<span>${label}</span></a>`,
      ).join("")
    : ALL_TABS.map(
        ([view, path, label, icon]) =>
          `<a class="tab" role="tab" data-nav href="${esc(withEmbed(path, route.embed))}" aria-selected="${current === view}">${ic(icon)}<span>${label}</span></a>`,
      ).join("");
  const filter = !repo && current !== "settings" && state.projection;
  const panel = filter ? target.querySelector("#repo-panel") : null;
  const order = filter && target.querySelector("#repo-order");
  const panelScroll = panel?.scrollTop;
  const focus = panel?.contains(document.activeElement) && document.activeElement;
  const restore = order && !order.hidden ? {
    scroll: order.scrollTop, key: order.dataset.moving || document.activeElement.closest("[data-repo]")?.dataset.repo,
    action: document.activeElement.className,
  } : null;
  const previous = target.querySelector("#repo-menu");
  const open = previous?.hidden === false;
  const scrollTop = previous?.scrollTop;
  const focused = open && previous.contains(document.activeElement) ? document.activeElement.href : null;
  const links = (rows) => repositoryRows(rows).map(({ item, depth }) =>
    repositoryLink(item.path, item.owner + "/" + item.name, depth, item.repository === repo)).join("");
  const excluded = state.excludedRepositories || [];
  // iss-00821: the hidden ones are only counted, and only a standalone tab links to the settings.
  const hiddenCount = state.standalone && Number.isInteger(state.hiddenCount) ? state.hiddenCount : 0;
  const items = links(repositories || []) + (excluded.length
    ? `<li class="repo-separator" role="separator">横断から外したリポジトリ</li>${links(excluded)}` : "") +
    (hiddenCount > 0
      ? `<li class="repo-hidden"><a role="menuitem" href="${settingsPath}">${ic("gear")}<span>表示しない ${hiddenCount}件（全体の設定）</span></a></li>` : "");
  const name = repo ? repo.split("/").slice(1).join("/") : "すべてのリポジトリ";
  const snapshot = data?.snapshot;
  const age = snapshot?.age_seconds == null ? null : snapshot.age_seconds + Math.max(0, (performance.now() - (state.loadedAt || 0)) / 1000);
  const stale = snapshot && (snapshot.stale || snapshot.status !== "ok" || (age != null && age > 30 * 60));
  const changes = data?.changes_count || 0;
  target.innerHTML =
    `<span class="brand embed-hide"><a href="/" class="brand__link" aria-label="横断の概況"><span class="brand__mark">S</span><span class="brand__name">SpecDock</span></a></span>` +
    `<div class="repo embed-hide">` +
    `<button type="button" class="repo-btn" id="repo-btn" aria-controls="repo-menu" aria-haspopup="menu" aria-expanded="false">${ic(repo ? "folder" : "globe")}<span>${esc(name)}</span>${ic("chevronDown")}</button>` +
    `<ul class="repo-menu" id="repo-menu" role="menu" hidden><li><a role="menuitem" href="/">${ic("globe")}<span>すべてのリポジトリ</span></a></li>${items}</ul>` +
    `</div>` +
    (tabs ? `<nav class="tabs" role="tablist" aria-label="画面の切り替え">${tabs}</nav>` : "") +
    `<div class="top__right">` +
    (filter ? '<button id="repo-filter" aria-label="表示するリポジトリ" aria-controls="repo-panel"></button><button id="repo-sort" aria-label="リポジトリの並び順" aria-controls="repo-order">↑↓</button>' : "") +
    `<div class="search-slot" id="search-slot"></div>` +
    (repo
      ? `<span class="iconbtn changes" title="前回見たときからの変化" aria-label="前回から変化 ${changes}件">${ic("bell")}${changes ? `<span class="num">${changes}</span>` : ""}</span>`
      : "") +
    (repo
      ? `<span class="status"${stale ? ' data-state="stale"' : ""} title="GitHub から構造を取得した時刻${snapshot?.fetched_at ? `：${esc(snapshot.fetched_at)}` : ""}"><span>${snapshot?.fetched_at ? esc(ago(age)) : "取得なし"}<span class="status__w">に取得</span></span></span>`
      : "") +
    (state.standalone
      ? `<a class="iconbtn embed-hide" id="settings-link" href="${settingsPath}" aria-label="全体の設定" title="全体の設定"${current === "settings" ? ' aria-current="page"' : ""}>${ic("gear")}</a>`
      : "") +
    `</div>`;
  if (filter) {
    renderOrder(target, state, restore);
    renderFilter(target, state, panel, focus);
    if (panel) panel.scrollTop = panelScroll;
  }
  mobileTabs.innerHTML = tabs;
  mobileTabs.hidden = !tabs;
  const button = target.querySelector("#repo-btn");
  const menu = target.querySelector("#repo-menu");
  bindRepositoryMenu(button, menu);
  if (open) {
    showMenu(button, menu);
    if (focused) {
      const link = [...menu.querySelectorAll("a")].find((item) => item.href === focused);
      (link || button).focus({ preventScroll: true });
    }
    menu.scrollTop = scrollTop;
  }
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

export function repositoryLink(path, label, depth, current) {
  return `<li><a role="menuitem" href="${esc(path)}" style="--depth:${depth}"${current ? ' aria-current="page"' : ""}>${ic("folder")}<span>${esc(label)}</span></a></li>`;
}

function positionMenu(button, menu) {
  const rect = button.getBoundingClientRect();
  menu.style.setProperty("--menu-left", rect.left + "px");
  menu.style.setProperty("--menu-top", Math.min(rect.bottom + 6, innerHeight / 2) + "px");
}

function showMenu(button, menu) {
  positionMenu(button, menu);
  menu.hidden = false;
  button.setAttribute("aria-expanded", "true");
}

function closeMenu(button, menu) {
  menu.hidden = true;
  button.setAttribute("aria-expanded", "false");
}

export function bindRepositoryMenu(button, menu) {
  function open(last) {
    showMenu(button, menu);
    const links = menu.querySelectorAll("a");
    links[last ? links.length - 1 : 0].focus();
  }
  button.addEventListener("click", () => menu.hidden ? open(false) : closeMenu(button, menu));
  menu.addEventListener("click", (event) => {
    if (event.target.closest("a")) closeMenu(button, menu);
  });
  function onKey(event) {
    if (event.key === "Escape" && !menu.hidden) {
      closeMenu(button, menu);
      button.focus();
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      const up = event.key === "ArrowUp";
      if (event.target === button) open(up);
      else {
        const links = [...menu.querySelectorAll("a")];
        const index = links.indexOf(event.target);
        links[(index + (up ? -1 : 1) + links.length) % links.length].focus();
      }
    } else return;
    event.preventDefault();
    event.stopPropagation();
  }
  button.addEventListener("keydown", onKey);
  menu.addEventListener("keydown", onKey);
}

function eachOpenMenu(action) {
  for (const menu of document.querySelectorAll(".repo-menu:not([hidden])")) {
    action(menu.previousElementSibling, menu);
  }
}
function closeOutsideMenus(event) {
  eachOpenMenu((button, menu) => {
    if (!button.contains(event.target) && !menu.contains(event.target)) closeMenu(button, menu);
  });
}
document.addEventListener("click", closeOutsideMenus);
document.addEventListener("focusin", closeOutsideMenus);
document.defaultView?.addEventListener("resize", () => eachOpenMenu(positionMenu));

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

// Retain the controls across projections so a check never interrupts typing or scrolling.
function filterPanel(state) {
  const panel = document.createElement("section");
  panel.id = "repo-panel";
  panel.hidden = true;
  panel.setAttribute("aria-label", "表示するリポジトリ");
  panel.innerHTML = `<strong>表示するリポジトリ <span id="repo-count"></span></strong>
    <input type="search" id="repo-search" aria-label="名前で検索" placeholder="名前で検索">
    <div><button id="repo-all">すべて選ぶ</button> <button id="repo-none">すべて外す</button></div>
    <div id="repo-choices"></div>`;
  const search = panel.querySelector("#repo-search");
  search.oninput = () => {
    for (const label of panel.querySelectorAll("label")) {
      label.hidden = !label.textContent.toLowerCase().includes(search.value.toLowerCase());
    }
  };
  panel.querySelector("#repo-all").onclick = () => state.choose(true);
  panel.querySelector("#repo-none").onclick = () => state.choose(false);
  panel.onchange = ({ target }) => {
    if (target.type === "checkbox") state.choose(target.checked, target.value);
  };
  panel.onkeydown = (event) => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    event.stopPropagation();
    panel.hidden = true;
    const button = document.getElementById("repo-filter");
    button.setAttribute("aria-expanded", "false");
    button.focus();
  };
  return panel;
}

function renderFilter(target, state, panel, focus) {
  const { all, count, total, keys } = state.projection;
  const button = target.querySelector("#repo-filter");
  const filtered = count < total;
  button.dataset.filtered = String(filtered);
  button.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M2 4h20l-8 9v6l-4 2v-8Z"/></svg>` +
    (filtered ? `${count}/${total}` : "");
  button.disabled = !total;
  panel ??= filterPanel(state);
  if (!total) panel.hidden = true;
  button.after(panel);
  button.setAttribute("aria-expanded", String(!panel.hidden));
  button.onclick = () => {
    panel.hidden = !panel.hidden;
    button.setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) panel.querySelector("input").focus();
  };
  panel.querySelector("#repo-count").textContent = `${count}/${total}`;
  const choices = panel.querySelector("#repo-choices");
  const signature = JSON.stringify(all.map(({ repository, parent }) => [repository, parent]));
  if (choices.dataset.list !== signature) {
    choices.dataset.list = signature;
    choices.innerHTML = repositoryRows(all).map(({ item, depth }) =>
      `<label style="--depth:${depth}"><input type="checkbox" value="${esc(item.repository)}"><span>${esc(item.owner + "/" + item.name)}</span></label>`).join("");
    panel.querySelector("#repo-search").oninput();
  }
  for (const box of choices.querySelectorAll("input")) box.checked = keys.has(box.value);
  if (focus && !panel.hidden) {
    const next = focus.isConnected ? focus : [...choices.querySelectorAll("input")].find((box) => box.value === focus.value);
    (next || panel.querySelector("input")).focus({ preventScroll: true });
  }
}

function dismissFilter(event) {
  const panel = document.getElementById("repo-panel");
  const button = document.getElementById("repo-filter");
  if (panel && !panel.hidden && !event.composedPath().includes(panel) && !event.composedPath().includes(button)) {
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
  }
}
document.addEventListener("pointerdown", dismissFilter);
document.addEventListener("focusin", dismissFilter);

function renderOrder(target, state, restore) {
  const { all, keys, siblings, manual } = state.projection;
  const button = target.querySelector("#repo-sort");
  const panel = document.createElement("section");
  panel.id = "repo-order";
  panel.setAttribute("aria-label", "リポジトリの並び順");
  button.disabled = !all.length;
  panel.hidden = !restore || button.disabled;
  button.setAttribute("aria-expanded", String(!panel.hidden));
  button.after(panel);
  panel.innerHTML = `<strong>リポジトリの並び順</strong>
    <button id="repo-name-order" ${manual ? "" : "disabled"}>名前順に戻す</button>` +
    repositoryRows(all).map(({item, depth}) => {
      const key = item.repository;
      const group = siblings.get(item.parent);
      const label = esc(item.owner + "/" + item.name);
      const excluded = !keys.has(key);
      return `<div data-repo="${esc(key)}" data-excluded="${excluded}" style="--depth:${depth}">
        <span class="grip" aria-hidden="true">⠿</span>
        <span>${label}${excluded ? "（外している）" : ""}</span>
        <button class="up" aria-label="${label}を上へ" ${group[0] === key ? "disabled" : ""}>↑</button>
        <button class="down" aria-label="${label}を下へ" ${group.at(-1) === key ? "disabled" : ""}>↓</button></div>`;
    }).join("");
  const rows = [...panel.querySelectorAll("[data-repo]")];
  const parents = new Map(all.map(item => [item.repository, item.parent]));
  let drag;
  function move(key, to) {
    const order = moveSibling(state.projection, parents.get(key), key, to);
    if (order) state.reorder(order, parents.get(key), key, to);
  }
  button.onclick = () => {
    panel.hidden = !panel.hidden;
    button.setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) panel.querySelector("button:enabled")?.focus();
  };
  panel.onclick = ({target}) => {
    if (target.id === "repo-name-order") return state.reorder(null);
    if (!target.matches(".up,.down")) return;
    const key = target.closest("[data-repo]").dataset.repo;
    const group = siblings.get(parents.get(key));
    move(key, group[group.indexOf(key) + (target.matches(".up") ? -1 : 1)]);
  };
  panel.onpointerdown = event => {
    if (!event.target.matches(".grip") || event.button || !event.isPrimary) return;
    event.preventDefault();
    panel.setPointerCapture(event.pointerId);
    drag = event.target.closest("[data-repo]");
    drag.classList.add("dragging");
    panel.dataset.moving = drag.dataset.repo;
    panel.tabIndex = -1;
    panel.focus({preventScroll:true});
  };
  panel.onlostpointercapture = () => {
    drag?.classList.remove("dragging");
    delete panel.dataset.moving;
    drag = null;
  };
  panel.onpointerup = event => {
    if (!drag || !panel.hasPointerCapture(event.pointerId)) return;
    const row = document.elementFromPoint(event.clientX, event.clientY)?.closest("[data-repo]");
    if (row && panel.contains(row)) move(drag.dataset.repo, row.dataset.repo);
  };
  panel.onkeydown = event => {
    if (event.key !== "Escape") return;
    event.stopPropagation();
    if (drag) panel.onlostpointercapture();
    else {
      panel.hidden = true;
      button.setAttribute("aria-expanded", "false");
      button.focus();
    }
  };
  if (restore && !panel.hidden) {
    const row = rows.find(row => row.dataset.repo === restore.key);
    const action = restore.action === "up" ? ".up" : ".down";
    (row?.querySelector(action + ":enabled") || row?.querySelector("button:enabled") || button).focus({preventScroll:true});
    panel.scrollTop = restore.scroll;
  }
}

function dismissOrder(event) {
  const panel = document.getElementById("repo-order");
  const button = document.getElementById("repo-sort");
  if (panel && !panel.hidden && !event.composedPath().includes(panel) && !event.composedPath().includes(button)) {
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
  }
}
document.addEventListener("pointerdown", dismissOrder);
document.addEventListener("focusin", dismissOrder);
