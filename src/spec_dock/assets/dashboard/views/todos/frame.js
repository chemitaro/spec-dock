// One capability per mounted detail. Only the handshake uses the opaque window.
// The theme travels with the source: the opaque document cannot read the parent and takes no query.
export function mountBody(slot, source, original, theme) {
  const frame = document.createElement("iframe");
  frame.title = "人のタスクの本文";
  frame.sandbox = "allow-scripts allow-popups allow-popups-to-escape-sandbox";
  frame.src = "/todo-body";
  let phase = "loading";
  let sentTheme = null;
  const { port1, port2 } = new MessageChannel();
  const timer = setTimeout(fail, 10000);
  function release() {
    phase = "closed";
    clearTimeout(timer);
    frame.onload = null;
    port1.close();
    port2.close();
  }
  function fail() {
    if (phase === "closed") return;
    release();
    frame.replaceWith("本文を表示できません。原文を確認してください。");
    original.open = true;
  }
  frame.onload = () => {
    if (!frame.isConnected || phase !== "loading") return fail();
    phase = "starting";
    frame.contentWindow.postMessage("todo-body", "*", [port2]);
  };
  port1.onmessage = ({ data }) => {
    if (!frame.isConnected || phase === "closed") return;
    if (phase === "starting" && data === "ready") {
      phase = "rendering";
      port1.postMessage({ source, theme });
      sentTheme = theme;
    } else if (phase === "rendering" && data === "rendered") {
      phase = "visible";
      clearTimeout(timer);
    } else if (data === "failed") fail();
    else if (phase === "visible" && Number.isFinite(data) && data > 0) {
      frame.height = String(Math.min(16000, Math.ceil(data)));
    }
  };
  slot.prepend(frame);
  // Only the colour scheme changes later; a frame that has not rendered yet takes the latest one with the source.
  release.theme = (next) => {
    theme = next;
    if (sentTheme && sentTheme !== next && phase !== "closed") {
      port1.postMessage({ theme: next });
      sentTheme = next;
    }
  };
  return release;
}
