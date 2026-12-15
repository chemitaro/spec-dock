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
  check(!find(".gt-label img"),"unsafe title");
};
const gaps=[];
let last=0;
function sample(t){if(last)gaps.push(t-last);last=t;requestAnimationFrame(sample);}
requestAnimationFrame(sample);
window.measureGantt=async()=>{
  const results={};
  const measure=async(key,action,done)=>{
    const start=performance.now();
    action();
    await until(done,key);
    results[key]=Math.round((performance.now()-start)*10)/10;
  };
  await until(()=>commands()===1 && all("[data-number]").length===3,"initial");
  results.initial=Math.round(performance.now()*10)/10;
  const expanded=()=>all("[data-number]").length===537 && commands()===5 && all(".gt-marks .orca-mark").length===6;
  const collapsed=()=>all("[data-number]").length===3 && commands()===1;
  const range=span=>hit(`[data-range="${span}"]`);
  await measure("all",()=>range("all"),collapsed);
  await measure("expand",()=>hit("[data-expand]"),expanded);
  check(!find(".gt-link"),"unselected");
  const row=n=>hit(`[data-number="${n}"]`);
  await measure("select",()=>row(58),()=>picked(58) && find(".gt-link"));
  await measure("replace",()=>row(59),()=>picked(59) && find(".gt-prereq"));
  await measure("clear",()=>row(59),()=>!find(".gt-link")&&!find(".gt-prereq"));
  const scroll=find(".gt-scroll");
  await measure("vertical",()=>{scroll.scrollTop=3800;},()=>scroll.scrollTop===3800);
  await measure("horizontal",()=>{scroll.scrollLeft=800;},()=>scroll.scrollLeft===800);
  check(Math.abs(find(".gt-label").getBoundingClientRect().left-scroll.getBoundingClientRect().left)<2,"sticky");
  scroll.scrollTo(0,0);
  await measure("withNews",()=>{
    row(58);window.news(false);row(59);row(60);
  },()=>picked(60)&&find(".gt-link")&&find('[data-number="58"] .gt-box').textContent.includes("0体稼働"));
  await measure("restore",()=>window.news(),()=>find('[data-number="58"] .gt-box').textContent.includes("1体稼働"));
  await measure("collapse",()=>hit("[data-collapse]"),()=>collapsed()&&!find(".gt-link"));
  await measure("now",()=>range("now"),collapsed);
  await measure("next",()=>range("next"),collapsed);
  await measure("returnAll",()=>range("all"),collapsed);
  await measure("repeat",()=>{range("now");window.news(false);range("next");range("all");window.news();},
    ()=>collapsed()&&find('[data-range="all"]').ariaPressed==="true");
  window.offline();
  await until(()=>find(".gt-history").textContent.includes("前回")&&commands()===1,"hold");
  window.news();
  await until(()=>!find(".gt-history").textContent&&commands()===1,"recover");
  hit("[data-expand]");
  await until(expanded,"restore all");
  row(59);
  await until(()=>picked(59)&&find(".gt-link"),"final");
  check(all(".gt-link").some(el=>el.dataset.pairs.includes("58→59")),"real endpoints");
  check(all(".gt-link path").every(el=>!el.getAttribute("d").includes("NaN")),"finite path");
  window.geometry();
  results.over50=gaps.filter(g=>g>50).length;
  results.longest=Math.round(Math.max(...gaps)*10)/10;
  return results;
};

window.geometry = ()=>{
  const center=el=>{const r=el.getBoundingClientRect();return r.left+r.width/2;};
  const ticks=all(".gt-tick");
  for(const row of all(".gt-row[data-number]")) {
    const stage=Number(row.dataset.stage);
    if(!stage)continue;
    check(Math.abs(center(row.querySelector(".gt-end"))-center(ticks[stage-1]))<1,"off-center #"+row.dataset.number);
  }
};
window.checkColors=async()=>{
  await window.checkRange("all");
  hit("[data-expand]");
  await until(()=>commands()===5 && all(".gt-marks .orca-mark").length===6,"six agents");
  for(const state of ["ready","doing","done","blocked","unknown"]){
    const box=find(`[data-number][data-st="${state}"] .gt-box`);
    check(box && getComputedStyle(box).getPropertyValue("--st"),state);
  }
  hit('[data-number="218"]');
  await until(()=>all(".gt-link").length===2,"mixed");
  check(all(".gt-link [stroke-dasharray]").length===1,"single dashed");
  hit('[data-toggle="4"]');
  await until(()=>all(".gt-link").length===1,"folded");
  check(!find(".gt-link [stroke-dasharray]") && find(".gt-hidden"),"mixed solid");
  hit('[data-toggle="4"]');
  await until(()=>all(".gt-link").length===2,"expand again");
  find('[data-number="218"]').dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}));
  await until(()=>!find(".gt-link") && commands()===5,"escape");
  window.geometry();
  find('[data-number="58"]').scrollIntoView({block:"center"});
  await frame();
};
