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
  items[0].poc={available:true,count:8};
  items[0].why='Notizia di esempio. Report AI per una web app. Coppia unica.';
  items[1].why='Notizia di esempio. Accesso ai musei. Coppia unica.';
  items[2].why_en='Sample story. Red Team training and network security.';
  items[3].why='Filiera digitale e crittografia. Notizia di esempio.';
  items[4].cats=['ricerca','webapp','webapp'];
  const data={newest:items[0].added,generatedAt:'2026-12-21T01:00:00Z',categories:['ricerca','webapp','redteam','ai','network','supply','crypto'].map(id=>({id})),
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
  const amounts=async (seen,newItems)=>{
    assert.deepEqual(await p.locator('.mode-state button').evaluateAll(ns=>ns.map(n=>[
      Number(n.dataset.count),getComputedStyle(n.querySelector('svg')).fill!=='none'
    ])),[[seen,!!seen],[newItems,!!newItems]]);
  };
  await amounts(0,80);
  // The actual topic buttons, the sidebar and the filtered set stay in sync.
  const first='#n-s0000000';
  const topics=first+' .topic-strip';
  assert.equal(await p.locator(topics+' button').count(),3);
  assert.equal(await p.locator('#n-s0000004 .topic-strip button').count(),2);
  const topic=key=>topics+' [data-value='+key+']';
  await tap(topic('webapp'));
  await tap(topic('ai'));
  assert.equal(await p.locator('#list .it').count(),2);
  assert.equal(await p.locator(topics+' [aria-pressed=true]').count(),2);
  assert.equal(await p.locator('#aside .cats [aria-pressed=true]').count(),2);
  await tap(topic('webapp'));
  assert.equal(await p.locator('#list .it').count(),1);
  await tap(topic('ai'));
  await amounts(0,80);
  const centered=()=>loc(first).evaluate(row=>{
    const bar=getComputedStyle(row,'::after'),r=row.getBoundingClientRect();
    const heart=row.querySelector('.edge-like svg').getBoundingClientRect();
    const dx=r.right-parseFloat(bar.right)-parseFloat(bar.width)/2-heart.left-heart.width/2;
    const dy=r.top+row.clientTop+parseFloat(bar.height)/2-heart.top-heart.height/2;
    return Math.max(Math.abs(dx),Math.abs(dy))<.5;
  });
  const badge='#list .reported-poc',detail='#list .title-detail',drawer='#list .ref-drawer';
  async function checkState(showRefs,showDetails){
    await p.waitForTimeout(350);
    assert.ok(await centered());
    assert.equal(await p.locator('#list .it').first().locator('.toggle').count(),1);
    assert.doesNotMatch(await p.locator('#list').innerText(),/Read here|Leggi qui|example\.invalid|CVE-DEMO/);
    assert.equal(await loc(badge).getAttribute('aria-expanded'),String(showRefs));
    assert.equal(await loc('#list .ref-trigger').getAttribute('aria-expanded'),String(showRefs));
    assert.equal(await loc(detail).getAttribute('aria-expanded'),String(showDetails));
    assert.equal(await loc(drawer).evaluate(n=>n.inert),!showRefs);
    assert.equal(await p.locator(drawer+' a').count(),0);
    if(showRefs){
      assert.equal(await loc(drawer).locator('table').count(),0);
      assert.equal(await loc(drawer).locator('.ref-empty').count(),1);
      assert.equal(await loc(drawer).textContent(),lang==='it'?'Nessun riferimento verificato in questa tabella.':'No verified references in this table.');
      assert.equal(await loc(drawer).evaluate(n=>n.scrollWidth<=n.clientWidth+1),true);
      assert.ok(await loc(drawer).evaluate(n=>n.getBoundingClientRect().bottom<=n.parentElement.querySelector('.reveal').getBoundingClientRect().top+1));
    }
  }
  await tap(detail);await checkState(false,true);
  await tap(badge);await checkState(true,true);
  await tap(detail);await checkState(true,false);
  await tap(badge);await checkState(false,false);
  await tap('#list .ref-trigger');await checkState(true,false);
  await tap('#list .toggle');await checkState(true,true);
  await tap(badge);await checkState(false,true);
  await tap(detail);
  await side(true);
  for(const [key,n] of Object.entries({webapp:2,ai:1,redteam:1,network:1,supply:1,crypto:1}))
    assert.equal(await loc('.cats [data-value='+key+'] .num').textContent(),String(n));
  await tap('.cats [data-value=webapp]');
  await tap('.cats [data-value=ai]');
  assert.equal(await p.locator('#list .it').count(),2);
  await tap(reset);
  await tap('.quick-options [data-key=poc]');
  await side(false);
  assert.notEqual(await loc('#active-filters [data-key=poc] > .ic').evaluate(n=>getComputedStyle(n).stroke),'none');
  await tap('#active-filters [data-key=poc]');await amounts(0,80);
  for(let mode=0;mode<2;mode++){
    await p.fill('#q','nonexistent');await amounts(0,0);
    await p.fill('#q','Report');await amounts(0,1);
    await tap('#list [data-do=read]');await amounts(1,0);
    await p.fill('#q','Coppia unica');await amounts(1,1);
    await side(true);await tap(unread);await amounts(1,1);
    await tap(unread);await side(false);
    await tap('#list [data-do=read]');await amounts(0,2);
    await p.fill('#q','');await amounts(0,80);await tap('#theme');
  }
  await tap('#list [data-do=read]');await amounts(1,79);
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
  await amounts(40,0);
  await tap(all);await amounts(1,39);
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

