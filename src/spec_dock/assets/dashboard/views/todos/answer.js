import { answer } from "../../core/api.js";
import { esc } from "../../core/ui.js";
import { todoPath } from "../../core/route.js";
import { groupOf, localTime } from "./logic.js";

function mode(doc, ctx) {
  if (!doc?.todo || doc.repository !== ctx.repository || doc.todo.id !== ctx.route.todo.toLowerCase() ||
      !/^t-[0-9a-hjkmnp-tv-z]{4}$/.test(doc.todo.id) || !/^[a-f0-9]{64}$/.test(doc.revision) ||
      !Array.isArray(doc.todo.history) || !doc.derived || !doc.derived.answer_state) return null;
  if (doc.warnings_detail?.some(w => w.code === "TODO_CONFLICT_COPY")) return null;
  const group = groupOf(doc);
  if (["later", "blocking", "soon", "overdue"].includes(group)) return "回答";
  return null;
}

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
    /^[a-f0-9]{64}$/.test(doc.revision) && previous.revision !== doc.revision &&
    doc.todo.status === "answered" && doc.derived?.answer_state === "pending" &&
    doc.derived.answer_index === previous.todo.history.length &&
    doc.todo.history.length === previous.todo.history.length + 1 &&
    event?.action === "answered" && event.by === "human" && event.note === text &&
    /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(event.at);
}

// Each instance owns exactly one mounted parent and the revision its user read.
export function mountAnswer(page, ctx, doc, hooks) {
  const panel = page.querySelector(".td-panel");
  const slot = panel.querySelector(".td-answer");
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
    <small>秘密情報は書かないでください。回答は GitHub のリポジトリの公開範囲で共有され、訂正前の文も履歴に残ります。</small>
    <div role="status"></div><div class="td-compare"></div>`;
  const input = slot.querySelector("textarea");
  const notice = slot.querySelector("[role=status]");
  const compare = slot.querySelector(".td-compare");
  const send = button(label, "td-send");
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
    panel.style.setProperty("--panel-height", Math.max(100, page.parentElement.clientHeight - 32) + "px");
  });
  observer.observe(dock);
  observer.observe(page.parentElement);
  let reopen = false;
  let selected = null, dirty = false, busy = false, blocked = false, disposed = false, composing = false;
  const choices = Array.from(panel.querySelectorAll(".td-options li"), (row, index) => {
    const pick = button("", "td-pick");
    pick.append(...row.childNodes);
    row.append(pick);
    const line = choice(doc.todo.options[index]);
    pick.onclick = () => {
      if (busy || blocked || composing) return;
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
    const history = document.createElement("pre");
    history.textContent = latest.todo.history.map(e => [e.at, e.by, e.action, e.note].join(" ")).join("\n");
    const discard = button("下書きを破棄して最新の詳細を表示", "td-discard");
    discard.onclick = () => hooks.replace(latest);
    compare.append("最新の履歴", history, discard);
    if (mode(latest, ctx)) {
      const resume = button("履歴と照合して編集を再開", "td-resume");
      resume.onclick = () => hooks.replace(latest, input.value);
      compare.append(resume);
    }
  }
  send.onclick = async () => {
    update();
    if (send.disabled || busy || blocked || composing) return;
    const text = input.value;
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
    restore(value) {
      input.value = value;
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
