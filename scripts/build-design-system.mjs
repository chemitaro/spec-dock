// Verify the published Git objects, never import code from a working copy.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [repo, flag, out, ...extra] = process.argv.slice(2);
if (!repo || (flag !== undefined && (flag !== "--output" || !out || extra.length))) {
  throw new Error("Usage: node scripts/build-design-system.mjs DOCUMENT_DESIGN_REPO [--output NEW_FILE]");
}

const tag = "v1.2.0";
const commit = "b6f65956243699567544c2afa69fa801d23f62e9";
const assets = new URL("../src/spec_dock/assets/spec_dock/design-system/", import.meta.url);
const git = (...args) => execFileSync("git", ["--no-replace-objects", "-C", repo, ...args], {
  env: { ...process.env, GIT_NO_LAZY_FETCH: "1" },
});
const blob = path => git("cat-file", "blob", commit + ":" + path);
const digest = data => createHash("sha256").update(data).digest("hex");
function verify(name, actual, expected) {
  if (actual !== expected) throw new Error(name + " mismatch: " + actual + " (expected " + expected + ")");
  console.log(name, actual);
}

verify(tag, git("rev-parse", "refs/tags/" + tag + "^{commit}").toString().trim(), commit);
verify("published", digest(blob("docs/" + tag + "/document-design.js")),
  "b6dc5321e1211b699eb5443ac1cab40922c7c8e1160f6c12635fc41321778a86");
for (const name of ["ds.css", "vendor/marked.umd.js", "vendor/marked.LICENSE.md", "LICENSE", "THIRD_PARTY_NOTICES.md"]) {
  const prefix = name === "LICENSE" || name === "THIRD_PARTY_NOTICES.md" ? "" : "assets/design-system/";
  verify(name, digest(readFileSync(new URL(name, assets))), digest(blob(prefix + name)));
}

const source = blob("assets/design-system/ds.js");
verify("source", digest(source), "0100ac4fb111bba3e4473ccc34e6f6cee70ee91d7ba1bd220ed5c7cfe1c0d21d");
const temp = mkdtempSync(join(tmpdir(), "design-system-"));
try {
  for (const name of ["browser-parts.mjs", "diagram.mjs", "manuscript.mjs", "vendors.mjs"]) {
    writeFileSync(join(temp, name), blob("scripts/" + name), { flag: "wx" });
  }
  const { assembleRuntime } = await import(pathToFileURL(join(temp, "browser-parts.mjs")));
  verify("default", digest(assembleRuntime(source.toString())),
    "83995a2f832a4005d60b8321422d0c715c1f2fa49a1f6b853348897e48407d6e");
  const runtime = Buffer.from(assembleRuntime(source.toString(), { manual: true }));
  verify("manual", digest(runtime), "4faf1e664076ff34f426adee7f07b2318f416164325b7fc704199ec35aa9ad33");
  const host = readFileSync(new URL("design-system-host.js", import.meta.url));
  const combined = Buffer.concat([runtime, host]);
  if (out) {
    writeFileSync(out, combined, { flag: "wx", mode: 0o644 });
    console.log("ds.js", digest(combined));
  } else {
    verify("ds.js", digest(readFileSync(new URL("ds.js", assets))), digest(combined));
    const inventory = JSON.parse(readFileSync(new URL("../../static-inventory.json", assets), "utf8"));
    const entry = inventory.files.find(row => row.path === "spec-dock/design-system/ds.js");
    verify("inventory", entry?.sha256, digest(combined));
  }
} finally {
  rmSync(temp, { recursive: true });
}
