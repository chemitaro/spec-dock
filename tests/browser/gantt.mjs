// Injected by the isolated browser check before the shell starts.
const find = s=>document.querySelector(s);
const all = s=>[...document.querySelectorAll(s)];
const frame = ()=>new Promise(resolve=>requestAnimationFrame(resolve));
const check = (ok,msg)=>{if(!ok) throw Error(msg+" "+find("#view")?.innerText.slice(0,240));};
async function until(fn,msg) {
  const deadline=performance.now()+10000;
  while(!fn()){check(performance.now()<deadline,msg);await frame();}
  await frame();
}
const hit = s=>{check(find(s),s);find(s).click();};
const picked = n=>find(`[data-number="${n}"][data-highlight="selected"]`);
const commands = ()=>new Set(all(".gx-cmd [data-id]").map(el=>el.dataset.id)).size;
window.checkRange=async span=>{
  hit(`[data-range="${span}"]`);
  await until(()=>find(".gt-world") || find("#view").textContent.includes("対象なし"),span);
  check(find(`[data-range="${span}"]`).ariaPressed==="true", "range");
};
window.expandCycle=async()=>{
  hit("[data-expand]");
  await frame();
  hit('[data-number="6"]');
  await until(()=>picked(6) && find(".gt-link"),"cycle selection");
  window.auditArrows();
  check(!find(".gt-label img"),"unsafe title");
};
const gaps=[];
let last=0;
function sample(t){if(last)gaps.push(t-last);last=t;requestAnimationFrame(sample);}
requestAnimationFrame(sample);
window.checkViewport=async()=>{
  await window.checkRange("all");
  hit("[data-expand]");
  await until(()=>commands()===0 && all("[data-agents]").length===6,"viewport ready");
  const scroll=()=>find(".gt-scroll");
  scroll().scrollTo(400,800);
  const toggle=all("[data-toggle]").find(el=>{
    const y=el.getBoundingClientRect().top-scroll().getBoundingClientRect().top;
    return y>30 && y<scroll().clientHeight-24;
  });
  check(toggle,"visible toggle");
  toggle.click();
  await frame(); await frame();
  check(scroll().scrollTop===800 && scroll().scrollLeft===400,"lost scroll position");
  checkProgressBackdrop();
  hit("[data-expand]");
  await frame();
  for(let i=0;i<5;i++) find("[data-resize]").dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowRight",bubbles:true}));
  const row=find('[data-stage="12"][data-number]');
  row.querySelector(".gt-name").click();
  check(!find(".sd-pn.is-open"),"first press");
  await until(()=>picked(row.dataset.number),"selection only");
  hit("[data-locate]");
  check(!find(".sd-pn.is-open"),"locate only");
  row.querySelector(".gt-name").click();
  await until(()=>picked(row.dataset.number) && find("[data-locate]"),"row picked");
  const visible=el=>{
    const rect=el.getBoundingClientRect();
    const sheet=find(".gt-detail .sd-pn.is-open");
    const bottom=scroll().getBoundingClientRect().bottom;
    check(sheet && rect.top>=find(".gt-axis").getBoundingClientRect().bottom &&
      rect.bottom<=Math.min(bottom,sheet.getBoundingClientRect().top),"detail covers target");
    check(rect.left>=find(".gt-axis .gt-label").getBoundingClientRect().right &&
      rect.right<=scroll().getBoundingClientRect().right,"sticky label covers target");
  };
  await Promise.all(find(".gt-detail .sd-pn").getAnimations().map(animation=>animation.finished));
  hit("[data-locate]");
  await frame();
  visible(row.querySelector(".gt-box"));
  check(scroll().scrollLeft>0 && find(".is-poff .gt-progress"),"horizontal scroll with dimmed parents");
  checkProgressBackdrop();
  hit(".gt-relations summary");
  hit("[data-bundle]");
  await frame();
  const endpoints=all(".gt-traced:not(.gt-link)");
  check(endpoints.length===2,"traced endpoints");
  visible(endpoints.sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left)[0]);
  const last=all(".gt-row[data-number]").at(-1);
  last.querySelector(".gt-name").click();
  check(!find(".sd-pn.is-open"),"first press");
  await until(()=>picked(last.dataset.number),"selection only");
  hit("[data-locate]");
  check(!find(".sd-pn.is-open"),"locate only");
  last.querySelector(".gt-name").click();
  await until(()=>picked(last.dataset.number) && find("[data-locate]"),"last row picked");
  hit("[data-locate]");
  await frame();
  visible(last.querySelector(".gt-box"));
};
// Traverse the response in each direction independently of the display and bundling code.
function expectedPairs(edges, number) {
  const expected=new Set();
  for(const [start,end] of [["from","to"],["to","from"]]){
    const reached=new Set([number]);
    for(const n of reached) for(const edge of edges) if(edge[start]===n){
      expected.add(edge);
      reached.add(edge[end]);
    }
  }
  return [...expected].map(e=>e.from+"→"+e.to);
}
window.measureGantt=async edges=>{
  const audit=n=>checkLines(false,expectedPairs(edges,n));
  const results={};
  const measure=async(key,action,done)=>{
    const start=performance.now();
    action();
    await until(done,key);
    results[key]=Math.round((performance.now()-start)*10)/10;
  };
  await until(()=>commands()===0 && find("[data-agents]") && all("[data-number]").length===3,"initial");
  results.initial=Math.round(performance.now()*10)/10;
  const expanded=()=>all("[data-number]").length===537 && commands()===0 && all("[data-agents]").length===6;
  const collapsed=()=>all("[data-number]").length===3 && find("[data-agents]") && commands()===0;
  const range=span=>hit(`[data-range="${span}"]`);
  await measure("all",()=>range("all"),collapsed);
  await measure("expand",()=>hit("[data-expand]"),expanded);
  check(!find(".gt-link"),"unselected");
  const row=n=>hit(`[data-number="${n}"]`);
  const selectedAt=performance.now();
  await measure("select",()=>row(58),()=>picked(58) && find(".gt-link"));
  check(!find(".sd-pn.is-open"),"first selection");
  row(58);
  await until(()=>find(".pn-body")&&!find(".pn-loading")&&!find("[data-detail-retry]"),"detail");
  results.detail=Math.round((performance.now()-selectedAt)*10)/10;
  audit(58);
  await measure("replace",()=>row(59),()=>picked(59) && find(".gt-prereq"));
  audit(59);
  await measure("clear",()=>document.activeElement.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true})),()=>!find(".gt-link")&&!find(".gt-prereq"));
  const scroll=find(".gt-scroll");
  await measure("vertical",()=>{scroll.scrollTop=scroll.scrollHeight;},()=>scroll.scrollTop+scroll.clientHeight===scroll.scrollHeight);
  await measure("horizontal",()=>{scroll.scrollLeft=scroll.scrollWidth;},()=>scroll.scrollLeft+scroll.clientWidth===scroll.scrollWidth);
  check(Math.abs(find(".gt-label").getBoundingClientRect().left-scroll.getBoundingClientRect().left)<2,"sticky");
  scroll.scrollTo(0,0);
  await measure("withNews",()=>{
    row(58);window.news(false);row(59);row(60);
  },()=>picked(60)&&find(".gt-link")&&find('[data-number="58"] .gt-box').textContent.includes("0体稼働"));
  audit(60);
  await measure("restore",()=>window.news(),()=>find('[data-number="58"] .gt-box').textContent.includes("1体稼働"));
  audit(60);
  await measure("collapse",()=>hit("[data-collapse]"),()=>collapsed()&&!find(".gt-link"));
  await measure("now",()=>range("now"),collapsed);
  await measure("next",()=>range("next"),collapsed);
  await measure("returnAll",()=>range("all"),collapsed);
  await measure("repeat",()=>{range("now");window.news(false);range("next");range("all");window.news();},
    ()=>collapsed()&&find('[data-range="all"]').ariaPressed==="true");
  window.offline();
  await until(()=>find(".gt-history").textContent.includes("前回")&&commands()===0,"hold");
  window.news();
  await until(()=>!find(".gt-history").textContent&&commands()===0,"recover");
  await measure("reexpand",()=>hit("[data-expand]"),expanded);
  row(59);
  await until(()=>picked(59)&&find(".gt-link"),"final");
  check(all(".gt-link").some(el=>el.dataset.pairs.includes("58→59")),"real endpoints");
  check(all(".gt-link path").every(el=>!el.getAttribute("d").includes("NaN")),"finite path");
  window.geometry();
  audit(59);
  results.over50=gaps.filter(g=>g>50).length;
  results.longest=Math.round(Math.max(...gaps)*10)/10;
  return results;
};

window.geometry = ()=>{
  const center=el=>{const r=el.getBoundingClientRect();return r.left+r.width/2;};
  const ticks=all(".gt-tick");
  for(const row of all(".gt-row[data-number]")) {
    const stage=Number(row.dataset.stage);
    const border=row.querySelector(".gt-frame");
    if(border){
      const [left,right]=border.dataset.interval.split("-").map(Number);
      const inset=row.dataset.kind==="epic" ? 2 : 0; // All Epics in these fixtures have an Initiative.
      const r=border.getBoundingClientRect();
      check(Math.abs(r.left-ticks[left-1].getBoundingClientRect().left-inset)<1 &&
        Math.abs(r.right-ticks[right-1].getBoundingClientRect().right+inset)<1,"frame edges #"+row.dataset.number);
    }
    check(Math.abs(center(row.querySelector(".gt-end"))-center(stage?ticks[stage-1]:ticks.at(-1)))<1,"off-center #"+row.dataset.number);
  }
};
// Compare painted SVG endpoints in screen coordinates with independently measured DOM boxes.
function checkLines(folded=false,expected=null) {
  const rect = el=>el.getBoundingClientRect();
  const center = r=>(r.left+r.right)/2;
  const point = (path,end)=>path.getPointAtLength(end ? path.getTotalLength() : 0).matrixTransform(path.getScreenCTM());
  const near = (a,b,label)=>check(Math.abs(a-b)<1,label+" "+a+" vs "+b);
  window.auditArrows(expected,folded?{58:4,59:4}:{});
  const paths = all(".gx-cmd .cl-glow");
  const id=find('[data-highlight="selected"]').dataset.number;
  const ids=paths.map(p=>p.parentElement.dataset.id).sort();
  const pairs={58:["a4>a58"],59:["a4>a59"],60:[],218:["a22>a218"]};
  if(id==="58") for(const mark of all('.gt-dot[data-agent-id^="waiting-"]')) pairs[58].push("a58>"+mark.dataset.agentId);
  check(ids.join()===pairs[id].sort().join(),"command IDs "+id+" "+ids);
  const yellow=matchMedia("(prefers-color-scheme: dark)").matches?"rgb(255, 240, 77)":"rgb(138, 129, 0)";
  for(const el of all(".gx-cmd .cl-line,.gx-cmd .cl-base")) check(getComputedStyle(el).stroke===yellow,"command color");
  for (const path of paths) {
    const {parent,child} = path.parentElement.dataset;
    [parent,child].forEach((id,i)=>{
      const mark = find(`.gt-dot[data-agent-id="${id}"]`);
      const box = mark || find(`[data-number="${id.slice(1)}"] .gt-end`) || (folded && find('[data-number="4"] .gt-end'));
      check(box,"command box "+id);
      const p = point(path,i);
      near(p.x,center(rect(mark || box)),"command x "+id);
      near(p.y,rect(box).top,"command y "+id);
    });
  }
}
// Known colors fixture: include the summary row, intervening group and final mark tray.
function checkFrames(folded=false) {
  const ticks=all(".gt-tick").map(el=>el.getBoundingClientRect());
  const row=n=>find(`[data-number="${n}"]`);
  for(const [n,last,end,depth] of [[1,219,3,0],[4,folded?4:59,1,1],[22,219,3,1]]){
    const box=row(n).querySelector(".gt-frame");
    check(ticks.length===3 && box.dataset.interval==="1-"+end,"interval #"+n);
    const rect=box.getBoundingClientRect();
    const bottom=row(last).closest(".gt-unit").getBoundingClientRect().bottom;
    const near=(a,b)=>Math.abs(a-b)<1;
    check(near(rect.top,row(n).getBoundingClientRect().top) && near(rect.bottom,bottom-depth) &&
      near(rect.left,ticks[0].left+2*depth) && near(rect.right,ticks[end-1].right-2*depth),"frame bounds #"+n);
  }
}
window.checkProxyColumn=async width=>{
  await window.checkRange("all");
  hit("[data-expand]");
  await until(()=>find('[data-number="82"]'),"expanded #82");
  hit('[data-number="86"] .gt-name');
  await until(()=>picked(86) && all(".gt-link").length===2,"selected #86");
  const center=el=>{const r=el.getBoundingClientRect();return r.left+r.width/2;};
  const tick=()=>find('[data-column="2"]');
  check(tick().getBoundingClientRect().width===width,"second column width");
  check(Math.abs(center(find('[data-number="82"] .gt-box'))-center(tick()))<1,"#82 column");
  hit('[data-toggle="80"]');
  const proxy=()=>find('[data-number="80"] .gt-anchor [data-proxy="2"]');
  await until(proxy,"folded #82");
  await frame();
  check(Math.abs(center(proxy())-center(tick()))<1,"#82 proxy column "+width);
  window.auditArrows(["81→82","82→86"]);
};
window.checkScale=async uneven=>{
  await window.checkRange("all");
  hit("[data-expand]");
  await until(()=>commands()===0 && all("[data-agents]").length===6,"scale commands");
  await openMarks();
  hit('[data-number="218"]');
  await until(()=>picked(218)&&all(".gt-link").length===2,"scale selection");
  const ticks=all(".gt-tick").map(el=>el.getBoundingClientRect());
  check(ticks.length>=2 && ticks.every((t,i)=>t.width===(uneven ? (i%2 ? 72 : 48) : 48)),"scale widths");
  window.geometry();
  for (const band of all(".gt-prereq")) {
    const [a,z]=band.dataset.interval.split("-").map(Number);
    const r=band.getBoundingClientRect();
    check(Math.abs(r.left-ticks[a-1].left)<1 && Math.abs(r.right-ticks[z-1].right)<1,"band");
  }
  check(find(".gt-prereq") && find(".gt-frame"),"both bands");
  await frame(); await frame();
  checkLines();
  checkFrames();
  const signature=()=>[all(".gt-row[data-number]").map(el=>el.dataset.number),picked(218)?.dataset.number,
    all(".gt-link").map(el=>el.dataset.pairs)];
  const before=signature();
  // A crowded Issue keeps its original height.
  const slot=()=>find('[data-number="58"]').closest(".gt-unit").querySelector(".gt-dots");
  window.news(true,6);
  await until(()=>slot().querySelectorAll(".gt-dot").length===7,"more agents");
  await frame(); await frame();
  const marks=slot().querySelectorAll(".gt-dot");
  check(marks[6].getBoundingClientRect().top===marks[0].getBoundingClientRect().top,"one line");
  check(marks[0].closest(".gt-unit").getBoundingClientRect().height===22,"fixed row");
  check(find('[data-agents="58"] [data-more]').textContent===(innerWidth<600?"+6":"+4"),"overflow");
  checkLines();
  checkFrames();
  check(JSON.stringify(before)===JSON.stringify(signature()),"selection after resize");
  hit('[data-number="58"] .gt-name');
  await until(()=>picked(58) && find('.gx-cmd [data-child="waiting-5"]'),"wrapped command");
  checkLines();
  checkFrames();
  hit('[data-number="218"] .gt-name');
  await until(()=>picked(218),"restore selection");
  window.news();
  await until(()=>slot().querySelectorAll(".gt-dot").length===1,"fewer agents");
  await frame(); await frame();
  checkLines();
  checkFrames();
  return before;
};
window.checkColors=async()=>{
  await window.checkRange("all");
  hit("[data-expand]");
  await until(()=>commands()===0 && all("[data-agents]").length===6,"six agents");
  await openMarks();
  for(const state of ["ready","doing","done","blocked","unknown"]){
    const box=find(`[data-number][data-st="${state}"] .gt-box`);
    check(box && getComputedStyle(box).getPropertyValue("--st"),state);
    const issue=find(`[data-kind="issue"][data-st="${state}"] .gt-box`);
    check(issue?.querySelector(".st-ico"),"issue mark "+state);
    const probe=document.createElement("span");
    probe.style.color="color-mix(in srgb,var(--st) 18%,var(--ds-bg))";
    issue.append(probe);
    check(getComputedStyle(issue).backgroundColor===getComputedStyle(probe).color,"issue fill "+state);
    probe.remove();
  }
  hit('[data-number="218"]');
  await until(()=>all(".gt-link").length===2,"mixed");
};
window.checkFold=async phase=>{
  const folded=phase==="folded";
  if(phase!=="expanded") hit('[data-toggle="4"]');
  await until(()=>all(".gt-link").length===2 && !find(".gt-pair"),phase);
  await frame(); await frame();
  check(find('.gt-link.is-wait[data-pairs="58→218"]') && find('.gt-link.is-done[data-pairs="59→218"]'),"mixed edges");
  check(!find(".gt-hidden"),"proxy count");
  window.geometry();
  checkLines(folded,["58→218","59→218"]);
  checkFrames(folded);
  if(folded) {
    hit(".gt-relations summary");
    for(const button of all("[data-bundle]")){
      button.click();
      await frame();
      window.auditArrows(["58→218","59→218"],{58:4,59:4});
      check(all(".gt-end.gt-traced").length===2 && find(".gt-link.gt-traced").dataset.route===button.dataset.bundle,"pair focus");
    }
    hit(".gt-relations summary");
  }
};
window.restoreColors=async()=>{
  const button = find('[data-agents="58"] button');
  button.focus();
  button.click();
  await until(()=>find(".gt-person")===document.activeElement,"focus person");
  hit("[data-close-roster]");
  check(document.activeElement===button,"lost focus");
  document.activeElement.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}));
  await until(()=>!find(".gt-link") && commands()===0,"escape");
  check(!find(".gx-cmd-top [data-id],.cr"),"stale command layer");
  window.geometry();
  find('[data-number="58"]').scrollIntoView({block:"center"});
  await frame();
};

window.density=async()=>{
  await until(()=>commands()===0 && find("[data-agents]"),"initial commands");
  await window.checkRange("all");
  hit("[data-expand]");
  await until(()=>commands()===0 && all("[data-agents]").length===6,"individual marks");
  const label=find(".gt-axis .gt-label"), resize=find("[data-resize]");
  check(label.getBoundingClientRect().width===440,"default label");
  const available=find(".gt-scroll").clientWidth-440;
  check(all(".gt-tick").filter(t=>t.getBoundingClientRect().right<=find(".gt-scroll").getBoundingClientRect().left+find(".gt-scroll").clientWidth).length===Math.floor(available/48),"default density");
  // Also run the existing 23-column comparison at the previous label width or narrower.
  for(let i=0;i<8;i++) resize.dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowLeft",bubbles:true}));
  await frame();
  const m=densityMetrics();
  check(m.marks===6 && m.visible>5 && m.columns>6 && m.height<65854 && m.width<7772,"density");
  check(all(".gt-row").every(el=>el.getBoundingClientRect().height===22),"row height");
  return m;
};
function densityMetrics(){
  const scroll=find(".gt-scroll"), rect=el=>el.getBoundingClientRect();
  const {left,top}=rect(scroll), x=rect(find(".gt-axis .gt-label")).right, y=rect(find(".gt-axis")).bottom;
  const rows=all(".gt-row"), scopes=all(".gt-row[data-number]");
  check(scopes.length===537 && new Set(scopes.map(el=>el.dataset.number)).size===537,"unique scopes");
  check(!scroll.scrollLeft&&!scroll.scrollTop&&!find("[data-highlight]"),"origin");
  const visible=rows.filter(el=>rect(el).top>=y&&rect(el).bottom<=top+scroll.clientHeight);
  const ticks=all(".gt-tick").slice(0,-1).filter(el=>rect(el).left>=x&&rect(el).right<=left+scroll.clientWidth);
  const totalColumns=all(".gt-tick").length-1;
  check(all(".gt-tick").every(t=>rect(t).width===48),"column width");
  check(ticks.length>=Math.min(23,totalColumns),"fewer complete columns");
  return {totalColumns,rows:rows.length,scopes:scopes.length,groups:rows.length-scopes.length,
    visible:visible.length,visibleScopes:visible.filter(el=>el.dataset.number).length,columns:ticks.length,
    height:scroll.scrollHeight,width:scroll.scrollWidth,axis:rect(find(".gt-axis")).height,
    body:rows.reduce((v,r)=>v+rect(r).height,0),marks:all(".gt-marks .orca-mark").length,commands:commands()};
}

window.openMarks=async()=>{
  const started=performance.now();
  check(all(".gt-dot").length===6,"one dot per agent");
  await until(()=>commands()===0&&all(".gt-marks .orca-mark").length===6,"six individual marks");
  await frame();
  if(all(".gt-row[data-number]").length===537){
    const metrics=densityMetrics();
    check(metrics.visible>5 && metrics.columns>6 && metrics.height<65854 && metrics.width<7772,"individual density");
    return {...metrics,openMs:Math.round((performance.now()-started)*10)/10};
  }
};

// Inspect rendered paths, including their inherited rotation, without consulting router data.
window.auditArrows=(expected=null,owners={})=>{
  const lines=all(".gt-links > g"), pairs=lines.flatMap(el=>el.dataset.pairs.split(","));
  check(lines.length>0 && lines.length===all(".gt-link").length,"missing arrows");
  if(expected) check(pairs.sort().join()===expected.slice().sort().join(),"wrong edges "+pairs);
  const counts={total:lines.length,right:0,top:0,bottom:0,one:0,pairs,geometry:[]};
  const near=(a,b)=>Math.abs(a-b)<1;
  for(const line of lines){
    const path=line.querySelector(".ln"), head=line.querySelector(".ah"), label=line.dataset.pairs;
    check(path&&head&&line.querySelectorAll("path").length===2,"arrowhead "+label);
    const point=(el,d)=>el.getPointAtLength(d).matrixTransform(el.getScreenCTM());
    const a=point(path,0), z=point(head,0), end=point(path,path.getTotalLength());
    const down=z.y>a.y, sign=down?1:-1;
    const [from,to]=label.split(",")[0].split("→");
    const box=(id,side)=>find(`[data-proxy="${line.dataset.route}-${side}"]`) ||
      (owners[id]?.proxy ? find(`[data-number="${owners[id].row}"] [data-proxy="${owners[id].proxy}"]`) : find(`[data-number="${owners[id]??id}"] .gt-end`)) || all(".gt-anchor .gt-hidden").find(el=>{
        const r=el.getBoundingClientRect();
        return side==="from"?near(r.right,a.x)&&a.y>r.top&&a.y<r.bottom:z.x>r.left&&z.x<r.right&&near(down?r.top:r.bottom,z.y);
      });
    const source=box(from,"from")?.getBoundingClientRect(), target=box(to,"to")?.getBoundingClientRect();
    check(source&&target&&near(a.x,source.right)&&a.y>source.top&&a.y<source.bottom,"right exit "+label);
    check(z.x>a.x && z.x>target.left&&z.x<target.right&&near(z.y,down?target.top:target.bottom),"entry "+label);
    const wing=point(head,Math.hypot(7,4)), other=point(head,Math.hypot(7,4)+8);
    check(near(end.x,z.x)&&near((z.y-end.y)*sign,6)&&near((z.y-wing.y)*sign,7)&&
      near(wing.y,other.y)&&near(Math.abs(wing.x-other.x),8)&&near((wing.x+other.x)/2,z.x),"triangle "+label);
    const d=path.getAttribute("d");
    check(/^M[-.\d ]+L[-.\d ]+(A[-.\d ]+)?L[-.\d ]+$/.test(d),"turns "+label);
    let angle=0, prev=a;
    const length=path.getTotalLength();
    for(let j=1;j<=40;j++){
      const next=point(path,length*j/40), dx=next.x-prev.x, dy=(next.y-prev.y)*sign;
      const slope=Math.atan2(dy,dx);
      check(dx>-.05&&dy>-.05&&slope>=angle-.05,"backtracking "+label);
      angle=slope;prev=next;
    }
    const style=getComputedStyle(path);
    const grey=matchMedia("(prefers-color-scheme: dark)").matches?"rgb(154, 163, 179)":"rgb(125, 134, 150)";
    check(style.stroke===grey,"dependency color "+style.stroke);
    check(style.strokeWidth===(line.classList.contains("is-p1")?"3px":"2px") &&
      style.strokeDasharray===(line.classList.contains("is-done")?"4px, 3px":"none")&&
      style.stroke===getComputedStyle(head).fill,"line style "+label);
    counts.geometry.push({label,source,target,a:{x:a.x,y:a.y},z:{x:z.x,y:z.y},stroke:style.stroke,fill:getComputedStyle(head).fill});
    counts.right++;counts[down?"top":"bottom"]++;counts.one++;
  }
  return counts;
};

window.selectionAudit=mode=>{
  const row=find('[data-number="34"]');
  const column=mode==="bar" ? row.dataset.stage : "3";
  const col=find(`[data-column="${column}"]`);
  const hasRow=mode!=="column", hasCol=mode!=="row", select=mode==="row"||mode==="bar";
  const h=find(".gt-row-shade"),v=find(".gt-col-shade");
  check(all(".gt-row-shade").length===Number(hasRow)&&all(".gt-col-shade").length===Number(hasCol),"bands "+mode);
  check(all("[data-shaded]").length===Number(hasRow)+Number(hasCol),"headers");
  const rect=el=>el.getBoundingClientRect(), near=(a,b)=>Math.abs(a-b)<1;
  if(hasRow){
    const track=rect(row.querySelector(".gt-track"));
    check(row.querySelector("[data-shaded]") && h.dataset.rowKey===row.dataset.row &&
      ["left","right","top","bottom"].every(k=>near(rect(h)[k],track[k])),"row coverage");
  }
  if(hasCol){
    const body=rect(find(".gt-body"));
    check(col.hasAttribute("data-shaded") && v.dataset.colKey===column&&near(rect(v).left,rect(col).left)&&
      near(rect(v).right,rect(col).right)&&near(rect(v).top,body.top)&&near(rect(v).bottom,body.bottom),"column coverage");
  }
  check(!!picked(34)===select && !find(".sd-pn.is-open") && !!find(".gt-prereq")===select,"exclusive selection");
  check(all(".gt-link").length===(select?8:0),"selection edges");
  return {mode,selected:picked(34)?.dataset.number,row:h&&rect(h).toJSON(),column:v&&rect(v).toJSON(),edges:all(".gt-link").length};
};

window.gridAudit=()=>{
  const grid=find(".gt-grid"), frame=find(".gt-frame"), tick=find(".gt-tick"), track=find(".gt-row .gt-track");
  const vertical=getComputedStyle(grid.querySelector("i")),horizontal=getComputedStyle(track,"::after");
  check(+getComputedStyle(grid).zIndex>(parseInt(getComputedStyle(frame).zIndex)||0) &&
    vertical.borderLeftStyle==="dashed" && vertical.borderLeftWidth==="1px" && horizontal.height==="1px" &&
    vertical.borderLeftColor===horizontal.backgroundColor && vertical.borderLeftColor.includes("0.22"),"grid paint");
  check(Math.abs(grid.children[1].getBoundingClientRect().left+1-tick.getBoundingClientRect().right)<1,"grid alignment");
  return {vertical:vertical.borderLeftColor,horizontal:horizontal.backgroundColor};
};

window.negativeControls=()=>{
  const line=find(".gt-link"), path=line.querySelector(".ln"), head=line.querySelector(".ah"), grid=find(".gt-grid");
  const d=path.getAttribute("d"), old=head.getAttribute("d");
  const controls=[
    [()=>head.setAttribute("d",old.replace(/^M[-.\d]+ [-.\d]+/,"M0 0")),()=>head.setAttribute("d",old)],
    [()=>path.setAttribute("d",d+" L0 0 L2 2"),()=>path.setAttribute("d",d)],
    [()=>head.remove(),()=>line.append(head)],
    [()=>path.style.strokeDasharray=line.classList.contains("is-done")?"none":"4 3",()=>path.style.removeProperty("stroke-dasharray")],
    [()=>grid.style.zIndex="-1",()=>grid.style.removeProperty("z-index")],
  ];
  let failed=0;
  for(const [breakIt,restore] of controls){
    breakIt();
    try { window.auditArrows(); window.gridAudit(); }
    catch { failed++; }
    finally { restore(); }
    window.auditArrows(); window.gridAudit();
  }
  return failed;
};

// Decode the captured PNG in Chrome. Sample the painted grid, not just its declared colour.
window.pixelAudit=async encoded=>{
  const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
  const bitmap=await createImageBitmap(new Blob([bytes],{type:"image/png"}));
  const ctx=new OffscreenCanvas(bitmap.width,bitmap.height).getContext("2d");
  ctx.drawImage(bitmap,0,0);
  const rgb=(x,y)=>[...ctx.getImageData(Math.round(x),Math.round(y),1,1).data].slice(0,3);
  const diff=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
  const r=find('[data-number="34"]').getBoundingClientRect();
  const left=find('[data-column="3"]').getBoundingClientRect().left;
  const y=r.top+5;
  const cross=rgb(left+8,y),row=rgb(left+56,y),column=rgb(left+8,y-22),off=rgb(left+56,y-22);
  check(diff(cross,row)>1&&diff(cross,column)>1&&diff(row,off)>1&&diff(column,off)>1,"intersection");
  const samples=[];
  for (const offset of [0,48]) {
    const x=left+offset;
    const v=Math.max(...Array.from({length:12},(_,i)=>diff(rgb(x-1,y+i),rgb(x-3,y+i))));
    const h=diff(rgb(x+10,r.top-1),rgb(x+10,r.top-3));
    check(v>1&&h>1,"grid pixels");
    samples.push({v,h});
  }
  return {cross,row,column,off,samples};
};

// Compare the same Scope's rendered mark on the graph and on the Gantt chart.
const mark = el=>({shape:el.innerHTML,color:getComputedStyle(el).color});
window.graphMarks=()=>Object.fromEntries(all(".gx-fh[data-id]").map(el=>
  [el.dataset.id,mark(el.querySelector(".st-ico"))]));

// A sticky label must mask the moving grid even when the row is dimmed.
function checkProgressBackdrop() {
  const ctx=document.createElement("canvas").getContext("2d");
  for(const meter of all(".gt-progress")){
    const label=meter.closest(".gt-label"), style=getComputedStyle(label);
    ctx.clearRect(0,0,1,1);
    ctx.fillStyle=style.backgroundColor;
    ctx.fillRect(0,0,1,1);
    check(ctx.getImageData(0,0,1,1).data[3]===255 && +style.opacity===1,
      "transparent progress backdrop "+label.closest(".gt-row").dataset.number);
  }
}
window.progressAudit=reference=>{
  checkProgressBackdrop();
  const frames=all(".gt-frame"), results={};
  check(frames.length>0 && !find(".gt-diamond") && !find(".gt-body").textContent.includes("◇"),"parent frames");
  window.geometry();
  const rect=el=>el.getBoundingClientRect();
  for (const frame of frames) {
    const {id,st}=frame.dataset, row=frame.closest(".gt-row");
    const box=row.querySelector(".gt-band"), icon=mark(row.querySelector(".gt-name .st-ico"));
    const band=rect(box);
    check(band.height===16 && band.top===rect(row).top+3 && band.left===rect(frame).left+3 &&
      band.right===rect(frame).right-3 && rect(row).height===22,"band bounds "+id);
    check(getComputedStyle(frame).backgroundColor==="rgba(0, 0, 0, 0)","transparent frame "+id);
    const rim=getComputedStyle(box.querySelector(".gt-rim"));
    check(rim.stroke===icon.color && rim.strokeWidth===(id.startsWith("init-")?"1.5px":"1px"),"band rim "+id);
    const area=box.querySelector(".gt-area");
    if (area) {
      check(rect(area).height===14 && rect(area).width===band.width-2,"area bounds "+id);
      for(const path of area.querySelectorAll("path")) {
        const probe=document.createElement("span");
        probe.style.color="color-mix(in srgb,var(--st) 72%,var(--ds-bg))";
        probe.dataset.st=path.dataset.st;
        row.append(probe);
        check(getComputedStyle(path).fill===getComputedStyle(probe).color,"area color "+id);
        probe.remove();
      }
    } else check(rim.strokeDasharray!=="none","empty "+id);
    const style=getComputedStyle(frame);
    check(style.borderTopWidth===(id.startsWith("init-")?"2px":"1px"),"level "+id);
    check(reference[id] && icon.shape===reference[id].shape && icon.color===reference[id].color,"graph mark "+id);
    for(const side of ["Top","Bottom","Left","Right"]) {
      check(style["border"+side+"Color"]===icon.color && parseFloat(style["border"+side+"Width"])>0,"border "+id+" "+side);
    }
    const label=rect(row.querySelector(".gt-label")), title=rect(row.querySelector(".gt-title"));
    const meter=row.querySelector(".gt-progress"), ring=meter.querySelector(".gt-ring");
    check(rect(ring).width===12 && rect(ring).height===12,"ring "+id);
    check(row.querySelectorAll(".gt-box").length===1 && !box.querySelector(".st-ico"),"one band "+id);
    const compact=label.width===216 || find(".gt-scroll").clientWidth<600;
    if(compact) {
      check(!row.querySelector(".gt-fraction").getClientRects().length &&
        !row.querySelector(".gt-counts").getClientRects().length && !row.querySelector(".gt-closing")?.getClientRects().length,"compact "+id);
      const name=row.querySelector(".gt-name").ariaLabel;
      check(name.includes(row.querySelector(".gt-fraction").textContent) &&
        (!row.querySelector(".gt-closing") || name.includes("閉じ待ち")),"accessible progress "+id);
    }
    let right=title.right;
    for(const item of meter.children){
      if(compact && item!==ring) continue;
      const r=rect(item);
      check(r.left>=right && r.right<=label.right && r.top>=label.top && r.bottom<=label.bottom &&
        r.width>0 && r.height>0 && item.scrollWidth<=item.clientWidth,"progress clipped "+id);
      right=r.right;
    }
    results[id]={st,color:icon.color,frame:rect(frame).toJSON(),progress:rect(meter).toJSON(),text:meter.innerText};
  }
  check(!find(".gt-body .sbar") && all(".gt-ring").length===frames.length,"one ring per parent");
  if(!find('[data-highlight="selected"]')) {
    for(const row of all(".gt-row[data-number]")){
      const faded=["21","22","23","32","33"].includes(row.dataset.number);
      check(+getComputedStyle(row.querySelector(".gt-box")).opacity===(faded ? .45 : 1),"opacity "+row.dataset.number);
    }
  }
  return results;
};

window.progressReady=async()=>{
  await until(()=>find('[data-number="22"]') && find(".gt-staff")?.textContent && commands()===0 && !find(".gt-link"),"progress ready");
  const scroll=find(".gt-scroll");
  scroll.scrollTop=find('[data-number="10"]').getBoundingClientRect().top-find(".gt-axis").getBoundingClientRect().bottom+scroll.scrollTop;
  await frame(); await frame();
  window.gridAudit();
};
window.progressInteractions=async reference=>{
  const audit=()=>window.progressAudit(reference);
  const signature=()=>JSON.stringify(Object.values(audit()).map(r=>[r.st,r.text,r.frame.x,r.frame.width,r.frame.height]));
  const expected=signature();
  hit('[data-toggle="20"]');
  await until(()=>!find('[data-number="21"]'),"fold done");
  audit();
  hit('[data-toggle="20"]');
  await until(()=>find('[data-number="21"]'),"reopen done");
  check(signature()===expected,"fold changed layout");
  hit('[data-group="epic-00021:done"]');
  await until(()=>!find('[data-number="22"]'),"group done");
  check(getComputedStyle(find('[data-row="epic-00021:done"] .gt-box')).opacity==="0.45","aggregate opacity");
  hit('[data-group="epic-00021:done"]');
  await until(()=>find('[data-number="22"]'),"ungroup done");
  const resize=find("[data-resize]");
  for(let i=0;i<14;i++) resize.dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowLeft",bubbles:true}));
  await frame();
  check(find(".gt-label").getBoundingClientRect().width===216,"minimum label");
  audit();
  hit('[data-number="21"] .gt-name');
  await until(()=>picked(21),"selected without details");
  check(!find(".sd-pn.is-open"),"closed on selection");
  hit('[data-number="21"] .gt-box');
  await until(()=>picked(21) && find(".gt-detail .sd-pn.is-open"),"select done");
  const box=picked(21).querySelector(".gt-box");
  await Promise.all(box.getAnimations().map(a=>a.finished));
  check(getComputedStyle(box).opacity==="1" && getComputedStyle(box).outlineWidth==="3px","selection emphasis");
  audit();
  hit("[data-help]");
  const help=find(".gt-help").textContent;
  check(["状態色","上辺","薄く","全範囲","配下 Issue","表示範囲","円","閉じ待ち","表示列","計算段"].every(word=>help.includes(word)) &&
    !/青い枠|直下の完了数/.test(help),"legend");
  hit("[data-help]");
  await Promise.all(find(".gt-detail .sd-pn").getAnimations().map(a=>a.finished));
  hit("[data-locate]");
  await frame(); await frame();
  const rect=picked(21).querySelector(".gt-progress").getBoundingClientRect();
  const panel=find(".gt-detail .sd-pn").getBoundingClientRect();
  check(rect.top>=find(".gt-axis").getBoundingClientRect().bottom &&
    (rect.right<=panel.left || rect.bottom<=panel.top),"selected progress covered");
  check(picked(21) && find(".gt-info").textContent.includes("直下 残り0 完了1 取りやめ1 不明0"),"row details");
};

window.inputState=()=>({
  url:location.href, focus:document.activeElement.className,
  selected:all(".is-sel,[data-highlight=selected]").map(el=>el.dataset.id||el.dataset.number),
  shaded:all("[data-shaded]").map(el=>el.dataset.column||el.closest("[data-row]")?.dataset.row),
  dim:all(".is-poff").length, edges:all(".gt-link,.e.is-p1,.e.is-p2").length,
  panel:find(".sd-pn.is-open")?.getBoundingClientRect().toJSON()||null,
});
window.checkBar=box=>{
  const row=box.closest(".gt-row"),tick=find(".gt-tick[data-shaded]");
  const center=el=>{const r=el.getBoundingClientRect();return r.left+r.width/2;};
  check(picked(row.dataset.number)&&row.querySelector(".gt-label[data-shaded]"),"row");
  check(Math.abs(center(box)-center(tick))<1&&Math.abs(center(box)-center(find(".gt-col-shade")))<1,"display column");
  if(row.dataset.number==="219")check(tick.textContent==="未定","unknown column");
};

window.crossingAudit=async ([span,edges,branch])=>{
  await window.checkRange(span);
  hit("[data-expand]");
  await until(()=>find('[data-number="33"]'),"expanded crossing");
  const chain=["12→23","23→32","32→33"], evidence=[];
  const audit=async (id,left,right,middle=null)=>{
    await frame(); await frame();
    check(picked(id),"selection "+id);
    const expected=id===12 && branch ? [...chain,"12→24"] : chain;
    check(expectedPairs(edges,id).sort().join()===expected.slice().sort().join(),"wire edges");
    const owners={12:left,23:middle??23,24:middle??24,32:right?{row:right,proxy:3}:32};
    check(all(".gt-pair").length===Number(!!right),"same row only");
    if(right){
      check(find(".gt-pair").textContent.includes("同じ集約先"),"internal edge");
      const proxy=find(`[data-number="${right}"] [data-proxy="3"]`);
      const center=el=>{const r=el.getBoundingClientRect();return (r.left+r.right)/2;};
      check(Math.abs(center(proxy)-center(find('[data-column="3"]')))<1,"hidden C column");
    }
    const labels=all("[data-bundle]").map(b=>b.textContent);
    for(const pair of expected){
      const [a,b]=pair.split("→");
      check(labels.filter(t=>t.includes("#"+a+" → issue #"+b+"（宣言")).length===1,"details "+pair);
    }
    evidence.push({id,left,right,middle,labels,...window.auditArrows(expected,owners)});
  };
  hit('[data-number="23"] .gt-name');
  await audit(23,12,null);
  for(const [a,b,left,right] of [[11,31,11,31],[10,30,10,30],[10,30,11,31],[11,31,12,null]]){
    hit(`[data-toggle="${a}"]`);
    hit(`[data-toggle="${b}"]`);
    await audit(23,left,right);
  }
  hit('[data-number="12"] .gt-name');
  await audit(12,12,null);
  for(const [toggle,middle] of [[21,21],[20,20],[20,21],[21,null]]){
    hit(`[data-toggle="${toggle}"]`);
    await audit(12,12,null,middle);
  }
  hit('[data-toggle="30"]');
  await audit(12,12,30);
  return evidence;
};

window.publishTeam=()=>window.publish({
  schema:"orca-web.worktree-summary/v1",connection:{state:"connected"},
  worktrees:[[4,[["p"]]],[58,[["a","p"],["b","p"]]],[218,[["c","p"]]],[59,[["d"]]],[219,[["e","d"]]]]
    .map(([n,agents])=>({id:"w"+n,project:{id:"p"},path:"/example/"+n,branch:"branch-"+n,
      agents:agents.map(([id,parent])=>({id,mark:"working",parent:parent?{id:parent}:null}))})),
});
window.teamAudit=async ([ids,arrows])=>{
  await frame(); await frame();
  const pairs=all(".gx-cmd .cl-glow").map(p=>p.parentElement.dataset.id).sort();
  const edges=all(".gt-link").flatMap(el=>el.dataset.pairs.split(","));
  check(pairs.join()===ids.join(),"team "+ids+" got "+pairs);
  check(edges.length===arrows && (!arrows || edges[0]==="58→218"),"team dependencies "+edges);
  if(!ids.length) check(!find(".cr,.gx-cmd-top [data-id]"),"stale team");
  return {pairs,inputs:window.teamInput,edges,selected:find('[data-highlight="selected"]')?.dataset.number,marks:all(".gt-marks .orca-mark").length};
};

window.checkStaff = async () => {
  const counts = [[4,1],[58,2],[221,1],[303,1],[507,1],[512,3],[513,2]];
  const publish = groups=>window.publish({
    schema:"orca-web.worktree-summary/v1",connection:{state:"connected"},
    worktrees:groups.map(([n,count])=>({id:"w"+n,path:"/example/"+n,project:{id:"p"},
      agents:Array.from({length:count},(_,i)=>({id:n+"-"+i,name:"<member "+i+">",mark:"working"}))})),
  });
  const expected = counts.flatMap(([n,count])=>Array.from({length:count},(_,i)=>n+"-"+i)).sort();
  const rect = el=>el.getBoundingClientRect();
  const row = n=>find(`[data-number="${n}"]`);
  const audit = async () => {
    await frame(); await frame();
    check(all(".gt-dot").map(el=>el.dataset.agentId).sort().join()===expected.join(),"all 11 IDs");
    for (const dot of all(".gt-dot")) {
      const r=rect(dot), owner=dot.closest(".gt-row"), box=rect(owner.querySelector(".gt-box"));
      const tick=rect(find(`[data-column="${dot.dataset.col}"]`));
      check(rect(owner.closest(".gt-unit")).height===22 && r.width===6,"dot size");
      check(Math.abs(r.top+3-box.top)<1 || Math.abs(r.top+3-box.top-8)<1,"dot top");
      check(r.left>=tick.left && r.right<=tick.right && getComputedStyle(dot).pointerEvents==="none","dot bounds");
      const label=owner.querySelector(".gt-label");
      check(rect(label.querySelector(".gt-marks")).right<=rect(label).right,"label overflow");
    }
  };
  publish(counts);
  await audit();
  hit('[data-toggle="1"]');
  await audit();
  const dots = [...row(50).querySelectorAll(".gt-dot")].map(rect);
  check(dots.length===5 && dots[4].top===dots[0].top+8,"four plus one");
  const col=rect(find('[data-column="2"]'));
  dots.forEach((r,i)=>check(Math.abs(r.left+3-(col.left+col.width/2+(i===4?0:i-1.5)*9))<1,"band center"));
  hit('[data-agents="50"] [data-more]');
  check(all(".gt-person").length===5 && find(".gt-roster").textContent.includes("経過 不明"),"all names");
  publish(counts);
  await audit();
  check(document.activeElement===find("[data-close-roster]"),"close focus on refresh");
  hit("[data-close-roster]");
  hit("[data-expand]");
  await audit();
  const name=row(58).querySelector(".gt-name");
  for (const selector of ['[data-pr="open"][title*="#808"]','[data-mg="ok"]','[data-ci="running"]',
    '[aria-label="worktree branch-58"]','[aria-label="保証 strict"]','small']) {
    const item=name.querySelector(selector);
    check(item && (rect(item).width>0)===(innerWidth>=600),"metadata "+selector);
    if (innerWidth>=600) check(rect(item).right<=rect(name).right+1,"metadata overflow "+selector);
  }
  check(name.querySelector("small").textContent==="人 2" && rect(name.querySelector(".st-ico")).width>0,"human/state");
  check(rect(name.querySelector(".gt-title")).height<=22,"single line");
  check(row(4).querySelector(".gt-dot").dataset.col===row(4).dataset.stage,"own last");
  for (const n of [2,3,4,5,12]) {
    publish([[58,n]]);
    await frame(); await frame();
    const marks=row(58).querySelectorAll(".gt-marks .orca-mark"), max=innerWidth<600?2:4;
    check(marks.length===(n>max?max-1:n),"left limit "+n);
    if (n>max) check(row(58).querySelector("[data-more]").textContent==="+"+(n-max+1),"remaining");
    const dots=[...row(58).querySelectorAll(".gt-dot")].map(rect);
    check(dots.length===n && dots.every((r,i)=>!i || r.left>=dots[i-1].right-.1),"crowded issue");
  }
  hit('[data-toggle="4"]');
  await frame(); await frame();
  const crowded=[...row(4).querySelectorAll(".gt-dot")].map(rect);
  check(crowded.length===12 && crowded[8].bottom<=rect(row(4).querySelector(".gt-band")).bottom+1,"crowded band");
};

function sendStaff(rows) {
  window.publish({schema:"orca-web.worktree-summary/v1",connection:{state:"connected"},
    worktrees:rows.map(([n,agent])=>({id:"w"+n,path:"/example/"+n,project:{id:"p"},agents:[agent]}))});
}
window.checkPalette = async () => {
  hit("[data-expand]");
  const marks=["working","blocked","waiting","done","sleeping","unknown","working"];
  const labels=["作業中","許可待ち","入力待ち","完了","スリープ","不明","監視中"];
  const dark=matchMedia("(prefers-color-scheme: dark)").matches;
  const colors=dark?["3ddc84","ffc93c","6f9dff","7f889a","6f7889","b79bff","3ddc84"]:
    ["0b8a4a","a86e00","2457c5","7d8696","848d9c","7048c0","0b8a4a"];
  const rgb=hex=>"rgb("+hex.match(/../g).map(x=>parseInt(x,16)).join(", ")+")";
  sendStaff([4,58,221,303,507,512,513].map((n,i)=>[n,{id:"s"+i,mark:marks[i],agentType:"C",
    workingMode:i===6?"monitoring":null,elapsedFrom:"2026-11-04T11:47:00Z"}]));
  await frame(); await frame();
  const results=[];
  for (const [i,label] of labels.entries()) {
    const button=find(`[data-person="s${i}"]`), icon=button.querySelector(".orca-mark");
    const dot=find(`.gt-dot[data-agent-id="s${i}"]`), style=getComputedStyle(dot);
    check(style.backgroundColor===rgb(colors[i]) && getComputedStyle(icon).backgroundColor===rgb(colors[i]),"palette "+i);
    check(style.boxShadow.includes(rgb(dark?"111318":"ffffff")+" 0px 0px 0px 1px") &&
      style.boxShadow.includes(rgb(dark?"e6e9ef":"1c2230")+" 0px 0px 0px 2px"),"rim "+style.boxShadow);
    check(icon.innerText==="C" && (marks[i]!=="working" || getComputedStyle(icon).outlineWidth==="1px"),"left mark");
    button.click();
    check(find(".gt-person").textContent.includes(label) && find(".gt-person").textContent.includes("経過 3m"),label);
    hit("[data-close-roster]");
    results.push([label,style.backgroundColor,style.boxShadow]);
  }
  return results;
};
window.checkVertical = async () => {
  sendStaff([[1,{id:"boss",mark:"working"}],[50,{id:"first",mark:"working",parent:{id:"boss"}}],
    [51,{id:"second",mark:"waiting",parent:{id:"boss"}}]]);
  hit('[data-number="1"] .gt-name');
  await until(()=>commands()===2,"two vertical paths");
  const paths=all(".gx-cmd .cl-glow");
  const bends=paths.map(path=>{
    const p=t=>path.getPointAtLength(path.getTotalLength()*t).matrixTransform(path.getScreenCTM());
    const {parent,child}=path.parentElement.dataset;
    for (const [i,id] of [parent,child].entries()) {
      const r=find(`.gt-dot[data-agent-id="${id}"]`).getBoundingClientRect();
      check(Math.abs(p(i).x-r.left-r.width/2)<1 && Math.abs(p(i).y-r.top)<1,"fixed ends "+id);
    }
    check(Math.abs(p(1).x-p(0).x)<1,"same column");
    return p(.5).x-p(0).x;
  });
  check(bends[0]*bends[1]<0,"separate curves");
  // Force a narrow viewport with room to scroll the same column to either edge.
  const scroll=find(".gt-scroll"), world=find(".gt-world");
  const before=scroll.style.cssText, original=world.style.cssText;
  scroll.style.cssText+=";width:280px!important;max-width:280px;min-width:0";
  world.style.cssText+=";--label:216px;min-width:720px";
  const x=()=>find('.gt-dot[data-agent-id="boss"]').getBoundingClientRect().left+3;
  const left=()=>find(".gt-axis .gt-label").getBoundingClientRect().right;
  const right=()=>scroll.getBoundingClientRect().left+scroll.clientWidth;
  await frame(); await frame();
  for (const edge of [left, right]) {
    const target=edge()+(edge===left?6:-6);
    scroll.scrollLeft+=x()-target;
    await frame(); await frame(); await frame();
    check(Math.abs(x()-target)<1,"horizontal fixture "+[x(),target,scroll.scrollLeft,scroll.clientWidth,scroll.scrollWidth,left(),right()]);
    const routes=all(".gx-cmd .cl-glow");
    check(routes.length===2,"both paths after scroll");
    const offsets=routes.map(path=>{
      const at=t=>path.getPointAtLength(path.getTotalLength()*t).matrixTransform(path.getScreenCTM()).x;
      for(let i=0;i<=100;i++) check(at(i/100)>=left() && at(i/100)<=right(),"curve clipped by fixed column or viewport");
      return at(.5)-x();
    });
    check(Math.abs(offsets[0]-offsets[1])>1,"separate at edge");
  }
  scroll.style.cssText=before;
  world.style.cssText=original;
  scroll.scrollLeft=0;
  await frame(); await frame();
};

window.reassign = () => sendStaff([[4,{id:"p",mark:"working"}],
  [58,{id:"new",mark:"waiting",parent:{id:"p"}}],[218,{id:"a",mark:"working",parent:{id:"p"}}]]);

window.checkCeiling = async () => {
  sendStaff([[50,{id:"lead",mark:"working"}],[512,{id:"child",mark:"working",parent:{id:"lead"}}],
    [513,{id:"far",mark:"working",parent:{id:"lead"}}]]);
  hit('[data-number="50"] .gt-name');
  await until(()=>commands()===2 && find('.gx-cmd [data-child="far"]'),"two issue ends");
  const near=find('.gt-dot[data-agent-id="child"]').getBoundingClientRect();
  const far=find('.gx-cmd [data-child="far"] .cl-glow');
  for (let i=0;i<=100;i++) {
    const p=far.getPointAtLength(far.getTotalLength()*i/100).matrixTransform(far.getScreenCTM());
    check(Math.hypot(p.x-near.left-3,p.y-near.top-3)>4,"path through other child");
  }
  hit('[data-toggle="50"]');
  sendStaff([[50,{id:"lead",mark:"working"}],[512,{id:"child",mark:"working",parent:{id:"lead"}}]]);
  await until(()=>commands()===1,"folded pair");
  const scroll=find(".gt-scroll");
  scroll.style.cssText+=";min-height:0;max-height:64px;height:64px";
  scroll.style.flex="none";
  const edge=()=>find(".gt-axis").getBoundingClientRect().bottom;
  const point=()=>find('.gt-dot[data-agent-id="lead"]').getBoundingClientRect().top;
  scroll.scrollTop+=point()-edge();
  await frame(); await frame(); await frame();
  check(Math.abs(point()-edge())<1,"row below sticky header "+[point(),edge(),scroll.scrollTop,scroll.clientHeight,scroll.scrollHeight]);
  const path=find(".gx-cmd .cl-glow");
  const middle=path.getPointAtLength(path.getTotalLength()/2).matrixTransform(path.getScreenCTM());
  check(middle.y>edge()+3,"visible folded arc");
};
