// Which repositories' parts are folded in the schedule. Every part starts open; a press is kept for this page.
const folded = new Set();

export const isOpen = (repository) => !folded.has(repository);
export const setOpen = (repository, open) => void (open ? folded.delete(repository) : folded.add(repository));
export const resetFolds = () => folded.clear();
