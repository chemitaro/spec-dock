// The state the screens share between tabs (core/store.js, folds.js, range.js), put back before each run of a harness:
// nothing read, the given repositories unfolded (or folded), and the given range.
import { pathToFileURL } from "node:url";

export async function sharedState(assets) {
  const load = (name) => import(pathToFileURL(`${assets}/core/${name}.js`).href);
  const [{ forget }, { resetFolds, setOpen }, { range }] = await Promise.all(["store", "folds", "range"].map(load));
  return (repos, { folded = false, value = "next" } = {}) => {
    forget();
    resetFolds();
    if (!folded) for (const { repository } of repos) setOpen(repository, true);
    range.set("next");
    range.set(value);
  };
}
