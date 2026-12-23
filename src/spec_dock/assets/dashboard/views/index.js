// The screen slots (iss-00529 D-09). The shell imports this table and never the screens' insides.
//
// Each screen module exports:
//   export default {
//     id: "board",                 // the slot name; equals the route view
//     title: "ボード",             // used in the page title
//     icon: "table",               // an ICONS name of core/ui.js
//     styles: ["/assets/views/board.css"],  // optional CSS, loaded once when the screen is first shown
//     render(root, ctx) {},        // called on every data or route change; root is <main id="view">
//     dispose() {},                // optional; called before another screen takes root
//   };
//   ctx = {repository, route: {view, repository, scope, params, embed, path}, data (structure JSON),
//          scope (scope JSON on the detail screen), repositories, embed, navigate(path), href(path)}
//   Only one Scope and one task have a repository. The other screens have repository and data null and read the
//   chosen `repositories` (the list API's, with parent) themselves, through core/store.js.
import allgraph from "./allgraph.js"; // iss-00614
import board from "./board.js";
import gantt from "./gantt.js";
import overview from "./overview.js";
import scope from "./scope.js";
import settings from "./settings.js"; // iss-00821
import timeline from "./timeline.js";
import todos from "./todos.js"; // iss-00554

export const VIEWS = { gantt, board, timeline, scope, overview, todos, allgraph, settings };
