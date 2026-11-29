// node dashboard_graph_move.mjs <assets/dashboard directory> <request.json>
// The end of the moving (iss-00690 T-01): a fake world and fake items record, in order, every write of an item's style,
// every read of world.offsetWidth and every change of world's classes; a fake clock drives requestAnimationFrame.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));

let now = 0;
let nextFrame = 0;
const frames = new Map();
globalThis.performance = { now: () => now };
globalThis.requestAnimationFrame = (fn) => {
  const id = ++nextFrame;
  frames.set(id, fn);
  return id;
};
globalThis.cancelAnimationFrame = (id) => frames.delete(id);
const runFrames = (ms) => {
  now += ms;
  const due = [...frames.entries()];
  frames.clear();
  for (const [, fn] of due) fn(now);
};

const { moveItems, MOVE_MS } = await import(pathToFileURL(path.join(assets, "views/graph/move.js")).href);

const log = [];
const classes = new Set();
const world = {
  classList: {
    add: (c) => {
      classes.add(c);
      log.push(`add:${c}`);
    },
    remove: (c) => {
      classes.delete(c);
      log.push(`remove:${c}`);
    },
    contains: (c) => classes.has(c),
  },
  get offsetWidth() {
    log.push(`read:offsetWidth:${[...classes].join(",")}`);
    return 100;
  },
};
const item = (name) => {
  const style = {};
  const proxy = new Proxy(style, {
    set(target, key, value) {
      target[key] = value;
      log.push(`style:${name}:${String(key)}=${value}`);
      return true;
    },
  });
  return { el: { style: proxy }, name };
};
const items = [
  { ...item("a"), dx: 10, dy: 0 },
  { ...item("b"), dx: 0, dy: 20 },
  { ...item("c"), fade: true },
];
const from = { s: 1, tx: 0, ty: 0 };
const to = { s: 2, tx: 5, ty: 5 };
const apply = (cam) => log.push(`apply:${cam.s}`);
const onEnd = () => log.push("onEnd");

const handle = moveItems({ world, items, from, to, anchor: null, apply, onEnd });
const mark = log.length;
switch (request.op) {
  case "time":
    runFrames(MOVE_MS / 2);
    runFrames(MOVE_MS);
    break;
  case "finish":
    runFrames(MOVE_MS / 2);
    handle.finish();
    handle.finish(); // twice is once
    runFrames(MOVE_MS); // a frame asked for before the end does nothing
    break;
  case "cancel":
    runFrames(MOVE_MS / 2);
    handle.cancel();
    runFrames(MOVE_MS);
    break;
}
console.log(JSON.stringify({ start: log.slice(0, mark), log: log.slice(mark), arranging: classes.has("is-arranging") }));
