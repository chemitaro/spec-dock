// The range (now, next, all) the structure and the schedule share. "now" and "next" are kept per browser; "all" lasts
// only while its screen is open: leaving the screen or loading the page again gives "now".
const KEY = "specdock.range.v1";
const LEGACY = "specdock.allgraph.v1"; // {range}, the structure's own value before the schedule shared it
const VALUES = ["all", "now", "next"];

function stored() {
  try {
    const range = localStorage.getItem(KEY) ?? JSON.parse(localStorage.getItem(LEGACY) ?? "null")?.range;
    return range === "next" ? "next" : "now"; // a stored "all" and anything unknown become "now"
  } catch {
    return "now";
  }
}

let current = null;
export const range = {
  get value() {
    return (current ??= stored());
  },
  set(value) {
    if (!VALUES.includes(value)) return;
    current = value;
    try {
      localStorage.setItem(KEY, value === "next" ? "next" : "now");
    } catch {
      // the choice still applies to this page
    }
  },
  leave() {
    if (current === "all") current = "now";
  },
};
