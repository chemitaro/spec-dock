import { answer } from "../../core/api.js";
import { esc } from "../../core/ui.js";
import { todoPath } from "../../core/route.js";
import { askedAgain, groupOf, humanGroups, localTime, notificationWords, targetProblemWords } from "./logic.js";

function validRevision(value) {
  return typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
}

function mode(doc, ctx) {
  if (!doc?.todo || doc.derived?.record_error || doc.repository !== ctx.repository || doc.todo.id !== ctx.route.todo.toLowerCase() ||
      !/^t-[0-9a-hjkmnp-tv-z]{4}$/.test(doc.todo.id) || !validRevision(doc.revision) ||
      !Array.isArray(doc.todo.history) || !doc.derived || !doc.derived.answer_state) return null;
  if (doc.warnings_detail?.some(w => w.code === "TODO_CONFLICT_COPY")) return null;
  const group = groupOf(doc);
  const event = doc.todo.history[doc.derived.answer_index];
  const last = doc.todo.history.findLast(answerEvent);
  if (group === "pending" && event !== last) return null;
  if (group === "collected" && (last?.action !== "answer_collected" ||
      last.collection_id !== doc.derived.collection_id)) return null;
  if (doc.derived.answer_state === "none" && last) return null;
  if (doc.derived.answer_state === "reasked" && last?.action !== "reasked") return null;
  if (group === "pending" && ["answered", "answer_edited"].includes(event?.action) &&
      typeof event.note === "string") return "訂正";
  if (group === "collected" && event && doc.derived.collection_id) return "追記";
  if (humanGroups.has(group)) return "回答";
  return null;
}

const timesAsked = (doc) => doc.todo.history.filter((entry) => entry.action === "reasked").length;

function button(label, className) {
  const el = document.createElement("button");
  el.type = "button";
  el.className = className;
  el.textContent = label;
  return el;
}

function choice(option) {
  return `${option.key}（${option.text}）`.replace(/\r\n?|\n/g, " ");
}

function confirmed(doc, ctx, previous, text) {
  const event = doc?.todo?.history?.at(-1);
  return doc?.repository === ctx.repository && doc.todo?.id === ctx.route.todo.toLowerCase() &&
    validRevision(doc.revision) && previous.revision !== doc.revision &&
    doc.todo.status === "answered" && doc.derived?.answer_state === "pending" &&
    doc.derived.answer_index === previous.todo.history.length &&
    doc.todo.history.length === previous.todo.history.length + 1 &&
    event?.action === (previous.derived.answer_state === "pending" ? "answer_edited" : "answered") &&
    event.by === "human" && event.note === text && doc.todo.resolution === null &&
    doc.derived.effective_status === "answered" &&
    /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(event.at);
}

// Each instance owns exactly one mounted parent and the revision its user read.
export function mountAnswer(page, ctx, doc, hooks) {
  const panel = page.querySelector(".td-panel");
  const slot = panel.querySelector(".td-answer");
  if (doc.derived?.record_error) return null;
  if (window.top !== window.self || ctx.route.params.has("embed") || ctx.route.todo.includes(".")) {
    const path = todoPath(ctx.repository, ctx.route.todo.split(".")[0]);
    slot.innerHTML = `<a href="${esc(path)}" target="_blank" rel="noopener">親の詳細を別タブで開いて答える</a>`;
    return null;
  }
  if (doc.warnings_detail?.some(w => w.code === "TODO_CONFLICT_COPY")) {
    slot.textContent = "衝突の写しがあります。todo check で両方を確認して統合後に開き直してください。";
    return null;
  }
  const label = mode(doc, ctx);
  if (!label) return null;
  slot.innerHTML = `<label for="td-answer">${label}</label><textarea id="td-answer" rows="5"></textarea>
    <small>Enter は改行です。送信はボタンを押したときだけです。秘密情報は書かないでください。回答は GitHub のリポジトリの公開範囲で共有され、訂正前の文も履歴に残ります。</small>
    <div role="status"></div><div class="td-compare"></div>`;
  const input = slot.querySelector("textarea");
  const notice = slot.querySelector("[role=status]");
  const compare = slot.querySelector(".td-compare");
  if (label === "訂正") input.value = doc.todo.history[doc.derived.answer_index].note;
  const send = button(label === "回答" ? label : label + "を送る", "td-send");
  slot.insertBefore(send, notice);
  const dock = document.createElement("div");
  dock.className = "td-dock";
  const jump = button("答える", "td-jump");
  dock.append(jump, "選択肢と回答欄へ移動");
  page.append(dock);
  function focus() {
    input.focus({ preventScroll: true });
    input.scrollIntoView({ block: "center" });
  }
  jump.onclick = focus;
  const observer = new ResizeObserver(() => {
    if (!page.isConnected) return;
    page.style.setProperty("--dock-space", dock.offsetHeight + "px");
  });
  observer.observe(dock);
  const copies = [];
  let reopen = false;
  let selected = null, dirty = false, busy = false, blocked = false, disposed = false, composing = false;
  const choices = Array.from(panel.querySelectorAll(".td-options li"), (row, index) => {
    const pick = button("", "td-pick");
    pick.append(...row.childNodes);
    row.append(pick);
    const line = choice(doc.todo.options[index]);
    pick.onclick = () => {
      if (busy || blocked || composing || disposed) return;
      const value = input.value;
      const split = value.indexOf("\n");
      const rest = selected !== null ? (split < 0 ? "" : value.slice(split)) : value ? "\n" + value : "";
      input.value = line + rest;
      selected = index;
      dirty = true;
      update();
      focus();
    };
    return { pick, line };
  });
  if (label === "訂正") {
    const index = choices.findIndex(item => item.line === input.value.split("\n", 1)[0]);
    if (index >= 0) selected = index;
  }
  function update() {
    for (const [index, { pick }] of choices.entries()) {
      pick.disabled = busy || blocked;
      pick.setAttribute("aria-pressed", String(selected === index));
      pick.querySelector(".td-picked")?.remove();
      if (selected === index) {
        const badge = document.createElement("b");
        badge.className = "td-picked";
        badge.textContent = "回答の欄に入れた";
        pick.append(badge);
      }
    }
    input.readOnly = busy || blocked;
    send.disabled = busy || blocked || composing || !input.value.trim() || input.value.includes("\0") ||
      (input.value.isWellFormed && !input.value.isWellFormed());
  }
  input.addEventListener("compositionstart", () => { composing = true; update(); });
  input.addEventListener("compositionend", () => { composing = false; update(); });
  input.oninput = () => {
    dirty = true;
    if (input.value.split("\n", 1)[0] !== choices[selected]?.line) selected = null;
    update();
  };
  update();
  function stop(latest, message) {
    blocked = true;
    notice.textContent = message;
    update();
    compare.replaceChildren();
    if (!latest || latest.repository !== ctx.repository || latest.todo?.id !== ctx.route.todo.toLowerCase() || !Array.isArray(latest.todo.history)) return;
    if (latest.warnings_detail?.some(w => w.code === "TODO_CONFLICT_COPY")) {
      notice.textContent = "衝突の写しがあります。todo check で両方を確認し、統合後に再読してください。";
    }
    const history = document.createElement("pre");
    history.textContent = latest.todo.history.map(e => [e.at, e.by, e.action, e.note].join(" ")).join("\n");
    const discard = button("下書きを破棄して最新の詳細を表示", "td-discard");
    discard.onclick = () => hooks.replace(latest);
    compare.append("最新の履歴", history, discard);
    if (mode(latest, ctx)) {
      const resume = button("履歴と照合して編集を再開", "td-resume");
      resume.onclick = () => {
        // A draft belongs to its round: a collection or a new question keeps it as a copy only.
        const collected = latest.derived.collection_id !== doc.derived.collection_id ||
          timesAsked(latest) !== timesAsked(doc);
        const draft = { text: input.value, choiceLine: choices[selected]?.line };
        const previous = collected && input.value ? [...copies, input.value] : copies;
        hooks.replace(latest, collected ? null : draft, null, previous);
      };
      compare.append(resume);
    }
  }
  send.onclick = async () => {
    update();
    if (send.disabled || busy || blocked || composing || disposed) return;
    const text = input.value;
    dirty = true;
    busy = true;
    hooks.start();
    update();
    notice.textContent = "保存しています…";
    try {
      const saved = await answer(doc.repository, doc.todo.id, text, doc.revision);
      if (disposed) return;
      if (!confirmed(saved, ctx, doc, text)) throw new Error();
      hooks.replace(saved, null, `サーバーに保存しました（${localTime(saved.todo.history.at(-1).at)}）`);
    } catch (error) {
      if (disposed) return;
      busy = false;
      if ([400, 413].includes(error.status)) {
        notice.textContent = "入力内容と長さを確認してください。";
        update();
        return;
      }
      if ([403, 404, 421].includes(error.status)) {
        reopen = true;
        stop(null, "下書きをコピーして、単独の詳細を開き直してください。");
        return;
      }
      stop(null, "保存結果を確認できません。再送せず履歴と下書きを照合してください。");
    }
    if (!disposed) hooks.refresh();
  };
  function unload(event) {
    if (dirty || busy) { event.preventDefault(); event.returnValue = true; }
  }
  window.addEventListener("beforeunload", unload);
  return {
    get busy() { return busy; },
    leave() {
      if (!dirty && !busy) return true;
      if (!confirm("未保存または送信中の下書きを破棄して移動しますか？")) return false;
      window.removeEventListener("beforeunload", unload);
      return true;
    },
    observe(latest) {
      if (busy || reopen) return true;
      if (!dirty && !blocked) return false;
      if (blocked || latest?.revision !== doc.revision || !mode(latest, ctx))
        stop(latest, latest ? "保存前に最新の履歴と下書きを照合してください。" : "再読できません。下書きを保護しています。");
      return true;
    },
    keep(value) {
      const previous = document.createElement("pre");
      previous.textContent = value;
      copies.push(value);
      const copy = document.createElement("div");
      copy.className = "td-copy";
      copy.append(askedAgain(doc.todo) ? "聞き直し前の下書き（コピー用）" : "回収前の下書き（コピー用）", previous);
      compare.before(copy);
      dirty = true;
    },
    restore({ text, choiceLine }) {
      input.value = text;
      const index = choices.findIndex(item => item.line === choiceLine);
      selected = index < 0 ? null : index;
      input.oninput();
      focus();
    },
    dispose() {
      disposed = true;
      observer.disconnect();
      window.removeEventListener("beforeunload", unload);
    },
  };
}

const actions = new Set(["answered", "answer_edited", "answer_collected", "reasked"]);

export function answerEvent(entry) {
  return actions.has(entry.action);
}

export function answerHistory(doc) {
  const events = doc.todo.history?.filter(answerEvent) || [];
  if (!events.length) return "";
  const items = events.map((event, index) => {
    const who = `<time datetime="${esc(event.at)}">${esc(localTime(event.at))}</time> ${esc(event.by)}`;
    if (event.action === "answer_collected") {
      return `<li class="td-receipt">${who} が回収・ここまでを反映中</li>`;
    }
    if (event.action === "reasked") {
      const previous = event.previous;
      const oldText = previous ? `<details><summary>変更前の依頼</summary><b>${esc(previous.title)}</b><p>${esc(previous.body ?? "")}</p></details>` : "";
      return `<li>${who} が聞き直し<p>${esc(event.note)}</p>${oldText}</li>`;
    }
    const old = events[index + 1]?.action === "answer_edited";
    const target = index === events.length - 1 && doc.derived?.answer_state === "pending";
    const badge = old ? "旧版" : target ? '<b class="td-target">回収の対象</b>' : "";
    const note = esc(event.note);
    return `<li>${event.action === "answer_edited" ? "訂正" : "回答"} ${who} ${badge}<p>${old ? "<del>" + note + "</del>" : note}</p></li>`;
  });
  return `<section class="td-answers"><h2 class="sd-sec">回答の履歴</h2><ol>${items.join("")}</ol></section>`;
}

// The current question of a task asked again, above the body it follows.
export function answerQuestion(doc) {
  const event = askedAgain(doc.todo);
  if (!event) return "";
  const waiting = doc.todo.status === "open" && doc.derived?.answer_state === "reasked";
  const how = doc.todo.options?.length ? "選択肢を選び直すか、文で答えてください。" : "文で答えてください。";
  const help = waiting ? `<small>${how}前の回答は「回答の履歴」にあります。</small>` : "";
  return `<section class="td-again"><b>${waiting ? "もう一度聞いています" : "今回の問い"}</b><p>${esc(event.note)}</p>${event.previous && event.previous.body !== doc.todo.body ? "<small>本文を更新しました。</small>" : ""}${help}</section>`;
}

export function answerNotice(doc) {
  if (doc.derived?.record_error === "TODO_REASK_CLOSED") {
    return '<p class="td-notice"><b>記録に異常</b><br>聞き直しへの回答が届く前に完了と記録されています。担当が確認するまで、このタスクには回答できません。</p>';
  }
  const group = groupOf(doc);
  if (group === "pending") {
    const event = doc.todo.history?.[doc.derived.answer_index];
    if (event) return `<p class="td-notice"><b>回答済み・回収待ち</b><br>${esc(localTime(event.at))} に保存。担当が回収するまで訂正できます。</p>`;
  }
  if (group === "collected") {
    const receipt = doc.todo.history?.findLast(e => e.action === "answer_collected");
    if (receipt) return `<p class="td-notice td-collected"><b>回収済み・対応中</b><br>${esc(localTime(receipt.at))} に ${esc(receipt.by)} が回収。追記を送ると再び回収待ちになります。</p>`;
  }
  return "";
}

// The notification of the pending answer, apart from the saved answer (iss-00832 D-03). `saved` is the result of a
// save in this page for the same revision; otherwise the detail's own record of that revision is shown.
export function answerNotification(doc, saved) {
  if (doc.derived?.answer_state !== "pending") return "";
  const fresh = saved != null && saved.revision === doc.revision;
  const notification = fresh ? saved.notification : doc.notification;
  const { text, accepted } = notificationWords(notification);
  const lines = [text];
  if (fresh && notification?.recorded === false) lines.push("記録できませんでした");
  if (!accepted) lines.push("担当は回収待ち一覧から確認できます");
  return `<div class="td-notify" role="status"><b>担当への通知</b>${lines.map(line => `<span>${esc(line)}</span>`).join("")}</div>`;
}

// Told wherever the parent can still be answered, before the first answer too. Saving never depends on it.
export function answerTargetProblem(doc, ctx) {
  const reason = targetProblemWords(doc.reply_target_problem);
  if (!reason || !mode(doc, ctx)) return "";
  return `<p class="td-unreachable" role="note"><b>担当に直接は届きません</b><span>${esc(reason)}</span><span>回答の保存はできます。</span></p>`;
}
