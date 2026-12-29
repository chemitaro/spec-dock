// 人のタスクの画面（iss-00554 D-05；Epic D-16、R-12）。`/todos` は選んだリポジトリの一覧、`/r/<repo>/todos/<ID>` は
// 1件で、戻る先はいつも `/todos`。回答は親の詳細だけ。登録・完了・延期の口も、写せるコマンドも置かない
// （epic-00427 R-04）。並び・状態・まとめはサーバー（`specdock.todo-list/v1`）を写す。
import { answerEvent, answerHistory, answerNotice, answerNotification, answerQuestion, answerTargetProblem, mountAnswer } from "./todos/answer.js";
import * as api from "../core/api.js";
import { esc, ic } from "../core/ui.js";
import { scopePath, todoPath, todosPath } from "../core/route.js";
import { emptyState, newTabLink } from "./_shared/parts.js";
import { themeOf } from "./_shared/orca_logic.js";
import {
  ACTION_WORDS,
  KIND_WORDS,
  STATUS_WORDS,
  askedAgain,
  blocks as summaryBlocks,
  displayKind,
  dueWords,
  groupOf,
  kindsOf,
  localTime,
  membership,
  repoName,
  selectedTasks,
  summaryKey,
  tagsOf,
  todoOptions,
  turns,
  withParam,
} from "./todos/logic.js";

const REFRESH_MS = 5000;

const S = {
  request: 0,
  nextRequest: 0,
  nextPending: false,
  origin: null,
  queue: [],
  summaries: [],
  opened: new Set(), // the unfolded summaries
  detail: null,
  release: null,
  key: null, // Lists share data across filters. A detail also depends on its originating list.
  doc: null, // the list document or the one task
  error: null,
  revision: null, // the revision the document was read at
  loading: null,
  timer: null,
  mounted: null, // {root, ctx}
  saved: null, // {revision, message, notification} of an answer saved in this page
};

const ORDER_KEY = "specdock.todos.v1"; // {order: "urgency" | "repository"}, kept per browser
let order = readOrder();
function readOrder() {
  try {
    return JSON.parse(localStorage.getItem(ORDER_KEY))?.order === "repository" ? "repository" : "urgency";
  } catch {
    return "urgency";
  }
}
function setOrder(value) {
  order = value;
  try {
    localStorage.setItem(ORDER_KEY, JSON.stringify({ order }));
  } catch {
    // it stays for this page only
  }
}
// The repositories in the shared order when the list is grouped by repository, else null.
const groupKeys = (ctx) => (order === "repository" ? ctx.projection.all.map((row) => row.repository) : null);

const keyOf = (ctx) => `${ctx.repository || "*"}|${ctx.route.todo || ""}`;
const readList = () => api.todos("all");

function listPath(options) {
  let path = todosPath;
  for (const [name, value] of Object.entries(options)) {
    if (value) path = withParam(path, name, value);
  }
  return path;
}
const filtersOf = (options) => listPath(options).split("?")[1] || "";

// Keep the filters on this detail entry so back/forward cannot borrow a later list. Never store an arbitrary URL.
function detailOrigin() {
  const carried = history.state?.todoFilters;
  const saved = window.navigation?.currentEntry?.getState()?.todoOrigin ?? history.state?.todoOrigin;
  if (typeof saved?.filters === "string") return todoOptions(new URLSearchParams(saved.filters));
  const origin = typeof carried === "string" ? todoOptions(new URLSearchParams(carried)) : S.origin ?? {};
  const todoOrigin = { filters: filtersOf(origin) };
  if (window.navigation?.currentEntry) {
    if (typeof carried === "string") history.replaceState(null, "");
    window.navigation.updateCurrentEntry({ state: { todoOrigin } });
  } else {
    history.replaceState({ todoOrigin }, "");
  }
  return origin;
}

function carryFilters(event) {
  if (event.defaultPrevented || event.button !== 0 ||
      event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.target.closest("a.td-card, a.td-next, a.td-ref");
  if (!link || link.origin !== location.origin || link.pathname.startsWith(`/r/${S.mounted.ctx.repository}/`)) return;
  event.preventDefault();
  if (S.answer && !S.answer.leave()) return;
  const todoFilters = filtersOf(S.origin);
  if (S.mounted.ctx.route.todo) history.replaceState({ todoFilters }, "");
  history.pushState({ todoFilters }, "", link.href);
  location.reload();
}

function drawNext() {
  const nav = S.page?.querySelector(".td-navigation");
  if (!nav) return;
  const current = nav.querySelector(".td-next");
  const index = S.queue.findIndex((item) => item.repository === S.mounted.ctx.repository && item.todo.id === S.doc.todo.id);
  const next = S.queue[index + 1] ?? S.queue[0];
  if (!next || (index === 0 && S.queue.length === 1)) {
    current?.remove();
    return;
  }
  const link = current || document.createElement("a");
  link.className = "td-next";
  link.href = S.mounted.ctx.href(todoPath(next.repository, next.todo.id));
  link.replaceChildren("次の未回答 ", next.todo.id, " →");
  if (!current) nav.append(link);
}

// The summary this task belongs to, and its place in it.
function drawMembership() {
  const slot = S.page?.querySelector(".td-member");
  if (!slot || !S.doc?.todo) return;
  const { ctx } = S.mounted;
  slot.innerHTML = membership(S.summaries, ctx.repository, S.doc.todo.id).map(({ summary, number }) =>
    `<p>${ic("layers")}まとめ「${esc(summary.title)}」の ${number}番目 <small>残り ${summary.remaining}／${summary.total}</small></p>`).join("");
}

async function refreshNext(force = false) {
  if ((document.hidden && !force) || !S.mounted?.ctx.route.todo || (S.nextPending && !force)) return;
  const request = ++S.nextRequest;
  S.nextPending = true;
  const { ctx } = S.mounted;
  try {
    const doc = selectedTasks(await readList(), ctx.projection.keys);
    if (request !== S.nextRequest) return;
    const partial = doc.repositories?.some((row) =>
      row.status === "unreadable" || row.invalid_files?.length || row.conflict_copies?.length);
    S.queue = partial ? [] : turns(doc, S.origin, groupKeys(ctx)).unanswered.filter(item => !item.derived?.record_error);
    S.summaries = doc.summaries || [];
  } catch {
    if (request !== S.nextRequest) return;
    S.queue = [];
  }
  S.nextPending = false;
  drawNext();
  drawMembership();
}

async function load(ctx, request) {
  const repo = ctx.repository;
  try {
    const doc = ctx.route.todo ? await api.todo(repo, ctx.route.todo) : await readList();
    if (S.request !== request) return;
    if (S.answer?.observe(doc)) return;
    S.doc = doc;
    S.error = null;
  } catch (error) {
    if (S.request !== request) return;
    if (S.answer?.observe(null)) return;
    S.doc = null;
    S.error = { message: error.message, code: error.body?.error?.code, status: error.status, next: error.body?.error?.next_steps || [] };
  }
  if (S.mounted) draw(S.mounted.root, S.mounted.ctx);
}

function reload(ctx, force = false) {
  if (S.answer?.busy) return;
  const request = ++S.request;
  if (ctx.route.todo) refreshNext(force);
  S.loading = load(ctx, request).finally(() => {
    if (request === S.request) S.loading = null;
  });
  return S.loading;
}

// The list watches the combined revision itself; one task is read again on every tick.
async function tick(event) {
  const mounted = S.mounted;
  if (!mounted || document.hidden) return;
  if (mounted.ctx.route.todo) {
    const force = event?.type === "visibilitychange";
    if (S.loading && !force) return refreshNext();
    return reload(mounted.ctx, force);
  }
  if (S.loading) return;
  try {
    const { revision } = await api.todosRevision();
    if (mounted !== S.mounted) return;
    if (revision !== S.revision) {
      S.revision = revision;
      await reload(mounted.ctx);
    }
  } catch {
    // keep the last list; the next tick tries again
  }
}

// --- Parts ---------------------------------------------------------------------------------------------------

function kindBadge(item) {
  const kind = displayKind(item);
  return `<span class="sd-badge" data-kind="${kind}">${KIND_WORDS[kind]}</span>${item.derived?.legacy_checklist ? '<span class="sd-badge">旧形式の束</span>' : ""}`;
}

function dueBadge(todo, derived, now) {
  const absolute = ["done", "cancelled", "answered"].includes(todo.status) || derived?.effective_status === "snoozed";
  const { text, tone } = dueWords(todo.due, { overdue: derived?.overdue, closed: absolute }, now);
  const mark = tone === "danger" ? ic("alert") : ic("clock");
  return `<span class="td-due" data-tone="${tone}">${mark}<span>${esc(text)}</span></span>`;
}

const scopeLink = (ctx, repository, scopeId) =>
  repository
    ? `<a class="ds-docid" data-nav href="${esc(ctx.href(scopePath(repository, scopeId)))}">${esc(scopeId)}</a>`
    : `<span class="ds-docid">${esc(scopeId)}</span>`;

function titleOnly(todo) {
  return !todo.body?.trim() && !todo.options?.length && !todo.recommendation;
}

function stateOf(item) {
  if (item.derived?.record_error) return "記録に異常";
  const key = groupOf(item);
  if (key === "closed") return STATUS_WORDS[item.todo.status];
  return { pending: "回答済み・回収待ち", collected: "回収済み・対応中", snoozed: "延期中", unknown: "状態不明" }[key] ?? "未回答";
}

function card(item, ctx, now) {
  const todo = item.todo || {};
  const derived = item.derived || {};
  const blocks = todo.scopes?.blocks || [];
  const counts = derived.subtask_counts || { open: 0, total: 0 };
  const meta = [];
  meta.push(`<span class="td-repo">${ic("folder")}${esc(repoName(item.repository))}</span>`);
  meta.push(`<span class="ds-docid">${esc(todo.id)}</span>`);
  if (blocks.length) meta.push(`<span class="td-blocks" title="これが終わるまで進められない Scope">${ic("person")}止める ${blocks.map((id) => `<span class="ds-docid">${esc(id)}</span>`).join(" ")}</span>`);
  if (counts.total) meta.push(`<span>${ic("check")}残り ${esc(counts.open)}／${esc(counts.total)}</span>`);
  for (const tag of todo.tags || []) meta.push(`<span class="td-tag">#${esc(tag)}</span>`);
  const recommended = todo.options?.find((option) => option.key === todo.recommendation?.key);
  if (recommended && !derived.record_error) meta.push(`<span class="td-rec">${ic("sparkle")}推奨 ${esc(recommended.key)}（${esc(recommended.text)}）</span>`);
  if (titleOnly(todo)) meta.push("<span>本文なし（題だけ）</span>");
  const event = todo.history?.findLast(answerEvent);
  const again = derived.answer_state === "reasked" ? askedAgain(todo) : null;
  meta.push(`<span>${esc(stateOf(item))}</span>`);
  if (event) meta.push(`<span>${esc(ACTION_WORDS[event.action])} ${esc(localTime(event.at))} ${esc(event.by ?? "")}</span>`);
  return (
    `<a class="td-card" data-nav data-overdue="${derived.overdue ? 1 : 0}" data-status="${esc(derived.effective_status)}" data-id="${esc(todo.id)}" href="${esc(ctx.href(todoPath(item.repository, todo.id)))}">` +
    `<span class="td-card__r1">${kindBadge(item)}<span class="td-card__ttl">${esc(todo.title)}</span></span>` +
    (again ? `<span class="td-card__again">${esc(again.note)}</span>` : "") +
    `<span class="td-card__meta">${meta.join("")}</span>${dueBadge(todo, derived, now)}` +
    `</a>`
  );
}

function rowProblems(rows) {
  const notes = [];
  for (const row of rows || []) {
    const name = esc(repoName(row.repository));
    if (row.status === "unreadable") {
      notes.push(
        `<div class="sd-callout" data-tone="warning" data-code="todos-unreadable">${ic("alert")}<div><p class="sd-callout__title">${name}：人のタスクが読めない</p><p>${esc(row.problem?.message ?? "")}${row.problem?.next_step ? ` 次の1手：<code>${esc(row.problem.next_step)}</code>` : ""}</p></div></div>`,
      );
    }
    const broken = [...(row.invalid_files || []), ...(row.conflict_copies || [])];
    if (broken.length) {
      notes.push(
        `<div class="sd-callout" data-tone="warning" data-code="todos-invalid">${ic("alert")}<div><p class="sd-callout__title">${name}：読めない記録・衝突の写し ${broken.length}件（一覧に入れていない）</p><p>${broken.map((path) => `<code>${esc(path)}</code>`).join("、")} 次の1手：<code>spec-dock todo check</code></p></div></div>`,
      );
    }
  }
  return notes.join("");
}

// One summary: what is left of it, what comes next, and its entries in order when opened. A task of a repository
// that is not shown stays plain text.
function summaryRow(summary, ctx, now, shown) {
  const { keys } = ctx.projection;
  const ref = (entry) => {
    const name = esc(entry.title ?? "");
    const id = `<span class="ds-docid">${esc(entry.id)}</span>`;
    return keys.has(entry.repo) && entry.id.startsWith("t-") && entry.status !== "unknown"
      ? `<a class="td-ref" data-nav href="${esc(ctx.href(todoPath(entry.repo, entry.id)))}">${name} ${id}</a>`
      : `<span>${name} ${id}</span>`;
  };
  const words = { open: "未完", done: "完了", cancelled: "取り消し", unknown: "読めない" };
  const rows = (entries) => `<ol class="td-sum__list">${entries.map((entry) => {
    const child = shown.get(summaryKey(entry));
    return `<li data-status="${esc(entry.status)}"><b>${entry.number}</b><div>${ref(entry)} <small>${words[entry.status] ?? ""}・${esc(repoName(entry.repo))}${entry.due && entry.status === "open" ? `・${esc(dueWords(entry.due, {}, now).text)}` : ""}</small>${child ? rows(child.entries) : ""}</div></li>`;
  }).join("")}</ol>`;
  const next = summary.closed ? "すべて終わった" : summary.next.length ? `次 ${summary.next.map(ref).join("、")}` : "次を決められない（読めない項目がある）";
  const due = summary.due && !summary.closed ? dueWords(summary.due, { overdue: Date.parse(summary.due) < now }, now) : null;
  const key = summaryKey(summary);
  return `<details class="td-sum" data-summary="${esc(key)}"${S.opened.has(key) ? " open" : ""}><summary>${ic("chevronRight")}<span class="td-sum__ttl">${esc(summary.title)}</span><span class="td-sum__left">残り <b>${summary.remaining}</b>／${summary.total}</span>${due ? `<span class="td-due" data-tone="${due.tone}">${ic(due.tone === "danger" ? "alert" : "clock")}${esc(due.text)}</span>` : ""}<span class="td-sum__next">${next}</span></summary>` +
    `<p class="td-sum__why">${esc(summary.purpose)}</p>${rows(summary.entries)}</details>`;
}

function summariesView(doc, ctx, options, now) {
  if (options.kind || options.tag) return "";
  const { top, all } = summaryBlocks(doc.summaries, ctx.projection.keys, options.closed);
  if (!top.length) return "";
  return `<section class="td-sums" aria-label="まとめ"><h2 class="td-turn">まとめ <small>順番に進めるもの ${top.length}件</small></h2>${top.map((summary) => summaryRow(summary, ctx, now, all)).join("")}</section>`;
}

function controls(ctx, items, options) {
  const path = ctx.route.path;
  const link = (name, value, label, on) => `<a role="button" data-nav href="${esc(ctx.href(withParam(path, name, on ? null : value)))}" aria-pressed="${on}">${label}</a>`;
  const seg = (value, label) => `<button type="button" data-order="${value}" aria-pressed="${order === value}">${label}</button>`;
  const orderSeg = `<span class="sd-seg" role="group" aria-label="並べ方">${seg("urgency", "急ぎ順")}${seg("repository", "リポジトリごと")}</span>`;
  const kinds = kindsOf(items);
  const kindSeg = kinds.length > 1 || options.kind
    ? `<span class="sd-seg" role="group" aria-label="種類"><a role="button" data-nav href="${esc(ctx.href(withParam(path, "kind", null)))}" aria-pressed="${!options.kind}">すべて</a>${kinds.map((kind) => link("kind", kind, esc(KIND_WORDS[kind]), options.kind === kind)).join("")}</span>`
    : "";
  const tags = tagsOf(items);
  const tagList = tags.length
    ? `<span class="td-tags" role="group" aria-label="タグ">${tags.map((tag) => link("tag", tag, `#${esc(tag)}`, options.tag === tag)).join("")}</span>`
    : "";
  const toggle = `<a class="sd-toggle" role="switch" aria-checked="${options.closed}" data-nav href="${esc(ctx.href(withParam(path, "closed", !options.closed)))}"><span class="sd-toggle__box">${options.closed ? ic("check") : ""}</span>延期中と閉じたものも</a>`;
  return `<div class="sd-ctl">${orderSeg}${kindSeg}${tagList}${toggle}</div>`;
}

function listView(ctx) {
  const doc = selectedTasks(S.doc, ctx.projection.keys);
  const options = todoOptions(ctx.route.params);
  const all = doc.items || [];
  const { human, agent, other, unanswered, counts } = turns(doc, options, groupKeys(ctx));
  const rows = doc.repositories || [];
  const failed = rows.length && rows.every((row) => row.status === "unreadable");
  const now = Date.parse(doc.generated_at);
  const pending = agent.find((group) => group.key === "pending")?.items.length || 0;
  const total = agent.reduce((n, group) => n + group.items.length, 0);
  const count = (n, icon, label, note) =>
    `<div><b>${n}</b><span>${ic(icon)}${label}</span><small>${note}</small></div>`;
  const strip = `<div class="td-counts">` +
    count(unanswered.length, "person", "あなたの番（未回答）", `24時間以内 ${counts.soon}件`) +
    count(counts.overdue, "alert", "期限切れ", counts.longest ? `最長超過 ${counts.longest}` : "") +
    count(counts.blocking, "person", "仕事を止めている", `止まる Scope ${counts.scopes}件`) +
    count(total, "check", "エージェントの番", `回収待ち ${pending}件・対応中 ${total - pending}件`) + "</div>";
  const sections = (groups) => groups.map((group) =>
    `<section class="td-group" data-group="${esc(group.key)}"${group.repository ? ` data-repo="${esc(group.repository)}"` : ""} aria-label="${esc(group.label)}"><h3 class="td-group__head">${group.key === "today" ? ic("alert") : group.repository ? ic("folder") : ""}${esc(group.label)}<b>${group.items.length}</b><small>${esc(group.note)}</small></h3>` +
    `<div class="td-list">${group.items.map((item) => card(item, ctx, now)).join("")}</div></section>`,
  ).join("");
  return (
    `<div class="sd-page-head"><h1>人のタスク</h1></div>` +
    rowProblems(rows) + (failed ? "" : strip) + controls(ctx, all, options) + (failed ? "" : summariesView(doc, ctx, options, now)) +
    (failed ? "" :
      `<h2 class="td-turn">あなたの番 <small>未回答 ${unanswered.length}件</small></h2>` + sections(human) +
      `<h2 class="td-turn">エージェントの番 <small>${total}件</small></h2>` + sections(agent) + sections(other))
  );
}

function kv(rows) {
  return `<dl class="sd-kv td-kv">${rows.filter(Boolean).map(([label, value]) => `<dt>${label}</dt><dd>${value}</dd>`).join("")}</dl>`;
}

// Kept identical in the classic sandbox script and the parent module (no shared script origin).
function material(value) {
  const decoded = value.replace(/&#(x[\da-f]+|\d+);|&amp;/gi, (_, n) => {
    if (!n) return "&";
    const code = Number(n.replace(/^x/i, "0x"));
    return code <= 0x10ffff ? String.fromCodePoint(code) : "\0";
  });
  if (
    /[\s\x00-\x1f\x7f-\x9f\\]|&(?:#|[a-z]+;)/i.test(decoded) ||
    !/^https?:\/\/[^/?#]+/i.test(decoded) ||
    /^https?:\/\/[^/?#]*@/i.test(decoded)
  )
    return null;
  try {
    const url = new URL(decoded);
    return ["http:", "https:"].includes(url.protocol) && url.hostname && !url.username && !url.password
      ? url.href
      : null;
  } catch {
    return null;
  }
}

function materialLink(value) {
  const href=material(value);
  return href ? `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">${ic("external")}${esc(value)}</a>` : `<span class="sd-mono">${esc(value)}</span>`;
}

function oneView(ctx) {
  const view = S.doc;
  const todo = view.todo || {};
  const derived = view.derived || {};
  const repo = view.repository || ctx.repository;
  const closed = todo.status === "done" || todo.status === "cancelled";
  const blocks = todo.scopes?.blocks || [];
  const related = todo.scopes?.related || [];
  const origin = todo.origin || {};
  const options = (todo.options || [])
    .map((option) => {
      const recommended = !derived.record_error && todo.recommendation?.key === option.key;
      const chosen = !derived.record_error && todo.resolution?.choice === option.key;
      const reason = recommended && todo.recommendation.reason
        ? `<span class="td-reason"><b>理由</b> ${esc(todo.recommendation.reason)}</span>`
        : "";
      return `<li data-recommended="${recommended ? 1 : 0}"><span class="ds-docid">${esc(option.key)}</span><span>${esc(option.text)}</span>${recommended ? `<span class="sd-badge" data-tone="accent">${ic("sparkle")}推奨</span>` : ""}${chosen ? `<span class="sd-badge" data-tone="ok">${ic("check")}選んだ</span>` : ""}${reason}</li>`;
    })
    .join("");
  const subtasks = (todo.subtasks || [])
    .map((item) => `<li data-status="${esc(item.status)}">${item.status === "open" ? `<span class="td-box"></span>` : `<span class="td-box" data-done="1">${ic("check")}</span>`}<span class="ds-docid">${esc(item.id)}</span><span>${esc(item.title)}</span>${item.status === "cancelled" ? `<span class="sd-badge">取り消し</span>` : ""}</li>`)
    .join("");
  const history = (todo.history || [])
    .filter(entry => !answerEvent(entry))
    .reverse()
    .map((entry) => `<li><span class="sd-muted">${esc(localTime(entry.at))}</span><b>${esc(ACTION_WORDS[entry.action] ?? entry.action)}</b>${entry.target ? `<span class="ds-docid">${esc(entry.target)}</span>` : ""}<span class="sd-muted">${esc(entry.by ?? "")}${entry.role ? `（${esc(entry.role)}）` : ""}</span>${entry.note ? `<span>${esc(entry.note)}</span>` : ""}${entry.fields?.length ? `<span class="sd-muted">${esc(entry.fields.join("、"))}</span>` : ""}</li>`)
    .join("");
  const resolution = todo.resolution;
  const record = resolution?.record ? materialLink(resolution.record) : "";
  const links = (todo.links || []).map(url=>`<li>${materialLink(url)}</li>`).join("");
  const state = stateOf(view);
  const back = `<a class="sd-back" data-nav href="${esc(ctx.href(listPath(S.origin)))}">${ic("chevronLeft")}人のタスクの一覧へ</a>`;
  return (
    `<nav class="td-navigation">${back}</nav>` +
    `<header class="td-cover" data-overdue="${derived.overdue ? 1 : 0}" data-status="${esc(todo.status)}">` +
    `<p class="td-cover__kicker">${kindBadge(view)}<span class="ds-docid">${esc(todo.id)}</span><span class="sd-muted">${esc(repoName(repo))}</span></p>` +
    `<h1 class="td-cover__title">${esc(todo.title)}</h1>` +
    `<div class="td-cover__tags"><span class="sd-badge" data-tone="${closed ? "" : "accent"}">${esc(state)}</span>${dueBadge(todo, derived)}${derived.blocking ? `<span class="sd-badge" data-tone="blocked">${ic("person")}Scope を止めている</span>` : ""}${derived.parent_closable ? `<span class="sd-badge" data-tone="ok">${ic("check")}サブタスクがすべて終わった</span>` : ""}</div>` +
    `</header><div class="td-member"></div>${answerQuestion(view)}` +
    `<div class="td-decision"><div class="td-reading">` +
    (titleOnly(todo) ? "<p>この問いには本文・選択肢・推奨がありません。</p>" : "") +
    (todo.body?.trim() ? `<h2 class="sd-sec">${ic("file")}本文</h2><div class="td-body"></div>` : "") +
    `</div><aside class="td-panel"><div class="td-saved" role="status"></div>${answerNotice(view)}` +
    (ctx.route.todo.includes(".") ? "" : answerNotification(view, S.saved)) +
    (options ? `<h2 class="sd-sec">${ic("question")}選択肢</h2><ul class="td-options">${options}</ul>` : "") +
    answerTargetProblem(view, ctx) +
    `<div class="td-answer"></div>${answerHistory(view)}</aside><!-- todo-answer --></div>` +
    kv([
      ["種類", KIND_WORDS[displayKind(view)]],
      ["状態", esc(state) + (todo.status === "snoozed" && todo.snooze_until ? `<span class="sd-muted">（${esc(localTime(todo.snooze_until))} まで）</span>` : "")],
      ["期限", dueBadge(todo, derived)],
      ["依頼者", `${esc(origin.by === "agent" ? "エージェント" : "人")}${origin.role ? `<span class="sd-muted">（${esc(origin.role)}）</span>` : ""}`],
      ["作られた", esc(localTime(todo.created_at))],
      todo.effort ? ["見込み", esc(todo.effort)] : null,
      todo.reply_to ? ["答える場所", esc(todo.reply_to)] : null,
      ["止めている Scope", blocks.length ? blocks.map((id) => scopeLink(ctx, repo, id)).join(" ") : `<span class="sd-muted">ない</span>`],
      ["関係する Scope", related.length ? related.map((id) => scopeLink(ctx, repo, id)).join(" ") : `<span class="sd-muted">ない</span>`],
      todo.tags?.length ? ["タグ", todo.tags.map((tag) => `<span class="td-tag">#${esc(tag)}</span>`).join(" ")] : null,
    ]) +
    (subtasks ? `<h2 class="sd-sec">${ic("check")}サブタスク<span class="sd-sec__aside">残り ${esc(derived.subtask_counts?.open ?? 0)}／${esc(derived.subtask_counts?.total ?? 0)}</span></h2><ul class="td-subtasks">${subtasks}</ul>` : "") +
    (resolution
      ? `<h2 class="sd-sec">${ic("checkCircle")}${derived.record_error ? "完了の記録（要確認）" : "答え"}</h2>${kv([
          ["閉じた", esc(localTime(resolution.at))],
          resolution.choice ? ["選んだもの", `<span class="ds-docid">${esc(resolution.choice)}</span>`] : null,
          resolution.note ? ["メモ", esc(resolution.note)] : null,
          record ? ["原文の記録", record] : null,
          ["閉じた人", `${esc(resolution.by ?? "")}${resolution.role ? `（${esc(resolution.role)}）` : ""}`],
        ])}`
      : "") +
    (links ? `<h2 class="sd-sec">${ic("link")}リンク</h2><ul class="td-links">${links}</ul>` : "") +
    (history ? `<h2 class="sd-sec">${ic("history")}経緯</h2><ul class="td-history">${history}</ul>` : "") +
    `<!-- todo-answer-dock -->`
  );
}

function errorView(ctx) {
  const error = S.error;
  const why = error.message; // plain text: emptyState() escapes it
  const text = ctx.route.todo
    ? error.status === 404
      ? `${ctx.route.todo} は、このリポジトリの人のタスクにありません（消されたか、ID の誤り）。`
      : `${ctx.route.todo} を読めませんでした（${why}）。`
    : `人のタスクを読めませんでした（${why}）。`;
  const next = error.next?.length ? `<p class="sd-note">次の1手：${error.next.map((step) => `<code>${esc(step)}</code>`).join("、")}</p>` : "";
  const back = ctx.route.todo ? `<a class="sd-back" data-nav href="${esc(ctx.href(listPath(S.origin)))}">${ic("chevronLeft")}人のタスクの一覧へ</a>` : "";
  return back + emptyState(text) + next;
}

// The original and recovery path must survive a missing frame module.
function mountBody(slot, source, theme) {
  const original = document.createElement("details");
  const title = document.createElement("summary");
  title.textContent = "本文の原文";
  const text = document.createElement("pre");
  text.textContent = source;
  original.append(title, text);

  slot.append(original);
  let released = false;
  let dispose;
  function fail() {
    if (released) return;
    released = true;
    slot.prepend("本文を表示できません。原文を確認してください。");
    original.open = true;
  }
  const timer = setTimeout(fail, 10000);
  import("./todos/frame.js").then((module) => {
    if (released || !slot.isConnected) return;
    clearTimeout(timer);
    dispose = module.mountBody(slot, source, original, theme);
  }).catch(fail);
  function release() {
    released = true;
    clearTimeout(timer);
    dispose?.();
  }
  release.theme = (next) => {
    theme = next;
    dispose?.theme(next);
  };
  return release;
}

function draw(root, ctx) {
  const detail = ctx.route.todo && S.doc ? JSON.stringify([S.key, ctx.route.path, S.doc]) : null;
  // A theme change recolours the kept frame; it never redraws the page or the answer form.
  S.release?.theme(themeOf(document, matchMedia));
  if (detail && detail === S.detail && root.firstElementChild === S.page) return;
  S.answer?.dispose();
  S.answer = null;
  const keepReading = detail && S.release && root.firstElementChild === S.page &&
    S.readingKey === S.key && S.source === S.doc.todo.body;
  if (!keepReading) {
    S.release?.();
    S.release = null;
  }
  S.detail = detail;
  let body;
  if (S.error) body = errorView(ctx);
  else if (!S.doc) body = `<p class="sd-muted" aria-busy="true">読み込んでいます…</p>`;
  else body = ctx.route.todo ? oneView(ctx) : listView(ctx);
  const scrollTop = root.scrollTop;
  const reading = keepReading && S.page.querySelector(".td-body");
  const bodyTop = reading && reading.getBoundingClientRect().top;
  const content = newTabLink(ctx) + body;
  if (keepReading) {
    // Replacing the iframe would interrupt diagram rendering and lose the reader's position.
    const template = document.createElement("template");
    template.innerHTML = content;
    const current = S.page.querySelector(".td-decision");
    const next = template.content.querySelector(".td-decision");
    while (current.previousSibling) current.previousSibling.remove();
    while (current.nextSibling) current.nextSibling.remove();
    while (next.previousSibling) current.before(template.content.firstChild);
    current.querySelector(".td-panel").replaceWith(next.querySelector(".td-panel"));
    next.remove();
    current.after(template.content);
  } else {
    root.innerHTML = `<div class="sd-page td-page">${content}</div>`;
    S.page = root.firstElementChild;
    S.page.addEventListener("click", carryFilters);
    S.page.addEventListener("click", ({ target }) => {
      const value = target.closest("[data-order]")?.dataset.order;
      if (!value || value === order) return;
      setOrder(value);
      draw(root, S.mounted.ctx);
      S.page.querySelector(`[data-order="${value}"]`)?.focus({ preventScroll: true });
    });
    S.page.addEventListener("toggle", ({ target }) => {
      const key = target.dataset.summary;
      if (key) S.opened[target.open ? "add" : "delete"](key);
    }, true);
  }
  drawNext();
  drawMembership();
  const slot = root.querySelector(".td-body");
  if (slot && !keepReading) {
    S.readingKey = S.key;
    S.source = S.doc.todo.body;
    S.release = mountBody(slot, S.source, themeOf(document, matchMedia));
  } else if (!slot) {
    S.readingKey = S.source = null;
  }
  // A save's message stays with its revision across rereads; a later revision drops it.
  const saved = S.page?.querySelector(".td-saved");
  if (saved && S.saved && S.saved.revision === S.doc?.revision) saved.textContent = S.saved.message;
  if (detail) {
    S.answer = mountAnswer(S.page, ctx, S.doc, {
      start() { S.request++; S.nextRequest++; S.loading = null; S.nextPending = false; },
      refresh() { reload(S.mounted.ctx, true); },
      replace(doc, draft, message, previous) {
        S.request++;
        S.loading = null;
        S.doc = doc;
        S.detail = null;
        if (message) S.saved = { revision: doc.revision, message, notification: doc.notification };
        draw(root, S.mounted.ctx);
        for (const copy of previous ?? []) S.answer?.keep(copy);
        if (draft != null) S.answer?.restore(draft);
        if (message) reload(S.mounted.ctx, true);
      },
    });
  }
  // A changed cover above the retained frame must not move the text under the reader.
  if (reading && bodyTop <= root.getBoundingClientRect().top) {
    root.scrollTop += reading.getBoundingClientRect().top - bodyTop;
  } else {
    root.scrollTop = scrollTop;
  }
}

function render(root, ctx) {
  const previous = S.mounted?.ctx.projection?.keys;
  S.mounted = { root, ctx };
  S.origin = ctx.route.todo ? detailOrigin() : todoOptions(ctx.route.params);
  const { keys } = ctx.projection;
  const changed = previous && (previous.size !== keys.size || [...keys].some((key) => !previous.has(key)));
  const key = ctx.route.todo ? `${keyOf(ctx)}|${listPath(S.origin)}` : keyOf(ctx);
  const revision = ctx.repository ? ctx.data?.revision ?? null : S.revision;
  if (key !== S.key) {
    root.scrollTop = 0;
    S.nextRequest++;
    S.queue = [];
    S.answer?.dispose();
    S.answer = null;
    S.saved = null;
    S.key = key;
    S.doc = null;
    S.error = null;
    S.revision = revision;
    reload(ctx, true);
  } else if (ctx.route.todo && changed) {
    S.queue = [];
    drawNext();
    refreshNext(true);
  } else if (ctx.repository && revision !== S.revision) {
    S.revision = revision; // the shell saw a new revision (a task written by the CLI, iss-00554 R-07)
    reload(ctx);
  }
  draw(root, ctx);
  if (!S.timer) {
    S.timer = setInterval(tick, REFRESH_MS);
    document.addEventListener("visibilitychange", tick);
  }
}

export default {
  id: "todos",
  title: "人のタスク",
  icon: "person",
  styles: ["/assets/views/_shared/parts.css", "/assets/views/todos.css"],
  render,
  leave() { return S.answer?.leave() ?? true; },
  dispose() {
    S.answer?.dispose();
    S.answer = null;
    clearInterval(S.timer);
    document.removeEventListener("visibilitychange", tick);
    S.nextRequest++;
    S.origin = null;
    S.queue = [];
    S.request++;
    S.release?.();
    S.readingKey = S.source = S.release = S.detail = S.page = S.loading = null;
    Object.assign(S, { key: null, doc: null, error: null, revision: null, timer: null, mounted: null });
  },
};

