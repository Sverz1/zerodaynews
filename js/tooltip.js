// One tooltip for the reader, including controls rendered later inside the dialog.
(() => {
  const tip = document.createElement('div');
  tip.id = 'tooltip';
  tip.role = 'tooltip';
  tip.hidden = true;
  let owner, timer;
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

  function position() {
    if (!owner || tip.hidden) return;
    if (!owner.isConnected) return hide();
    const anchor = owner.matches('.urgency') ? owner.firstElementChild : owner;
    const box = anchor.getBoundingClientRect();
    const width=tip.offsetWidth, height=tip.offsetHeight;
    const edge=8, gap=2;
    const right=document.documentElement.clientWidth-edge;
    const header=owner.closest('.top, dialog, #aside')?null:document.querySelector('.top');
    const ceiling=header && getComputedStyle(header).position==='sticky'
      ? header.getBoundingClientRect().bottom+edge : edge;
    const toast=document.querySelector('#toast:not(:empty):not(.above)');
    const bottom=(toast?.getBoundingClientRect().top || document.documentElement.clientHeight)-edge;
    if(!box.width || box.right<edge || box.left>right || box.bottom<=ceiling || box.top>=bottom)return hide();
    // Anchor to the trigger itself. When space runs out, flip the caption
    // and its connector together, without moving or resizing the button.
    const center=box.left+box.width/2;
    const left=Math.max(edge,Math.min(right-width,center-width/2));
    const above=box.top-height-gap, below=above<ceiling;
    const top=below ? box.bottom+gap : above;
    if(top+height>bottom || top<ceiling)return hide();
    tip.classList.toggle('peek-below',below);
    tip.style.left=left+'px';
    tip.style.top=top+'px';
    tip.style.setProperty('--peek-anchor',Math.max(4,Math.min(width-4,center-left))+'px');
  }

  function show(el, keyboard) {
    if (!el) { hide(); return; }
    if (el===owner && !tip.hidden) return;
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
      position();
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
    if(!el || el.closest('a,[aria-haspopup],[aria-expanded]') || el.querySelector('.action-label'))return;
    if(el.matches('.category-toggle,.company') ||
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
    if (e.pointerType === 'mouse' && !e.buttons) show(e.target.closest('[data-tip]'), false);
  });
  document.addEventListener('pointerout', e => {
    if (owner?.contains(e.target) && !owner.contains(e.relatedTarget)) hide();
  });
  document.addEventListener('focusin', e => {
    if (e.target.matches('[data-tip]:focus-visible')) show(e.target, true);
  });
  document.addEventListener('focusout', e => { if (owner === e.target) hide(); });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (!tip.hidden) {
      e.preventDefault();
      e.stopPropagation();
    }
    hide();
  }, true);
  document.addEventListener('pointerdown', hide, true);
  document.addEventListener('click', hide, true);
  document.addEventListener('scroll', () => {
    if (owner && !owner.matches(':hover,:focus-visible')) hide();
    else position();
  }, true);
  document.addEventListener('input', hide);
  window.addEventListener('resize', position);
  window.addEventListener('popstate', hide);
  window.addEventListener('blur', hide);
})();

