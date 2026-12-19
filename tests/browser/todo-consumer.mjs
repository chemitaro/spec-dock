import assert from "node:assert/strict";

export async function exercise(data, api) {
  const {id, width, group, notes, mode, text, material, responses} = data;
  const {go, path, viewport, openDetail, until, evaluate, inside, send, sleep, requests} = api;
  const posts = () => requests.filter(([method,url]) => method==="POST" && url.endsWith("/answer")).length;
  await viewport(width);
  if (group) {
    const card = `document.querySelector('a.td-card[href$="${path}/${id}"]')`;
    for (const route of ["/todos", path]) {
      await go(route);
      await until("document.querySelector('.td-counts')");
      if (group === "closed") {
        assert(!await evaluate(`!!${card}`));
        await go(route+"?closed=1");
      }
      await until(`${card}?.closest('.td-group')?.dataset.group === "${group}"`);
    }
  }
  if(mode==="embed"){
    await go(path+"/"+id+"?embed=1");
    await until("document.querySelector('.td-answer a')");
    assert(!await evaluate("!!document.querySelector('textarea,.td-send')"));
    return;
  }
  await openDetail(id);
  if(mode==="old") await until("document.body.innerText.includes('題だけ') && document.querySelector('textarea')");
  if(mode==="race"){
    // The first tab must hold the unanswered revision before the other tab saves.
    const unanswered = "document.querySelector('.td-answer label')?.textContent === '回答' && document.querySelector('#td-answer')?.readOnly === false";
    await until(unanswered + " && document.querySelector('.td-send')");
    const {targetId}=await send("Target.createTarget",{url:await evaluate("location.href")},null);
    for(let i=0;i<120;i++){
      const s=api.popups.get(targetId);
      if(s && await evaluate("!!document.querySelector('textarea')",{s}).catch(()=>false)) break;
      await sleep(50);
    }
    const tab={s:api.popups.get(targetId)};
    assert(tab.s);
    await evaluate(`{const field=document.querySelector('textarea');field.value=${JSON.stringify(text)};
       field.dispatchEvent(new Event('input'));document.querySelector('.td-send').click()}`,tab);
    for(let i=0;i<100 && !await evaluate("!!document.querySelector('.td-answers p')",tab);i++) await sleep(40);
    assert.equal(await evaluate("document.querySelector('.td-answers p').textContent",tab),text);
    assert.equal(await evaluate(unanswered), true);
    await evaluate(`{const field=document.querySelector('textarea');field.value='旧版';field.dispatchEvent(new Event('input'));document.querySelector('.td-send').click()}`);
    await until("document.querySelector('.td-compare pre') && document.querySelector('textarea').readOnly");
    assert.deepEqual(responses,[409]);
    assert.equal(posts(),2);
    return;
  }
  await until("document.querySelector('.td-cover')");
  if (group) {
    assert.equal(await evaluate("document.querySelectorAll('.td-receipt').length"),data.receipts);
    assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.td-answers p'),p=>p.textContent)"), notes);
    assert.equal(await evaluate("document.querySelector('.td-answer label')?.textContent ?? null"),
      {blocking:"回答",pending:"訂正",collected:"追記",closed:null}[group]);
  }
  if (mode === "decision" || mode === "broken") {
    await until("document.querySelectorAll('figure[data-status]').length===2",true);
    assert(await inside(`(()=>{
      const diagrams=[...document.querySelectorAll('figure svg')];
      return diagrams.length===${mode==="broken"?1:2} && diagrams.every(svg=>
        svg.getBoundingClientRect().width>0 && svg.getBoundingClientRect().height>0 &&
        [...svg.querySelectorAll("text")].some(t=>t.getBBox().height>0 && getComputedStyle(t).fill!=="none") &&
        [...svg.querySelectorAll("line,path")].some(l=>l.getTotalLength()>0 && getComputedStyle(l).stroke!=="none"));
    })()`));
    if (mode==="broken") {
      assert(await inside("!window.ran && !document.querySelector('img') && [...document.querySelectorAll('figure')].some(f=>!f.querySelector('svg') && f.querySelector('details').open && f.innerText.includes('!include'))"));
    } else {
      assert.deepEqual(await inside("Array.from(document.querySelectorAll('main h2'),h=>h.textContent)"),data.headings);
      assert(await inside("!!document.querySelector('table') && document.documentElement.scrollWidth<=document.documentElement.clientWidth"));
      // iss-00842 T-04: the example's summary and compare render, and the original keeps the symbols.
      assert(await inside(`document.querySelector("main>.ds-summary")?.innerText.includes("推奨は a") &&
        document.querySelectorAll("main>.ds-compare table tbody tr").length===2`));
      assert.equal(await evaluate("document.querySelector('.td-body details pre').textContent"), data.body);
      assert(await evaluate(`document.querySelector('.td-reason').textContent.includes(${JSON.stringify(data.reason)}) &&
        !!(document.querySelector('.td-reason').compareDocumentPosition(document.querySelector('textarea')) & 4)`));
      assert(!requests.some(([,url])=>url===material));
      api.allow(material);
      await inside("document.querySelector('main a').click()");
      let tab;
      for(let i=0;i<100 && !tab;i++){
        tab=(await send("Target.getTargets",{},null)).targetInfos.find(t=>t.url===material && t.title==="Test material");
        if(!tab) await sleep(50);
      }
      assert(tab && api.popups.has(tab.targetId));
      assert(await evaluate('window.opener===null && document.referrer===""',{s:api.popups.get(tab.targetId)}));
      if(width===390){
        assert(await evaluate("Math.abs(document.querySelector('.td-dock').getBoundingClientRect().bottom-innerHeight)<1"));
        await evaluate("document.querySelector('.td-jump').click()");
        assert(await evaluate("document.activeElement.matches('textarea')"));
      }
      await evaluate("document.querySelector('.td-pick').click()");
      await send("Input.dispatchKeyEvent",{type:"keyDown",key:"Enter",windowsVirtualKeyCode:13,text:"\r"});
      await send("Input.dispatchKeyEvent",{type:"keyUp",key:"Enter",windowsVirtualKeyCode:13});
      assert(await evaluate("document.querySelector('textarea').value.includes('\\n')"));
    }
  }
  assert(await evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"));
  assert.equal(posts(),0);
  if(!text) return;
  await evaluate(`{const field=document.querySelector('textarea'); field.value=${JSON.stringify(text)};
    field.dispatchEvent(new Event('input')); document.querySelector('.td-send').click()}`);
  if(mode==="lost"){
    await until("document.querySelector('.td-compare pre') && document.querySelector('textarea').readOnly");
    await sleep(5500);
    assert.equal(await evaluate("document.querySelector('textarea').value"),text);
    await evaluate("document.querySelector('.td-compare button').click()");
    await until("!!document.querySelector('.td-answers p')");
  }
  await until(`document.querySelector('.td-answers p:last-of-type') && [...document.querySelectorAll('.td-answers p')].at(-1).textContent===${JSON.stringify(text)}`);
  assert.equal(posts(),1);
  assert.deepEqual(responses,[200]);
}
