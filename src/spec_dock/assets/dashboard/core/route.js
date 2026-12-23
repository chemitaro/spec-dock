// Screen paths (Epic D-03, R-17). The screens of the chosen repositories: `/` (the first page), `/graph` (view
// "allgraph"), `/gantt`, `/board`, `/timeline` and `/todos`. One thing of one repository: `/r/<host>/<owner>/<name>/
// scopes/<ID>` and `…/todos/<ID>` (`todo` is the task ID). `/r/…/scopes/<ID>` and `?embed=1` are a stable contract.
// The settings (iss-00821): `/settings`. A repository's other paths are links of earlier versions (oldLink).
import { withoutChoice } from "./repositories.js";

const SCREENS = { graph: "allgraph", gantt: "gantt", board: "board", timeline: "timeline", todos: "todos", settings: "settings" };

export function parseRoute(url) {
  const parsed = new URL(url, location.href);
  parsed.search = withoutChoice(parsed.search); // the page's repositories are no part of a route (repositories.js)
  const parts = parsed.pathname.split("/").filter(Boolean).map(decodeURIComponent);
  const params = parsed.searchParams;
  const embed = params.get("embed") === "1";
  if (parts[0] !== "r" || parts.length < 4) {
    const view = (parts.length === 1 && Object.hasOwn(SCREENS, parts[0]) && SCREENS[parts[0]]) || "overview";
    return { view, repository: null, scope: null, todo: null, params, embed, path: parsed.pathname + parsed.search };
  }
  const repository = parts.slice(1, 4).join("/");
  const rest = parts.slice(4);
  let view = "graph";
  let scope = null;
  let todo = null;
  if (rest[0] === "scopes" && rest[1]) {
    view = "scope";
    scope = rest[1];
  } else if (rest[0] === "todos") {
    view = "todos";
    todo = rest[1] || null;
  } else if (["graph", "gantt", "board", "timeline"].includes(rest[0])) {
    view = rest[0];
  }
  return { view, repository, scope, todo, params, embed, path: parsed.pathname + parsed.search };
}

// Keep embed=1 on every path the shell builds.
export function withEmbed(path, embed) {
  if (!embed) return path;
  const url = new URL(path, location.origin);
  url.searchParams.set("embed", "1");
  return url.pathname + url.search + url.hash;
}

// The one-repository links of earlier versions open the shared screens at that repository.
// The structure and the schedule open its frame (`at`); the other screens only have it selected.
export function oldLink({ repository, view, scope, todo, params, embed }) {
  if (!repository || scope || todo) return null;
  const query = new URLSearchParams(params);
  if (view === "graph" || view === "gantt") query.set("at", repository);
  const text = query.toString();
  return { repository, path: withEmbed(`/${view}${text ? `?${text}` : ""}`, embed) };
}
export const atPath = (repository, focus) =>
  `/graph?at=${encodeURIComponent(repository)}${focus ? `&focus=${encodeURIComponent(focus)}` : ""}`;

export const scopePath = (repository, scopeId) => `/r/${repository}/scopes/${scopeId}`;
export const boardPath = "/board";
export const settingsPath = "/settings"; // iss-00821: never embedded
export const todosPath = "/todos";
export const todoPath = (repository, todoId) => `/r/${repository}/todos/${encodeURIComponent(todoId)}`;
