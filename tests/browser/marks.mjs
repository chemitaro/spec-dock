export const orderAgents = agents=>agents;
export const buildMarks = w=>({marks:w.agents});
export function renderAgentMarks(slot,w) {
  const marks=document.createElement("span");
  marks.className="orca-marks";
  for(const a of w.agents){
    const el=document.createElement("span");
    el.className="orca-mark";
    el.textContent=a.id;
    el.dataset.agentId=a.id;
    marks.append(el);
  }
  slot.replaceChildren(marks);
}
export function watchWorktreeSummary(origin,{onDocument,onError}) {
  window.news = (active=true,extra=0)=>onDocument({
    schema:"orca-web.worktree-summary/v1",connection:{state:"connected"},
    worktrees:[4,22,58,59,218,219].map((n,i)=>({
      id:"w"+n,project:{id:"p"},path:"/example/"+n,branch:"branch-"+n,
      agents:[{id:"a"+n,mark:i%2 || !active?"idle":"working",parent:i?{id:i<4?"a4":"a22"}:null},
        ...Array.from({length:n===58 ? extra : 0},(_,j)=>({id:"waiting-"+j,mark:"idle",parent:{id:"a58"}}))],
    })),
  });
  window.offline=onError;
  window.news();
  return {stop(){}};
}
