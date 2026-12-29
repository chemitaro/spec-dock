// Pure helpers of the human-task screens (iss-00554 D-05). No DOM here, so node can test them
// (tests/unit/infra/test_dashboard_todos_js.py). The server decides every state (`derived`) and the order
// (epic-00547 D-08); these helpers only group, filter and put them into words.
import { esc } from "../../core/ui.js";

export const GROUPS = [
  ["today", "今日まで・仕事が止まっている", "今日が期限か、開いた Scope を止めている"],
  ["week", "今週", "6日後までに期限が来る"],
  ["later", "急がない", ""],
  ["pending", "回答済み・回収待ち", ""],
  ["collected", "回収済み・対応中", ""],
  ["snoozed", "延期中", "延期の終わりまで隠している"],
  ["closed", "閉じた", "完了か取り消し（新しい順）"],
  ["unknown", "状態を確認できません", "回答順の対象外"],
];

export const KIND_WORDS = { decide: "決める", check: "確認", work: "作業" };
const KIND_OF = new Map(Object.entries(KIND_WORDS).map(([key, word]) => [word, key]));
const OLD_KINDS = ["operate", "act", "todo", "checklist"]; // record kinds in links of earlier versions: work
export const displayKind = (item) => KIND_OF.get(item?.derived?.display_group) ?? "work";

export const STATUS_WORDS = { snoozed: "延期中", done: "完了", cancelled: "取り消し" };
export const ACTION_WORDS = {
  added: "登録",
  answered: "回答",
  answer_edited: "回答の訂正",
  answer_collected: "回答の回収",
  reasked: "聞き直し",
  updated: "更新",
  done: "完了",
  snoozed: "延期",
  cancelled: "取り消し",
  reopened: "開き直し",
  // the record's action names (domain/todo_record.ACTIONS)
  subtask_added: "サブタスクの追加",
  subtask_done: "サブタスクの完了",
  subtask_cancelled: "サブタスクの取り消し",
  subtask_reopened: "サブタスクの開き直し",
  subtask_updated: "サブタスクの更新",
};

// The group of one list item, from the server's derived states.
export function groupOf(item) {
  const view = item?.derived || {};
  const status = view.record_error === "TODO_REASK_CLOSED" ? view.effective_status : item?.todo?.status;
  if (status === "done" || status === "cancelled") return "closed";
  if (view.effective_status === "snoozed") return "snoozed";
  let answer = view.answer_state;
  if (answer === undefined && !item.todo?.history?.some(
    (entry) => ["answered", "answer_edited", "answer_collected", "reasked"].includes(entry.action),
  )) answer = "none";
  if (status === "answered" && view.effective_status === "answered" && answer === "pending") return "pending";
  if (!["open", "snoozed"].includes(status) || view.effective_status !== "open") return "unknown";
  if (answer === "collected") return "collected";
  if (!["none", "reasked"].includes(answer)) return "unknown";
  return { "今日まで・仕事が止まっている": "today", 今週: "week" }[view.list_group] ?? "later";
}

// The question of the round that is still open: asked again after the last collection, until the next one or the close.
export function askedAgain(todo) {
  if (!["open", "answered"].includes(todo?.status)) return null;
  const last = todo.history?.findLast((entry) => ["answer_collected", "reasked"].includes(entry.action));
  return last?.action === "reasked" ? last : null;
}

// Items in their groups, keeping the server's order inside each group; empty groups are left out.
export function groupItems(items) {
  const found = new Map(GROUPS.map(([key]) => [key, []]));
  for (const item of items || []) found.get(groupOf(item)).push(item);
  return GROUPS.filter(([key]) => found.get(key).length).map(([key, label, note]) => ({ key, label, note, items: found.get(key) }));
}

export const humanGroups = new Set(["today", "week", "later"]);

// Keep repository diagnostics and tasks in the same cross-repository selection.
export function selectedTasks(doc, keys) {
  if (!keys) return doc;
  const included = (row) => keys.has(row.repository);
  return { ...doc, items: (doc.items || []).filter(included), repositories: (doc.repositories || []).filter(included) };
}

// `keys` (the shared repository order) groups the person's tasks by repository, most urgent first inside each.
export function turns(doc, options, keys = null) {
  const groups = groupItems(applyFilters(doc.items, options))
    .filter(({ key }) => options.closed || !["closed", "snoozed"].includes(key));
  let human = groups.filter(({ key }) => humanGroups.has(key));
  const agent = groups.filter(({ key }) => key === "pending" || key === "collected");
  const other = groups.filter((group) => !human.includes(group) && !agent.includes(group));
  if (keys) {
    const items = human.flatMap((group) => group.items);
    human = keys.map((repository) => ({ key: "repository", repository, label: repoName(repository), note: "",
      items: items.filter((item) => item.repository === repository) })).filter((group) => group.items.length);
  }
  const unanswered = human.flatMap((group) => group.items);
  const scopes = new Set();
  const counts = { overdue: 0, soon: 0, blocking: 0, scopes: 0, longest: "" };
  let earliest = Infinity;
  for (const { repository, todo, derived } of unanswered) {
    if (derived.overdue) {
      counts.overdue++;
      const due = Date.parse(todo.due);
      if (Number.isFinite(due)) earliest = Math.min(earliest, due);
    }
    if (derived.due_soon) counts.soon++;
    if (derived.blocking) counts.blocking++;
    for (const id of todo.scopes?.blocks || []) scopes.add(JSON.stringify([repository, id]));
  }
  counts.scopes = scopes.size;
  const elapsed = Date.parse(doc.generated_at) - earliest;
  if (elapsed > 0) counts.longest = span(elapsed);
  return { groups, human, agent, other, unanswered, counts };
}

// Filters in the query string (Epic R-17): tag, kind and closed=1 (snoozed and closed tasks too).
export function todoOptions(params) {
  const kind = params.get("kind") || "";
  return {
    tag: params.get("tag") || "",
    kind: KIND_WORDS[kind] ? kind : OLD_KINDS.includes(kind) ? "work" : "",
    closed: params.get("closed") === "1",
  };
}

export function applyFilters(items, options) {
  return (items || []).filter((item) => {
    const todo = item.todo || {};
    if (options.kind && displayKind(item) !== options.kind) return false;
    if (options.tag && !(todo.tags || []).includes(options.tag)) return false;
    return true;
  });
}

export const tagsOf = (items) => [...new Set((items || []).flatMap((item) => item.todo?.tags || []))].sort();
export const kindsOf = (items) => Object.keys(KIND_WORDS).filter((kind) => (items || []).some((item) => displayKind(item) === kind));

// "owner/name" of "github.com/owner/name" (and the host when it is not github.com).
export function repoName(key) {
  const parts = String(key || "").split("/");
  return parts[0] === "github.com" ? parts.slice(1).join("/") : parts.join("/");
}

function span(ms) {
  const minutes = Math.max(1, Math.round(Math.abs(ms) / 60000));
  if (minutes < 60) return `${minutes}分`;
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return `${hours}時間`;
  return `${Math.floor(hours / 24)}日`;
}

const pad = (value) => String(value).padStart(2, "0");
export function localTime(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return `${date.getMonth() + 1}月${date.getDate()}日 ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

// The due in words: overdue says by how much (Epic R-11: color, mark and words), otherwise how long is left.
export function dueWords(due, { overdue = false, closed = false } = {}, now = Date.now()) {
  if (!due) return { text: "期限なし", tone: "" };
  const at = new Date(due).getTime();
  if (Number.isNaN(at)) return { text: String(due), tone: "" };
  if (closed || (!overdue && at < now)) return { text: `期限 ${localTime(due)}`, tone: "" };
  if (overdue) return { text: `期限切れ（${span(now - at)}超過）`, tone: "danger" };
  const left = at - now;
  if (left <= 24 * 3600 * 1000) return { text: `あと${span(left)}（${localTime(due)}）`, tone: "warning" };
  return { text: `${localTime(due)} まで`, tone: "" };
}

// --- Summaries (docs/todo-summary.md) ---------------------------------------------------------------------------
export const summaryKey = ({ repo, id }) => `${repo}#${id}`;

// The summaries that touch a shown repository. A summary inside another is drawn in its parent's row.
export function blocks(summaries, keys, closed) {
  const all = new Map((summaries || []).map((summary) => [summaryKey(summary), summary]));
  const touches = (summary) => keys.has(summary.repo) || summary.entries.some((entry) => keys.has(entry.repo));
  const shown = [...all.values()].filter((summary) => (closed || !summary.closed) && touches(summary));
  const inner = new Set(shown.flatMap((summary) => summary.entries.map(summaryKey)));
  return { top: shown.filter((summary) => !inner.has(summaryKey(summary))), all };
}

export function membership(summaries, repository, id) {
  return (summaries || []).flatMap((summary) => summary.entries
    .filter((entry) => entry.repo === repository && entry.id === id)
    .map(({ number }) => ({ summary, number })));
}

// A query parameter set on a path (value "" or null removes it); embed=1 is kept as is.
export function withParam(path, name, value) {
  const url = new URL(path, "http://x");
  if (value === null || value === "" || value === false) url.searchParams.delete(name);
  else url.searchParams.set(name, value === true ? "1" : String(value));
  const query = url.searchParams.toString();
  return url.pathname + (query ? `?${query}` : "");
}

// The words for one answer notification (iss-00832 D-03). Anything else, a missing field included, is unknown.
const NOTIFICATION_WORDS = new Map([
  ["sender_not_configured", "未送信（送信元未設定）"],
  ["sender_invalid", "未送信（送信元設定を確認）"],
  ["accepted", "Orca が通知を受け付けました"],
  ["no_target", "宛先なし"],
  ["unsupported", "宛先が対象外"],
  ["missing", "Orca なし"],
  ["launch_error", "起動失敗"],
  ["rejected", "送信失敗"],
  ["timeout", "時間切れ・送達不明"],
  // The person's own notification command. Its acceptance says nothing about the agent, so it is not `accepted`.
  ["command_accepted", "通知コマンドが受け付けました（担当への到達は未確認）"],
  ["command_failed", "通知コマンドが失敗しました"],
  ["command_timeout", "通知コマンドが時間切れ（結果不明）"],
]);

export function notificationWords(notification) {
  const status = notification && typeof notification === "object" ? notification.status : null;
  const text = NOTIFICATION_WORDS.get(status) ?? "通知結果不明";
  return { text, accepted: status === "accepted" };
}

// Why the server cannot read an agent's address from the task (`reply_target_problem`); null when it named no problem.
const TARGET_PROBLEMS = new Map([
  ["no_target", "担当の宛先が登録されていません。"],
  ["unsupported", "登録された宛先を、担当の宛先として読み取れません。"],
]);

export function targetProblemWords(problem) {
  return TARGET_PROBLEMS.get(problem) ?? null;
}
