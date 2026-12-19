// The server's JSON API (specdock.dashboard/v1). Only same-origin requests; never GitHub (Epic R-04, D-03).

async function getJson(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" }, cache: "no-store", credentials: "omit" });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(body?.error?.message || `HTTP ${response.status}`);
    error.status = response.status;
    error.body = body;
    throw error;
  }
  return body;
}

const api = (repository, op) => `/api/v1/r/${repository}/${op}`;

export const repositories = () => getJson("/api/v1/repositories");
export const revision = (repository) => getJson(api(repository, "revision"));
export const summary = (repository) => getJson(api(repository, "summary"));

export function structure(repository, baseline) {
  return getJson(api(repository, "structure") + (baseline ? `?baseline=${encodeURIComponent(baseline)}` : ""));
}

export function scope(repository, scopeId, baseline) {
  return getJson(api(repository, `scopes/${encodeURIComponent(scopeId)}`) + (baseline ? `?baseline=${encodeURIComponent(baseline)}` : ""));
}

// Epic D-18: the server records the current model; the body is ignored. The fixed header and the JSON type
// make another origin need a preflight, which the server never grants.
// A refusal or a failed request never stops the page: the answer is then null.
export async function markSeen(repository) {
  const response = await fetch(api(repository, "seen"), {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-SpecDock-Dashboard": "1" },
    body: "{}",
    cache: "no-store",
    credentials: "omit",
  }).catch(() => null);
  return response?.ok ? response.json().catch(() => null) : null;
}

// The settings screen (iss-00821 D-01〜D-04). Both carry the fixed header; a write is never sent again by itself.
export async function settings() {
  const response = await fetch("/api/v1/settings/repositories", {
    headers: { Accept: "application/json", "X-SpecDock-Dashboard": "1" },
    cache: "no-store",
    credentials: "omit",
    mode: "same-origin",
  });
  if (response.status !== 200) throw Object.assign(new Error(`HTTP ${response.status}`), { status: response.status });
  return response.json();
}

export async function setHidden(repository, hidden, revision) {
  const response = await fetch("/api/v1/settings/repositories", {
    method: "POST",
    credentials: "omit",
    cache: "no-store",
    redirect: "error",
    mode: "same-origin",
    signal: AbortSignal.timeout(30000),
    headers: { "Content-Type": "application/json", "X-SpecDock-Dashboard": "1" },
    body: JSON.stringify({ repository, hidden, revision }),
  });
  if (response.status !== 200) throw Object.assign(new Error(`HTTP ${response.status}`), { status: response.status });
  return response.json();
}

// The human tasks (iss-00554 D-04): GET and explicit parent answers.
const statusQuery = (status) => (status && status !== "open" ? `?status=${encodeURIComponent(status)}` : "");
export const todos = (status) => getJson(`/api/v1/todos${statusQuery(status)}`);
export const todosRevision = () => getJson("/api/v1/todos/revision");
export const repositoryTodos = (repository, status) => getJson(api(repository, "todos") + statusQuery(status));
export const todo = (repository, todoId) => getJson(api(repository, `todos/${encodeURIComponent(todoId)}`));
export const gantt = (repository, range) => getJson(api(repository, `gantt?range=${range}`));

export async function answer(repository, id, text, revision) {
  const response = await fetch(api(repository, `todos/${encodeURIComponent(id)}/answer`), {
    method: "POST",
    credentials: "omit",
    cache: "no-store",
    redirect: "error",
    mode: "same-origin",
    signal: AbortSignal.timeout(30000),
    headers: { "Content-Type": "application/json", "X-SpecDock-Dashboard": "1" },
    body: JSON.stringify({ text, revision }),
  });
  if (response.status !== 200) throw Object.assign(new Error(), { status: response.status });
  return response.json();
}

