// The board and the timeline of several repositories with the stand-in DOM.
//   node dashboard_many_repositories.mjs <dashboard assets dir> <request.json>
// request: {docs: {repository: structure document}, repositories: [repository], view: "board" | "timeline", query}
// A repository without a document answers 404. Prints {text, notes, columns, events, reads, most}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, install, json, settle } from "./fake_dom.mjs";

const [assets, requestPath] = process.argv.slice(2);
const { docs, repositories, view, query = "" } = JSON.parse(readFileSync(requestPath, "utf8"));
const reads = [];
let now = 0;
let most = 0; // the reads running at once
install({
  fetch: async (url) => {
    const key = /\/r\/([^/]+\/[^/]+\/[^/]+)\/structure/.exec(url)?.[1];
    reads.push(url);
    most = Math.max(most, ++now);
    await settle(1);
    now--;
    return docs[key] ? json(docs[key]) : json({ error: { message: "not found" } }, 404);
  },
});
globalThis.setInterval = () => 0;
globalThis.clearInterval = () => {};
const screen = (await import(pathToFileURL(`${assets}/views/index.js`).href)).VIEWS[view];
const root = new Element("main");
const ctx = {
  repository: null, data: null, baseline: null, orca: null, embed: false,
  repositories: repositories.map((repository) => ({ repository, owner: repository.split("/")[1], name: repository.split("/")[2], parent: null })),
  route: { view, params: new URLSearchParams(query), path: `/${view}` },
  current: () => ctx, navigate() {}, replaceParam: () => ctx.route, href: (path) => path,
};
screen.render(root, ctx);
await settle(40);
const all = (el, sel) => [...el.querySelectorAll(sel)];
process.stdout.write(JSON.stringify({
  text: root.textContent,
  notes: all(root, ".sd-notes li").map((li) => li.textContent),
  cards: all(root, "a.sd-card").map((el) => [el.dataset.repo, el.dataset.id, el.querySelector(".sd-card__repo")?.textContent.trim() ?? null, el.getAttribute("href")]),
  events: all(root, ".ev").map((el) => [el.querySelector(".ev__repo")?.textContent.trim() ?? null, el.textContent.replace(/\s+/g, " ")]),
  reads: reads.length,
  most,
}));
screen.dispose?.();
process.exit(0);
