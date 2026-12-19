// 全体の設定（`/settings`。iss-00821 D-01〜D-04）。登録した全リポジトリの「表示しない」を、CLI の
// `dashboard hide`/`show` と同じ印で切り替える。単独のタブだけで開き、埋め込みでは表も操作も出さない。
// 書き込みは行ごとに1回だけ送り、失敗や結果不明では自動で送り直さず、読み直すまで操作を止める。
import * as api from "../core/api.js";
import { ic } from "../core/ui.js";

const REFRESH_MS = 5000;
const REASONS = {
  config_hidden: "設定ファイルで表示しない値になっています。画面からは戻せません。",
  config_invalid: "設定ファイルを読めないか、clone ごとの値が食い違っています。画面からは変えられません。",
  ambiguous: "同じリポジトリの clone が2つ以上登録されています。画面からは変えられません。",
  repository_unknown: "リポジトリを判別できない登録です。画面からは変えられません。",
};

const S = { rows: null, error: null, blocked: null, sending: null, loading: null, root: null, ctx: null, timer: null, focus: null };

function load() {
  if (S.loading) return S.loading;
  S.loading = api.settings().then(
    (document) => {
      S.rows = document.repositories;
      S.error = null;
    },
    () => {
      S.error = S.rows ? "全体の設定を読み直せません。前回の表を表示しています。" : "全体の設定を読めませんでした。";
    },
  ).finally(() => {
    S.loading = null;
    draw();
  });
  return S.loading;
}

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("data-") || key.startsWith("aria-")) node.setAttribute(key, value);
    else node[key] = value;
  }
  node.append(...children.filter(Boolean));
  return node;
}

function icon(name) {
  const span = el("span", { class: "st-icon", "aria-hidden": "true" });
  span.innerHTML = ic(name); // a fixed shape from ui.js, never data
  return span;
}

async function change(row, hidden) {
  if (S.sending || S.blocked) return;
  S.sending = row.repository;
  if (S.root?.contains(document.activeElement)) S.focus = row.repository; // the disabled box loses focus meanwhile
  draw();
  try {
    const answer = await api.setHidden(row.repository, hidden, row.revision);
    S.rows = S.rows.map((item) => (item.repository === row.repository ? answer.repository : item));
    S.sending = null;
    draw();
    await load();
    S.ctx?.reloadListing?.();
  } catch (error) {
    S.sending = null;
    S.error = null; // this write's warning replaces an older read warning
    S.blocked = error.status === 409
      ? "ほかの場所で状態が変わったため、変更しませんでした。読み直して現在の状態を確かめてから操作してください。"
      : "変更を確認できませんでした。反映されたかどうかは分かりません。読み直して現在の状態を確かめてから操作してください。";
    draw();
  }
}

async function reread() {
  await load();
  if (!S.error) S.blocked = null;
  draw();
  S.ctx?.reloadListing?.();
}

function warning(text) {
  const box = el("div", { class: "notice st-warning", "data-level": "warning", role: "alert" }, el("p", { text }));
  box.append(el("button", { type: "button", class: "st-reread", text: "読み直す", onclick: reread }));
  return box;
}

function rowNode(row) {
  const name = row.repository ? row.repository.split("/").slice(1).join("/") : "（リポジトリを判別できない登録）";
  const box = el("input", {
    type: "checkbox",
    checked: !!row.hidden,
    disabled: row.locked || !!S.sending || !!S.blocked,
    "aria-label": `${name}を表示しない`,
  });
  if (row.repository) box.dataset.repo = row.repository;
  box.onchange = () => {
    box.checked = !box.checked; // the table changes only from the server's answer
    change(row, !row.hidden);
  };
  const state = el("td", { class: "st-state" });
  if (row.hidden) state.append(el("span", { class: "st-tag", text: "表示しない" }));
  if (S.sending === row.repository) state.append(el("span", { class: "st-tag", "data-sending": "1", text: "送信中" }));
  if (row.locked) {
    state.append(icon("lock"), el("span", { class: "st-reason", text: REASONS[row.reason] || REASONS.config_invalid }));
  }
  const tr = el(
    "tr",
    { "data-hidden": String(!!row.hidden), "data-locked": String(!!row.locked) },
    el("td", { class: "st-check" }, box),
    el("td", { class: "st-name" }, el("span", { text: name })),
    state,
  );
  if (row.repository) tr.dataset.repo = row.repository;
  return tr;
}

function draw() {
  const { root, ctx } = S;
  if (!root || !ctx) return;
  const focused = root.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = focused?.dataset?.repo || (S.blocked ? null : S.focus);
  const focusReread = focused?.classList?.contains("st-reread") || (S.blocked && S.focus);
  const page = el("section", { class: "st-page" }, el("h1", { text: "全体の設定" }));
  if (!ctx.standalone) {
    page.append(el("p", { class: "st-note", text: "全体の設定は、埋め込みではなく単独のタブで開いてください。" }));
    root.replaceChildren(page);
    return;
  }
  page.append(
    el("h2", { text: "リポジトリを表示しない" }),
    el("p", {
      class: "st-note",
      text: "「表示しない」にしたリポジトリは、このPCのダッシュボードを開くすべてのブラウザーで、切り替え・絞り込み・並べ替えと横断の画面から消えます。外すまで消えたままです。登録と同期は続きます。",
    }),
  );
  if (S.error || S.blocked) page.append(warning(S.error || S.blocked)); // a failed read first: it is why the table may be old
  if (S.rows) {
    const body = el("tbody", {}, ...S.rows.map(rowNode));
    const table = el(
      "table",
      { class: "st-table" },
      el("thead", {}, el("tr", {}, el("th", { text: "表示しない" }), el("th", { text: "リポジトリ" }), el("th", { text: "状態" }))),
      body,
    );
    page.append(S.rows.length ? table : el("p", { class: "st-note", text: "登録したリポジトリはありません。" }));
  } else if (!S.error) {
    page.append(el("p", { class: "st-note", text: "読み込み中…" }));
  }
  root.replaceChildren(page);
  const next = focusKey ? root.querySelector(`input[data-repo="${CSS.escape(focusKey)}"]`) : focusReread ? root.querySelector(".st-reread") : null;
  if (next && !next.disabled) {
    next.focus({ preventScroll: true });
    S.focus = null;
  }
}

function tick() {
  if (document.hidden || S.sending || S.blocked || S.loading) return;
  load();
}

export default {
  id: "settings",
  title: "全体の設定",
  icon: "gear",
  styles: ["/assets/views/settings.css"],
  render(root, ctx) {
    S.root = root;
    S.ctx = ctx;
    if (!ctx.standalone) {
      draw();
      return;
    }
    if (!S.timer) {
      S.timer = setInterval(tick, REFRESH_MS);
      document.addEventListener("visibilitychange", tick);
      load();
    }
    draw();
  },
  dispose() {
    clearInterval(S.timer);
    document.removeEventListener("visibilitychange", tick);
    S.timer = null;
    S.root = null;
  },
};
