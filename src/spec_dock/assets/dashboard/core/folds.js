// Which repositories are open in the structure and the schedule. Up to OPEN_MAX selected ones start open; with more,
// every one starts folded and is read only when unfolded. A press is kept for this page.
export const OPEN_MAX = 3;
const pressed = new Map(); // repository -> open

export const isOpen = (repository, count) => pressed.get(repository) ?? count <= OPEN_MAX;
export const setOpen = (repository, open) => void pressed.set(repository, open);
export const resetFolds = () => pressed.clear();
