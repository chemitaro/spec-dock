// The state the screens share between tabs (core/store.js, folds.js, range.js), put back before each run of a harness:
// nothing read, nothing folded, and the given range.
import { pathToFileURL } from "node:url";

export async function sharedState(assets) {
  const load = (name) => import(pathToFileURL(`${assets}/core/${name}.js`).href);
  const [{ forget }, { resetFolds }, { range }] = await Promise.all(["store", "folds", "range"].map(load));
  return (value = "next") => {
    forget();
    resetFolds();
    range.set("next");
    range.set(value);
  };
}
