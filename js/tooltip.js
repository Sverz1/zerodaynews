// One tooltip for the reader, including controls rendered later inside the dialog.
(() => {
  const tip = document.createElement('div');
  tip.id = 'tooltip';
  tip.role = 'tooltip';
  tip.hidden = true;
  let owner, timer, info, note, leaveTimer;
  // Brand images may be rendered after the first page or after a filter.
  // Move their native title to the same accessible, single caption.
  function brandTips(root) {
    if(root.nodeType!==1)return;
    const marks=root.matches('.company[title]')?[root]:root.querySelectorAll('.company[title]');
    for (const mark of marks) {
      mark.dataset.tip=mark.title;
      mark.setAttribute('role','img');
      mark.setAttribute('aria-label',mark.title);
      mark.tabIndex=0;
      mark.removeAttribute('title');
    }
  }
  const reader=document.getElementById('reader');
  if(reader) {
    brandTips(reader);
    new MutationObserver(changes=>{
      if (owner && !owner.isConnected)hide();
      if (info && !info.isConnected)closeInfo();
      for(const change of changes)for(const child of change.addedNodes)brandTips(child);
    }).observe(reader,{childList:true,subtree:true});
  }


  function hide() {
    clearTimeout(timer);
    if (owner?.getAttribute('aria-describedby') === tip.id) owner.removeAttribute('aria-describedby');
    owner?.classList.remove('action-peek-owner');
    owner = null;
    tip.hidden = true;
  }

  // A single coordinate system for the document and the mobile filter sheet.
  // Place the caption relative to its own trigger, never a row or an offset parent.
  function place(el, popup, detail=false) {
    const anchor=(el.matches('.urgency') && el.firstElementChild) || el;
    const box=anchor.getBoundingClientRect();
    const vertical=el.closest('.top,.mode-views');
    const edge=8, gap=detail?6:vertical?2:4;
    const viewport=document.documentElement;
    const right=viewport.clientWidth-edge;
    const header=vertical || el.closest('dialog') ? null : document.querySelector('.top');
    const ceiling=header && getComputedStyle(header).position==='sticky'
      ? header.getBoundingClientRect().bottom+edge : edge;
    const toast=document.querySelector('#toast:not(:empty):not(.above)');
    const bottom=(toast?.getBoundingClientRect().top || viewport.clientHeight)-edge;
    if(!box.width || box.right<edge || box.left>right || box.bottom<=ceiling || box.top>=bottom)return false;
    const clamp=(v,min,max)=>Math.max(min,Math.min(v,max));
    const cx=(box.left+box.right)/2;
    const glyph=el.matches('.story-action,.preview-emblem') && el.querySelector('svg');
    const ref=glyph ? glyph.getBoundingClientRect() : box;
    const cy=(ref.top+ref.bottom)/2;
    const width=popup.getBoundingClientRect().width;
    const after=box.right+gap+width<=right;
    const before=box.left-gap-width>=edge;
    const side=!vertical && (after || before);
    const above=box.top-ceiling-gap, below=bottom-box.bottom-gap;
    if(detail)popup.style.maxHeight=Math.floor(side?bottom-ceiling:Math.max(above,below))+'px';
    const height=popup.getBoundingClientRect().height;
    if (width>right-edge || height>bottom-ceiling)return false;
    let left,top,face,connector;
    if (side || (height>above && height>below && (after || before))) {
      face=after?'right':'left';
      left=after?box.right+gap:box.left-gap-width;
      top=clamp(cy-height/2,ceiling,bottom-height);
      connector=clamp(cy-top,5,height-5);
    } else {
      if(height>Math.max(above,below))return false;
      const up=height<=above;
      face=up?'top':'bottom';
      top=up?box.top-height-gap:box.bottom+gap;
      left=clamp(cx-width/2,edge,right-width);
      connector=clamp(cx-left,5,width-5);
    }
    popup.dataset.side=face;
    popup.style.left=left+'px';
    popup.style.top=top+'px';
    popup.style.setProperty('--peek-anchor',connector+'px');
    return true;
  }

  // The longer Breaking note is hoverable and remains part of the filter
  // controls, even when they are moved inside the mobile dialog.
  function closeInfo() {
    clearTimeout(leaveTimer);
    if(!info)return;
    info.setAttribute('aria-expanded','false');
    if(note.isConnected && note.hidePopover)note.hidePopover();
    note.hidden=true;
    info=note=null;
  }
  function showInfo(el) {
    clearTimeout(leaveTimer);
    if(info===el)return;
    hide();
    closeInfo();
    info=el;
    note=document.getElementById(el.getAttribute('aria-controls'));
    note.hidden=false;
    note.showPopover?.();
    info.setAttribute('aria-expanded','true');
    if(!place(info,note,true))closeInfo();
  }
  function insideInfo(el) {
    return info && (info.contains(el) || note.contains(el));
  }
  function dismiss() {
    hide();
    closeInfo();
  }

  function show(el, keyboard) {
    if (!el) { hide(); return; }
    if (el===owner)return;
    hide();
    owner = el;
    function reveal() {
      if (el!==owner || !el.isConnected || (!keyboard && !el.matches(':hover'))) return hide();
      const label = el.getAttribute('aria-label');
      const actionLabel = el.querySelector('.action-label');
      // The icon-only pair has a full accessible name: short caption · explanation.
      // Use just the caption in the same peek as the other compact story actions.
      const iconCaption = !actionLabel && el.matches('.story-tools .story-previews .preview-emblem')
        ? (el.dataset.tip || label || '').split(' · ', 1)[0].trim() : '';
      const compact = iconCaption || (actionLabel && getComputedStyle(el).getPropertyValue('--story-action-compact').trim()==='1');
      if (!compact && actionLabel && !el.classList.contains('story-source'))return hide();
      tip.classList.toggle('keyboard-peek',keyboard===true);
      if (compact) {
        el.classList.add('action-peek-owner');
        tip.textContent=iconCaption || actionLabel.textContent;
        tip.setAttribute('aria-hidden','true');
      } else {
        tip.textContent=el.dataset.tip||label;
        tip.removeAttribute('aria-hidden');
      }
      if(!tip.textContent.trim())return hide();
      // A modal makes everything outside it inert, including a body-level tooltip.
      (el.closest('dialog') || document.body).append(tip);
      if (!compact && tip.textContent !== label && !el.hasAttribute('aria-describedby')) el.setAttribute('aria-describedby',tip.id);
      tip.hidden = false;
      if(!place(el,tip))hide();
    }
    if (keyboard) reveal();
    else timer = setTimeout(reveal,100);
  }

  // The actual command always receives the first tap. Avoid a second caption
  // on actions whose text is already visible or which open a menu or dialog.
  let touched;
  document.addEventListener('pointerdown', e => {
    touched=null;
    if(e.pointerType!=='touch' && e.pointerType!=='pen')return;
    const el=e.target.closest('[data-tip]');
    if(!el || el.id==='live' || el.closest('a,[aria-haspopup],[aria-expanded]') || el.querySelector('.action-label'))return;
    if(el.matches('.category-toggle,.company,.poc-origin') ||
       (el.matches('button') && !el.textContent.trim() && el.querySelector('svg')))touched=el;
  },true);
  document.addEventListener('pointercancel',()=>{touched=null},true);
  document.addEventListener('click', e => {
    const old=touched;
    touched=null;
    if(!old || !old.contains(e.target))return;
    const id=old.closest('.it')?.id, value=old.dataset.value;
    requestAnimationFrame(()=>{
      if(document.querySelector('dialog[open]') && !old.closest('dialog[open]'))return;
      let next=old;
      if(old.classList.contains('category-toggle')){
        const row=document.getElementById(id);
        next=row && Array.from(row.querySelectorAll('.category-toggle')).find(n=>n.dataset.value===value);
      }
      if(next?.isConnected && !next.closest('[hidden],[inert]')) {
        show(next,'touch');
        timer=setTimeout(hide,1600);
      }
    });
  },true);
  document.addEventListener('pointerover', e => {
    if (e.pointerType!=='mouse' || e.buttons)return;
    if (insideInfo(e.target)) { clearTimeout(leaveTimer);return; }
    const trigger=e.target.closest('.breaking-info');
    if(trigger)return showInfo(trigger);
    if(!info)show(e.target.closest('[data-tip]'),false);
  });
  document.addEventListener('pointerout', e => {
    if(owner?.contains(e.target) && !owner.contains(e.relatedTarget))hide();
    if(e.pointerType==='mouse' && insideInfo(e.target) && !insideInfo(e.relatedTarget)){
      // Allow the pointer to cross the small gutter, including diagonally.
      clearTimeout(leaveTimer);
      leaveTimer=setTimeout(()=>{
        if(info?.matches(':focus-visible') || note?.matches(':focus-within'))return;
        closeInfo();
        const next=document.querySelector('[data-tip]:hover');
        if(next)show(next,false);
      },170);
    }
  });
  document.addEventListener('focusin', e => {
    if(e.target.matches('.breaking-info:focus-visible'))return showInfo(e.target);
    if(insideInfo(e.target))return;
    closeInfo();
    if(e.target.matches('[data-tip]:focus-visible'))show(e.target,true);
  });
  document.addEventListener('focusout', e => {
    if(owner===e.target)hide();
    if(insideInfo(e.target) && !insideInfo(e.relatedTarget))closeInfo();
  });
  document.addEventListener('keydown', e => {
    if(e.key!=='Escape')return;
    if(info || !tip.hidden){
      e.preventDefault();
      e.stopPropagation();
    }
    dismiss();
  },true);
  document.addEventListener('pointerdown', e => {
    hide();
    if(!insideInfo(e.target))closeInfo();
  },true);
  document.addEventListener('click', e => {
    hide();
    const trigger=e.target.closest('.breaking-info');
    if(trigger){
      if(info===trigger && e.pointerType!=='mouse')closeInfo();
      else showInfo(trigger);
    }else if(!insideInfo(e.target))closeInfo();
  },true);
  document.addEventListener('scroll', e => {
    if(!note || !note.contains(e.target))dismiss();
  },true);
  document.addEventListener('close', dismiss,true);
  document.addEventListener('input',dismiss);
  window.addEventListener('resize',dismiss);
  window.addEventListener('popstate',dismiss);
  window.addEventListener('blur',dismiss);
})();
