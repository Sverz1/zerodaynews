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
    const anchor = owner.matches('.urgency') ? owner.firstElementChild : owner;
    const box = anchor.getBoundingClientRect();
    const anchored=tip.classList.contains('story-action-peek') && owner.matches('[data-do=share],[data-do=read]');
    tip.style.width=anchored?'8.25rem':'';
    const { width, height } = tip.getBoundingClientRect();
    const edge = 8, gap = 9;
    const right = document.documentElement.clientWidth - edge;
    const viewport = document.documentElement.clientHeight;
    if (!box.width || box.bottom <= 0 || box.top >= viewport) return hide();
    const toast = document.querySelector('#toast:not(:empty):not(.above)');
    const bottom = (toast?.getBoundingClientRect().top || viewport) - edge;
    // Keep adjacent rows of actions readable. Fall back to the trigger itself
    // when the group extends past both edges of a short viewport.
    const actionGroup=owner.closest('.actions');
    const group = actionGroup?.getBoundingClientRect() || box;
    if (tip.classList.contains('story-action-peek')) {
      const minLeft=Math.max(edge,anchored?owner.closest(".story-head").getBoundingClientRect().left:group.left), maxRight=Math.min(right,group.right);
      const captionHeight=tip.offsetHeight;
      let top=group.top-captionHeight-1;
      const laneTop=owner.closest('.story-tools').getBoundingClientRect().top;
      if (owner.closest('.ordinary-story,.featured-reading')) {
        // Prefer spare room to the left of the right-side actions on compact rows.
        const head=owner.closest('.story-head');
        const heading=head.querySelector('.ordinary-head-meta');
        const reserved=heading?.children.length ? [...heading.children].reduce((end,el)=>el.classList.contains('featured-advisory-rail')?end:Math.max(end,el.getBoundingClientRect().right),head.getBoundingClientRect().left) : head.getBoundingClientRect().left;
        const first=actionGroup?.firstElementChild?.getBoundingClientRect() || box;
        const gapLeft=Math.max(edge,reserved+8), gapRight=Math.min(right,first.left-8);
        if (!anchored && gapRight-gapLeft>=width && width>=44 && first.top>=edge && first.bottom<=bottom) {
          tip.style.top=Math.round(first.top+(first.height-captionHeight)/2)+'px';
          tip.style.left=Math.round(gapRight-width)+'px';
          tip.style.setProperty('--peek-anchor','50%');
          return;
        }
        const header=document.querySelector('.top');
        const headerEnd=header && getComputedStyle(header).position==='sticky' ? header.getBoundingClientRect().bottom : edge;
        if(top<headerEnd)top=group.bottom+1;
        if (top<edge || top+captionHeight>bottom || maxRight-minLeft<44) return hide();
      } else if (top<Math.max(edge,laneTop) || maxRight-minLeft<44 || top+captionHeight>bottom) return hide();
      tip.style.maxWidth=Math.min(336,Math.floor(maxRight-minLeft))+'px';
      const peekWidth=parseFloat(getComputedStyle(tip).width);
      const center=box.left+box.width/2;
      const left=Math.max(minLeft,Math.min(maxRight-peekWidth,center-peekWidth/2));
      tip.style.left=left+'px';
      tip.style.top=top+'px';
      tip.style.setProperty('--peek-anchor',Math.min(peekWidth-5,Math.max(5,center-left))+'px');
      return;
    }
    const above = group.top - height - gap;
    const below = group.bottom + gap;
    const fitsBelow = below + height <= bottom;
    let top = above;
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
    function reveal() {
      if (el!==owner || !el.isConnected || (!keyboard && !el.matches(':hover'))) return hide();
      const label = el.getAttribute('aria-label');
      const actionLabel = el.querySelector('.action-label');
      const compact = actionLabel && getComputedStyle(el).getPropertyValue('--story-action-compact').trim()==='1';
      tip.classList.toggle('story-action-peek',Boolean(compact));
      tip.classList.toggle('keyboard-peek',Boolean(compact && keyboard));
      tip.style.maxWidth='';
      if (compact) {
        el.classList.add('action-peek-owner');
        tip.textContent=el.classList.contains('story-source') ? el.dataset.tip : actionLabel.textContent;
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
    else timer = setTimeout(reveal, el.matches('.story-action') ? 100 : 300);
  }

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

