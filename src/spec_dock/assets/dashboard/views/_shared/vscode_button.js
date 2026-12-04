// The "open in VS Code" button of the panel's heading (iss-00709 D-06): a plain <a href> put in the slot ahead of
// the press, built with the element API (the href is never written into an HTML string).
import { vscodeLink } from "./vscode_logic.js";

const SVG_NS = "http://www.w3.org/2000/svg";
// A small inline VS Code mark (the person's decision); nothing is read from outside.
const LOGO = "M23.15 2.587 18.21.21a1.494 1.494 0 0 0-1.705.29l-9.46 8.63-4.12-3.128a.999.999 0 0 0-1.276.057L.327 7.261A1 1 0 0 0 .326 8.74L3.899 12 .326 15.26a1 1 0 0 0 .001 1.479L1.65 17.94a.999.999 0 0 0 1.276.057l4.12-3.128 9.46 8.63a1.492 1.492 0 0 0 1.704.29l4.942-2.377A1.5 1.5 0 0 0 24 20.06V3.939a1.5 1.5 0 0 0-.85-1.352zm-5.146 14.861L10.826 12l7.178-5.448v10.896z";

function logo(doc) {
  const svg = doc.createElementNS(SVG_NS, "svg");
  svg.setAttribute("class", "pn-vscode-logo");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const path = doc.createElementNS(SVG_NS, "path");
  path.setAttribute("d", LOGO);
  path.setAttribute("fill", "currentColor");
  svg.append(path);
  return svg;
}

export function createVsCodeButton(slot, { doc }) {
  let previous = ""; // a new slot is empty: nothing to write until there is a link
  return {
    update(input) {
      const link = vscodeLink(input);
      const key = link?.key ?? "";
      if (previous === key) return;
      if (link === null) {
        slot.replaceChildren();
      } else {
        const anchor = doc.createElement("a");
        anchor.setAttribute("class", "pn-vscode-open");
        anchor.setAttribute("href", link.href);
        anchor.setAttribute("title", link.title);
        anchor.setAttribute("aria-label", "Open（VS Code で開く）");
        const label = doc.createElement("span");
        label.textContent = "Open";
        anchor.append(logo(doc), label);
        slot.replaceChildren(anchor);
      }
      previous = key;
    },
    reset() {
      previous = "";
      slot.replaceChildren();
    },
  };
}
