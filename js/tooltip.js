// One tooltip for the reader, including controls rendered later inside the dialog.
(() => {
  const tip = document.createElement('div');
  tip.id = 'tooltip';
  tip.role = 'tooltip';
  tip.hidden = true;
  let owner, timer;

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
    const anchored=tip.classList.contains('story-action-peek');
    const { width, height } = tip.getBoundingClientRect();
    const edge = 8, gap = 2;
    const right = document.documentElement.clientWidth - edge;
    const viewport = document.documentElement.clientHeight;
    if (!box.width || box.bottom <= 0 || box.top >= viewport) return hide();
    const toast = document.querySelector('#toast:not(:empty):not(.above)');
    const bottom = (toast?.getBoundingClientRect().top || viewport) - edge;
    // Keep adjacent rows of actions readable. Fall back to the trigger itself
    // when the group extends past both edges of a short viewport.
    const actionGroup=owner.closest('.actions,.topic-strip');
    const group = actionGroup?.getBoundingClientRect() || box;
    if (anchored) {
      // These captions follow their own button, independent of optional siblings.
      const header=document.querySelector('.top');
      const ceiling=header && getComputedStyle(header).position==='sticky' ? header.getBoundingClientRect().bottom : edge;
      const center=box.left+box.width/2;
      if(box.top<ceiling || box.bottom>bottom)return hide();
      const left=Math.max(edge,Math.min(right-tip.offsetWidth,center-tip.offsetWidth/2));
      const top=box.top-tip.offsetHeight-2;
      const y=top<ceiling ? box.bottom+2 : top;
      if(y+tip.offsetHeight>bottom)return hide();
      tip.style.left=left+'px';
      tip.style.top=y+'px';
      tip.style.setProperty('--peek-anchor',center-left+'px');
      return;
    }
    const above = group.top - height - gap;
    const below = group.bottom + gap;
    const fitsBelow = below + height <= bottom;
    let top = fitsBelow && tip.classList.contains('topic-peek') ? below : above;
    if (fitsBelow && (above < edge || box.top - group.top > group.bottom - box.bottom)) top = below;
    if (top < edge) top = box.top - height - gap;
    if (top < edge) top = box.bottom + gap;
    if (top + height > bottom) return hide();
    tip.style.left = Math.round(Math.max(edge, Math.min(right - width, box.left + (box.width - width)/2))) + 'px';
    tip.style.top = Math.round(top) + 'px';
  }

  function show(el, keyboard) {
    if (!el) { hide(); return; }
    if (el===owner && !tip.hidden) return;
    hide();
    owner = el;
    tip.classList.toggle('topic-peek',el.classList.contains('category-toggle'));
    function reveal() {
      if (el!==owner || !el.isConnected || (!keyboard && !el.matches(':hover'))) return hide();
      const label = el.getAttribute('aria-label');
      const actionLabel = el.querySelector('.action-label');
      const compact = actionLabel && getComputedStyle(el).getPropertyValue('--story-action-compact').trim()==='1';
      if (!compact && actionLabel && !el.classList.contains('story-source'))return hide();
      tip.classList.toggle('story-action-peek',Boolean(compact));
      tip.classList.toggle('keyboard-peek',Boolean(compact && keyboard));
      tip.style.maxWidth='';
      if (compact) {
        el.classList.add('action-peek-owner');
        tip.textContent=actionLabel.textContent;
        tip.setAttribute('aria-hidden','true');
      } else {
        tip.textContent=el.dataset.tip||label;
        tip.removeAttribute('aria-hidden');
      }
      // A modal makes everything outside it inert, including a body-level tooltip.
      (el.closest('dialog') || document.body).append(tip);
      if (!compact && tip.textContent !== label) el.setAttribute('aria-describedby', tip.id);
      tip.hidden = false;
      position();
    }
    if (keyboard) reveal();
    else timer = setTimeout(reveal, el.matches('.story-action,.category-toggle') ? 100 : 300);
  }

  // A tap changes the filter immediately. Show its name on the new trigger
  // after the list redraw, without reserving any space in the row.
  let touched;
  document.addEventListener('pointerdown', e => {
    touched=e.pointerType==='touch'||e.pointerType==='pen'?e.target.closest('.category-toggle'):null;
  },true);
  document.addEventListener('click', e => {
    const old=touched;
    touched=null;
    if(!old || !old.contains(e.target))return;
    const id=old.closest('.it')?.id, value=old.dataset.value;
    requestAnimationFrame(()=>{
      const row=document.getElementById(id);
      const next=row && Array.from(row.querySelectorAll('.category-toggle')).find(n=>n.dataset.value===value);
      if(next) {
        show(next,true);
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

