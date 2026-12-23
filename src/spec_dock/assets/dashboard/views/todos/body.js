"use strict";

function start(event) {
  if (
    parent === self ||
    event.source !== parent ||
    event.origin !== new URL(location.href).origin ||
    event.data !== "todo-body" ||
    event.ports.length !== 1
  )
    return;
  removeEventListener("message", start);
  const [port] = event.ports;
  port.onmessage = ({ data: message }) => {
    port.onmessage = null;
    try {
      const data = message?.source;
      if (
        typeof data !== "string" ||
        !["light", "dark"].includes(message.theme) ||
        !window.marked ||
        !window.DSCode ||
        !getComputedStyle(document.documentElement).getPropertyValue("--ds-font-sans") ||
        !getComputedStyle(document.documentElement).getPropertyValue("--todo-body-ready") ||
        [...document.querySelectorAll("link")].some((link) => !link.sheet)
      ) {
        throw Error("missing dependency");
      }
      document.documentElement.dataset.theme = message.theme; // ds.css follows data-theme only
      const main = document.querySelector("main");
      marked.use({ gfm: true, breaks: true, extensions: [container], tokenizer: linkTokenizer });
      main.className = "ds-flow";
      const front = /^---[ \t]*\n[\s\S]*?\n---[ \t]*(?:\n|$)/.exec(data);
      if (front) add(main, "pre", "", front[0]);
      markdown(main, front ? data.slice(front[0].length) : data);
      port.postMessage("rendered");
      port.onmessage = ({ data: change }) => {
        if (["light", "dark"].includes(change?.theme)) document.documentElement.dataset.theme = change.theme;
      };
      drawDiagrams();
      new ResizeObserver(() => port.postMessage(main.getBoundingClientRect().height)).observe(main);
    } catch {
      port.postMessage("failed");
    }
  };
  port.postMessage("ready");
}
addEventListener("message", start);

function add(parent, tag, cls = "", text = "") {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  parent.append(node);
  return node;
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

// Marked unescapes punctuation in href. Keep the original destination on
// each definition before Marked resolves references (including duplicates).
// Its inline and definition rules capture the destination in group 2.
function originalDestination(token, rule) {
  if (token) {
    const raw = rule.exec(token.raw)?.[2] ?? "";
    token.href = raw.startsWith("<") && raw.endsWith(">") ? raw.slice(1, -1) : raw;
  }
  return token;
}
const linkTokenizer = {
  def(source) {
    return originalDestination(marked.Tokenizer.prototype.def.call(this, source), this.rules.block.def);
  },
  link(source) {
    return originalDestination(marked.Tokenizer.prototype.link.call(this, source), this.rules.inline.link);
  },
};

function link(root, href) {
  const a = add(root, "a");
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.referrerPolicy = "no-referrer";
  return a;
}

function render(root, tokens) {
  for (const [index, t] of tokens.entries()) {
    switch (t.type) {
      case "link": {
        const malformed = /^www\./i.test(t.raw) || (t.autolink && /\]\($/.test(tokens[index - 1]?.raw || ""));
        const href = !malformed && material(t.href);
        if (href && !root.closest("a")) render(link(root, href), t.tokens);
        else root.append(t.raw);
        break;
      }
      case "container":
        component(root, t);
        break;
      case "table":
        table(root, t);
        break;
      case "space":
        break;
      case "heading":
        render(add(root, "h" + t.depth), t.tokens);
        break;
      case "paragraph":
        render(add(root, "p"), t.tokens);
        break;
      case "strong":
      case "em":
      case "blockquote":
        render(add(root, t.type), t.tokens);
        break;
      case "br":
        add(root, "br");
        break;
      case "text":
      case "escape":
        if (t.tokens) render(root, t.tokens);
        else root.append(t.text);
        break;
      case "list": {
        const list = add(root, t.ordered ? "ol" : "ul");
        if (t.ordered) list.start = t.start;
        for (const item of t.items) render(add(list, "li"), item.tokens);
        break;
      }
      case "codespan":
        add(root, "code", "", t.text);
        break;
      case "code": {
        const isDiagram = /^(?:plantuml|puml)(?:\s+id=\S+)?$/i.test(t.lang || "");
        if (isDiagram && closedFence(t.raw)) diagram(root, t);
        else if (isDiagram) add(add(root, "pre"), "code", "", t.raw);
        else {
          const [language = "", ...rest] = (t.lang || "").trim().split(/\s+/);
          const { values, words } = attrs(rest.join(" "));
          root.append(DSCode.element(t.text, { language: language.toLowerCase(), attrs: values, flags: new Set(words) }));
        }
        break;
      }
      default:
        root.append(t.raw);
    }
  }
}

function markdown(root, source) {
  render(root, marked.lexer(source));
}
function inline(root, source) {
  render(root, marked.Lexer.lexInline(source));
}

// Colon fences close only at their own depth. Headings in code and nested components
// belong to those children, never to the surrounding cards or decision.
function* scan(source) {
  let fence = null,
    offset = 0;
  const stack = [];
  for (const line of source.split("\n")) {
    const depth = stack.length;
    const open = /^(:{3,})([a-z][\w-]*)(?:\s+(.*))?$/.exec(line);
    const close = /^(:{3,})\s*$/.exec(line);
    const code = /^ {0,3}(`{3,}|~{3,})/.exec(line);
    if (fence) {
      if (code && code[1][0] === fence[0] && code[1].length >= fence.length && !line.slice(code[0].length).trim())
        fence = null;
    } else if (code) fence = code[1];
    else if (open) stack.push(open[1]);
    else if (close && close[1] === stack.at(-1)) {
      stack.pop();
      if (!stack.length) yield { end: offset, length: line.length };
    } else if (!depth) {
      const head = /^(#{1,6})\s+(.+?)\s*#*\s*$/.exec(line);
      if (head) yield { offset, level: head[1].length, title: head[2], start: offset + line.length + 1 };
    }
    offset += line.length + 1;
  }
}
const container = {
  name: "container",
  level: "block",
  start(src) {
    return src.search(/^:{3,}[a-z]/m);
  },
  tokenizer(src) {
    const match = /^:{3,}([a-z][\w-]*)(?:[ \t]+([^\n]*))?(?:\n|$)/.exec(src);
    if (!match) return;
    for (const { end, length } of scan(src)) {
      if (end !== undefined)
        return {
          type: "container",
          kind: match[1],
          args: match[2],
          body: src.slice(match[0].length, end),
          raw: src.slice(0, end + length),
        };
    }
    return { type: "container", raw: src };
  },
};
function attrs(text = "") {
  const values = Object.create(null),
    words = [];
  for (const m of text.matchAll(/([^\s="'{}]+)=(?:"([^"]*)"|'([^']*)'|([^\s"']+))|"([^"]*)"|'([^']*)'|(\S+)/g)) {
    if (m[1]) values[m[1]] = m[2] ?? m[3] ?? m[4];
    else words.push(m[5] ?? m[6] ?? m[7]);
  }
  return { values, words, label: words.join(" ") };
}
function sections(body) {
  const heads = [...scan(body)].filter((h) => h.level);
  const depth = Math.min(...heads.map((h) => h.level));
  const marks = heads.filter((h) => h.level === depth);
  return {
    intro: body.slice(0, marks[0]?.offset),
    parts: marks.map((h, i) => {
      const tail = /\s*\{([^{}]*)\}\s*$/.exec(h.title);
      return {
        title: h.title.slice(0, tail?.index),
        ...attrs(tail?.[1]),
        body: body.slice(h.start, marks[i + 1]?.offset),
      };
    }),
  };
}
function badge(root, text, tone) {
  add(root, "span", "ds-badge", text).dataset.tone = tone;
}
function table(root, t, compare = false, rec = "") {
  const box = add(root, "div", compare ? "ds-compare ds-table" : "ds-table");
  const scroll = add(box, "div", "ds-table__scroll");
  scroll.tabIndex = 0;
  const grid = add(scroll, "table");
  const selected = rec ? t.header.findIndex((c) => c.text.trim() === rec) : -1;
  function row(group, cells, tag) {
    const tr = add(group, "tr");
    cells.forEach((c, i) => {
      const cell = add(tr, tag, i === selected ? "is-rec" : "");
      render(cell, c.tokens);
      if (tag === "th" && i === selected) badge(cell, "推奨", "solid");
    });
  }
  row(add(grid, "thead"), t.header, "th");
  const body = add(grid, "tbody");
  for (const cells of t.rows) row(body, cells, "td");
  if (!compare) return;
  const cards = add(box, "div", "ds-compare__cards");
  for (let i = 1; i < t.header.length; i++) {
    const card = add(cards, "section", "ds-compare__card" + (i === selected ? " is-rec" : ""));
    const head = add(card, "h4");
    render(head, t.header[i].tokens);
    if (i === selected) badge(head, "推奨", "solid");
    const dl = add(card, "dl");
    for (const cells of t.rows) {
      render(add(dl, "dt"), cells[0].tokens);
      render(add(dl, "dd"), cells[i].tokens);
    }
  }
}
const tones = new Map(
  Object.entries({ note: "補足", tip: "ヒント", warning: "注意", danger: "危険", success: "成功" })
);
function component(root, t) {
  const { kind, body, raw } = t;
  const { label, words, values: v } = attrs(t.args);
  const fallback = () => add(root, "pre", "", raw);
  if (!kind) return fallback();
  if (tones.has(kind)) {
    const box = add(root, "aside", "ds-callout");
    box.dataset.tone = kind;
    add(box, "span", "ds-callout__icon", { success: "✓", tip: "◇", note: "ⓘ" }[kind] || "!");
    const title = add(box, "p", "ds-callout__title");
    title.dataset.kind = kind === "success" ? "OK" : kind.toUpperCase();
    title.dataset.label = tones.get(kind);
    if (label) title.dataset.custom = "true";
    inline(title, label || tones.get(kind));
    return markdown(add(box, "div", "ds-callout__body"), body);
  }
  if (kind === "details") {
    const box = add(root, "details", "ds-details");
    box.open = words.includes("open");
    inline(add(add(box, "summary"), "span"), words.filter((w) => w !== "open").join(" ") || "詳細");
    return markdown(add(box, "div", "ds-details__body ds-flow"), body);
  }
  if (["decision", "cards", "proscons"].includes(kind)) {
    const { parts, intro } = sections(body);
    if (kind === "decision") {
      const box = add(root, "section", "ds-decision");
      const head = add(box, "header", "ds-decision__head");
      add(head, "span", "ds-decision__kicker", "決定記録");
      inline(add(head, "p", "ds-decision__title"), label || "設計判断");
      const status = v.status || v.状態 || "決定済み";
      badge(
        head,
        status,
        /決定|承認|採用|完了|確定/.test(status)
          ? "success"
          : /検討|提案|保留|レビュー/.test(status)
          ? "warning"
          : /却下|廃止|中止/.test(status)
          ? "danger"
          : "accent"
      );
      if (v.date || v.日付) add(head, "span", "ds-decision__date", v.date || v.日付);
      if (intro.trim()) markdown(add(box, "div", "ds-flow"), intro);
      const dl = add(box, "dl", "ds-decision__rows");
      parts.forEach((part, i) => {
        inline(add(dl, "dt", i ? "" : "is-key"), part.title);
        markdown(add(dl, "dd"), part.body);
      });
      return;
    }
    if (!parts.length || (kind === "proscons" && parts.length !== 2)) return fallback();
    if (intro.trim()) markdown(root, intro);
    if (kind === "cards") {
      const cards = add(root, "div", "ds-cards");
      if (/^[234]$/.test(v.cols)) cards.dataset.cols = v.cols;
      for (const part of parts) {
        const card = add(cards, "div", "ds-card");
        const heading = add(add(card, "div", "ds-card__head"), "div");
        inline(add(heading, "p", "ds-card__title"), part.title);
        const labels = (part.values.badge || "").split(/[,、]/).map((v) => v.trim()).filter(Boolean);
        if (labels.length) {
          const badges = add(heading, "div", "ds-card__badges");
          const tone = part.values.tone;
          for (const label of labels) badge(badges, label, tones.has(tone) || tone === "solid" ? tone : "accent");
        }
        markdown(add(card, "div", "ds-card__body"), part.body);
        const dest = part.values.href || part.values.link;
        if (dest) {
          const href = material(dest);
          if (href) {
            const more = link(card, href);
            more.className = "ds-card__more";
            more.textContent = part.values.more || "開く";
          } else add(card, "span", "", dest);
        }
      }
    } else {
      const pair = add(root, "div", "ds-pair");
      parts.forEach((part, i) => {
        const box = add(pair, "section", "ds-pair__box");
        box.dataset.kind = i ? "cons" : "pros";
        inline(add(box, "p", "ds-pair__title"), part.title);
        markdown(box, part.body);
      });
    }
    return;
  }
  if (!["compare", "summary", "steps", "flow", "sources"].includes(kind)) return fallback();
  const tokens = marked.lexer(body).filter((t) => t.type !== "space" && t.type !== "def");
  const [first] = tokens;
  if (kind === "compare")
    return tokens.length === 1 && first.type === "table" ? table(root, first, true, v.推奨 || v.recommend) : fallback();
  const list = tokens.length === 1 && first.type === "list";
  if (kind === "summary") {
    const box = add(root, "section", "ds-summary");
    inline(add(box, "p", "ds-summary__title"), label || "この資料の要点");
    if (!list) return render(box, tokens);
    root = box;
  } else if (!list) return fallback();
  const flow = kind === "flow";
  const ol = flow
    ? add(add(root, "div", "ds-flow-chain"), "ol")
    : add(root, "ol", kind === "summary" ? "" : "ds-" + kind);
  if (kind === "steps") ol.dataset.layout = words.includes("horizontal") ? "horizontal" : "vertical";
  for (const item of first.items) {
    const li = add(ol, "li", kind === "steps" ? "ds-step" : "");
    if (kind === "summary" || kind === "sources") {
      render(add(li, "div"), item.tokens);
      continue;
    }
    const box = add(li, "div", flow ? "ds-flow-chain__box" : "");
    const m = /^\*\*(.+?)\*\*\s*(?:[—–:：]\s*|-\s+)?([\s\S]*)$/.exec(item.text);
    inline(add(box, "p", flow ? "ds-flow-chain__title" : "ds-step__title"), m ? m[1] : item.text);
    if (m?.[2]) markdown(add(box, "div", flow ? "ds-flow-chain__desc" : "ds-step__body"), m[2]);
    if (flow) add(li, "span", "ds-flow-chain__arrow", "→");
  }
}

const diagrams = [];
function closedFence(raw) {
  const start = /^ {0,3}(`{3,}|~{3,})/.exec(raw);
  const end = /^ {0,3}(`{3,}|~{3,})\s*$/.exec(raw.trimEnd().split("\n").at(-1));
  return start && end && end[1].startsWith(start[1]);
}
function diagram(root, t) {
  const figure = add(root, "figure", "ds-diagram ds-figure");
  figure.id = "diagram-" + (diagrams.length + 1);
  const canvas = add(figure, "div", "ds-diagram__canvas", "描画中…");
  const original = add(figure, "details");
  add(original, "summary", "", "図の原文");
  add(original, "pre", "", t.raw);
  diagrams.push({ figure, canvas, original, source: t.text });
}
function deadline(task) {
  let timer;
  const limit = new Promise((_, reject) => {
    timer = setTimeout(() => reject(Error("timeout")), 30000);
  });
  return Promise.race([task, limit]).finally(() => clearTimeout(timer));
}
async function loadRenderer() {
  const base = "/vendor/plantuml/1.2026.6/";
  await new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.onload = resolve;
    script.onerror = reject;
    script.src = base + "viz-global.js";
    document.head.append(script);
  });
  return import(new URL(base + "plantuml.js", location.href).href);
}
function prohibited(source) {
  // These checks apply everywhere, including inside otherwise ordinary labels.
  if (/^\s*!|\s![^\S\r\n]*[\r\n]\s*[\w$]|%[a-z_]\w*\s*\(|\[\[|\]\]|<\s*(?:img|image|svg|a\b|sprite)|(?:https?|ftp|file|javascript|jar):|:\/\/|\\\\|\b(?:url|import|sprite|load_json|load_yaml)\b/im.test(source))
    return true;

  const plain = /^[ \t]*[a-z]\w*[ \t]*(?:--?>|\.\.>)[ \t]*[a-z]\w*[ \t]*:/i;
  const grouped = /^[ \t]*\([a-z]\w*\)[ \t]*(?:--?>|\.\.>)[ \t]*\([a-z]\w*\)[ \t]*:/i;
  const ordinary = /^(?:[\p{L}\p{N} \t_.,:!-]|<<include>>|@(?:start|end))*$/iu;
  const betweenWords = /(?<=[\p{L}\p{N}][ \t]+)![ \t]+[a-zA-Z0-9\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}ーｰ]+(?=[ \t.,:-]|$)/uy;
  // Keep literal directives blocked even mid-word, but preserve punctuation like "Done! Exit".
  const directive = /!(?:include\w*|import|define\w*)\b|(?:^|[\s:])![ \t]*(?:include\w*|import|define\w*|enddefinelong|undef|pragma|theme|if|ifdef|ifndef|else|elseif|endif|while|endwhile|foreach|endfor|endforeach|function|endfunction|procedure|endprocedure|return|local|global|assert|log|dump_memory|unquoted|startsub|endsub|exit)\b/i;
  if (directive.test(source)) return true;
  // Only these four legacy matches can qualify for an exception. Check the entire line.
  for (const line of source.split(/\r?\n/)) {
    if (!/\s!\s*[\w$]|data:|\binclude\b|@(?:start|end)(?!uml\b)/i.test(line)) continue;
    const prefix = plain.exec(line) || grouped.exec(line);
    if (!prefix || /\binclude\b|data:/i.test(prefix[0])) return true;
    const label = line.slice(prefix[0].length);
    if (!ordinary.test(label) || /(?<![a-z])(?:data:|@start|@end)/i.test(label)) return true;
    for (const match of label.matchAll(/\binclude\b|!/gi)) {
      if (match[0] === "!") {
        betweenWords.lastIndex = match.index;
        if (!betweenWords.test(label)) return true;
      } else if (!label.startsWith("<<include>>", match.index - 2)) return true;
    }
  }
  return false;
}
async function drawDiagrams() {
  let renderer;
  for (const { figure, canvas, original, source } of diagrams) {
    let reason = "禁止された参照または命令があります。";
    try {
      if (prohibited(source)) throw Error();
      reason = "図の描画部品を読み込めません。";
      renderer ??= deadline(loadRenderer());
      const mod = await renderer;
      reason = "図を描けません。構文と原文を確認してください。";
      const markup = await deadline(
        new Promise((resolve, reject) => mod.renderToString(source.split("\n"), resolve, reject))
      );
      const svg = safeSvg(markup);
      canvas.replaceChildren(svg);
      const zoom = document.createElement("button");
      zoom.type = "button";
      zoom.textContent = "図を拡大";
      zoom.onclick = () => {
        const large = canvas.classList.toggle("expanded");
        zoom.textContent = large ? "図を縮小" : "図を拡大";
      };
      canvas.after(zoom);
      figure.dataset.status = "success";
    } catch (error) {
      canvas.replaceChildren();
      add(canvas, "p", "ds-diagram__error", error?.message === "timeout" ? "図の描画が時間切れになりました。" : reason);
      original.open = true;
      figure.dataset.status = "failed";
    }
  }
}

const svgNS = "http://www.w3.org/2000/svg";
const svgTags = new Set("svg g title desc rect circle ellipse line polygon polyline path text tspan".split(" "));
const number = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i;
const finite = (s) => number.test(s) && Number.isFinite(Number(s));
const numbers = (s) => s.trim().split(/[,\s]+/);
function geometry(value) {
  const tokens = value.match(/[a-z]|[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[^,\s]/gi) || [];
  if (!/^[Mm]$/.test(tokens[0])) return false;
  const counts = { M: 2, L: 2, H: 1, V: 1, C: 6, S: 4, Q: 4, T: 2, A: 7, Z: 0 };
  for (let i = 0; i < tokens.length; ) {
    const command = tokens[i++].toUpperCase();
    const count = counts[command];
    if (count === undefined) return false;
    if (!count) continue;
    do {
      const args = tokens.slice(i, i + count);
      if (args.length !== count || !args.every(finite)) return false;
      if (command === "A" && (args[0] < 0 || args[1] < 0 || !/^[01][01]$/.test(args[3] + args[4]))) return false;
      i += count;
    } while (i < tokens.length && finite(tokens[i]));
  }
  return true;
}
function attribute(key, value) {
  if (key === "d") return geometry(value);
  if (key === "points")
    return numbers(value).length >= 4 && numbers(value).length % 2 === 0 && numbers(value).every(finite);
  if (key === "viewBox") {
    const a = numbers(value);
    return a.length === 4 && a.every(finite) && a[2] > 0 && a[3] > 0;
  }
  if (key === "transform") {
    const m = /^(translate|scale|rotate|matrix|skewX|skewY)\(([^()]*)\)$/.exec(value);
    if (!m) return false;
    const a = numbers(m[2]);
    return (
      a.every(finite) &&
      { matrix: [6], rotate: [1, 3], scale: [1, 2], translate: [1, 2], skewX: [1], skewY: [1] }[m[1]].includes(a.length)
    );
  }
  if (/^(?:x|y|x1|x2|y1|y2|cx|cy|dx|dy)$/.test(key)) return finite(value);
  if (/^(?:r|rx|ry|stroke-width|textLength)$/.test(key)) return finite(value) && value >= 0;
  if (/^(?:width|height|font-size)$/.test(key)) return finite(value) && value > 0;
  if (/^(?:stroke|fill)$/.test(key))
    return /^(?:#[\da-f]{3}|#[\da-f]{6}|none|black|white|red|blue|green|gray)$/i.test(value);
  if (key === "stroke-dasharray") return numbers(value).every((n) => finite(n) && n >= 0);
  if (/^(?:(?:fill|stroke)-)?opacity$/.test(key)) return finite(value) && value >= 0 && value <= 1;
  if (key === "text-anchor") return /^(start|middle|end)$/.test(value);
  if (key === "font-weight") return /^(normal|bold|[1-9]00)$/.test(value);
  if (key === "font-style") return /^(normal|italic)$/.test(value);
  if (key === "font-family") return /^(monospace|sans-serif|serif)$/i.test(value);
  if (key === "lengthAdjust") return /^(spacing|spacingAndGlyphs)$/.test(value);
  return false;
}
function safeSvg(markup) {
  if (typeof markup !== "string" || /<!(?:DOCTYPE|ENTITY)|<\?/i.test(markup)) throw Error("xml");
  // Chrome can check event handlers against CSP while parsing a detached SVG.
  // Reject them before parsing, skipping quoted values and text outside tags.
  if (/<(?:[^<>"']|"[^"]*"|'[^']*')*\son[a-z]+\s*=/i.test(markup)) throw Error("attribute");
  const doc = new DOMParser().parseFromString(markup, "image/svg+xml");
  const root = doc.documentElement;
  if (
    root.localName !== "svg" ||
    doc.querySelector("parsererror") ||
    root.getAttribute("data-diagram-type") === "error" ||
    /Syntax Error\?|An error has occurred|Diagram not supported|PlantUML.*(?:line|From string)/is.test(root.textContent)
  )
    throw Error("diagnostic");
  function copy(node) {
    if (node.namespaceURI !== svgNS || !svgTags.has(node.localName)) throw Error("element");
    const out = document.createElementNS(svgNS, node.localName);
    function set(key, value) {
      if (/^(width|height|font-size|stroke-width)$/.test(key)) value = value.replace(/px$/, "");
      if (value === "#00000000" && (key === "fill" || key === "stroke")) value = "none";
      if (attribute(key, value)) out.setAttribute(key, value);
    }
    for (const a of node.attributes) {
      if (a.name === "xml:space" && a.value === "preserve") continue;
      if (/^xmlns(?::xlink)?$/.test(a.name)) continue;
      if (/^on|href|^src$|^base$/i.test(a.localName) || a.namespaceURI || /url\s*\(|var\s*\(|\\/i.test(a.value))
        throw Error("attribute");
      if (a.name === "style") {
        for (const item of a.value.split(";")) {
          const pair = /^\s*([a-z-]+)\s*:\s*([^:;]+)$/.exec(item);
          if (pair) set(pair[1], pair[2].trim());
        }
      } else set(a.name, a.value);
    }
    for (const child of node.childNodes) {
      if (child.nodeType === Node.TEXT_NODE) out.append(child.textContent);
      if (child.nodeType !== Node.ELEMENT_NODE) continue;
      if (
        child.namespaceURI === svgNS &&
        child.localName === "defs" &&
        !child.children.length &&
        !child.attributes.length
      )
        continue;
      out.append(copy(child));
    }
    return out;
  }
  // Check the painted bounds after inherited transforms, including nested groups.
  function inView(node, viewport) {
    const m = node.getScreenCTM();
    if (!m || !Number.isFinite(m.a * m.d - m.b * m.c) || m.a * m.d === m.b * m.c) return false;
    const box = node.getBoundingClientRect();
    return (box.width > 0 || box.height > 0) && box.right >= viewport.left && box.left <= viewport.right &&
      box.bottom >= viewport.top && box.top <= viewport.bottom;
  }
  function painted(node, paint) {
    for (let at = node; at; at = at.parentElement) {
      if (at.hasAttribute("opacity") && Number(at.getAttribute("opacity")) === 0) return false;
    }
    const inherited = (name, fallback) => node.closest("[" + name + "]")?.getAttribute(name) ?? fallback;
    return (
      inherited(paint, paint === "fill" ? "black" : "none").toLowerCase() !== "none" &&
      Number(inherited(paint + "-opacity", 1)) > 0 &&
      (paint !== "stroke" || Number(inherited("stroke-width", 1)) > 0)
    );
  }
  // A diagonal segment has a nonempty bounding box but no interior. Rasterize
  // only the validated geometry, with a fixed budget independent of SVG size.
  function hasInterior(shape) {
    const { x, y, width, height } = shape.getBBox();
    if (!width || !height) return false;
    const size = 64;
    const ctx = new OffscreenCanvas(size, size).getContext("2d");
    ctx.scale(size / width, size / height);
    ctx.translate(-x, -y);
    const path = shape.localName === "path" ? shape.getAttribute("d") : "M" + shape.getAttribute("points");
    ctx.fill(new Path2D(path));
    // Ignore antialiasing residue along coincident edges.
    return ctx.getImageData(0, 0, size, size).data.some((value) => value >= 128);
  }
  function visibleShape(shape) {
    const n = (key) => Number(shape.getAttribute(key));
    switch (shape.localName) {
      case "line":
        return (n("x1") !== n("x2") || n("y1") !== n("y2")) && painted(shape, "stroke");
      case "path":
      case "polygon":
      case "polyline":
        return shape.getTotalLength() > 0 && (painted(shape, "stroke") || (painted(shape, "fill") && hasInterior(shape)));
      case "rect":
        if (!n("width") || !n("height")) return false;
        break;
      case "circle":
        if (!n("r")) return false;
        break;
      case "ellipse":
        if (!n("rx") || !n("ry")) return false;
        break;
    }
    return painted(shape, "stroke") || painted(shape, "fill");
  }
  const svg = copy(root);
  document.body.append(svg);
  try {
    const viewport = svg.getBoundingClientRect();
    if (
      !viewport.width ||
      !viewport.height ||
      !svg.hasAttribute("viewBox") ||
      !svg.hasAttribute("width") ||
      !svg.hasAttribute("height") ||
      ![...svg.querySelectorAll("text")].some((t) => t.textContent.trim() && painted(t, "fill") && inView(t, viewport)) ||
      ![...svg.querySelectorAll("line,path,rect,polygon,polyline,circle,ellipse")].some(
        (s) => visibleShape(s) && inView(s, viewport)
      )
    )
      throw Error("empty");
    return svg;
  } finally {
    svg.remove();
  }
}
