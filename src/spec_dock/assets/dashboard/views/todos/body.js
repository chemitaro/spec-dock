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
  port.onmessage = ({ data }) => {
    port.onmessage = null;
    try {
      if (
        typeof data !== "string" ||
        !window.marked ||
        [...document.querySelectorAll("link")].some((link) => !link.sheet)
      ) {
        throw Error("missing dependency");
      }
      const main = document.querySelector("main");
      main.textContent = data;
      port.postMessage("rendered");
      new ResizeObserver(() => port.postMessage(main.getBoundingClientRect().height)).observe(main);
    } catch {
      port.postMessage("failed");
    }
  };
  port.postMessage("ready");
}
addEventListener("message", start);
