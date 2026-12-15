// The top band (Epic D-07, R-03, R-09, R-17): brand and repository switcher (hidden when embedded), the three
// screen tabs, a search slot (#531 fills it), the change count and the fetch time; notices go below the band.
import { ago, esc, ic } from "./ui.js";
import { repositoryPath, todosPath, withEmbed } from "./route.js";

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
  const items = (repositories || [])
    .map(
      (item) =>
        `<li><a role="menuitem" href="${esc(item.path)}"${item.repository === repo ? ' aria-current="page"' : ""}>${ic("folder")}<span>${esc(item.owner)}/${esc(item.name)}</span></a></li>`,
    )
    .join("");
  const name = repo ? repo.split("/").slice(1).join("/") : "すべてのリポジトリ";
  const snapshot = data?.snapshot;
  const age = snapshot?.age_seconds == null ? null : snapshot.age_seconds + Math.max(0, (performance.now() - (state.loadedAt || 0)) / 1000);
  const stale = snapshot && (snapshot.stale || snapshot.status !== "ok" || (age != null && age > 30 * 60));
  const changes = data?.changes_count || 0;
  target.innerHTML =
    `<span class="brand embed-hide"><a href="/" class="brand__link" aria-label="横断の概況"><span class="brand__mark">S</span><span class="brand__name">SpecDock</span></a></span>` +
    `<div class="repo embed-hide">` +
    `<button type="button" class="repo-btn" id="repo-btn" aria-haspopup="menu" aria-expanded="false">${ic(repo ? "folder" : "globe")}<span>${esc(name)}</span>${ic("chevronDown")}</button>` +
    `<ul class="repo-menu" id="repo-menu" role="menu" hidden><li><a role="menuitem" href="/">${ic("globe")}<span>すべてのリポジトリ</span></a></li>${items}</ul>` +
    `</div>` +
    (tabs ? `<nav class="tabs" role="tablist" aria-label="画面の切り替え">${tabs}</nav>` : "") +
    `<div class="top__right">` +
    `<div class="search-slot" id="search-slot"></div>` +
    (repo
      ? `<span class="iconbtn changes" title="前回見たときからの変化" aria-label="前回から変化 ${changes}件">${ic("bell")}${changes ? `<span class="num">${changes}</span>` : ""}</span>`
      : "") +
    (repo
      ? `<span class="status"${stale ? ' data-state="stale"' : ""} title="GitHub から構造を取得した時刻${snapshot?.fetched_at ? `：${esc(snapshot.fetched_at)}` : ""}"><span>${snapshot?.fetched_at ? esc(ago(age)) : "取得なし"}<span class="status__w">に取得</span></span></span>`
      : "") +
    `</div>`;
  mobileTabs.innerHTML = tabs;
  mobileTabs.hidden = !tabs;
  const button = target.querySelector("#repo-btn");
  const menu = target.querySelector("#repo-menu");
  button.addEventListener("click", () => {
    const open = menu.hidden;
    menu.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
  });
}

// One listener for the page: a click outside the switcher closes its menu.
document.addEventListener("click", (event) => {
  const menu = document.getElementById("repo-menu");
  if (menu && !menu.hidden && !event.target.closest(".repo")) {
    menu.hidden = true;
    document.getElementById("repo-btn")?.setAttribute("aria-expanded", "false");
  }
});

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
