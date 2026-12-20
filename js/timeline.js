// The scale owns one animation frame loop. Only the day buttons are transformed.
function createTimeline(nav, { geo, text, summary, category, shortDate, escape, score, jump, filter }) {
  const scale = nav.querySelector('.scale');
  const label = nav.querySelector('.peek');
  const detail = nav.querySelector('.day-lines');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const SEV_RANK = { unknown: 0, low: 1, medium: 2, high: 3, critical: 4 };
  let ticks = [], dates = [], days = new Map(), active = -1, pointer = null, previewIndex = -1;
  let height, step, origin, gap, up, frame, hoverTimer, selectedY;
  const count = day => geo ? summary(day.items.length) : `${day.rows.length} CVE`;
  const nearest = y => ticks.reduce((best, t, i) =>
    Math.abs(t.y - y) < Math.abs(ticks[best].y - y) ? i : best, 0);
  const position = i => origin + step * i;
  const px = v => v + 'px';

  function animate() {
    frame = null;
    let moving = false;
    const center = pointer == null ? -100 : Math.min(ticks.length-1,Math.max(0,(pointer-origin)/step));
    const mix = reduce.matches ? 1 : .24;
    ticks.forEach((t, i) => {
      const d = i - center;
      const weight = active >= 0 ? +(i === active) : Math.exp(-d*d/3.2);
      let offset = active < 0 ? 8 * d * Math.exp(-d*d/12) : selectedY - position(active);
      if (active >= 0 && (up ? i < active : i > active)) offset += up ? -gap : gap;
      const y = position(i) + offset;
      const width = (i%7 ? (i%3 ? 9 : 12) : 18) * (1-weight) + 60*weight;
      t.y += (y-t.y)*mix;
      t.width += (width-t.width)*mix;
      moving ||= Math.abs(y-t.y) + Math.abs(width-t.width) > .12;
      t.el.style.transform = `translateY(${t.y-step/2}px)`;
      t.el.firstChild.style.transform = `scale(${t.width/60},${1+weight*1.25})`;
      t.el.style.opacity = .68 + .32*weight;
    });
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
    label.innerHTML = `<strong>${shortDate(dates[i])}</strong>${count(day)}`;
    label.style.top = px(Math.min(height-18, Math.max(18, ticks[i].y)));
    label.hidden = false;
    previewIndex = i;
  }
  function open(i) {
    const y = ticks[i].y;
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
    selectedY = Math.max(17,Math.min(height-17,y));
    up = selectedY+gap > height && selectedY > height/2;
    active = i;
    ticks[i].el.setAttribute('aria-expanded','true');
    const head = document.createElement('button');
    head.className = 'pinned';
    head.innerHTML = `<strong>${shortDate(day.date)}</strong>${count(day)}`;
    head.style.top = px(selectedY);
    head.onclick = () => filter(day.date);
    detail.append(head);
    const first = up ? selectedY-gap+line/2+6 : selectedY+line+4;
    function makeRow(r) {
      const el = document.createElement('button');
      el.className = 'day-entry ' + (geo ? '' : 'sev-'+r.severity);
      el.style.height = px(line);
      el.innerHTML = `<span>${escape(geo ? category(r.code) : r.code)}</span><b>${geo ? r.total : score(r.score)}</b><i></i>`;
      el.type = 'button';
      if (!geo) {
        const rating = r.score == null ? '' : ' · CVSS '+score(r.score);
        el.setAttribute('aria-label', r.code+rating+' · '+text('Vai alla notizia','Go to story'));
      }
      el.onclick = () => geo ? filter(day.date, r.code) : jump(r.id, r.code);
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
        el.onclick = () => filter(day.date);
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
            const headSize=30, controlSize=30, pad=4;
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
  function layout(start = 0) {
    clear();
    height = nav.clientHeight;
    if (!height) return;
    const length = Math.min(days.size, Math.max(4,Math.floor(height/17)));
    dates = Array.from(days.keys()).slice(start,start+length);
    origin = 16;
    step = (height-origin*2)/Math.max(1,dates.length-1);
    scale.replaceChildren();
    ticks = dates.map((date,i) => {
      const el = document.createElement('button');
      const day = days.get(date);
      const sev = geo ? null : (day?.severity || 'unknown');
      el.className = 'tick' + (sev ? ' sev-' + sev : '');
      el.style.height = px(step+.5);
      el.dataset.date = date;
      if (sev) el.dataset.severity = sev;
      el.tabIndex = i ? -1 : 0;
      el.setAttribute('aria-label', shortDate(date)+' · '+count(day) + (sev && sev !== 'unknown' ? ' · ' + sev : ''));
      el.setAttribute('aria-expanded','false');
      el.setAttribute('aria-controls','day-lines');
      el.append(document.createElement('i'));
      scale.append(el);
      return {el,y:position(i),width:10};
    });
    cancelAnimationFrame(frame);
    animate();
  }
  scale.addEventListener('pointermove', e => {
    if (active >= 0 || e.pointerType !== 'mouse') return;
    const rect = nav.getBoundingClientRect();
    pointer = Math.min(height, Math.max(0, e.clientY - rect.top));
    const i = nearest(pointer);
    if (i !== previewIndex) {
      clearTimeout(hoverTimer);
      hoverTimer = setTimeout(() => preview(i), 55);
    }
    schedule();
  });
  scale.addEventListener('pointerleave', () => { if (active < 0) clear(); });
  scale.addEventListener('click', e => {
    if (e.target.closest('.day-lines')) return;
    const rect = nav.getBoundingClientRect();
    const y = Math.min(height, Math.max(0, e.clientY - rect.top));
    let i = ticks.findIndex(t => t.el === e.target.closest('.tick'));
    if (i < 0) i = nearest(y);
    open(i);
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
    if (e.target.matches(':focus-visible')) preview(ticks.findIndex(t=>t.el===e.target));
  });
  nav.addEventListener('focusout', e => { if (!nav.contains(e.relatedTarget) && active < 0) clear(); });
  const dismissOutside = e => {
    if (active >= 0 && e.isTrusted && e.detail > 0 && !e.composedPath().includes(nav)) clear();
  };
  document.addEventListener('click',dismissOutside,true);
  const observer = new ResizeObserver(()=>layout());
  observer.observe(nav);
  return {
    clear,
    destroy() {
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
      days = new Map();
      const start = Date.parse(today+'T12:00Z');
      for (let i=0;i<64;i++) {
        const date = new Date(start - i*86400000).toISOString().slice(0,10);
        const stories = buckets.get(date) || [];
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
        days.set(date,{date,items:stories,rows,severity});
      }
      layout();
      return Array.from(days.values()).filter(d=>d.items.length);
    }
  };
}
