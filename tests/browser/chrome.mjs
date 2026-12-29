import { spawn } from "node:child_process";
import { mkdtempSync, realpathSync } from "node:fs";
import { isAbsolute, join } from "node:path";

// Node keeps the isolated HOME. Never fall back to that HOME for Chrome.
export function startChrome(executable, { pipe = false } = {}) {
  const { HOME: root, SPEC_DOCK_CHROME_HOME: home } = process.env;
  if (!isAbsolute(home || "") || !isAbsolute(root || "") || realpathSync(home) === realpathSync(root)) {
    throw new Error("Chrome needs the original HOME and a separate test HOME");
  }
  const env = { HOME: home };
  for (const key of ["PATH", "TMPDIR", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "LANG", "LC_ALL", "TZ"]) {
    if (key in process.env) env[key] = process.env[key];
  }
  const profile = mkdtempSync(join(root, "chrome-"));
  const child = spawn(executable, [
    "--headless=new",
    "--disable-features=MacAppCodeSignClone",
    "--no-first-run",
    "--disable-gpu",
    "--use-mock-keychain",
    "--password-store=basic",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-sync",
    "--disable-extensions",
    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
    "--user-data-dir=" + profile,
    ...(pipe ? ["--remote-debugging-pipe"] : ["--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0"]),
    "about:blank",
  ], { env, stdio: pipe ? ["ignore", "ignore", "ignore", "pipe", "pipe"] : "ignore" });
  return { child, profile };
}
