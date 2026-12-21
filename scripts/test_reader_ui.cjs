// Run against a local static build with Playwright. No live articles or external requests.
const { chromium }=require('playwright');
const assert=require('node:assert/strict');
const origin=process.env.READER_BASE||'http://127.0.0.1:4188';
assert.equal(new URL(origin).hostname,'127.0.0.1');
const cats=['vulnerabilita','malware','webapp','redteam','breach','difesa','mobile','cloud','ai','network','supply','crypto','identita','ricerca','policy','ot','altro'];
const data={newest:1797814800,generatedAt:'2026-12-21T01:00:00Z',categories:cats.map(id=>({id})),
 sources:Array.from({length:24},(_,i)=>({id:'journal'+i,name:'Journal '+i})),links:{},stories:[],cves:{},
 items:Array.from({length:346},(_,i)=>({id:'a'+String(i).padStart(7,'0'),cat:cats[i%17],cats:[cats[i%17],cats[(i+5)%17]],genre:'media',
 source:'journal'+(i<150?i%10:10+Math.floor((i-150)/14)),title:'Paper moon '+i,added:1797814800-i*600,why:'Edizione di dicembre',
 why_en:'December edition',hot:i%3===0,scartata:false,refs:[],fixes:[],cve:[],poc:{available:i%2===0},known:i%3===0}))};
async function test(browser,width,lang){
 const touch=width<600, errors=[];
 const page=await browser.newPage({viewport:{width,height:830},hasTouch:touch,isMobile:touch,locale:lang});
 page.on('pageerror',err=>errors.push(err.message));
 page.setDefaultTimeout(2800);
 await page.route('**/*',r=>{
  const u=new URL(r.request().url());
  if(u.origin!==origin || r.request().method()!=='GET')return r.abort();
  const script=body=>r.fulfill({contentType:'application/javascript',body});
  if(u.pathname==='/data.js')return script('window.OBS_DATA = '+JSON.stringify(data)+';');
  if(u.pathname==='/js/editorial.js')return script('window.newsReview=it=>({observed:it.known,reported:!it.known});');
  if(u.pathname==='/prompts/index.js')return script('');
  if(u.pathname.includes('/archive/'))return r.fulfill({json:{}});
  return r.continue();
 });
 await page.goto(origin+'/?demo=poc&v=10&lang='+lang);
 await page.evaluate(()=>document.fonts.ready);
 const loc=s=>page.locator(s).first(),click=async s=>touch?loc(s).tap():loc(s).click();
 const aside='#aside ',po=aside+'.quick-options [data-key=poc]',ex=po.replace('=poc','=exploit'),all='.cats [data-do=all]';
 const favorite=aside+'[data-key=preferiti]',selection=aside+'[data-key=selezione]';
 const category=v=>'.cats [data-value='+v+']';
 const measure=()=>page.evaluate(()=>{
  const box=s=>{const b=document.querySelector(s).getBoundingClientRect();return [b.x,b.y,b.width,b.height].map(Math.round)};
  const sc=document.querySelector('#aside .scroll');
  return [box('.top'),box('#live'),box('.quick'),box('.cats'),box('.mode-views'),box('.sidebar-clear')[1]||0,sc.scrollTop,sc.clientWidth,window.scrollY,document.documentElement.scrollWidth];
 });
 let checks=0;
 async function stable(s){
  await loc(s).evaluate(n=>n.scrollIntoView({block:'nearest',behavior:'instant'}));
  await page.waitForTimeout(70);
  const old=await measure();
  await click(s);
  for(const ms of [0,70,140]){
   if(ms)await page.waitForTimeout(ms);
   const now=await measure();
   const max=await page.evaluate(()=>Math.max(0,document.scrollingElement.scrollHeight-document.scrollingElement.clientHeight));
   const expected=old.slice();expected[8]=Math.min(old[8],max);
   if(!old[5]||!now[5])expected[5]=now[5];
   assert.deepEqual(now,expected,JSON.stringify({width,s,now,expected}));checks++;
  }
 }
 assert.equal(await page.locator('#demo-trigger,#sample-list').count(),0);
 assert.equal((await loc(po).textContent()).trim(),'PoC');
 assert.ok(!new URL(page.url()).searchParams.has('demo'));
 // Ten sources have exactly 15 stories each, the other fourteen have 14.
 await page.evaluate(()=>scrollTo(0,680));
 if(touch)await click('#filt');
 if(await loc('#source-choices').isHidden())await click('[data-do=sourceChoices]');
 for(const [selector,rows,small,large] of [[all,'.cats',10,17],['[data-do=moreSources]','#source-choices',10,24]]){
  const button=loc(selector);
  await button.evaluate(n=>{
   const sc=n.closest('.scroll');
   sc.scrollTop+=n.getBoundingClientRect().top-sc.getBoundingClientRect().top-sc.clientHeight*.55;
  });
  const point=()=>button.evaluate(n=>{
   const sc=n.closest('.scroll'),box=n.getBoundingClientRect();
   return [sc.scrollTop,box.y,scrollY,document.elementFromPoint(box.x+22,box.y+22)?.closest('button')===n];
  });
  const start=await point();
  assert.ok(start[0]>0 && start[3],JSON.stringify({width,selector,start}));
  const visible=()=>page.locator(rows+' .choice:visible').count();
  assert.equal(await visible(),small);
  for(const size of [large,small]){
   await click(selector);
   for(const ms of [85,240]){
    await page.waitForTimeout(ms);
    const current=await point();
    assert.equal(current[2],start[2]);
    assert.ok(current[3],JSON.stringify({width,selector,current,start}));
   }
   if(size===small)assert.deepEqual(await point(),start);
   else assert.ok((await point())[1]>=start[1]);
   assert.equal(await visible(),size);
  }
 }
 const search=loc('[data-search=fonte]');
 await search.fill('Journal 23');
 assert.equal(await page.locator('#source-choices .choice:visible').count(),1);
 await click('#source-other [data-value=journal23]');
 await search.fill('');
 assert.match(await loc('[data-do=moreSources]').getAttribute('aria-label'),/Journal 23/);
 await click('.sidebar-clear');
 if(touch)await click('#aside [data-do=apply]');
 for(const top of [670,100000]){
  await page.evaluate(y=>scrollTo(0,y),top);
  if(touch)await click('#filt');
  await stable(po);
  assert.equal(await page.locator('#list .it').count(),24);
  assert.equal(await page.locator('#list .reported-poc').count(),24);
  await stable(ex);
  assert.ok(await page.locator('#list .it').evaluateAll(ns=>ns.every(n=>Number(n.dataset.k.slice(1))%6===0)));
  await stable('.sidebar-clear');await stable(favorite);
  assert.equal(await page.locator('#list .empty').count(),1);
  await stable(selection);
  await click(all);await page.waitForTimeout(330);
  assert.equal(await page.locator('.cats .choice:visible').count(),17);
  for(const c of ['webapp','redteam','ai','network','supply','crypto','identita','mobile','altro','ot','altro','policy'])await stable(category(c));
  await click(all);await page.waitForTimeout(330);assert.equal(await page.locator('.cats .choice:visible').count(),10);
  await stable('.cats [data-do=clear]');
  if(touch)await click('#aside [data-do=apply]');
  await stable('[data-order-mode=featured]');await stable('[data-order-mode=featured]');
  await stable('[data-order-mode=advisories]');await stable('[data-order-mode=advisories]');
 }
 assert.deepEqual(errors,[]);
 console.log(width,lang,checks,'stable frames');
 await page.close();
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined});
 try {await Promise.all([[1440,'en'],[1024,'it'],[390,'en'],[320,'it']].map(args=>test(browser,...args)))}
 finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
