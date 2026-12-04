// Pure decisions for the "open in VS Code" link of a Scope (iss-00709 D-05).
import { normPath } from "../../core/orca_match.js";

// An absolute worktree path as a URL path that names a folder: each segment percent-encoded, one trailing "/" (R-06).
// null for a relative path, a NUL, or a ".." segment.
export function folderPath(path) {
  if (typeof path !== "string" || !path.startsWith("/") || path.includes("\0")) return null;
  const segments = path.replace(/\/+$/, "").split("/");
  if (segments.includes("..")) return null;
  return `${segments.map(encodeURIComponent).join("/")}/`;
}

// The path of the Scope's first worktree, in structure order, that is among the usable worktrees (F-03, F-05).
export function pickWorktree(structure, scopeId) {
  if (structure?.worktrees?.status !== "ok") return null;
  const usable = new Set((Array.isArray(structure.worktrees.paths) ? structure.worktrees.paths : [])
    .map(normPath).filter((path) => path !== null));
  const scope = (Array.isArray(structure.scopes) ? structure.scopes : []).find((item) => item?.id === scopeId);
  const records = Array.isArray(scope?.worktrees) ? scope.worktrees : [];
  for (const record of records) {
    const path = normPath(record?.path);
    if (path !== null && usable.has(path)) return record.path;
  }
  return null;
}

// {href, title, key} of the link, or null when no button is shown (R-01..R-03, F-01).
// vscode is the server's `server.vscode` ({enabled, client, authority, problem}).
export function vscodeLink({ vscode, structure, scopeId, embed }) {
  if (!vscode?.enabled || embed) return null;
  const worktree = pickWorktree(structure, scopeId);
  const folder = worktree === null ? null : folderPath(worktree);
  if (folder === null) return null;
  let href;
  let title;
  if (vscode.client === "local") {
    href = `vscode://file${folder}`;
    title = "VS Code で開く";
  } else if (typeof vscode.authority === "string" && vscode.authority !== "") {
    // The authority is the server's validated ssh_host or the host's Tailscale name/address; not encoded.
    href = `vscode://vscode-remote/ssh-remote+${vscode.authority}${folder}`;
    title = `VS Code（SSH: ${vscode.authority}）で開く`;
  } else {
    return null;
  }
  return { href, title, key: `${href}\n${title}` };
}
