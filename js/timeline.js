// The scale owns one animation frame loop. Only the day buttons are transformed.
const archiveFiles=['2026-12','2026-11','2026-10'];
function createTimeline(nav, { geo, text, summary, category, shortDate, escape, score, jump, filter, loadArchive, showArchive }) {
  const scale = nav.querySelector('.scale');
  const label = nav.querySelector('.peek');
  const detail = nav.querySelector('.day-lines');
  const controls = scale.querySelector('.timeline-inline-controls');
  const recent = nav.querySelector('#timeline-recent');
  const older = nav.querySelector('#timeline-older');
  const olderLabel = older.querySelector('[data-nav-label]');
  const olderRange = older.querySelector('[data-nav-range]');
  const historyNote = nav.querySelector('#timeline-history-status');
  const archiveRows = new Map();
  const inset = 22;
  const controlHeight=32, initialCount=5, growBy=6;
  let requested=geo?initialCount:Infinity;
  let liveDays = new Map(), offset=0, chunk=0, loading=false, wheelAt=-Infinity, zoomed=!geo;
  let filling=false, destroyed=false;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const SEV_RANK = { unknown: 0, low: 1, medium: 2, high: 3, critical: 4 };
  let ticks = [], dates = [], days = new Map(), active = -1, pointer = null, previewIndex = -1;
  let height, step, origin, gap, up, frame, hoverTimer, selectedY;
  const count = day => geo ? summary(day.items.length) : `${day.rows.length} CVE`;
  const minimumPitch = wide=>wide?14:32;
  const inlineGap = (wide=zoomed)=>wide?10:14;
  const trackEnd = (wide=zoomed)=>Math.max(inset,height-controlHeight-inlineGap(wide)-3);
  const viewportLimit = (wide=zoomed)=>Math.max(1,
    1+Math.floor((trackEnd(wide)-inset)/minimumPitch(wide)));
  const pageSize = ()=>Math.min(days.size,viewportLimit(),requested);
  const maxOffset = ()=>Math.max(0,days.size-pageSize());
  const canOlder = ()=>offset<maxOffset() || chunk<archiveFiles.length;
  const canGrow = ()=>geo && dates.length<viewportLimit(true) &&
    (offset+dates.length<days.size || chunk<archiveFiles.length);

  function updateNav() {
    recent.disabled=!offset;
    recent.hidden=!offset;
    older.disabled=loading || (!canGrow()&&!canOlder());
    olderLabel.textContent=loading?text('Caricamento…','Loading…'):
      canGrow()?text('Più giorni','More days'):
      canOlder()?(geo?text('Scorri indietro ↓','Older dates ↓'):text('Più giorni ↓','More days ↓')):text('Fine archivio','End of archive');
    olderRange.textContent=dates.length
      ? [shortDate(dates[0]),dates.length>1?shortDate(dates.at(-1)):''].filter(Boolean).join('–') : '';
    older.setAttribute('aria-busy',String(loading));
    if (geo) older.setAttribute('aria-expanded',String(zoomed));
    else older.removeAttribute('aria-expanded');
    older.setAttribute('aria-label',[olderLabel.textContent,olderRange.textContent].filter(Boolean).join(' · '));
  }
  function allDays() {
    return new Map([...liveDays,...archiveRows].sort(([a],[b])=>b.localeCompare(a)));
  }
  async function loadNextMonth() {
    if (loading || chunk>=archiveFiles.length) return false;
    loading=true;
    updateNav();
    try {
      const loaded=await loadArchive(archiveFiles[chunk]);

      for (const [date,items] of Object.entries(loaded)) {
        if (liveDays.has(date)) continue;
        const entries = new Map();
        for (const it of items) for (const [code,severity,score] of it.c) {
          if (!entries.has(code)) entries.set(code,{code,severity,score,id:it.i});
        }
        const rows=[...entries.values()].sort((a,b)=>(b.score??-1)-(a.score??-1));
        const severity=rows.reduce((best,row)=>(SEV_RANK[row.severity]??0)>SEV_RANK[best]?row.severity:best,'unknown');
        archiveRows.set(date,{date,items,rows,severity,archived:true});
      }
      ++chunk;
      days=allDays();
      historyNote.textContent=text('Giorni d’archivio aggiunti. Copertura parziale.','Archived days added. Coverage is partial.');
      return true;
    } catch {
      historyNote.textContent=text('Archivio non disponibile. Riprova.','Archive unavailable. Try again.');
      return false;
    } finally { loading=false; updateNav(); }
  }
  async function fillViewport() {
    if (geo || filling || loading || destroyed || !nav.clientHeight || !liveDays.size || offset ||
        days.size>=viewportLimit() || chunk>=archiveFiles.length) return;
    filling=true;
    nav.setAttribute('data-filling','');
    let changed=false;
    try {
      while (!destroyed && !offset && nav.clientHeight && days.size<viewportLimit() && chunk<archiveFiles.length) {
        if (!await loadNextMonth()) break;
        changed=true;
      }
    } finally {
      filling=false;
      nav.removeAttribute('data-filling');
      if (changed && !destroyed) layout(offset);
    }
  }
  async function turn(delta, amount) {
    if (delta<0) {
      if (offset>0) layout(offset-amount);
      return;
    }
    if (offset<maxOffset()) { layout(offset+amount); return; }
    if (await loadNextMonth()) layout(offset+amount);
  }
  async function grow() {
    if (loading || !canGrow()) return;
    const target=Math.min(viewportLimit(true),Math.max(requested,dates.length)+growBy);
    if (days.size-offset<target && chunk<archiveFiles.length && !await loadNextMonth()) return;
    const next=Math.min(target,days.size-offset);
    if (next<=dates.length) return;
    requested=next;
    zoomed=requested>initialCount;
    layout(offset);
  }
  const position = i => origin + step * i;
  const px = v => v + 'px';
  const occupied = y => active>=0 &&
    y >= selectedY-(up?gap:12) && y <= selectedY+(up?12:gap);
  function nearest(y) {
    let pick=-1, distance=Infinity;
    ticks.forEach((t,i)=>{
      const anchor=i===active?selectedY:position(i);
      if (i!==active&&occupied(anchor)) return;
      if (Math.abs(anchor-y)<distance) { pick=i;distance=Math.abs(anchor-y); }
    });
    return pick;
  }

  function placeControls() {
    const last=ticks.at(-1);
    // Keep the command attached to the last displayed tick during the zoom animation.
    const bottom=last?(active>=0?position(ticks.length-1):last.y):trackEnd();
    const top=Math.max(0,Math.min(height-controlHeight,bottom+inlineGap()));
    controls.style.top=px(top);
    scale.style.height=px(top+controlHeight);
    controls.inert=occupied(top+controlHeight/2);
  }
  function anchorPreview() {
    const t=ticks[previewIndex];
    if (!label.hidden && t) label.style.top=px(Math.min(height-inset,Math.max(inset,t.y)));
  }
  function animate() {
    frame = null;
    let moving = false;
    const center = pointer == null ? -100 : nearest(pointer);
    const mix = reduce.matches ? 1 : .26;
    const density=1-Math.exp(-Math.max(0,dates.length-initialCount)/16);
    ticks.forEach((t, i) => {
      const d = i - center;
      const weight = active >= 0 ? +(i === active) : center<0 ? 0 : Math.exp(-d*d/2);
      const y = i===active?selectedY:position(i);
      // The hit region does not shift on hover. Opening a day clears only the space it occupies.
      const obscure = i!==active && occupied(y);
      const idle = i%7 ? (i%3 ? 9 : 12) : 18;
      const width=idle*(1-.44*density)*(1-weight)+(56-10*density)*weight;
      const thick=1-.44*density+weight*(1-.22*density);
      // The lens affects only the line inside the button, not its hit area.
      const lens=reduce.matches||active>=0||center<0||i===0||i===ticks.length-1 ? 0 :
        Math.sign(d)*Math.min(7,step*.24)*Math.exp(-((Math.abs(d)-1)**2)/2.4);
      const alpha = obscure?0:.78+.22*weight;
      t.y += (y-t.y)*mix;
      t.width += (width-t.width)*mix;
      t.thick += (thick-t.thick)*mix;
      t.lens += (lens-t.lens)*mix;
      t.alpha += (alpha-t.alpha)*mix;
      moving ||= Math.abs(y-t.y)+Math.abs(width-t.width)+Math.abs(thick-t.thick)*6+Math.abs(alpha-t.alpha)*8+Math.abs(lens-t.lens) > .13;
      t.el.style.transform = `translateY(${t.y-t.hit/2}px)`;
      t.el.firstChild.style.transform = `translateY(${t.lens}px) scale(${t.width/60},${t.thick})`;
      t.el.style.opacity = t.alpha;
      t.el.toggleAttribute('inert',obscure);
    });
    anchorPreview();
    placeControls();
    if (moving) schedule();
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(animate);
  }
  function clear() {
    clearTimeout(hoverTimer);
    label.hidden = true;
    detail.getAnimations({subtree:true}).forEach(a => a.cancel());
    detail.replaceChildren();
    if (active >= 0) ticks[active]?.el.setAttribute('aria-expanded', 'false');
    active = -1;
    pointer = null;
    previewIndex = -1;
    schedule();
  }
  function preview(i) {
    if (active >= 0 || !ticks[i]) return;
    const day = days.get(dates[i]);
    label.innerHTML = `<strong>${shortDate(dates[i])}</strong>${day.archived?'· '+text('Archivio','Archive')+' · ':''}${count(day)}`;
    previewIndex = i;
    label.hidden = false;
    anchorPreview();
  }
  function open(i) {
    if (!ticks[i]) return;
    const y = position(i);
    const closing = active === i;
    clear();
    if (closing) return;
    const day = days.get(dates[i]);
    const rows = day.rows.slice(0,3);
    const rest = day.rows.length - rows.length;
    const size = parseFloat(getComputedStyle(nav).fontSize);
    const line = Math.max(34, size*2.35);
    const extra = rest || !rows.length;
    gap = line*(rows.length + (extra ? 1 : 0)) + 18;
    const pinnedY=Math.max(inset,Math.min(height-inset,y));
    up=pinnedY+gap>height-inset && pinnedY>height/2;
    selectedY=up?Math.min(height-inset,Math.max(inset+gap,pinnedY)):
      Math.max(inset,Math.min(height-inset-gap,pinnedY));
    active = i;
    ticks[i].el.setAttribute('aria-expanded','true');
    const head = document.createElement('button');
    head.className = 'pinned';
    head.innerHTML = `<strong>${shortDate(day.date)}</strong>${count(day)}`;
    head.style.top = px(selectedY);
    head.type='button';
    head.onclick = () => day.archived ? showArchive(day) : filter(day.date);
    detail.append(head);
    const first = up ? selectedY-gap+line/2+6 : selectedY+line+4;
    function makeRow(r) {
      const el = document.createElement('button');
      el.className = 'day-entry ' + (geo ? '' : 'sev-'+r.severity) + (day.archived?' archived':'');
      el.style.height = px(line);
      el.innerHTML = `<span>${escape(geo ? category(r.code) : r.code)}</span><b>${geo ? r.total : score(r.score)}</b><i></i>`;
      el.type = 'button';
      if (!geo) {
        const rating = r.score == null ? '' : ' · CVSS '+score(r.score);
        el.setAttribute('aria-label', r.code+rating+' · '+text('Vai alla notizia','Go to story'));
      }
      el.onclick = () => day.archived ? showArchive(day,r.code) :
        geo ? filter(day.date,r.code) : jump(r.id,r.code);
      return el;
    }
    const original = rows.map((r, n) => {
      const el = makeRow(r), end = first + line*n;
      el.style.top = px(end);
      detail.append(el);
      if (!reduce.matches) el.animate([
        {translate:`0 ${height-end+line}px`,opacity:0}, {opacity:1, offset:.35}, {translate:'0 0',opacity:1}
      ], {duration:Math.min(920, 600 + (height-end)*.34),delay:n*88,fill:'backwards',easing:'cubic-bezier(.16,.76,.22,1)'});
      return el;
    });
    if (extra) {
      const el = document.createElement('button');
      el.className = 'tl-more';
      const closedTop = first + rows.length*line;
      const closedText = rest ? `+${rest} ${text('altre','more')}  →` :
        day.items.length ? summary(day.items.length)+' →' : text('Nessuna notizia', 'No stories');
      el.style.top = px(closedTop);
      el.textContent = closedText;
      el.disabled = !day.items.length;
      el.type = 'button';
      detail.append(el);
      if (!reduce.matches) el.animate([{opacity:0},{opacity:1}],{delay:500,duration:260,fill:'backwards'});
      if (!rest) {
        el.onclick = () => day.archived ? showArchive(day) : filter(day.date);
      } else {
        const closedLayout = {selectedY,gap,up};
        const list = document.createElement('div');
        list.id = 'timeline-expanded-day';
        list.className = 'day-expanded-rows';
        list.hidden = true;
        list.setAttribute('role','group');
        list.setAttribute('aria-label',shortDate(day.date)+' · '+count(day));
        detail.insertBefore(list,el);
        el.setAttribute('aria-expanded','false');
        el.setAttribute('aria-controls',list.id);
        const others=day.rows.slice(rows.length).map(makeRow);
        const slide = (node,before) => {
          if (reduce.matches) return;
          const dy=before-node.getBoundingClientRect().top;
          if (Math.abs(dy)>1) node.animate([{translate:`0 ${dy}px`},{translate:'0 0'}],
            {duration:220,easing:'cubic-bezier(.2,.8,.25,1)'});
        };
        el.onclick = e => {
          const opening=list.hidden;
          const previous=el.getBoundingClientRect().top;
          const previousHead=head.getBoundingClientRect().top;
          detail.getAnimations({subtree:true}).forEach(a=>a.cancel());
          if (opening) {
            // Reserve real room in the rail, and scroll only the list on low screens.
            const headSize=30, controlSize=30, pad=inset;
            const tall=Math.min(line*day.rows.length,Math.max(line,height-headSize-controlSize-2*pad));
            const anchor=closedLayout.up ? closedLayout.selectedY-tall-headSize+controlSize/2 :
              closedLayout.selectedY-headSize/2;
            const top=Math.max(pad,Math.min(height-headSize-tall-controlSize-pad,anchor));
            selectedY=top+headSize/2;
            gap=tall+controlSize+18;
            up=false;
            head.style.top=px(selectedY);
            list.style.top=px(top+headSize);
            list.style.height=px(tall);
            for (const row of original) row.style.top='';
            list.append(...original,...others);
            list.hidden=false;
            list.scrollTop=0;
            el.style.top=px(top+headSize+tall+controlSize/2);
            el.textContent=text('Mostra meno','Show fewer')+' ↑';
            el.setAttribute('aria-expanded','true');
            if (!reduce.matches) {
              const crop=Math.max(0,100-rows.length*line*100/tall);
              list.animate([{clipPath:`inset(0 0 ${crop}% 0)`},{clipPath:'inset(0)'}],
                {duration:230,easing:'cubic-bezier(.2,.8,.25,1)'});
              for (const [j,row] of others.entries()) row.animate([{opacity:0,translate:'0 -8px'},{opacity:1,translate:'0 0'}],
                {duration:190,delay:Math.min(120,j*14),fill:'backwards',easing:'ease-out'});
            }
            if (e.detail===0) others[0]?.focus({preventScroll:false});
          } else {
            ({selectedY,gap,up}=closedLayout);
            head.style.top=px(selectedY);
            list.hidden=true;
            original.forEach((row,n)=>{
              row.style.top=px(first+line*n);
              detail.insertBefore(row,list);
            });
            el.style.top=px(closedTop);
            el.textContent=closedText;
            el.setAttribute('aria-expanded','false');
          }
          slide(head,previousHead);
          slide(el,previous);
          schedule();
        };
      }
    }
    schedule();
  }
  function layout(start = offset) {
    const previous=new Map(ticks.map(t=>[t.el.dataset.date,t]));
    const focused=scale.contains(document.activeElement)?document.activeElement.dataset.date:null;
    const inlineFocus=controls.contains(document.activeElement)?document.activeElement:null;
    clear();
    height = nav.clientHeight;
    if (!height) return;
    const length=pageSize();
    offset=Math.max(0,Math.min(maxOffset(),start));
    dates = Array.from(days.keys()).slice(offset,offset+length);
    const end=trackEnd();
    origin=length===1?end:inset;
    step=length>1?(end-origin)/(length-1):0;
    nav.dataset.zoom=zoomed?'wide':'compact';
    updateNav();
    ticks = dates.map((date,i) => {
      const old=previous.get(date);
      const el = old?.el || document.createElement('button');
      const day = days.get(date);
      const sev = geo ? null : (day?.severity || 'unknown');
      const hit=Math.min(30,Math.max(9,step-1));
      el.type='button';
      el.className = 'tick' + (sev ? ' sev-' + sev : '') + (day.archived?' archived':'');
      el.style.height = px(hit);
      el.dataset.date = date;
      if (sev) el.dataset.severity = sev;
      el.tabIndex = (focused && dates.includes(focused)?date===focused:i===0) ? 0 : -1;
      el.setAttribute('aria-label', shortDate(date)+' · '+(day.archived?text('Archivio','Archive')+' · ':'')+count(day) + (sev && sev !== 'unknown' ? ' · ' + sev : ''));
      el.setAttribute('aria-expanded','false');
      el.setAttribute('aria-controls','day-lines');
      if (!old) el.append(document.createElement('i'));
      return {el,hit,y:old?.y??position(i),width:old?.width??10,thick:old?.thick??1,lens:old?.lens??0,
        alpha:old?.alpha??(previous.size?0:.78)};
    });
    scale.replaceChildren(...ticks.map(t=>t.el),controls);
    cancelAnimationFrame(frame);
    animate();
    if (focused && dates.includes(focused)) ticks[dates.indexOf(focused)].el.focus({preventScroll:true});
    else if (inlineFocus) (!inlineFocus.disabled?inlineFocus:ticks.at(-1)?.el)?.focus({preventScroll:true});
  }
  older.onclick=()=>{
    if (loading) return;
    if (!geo && !offset && dates.length<viewportLimit() && chunk<archiveFiles.length) {
      void fillViewport();
      return;
    }
    if (canGrow()) { grow(); return; }
    // Paging backwards is explicit once the readable on-screen limit is reached.
    turn(1,Math.min(6,Math.max(1,pageSize()-2)));
  };
  recent.onclick=()=>turn(-1,Math.max(1,pageSize()-2));
  nav.addEventListener('wheel',e=>{
    if (loading || e.ctrlKey || e.metaKey || Math.abs(e.deltaY)<=Math.abs(e.deltaX) ||
        !scale.contains(e.target) || e.target.closest('.day-expanded-rows')) return;
    const delta=Math.sign(e.deltaY);
    if ((delta<0 && !offset) || (delta>0 && !canOlder())) return;
    e.preventDefault();
    const now=performance.now();
    if (now-wheelAt<140) return;
    wheelAt=now;
    turn(delta,Math.min(4,Math.max(1,pageSize()-2)));
  },{passive:false});
  scale.addEventListener('pointermove', e => {
    if (active >= 0 || e.pointerType !== 'mouse') return;
    if (controls.contains(e.target)) {
      if (pointer!==null || !label.hidden) clear();
      return;
    }
    const rect = nav.getBoundingClientRect();
    pointer = Math.min(height, Math.max(0, e.clientY - rect.top));
    const i = nearest(pointer);
    if (i !== previewIndex) preview(i);
    schedule();
  });
  scale.addEventListener('pointerleave', () => { if (active < 0) clear(); });
  scale.addEventListener('click', e => {
    if (!ticks.length || controls.contains(e.target) || e.target.closest('.day-lines')) return;
    const rect = nav.getBoundingClientRect();
    const y = Math.min(height, Math.max(0, e.clientY - rect.top));
    const direct=ticks.findIndex(t=>t.el===e.target.closest('.tick'));
    if (e.detail===0 && direct>=0) { open(direct); return; }
    if (active>=0 && occupied(y) && direct!==active) return;
    open(nearest(y));
  });
  nav.addEventListener('keydown', e => {
    const i = ticks.findIndex(t=>t.el === e.target);
    if (e.key === 'Escape' && active >= 0) {
      e.preventDefault();
      e.stopPropagation();
      ticks[active].el.focus({preventScroll:true});
      clear();
    } else if (i >= 0 && ['ArrowDown','ArrowUp','Home','End'].includes(e.key)) {
      e.preventDefault();
      const next = e.key==='Home' ? 0 : e.key==='End' ? ticks.length-1 : i+(e.key==='ArrowDown'?1:-1);
      if (!ticks[next]) return;
      clear();
      ticks[i].el.tabIndex=-1;
      ticks[next].el.tabIndex=0;
      ticks[next].el.focus({preventScroll:true});
      pointer = position(next);
      preview(next);
    }
  });
  scale.addEventListener('focusin', e => {
    if (controls.contains(e.target)) { if (active<0) clear(); }
    else if (e.target.matches(':focus-visible')) preview(ticks.findIndex(t=>t.el===e.target));
  });
  nav.addEventListener('focusout', e => { if (!nav.contains(e.relatedTarget) && active < 0) clear(); });
  const dismissOutside = e => {
    if (active >= 0 && e.isTrusted && e.detail > 0 && !e.composedPath().includes(nav)) clear();
  };
  document.addEventListener('click',dismissOutside,true);
  const observer = new ResizeObserver(()=>{ layout(); void fillViewport(); });
  observer.observe(nav);
  return {
    clear,
    destroy() {
      destroyed=true;
      document.removeEventListener('click',dismissOutside,true);
      observer.disconnect();
      clearTimeout(hoverTimer);
      cancelAnimationFrame(frame);
    },
    set(items, today) {
      const buckets = new Map();
      for (const it of items) {
        if (!buckets.has(it.date)) buckets.set(it.date,[]);
        buckets.get(it.date).push(it);
      }
      liveDays = new Map();
      for (const [date,stories] of buckets) {
        const entries = new Map();
        for (const story of stories) {
          if (geo) entries.set(story.cat,{code:story.cat,total:(entries.get(story.cat)?.total || 0)+1});
          else for (const code of story.cve || []) {
            if (!entries.has(code)) entries.set(code, {code,id:story.id,severity:'unknown',...window.OBS_DATA.cves[code]});
          }
        }
        const rows = Array.from(entries.values()).sort((a,b)=>geo ? b.total-a.total : (b.score??-1)-(a.score??-1));
        let severity = 'unknown';
        if (!geo) {
          for (const story of stories) for (const code of story.cve || []) {
            const sev = window.OBS_DATA.cves?.[code]?.severity || 'unknown';
            if ((SEV_RANK[sev] ?? 0) > (SEV_RANK[severity] ?? 0)) severity = sev;
          }
        }
        liveDays.set(date,{date,items:stories,rows,severity});
      }
      days=allDays();
      layout(0);
      void fillViewport();
      return Array.from(liveDays.values()).sort((a,b)=>b.date.localeCompare(a.date));
    }
  };
}

