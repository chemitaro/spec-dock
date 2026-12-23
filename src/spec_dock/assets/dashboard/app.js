// The dashboard shell (iss-00529 D-09): routing, API reads, the top band, the 5-second refresh, the "seen"
// record and the embedding bridge. Screens are separate modules in views/ (see views/index.js); the shell
// calls their render(root, ctx) whenever the data or the route changes and never knows their insides.
import { back, hide, only, project, repositoryPreferences, shortNames, show, withChoice } from "./core/repositories.js";
import * as api from "./core/api.js";
import { createEmbedBridge } from "./core/embed.js";
import { createOrca } from "./core/orca.js";
import { setOpen } from "./core/folds.js";
import { range } from "./core/range.js";
import { oldLink, parseRoute, settingsPath, withEmbed } from "./core/route.js";
import { onStructure, structureOf } from "./core/store.js";
import { TABS, renderNotices, renderTop } from "./core/topbar.js";
import { LIVE_MS, movedAt } from "./core/ui.js";
import { VIEWS } from "./views/index.js";
import { mountSearch } from "./views/_shared/search.js";
import { withParam } from "./views/_shared/logic.js";

const REFRESH_MS = 5000;
const SERVER_MS = 60000; // the server reads the installed version every 60 seconds (iss-00530)
const root = document.getElementById("view");
const top = document.getElementById("top");
const mobileTabs = document.getElementById("mtabs");
const noticeArea = document.getElementById("notices");

const preferences = repositoryPreferences();
const state = {
  listing: [],
  reorder(order) {
    preferences.update(() => ({ order }));
  },
  // The selection every screen of this page shares: show or hide one (or all), only one, and the one before the last change.
  choose(on, key) {
    const keys = key ? [key] : state.listing.map((row) => row.repository);
    preferences.update((prefs) => (on ? show : hide)(prefs, keys));
  },
  only(key) {
    setOpen(key, true);
    preferences.update((prefs) => only(prefs, state.listing, key));
  },
  back() {
    preferences.update(back);
  },
  get canGoBack() {
    return !!preferences.value.previous;
  },
  route: parseRoute(location.href),
  // iss-00821: the settings and its links only in a tab of its own (never in a frame); this is no permission check
  standalone: (() => { try { return window.top === window.self; } catch { return false; } })(),
  hiddenCount: null, // the listing's hidden_count (null while unknown)
  repositories: [],
  orca: null, // one reader shared by every screen
  server: null, // the listing's `server` (version, restart_required)
  data: null, // structure JSON of the current repository
  loadedAt: 0, // performance.now() when data arrived; the band counts the age on from it
  scope: null, // scope JSON on the detail screen
  baseline: null, // the seen_id that change marks compare with, fixed for this page (Epic D-18)
  revision: null,
  error: null,
  view: null, // the mounted screen module
  moving: 0, // moves that set the route and still wait for the Scope's JSON (iss-00593 D-06)
};

const loadedStyles = new Set();
let booted = false; // the first render has run: a theme change redraws from then on

// The screens pass the theme on to the frames they hold (the agents tab, iss-00593 D-06), so a change redraws.
function setTheme(scheme) {
  if (scheme === "auto") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = scheme;
  if (booted) render();
}

const bridge = createEmbedBridge({
  getState: () => ({ repository: state.route.repository ?? state.route.params.get("at"), path: state.route.path, scope: state.route.scope }),
  navigate: (path) => navigate(path),
  setTheme,
});

function href(path) {
  return withEmbed(path, state.route.embed);
}

// A route never has the page's repositories; every address does. Both are joined only here.
const address = (path) => withChoice(path, preferences.value);

// Write the page's repositories into the current history entry, keeping what a screen stored with that entry.
function syncAddress() {
  const path = location.pathname + location.search + location.hash;
  if (address(path) === path) return;
  const stored = window.navigation?.currentEntry?.getState();
  history.replaceState(history.state, "", address(path));
  if (stored !== undefined) window.navigation.updateCurrentEntry({ state: stored });
}

// A choice a screen keeps by itself replaces the query without a new history entry (iss-00593 D-06). It is called
// from inside a render, so it neither redraws nor tells the embedding parent. A choice made by a drawing of another
// route (`from`, the caller's route) is not written: it must not overwrite a newer choice (FQG-001).
function replaceParam(name, value, from) {
  if (from && from.path !== state.route.path) return state.route;
  const path = withParam(state.route.path, name, value);
  history.replaceState(null, "", address(path));
  state.route = parseRoute(new URL(path, location.origin).href);
  return state.route;
}

function ensureStyles(module) {
  for (const path of module.styles || []) {
    if (loadedStyles.has(path)) continue;
    loadedStyles.add(path);
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = path;
    document.head.append(link);
  }
}

function title() {
  const module = VIEWS[state.route.view];
  const repo = state.route.repository?.split("/").slice(1).join("/");
  const scope = state.route.scope ? `${state.route.scope} · ` : "";
  if (!repo) return `${module?.title ?? ""} · SpecDock`;
  return `${scope}${module?.title ?? ""} · ${repo} · SpecDock`;
}

// The ctx a screen draws with. current() gives a new one from the state for a screen's own redraw (the orca-web
// summaries), or null while a move waits for its Scope (iss-00593 D-06, FQG-001).
function viewCtx() {
  const ctx = {
    repository: state.route.repository,
    route: state.route,
    data: state.data,
    scope: state.scope,
    repositories: state.repositories,
    projection: state.projection,
    embed: state.route.embed,
    orca: state.orca,
    orcaProblem: state.server?.orca_web?.problem ?? null, // iss-00593 D-06
    vscode: state.server?.vscode ?? null, // iss-00709 D-06: {enabled, client, authority, problem}
    current: () => (state.moving ? null : viewCtx()),
    baseline: state.baseline, // the panels read a Scope against the same seen_id as the structure (iss-00587)
    standalone: state.standalone && !state.route.embed, // iss-00821
    reloadListing: () => checkServer(), // iss-00821: after a setting changed
    choose: state.choose,
    only: state.only,
    navigate,
    href,
  };
  ctx.replaceParam = (name, value) => replaceParam(name, value, ctx.route);
  return ctx;
}

// Only a catalog observation can append new siblings.
function acceptListing(listing) {
  state.listing = listing;
  const { order } = preferences.value;
  if (order && JSON.stringify(project(listing, preferences.value).order) !== JSON.stringify(order)) {
    preferences.update(current => {
      if (!current.order) return null;
      const next = project(listing, current).order;
      return JSON.stringify(next) === JSON.stringify(current.order) ? null : { order: next };
    }, { own: true });
  }
}

function projectListing() {
  state.projection = project(state.listing, preferences.value);
  state.repositories = state.projection.selected;
}

function render({ headerOnly = false } = {}) {
  projectListing();
  const module = VIEWS[state.route.view];
  document.title = title();
  renderTop(top, mobileTabs, state);
  const names = shortNames(state.listing);
  const sources = state.route.repository ? [{ name: "", data: state.data }]
    : state.repositories.map(({ repository }) => ({ name: names.get(repository), data: structureOf(repository) }));
  mountSearch(top.querySelector("#search-slot"), { sources, navigate }); // iss-00531
  if (headerOnly) return;
  renderNotices(noticeArea, state.data, state.error, state.server);
  const { count, total } = state.projection;
  // The first page shows every repository's card, chosen or not; the settings list them all.
  const chosen = !state.route.repository && !["overview", "settings"].includes(state.route.view);
  for (const warning of [state.listError, preferences.unavailable && "表示設定をブラウザーに保存できません。このページのURLにだけ残ります。"]) {
    if (!warning) continue;
    const line = document.createElement("div");
    line.className = "notice";
    line.textContent = warning;
    noticeArea.append(line);
    noticeArea.hidden = false;
  }
  if (chosen && (!count || !state.loadedList)) {
    state.view?.dispose?.();
    state.view = null;
    root.dataset.view = "";
    root.innerHTML = state.loadedList && total
      ? '<div class="repo-empty"><p>表示するリポジトリを選んでいません</p><button type="button">すべて選ぶ</button></div>' : "";
    const all = root.querySelector("button");
    if (all) all.onclick = () => state.choose(true);
    return;
  }
  const tree = JSON.stringify(state.repositories.map(({ repository, parent }) => [repository, parent]));
  const reset = state.route.view === "allgraph" && state.tree !== tree;
  state.tree = tree;
  if (state.view !== module || reset) {
    if (state.view && state.view !== module) range.leave(); // "all" ends with its screen
    state.view?.dispose?.();
    root.replaceChildren();
    root.dataset.view = module.id;
    ensureStyles(module);
    state.view = module;
  }
  module.render(root, viewCtx());
}

// A link of an earlier version to one repository's screen: the shared screen, with it selected and open.
function followOldLink(route) {
  const old = oldLink(route);
  if (!old) return route;
  state.choose(true, old.repository);
  setOpen(old.repository, true);
  return parseRoute(new URL(old.path, location.origin).href);
}

async function loadRepository() {
  const repo = state.route.repository;
  if (!repo) return;
  try {
    state.data = await api.structure(repo, state.baseline);
    state.loadedAt = performance.now();
    state.revision = state.data.revision;
    state.liveUntil = liveUntil(state.data);
    state.scope = state.route.scope ? await api.scope(repo, state.route.scope, state.baseline).catch(() => null) : null;
    state.error = null;
  } catch (error) {
    state.error = `このリポジトリを読めませんでした（${error.message}）。`;
  }
}

// The earliest end of the 30-minute window of a Scope in progress that is moving now, or null (iss-00574 D-04).
function liveUntil(data) {
  const scopes = data?.scopes || [];
  const byId = new Map(scopes.map((item) => [item.id, item]));
  const now = Date.now();
  let first = null;
  for (const scope of scopes) {
    if (scope.state !== "doing") continue;
    const moved = movedAt(scope, byId);
    if (moved == null || now - moved > LIVE_MS) continue;
    const end = moved + LIVE_MS + 1;
    if (first == null || end < first) first = end;
  }
  return first;
}

async function refresh() {
  const repo = state.route.repository;
  if (!repo || document.hidden) return;
  try {
    const { revision } = await api.revision(repo);
    if (revision === state.revision) {
      renderTop(top, mobileTabs, state); // the fetch age keeps counting while nothing changes
      if (state.liveUntil != null && Date.now() >= state.liveUntil) {
        state.liveUntil = liveUntil(state.data); // a mark in progress passed its 30 minutes: stop its blinking
        render();
      }
      return;
    }
    await loadRepository();
    render();
  } catch {
    // keep showing the last data; the next tick tries again
  }
}

// Same-repository moves stay in this page (baseline kept, no new "seen"); another repository loads a page.
async function navigate(path, { push = true } = {}) {
  const asked = parseRoute(new URL(href(path), location.origin).href);
  const target = followOldLink(asked);
  if (!push && target !== asked) history.replaceState(null, "", address(target.path));
  if (!push) syncAddress(); // an entry of the history has the repositories of its time
  if (target.path !== state.route.path && state.view?.leave?.() === false) {
    if (!push) history.pushState(null, "", address(state.route.path));
    return;
  }
  if (target.repository !== state.route.repository || state.route.view === "settings") {
    location.assign(address(target.path));
    return;
  }
  if (push && target.path !== state.route.path) history.pushState(null, "", address(target.path));
  const before = state.route;
  state.route = target;
  // Another Scope or another agent: no frame of the old agent stays usable while the Scope is read (iss-00593 D-06).
  if (target.scope !== before.scope || target.params.get("agent") !== before.params.get("agent")) dropAgentFrames();
  // The same Scope with another query draws at once with the details it has, then again after reading them.
  const sameScope = target.view === "scope" && target.scope != null && target.scope === before.scope && state.scope?.scope?.id === target.scope;
  if (sameScope) render();
  state.moving += 1;
  try {
    state.scope = target.scope ? await api.scope(target.repository, target.scope, state.baseline).catch(() => null) : null;
  } finally {
    state.moving -= 1;
  }
  render();
  root.focus({ preventScroll: true });
  bridge.navigated();
}

// Remove the agent frames before a move; the screens see the mark and place the frame again on their next drawing.
function dropAgentFrames() {
  for (const frame of root.querySelectorAll("iframe.sd-agent")) {
    const holder = frame.closest(".sd-tabpanel, .pn-body");
    if (holder) holder.dataset.dropped = "1";
    frame.remove();
  }
}

const isScreen = (url) => TABS.some(([, path]) => path === url.pathname) || (url.pathname.startsWith("/r/") && !url.pathname.includes("/files/"));

// Give a link of this dashboard the page's repositories when it is about to be used, so that a new tab, a copied
// address and an ordinary page load start with them too. The screens build their links without knowing them.
function carryChoice(event) {
  const anchor = event.target.closest?.("a[href]");
  if (!anchor) return;
  const url = new URL(anchor.href, location.href);
  if (url.origin !== location.origin || !(isScreen(url) || url.pathname === settingsPath)) return;
  const path = address(url.pathname + url.search + url.hash);
  if (anchor.getAttribute("href") !== path) anchor.setAttribute("href", path);
}

function interceptLinks(event) {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const anchor = event.target.closest("a[href]");
  if (!anchor || anchor.target === "_blank" || anchor.hasAttribute("download")) return;
  const url = new URL(anchor.href, location.href);
  // iss-00709 D-07: another protocol (vscode:, mailto:) is the browser's own, with its confirmation
  if (url.protocol !== "http:" && url.protocol !== "https:") return;
  if (url.origin !== location.origin) {
    // Outside links always open a new tab (Epic D-15), never inside the frame.
    event.preventDefault();
    window.open(url.href, "_blank", "noopener");
    return;
  }
  if (!isScreen(url)) return; // materials and other files open as ordinary pages
  event.preventDefault();
  navigate(url.pathname + url.search);
}

// Re-read the listing's `server` so a package update shows the restart notice without reloading (iss-00535 R-05).
let listingRequest = 0;
async function checkServer() {
  if (document.hidden) return;
  const request = ++listingRequest;
  try {
    const listing = await api.repositories();
    if (request !== listingRequest) return;
    const changed = state.listError || JSON.stringify(state.listing) !== JSON.stringify(listing.repositories) ||
      state.server?.restart_required !== listing.server?.restart_required ||
      state.hiddenCount !== (listing.hidden_count ?? null);
    state.hiddenCount = listing.hidden_count ?? null;
    if (!state.loadedList) bridge.setAllowedHosts(listing.server?.embed_hosts);
    state.server = listing.server ?? null;
    acceptListing(listing.repositories);
    state.loadedList = true;
    state.listError = null;
    if (changed && !state.moving) render();
  } catch {
    if (request !== listingRequest) return;
    state.listError = state.loadedList ? "一覧を更新できません。前回の一覧を表示しています。" : "リポジトリの一覧を読めませんでした。";
    if (!state.moving) render();
  }
}

async function boot() {
  document.title = title(); // a `hello` answered before the first render still reports the screen's title
  if (state.route.embed) document.documentElement.dataset.embed = "1";
  if (state.route.embed) state.standalone = false;
  for (const type of ["pointerdown", "contextmenu", "click", "auxclick"]) document.addEventListener(type, carryChoice, true);
  document.addEventListener("click", interceptLinks);
  window.addEventListener("popstate", () => navigate(location.pathname + location.search, { push: false }));
  try {
    const listing = await api.repositories();
    acceptListing(listing.repositories);
    state.loadedList = true;
    state.server = listing.server ?? null;
    state.hiddenCount = listing.hidden_count ?? null;
    bridge.setAllowedHosts(listing.server?.embed_hosts);
  } catch (error) {
    // Hosts are still unknown. Keep the load-time hello pending until the first successful listing.
    state.listError = `リポジトリの一覧を読めませんでした（${error.message}）。`;
  }
  state.orca = createOrca(state.server?.orca_web ?? null);
  const route = followOldLink(state.route);
  if (route !== state.route) {
    state.route = route;
    history.replaceState(history.state, "", address(route.path));
  }
  syncAddress();
  if (state.route.repository) {
    await loadRepository();
    if (state.data) {
      // Compare with the record that was latest when this page opened, then record this visit once.
      state.baseline = state.data.seen?.latest_id ?? null;
      // Only a structure with a model has anything to record (Epic D-18); the server refuses the rest with 409,
      // which the browser would log as an error (iss-00544).
      if (state.data?.snapshot?.fetched_at) {
        await api.markSeen(state.route.repository);
      }
    }
  }
  render();
  booted = true;
  preferences.subscribe(() => {
    syncAddress();
    if (state.moving) return;
    // Keep individual panels mounted. Task details may need a new cross-repository next item.
    render({ headerOnly: !!state.route.repository && state.route.view !== "todos" });
  });
  onStructure(() => state.moving || state.route.repository || render({ headerOnly: true })); // the search covers it now
  document.addEventListener("visibilitychange", checkServer);
  window.addEventListener("pageshow", (event) => { if (event.persisted) { preferences.resume(); checkServer(); } });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", render); // the OS theme (iss-00593 D-06)
  setInterval(refresh, REFRESH_MS);
  setInterval(checkServer, SERVER_MS);
  document.addEventListener("visibilitychange", refresh);
}

boot();
