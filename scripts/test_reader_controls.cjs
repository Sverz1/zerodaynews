// Browser checks with isolated storage, fictional news and no external network.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const root=process.env.READER_BASE||'http://127.0.0.1:4192';
assert.equal(new URL(root).hostname,'127.0.0.1');
async function check(browser,width,lang){
  const touch=width<600,errors=[];
  const p=await browser.newPage({viewport:{width,height:820},hasTouch:touch,isMobile:touch,locale:lang,
    reducedMotion:touch?'reduce':'no-preference'});
  p.on('pageerror',err=>errors.push(err.message));
  p.setDefaultTimeout(3800);
  const items=Array.from({length:80},(_,i)=>({id:'s'+String(i).padStart(7,'0'),cat:'ricerca',
    source:'journal',genre:'media',title:(i%2?'Orchid ':'Tulip ')+i,added:1797814800-i*600,
    why:'Notizia di esempio',why_en:'Sample story',refs:[],fixes:[],breaking:i%5===0,cve:i%2?[]:['SAMPLE']}));
  const data={newest:items[0].added,generatedAt:'2026-12-21T01:00:00Z',categories:[{id:'ricerca'}],
    sources:[{id:'journal',name:'Journal'}],links:{},stories:[],cves:{},items};
  let requests=0,broken=false;
  await p.route('**/*',async r=>{
    const url=new URL(r.request().url());
    if(url.origin!==root || r.request().method()!=='GET')return r.abort();
    const script=body=>r.fulfill({contentType:'application/javascript',body});
    if(url.pathname==='/data.js'){
      if(r.request().resourceType()==='fetch'){
        requests++;
        assert.ok(url.searchParams.has('refresh'));
        await new Promise(resolve=>setTimeout(resolve,300));
        if(broken)return r.fulfill({status:503,body:''});
      }
      return script('// News\nwindow.OBS_DATA = '+JSON.stringify(data)+';\n');
    }
    if(url.pathname==='/prompts/index.js')return script('');
    if(url.pathname.includes('/archive/'))return r.fulfill({json:{}});
    return r.continue();
  });
  const loc=s=>p.locator(s).first();
  const tap=async s=>touch?loc(s).tap():loc(s).click();
  const side=async open=>{if(touch)await tap(open?'#filt':'#aside [data-do=apply]')};
  const unread='.mode-state [data-key=unread]',cve='#aside .cve-filter',breaking='.order-modes [data-key=breaking]';
  const reset='.sidebar-clear',all='#mark-view';
  await p.goto(root+'/?lang='+lang);
  await loc('.it').waitFor();
  await tap('#list [data-do=read]');
  await tap('#list .edge-like');
  await side(true);
  await tap(cve);
  assert.equal(await loc(cve).getAttribute('aria-pressed'),'true');
  await side(false);
  await loc(breaking).press('Enter');
  assert.equal(await p.locator('.it').count(),8);
  assert.equal(await p.locator('[data-order-mode][aria-pressed=true]').count(),0);
  await tap(breaking);
  await p.fill('#q','Tulip');
  await side(true);
  await tap(unread);
  assert.equal(await p.locator('.it').count(),24);
  await tap(all);
  assert.equal(await p.locator('.it').count(),0);
  assert.match(await loc(all).textContent(),/39/);
  await tap(all);
  assert.equal(await p.locator('.it').count(),24);
  await tap(reset);
  await side(false);
  assert.equal(await p.locator('.it.read').count(),1);
  assert.equal(await p.locator('.edge-like[aria-pressed=true]').count(),1);
  await side(true);
  await tap(cve);
  await tap(all);
  await side(false);
  await p.reload();
  await loc('.it').waitFor();
  await side(true);
  await tap(reset);
  await tap(unread);
  await side(false);
  assert.ok(await p.locator('.it').evaluateAll(ns=>ns.length===24 && ns.every(n=>n.textContent.includes('Orchid'))));
  assert.equal(await loc('#mark-view').textContent(),lang==='it'?'Segna tutte come lette':'Mark all as read');
  const stamp=()=>loc('#edition-clock').evaluate(n=>[n.textContent,getComputedStyle(n).color,n.offsetWidth,n.offsetTop]);
  const before=await stamp();
  const clickLive=()=>p.evaluate(()=>document.querySelector('#live').click());
  const clock=ms=>p.evaluate(ms=>{const old=Date.now;Date.now=()=>old()+ms},ms);
  const complete=state=>p.waitForSelector('#live[aria-busy=false][data-result='+state+']');
  await tap('#edition-clock');assert.equal(requests,0);
  await tap('#live');await clickLive();
  assert.equal(await loc('#live').getAttribute('aria-busy'),'true');
  assert.equal(await loc('#live .ic').evaluate(n=>getComputedStyle(n).animationName),touch?'none':'news-refresh');
  await complete('success');await clickLive();assert.equal(requests,1);
  assert.deepEqual(await stamp(),before);
  await p.reload();await loc('#live').waitFor();await clickLive();assert.equal(requests,1);
  await clock(5100);broken=true;await clickLive();await complete('error');assert.equal(requests,2);
  assert.deepEqual(await stamp(),before);
  broken=false;data.generatedAt='2026-12-21T01:05:00Z';data.items[1].title='Orchid updated';
  await clock(5100);await clickLive();await complete('success');assert.equal(requests,3);
  assert.ok((await loc('.it .ttl').textContent()).includes('updated'));
  assert.notEqual((await stamp())[0],before[0]);
  assert.equal(await loc('#refresh-status').evaluate(n=>n.offsetWidth),1);
  await clock(601000);
  await p.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await complete('success');assert.equal(requests,4);
  assert.deepEqual(errors,[]);
  console.log(width,lang,'filters, mark view, undo, reload, cooldown, refresh and recovery OK');
  await p.close();
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined});
  try {await Promise.all([[320,'en'],[390,'it'],[1024,'it'],[1440,'en']].map(args=>check(browser,...args)))}
  finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

