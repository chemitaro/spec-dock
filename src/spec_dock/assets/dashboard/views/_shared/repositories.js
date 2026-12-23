// What the screens of several repositories share: one repository's context, and the lines about what is not drawn yet
// or cannot be read. No DOM and no network here.
import { shortNames } from "../../core/repositories.js";
import { splitNotices } from "../allgraph/notices.js";
import { overviewWarnings } from "./logic.js";
import { esc, icon } from "./parts.js";

/** The shell's context as one repository's own, also when a panel draws again from current(). */
export function repositoryContext(ctx, repository, dataOf) {
  return {
    ...ctx,
    repository,
    data: dataOf(repository),
    current: () => {
      const live = ctx.current?.();
      return live ? { ...live, repository, data: dataOf(repository) } : null;
    },
  };
}

/** The chosen repositories in the shared order: [{repository, name, data, error, answered}]. */
export function chosenRows(ctx, reader) {
  const names = shortNames(ctx.repositories);
  return ctx.repositories.map(({ repository }) => ({
    repository,
    name: names.get(repository) ?? repository,
    ...reader.row(repository),
    answered: reader.answered(repository),
  }));
}

/** How many are read, the kinds of notices with their repositories once, and each repository that cannot be drawn. */
export function notesHtml(rows) {
  const waiting = rows.filter((row) => !row.data && !row.answered).length;
  const { summary, own } = splitNotices(rows.filter((row) => row.data || row.error).map((row) => ({
    repository: row.repository,
    name: row.name,
    failed: !row.data?.scopes?.length && row.data?.snapshot?.status !== "ok",
    warnings: overviewWarnings(row.data, row.error),
  })));
  const line = (level, text, next = []) =>
    `<li data-level="${level}">${icon(level === "info" ? "info" : "zap")}<span>${text}${next.length ? ` <small>次の1手：${next.map((step) => `<code>${esc(step)}</code>`).join("、")}</small>` : ""}</span></li>`;
  const items = [
    ...(waiting ? [line("info", `読み込んでいます（${rows.length - waiting} / ${rows.length}）`)] : []),
    ...rows.flatMap((row) => (own.get(row.repository) || []).map((w) => line(w.level, `<b>${esc(row.name)}</b>：${esc(w.text)}`, w.next))),
    ...summary.map((row) => line(row.level, `<b>${esc(row.text)}</b>：${esc(row.repos.map((r) => (r.detail ? `${r.label}（${r.detail}）` : r.label)).join("、"))}`, row.next)),
  ];
  return items.length ? `<ul class="sd-notes" aria-live="polite">${items.join("")}</ul>` : "";
}
